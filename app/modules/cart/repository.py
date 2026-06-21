from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.cart.models import Cart, CartItem


class CartRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_for_user(self, user_id: int) -> Cart | None:
        result = await self.db.execute(
            select(Cart).options(selectinload(Cart.items)).where(Cart.user_id == user_id)
        )
        return result.scalars().unique().one_or_none()

    async def create(self, cart: Cart) -> Cart:
        self.db.add(cart)
        await self.db.flush()
        await self.db.refresh(cart)
        return cart

    async def find_item(self, cart_id: int, variant_id: int) -> CartItem | None:
        result = await self.db.execute(
            select(CartItem).where(
                CartItem.cart_id == cart_id, CartItem.variant_id == variant_id
            )
        )
        return result.scalar_one_or_none()

    async def get_item(self, item_id: int, cart_id: int) -> CartItem | None:
        result = await self.db.execute(
            select(CartItem).where(CartItem.id == item_id, CartItem.cart_id == cart_id)
        )
        return result.scalar_one_or_none()

    async def add_item(self, item: CartItem) -> CartItem:
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def delete_item(self, item: CartItem) -> None:
        await self.db.delete(item)
        await self.db.flush()

    async def clear(self, cart: Cart) -> None:
        for item in list(cart.items):
            await self.db.delete(item)
        cart.coupon_code = None
        await self.db.flush()
