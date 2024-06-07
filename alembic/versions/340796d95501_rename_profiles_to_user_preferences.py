"""rename profiles to user_preferences

Revision ID: 340796d95501
Revises: 459b37e12f54
Create Date: 2024-06-07 13:55:47.161380

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "340796d95501"
down_revision: Union[str, None] = "459b37e12f54"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table("profiles", "user_preferences")


def downgrade() -> None:
    op.rename_table("user_preferences", "profiles")
