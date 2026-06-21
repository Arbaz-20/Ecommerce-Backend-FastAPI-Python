from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CouponIn(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    type: str = Field(pattern=r"^(percent|fixed)$")
    value: Decimal = Field(gt=Decimal("0"))
    min_subtotal: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    max_uses: int | None = Field(default=None, ge=1)
    is_active: bool = True

    @field_validator("value")
    @classmethod
    def _check_percent(cls, v, info):
        t = info.data.get("type")
        if t == "percent" and v > Decimal("100"):
            raise ValueError("percent value must be <= 100")
        return v


class CouponUpdate(BaseModel):
    type: str | None = Field(default=None, pattern=r"^(percent|fixed)$")
    value: Decimal | None = Field(default=None, gt=Decimal("0"))
    min_subtotal: Decimal | None = Field(default=None, ge=Decimal("0"))
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    max_uses: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class CouponOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    type: str
    value: Decimal
    min_subtotal: Decimal
    starts_at: datetime | None
    ends_at: datetime | None
    max_uses: int | None
    uses_count: int
    is_active: bool
