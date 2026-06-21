from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class StockItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    variant_id: int
    on_hand: int
    reserved: int
    updated_at: datetime


class StockAdjustIn(BaseModel):
    on_hand: int = Field(ge=0)
    note: str | None = Field(default=None, max_length=255)
