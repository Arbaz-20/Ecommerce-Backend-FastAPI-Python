from datetime import datetime
from pydantic import BaseModel, ConfigDict


class WishlistItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    created_at: datetime
