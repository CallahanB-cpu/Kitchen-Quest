"""Store authoritative results and deduplicate retried attempt submissions."""
from alembic import op
import sqlalchemy as sa

revision = "c82a45f019e3"
down_revision = "b7d2e4f19a60"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("seed_history", sa.Column("seed_key", sa.String(100), primary_key=True))
    op.execute("INSERT INTO seed_history (seed_key) SELECT 'default_challenges' WHERE EXISTS (SELECT 1 FROM challenges)")
    with op.batch_alter_table("attempts") as batch:
        batch.add_column(sa.Column("request_hash", sa.String(64), nullable=True))
        batch.add_column(sa.Column("result_json", sa.Text(), nullable=True))
        batch.create_unique_constraint("uq_attempt_user_request", ["user_id", "request_hash"])


def downgrade():
    with op.batch_alter_table("attempts") as batch:
        batch.drop_constraint("uq_attempt_user_request", type_="unique")
        batch.drop_column("result_json")
        batch.drop_column("request_hash")
    op.drop_table("seed_history")
