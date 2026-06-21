from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ShippingMethodOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    base_cost: Decimal
    per_item_cost: Decimal
    is_active: bool


class AddressIn(BaseModel):
    line1: str
    line2: str | None = None
    city: str
    state: str
    postal_code: str
    country: str


class ShippingQuoteIn(BaseModel):
    shipping_method_id: int
    address: AddressIn


class ShippingQuoteOut(BaseModel):
    subtotal: Decimal
    shipping_total: Decimal
    tax_total: Decimal
    grand_total: Decimal
