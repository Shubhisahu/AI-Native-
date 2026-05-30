"""Initial async SQLAlchemy schema.

Run `python -m backbone.db.seed` in local development to create tables directly, or wire this
module into Alembic in production. RLS is enabled by the model bootstrap.
"""

revision = "001_initial"
down_revision = None


def upgrade() -> None:
    # TODO(next-engineer): Replace metadata bootstrap with generated Alembic operations
    # once migration review is part of CI.
    pass


def downgrade() -> None:
    pass

