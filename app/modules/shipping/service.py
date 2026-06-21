from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.modules.shipping.models import ShippingMethod


class ShippingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_methods(self) -> list[ShippingMethod]:
        result = await self.db.execute(
            select(ShippingMethod).where(ShippingMethod.is_active == True)  # noqa: E712
        )
        return list(result.scalars().all())

    async def get_method(self, method_id: int) -> ShippingMethod:
        m = await self.db.get(ShippingMethod, method_id)
        if not m or not m.is_active:
            raise NotFoundError("Shipping method", method_id)
        return m

    async def calculate(
        self, subtotal: Decimal, item_count: int, method_id: int
    ) -> dict:
        method = await self.get_method(method_id)
        shipping = (method.base_cost + method.per_item_cost * item_count).quantize(Decimal("0.01"))
        tax = (subtotal * Decimal(str(settings.SHIPPING_TAX_RATE))).quantize(Decimal("0.01"))
        return {
            "subtotal": subtotal,
            "shipping_total": shipping,
            "tax_total": tax,
            "grand_total": (subtotal + shipping + tax).quantize(Decimal("0.01")),
        }
