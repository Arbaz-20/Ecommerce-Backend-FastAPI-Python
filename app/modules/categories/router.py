from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.modules.categories.schemas import (
    CategoryIn, CategoryNode, CategoryOut, CategoryUpdate
)
from app.modules.categories.service import CategoryService

public_router = APIRouter(prefix="/categories", tags=["categories"])
admin_router = APIRouter(
    prefix="/admin/categories", tags=["admin-categories"],
    dependencies=[Depends(require_admin)],
)


@public_router.get("", response_model=list[CategoryNode])
async def list_categories(db: AsyncSession = Depends(get_db)):
    return await CategoryService(db).tree(active_only=True)


@public_router.get("/{slug}", response_model=CategoryOut)
async def get_category(slug: str, db: AsyncSession = Depends(get_db)):
    return await CategoryService(db).get_by_slug(slug)


@admin_router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
async def admin_create(data: CategoryIn, db: AsyncSession = Depends(get_db)):
    result = await CategoryService(db).create(data)
    await db.commit()
    return result


@admin_router.patch("/{category_id}", response_model=CategoryOut)
async def admin_update(category_id: int, data: CategoryUpdate, db: AsyncSession = Depends(get_db)):
    result = await CategoryService(db).update(category_id, data)
    await db.commit()
    return result


@admin_router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete(category_id: int, db: AsyncSession = Depends(get_db)):
    await CategoryService(db).delete(category_id)
    await db.commit()
