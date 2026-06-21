from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require_admin
from app.core.pagination import Page, PageParams
from app.modules.orders.schemas import CheckoutIn, OrderOut, StatusUpdateIn
from app.modules.orders.service import OrderService
from app.workers import tasks as worker_tasks

customer_router = APIRouter(tags=["orders"])
admin_router = APIRouter(
    prefix="/admin/orders", tags=["admin-orders"],
    dependencies=[Depends(require_admin)],
)


@customer_router.post("/checkout", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def checkout(
    data: CheckoutIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = OrderService(db)
    order = await svc.checkout(user.id, data)
    await db.commit()
    try:
        worker_tasks.send_order_confirmation.delay(order.id)
    except Exception:
        pass  # Celery may not be reachable in some envs; non-critical
    return order


@customer_router.get("/orders", response_model=Page[OrderOut])
async def list_orders(
    page: PageParams = Depends(),
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await OrderService(db).list_mine(user.id, page.offset, page.size)
    return Page.build(items, total, page)


@customer_router.get("/orders/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await OrderService(db).get_for_user(user.id, order_id)


@customer_router.post("/orders/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(
    order_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    order = await OrderService(db).cancel(user.id, order_id)
    await db.commit()
    return order


@admin_router.get("", response_model=Page[OrderOut])
async def admin_list_orders(
    page: PageParams = Depends(),
    status_filter: str | None = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
):
    items, total = await OrderService(db).repo.list_all(status_filter, page.offset, page.size)
    return Page.build(items, total, page)


@admin_router.patch("/{order_id}/status", response_model=OrderOut)
async def admin_update_status(
    order_id: int, data: StatusUpdateIn, db: AsyncSession = Depends(get_db)
):
    order = await OrderService(db).update_status(order_id, data)
    await db.commit()
    return order
