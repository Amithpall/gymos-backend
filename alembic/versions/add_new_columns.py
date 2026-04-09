"""Add new columns for member_id, gym_code, visit tracking

Revision ID: add_new_columns
Revises: 
Create Date: 2026-03-18

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = 'add_new_columns'
down_revision = 'add_gym_code'
branch_labels = None
depends_on = None


def upgrade():
    # Add gym_code to gyms table
    op.add_column('gyms', sa.Column('gym_code', sa.String(10), nullable=True))
    
    # Add member_id, visit_count, last_visit_date to members table
    op.add_column('members', sa.Column('member_id', sa.String(10), nullable=True))
    op.add_column('members', sa.Column('visit_count', sa.Integer(), nullable=True, server_default='0'))
    op.add_column('members', sa.Column('last_visit_date', sa.Date(), nullable=True))
    
    # Create unique indexes
    op.create_index('ix_gyms_gym_code', 'gyms', ['gym_code'], unique=True)
    op.create_index('ix_members_member_id', 'members', ['member_id'], unique=True)


def downgrade():
    op.drop_index('ix_members_member_id', table_name='members')
    op.drop_index('ix_gyms_gym_code', table_name='gyms')
    op.drop_column('members', 'last_visit_date')
    op.drop_column('members', 'visit_count')
    op.drop_column('members', 'member_id')
    op.drop_column('gyms', 'gym_code')
