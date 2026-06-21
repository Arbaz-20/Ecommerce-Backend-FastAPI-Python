import pytest
from decimal import Decimal

from app.core.exceptions import ConflictError
from app.modules.inventory.models import StockItem
from app.modules.inventory.service import InventoryService
from app.modules.products.models import Product, ProductVariant
from app.modules.categories.models import Category


@pytest.mark.asyncio
async def test_reserve_commit_release(db):
    cat = Category(name="C", slug="c-inv")
    db.add(cat)
    await db.flush()
    p = Product(category_id=cat.id, name="P", slug="p-inv", base_price=Decimal("5"))
    db.add(p)
    await db.flush()
    v = ProductVariant(product_id=p.id, sku="SKU-INV", name="default", price=Decimal("5"))
    db.add(v)
    await db.flush()
    db.add(StockItem(variant_id=v.id, on_hand=5, reserved=0))
    await db.commit()

    svc = InventoryService(db)
    assert await svc.available(v.id) == 5

    res = await svc.reserve(v.id, 3)
    await db.commit()
    assert await svc.available(v.id) == 2

    with pytest.raises(ConflictError):
        await svc.reserve(v.id, 3)
    await db.rollback()

    await svc.commit(res.id)
    await db.commit()
    item = await db.get(StockItem, v.id)
    assert item.on_hand == 2
    assert item.reserved == 0
