from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.modules.categories.models import Category
from app.modules.categories.repository import CategoryRepository
from app.modules.categories.schemas import CategoryIn, CategoryNode, CategoryUpdate


class CategoryService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CategoryRepository(db)

    async def tree(self, active_only: bool = True) -> list[CategoryNode]:
        cats = await self.repo.list_all(active_only=active_only)
        by_parent: dict[int | None, list[Category]] = {}
        for c in cats:
            by_parent.setdefault(c.parent_id, []).append(c)

        def build(parent_id: int | None) -> list[CategoryNode]:
            return [
                CategoryNode(
                    **{
                        "id": c.id, "parent_id": c.parent_id, "name": c.name,
                        "slug": c.slug, "description": c.description,
                        "image_url": c.image_url, "sort_order": c.sort_order,
                        "is_active": c.is_active,
                    },
                    children=build(c.id),
                )
                for c in by_parent.get(parent_id, [])
            ]

        return build(None)

    async def get_by_slug(self, slug: str) -> Category:
        cat = await self.repo.get_by_slug(slug)
        if not cat:
            raise NotFoundError("Category", slug)
        return cat

    async def get(self, category_id: int) -> Category:
        cat = await self.repo.get(category_id)
        if not cat:
            raise NotFoundError("Category", category_id)
        return cat

    async def create(self, data: CategoryIn) -> Category:
        if await self.repo.get_by_slug(data.slug):
            raise ConflictError("Slug already exists")
        if data.parent_id and not await self.repo.get(data.parent_id):
            raise ValidationError("Parent category not found")
        return await self.repo.create(Category(**data.model_dump()))

    async def update(self, category_id: int, data: CategoryUpdate) -> Category:
        cat = await self.get(category_id)
        updates = data.model_dump(exclude_unset=True)
        if "slug" in updates and updates["slug"] != cat.slug:
            if await self.repo.get_by_slug(updates["slug"]):
                raise ConflictError("Slug already exists")
        if "parent_id" in updates and updates["parent_id"]:
            if updates["parent_id"] == category_id:
                raise ValidationError("Category cannot be its own parent")
            if not await self.repo.get(updates["parent_id"]):
                raise ValidationError("Parent category not found")
        for k, v in updates.items():
            setattr(cat, k, v)
        await self.db.flush()
        await self.db.refresh(cat)
        return cat

    async def delete(self, category_id: int) -> None:
        cat = await self.get(category_id)
        await self.repo.delete(cat)
