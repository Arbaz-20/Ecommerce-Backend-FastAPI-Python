from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.modules.orders.models import Order, OrderItem
from app.modules.products.repository import ProductRepository
from app.modules.reviews.models import Review
from app.modules.reviews.schemas import ReviewIn, ReviewUpdate


class ReviewService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.products = ProductRepository(db)

    async def list_for_product(self, product_id: int) -> list[Review]:
        result = await self.db.execute(
            select(Review).where(
                Review.product_id == product_id, Review.is_approved == True  # noqa: E712
            ).order_by(Review.created_at.desc())
        )
        return list(result.scalars().all())

    async def can_review(self, user_id: int, product_id: int) -> bool:
        result = await self.db.execute(
            select(func.count()).select_from(Order).join(OrderItem).where(
                Order.user_id == user_id,
                Order.status == "delivered",
                OrderItem.product_id == product_id,
            )
        )
        return result.scalar_one() > 0

    async def create(self, user_id: int, product_id: int, data: ReviewIn) -> Review:
        if not await self.products.get(product_id):
            raise NotFoundError("Product", product_id)
        existing = (await self.db.execute(
            select(Review).where(
                Review.product_id == product_id, Review.user_id == user_id
            )
        )).scalar_one_or_none()
        if existing:
            raise ConflictError("You already reviewed this product")
        if not await self.can_review(user_id, product_id):
            raise ValidationError("You can only review products you have purchased and received")
        review = Review(
            product_id=product_id, user_id=user_id,
            rating=data.rating, title=data.title, body=data.body, is_approved=True,
        )
        self.db.add(review)
        await self.db.flush()
        await self.db.refresh(review)
        await self._recompute_stats(product_id)
        return review

    async def update(self, user_id: int, review_id: int, data: ReviewUpdate) -> Review:
        review = await self.db.get(Review, review_id)
        if not review:
            raise NotFoundError("Review", review_id)
        if review.user_id != user_id:
            raise ForbiddenError("You can only edit your own reviews")
        for k, v in data.model_dump(exclude_unset=True).items():
            setattr(review, k, v)
        await self.db.flush()
        await self.db.refresh(review)
        await self._recompute_stats(review.product_id)
        return review

    async def delete(self, user_id: int, review_id: int, is_admin: bool) -> None:
        review = await self.db.get(Review, review_id)
        if not review:
            raise NotFoundError("Review", review_id)
        if review.user_id != user_id and not is_admin:
            raise ForbiddenError("You can only delete your own reviews")
        product_id = review.product_id
        await self.db.delete(review)
        await self.db.flush()
        await self._recompute_stats(product_id)

    async def set_approval(self, review_id: int, approved: bool) -> Review:
        review = await self.db.get(Review, review_id)
        if not review:
            raise NotFoundError("Review", review_id)
        review.is_approved = approved
        await self.db.flush()
        await self.db.refresh(review)
        await self._recompute_stats(review.product_id)
        return review

    async def _recompute_stats(self, product_id: int) -> None:
        result = await self.db.execute(
            select(func.avg(Review.rating), func.count()).where(
                Review.product_id == product_id, Review.is_approved == True  # noqa: E712
            )
        )
        avg, count = result.one()
        product = await self.products.get(product_id)
        if product:
            product.avg_rating = Decimal(str(round(avg or 0, 2)))
            product.review_count = int(count or 0)
            await self.db.flush()
