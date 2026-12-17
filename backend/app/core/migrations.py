"""
Automatische Datenbank-Migrationen

Führt beim Start die SQL-Dateien aus ``backend/migrations/`` aus, die noch
nicht angewendet wurden. Angewendete Dateien stehen in ``schema_migrations``.

Ablauf:
- Leere Datenbank: Schema aus den SQLAlchemy-Modellen anlegen, alle
  vorhandenen Migrationsdateien als angewendet eintragen (die Modelle
  enthalten deren Stand bereits).
- Bestehende Datenbank ohne ``schema_migrations`` (Installationen, die bisher
  manuell migriert wurden): als Stand ``BASELINE_VERSION`` übernehmen. Das
  setzt voraus, dass alle Migrationen bis dahin manuell gelaufen sind; ist das
  erkennbar nicht der Fall, bricht der Start mit einer Anleitung ab.
- Danach: alle ausstehenden Dateien in Namensreihenfolge, jede in einer
  eigenen Transaktion zusammen mit ihrem Eintrag in ``schema_migrations``.

Auf PostgreSQL verhindert ein Advisory Lock, dass zwei Prozesse gleichzeitig
migrieren. Abschalten mit ``AUTO_MIGRATE=false``.
"""

import logging
from pathlib import Path
from typing import List, Optional

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection, Engine

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"

# Stand, den bestehende (bisher manuell migrierte) Installationen haben müssen
BASELINE_VERSION = "008"
# Tabelle, die es ab BASELINE_VERSION gibt (Plausibilitätsprüfung)
BASELINE_MARKER_TABLE = "absence_messages"

# Beliebige, feste Kennung für pg_advisory_lock
_LOCK_ID = 470_812_008


class MigrationError(RuntimeError):
    """Migrationen konnten nicht angewendet werden"""


def migration_files(directory: Path = MIGRATIONS_DIR) -> List[Path]:
    """
    Liefert die Migrationsdateien in Ausführungsreihenfolge

    Args:
        directory: Verzeichnis mit ``NNN_name.sql``-Dateien

    Returns:
        Nach Dateiname sortierte Liste
    """
    return sorted(p for p in directory.glob("*.sql") if p.name[:3].isdigit())


def _version(path: Path) -> str:
    """Versionsnummer einer Migrationsdatei (z.B. "009")"""
    return path.name.split("_", 1)[0]


def _ensure_table(conn: Connection) -> None:
    conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " version VARCHAR(20) PRIMARY KEY,"
            " filename VARCHAR(255) NOT NULL,"
            " applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        )
    )


def _record(conn: Connection, path: Path) -> None:
    conn.execute(
        text("INSERT INTO schema_migrations (version, filename) VALUES (:v, :f)"),
        {"v": _version(path), "f": path.name},
    )


def _run_script(conn: Connection, sql: str) -> None:
    """
    Führt eine SQL-Datei mit mehreren Anweisungen aus

    Direkt über den DBAPI-Cursor, ohne Parameter: so werden "%" und ":" im SQL
    nicht als Platzhalter gedeutet. Läuft in der Transaktion von ``conn``.
    """
    dbapi_conn = conn.connection.driver_connection
    if conn.dialect.name == "sqlite":
        # sqlite3 kann nur mit executescript mehrere Anweisungen ausführen
        dbapi_conn.executescript(sql)  # type: ignore[union-attr]
    else:
        dbapi_conn.cursor().execute(sql)  # type: ignore[union-attr]


def _bootstrap(conn: Connection, files: List[Path]) -> None:
    """Legt schema_migrations an und trägt den Ausgangsstand ein"""
    existing = set(inspect(conn).get_table_names())

    if "users" not in existing:
        # Leere Datenbank: Schema aus den Modellen, alles als angewendet
        from app.core.database import Base
        import app.models  # noqa: F401  (registriert alle Modelle)

        logger.info("Empty database: creating schema from models")
        Base.metadata.create_all(bind=conn)
        _ensure_table(conn)
        for path in files:
            _record(conn, path)
        return

    if BASELINE_MARKER_TABLE not in existing:
        raise MigrationError(
            "Bestehende Datenbank ohne Migrationsverwaltung, aber nicht auf Stand "
            f"{BASELINE_VERSION}. Bitte zuerst die Migrationen bis "
            f"{BASELINE_VERSION}_*.sql manuell ausführen (siehe DEPLOYMENT.md), "
            "dann neu starten."
        )

    logger.info(f"Existing database: adopting migrations up to {BASELINE_VERSION}")
    _ensure_table(conn)
    for path in files:
        if _version(path) <= BASELINE_VERSION:
            _record(conn, path)


def run_migrations(engine: Engine, directory: Optional[Path] = None) -> List[str]:
    """
    Wendet alle ausstehenden Migrationen an

    Args:
        engine: SQLAlchemy Engine
        directory: Migrationsverzeichnis (Standard: backend/migrations)

    Returns:
        Dateinamen der in diesem Lauf ausgeführten Migrationen

    Raises:
        MigrationError: Wenn eine Migration fehlschlägt oder der Ausgangsstand
            unklar ist. Die fehlgeschlagene Migration wird zurückgerollt.
    """
    files = migration_files(directory or MIGRATIONS_DIR)
    is_postgres = engine.dialect.name == "postgresql"
    applied_now: List[str] = []

    with engine.connect() as lock_conn:
        if is_postgres:
            lock_conn.execute(text("SELECT pg_advisory_lock(:id)"), {"id": _LOCK_ID})
            lock_conn.commit()
        try:
            with engine.begin() as conn:
                if "schema_migrations" not in inspect(conn).get_table_names():
                    _bootstrap(conn, files)

            with engine.connect() as conn:
                rows = conn.execute(text("SELECT version FROM schema_migrations"))
                done = {row[0] for row in rows}

            for path in files:
                if _version(path) in done:
                    continue
                logger.info(f"Applying migration {path.name}")
                try:
                    with engine.begin() as conn:
                        _run_script(conn, path.read_text(encoding="utf-8"))
                        _record(conn, path)
                except Exception as e:
                    raise MigrationError(f"Migration {path.name} failed: {e}") from e
                applied_now.append(path.name)
        finally:
            if is_postgres:
                lock_conn.execute(
                    text("SELECT pg_advisory_unlock(:id)"), {"id": _LOCK_ID}
                )
                lock_conn.commit()

    if applied_now:
        logger.info(f"Applied {len(applied_now)} migration(s): {applied_now}")
    else:
        logger.info("Database schema is up to date")
    return applied_now
