"""health readings, medications, feedback, message metadata and indexes

Only adds tables, one column and indexes. Nothing existing is changed or removed.
Each step is skipped when it is already there, because the seed scripts may have
created the new tables first."""
from alembic import op
import sqlalchemy as sa

revision = "f6a7b8c9d0e1"
down_revision = "e5f6a7b8c9d0"
branch_labels = None
depends_on = None

INDEXES = [
    ("ix_conversations_user_created", "conversations", ["user_id", "created_at"]),
    ("ix_messages_conversation_created", "messages", ["conversation_id", "created_at"]),
    ("ix_rag_query_logs_created_at", "rag_query_logs", ["created_at"]),
    ("ix_doctor_profiles_status", "doctor_profiles", ["status"]),
    ("ix_health_readings_user_kind_time", "health_readings", ["user_id", "kind", "measured_at"]),
    ("ix_medications_user_id", "medications", ["user_id"]),
    ("ix_message_feedback_user_id", "message_feedback", ["user_id"]),
]


def _id():
    return sa.Column("id", sa.String(36), primary_key=True)


def _link(name, target, **kw):
    return sa.Column(name, sa.String(36), sa.ForeignKey(target, ondelete="CASCADE"), nullable=False, **kw)


def _created():
    return sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)


def upgrade():
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "meta_json" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("messages")}:
        op.add_column("messages", sa.Column("meta_json", sa.JSON(), nullable=True))
    if "health_readings" not in existing:
        op.create_table("health_readings", _id(), _link("user_id", "users.id"),
            sa.Column("kind", sa.String(30), nullable=False),
            sa.Column("value", sa.Double(), nullable=False),
            sa.Column("value2", sa.Double(), nullable=True),
            sa.Column("unit", sa.String(20), nullable=False),
            sa.Column("note", sa.String(300), nullable=False, server_default=""),
            sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False), _created())
    if "medications" not in existing:
        op.create_table("medications", _id(), _link("user_id", "users.id"),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("instructions", sa.String(300), nullable=False, server_default=""),
            sa.Column("times", sa.JSON(), nullable=False),
            sa.Column("start_date", sa.String(10), nullable=False, server_default=""),
            sa.Column("end_date", sa.String(10), nullable=False, server_default=""), _created())
    if "medication_logs" not in existing:
        op.create_table("medication_logs", _id(), _link("medication_id", "medications.id"),
            sa.Column("day", sa.String(10), nullable=False),
            sa.Column("time", sa.String(5), nullable=False),
            sa.Column("status", sa.String(10), nullable=False), _created(),
            sa.UniqueConstraint("medication_id", "day", "time", name="uq_medication_logs_slot"))
    if "message_feedback" not in existing:
        op.create_table("message_feedback", _id(), _link("message_id", "messages.id", unique=True),
            _link("user_id", "users.id"),
            sa.Column("helpful", sa.Boolean(), nullable=False),
            sa.Column("comment", sa.String(500), nullable=False, server_default=""), _created())
    for name, table, columns in INDEXES:
        if name not in {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(table)}:
            op.create_index(name, table, columns)


def downgrade():
    for name, table, _ in INDEXES[:4]:
        op.drop_index(name, table_name=table)
    for table in ("message_feedback", "medication_logs", "medications", "health_readings"):
        op.drop_table(table)
    op.drop_column("messages", "meta_json")
