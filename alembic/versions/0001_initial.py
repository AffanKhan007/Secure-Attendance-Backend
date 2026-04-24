"""Initial schema."""

from sqlalchemy.orm import Session

from alembic import op
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.bootstrap import seed_reference_data

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    session = Session(bind=bind)
    try:
        seed_reference_data(session)
    finally:
        session.close()


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
