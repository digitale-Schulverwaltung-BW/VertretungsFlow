"""
Unit Tests für AbsenceMessageService

Getestet:
- list_messages() - Berechtigung
- post_message()  - Rückfrage (Planung) / Antwort (Lehrkraft), geschlossene Threads
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch

from fastapi import HTTPException

from app.models.models import AbsenceStatus, MessageKind, UserRole
from app.services.absence_message_service import AbsenceMessageService


def make_absence(status=AbsenceStatus.SUBMITTED):
    absence = Mock()
    absence.id = 1
    absence.teacher_id = 1
    absence.status = status
    return absence


def make_user(role=UserRole.TEACHER, user_id=1, email="a@schule.de"):
    user = Mock()
    user.id = user_id
    user.role = role
    user.email = email
    user.is_active = True
    return user


def make_db(absence, inquirers=None):
    """Erste Query: Absence (joinedload/filter/first), zweite: Inquirers (join/filter/distinct/all)"""
    db = Mock()
    abs_q = Mock()
    abs_q.options.return_value = abs_q
    abs_q.filter.return_value = abs_q
    abs_q.first.return_value = absence

    user_q = Mock()
    user_q.join.return_value = user_q
    user_q.filter.return_value = user_q
    user_q.distinct.return_value = user_q
    user_q.all.return_value = inquirers or []

    db.query.side_effect = [abs_q, user_q]
    return db


@pytest.fixture
def service():
    return AbsenceMessageService()


@pytest.fixture
def notify():
    with patch(
        "app.services.absence_message_service.absence_notification_service"
    ) as n:
        n.send_inquiry_notification = AsyncMock()
        n.send_reply_notification = AsyncMock()
        yield n


@pytest.fixture(autouse=True)
def no_audit():
    with patch("app.services.absence_message_service.audit_log"):
        yield


@pytest.mark.asyncio
async def test_planner_inquiry_notifies_teacher(service, notify):
    db = make_db(make_absence())
    planner = make_user(UserRole.PLANNER, user_id=5)

    message = await service.post_message(1, "Welche Klasse?", planner, db, Mock())

    assert message.kind == MessageKind.INQUIRY
    assert message.author_id == 5
    db.add.assert_called_once_with(message)
    db.commit.assert_called_once()
    notify.send_inquiry_notification.assert_awaited_once()
    notify.send_reply_notification.assert_not_called()


@pytest.mark.asyncio
async def test_dept_head_can_ask_on_approved_absence(service, notify):
    db = make_db(make_absence(AbsenceStatus.APPROVED))
    head = make_user(UserRole.DEPARTMENT_HEAD, user_id=6)

    message = await service.post_message(1, "Frage", head, db, Mock())

    assert message.kind == MessageKind.INQUIRY


@pytest.mark.asyncio
async def test_teacher_reply_notifies_inquirers(service, notify):
    planner = make_user(UserRole.PLANNER, user_id=5, email="planer@schule.de")
    db = make_db(make_absence(), inquirers=[planner])

    message = await service.post_message(1, "Antwort", make_user(), db, Mock())

    assert message.kind == MessageKind.REPLY
    notify.send_reply_notification.assert_awaited_once()
    assert notify.send_reply_notification.call_args[0][1] == ["planer@schule.de"]
    notify.send_inquiry_notification.assert_not_called()


@pytest.mark.asyncio
async def test_teacher_cannot_start_thread_without_inquiry(service, notify):
    db = make_db(make_absence(), inquirers=[])

    with pytest.raises(HTTPException) as exc:
        await service.post_message(1, "Hallo", make_user(), db, Mock())

    assert exc.value.status_code == 409
    db.add.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [AbsenceStatus.COMPLETED, AbsenceStatus.REJECTED])
async def test_closed_thread_returns_409(service, notify, status):
    db = make_db(make_absence(status))
    planner = make_user(UserRole.PLANNER, user_id=5)

    with pytest.raises(HTTPException) as exc:
        await service.post_message(1, "Frage", planner, db, Mock())

    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_other_teacher_gets_403(service, notify):
    db = make_db(make_absence())

    with pytest.raises(HTTPException) as exc:
        await service.post_message(1, "Hi", make_user(user_id=99), db, Mock())

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_404_when_absence_missing(service, notify):
    with pytest.raises(HTTPException) as exc:
        await service.post_message(1, "Hi", make_user(), make_db(None), Mock())

    assert exc.value.status_code == 404


def test_list_messages_403_for_other_teacher(service):
    db = make_db(make_absence())

    with pytest.raises(HTTPException) as exc:
        service.list_messages(1, make_user(user_id=99), db)

    assert exc.value.status_code == 403
