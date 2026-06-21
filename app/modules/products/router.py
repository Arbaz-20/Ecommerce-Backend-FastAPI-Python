from decimal import Decimal
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.core.pagination import Page, PageParams
from app.modules.products.schemas import (
    ImageIn, ImageOut, ProductIn, ProductOut, ProductSummary, ProductUpdate,
    VariantIn, VariantOut, VariantUpdate,
)
from app.modules.products.service import ProductService

public_router = APIRouter(prefix="/products", tags=["products"])
admin_router = APIRouter(
    prefix="/admin/products", tags=["admin-products"],
    dependencies=[Depends(require_admin)],
)


@public_router.get("", response_model=Page[ProductSummary])
async def list_products(
    page: PageParams = Depends(),
    category_id: int | None = None,
    q: str | None = Query(None, max_length=128),
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    sort: str = Query("created_at_desc"),
    db: AsyncSession = Depends(get_db),
):
    svc = ProductService(db)
    items, total = await svc.list(
        category_id=category_id, q=q, min_price=min_price, max_price=max_price,
        sort=sort, offset=page.offset, limit=page.size,
    )
    return Page.build(items, total, page)


@public_router.get("/{slug}", response_model=ProductOut)
async def get_product(slug: str, db: AsyncSession = Depends(get_db)):
    p = await ProductService(db).get_by_slug(slug)
    primary = p.images[0].url if p.images else None
    return ProductOut(**{
        "id": p.id, "category_id": p.category_id, "name": p.name, "slug": p.slug,
        "description": p.description, "base_price": p.base_price,
        "is_active": p.is_active, "avg_rating": p.avg_rating,
        "review_count": p.review_count, "primary_image": primary,
        "created_at": p.created_at, "variants": p.variants, "images": p.images,
    })


# Admin
@admin_router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
async def admin_create(data: ProductIn, db: AsyncSession = Depends(get_db)):
    p = await ProductService(db).create(data)
    await db.commit()
    return ProductOut(
        id=p.id, category_id=p.category_id, name=p.name, slug=p.slug,
        description=p.description, base_price=p.base_price, is_active=p.is_active,
        avg_rating=p.avg_rating, review_count=p.review_count,
        primary_image=None, created_at=p.created_at, variants=[], images=[],
    )


@admin_router.patch("/{product_id}", response_model=ProductOut)
async def admin_update(product_id: int, data: ProductUpdate, db: AsyncSession = Depends(get_db)):
    p = await ProductService(db).update(product_id, data)
    await db.commit()
    return ProductOut(
        id=p.id, category_id=p.category_id, name=p.name, slug=p.slug,
        description=p.description, base_price=p.base_price, is_active=p.is_active,
        avg_rating=p.avg_rating, review_count=p.review_count,
        primary_image=p.images[0].url if p.images else None,
        created_at=p.created_at, variants=p.variants, images=p.images,
    )


@admin_router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete(product_id: int, db: AsyncSession = Depends(get_db)):
    await ProductService(db).delete(product_id)
    await db.commit()


@admin_router.post(
    "/{product_id}/variants", response_model=VariantOut, status_code=status.HTTP_201_CREATED
)
async def admin_add_variant(product_id: int, data: VariantIn, db: AsyncSession = Depends(get_db)):
    v = await ProductService(db).add_variant(product_id, data)
    await db.commit()
    return v


@admin_router.patch("/variants/{variant_id}", response_model=VariantOut)
async def admin_update_variant(
    variant_id: int, data: VariantUpdate, db: AsyncSession = Depends(get_db)
):
    v = await ProductService(db).update_variant(variant_id, data)
    await db.commit()
    return v


@admin_router.delete("/variants/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_variant(variant_id: int, db: AsyncSession = Depends(get_db)):
    await ProductService(db).delete_variant(variant_id)
    await db.commit()


@admin_router.post(
    "/{product_id}/images", response_model=ImageOut, status_code=status.HTTP_201_CREATED
)
async def admin_add_image(product_id: int, data: ImageIn, db: AsyncSession = Depends(get_db)):
    img = await ProductService(db).add_image(product_id, data)
    await db.commit()
    return img


@admin_router.delete("/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_image(image_id: int, db: AsyncSession = Depends(get_db)):
    await ProductService(db).delete_image(image_id)
    await db.commit()
