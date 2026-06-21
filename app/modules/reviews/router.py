from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require_admin
from app.modules.reviews.schemas import ReviewIn, ReviewOut, ReviewUpdate
from app.modules.reviews.service import ReviewService

public_router = APIRouter(tags=["reviews"])
admin_router = APIRouter(
    prefix="/admin/reviews", tags=["admin-reviews"],
    dependencies=[Depends(require_admin)],
)


@public_router.get("/products/{product_id}/reviews", response_model=list[ReviewOut])
async def list_reviews(product_id: int, db: AsyncSession = Depends(get_db)):
    return await ReviewService(db).list_for_product(product_id)


@public_router.post(
    "/products/{product_id}/reviews", response_model=ReviewOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_review(
    product_id: int,
    data: ReviewIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    r = await ReviewService(db).create(user.id, product_id, data)
    await db.commit()
    return r


@public_router.patch("/reviews/{review_id}", response_model=ReviewOut)
async def update_review(
    review_id: int,
    data: ReviewUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    r = await ReviewService(db).update(user.id, review_id, data)
    await db.commit()
    return r


@public_router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await ReviewService(db).delete(user.id, review_id, user.is_admin)
    await db.commit()


@admin_router.patch("/{review_id}/approve", response_model=ReviewOut)
async def approve_review(review_id: int, db: AsyncSession = Depends(get_db)):
    r = await ReviewService(db).set_approval(review_id, True)
    await db.commit()
    return r


@admin_router.patch("/{review_id}/reject", response_model=ReviewOut)
async def reject_review(review_id: int, db: AsyncSession = Depends(get_db)):
    r = await ReviewService(db).set_approval(review_id, False)
    await db.commit()
    return r
