from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.orders.models import Order


class OrderRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _q(self):
        return select(Order).options(
            selectinload(Order.items),
            selectinload(Order.events),
        )

    async def get(self, order_id: int) -> Order | None:
        result = await self.db.execute(self._q().where(Order.id == order_id))
        return result.scalars().unique().one_or_none()

    async def list_for_user(
        self, user_id: int, offset: int = 0, limit: int = 20
    ) -> tuple[list[Order], int]:
        stmt = (
            self._q().where(Order.user_id == user_id)
            .order_by(Order.placed_at.desc()).offset(offset).limit(limit)
        )
        total = (await self.db.execute(
            select(func.count()).select_from(Order).where(Order.user_id == user_id)
        )).scalar_one()
        items = list((await self.db.execute(stmt)).scalars().unique().all())
        return items, total

    async def list_all(
        self, status: str | None = None, offset: int = 0, limit: int = 20
    ) -> tuple[list[Order], int]:
        stmt = self._q().order_by(Order.placed_at.desc()).offset(offset).limit(limit)
        count_stmt = select(func.count()).select_from(Order)
        if status:
            stmt = stmt.where(Order.status == status)
            count_stmt = count_stmt.where(Order.status == status)
        items = list((await self.db.execute(stmt)).scalars().unique().all())
        total = (await self.db.execute(count_stmt)).scalar_one()
        return items, total

    async def add(self, order: Order) -> Order:
        self.db.add(order)
        await self.db.flush()
        await self.db.refresh(order)
        return order
