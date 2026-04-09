"""Add upi columns to gym_subscription_plans

Revision ID: add_gym_subscription_plans_upi
Revises: add_gym_subscription_plans
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'add_gym_subscription_plans_upi'
down_revision = 'add_gym_subscription_plans'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('gym_subscription_plans', sa.Column('upi_id', sa.String(100), nullable=True))
    op.add_column('gym_subscription_plans', sa.Column('qr_code', sa.Text(), nullable=True))


def downgrade():
    op.drop_column('gym_subscription_plans', 'qr_code')
    op.drop_column('gym_subscription_plans', 'upi_id')