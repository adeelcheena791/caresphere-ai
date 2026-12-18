"""source freshness/version, document url/date, query category/reason, doctor updated_at"""
from alembic import op
import sqlalchemy as sa
revision = "e5f6a7b8c9d0"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None
def upgrade():
    op.add_column("medical_sources", sa.Column("version", sa.String(40), server_default="v1"))
    op.add_column("medical_sources", sa.Column("quality_tier", sa.String(20), server_default="reviewed"))
    op.add_column("medical_sources", sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("documents", sa.Column("source_url", sa.Text(), server_default=""))
    op.add_column("documents", sa.Column("published_date", sa.String(40), server_default=""))
    op.add_column("rag_query_logs", sa.Column("category", sa.String(40), server_default="health_education"))
    op.add_column("rag_query_logs", sa.Column("failure_reason", sa.String(80), server_default=""))
    op.add_column("doctor_profiles", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
def downgrade():
    for tbl, col in [("doctor_profiles","updated_at"),("rag_query_logs","failure_reason"),
                     ("rag_query_logs","category"),("documents","published_date"),
                     ("documents","source_url"),("medical_sources","last_checked_at"),
                     ("medical_sources","quality_tier"),("medical_sources","version")]:
        op.drop_column(tbl, col)
