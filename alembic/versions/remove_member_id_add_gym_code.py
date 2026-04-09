"""Remove member_id from members table and add gym_code to gyms table

Revision ID: remove_member_id_add_gym_code
Revises: add_new_columns
Create Date: 2026-03-27

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers
revision = 'remove_member_id_add_gym_code'
down_revision = 'add_new_columns'
branch_labels = None
depends_on = None


def upgrade():
    # Drop the member_id column from members table
    try:
        op.drop_index('ix_members_member_id', table_name='members')
    except:
        pass
    
    try:
        op.drop_column('members', 'member_id')
    except:
        pass
    
    # Add gym_code to gyms table if it doesn't exist
    try:
        op.add_column('gyms', sa.Column('gym_code', sa.String(10), nullable=True, unique=True))
        op.create_index('ix_gyms_gym_code', 'gyms', ['gym_code'], unique=True)
    except:
        # Column might already exist
        pass


def downgrade():
    # Add back member_id column
    try:
        op.add_column('members', sa.Column('member_id', sa.String(20), nullable=True))
        op.create_index('ix_members_member_id', 'members', ['member_id'], unique=True)
    except:
        pass
    
    # Remove gym_code
    try:
        op.drop_index('ix_gyms_gym_code', table_name='gyms')
        op.drop_column('gyms', 'gym_code')
    except:
        pass
