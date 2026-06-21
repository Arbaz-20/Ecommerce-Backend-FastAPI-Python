from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    provider: str
    provider_ref: str
    status: str
    amount: Decimal
    created_at: datetime
