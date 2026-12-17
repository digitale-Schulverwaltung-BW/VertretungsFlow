#!/usr/bin/env python3
"""
Database initialization script

Legt das Schema an bzw. bringt es auf den neuesten Stand. Macht dasselbe wie
der Backend-Start (siehe app/core/migrations.py) und ist nur nötig, wenn
AUTO_MIGRATE=false gesetzt ist.
"""
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.append(str(Path(__file__).parent.parent))

from app.core.database import engine  # noqa: E402
from app.core.migrations import run_migrations  # noqa: E402


def init_db():
    """Initialize or upgrade the database schema"""
    applied = run_migrations(engine)
    print(f"Database schema up to date ({len(applied)} migration(s) applied)")


if __name__ == "__main__":
    init_db()
