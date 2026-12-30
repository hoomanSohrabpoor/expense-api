"""link expenses to users and add token versions

Revision ID: 5b7e2f9a1c4d
Revises: 2d03668316a7
Create Date: 2026-12-30 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5b7e2f9a1c4d'
down_revision: Union[str, Sequence[str], None] = '2d03668316a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Every token carries this version; logout increases it to revoke older tokens.
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(
            sa.Column('token_version', sa.Integer(), nullable=False, server_default='0')
        )

    # Expenses created before login was required have no owner and no user can reach
    # them, so they are removed before user_id becomes required.
    op.execute('DELETE FROM expenses WHERE user_id IS NULL')

    # batch_alter_table lets SQLite change a column too (it rebuilds the table).
    with op.batch_alter_table('expenses') as batch_op:
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=False)
        batch_op.create_index(op.f('ix_expenses_user_id'), ['user_id'])


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('expenses') as batch_op:
        batch_op.drop_index(op.f('ix_expenses_user_id'))
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=True)

    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column('token_version')
