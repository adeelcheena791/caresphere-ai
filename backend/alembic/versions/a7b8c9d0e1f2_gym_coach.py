"""gym coach: one training plan per user and a workout diary

Only adds two tables. Each is skipped when it is already there."""
from alembic import op
import sqlalchemy as sa

revision = "a7b8c9d0e1f2"
down_revision = "f6a7b8c9d0e1"
branch_labels = None
depends_on = None


def _user(**kw):
    return sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, **kw)


def _time(name):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False)


def upgrade():
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "fitness_plans" not in existing:
        op.create_table("fitness_plans", sa.Column("id", sa.String(36), primary_key=True), _user(unique=True),
            sa.Column("answers", sa.JSON(), nullable=False),
            sa.Column("plan", sa.JSON(), nullable=False), _time("created_at"), _time("updated_at"))
    if "workout_logs" not in existing:
        op.create_table("workout_logs", sa.Column("id", sa.String(36), primary_key=True), _user(),
            sa.Column("day", sa.String(10), nullable=False),
            sa.Column("title", sa.String(80), nullable=False, server_default=""),
            sa.Column("minutes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("feeling", sa.String(10), nullable=False, server_default="good"),
            sa.Column("exercises", sa.JSON(), nullable=False),
            sa.Column("note", sa.String(300), nullable=False, server_default=""), _time("created_at"),
            sa.UniqueConstraint("user_id", "day", name="uq_workout_logs_day"))


def downgrade():
    op.drop_table("workout_logs")
    op.drop_table("fitness_plans")
