from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.modules.inventory.schemas import StockAdjustIn, StockItemOut
from app.modules.inventory.service import InventoryService

admin_router = APIRouter(
    prefix="/admin/inventory", tags=["admin-inventory"],
    dependencies=[Depends(require_admin)],
)


@admin_router.get("", response_model=list[StockItemOut])
async def list_stock(db: AsyncSession = Depends(get_db)):
    return await InventoryService(db).list_all()


@admin_router.patch("/{variant_id}", response_model=StockItemOut)
async def adjust_stock(variant_id: int, data: StockAdjustIn, db: AsyncSession = Depends(get_db)):
    item = await InventoryService(db).adjust(variant_id, data)
    await db.commit()
    return item
