from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.modules.cart.schemas import CartItemIn, CartItemUpdate, CartOut, CouponApplyIn
from app.modules.cart.service import CartService
from app.modules.coupons.service import CouponService

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartOut)
async def get_cart(
    user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return await CartService(db).get_view(user.id)


@router.post("/items", response_model=CartOut, status_code=status.HTTP_201_CREATED)
async def add_item(
    data: CartItemIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await CartService(db).add_item(user.id, data)
    await db.commit()
    return result


@router.patch("/items/{item_id}", response_model=CartOut)
async def update_item(
    item_id: int,
    data: CartItemUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await CartService(db).update_item(user.id, item_id, data)
    await db.commit()
    return result


@router.delete("/items/{item_id}", response_model=CartOut)
async def delete_item(
    item_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await CartService(db).remove_item(user.id, item_id)
    await db.commit()
    return result


@router.delete("", response_model=CartOut)
async def clear_cart(
    user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    result = await CartService(db).clear(user.id)
    await db.commit()
    return result


@router.post("/apply-coupon", response_model=CartOut)
async def apply_coupon(
    data: CouponApplyIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cart_svc = CartService(db)
    coupon_svc = CouponService(db)
    cart = await cart_svc._get_or_create(user.id)
    subtotal = await cart_svc.calculate_subtotal(cart)
    # validate (raises if invalid)
    await coupon_svc.validate(data.code, subtotal)
    await cart_svc.set_coupon(user.id, data.code)
    await db.commit()
    return await cart_svc.get_view(user.id)


@router.delete("/coupon", response_model=CartOut)
async def remove_coupon(
    user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    cart_svc = CartService(db)
    await cart_svc.set_coupon(user.id, None)
    await db.commit()
    return await cart_svc.get_view(user.id)
