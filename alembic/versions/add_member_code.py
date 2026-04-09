"""Add member_code column to members table

Revision ID: add_member_code
Revises: remove_member_id_add_gym_code
Create Date: 2026-04-02
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = 'add_member_code'
down_revision = 'remove_member_id_add_gym_code'
branch_labels = None
depends_on = None


def upgrade():
    # Add member_code column to members table
    try:
        op.add_column('members', sa.Column('member_code', sa.String(6), nullable=True))
        op.create_index('ix_members_member_code', 'members', ['member_code'])
    except Exception:
        # Column or index might already exist
        pass


def downgrade():
    # Remove member_code column
    try:
        op.drop_index('ix_members_member_code', table_name='members')
        op.drop_column('members', 'member_code')
    except Exception:
        pass
