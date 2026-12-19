"""doctor photos: kept in the database, so they survive on hosts without a permanent disk

Only adds. Photos already in backend/uploads/doctors keep working."""
from alembic import op
import sqlalchemy as sa

revision = "c9d0e1f2a3b4"
down_revision = "b8c9d0e1f2a3"
branch_labels = None
depends_on = None


def upgrade():
    if "doctor_photos" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("doctor_photos", sa.Column("name", sa.String(60), primary_key=True),
                        sa.Column("content_type", sa.String(40), nullable=False),
                        sa.Column("data", sa.LargeBinary(), nullable=False),
                        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade():
    op.drop_table("doctor_photos")
