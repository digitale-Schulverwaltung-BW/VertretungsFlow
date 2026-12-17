"""
Tests for app/core/migrations.py

Die Logik läuft gegen SQLite mit eigenen Migrationsdateien. Der Test gegen die
echten Migrationen braucht PostgreSQL (JSONB, Enums) und läuft nur, wenn
TEST_POSTGRES_URL gesetzt ist (leere Wegwerf-Datenbank!).
"""

import os

import pytest
from sqlalchemy import create_engine, inspect, text

from app.core.migrations import (
    BASELINE_MARKER_TABLE,
    MigrationError,
    migration_files,
    run_migrations,
)


def _write(directory, name, sql):
    (directory / name).write_text(sql, encoding="utf-8")


def _versions(engine):
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT version FROM schema_migrations"))
        return sorted(row[0] for row in rows)


def _columns(engine, table):
    return {c["name"] for c in inspect(engine).get_columns(table)}


@pytest.fixture
def engine(tmp_path):
    return create_engine(f"sqlite:///{tmp_path / 'test.db'}")


@pytest.fixture
def migrations(tmp_path):
    directory = tmp_path / "migrations"
    directory.mkdir()
    _write(directory, "001_old.sql", "ALTER TABLE users ADD COLUMN old_col TEXT;")
    _write(directory, "008_baseline.sql", "SELECT 1;")
    _write(
        directory,
        "009_new.sql",
        "ALTER TABLE users ADD COLUMN new_col TEXT;\n"
        "UPDATE users SET new_col = 'x';",
    )
    _write(directory, "README.md", "keine Migration")
    return directory


def _existing_install(engine, with_marker=True):
    """Datenbank, die bisher manuell bis 008 migriert wurde"""
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY)"))
        conn.execute(text("INSERT INTO users (id) VALUES (1)"))
        if with_marker:
            conn.execute(text(f"CREATE TABLE {BASELINE_MARKER_TABLE} (id INTEGER)"))


class TestMigrationFiles:
    def test_only_numbered_sql_files_sorted(self, migrations):
        names = [p.name for p in migration_files(migrations)]
        assert names == ["001_old.sql", "008_baseline.sql", "009_new.sql"]


class TestExistingInstall:
    def test_adopts_baseline_and_applies_newer(self, engine, migrations):
        _existing_install(engine)

        applied = run_migrations(engine, migrations)

        assert applied == ["009_new.sql"]
        assert _versions(engine) == ["001", "008", "009"]
        # 001 wurde nicht erneut ausgeführt, 009 schon
        assert _columns(engine, "users") == {"id", "new_col"}

    def test_second_run_is_noop(self, engine, migrations):
        _existing_install(engine)
        run_migrations(engine, migrations)

        assert run_migrations(engine, migrations) == []

    def test_new_file_is_applied_on_next_run(self, engine, migrations):
        _existing_install(engine)
        run_migrations(engine, migrations)
        _write(migrations, "010_more.sql", "ALTER TABLE users ADD COLUMN c10 TEXT;")

        assert run_migrations(engine, migrations) == ["010_more.sql"]
        assert "c10" in _columns(engine, "users")

    def test_refuses_install_below_baseline(self, engine, migrations):
        _existing_install(engine, with_marker=False)

        with pytest.raises(MigrationError, match="nicht auf Stand 008"):
            run_migrations(engine, migrations)

    def test_failed_migration_is_not_recorded(self, engine, migrations):
        _existing_install(engine)
        _write(migrations, "010_broken.sql", "ALTER TABLE nope ADD COLUMN x TEXT;")

        with pytest.raises(MigrationError, match="010_broken.sql"):
            run_migrations(engine, migrations)

        assert "010" not in _versions(engine)
        # Was vorher erfolgreich war, bleibt eingetragen
        assert "009" in _versions(engine)


@pytest.mark.skipif(
    not os.getenv("TEST_POSTGRES_URL"), reason="needs TEST_POSTGRES_URL (PostgreSQL)"
)
class TestRealMigrationsOnPostgres:
    @pytest.fixture
    def pg(self):
        engine = create_engine(os.environ["TEST_POSTGRES_URL"])
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
        yield engine
        engine.dispose()

    def test_empty_database_gets_full_schema(self, pg):
        assert run_migrations(pg) == []
        tables = set(inspect(pg).get_table_names())
        assert {"users", "absences", "absence_messages"} <= tables
        assert "notifications" not in tables
        assert "last_seen_at" in _columns(pg, "users")
        assert _versions(pg) == [p.name[:3] for p in migration_files()]

    def test_existing_install_at_baseline_gets_new_migrations(self, pg):
        from app.core.database import Base
        import app.models  # noqa: F401

        # Stand 008 nachbauen: ohne last_seen_at, mit notifications-Tabelle
        Base.metadata.create_all(bind=pg)
        with pg.begin() as conn:
            conn.execute(text("ALTER TABLE users DROP COLUMN last_seen_at"))
            conn.execute(text("CREATE TABLE notifications (id SERIAL PRIMARY KEY)"))
            conn.execute(text("INSERT INTO users (username) VALUES ('alt')"))

        applied = run_migrations(pg)

        assert applied == ["009_drop_notifications.sql", "010_add_user_last_seen.sql"]
        assert "notifications" not in inspect(pg).get_table_names()
        with pg.connect() as conn:
            seen = conn.execute(text("SELECT last_seen_at FROM users")).scalar()
        assert seen is not None
