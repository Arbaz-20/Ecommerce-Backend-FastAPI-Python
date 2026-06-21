from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

from app.core.config import settings
from app.core.db import Base

# Import all models so Base.metadata is populated
from app.modules.users import models as _users  # noqa: F401
from app.modules.categories import models as _cat  # noqa: F401
from app.modules.products import models as _prod  # noqa: F401
from app.modules.inventory import models as _inv  # noqa: F401
from app.modules.cart import models as _cart  # noqa: F401
from app.modules.coupons import models as _coup  # noqa: F401
from app.modules.wishlist import models as _wish  # noqa: F401
from app.modules.orders import models as _ord  # noqa: F401
from app.modules.payments import models as _pay  # noqa: F401
from app.modules.shipping import models as _ship  # noqa: F401
from app.modules.reviews import models as _rev  # noqa: F401

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

# Override URL with our settings (sync driver for Alembic)
config.set_main_option("sqlalchemy.url", settings.database_url_sync)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url, target_metadata=target_metadata, literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
