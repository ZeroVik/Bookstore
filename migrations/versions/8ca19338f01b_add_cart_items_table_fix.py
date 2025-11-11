from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "8ca19338f01b"
down_revision = "4025525c31e0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create cart_items table safely."""
    op.create_table(
        "cart_items",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="CASCADE")),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("total_price", sa.Float(), nullable=False, server_default="0.0"),
    )


def downgrade() -> None:
    """Drop cart_items table if rollback."""
    op.drop_table("cart_items")
