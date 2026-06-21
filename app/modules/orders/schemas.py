from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.modules.shipping.schemas import AddressIn


class CheckoutIn(BaseModel):
    shipping_method_id: int
    shipping_address: AddressIn


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    variant_id: int
    product_id: int
    product_name_snapshot: str
    variant_name_snapshot: str
    sku_snapshot: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    from_status: str | None
    to_status: str
    note: str | None
    created_at: datetime


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    status: str
    subtotal: Decimal
    discount_total: Decimal
    shipping_total: Decimal
    tax_total: Decimal
    grand_total: Decimal
    shipping_address: dict
    coupon_code: str | None
    shipping_method_id: int | None
    placed_at: datetime
    items: list[OrderItemOut] = []
    events: list[OrderEventOut] = []


class StatusUpdateIn(BaseModel):
    status: str = Field(pattern=r"^(processing|shipped|delivered|cancelled|refunded)$")
    note: str | None = Field(default=None, max_length=255)
