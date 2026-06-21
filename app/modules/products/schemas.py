from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class VariantIn(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    price: Decimal = Field(ge=Decimal("0"))
    attributes: dict | None = None
    initial_stock: int = Field(default=0, ge=0)


class VariantUpdate(BaseModel):
    sku: str | None = Field(default=None, max_length=64)
    name: str | None = Field(default=None, max_length=255)
    price: Decimal | None = Field(default=None, ge=Decimal("0"))
    attributes: dict | None = None


class VariantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    name: str
    price: Decimal
    attributes: dict | None


class ImageIn(BaseModel):
    url: str = Field(min_length=1, max_length=512)
    alt: str | None = Field(default=None, max_length=255)
    sort_order: int = 0


class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    url: str
    alt: str | None
    sort_order: int


class ProductIn(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=280, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    base_price: Decimal = Field(ge=Decimal("0"))
    is_active: bool = True


class ProductUpdate(BaseModel):
    category_id: int | None = None
    name: str | None = Field(default=None, max_length=255)
    slug: str | None = Field(default=None, max_length=280, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    base_price: Decimal | None = Field(default=None, ge=Decimal("0"))
    is_active: bool | None = None


class ProductSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_id: int
    name: str
    slug: str
    base_price: Decimal
    is_active: bool
    avg_rating: Decimal
    review_count: int
    primary_image: str | None = None


class ProductOut(ProductSummary):
    description: str | None
    created_at: datetime
    variants: list[VariantOut] = []
    images: list[ImageOut] = []
