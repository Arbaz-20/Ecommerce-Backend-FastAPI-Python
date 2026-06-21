from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.modules.coupons.schemas import CouponIn, CouponOut, CouponUpdate
from app.modules.coupons.service import CouponService

admin_router = APIRouter(
    prefix="/admin/coupons", tags=["admin-coupons"],
    dependencies=[Depends(require_admin)],
)


@admin_router.get("", response_model=list[CouponOut])
async def list_coupons(db: AsyncSession = Depends(get_db)):
    return await CouponService(db).list_all()


@admin_router.post("", response_model=CouponOut, status_code=status.HTTP_201_CREATED)
async def create_coupon(data: CouponIn, db: AsyncSession = Depends(get_db)):
    c = await CouponService(db).create(data)
    await db.commit()
    return c


@admin_router.patch("/{coupon_id}", response_model=CouponOut)
async def update_coupon(coupon_id: int, data: CouponUpdate, db: AsyncSession = Depends(get_db)):
    c = await CouponService(db).update(coupon_id, data)
    await db.commit()
    return c


@admin_router.delete("/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_coupon(coupon_id: int, db: AsyncSession = Depends(get_db)):
    await CouponService(db).delete(coupon_id)
    await db.commit()
