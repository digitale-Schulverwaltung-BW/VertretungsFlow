"""
Absence Revision Service
Teachers may adjust notes and cancel-flags of an open absence afterwards.
Date and times stay fixed (create a new absence instead).
"""

import logging
from typing import List, Optional, cast

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.audit import audit_log
from app.models.models import (
    Absence,
    AbsenceMessage,
    AbsenceStatus,
    AffectedLesson,
    MessageKind,
    User,
)
from app.schemas.schemas import AbsenceRevision, LessonRevision
from app.services.absence_notification_service import absence_notification_service
from app.services.permission_service import permission_service

logger = logging.getLogger(__name__)

_MAX_SNIPPET = 150


def _snippet(text: Optional[str]) -> str:
    """Shortens a value for the change summary; empty values become '(leer)'"""
    if not text or not text.strip():
        return "(leer)"
    text = text.strip().replace("\n", " ")
    if len(text) > _MAX_SNIPPET:
        text = text[: _MAX_SNIPPET - 1] + "…"
    return f"„{text}“"


def _lesson_label(lesson: AffectedLesson) -> str:
    """Human-readable label of a lesson, e.g. '12.03.2026, Std. 3-4 (Mathe, 10a)'"""
    period = str(lesson.period)
    if lesson.end_period and lesson.end_period != lesson.period:
        period = f"{lesson.period}-{lesson.end_period}"
    parts = [
        cast(Optional[str], lesson.subject),
        cast(Optional[str], lesson.class_name),
    ]
    details = ", ".join(p for p in parts if p)
    label = f"{lesson.date.strftime('%d.%m.%Y')}, Std. {period}"
    return f"{label} ({details})" if details else label


class AbsenceRevisionService:
    """Service for subsequent changes of an absence"""

    async def revise_absence(
        self,
        absence_id: int,
        revision: AbsenceRevision,
        current_user: User,
        db: Session,
        request: Request,
    ) -> Absence:
        """
        Applies notes/cancel-flag changes to an absence

        If the absence is already approved and the teacher made the change, the
        change is written to the message thread and dept heads, planners and
        admins are informed by email. Before approval nobody is notified.

        Args:
            absence_id: Absence ID
            revision: Requested changes (only fields that are set are applied)
            current_user: Current user
            db: Database session
            request: HTTP request (for audit logging)

        Returns:
            The updated absence

        Raises:
            HTTPException: 404 absence/lesson not found, 403 not allowed
        """
        absence = (
            db.query(Absence)
            .options(
                selectinload(Absence.affected_lessons),
                selectinload(Absence.attachments),
                joinedload(Absence.teacher),
            )
            .filter(Absence.id == absence_id)
            .first()
        )
        if not absence:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Absence not found"
            )

        if not permission_service.can_edit_absence(current_user, absence):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to edit this absence",
            )

        changes = self._apply_revision(absence, revision)
        if changes is None:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found"
            )

        if not changes:
            return absence

        summary = "\n".join(changes)
        notify = bool(
            absence.status == AbsenceStatus.APPROVED
            and current_user.id == absence.teacher_id
        )

        if notify:
            db.add(
                AbsenceMessage(
                    absence_id=absence_id,
                    author_id=current_user.id,
                    kind=MessageKind.CHANGE,
                    body=summary,
                )
            )

        db.commit()
        db.refresh(absence)

        audit_log(
            action="absence_revised",
            user_id=cast(int, current_user.id),
            resource_type="absence",
            resource_id=absence_id,
            details={"changes": len(changes), "notified": notify},
            request=request,
        )

        if notify:
            await absence_notification_service.send_changed_notification(
                absence, summary, db
            )

        return absence

    def _apply_revision(
        self, absence: Absence, revision: AbsenceRevision
    ) -> Optional[List[str]]:
        """
        Applies the requested changes to the (not yet committed) absence

        Args:
            absence: Absence with affected_lessons loaded
            revision: Requested changes

        Returns:
            Human-readable list of changes, or None if a lesson does not belong
            to the absence
        """
        changes: List[str] = []

        if "admin_notes" in revision.model_fields_set:
            old_notes = cast(Optional[str], absence.admin_notes)
            if (old_notes or None) != (revision.admin_notes or None):
                absence.admin_notes = revision.admin_notes
                changes.append(
                    f"Bemerkungen: {_snippet(old_notes)} → "
                    f"{_snippet(revision.admin_notes)}"
                )

        lessons_by_id = {lesson.id: lesson for lesson in absence.affected_lessons}
        for item in revision.lessons:
            lesson = lessons_by_id.get(item.id)
            if lesson is None:
                return None
            changes.extend(self._apply_lesson_revision(lesson, item))

        return changes

    def _apply_lesson_revision(
        self, lesson: AffectedLesson, item: LessonRevision
    ) -> List[str]:
        """Applies notes/cancel-flag changes to one lesson, returns change lines"""
        changes: List[str] = []
        label = _lesson_label(lesson)

        if "notes" in item.model_fields_set:
            old_notes = cast(Optional[str], lesson.notes)
            if (old_notes or None) != (item.notes or None):
                lesson.notes = item.notes
                changes.append(
                    f"{label}: Hinweis {_snippet(old_notes)} → {_snippet(item.notes)}"
                )

        if item.can_be_canceled is not None and bool(lesson.can_be_canceled) != bool(
            item.can_be_canceled
        ):
            lesson.can_be_canceled = item.can_be_canceled
            changes.append(
                f"{label}: Kann entfallen: {'Ja' if item.can_be_canceled else 'Nein'}"
            )

        return changes


# Singleton instance
absence_revision_service = AbsenceRevisionService()
