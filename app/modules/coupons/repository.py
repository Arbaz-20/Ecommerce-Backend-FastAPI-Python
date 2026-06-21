from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.coupons.models import Coupon


class CouponRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_all(self) -> list[Coupon]:
        result = await self.db.execute(select(Coupon).order_by(Coupon.id.desc()))
        return list(result.scalars().all())

    async def get(self, coupon_id: int) -> Coupon | None:
        return await self.db.get(Coupon, coupon_id)

    async def get_by_code(self, code: str) -> Coupon | None:
        result = await self.db.execute(select(Coupon).where(Coupon.code == code))
        return result.scalar_one_or_none()

    async def create(self, coupon: Coupon) -> Coupon:
        self.db.add(coupon)
        await self.db.flush()
        await self.db.refresh(coupon)
        return coupon

    async def delete(self, coupon: Coupon) -> None:
        await self.db.delete(coupon)
        await self.db.flush()
