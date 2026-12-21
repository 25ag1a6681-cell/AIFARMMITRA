"""Create prediction and treatment tables."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "predictions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("predicted_class", sa.String(length=100), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("probabilities", sa.JSON(), nullable=True),
        sa.Column("uncertainty_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "treatments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("disease_name", sa.String(length=100), nullable=False),
        sa.Column("crop_applicability", sa.String(length=200), nullable=False),
        sa.Column("product_name", sa.String(length=200), nullable=True),
        sa.Column("active_ingredient", sa.String(length=200), nullable=True),
        sa.Column("formulation_concentration", sa.String(length=200), nullable=True),
        sa.Column("verified_dosage", sa.String(length=500), nullable=True),
        sa.Column("application_method", sa.Text(), nullable=True),
        sa.Column("application_timing", sa.Text(), nullable=True),
        sa.Column("safety_precautions", sa.Text(), nullable=True),
        sa.Column("pre_harvest_interval", sa.String(length=200), nullable=True),
        sa.Column("official_source", sa.Text(), nullable=True),
        sa.Column("expert_verified", sa.Boolean(), nullable=False),
        sa.Column("verification_date", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_treatments_disease_name",
        "treatments",
        ["disease_name"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_treatments_disease_name", table_name="treatments")
    op.drop_table("treatments")
    op.drop_table("predictions")
