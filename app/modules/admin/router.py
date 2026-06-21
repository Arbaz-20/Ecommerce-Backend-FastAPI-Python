from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.modules.admin.service import AdminService

router = APIRouter(
    prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)],
)


@router.get("/dashboard")
async def dashboard(db: AsyncSession = Depends(get_db)):
    return await AdminService(db).dashboard()


@router.get("/reports/sales")
async def sales_report(
    frm: datetime = Query(..., alias="from"),
    to: datetime = Query(...),
    db: AsyncSession = Depends(get_db),
):
    return await AdminService(db).sales_report(frm, to)


@router.get("/reports/low-stock")
async def low_stock(
    threshold: int = Query(5, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await AdminService(db).low_stock(threshold)
