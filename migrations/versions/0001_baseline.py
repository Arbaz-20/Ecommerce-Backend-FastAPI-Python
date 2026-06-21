"""baseline schema

Revision ID: 0001
Revises:
Create Date: 2026-06-21

This baseline migration creates every table from the SQLAlchemy metadata.
Subsequent schema changes get their own revisions generated via
`alembic revision --autogenerate -m "..."`.
"""
from alembic import op

from app.core.db import Base

# Import every module's models so Base.metadata is complete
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


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
