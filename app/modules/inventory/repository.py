from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import StockItem, StockReservation


class StockRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_for_update(self, variant_id: int) -> StockItem | None:
        result = await self.db.execute(
            select(StockItem).where(StockItem.variant_id == variant_id).with_for_update()
        )
        return result.scalar_one_or_none()

    async def get(self, variant_id: int) -> StockItem | None:
        return await self.db.get(StockItem, variant_id)

    async def list_all(self) -> list[StockItem]:
        result = await self.db.execute(select(StockItem))
        return list(result.scalars().all())


class ReservationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, res: StockReservation) -> StockReservation:
        self.db.add(res)
        await self.db.flush()
        await self.db.refresh(res)
        return res

    async def get(self, res_id: int) -> StockReservation | None:
        return await self.db.get(StockReservation, res_id)

    async def expired(self, now: datetime) -> list[StockReservation]:
        result = await self.db.execute(
            select(StockReservation).where(
                StockReservation.status == "held",
                StockReservation.expires_at < now,
            )
        )
        return list(result.scalars().all())

    async def mark_status_bulk(self, ids: list[int], status: str) -> None:
        if not ids:
            return
        await self.db.execute(
            update(StockReservation).where(StockReservation.id.in_(ids)).values(status=status)
        )
