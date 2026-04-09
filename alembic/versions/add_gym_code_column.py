"""Add gym_code column to gyms table.

Revision ID: add_gym_code
Revises: 
Create Date: 2026-03-18
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'add_gym_code'
down_revision = 'add_gym_phone_city'
branch_labels = None
depends_on = None


def upgrade():
    """Add gym_code column to gyms table."""
    # Check if column exists first
    conn = op.get_bind()
    result = conn.execute(sa.text(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = DATABASE() "
        "AND table_name = 'gyms' AND column_name = 'gym_code'"
    ))
    if not result.fetchone():
        op.add_column('gyms', sa.Column('gym_code', sa.String(10), nullable=True))
        # Create unique index for gym_code
        op.create_index('ix_gyms_gym_code', 'gyms', ['gym_code'], unique=True)


def downgrade():
    """Remove gym_code column from gyms table."""
    op.drop_index('ix_gyms_gym_code', 'gyms')
    op.drop_column('gyms', 'gym_code')
