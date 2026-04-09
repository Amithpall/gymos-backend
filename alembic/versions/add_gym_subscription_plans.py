"""Add gym_subscription_plans table

Revision ID: add_gym_subscription_plans
Revises: add_notifications
Create Date: 2026-04-02

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'add_gym_subscription_plans'
down_revision = 'add_notifications'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'gym_subscription_plans',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('duration_days', sa.Integer(), nullable=False),
        sa.Column('price', sa.Float(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('features', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_gym_subscription_plans_name', 'gym_subscription_plans', ['name'])
    op.create_index('ix_gym_subscription_plans_is_active', 'gym_subscription_plans', ['is_active'])


def downgrade():
    op.drop_index('ix_gym_subscription_plans_is_active', table_name='gym_subscription_plans')
    op.drop_index('ix_gym_subscription_plans_name', table_name='gym_subscription_plans')
    op.drop_table('gym_subscription_plans')