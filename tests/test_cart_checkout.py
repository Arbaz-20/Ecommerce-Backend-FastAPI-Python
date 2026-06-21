import pytest
from decimal import Decimal


async def _register_login(client, email: str) -> dict[str, str]:
    await client.post(
        "/auth/register",
        json={"email": email, "password": "password", "full_name": "Test"},
    )
    r = await client.post(
        "/auth/login", data={"username": email, "password": "password"}
    )
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def _setup_catalog(client, db):
    from app.modules.categories.models import Category
    from app.modules.products.models import Product, ProductVariant
    from app.modules.inventory.models import StockItem
    from app.modules.shipping.models import ShippingMethod

    cat = Category(name="Test", slug="test-cat")
    db.add(cat)
    await db.flush()
    p = Product(category_id=cat.id, name="Test Item", slug="test-item",
                base_price=Decimal("10.00"))
    db.add(p)
    await db.flush()
    v = ProductVariant(product_id=p.id, sku="TST-1", name="Default",
                       price=Decimal("10.00"))
    db.add(v)
    await db.flush()
    db.add(StockItem(variant_id=v.id, on_hand=20, reserved=0))
    db.add(ShippingMethod(name="standard", base_cost=Decimal("5.00"),
                          per_item_cost=Decimal("0")))
    await db.commit()
    return v.id


@pytest.mark.asyncio
async def test_cart_flow(client, db):
    variant_id = await _setup_catalog(client, db)
    headers = await _register_login(client, "carttester@example.com")

    r = await client.post("/cart/items", json={"variant_id": variant_id, "quantity": 2},
                          headers=headers)
    assert r.status_code == 201
    body = r.json()
    assert body["subtotal"] == "20.00"
    assert len(body["items"]) == 1
