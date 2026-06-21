from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.inventory.models import StockItem, StockReservation
from app.modules.inventory.repository import ReservationRepository, StockRepository
from app.modules.inventory.schemas import StockAdjustIn


class InventoryService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.stock = StockRepository(db)
        self.reservations = ReservationRepository(db)

    async def available(self, variant_id: int) -> int:
        item = await self.stock.get(variant_id)
        if not item:
            return 0
        return max(0, item.on_hand - item.reserved)

    async def reserve(
        self, variant_id: int, quantity: int, ttl_minutes: int = 10,
        order_id: int | None = None,
    ) -> StockReservation:
        item = await self.stock.get_for_update(variant_id)
        if not item:
            raise NotFoundError("Stock item", variant_id)
        if item.on_hand - item.reserved < quantity:
            raise ConflictError(
                "Insufficient stock",
                {"variant_id": variant_id, "available": item.on_hand - item.reserved,
                 "requested": quantity},
            )
        item.reserved += quantity
        res = StockReservation(
            variant_id=variant_id,
            quantity=quantity,
            order_id=order_id,
            status="held",
            expires_at=datetime.utcnow() + timedelta(minutes=ttl_minutes),
        )
        return await self.reservations.create(res)

    async def commit(self, reservation_id: int) -> None:
        res = await self.reservations.get(reservation_id)
        if not res:
            raise NotFoundError("Reservation", reservation_id)
        if res.status != "held":
            return
        item = await self.stock.get_for_update(res.variant_id)
        if item:
            item.on_hand -= res.quantity
            item.reserved -= res.quantity
        res.status = "committed"
        await self.db.flush()

    async def release(self, reservation_id: int) -> None:
        res = await self.reservations.get(reservation_id)
        if not res:
            return
        if res.status != "held":
            return
        item = await self.stock.get_for_update(res.variant_id)
        if item:
            item.reserved = max(0, item.reserved - res.quantity)
        res.status = "released"
        await self.db.flush()

    async def sweep_expired(self) -> int:
        expired = await self.reservations.expired(datetime.utcnow())
        for r in expired:
            await self.release(r.id)
        return len(expired)

    async def adjust(self, variant_id: int, data: StockAdjustIn) -> StockItem:
        item = await self.stock.get(variant_id)
        if not item:
            item = StockItem(variant_id=variant_id, on_hand=data.on_hand, reserved=0)
            self.db.add(item)
        else:
            item.on_hand = data.on_hand
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def list_all(self) -> list[StockItem]:
        return await self.stock.list_all()
