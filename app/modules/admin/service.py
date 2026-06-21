from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import StockItem
from app.modules.orders.models import Order
from app.modules.users.models import User


class AdminService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def dashboard(self) -> dict:
        now = datetime.utcnow()
        ranges = {"today": now - timedelta(days=1), "last_7d": now - timedelta(days=7),
                  "last_30d": now - timedelta(days=30)}
        sales: dict[str, Decimal] = {}
        for label, since in ranges.items():
            result = await self.db.execute(
                select(func.coalesce(func.sum(Order.grand_total), 0)).where(
                    Order.placed_at >= since,
                    Order.status.in_(("paid", "processing", "shipped", "delivered")),
                )
            )
            sales[label] = Decimal(str(result.scalar_one() or 0))

        pending = (await self.db.execute(
            select(func.count()).select_from(Order).where(Order.status == "pending")
        )).scalar_one()
        new_users = (await self.db.execute(
            select(func.count()).select_from(User).where(
                User.created_at >= now - timedelta(days=7)
            )
        )).scalar_one()
        low_stock = (await self.db.execute(
            select(func.count()).select_from(StockItem).where(
                (StockItem.on_hand - StockItem.reserved) < 5
            )
        )).scalar_one()

        return {
            "sales": sales,
            "pending_orders": pending,
            "new_users_7d": new_users,
            "low_stock_count": low_stock,
        }

    async def sales_report(self, frm: datetime, to: datetime) -> dict:
        result = await self.db.execute(
            select(
                func.coalesce(func.sum(Order.grand_total), 0),
                func.count(Order.id),
            ).where(
                Order.placed_at.between(frm, to),
                Order.status.in_(("paid", "processing", "shipped", "delivered")),
            )
        )
        total, count = result.one()
        return {"from": frm, "to": to, "total": Decimal(str(total or 0)), "orders": count}

    async def low_stock(self, threshold: int = 5) -> list[dict]:
        result = await self.db.execute(
            select(StockItem).where(
                (StockItem.on_hand - StockItem.reserved) < threshold
            )
        )
        return [
            {
                "variant_id": s.variant_id, "on_hand": s.on_hand,
                "reserved": s.reserved, "available": s.on_hand - s.reserved,
            }
            for s in result.scalars().all()
        ]
