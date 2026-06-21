from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class CartItemIn(BaseModel):
    variant_id: int
    quantity: int = Field(ge=1, le=999)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=999)


class CartItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    variant_id: int
    quantity: int
    unit_price_snapshot: Decimal
    line_total: Decimal = Decimal("0")


class CouponApplyIn(BaseModel):
    code: str = Field(min_length=1, max_length=64)


class CartOut(BaseModel):
    id: int
    items: list[CartItemOut]
    subtotal: Decimal
    coupon_code: str | None = None
    discount_total: Decimal = Decimal("0")
