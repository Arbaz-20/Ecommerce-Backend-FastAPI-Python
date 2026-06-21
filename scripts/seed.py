"""Idempotent seed script — safe to re-run.

Usage:
    python scripts/seed.py
"""
import asyncio
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import hash_password
from app.modules.categories.models import Category
from app.modules.coupons.models import Coupon
from app.modules.inventory.models import StockItem
from app.modules.products.models import Product, ProductImage, ProductVariant
from app.modules.shipping.models import ShippingMethod
from app.modules.users.models import User


SAMPLE_PRODUCTS = [
    # (category_slug, name, slug, base_price, variants[(sku, name, price, stock)], image)
    ("phones", "Aurora Phone X", "aurora-phone-x", Decimal("699.00"),
     [("AURX-128", "128GB Black", Decimal("699.00"), 30),
      ("AURX-256", "256GB Black", Decimal("799.00"), 20)],
     "/static/products/sample-phone.jpg"),
    ("phones", "Nimbus Lite", "nimbus-lite", Decimal("349.00"),
     [("NIM-64", "64GB Silver", Decimal("349.00"), 50)],
     "/static/products/sample-phone2.jpg"),
    ("laptops", "Stratos 14", "stratos-14", Decimal("1199.00"),
     [("STR14-512", "14\" 16GB/512GB", Decimal("1199.00"), 15),
      ("STR14-1TB", "14\" 16GB/1TB", Decimal("1399.00"), 10)],
     "/static/products/sample-laptop.jpg"),
    ("clothing", "Classic Tee", "classic-tee", Decimal("19.99"),
     [("TEE-S", "Small", Decimal("19.99"), 100),
      ("TEE-M", "Medium", Decimal("19.99"), 100),
      ("TEE-L", "Large", Decimal("19.99"), 100)],
     "/static/products/sample-tee.jpg"),
    ("clothing", "Denim Jacket", "denim-jacket", Decimal("89.00"),
     [("DEN-M", "Medium Blue", Decimal("89.00"), 25)],
     "/static/products/sample-jacket.jpg"),
    ("home", "Ceramic Mug Set", "ceramic-mug-set", Decimal("29.99"),
     [("MUG-4", "Set of 4", Decimal("29.99"), 60)],
     "/static/products/sample-mug.jpg"),
    ("home", "Linen Throw Pillow", "linen-throw-pillow", Decimal("39.00"),
     [("PIL-BG", "Beige", Decimal("39.00"), 45),
      ("PIL-NV", "Navy", Decimal("39.00"), 45)],
     "/static/products/sample-pillow.jpg"),
    ("books", "Python in Practice", "python-in-practice", Decimal("32.50"),
     [("BK-PYP", "Paperback", Decimal("32.50"), 80)],
     "/static/products/sample-book.jpg"),
    ("books", "Designing Resilient APIs", "designing-resilient-apis", Decimal("38.00"),
     [("BK-DRA", "Hardcover", Decimal("38.00"), 50)],
     "/static/products/sample-book2.jpg"),
    ("sports", "Trail Running Shoes", "trail-running-shoes", Decimal("119.00"),
     [("TRN-42", "EU 42", Decimal("119.00"), 30),
      ("TRN-43", "EU 43", Decimal("119.00"), 30),
      ("TRN-44", "EU 44", Decimal("119.00"), 30)],
     "/static/products/sample-shoes.jpg"),
]


async def get_or_create(db, model, defaults: dict | None = None, **filters):
    result = await db.execute(select(model).filter_by(**filters))
    obj = result.scalar_one_or_none()
    if obj:
        return obj, False
    obj = model(**filters, **(defaults or {}))
    db.add(obj)
    await db.flush()
    return obj, True


async def seed(db):
    # Users
    admin, _ = await get_or_create(
        db, User, email="admin@shop.local",
        defaults=dict(
            password_hash=hash_password("admin123"),
            full_name="Admin User", role="admin",
        ),
    )
    await get_or_create(
        db, User, email="alice@example.com",
        defaults=dict(
            password_hash=hash_password("password"),
            full_name="Alice Customer", role="customer",
        ),
    )
    await get_or_create(
        db, User, email="bob@example.com",
        defaults=dict(
            password_hash=hash_password("password"),
            full_name="Bob Customer", role="customer",
        ),
    )

    # Categories
    top_cats = [
        ("electronics", "Electronics", None),
        ("clothing", "Clothing", None),
        ("home", "Home", None),
        ("books", "Books", None),
        ("sports", "Sports", None),
    ]
    cat_by_slug: dict[str, Category] = {}
    for slug, name, _parent in top_cats:
        cat, _ = await get_or_create(
            db, Category, slug=slug,
            defaults=dict(name=name, parent_id=None, sort_order=0),
        )
        cat_by_slug[slug] = cat

    for slug, name, parent_slug in [
        ("phones", "Phones", "electronics"),
        ("laptops", "Laptops", "electronics"),
    ]:
        parent = cat_by_slug[parent_slug]
        cat, _ = await get_or_create(
            db, Category, slug=slug,
            defaults=dict(name=name, parent_id=parent.id),
        )
        cat_by_slug[slug] = cat

    # Shipping methods
    await get_or_create(
        db, ShippingMethod, name="standard",
        defaults=dict(base_cost=Decimal("5.00"), per_item_cost=Decimal("0.50")),
    )
    await get_or_create(
        db, ShippingMethod, name="express",
        defaults=dict(base_cost=Decimal("15.00"), per_item_cost=Decimal("1.00")),
    )

    # Coupon
    await get_or_create(
        db, Coupon, code="WELCOME10",
        defaults=dict(
            type="percent", value=Decimal("10"),
            min_subtotal=Decimal("50"), is_active=True,
        ),
    )

    # Products + variants + stock
    for cat_slug, name, slug, base_price, variants, image_url in SAMPLE_PRODUCTS:
        cat = cat_by_slug.get(cat_slug)
        if not cat:
            continue
        p, created = await get_or_create(
            db, Product, slug=slug,
            defaults=dict(
                category_id=cat.id, name=name, base_price=base_price,
                description=f"{name} — sample seed product.",
            ),
        )
        if not created:
            continue
        for idx, (sku, vname, vprice, stock) in enumerate(variants):
            v = ProductVariant(
                product_id=p.id, sku=sku, name=vname, price=vprice,
                attributes={"position": idx},
            )
            db.add(v)
            await db.flush()
            db.add(StockItem(variant_id=v.id, on_hand=stock, reserved=0))
        db.add(ProductImage(product_id=p.id, url=image_url, sort_order=0))
        await db.flush()

    await db.commit()
    print("Seed complete.")


async def main():
    engine = create_async_engine(settings.database_url)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as db:
        await seed(db)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
