from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.modules.cart.service import CartService
from app.modules.shipping.schemas import ShippingMethodOut, ShippingQuoteIn, ShippingQuoteOut
from app.modules.shipping.service import ShippingService

router = APIRouter(prefix="/shipping", tags=["shipping"])


@router.get("/methods", response_model=list[ShippingMethodOut])
async def list_methods(db: AsyncSession = Depends(get_db)):
    return await ShippingService(db).list_methods()


@router.post("/quote", response_model=ShippingQuoteOut)
async def quote(
    data: ShippingQuoteIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cart_svc = CartService(db)
    cart = await cart_svc._get_or_create(user.id)
    subtotal = await cart_svc.calculate_subtotal(cart)
    item_count = sum(i.quantity for i in cart.items)
    result = await ShippingService(db).calculate(subtotal, item_count, data.shipping_method_id)
    return ShippingQuoteOut(**result)
