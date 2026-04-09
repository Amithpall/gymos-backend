"""Add phone and city columns to gyms table

Revision ID: add_gym_phone_city
Revises: 5c3aa6a505fc
Create Date: 2026-03-19 17:30:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'add_gym_phone_city'
down_revision = '5c3aa6a505fc'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add phone column to gyms table
    op.add_column('gyms', sa.Column('phone', sa.String(length=50), nullable=True))
    # Add city column to gyms table
    op.add_column('gyms', sa.Column('city', sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column('gyms', 'city')
    op.drop_column('gyms', 'phone')
