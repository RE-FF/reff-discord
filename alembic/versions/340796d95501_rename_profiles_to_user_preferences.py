"""rename profiles to user_preferences

Revision ID: 340796d95501
Revises: fc0f2532256c
Create Date: 2024-06-07 13:55:47.161380

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "340796d95501"
down_revision: Union[str, None] = "fc0f2532256c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table("profiles", "user_preferences")


def downgrade() -> None:
    op.rename_table("user_preferences", "profiles")
