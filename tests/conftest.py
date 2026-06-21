import asyncio
import os
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

# Use test DB before importing app
os.environ.setdefault("DB_NAME", os.environ.get("DB_NAME_TEST", "ecommerce_test"))

from app.core.config import settings  # noqa: E402
from app.core.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def engine():
    eng = create_async_engine(settings.database_url, pool_pre_ping=True)
    async with eng.begin() as conn:
        # Import all models to register metadata
        from app.modules.users import models as _u  # noqa: F401
        from app.modules.categories import models as _c  # noqa: F401
        from app.modules.products import models as _p  # noqa: F401
        from app.modules.inventory import models as _i  # noqa: F401
        from app.modules.cart import models as _ct  # noqa: F401
        from app.modules.coupons import models as _co  # noqa: F401
        from app.modules.wishlist import models as _w  # noqa: F401
        from app.modules.orders import models as _o  # noqa: F401
        from app.modules.payments import models as _pay  # noqa: F401
        from app.modules.shipping import models as _s  # noqa: F401
        from app.modules.reviews import models as _r  # noqa: F401
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def db(engine):
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(engine):
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _override_get_db():
        async with Session() as session:
            try:
                yield session
            finally:
                await session.close()

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
