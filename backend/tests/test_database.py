from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from backend.app.database import build_engine


def test_render_style_postgresql_url_uses_psycopg_v3():
    engine = build_engine("postgresql://user:pass@db.example.test/mitra")
    try:
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()


def test_legacy_postgres_url_uses_psycopg_v3():
    engine = build_engine("postgres://user:pass@db.example.test/mitra")
    try:
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()


def test_initial_alembic_migration_creates_application_schema(tmp_path, monkeypatch):
    database_url = f"sqlite:///{(tmp_path / 'migrated.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(Path.cwd() / "alembic.ini"))

    command.upgrade(config, "head")

    engine = build_engine(database_url)
    try:
        inspector = inspect(engine)
        assert {"alembic_version", "predictions", "treatments"} <= set(
            inspector.get_table_names()
        )
        assert "ix_treatments_disease_name" in {
            index["name"] for index in inspector.get_indexes("treatments")
        }
    finally:
        engine.dispose()
