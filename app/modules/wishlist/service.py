from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.products.repository import ProductRepository
from app.modules.wishlist.models import WishlistItem


class WishlistService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.products = ProductRepository(db)

    async def list_for_user(self, user_id: int) -> list[WishlistItem]:
        result = await self.db.execute(
            select(WishlistItem).where(WishlistItem.user_id == user_id)
        )
        return list(result.scalars().all())

    async def add(self, user_id: int, product_id: int) -> WishlistItem:
        if not await self.products.get(product_id):
            raise NotFoundError("Product", product_id)
        existing = (await self.db.execute(
            select(WishlistItem).where(
                WishlistItem.user_id == user_id, WishlistItem.product_id == product_id
            )
        )).scalar_one_or_none()
        if existing:
            raise ConflictError("Already in wishlist")
        item = WishlistItem(user_id=user_id, product_id=product_id)
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def remove(self, user_id: int, product_id: int) -> None:
        result = await self.db.execute(
            select(WishlistItem).where(
                WishlistItem.user_id == user_id, WishlistItem.product_id == product_id
            )
        )
        item = result.scalar_one_or_none()
        if not item:
            raise NotFoundError("Wishlist item")
        await self.db.delete(item)
        await self.db.flush()
