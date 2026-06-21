from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.modules.wishlist.schemas import WishlistItemOut
from app.modules.wishlist.service import WishlistService

router = APIRouter(prefix="/wishlist", tags=["wishlist"])


@router.get("", response_model=list[WishlistItemOut])
async def list_wishlist(
    user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return await WishlistService(db).list_for_user(user.id)


@router.post(
    "/{product_id}", response_model=WishlistItemOut, status_code=status.HTTP_201_CREATED
)
async def add_to_wishlist(
    product_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    item = await WishlistService(db).add(user.id, product_id)
    await db.commit()
    return item


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_wishlist(
    product_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await WishlistService(db).remove(user.id, product_id)
    await db.commit()
