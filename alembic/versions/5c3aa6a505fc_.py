"""empty message

Revision ID: 5c3aa6a505fc
Revises: 8a45ab7f1bf0
Create Date: 2026-03-14 21:12:27.781022

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5c3aa6a505fc'
down_revision: Union[str, None] = '8a45ab7f1bf0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
