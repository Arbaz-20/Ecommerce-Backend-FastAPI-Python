from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.modules.categories.repository import CategoryRepository
from app.modules.inventory.models import StockItem
from app.modules.products.models import Product, ProductImage, ProductVariant
from app.modules.products.repository import (
    ImageRepository, ProductRepository, VariantRepository
)
from app.modules.products.schemas import (
    ImageIn, ProductIn, ProductUpdate, VariantIn, VariantUpdate
)


def _to_summary(p: Product) -> dict:
    return {
        "id": p.id, "category_id": p.category_id, "name": p.name, "slug": p.slug,
        "base_price": p.base_price, "is_active": p.is_active,
        "avg_rating": p.avg_rating, "review_count": p.review_count,
        "primary_image": p.images[0].url if p.images else None,
    }


class ProductService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.products = ProductRepository(db)
        self.variants = VariantRepository(db)
        self.images = ImageRepository(db)
        self.categories = CategoryRepository(db)

    async def list(
        self,
        *,
        category_id: int | None,
        q: str | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        sort: str,
        offset: int,
        limit: int,
    ) -> tuple[list[dict], int]:
        items, total = await self.products.list(
            category_id=category_id, q=q, min_price=min_price, max_price=max_price,
            sort=sort, offset=offset, limit=limit,
        )
        return [_to_summary(p) for p in items], total

    async def get_by_slug(self, slug: str) -> Product:
        p = await self.products.get_by_slug(slug)
        if not p or not p.is_active:
            raise NotFoundError("Product", slug)
        return p

    async def get(self, product_id: int) -> Product:
        p = await self.products.get(product_id)
        if not p:
            raise NotFoundError("Product", product_id)
        return p

    async def create(self, data: ProductIn) -> Product:
        if not await self.categories.get(data.category_id):
            raise ValidationError("Category not found")
        if await self.products.get_by_slug(data.slug):
            raise ConflictError("Slug already exists")
        return await self.products.create(Product(**data.model_dump()))

    async def update(self, product_id: int, data: ProductUpdate) -> Product:
        p = await self.get(product_id)
        updates = data.model_dump(exclude_unset=True)
        if "category_id" in updates and not await self.categories.get(updates["category_id"]):
            raise ValidationError("Category not found")
        if "slug" in updates and updates["slug"] != p.slug:
            if await self.products.get_by_slug(updates["slug"]):
                raise ConflictError("Slug already exists")
        for k, v in updates.items():
            setattr(p, k, v)
        await self.db.flush()
        await self.db.refresh(p)
        return p

    async def delete(self, product_id: int) -> None:
        p = await self.get(product_id)
        await self.products.delete(p)

    # variants
    async def add_variant(self, product_id: int, data: VariantIn) -> ProductVariant:
        await self.get(product_id)
        if await self.variants.get_by_sku(data.sku):
            raise ConflictError("SKU already exists")
        v = ProductVariant(
            product_id=product_id, sku=data.sku, name=data.name,
            price=data.price, attributes=data.attributes,
        )
        v = await self.variants.create(v)
        # seed stock item
        self.db.add(StockItem(variant_id=v.id, on_hand=data.initial_stock, reserved=0))
        await self.db.flush()
        return v

    async def update_variant(self, variant_id: int, data: VariantUpdate) -> ProductVariant:
        v = await self.variants.get(variant_id)
        if not v:
            raise NotFoundError("Variant", variant_id)
        updates = data.model_dump(exclude_unset=True)
        if "sku" in updates and updates["sku"] != v.sku:
            if await self.variants.get_by_sku(updates["sku"]):
                raise ConflictError("SKU already exists")
        for k, val in updates.items():
            setattr(v, k, val)
        await self.db.flush()
        await self.db.refresh(v)
        return v

    async def delete_variant(self, variant_id: int) -> None:
        v = await self.variants.get(variant_id)
        if not v:
            raise NotFoundError("Variant", variant_id)
        await self.variants.delete(v)

    # images
    async def add_image(self, product_id: int, data: ImageIn) -> ProductImage:
        await self.get(product_id)
        img = ProductImage(product_id=product_id, **data.model_dump())
        return await self.images.create(img)

    async def delete_image(self, image_id: int) -> None:
        img = await self.images.get(image_id)
        if not img:
            raise NotFoundError("Image", image_id)
        await self.images.delete(img)
