"""
Tests for user_cleanup_service.py and the last-seen tracking in auth.py

Der Aufräum-Service läuft gegen eine echte SQLite-Datenbank (nur die
benötigten Tabellen), damit die EXISTS-Abfragen wirklich geprüft werden.
"""

from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.auth import _touch_last_seen
from app.core.database import Base
from app.models.models import Absence, AbsenceMessage, MessageKind, User
from app.services.user_cleanup_service import UserCleanupService

OLD = datetime.utcnow() - timedelta(days=200)
RECENT = datetime.utcnow() - timedelta(days=5)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    tables = [User.__table__, Absence.__table__, AbsenceMessage.__table__]
    Base.metadata.create_all(engine, tables=tables)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def _user(db, username, last_seen_at):
    user = User(username=username, email=f"{username}@x.de", last_seen_at=last_seen_at)
    db.add(user)
    db.commit()
    return user


def _absence(db, teacher, approved_by=None):
    absence = Absence(
        teacher_id=teacher.id,
        approved_by=approved_by.id if approved_by else None,
        reason="training",
        start_date=datetime(2026, 12, 1),
        end_date=datetime(2026, 12, 1),
        start_period=1,
        end_period=2,
    )
    db.add(absence)
    db.commit()
    return absence


def _usernames(db):
    return {u.username for u in db.query(User).all()}


class TestCleanupInactiveUsers:
    def test_deletes_inactive_user_without_references(self, db):
        _user(db, "gone", OLD)
        result = UserCleanupService().cleanup_inactive_users(db, retention_days=90)
        assert result == {"deleted_users": 1}
        assert _usernames(db) == set()

    def test_keeps_recently_seen_user(self, db):
        _user(db, "active", RECENT)
        UserCleanupService().cleanup_inactive_users(db, retention_days=90)
        assert _usernames(db) == {"active"}

    def test_keeps_user_without_last_seen(self, db):
        _user(db, "unknown", None)
        UserCleanupService().cleanup_inactive_users(db, retention_days=90)
        assert _usernames(db) == {"unknown"}

    def test_keeps_teacher_with_absence(self, db):
        teacher = _user(db, "teacher", OLD)
        _absence(db, teacher)
        UserCleanupService().cleanup_inactive_users(db, retention_days=90)
        assert _usernames(db) == {"teacher"}

    def test_keeps_approver_of_absence(self, db):
        teacher = _user(db, "teacher", RECENT)
        approver = _user(db, "approver", OLD)
        _absence(db, teacher, approved_by=approver)
        UserCleanupService().cleanup_inactive_users(db, retention_days=90)
        assert _usernames(db) == {"teacher", "approver"}

    def test_keeps_message_author(self, db):
        teacher = _user(db, "teacher", RECENT)
        author = _user(db, "author", OLD)
        absence = _absence(db, teacher)
        db.add(
            AbsenceMessage(
                absence_id=absence.id,
                author_id=author.id,
                kind=MessageKind.INQUIRY,
                body="Rückfrage",
            )
        )
        db.commit()
        UserCleanupService().cleanup_inactive_users(db, retention_days=90)
        assert _usernames(db) == {"teacher", "author"}

    def test_disabled_with_non_positive_retention(self, db):
        _user(db, "gone", OLD)
        result = UserCleanupService().cleanup_inactive_users(db, retention_days=0)
        assert result == {"deleted_users": 0}
        assert _usernames(db) == {"gone"}


class TestTouchLastSeen:
    def test_sets_last_seen_when_missing(self):
        user, db = Mock(last_seen_at=None), Mock()
        _touch_last_seen(user, db)
        assert user.last_seen_at is not None
        db.commit.assert_called_once()

    def test_updates_once_per_day(self):
        user, db = Mock(last_seen_at=OLD), Mock()
        _touch_last_seen(user, db)
        assert user.last_seen_at.date() == datetime.utcnow().date()
        db.commit.assert_called_once()

    def test_no_write_when_already_seen_today(self):
        today = datetime.utcnow()
        user, db = Mock(last_seen_at=today), Mock()
        _touch_last_seen(user, db)
        assert user.last_seen_at == today
        db.commit.assert_not_called()
