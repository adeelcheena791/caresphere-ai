"""doctor profiles + chunk page number"""
from alembic import op
import sqlalchemy as sa
revision = "d4e5f6a7b8c9"
down_revision = "c61c251c9620"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("doctor_profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("specialty", sa.String(160), server_default=""),
        sa.Column("qualifications", sa.String(300), server_default=""),
        sa.Column("university", sa.String(300), server_default=""),
        sa.Column("experience_years", sa.Integer(), server_default="0"),
        sa.Column("languages", sa.String(300), server_default=""),
        sa.Column("city", sa.String(120), server_default=""),
        sa.Column("country", sa.String(120), server_default="Pakistan"),
        sa.Column("clinic", sa.String(300), server_default=""),
        sa.Column("mobile", sa.String(40), server_default=""),
        sa.Column("whatsapp", sa.String(40), server_default=""),
        sa.Column("registration", sa.String(120), server_default=""),
        sa.Column("bio", sa.Text(), server_default=""),
        sa.Column("photo_url", sa.Text(), server_default=""),
        sa.Column("status", sa.String(20), server_default="pending"),
        sa.Column("submitted_by", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)))
    op.add_column("chunks", sa.Column("page_number", sa.Integer(), nullable=True))
def downgrade():
    op.drop_column("chunks", "page_number")
    op.drop_table("doctor_profiles")
