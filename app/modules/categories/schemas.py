from pydantic import BaseModel, ConfigDict, Field


class CategoryIn(BaseModel):
    parent_id: int | None = None
    name: str = Field(min_length=1, max_length=128)
    slug: str = Field(min_length=1, max_length=160, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    image_url: str | None = None
    sort_order: int = 0
    is_active: bool = True


class CategoryUpdate(BaseModel):
    parent_id: int | None = None
    name: str | None = Field(default=None, max_length=128)
    slug: str | None = Field(default=None, max_length=160, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    image_url: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    parent_id: int | None
    name: str
    slug: str
    description: str | None
    image_url: str | None
    sort_order: int
    is_active: bool


class CategoryNode(CategoryOut):
    children: list["CategoryNode"] = []


CategoryNode.model_rebuild()
