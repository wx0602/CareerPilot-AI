from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Engine


BACKEND_DIR = Path(__file__).resolve().parents[2]
POSTGRES_MIGRATION_LOCK_ID = 0x4341524545525049


def upgrade_database(engine: Engine) -> None:
    """Upgrade the configured database while serializing serverless cold starts."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))

    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(
                text("SELECT pg_advisory_xact_lock(:lock_id)"),
                {"lock_id": POSTGRES_MIGRATION_LOCK_ID},
            )
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
