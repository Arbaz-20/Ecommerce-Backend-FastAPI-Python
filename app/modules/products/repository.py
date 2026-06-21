from decimal import Decimal
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.products.models import Product, ProductImage, ProductVariant


class ProductRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _base_query(self):
        return select(Product).options(
            selectinload(Product.variants),
            selectinload(Product.images),
        )

    async def list(
        self,
        *,
        category_id: int | None = None,
        q: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        active_only: bool = True,
        sort: str = "created_at_desc",
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Product], int]:
        stmt = self._base_query()
        count_stmt = select(func.count()).select_from(Product)
        if active_only:
            stmt = stmt.where(Product.is_active == True)  # noqa: E712
            count_stmt = count_stmt.where(Product.is_active == True)  # noqa: E712
        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
            count_stmt = count_stmt.where(Product.category_id == category_id)
        if q:
            like = f"%{q}%"
            cond = or_(Product.name.ilike(like), Product.description.ilike(like))
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)
        if min_price is not None:
            stmt = stmt.where(Product.base_price >= min_price)
            count_stmt = count_stmt.where(Product.base_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.base_price <= max_price)
            count_stmt = count_stmt.where(Product.base_price <= max_price)

        sort_map = {
            "created_at_desc": Product.created_at.desc(),
            "created_at_asc": Product.created_at.asc(),
            "price_asc": Product.base_price.asc(),
            "price_desc": Product.base_price.desc(),
            "rating_desc": Product.avg_rating.desc(),
            "name_asc": Product.name.asc(),
        }
        stmt = stmt.order_by(sort_map.get(sort, Product.created_at.desc()))
        stmt = stmt.offset(offset).limit(limit)

        items = list((await self.db.execute(stmt)).scalars().unique().all())
        total = (await self.db.execute(count_stmt)).scalar_one()
        return items, total

    async def get(self, product_id: int) -> Product | None:
        result = await self.db.execute(self._base_query().where(Product.id == product_id))
        return result.scalars().unique().one_or_none()

    async def get_by_slug(self, slug: str) -> Product | None:
        result = await self.db.execute(self._base_query().where(Product.slug == slug))
        return result.scalars().unique().one_or_none()

    async def create(self, product: Product) -> Product:
        self.db.add(product)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def delete(self, product: Product) -> None:
        await self.db.delete(product)
        await self.db.flush()


class VariantRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, variant_id: int) -> ProductVariant | None:
        return await self.db.get(ProductVariant, variant_id)

    async def get_by_sku(self, sku: str) -> ProductVariant | None:
        result = await self.db.execute(
            select(ProductVariant).where(ProductVariant.sku == sku)
        )
        return result.scalar_one_or_none()

    async def create(self, variant: ProductVariant) -> ProductVariant:
        self.db.add(variant)
        await self.db.flush()
        await self.db.refresh(variant)
        return variant

    async def delete(self, variant: ProductVariant) -> None:
        await self.db.delete(variant)
        await self.db.flush()


class ImageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, image_id: int) -> ProductImage | None:
        return await self.db.get(ProductImage, image_id)

    async def create(self, image: ProductImage) -> ProductImage:
        self.db.add(image)
        await self.db.flush()
        await self.db.refresh(image)
        return image

    async def delete(self, image: ProductImage) -> None:
        await self.db.delete(image)
        await self.db.flush()
