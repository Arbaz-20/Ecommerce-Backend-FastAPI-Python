from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.modules.coupons.models import Coupon
from app.modules.coupons.repository import CouponRepository
from app.modules.coupons.schemas import CouponIn, CouponUpdate


class CouponService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CouponRepository(db)

    async def list_all(self) -> list[Coupon]:
        return await self.repo.list_all()

    async def create(self, data: CouponIn) -> Coupon:
        if await self.repo.get_by_code(data.code):
            raise ConflictError("Coupon code already exists")
        return await self.repo.create(Coupon(**data.model_dump()))

    async def update(self, coupon_id: int, data: CouponUpdate) -> Coupon:
        c = await self.repo.get(coupon_id)
        if not c:
            raise NotFoundError("Coupon", coupon_id)
        for k, v in data.model_dump(exclude_unset=True).items():
            setattr(c, k, v)
        await self.db.flush()
        await self.db.refresh(c)
        return c

    async def delete(self, coupon_id: int) -> None:
        c = await self.repo.get(coupon_id)
        if not c:
            raise NotFoundError("Coupon", coupon_id)
        await self.repo.delete(c)

    async def validate(self, code: str, subtotal: Decimal) -> Coupon:
        coupon = await self.repo.get_by_code(code)
        if not coupon or not coupon.is_active:
            raise ValidationError("Coupon not valid")
        now = datetime.utcnow()
        if coupon.starts_at and now < coupon.starts_at:
            raise ValidationError("Coupon not yet active")
        if coupon.ends_at and now > coupon.ends_at:
            raise ValidationError("Coupon expired")
        if coupon.max_uses is not None and coupon.uses_count >= coupon.max_uses:
            raise ValidationError("Coupon usage limit reached")
        if subtotal < coupon.min_subtotal:
            raise ValidationError(
                f"Minimum subtotal {coupon.min_subtotal} required for this coupon"
            )
        return coupon

    def calculate_discount(self, coupon: Coupon, subtotal: Decimal) -> Decimal:
        if coupon.type == "percent":
            return (subtotal * coupon.value / Decimal("100")).quantize(Decimal("0.01"))
        return min(coupon.value, subtotal).quantize(Decimal("0.01"))

    async def increment_use(self, coupon: Coupon) -> None:
        coupon.uses_count += 1
        await self.db.flush()
