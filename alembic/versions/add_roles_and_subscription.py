"""Add subscription fields, trainer link, diet plans, progress photos, subscription requests

Revision ID: add_roles_sub
Revises: add_member_code
Create Date: 2026-04-02
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = 'add_roles_sub'
down_revision = 'add_member_code'
branch_labels = None
depends_on = None


def upgrade():
    # Add subscription fields to gyms table
    try:
        op.add_column('gyms', sa.Column('subscription_status', sa.String(50), server_default='trial'))
        op.add_column('gyms', sa.Column('trial_end', sa.DateTime(timezone=True), nullable=True))
        op.add_column('gyms', sa.Column('subscription_expiry', sa.DateTime(timezone=True), nullable=True))
    except Exception:
        pass

    # Add trainer_user_id to members table
    try:
        op.add_column('members', sa.Column('trainer_user_id', sa.Integer(), nullable=True))
        op.create_foreign_key('fk_members_trainer_user', 'members', 'users', ['trainer_user_id'], ['id'], ondelete='SET NULL')
    except Exception:
        pass

    # Create diet_plans table
    try:
        op.create_table('diet_plans',
            sa.Column('id', sa.Integer(), primary_key=True, index=True),
            sa.Column('gym_id', sa.Integer(), sa.ForeignKey('gyms.id', ondelete='CASCADE'), nullable=False),
            sa.Column('member_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='CASCADE'), nullable=False),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
            sa.Column('title', sa.String(255), nullable=False),
            sa.Column('meals', sa.Text(), nullable=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('is_active', sa.Boolean(), server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
    except Exception:
        pass

    # Create progress_photos table
    try:
        op.create_table('progress_photos',
            sa.Column('id', sa.Integer(), primary_key=True, index=True),
            sa.Column('gym_id', sa.Integer(), sa.ForeignKey('gyms.id', ondelete='CASCADE'), nullable=False),
            sa.Column('member_id', sa.Integer(), sa.ForeignKey('members.id', ondelete='CASCADE'), nullable=False),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
            sa.Column('photo_url', sa.String(1000), nullable=False),
            sa.Column('caption', sa.String(255), nullable=True),
            sa.Column('taken_date', sa.Date(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
    except Exception:
        pass

    # Create gym_subscription_requests table
    try:
        op.create_table('gym_subscription_requests',
            sa.Column('id', sa.Integer(), primary_key=True, index=True),
            sa.Column('gym_id', sa.Integer(), sa.ForeignKey('gyms.id', ondelete='CASCADE'), nullable=False),
            sa.Column('amount', sa.Float(), nullable=False),
            sa.Column('status', sa.String(50), server_default='pending'),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('approved_by', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        )
    except Exception:
        pass


def downgrade():
    try:
        op.drop_table('gym_subscription_requests')
        op.drop_table('progress_photos')
        op.drop_table('diet_plans')
        op.drop_constraint('fk_members_trainer_user', 'members', type_='foreignkey')
        op.drop_column('members', 'trainer_user_id')
        op.drop_column('gyms', 'subscription_expiry')
        op.drop_column('gyms', 'trial_end')
        op.drop_column('gyms', 'subscription_status')
    except Exception:
        pass
