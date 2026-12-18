"""health diary: a daily check-in table, and what each medicine contains

Only adds. Each part is skipped when it is already there."""
from alembic import op
import sqlalchemy as sa

revision = "b8c9d0e1f2a3"
down_revision = "a7b8c9d0e1f2"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    if "daily_checkins" not in inspector.get_table_names():
        op.create_table(
            "daily_checkins", sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("day", sa.String(10), nullable=False),
            sa.Column("mood", sa.Integer()), sa.Column("sleep_hours", sa.Float()),
            sa.Column("water_glasses", sa.Integer()), sa.Column("steps", sa.Integer()), sa.Column("pain", sa.Integer()),
            sa.Column("symptoms", sa.JSON(), nullable=False),
            sa.Column("note", sa.String(300), nullable=False, server_default=""),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("user_id", "day", name="uq_daily_checkins_day"))
    if "ingredients" not in {c["name"] for c in inspector.get_columns("medications")}:
        with op.batch_alter_table("medications") as table:
            table.add_column(sa.Column("ingredients", sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table("medications") as table:
        table.drop_column("ingredients")
    op.drop_table("daily_checkins")
