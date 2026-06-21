from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.modules.cart.models import Cart, CartItem
from app.modules.cart.repository import CartRepository
from app.modules.cart.schemas import CartItemIn, CartItemUpdate, CartOut
from app.modules.inventory.service import InventoryService
from app.modules.products.repository import VariantRepository


class CartService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CartRepository(db)
        self.variants = VariantRepository(db)
        self.inventory = InventoryService(db)

    async def _get_or_create(self, user_id: int) -> Cart:
        cart = await self.repo.get_for_user(user_id)
        if cart:
            return cart
        return await self.repo.create(Cart(user_id=user_id))

    async def get_view(self, user_id: int) -> CartOut:
        cart = await self._get_or_create(user_id)
        items_out = []
        subtotal = Decimal("0")
        for item in cart.items:
            line = item.unit_price_snapshot * item.quantity
            subtotal += line
            items_out.append({
                "id": item.id, "variant_id": item.variant_id,
                "quantity": item.quantity,
                "unit_price_snapshot": item.unit_price_snapshot,
                "line_total": line,
            })
        return CartOut(
            id=cart.id, items=items_out, subtotal=subtotal,
            coupon_code=cart.coupon_code, discount_total=Decimal("0"),
        )

    async def add_item(self, user_id: int, data: CartItemIn) -> CartOut:
        cart = await self._get_or_create(user_id)
        variant = await self.variants.get(data.variant_id)
        if not variant:
            raise NotFoundError("Variant", data.variant_id)
        available = await self.inventory.available(data.variant_id)
        existing = await self.repo.find_item(cart.id, data.variant_id)
        new_qty = (existing.quantity if existing else 0) + data.quantity
        if new_qty > available:
            raise ConflictError(
                "Insufficient stock",
                {"available": available, "requested": new_qty},
            )
        if existing:
            existing.quantity = new_qty
            existing.unit_price_snapshot = variant.price
            await self.db.flush()
        else:
            await self.repo.add_item(CartItem(
                cart_id=cart.id, variant_id=data.variant_id,
                quantity=data.quantity, unit_price_snapshot=variant.price,
            ))
        return await self.get_view(user_id)

    async def update_item(self, user_id: int, item_id: int, data: CartItemUpdate) -> CartOut:
        cart = await self._get_or_create(user_id)
        item = await self.repo.get_item(item_id, cart.id)
        if not item:
            raise NotFoundError("Cart item", item_id)
        available = await self.inventory.available(item.variant_id)
        if data.quantity > available:
            raise ConflictError(
                "Insufficient stock", {"available": available, "requested": data.quantity}
            )
        item.quantity = data.quantity
        await self.db.flush()
        return await self.get_view(user_id)

    async def remove_item(self, user_id: int, item_id: int) -> CartOut:
        cart = await self._get_or_create(user_id)
        item = await self.repo.get_item(item_id, cart.id)
        if not item:
            raise NotFoundError("Cart item", item_id)
        await self.repo.delete_item(item)
        return await self.get_view(user_id)

    async def clear(self, user_id: int) -> CartOut:
        cart = await self._get_or_create(user_id)
        await self.repo.clear(cart)
        return await self.get_view(user_id)

    async def set_coupon(self, user_id: int, code: str | None) -> Cart:
        cart = await self._get_or_create(user_id)
        cart.coupon_code = code
        await self.db.flush()
        return cart

    async def calculate_subtotal(self, cart: Cart) -> Decimal:
        return sum(
            (item.unit_price_snapshot * item.quantity for item in cart.items),
            start=Decimal("0"),
        )
