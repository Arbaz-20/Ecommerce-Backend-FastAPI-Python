import asyncio
import logging
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.workers.celery_app import celery_app

log = logging.getLogger("app.workers")


def _sync_engine():
    return create_async_engine(settings.database_url, pool_pre_ping=True)


@celery_app.task(name="app.workers.tasks.send_order_confirmation")
def send_order_confirmation(order_id: int) -> None:
    # Stand-in for real email integration.
    log.info("order_confirmation_email", extra={"order_id": order_id})


@celery_app.task(name="app.workers.tasks.send_status_update")
def send_status_update(order_id: int, new_status: str) -> None:
    log.info("order_status_email", extra={"order_id": order_id, "status": new_status})


@celery_app.task(name="app.workers.tasks.sweep_expired_reservations")
def sweep_expired_reservations() -> int:
    async def _run() -> int:
        engine = _sync_engine()
        Session = async_sessionmaker(engine, expire_on_commit=False)
        async with Session() as db:
            from app.modules.inventory.service import InventoryService
            svc = InventoryService(db)
            n = await svc.sweep_expired()
            await db.commit()
        await engine.dispose()
        return n

    try:
        n = asyncio.run(_run())
        log.info("sweep_done", extra={"released": n})
        return n
    except Exception:
        log.exception("sweep_failed")
        return 0
