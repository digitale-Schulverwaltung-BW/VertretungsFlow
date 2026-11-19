"""
Unit Tests für AbsenceRevisionService

Getestet:
- revise_absence() - Berechtigung, Änderungen, Benachrichtigung ab APPROVED
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

from fastapi import HTTPException

from app.models.models import AbsenceStatus, MessageKind, UserRole
from app.schemas.schemas import AbsenceRevision, LessonRevision
from app.services.absence_revision_service import AbsenceRevisionService


def make_lesson(lesson_id=10, notes=None, can_be_canceled=False):
    lesson = Mock()
    lesson.id = lesson_id
    lesson.date = datetime(2026, 3, 12)
    lesson.period = 3
    lesson.end_period = 4
    lesson.subject = "Mathe"
    lesson.class_name = "10a"
    lesson.notes = notes
    lesson.can_be_canceled = can_be_canceled
    return lesson


def make_absence(status=AbsenceStatus.APPROVED, lessons=None, admin_notes=None):
    absence = Mock()
    absence.id = 1
    absence.teacher_id = 1
    absence.status = status
    absence.admin_notes = admin_notes
    absence.affected_lessons = lessons if lessons is not None else [make_lesson()]
    return absence


def make_db(absence):
    db = Mock()
    q = Mock()
    q.options.return_value = q
    q.filter.return_value = q
    q.first.return_value = absence
    db.query.return_value = q
    return db


def make_user(role=UserRole.TEACHER, user_id=1):
    user = Mock()
    user.id = user_id
    user.role = role
    return user


@pytest.fixture
def service():
    return AbsenceRevisionService()


@pytest.fixture
def notify():
    with patch(
        "app.services.absence_revision_service.absence_notification_service"
    ) as n:
        n.send_changed_notification = AsyncMock()
        yield n


@pytest.fixture(autouse=True)
def no_audit():
    with patch("app.services.absence_revision_service.audit_log"):
        yield


@pytest.mark.asyncio
async def test_404_when_absence_missing(service, notify):
    with pytest.raises(HTTPException) as exc:
        await service.revise_absence(
            1, AbsenceRevision(), make_user(), make_db(None), Mock()
        )
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_403_for_other_teacher(service, notify):
    db = make_db(make_absence())
    with pytest.raises(HTTPException) as exc:
        await service.revise_absence(
            1, AbsenceRevision(), make_user(user_id=99), db, Mock()
        )
    assert exc.value.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [AbsenceStatus.COMPLETED, AbsenceStatus.REJECTED])
async def test_403_for_closed_absence(service, notify, status):
    db = make_db(make_absence(status=status))
    with pytest.raises(HTTPException) as exc:
        await service.revise_absence(1, AbsenceRevision(), make_user(), db, Mock())
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_404_for_unknown_lesson(service, notify):
    db = make_db(make_absence())
    revision = AbsenceRevision(lessons=[LessonRevision(id=999, notes="x")])
    with pytest.raises(HTTPException) as exc:
        await service.revise_absence(1, revision, make_user(), db, Mock())
    assert exc.value.status_code == 404
    db.rollback.assert_called_once()


@pytest.mark.asyncio
async def test_no_change_no_commit_no_mail(service, notify):
    absence = make_absence(lessons=[make_lesson(notes="gleich")])
    db = make_db(absence)
    revision = AbsenceRevision(lessons=[LessonRevision(id=10, notes="gleich")])

    await service.revise_absence(1, revision, make_user(), db, Mock())

    db.commit.assert_not_called()
    notify.send_changed_notification.assert_not_called()


@pytest.mark.asyncio
async def test_submitted_change_is_saved_but_nobody_notified(service, notify):
    absence = make_absence(status=AbsenceStatus.SUBMITTED)
    db = make_db(absence)
    revision = AbsenceRevision(
        lessons=[LessonRevision(id=10, notes="Aufgaben im Moodle")]
    )

    await service.revise_absence(1, revision, make_user(), db, Mock())

    assert absence.affected_lessons[0].notes == "Aufgaben im Moodle"
    db.commit.assert_called_once()
    db.add.assert_not_called()
    notify.send_changed_notification.assert_not_called()


@pytest.mark.asyncio
async def test_approved_change_by_teacher_notifies_and_logs(service, notify):
    absence = make_absence(status=AbsenceStatus.APPROVED)
    db = make_db(absence)
    revision = AbsenceRevision(
        admin_notes="Neu",
        lessons=[LessonRevision(id=10, notes="Aufgaben", can_be_canceled=True)],
    )

    await service.revise_absence(1, revision, make_user(), db, Mock())

    lesson = absence.affected_lessons[0]
    assert lesson.notes == "Aufgaben"
    assert lesson.can_be_canceled is True
    assert absence.admin_notes == "Neu"

    message = db.add.call_args[0][0]
    assert message.kind == MessageKind.CHANGE
    assert "Bemerkungen" in message.body
    assert "12.03.2026, Std. 3-4 (Mathe, 10a)" in message.body
    assert "Kann entfallen: Ja" in message.body

    notify.send_changed_notification.assert_awaited_once()
    assert notify.send_changed_notification.call_args[0][1] == message.body


@pytest.mark.asyncio
async def test_planner_change_is_not_announced(service, notify):
    absence = make_absence(status=AbsenceStatus.APPROVED)
    db = make_db(absence)
    revision = AbsenceRevision(lessons=[LessonRevision(id=10, notes="Planer-Notiz")])

    await service.revise_absence(
        1, revision, make_user(UserRole.PLANNER, user_id=5), db, Mock()
    )

    assert absence.affected_lessons[0].notes == "Planer-Notiz"
    db.commit.assert_called_once()
    db.add.assert_not_called()
    notify.send_changed_notification.assert_not_called()


@pytest.mark.asyncio
async def test_notes_can_be_cleared(service, notify):
    absence = make_absence(lessons=[make_lesson(notes="alt")])
    db = make_db(absence)
    revision = AbsenceRevision(lessons=[LessonRevision(id=10, notes="")])

    await service.revise_absence(1, revision, make_user(), db, Mock())

    assert absence.affected_lessons[0].notes is None
    assert "(leer)" in db.add.call_args[0][0].body
