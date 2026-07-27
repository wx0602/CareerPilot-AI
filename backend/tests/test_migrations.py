from pathlib import Path

from sqlalchemy import inspect

from app.db.migrations import upgrade_database
from app.db.session import create_database_engine


def test_upgrade_database_applies_all_migrations(tmp_path: Path):
    engine = create_database_engine(f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}")

    upgrade_database(engine)

    inspector = inspect(engine)
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    assert {"nickname", "avatar_preset", "target_position", "career_stage"} <= user_columns
    engine.dispose()
