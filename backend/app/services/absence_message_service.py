"""
Absence Message Service
Business logic for the message thread (inquiries and replies) of an absence
"""

import logging
from typing import List, cast

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.audit import audit_log
from app.models.models import (
    Absence,
    AbsenceMessage,
    MessageKind,
    User,
    UserRole,
)
from app.services.absence_notification_service import absence_notification_service
from app.services.permission_service import permission_service

logger = logging.getLogger(__name__)


class AbsenceMessageService:
    """Service for inquiries and replies on an absence"""

    def _load_absence(self, absence_id: int, db: Session) -> Absence:
        """Loads an absence with teacher or raises 404"""
        absence = (
            db.query(Absence)
            .options(joinedload(Absence.teacher))
            .filter(Absence.id == absence_id)
            .first()
        )
        if not absence:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Absence not found"
            )
        return absence

    def list_messages(
        self, absence_id: int, current_user: User, db: Session
    ) -> List[AbsenceMessage]:
        """
        Returns the message thread of an absence (oldest first)

        Args:
            absence_id: Absence ID
            current_user: Current user (must be allowed to view the absence)
            db: Database session

        Returns:
            List of messages

        Raises:
            HTTPException: 404 if absence not found, 403 if not allowed
        """
        absence = self._load_absence(absence_id, db)

        if not permission_service.can_view_absence(current_user, absence):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this absence",
            )

        return (
            db.query(AbsenceMessage)
            .options(joinedload(AbsenceMessage.author))
            .filter(AbsenceMessage.absence_id == absence_id)
            .order_by(AbsenceMessage.created_at, AbsenceMessage.id)
            .all()
        )

    async def post_message(
        self,
        absence_id: int,
        body: str,
        current_user: User,
        db: Session,
        request: Request,
    ) -> AbsenceMessage:
        """
        Adds an inquiry (planner/dept head/admin) or a reply (teacher) to the thread

        Inquiries notify the teacher by email. Replies notify everyone who asked
        a question before. A teacher can only reply once an inquiry exists.

        Args:
            absence_id: Absence ID
            body: Message text (already sanitized)
            current_user: Current user
            db: Database session
            request: HTTP request (for audit logging)

        Returns:
            The created message

        Raises:
            HTTPException: 404 not found, 403 not allowed, 409 thread closed or
                reply without inquiry
        """
        absence = self._load_absence(absence_id, db)

        if not permission_service.can_view_absence(current_user, absence):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this absence",
            )

        if not permission_service.can_use_message_thread(current_user, absence):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Message thread is closed for this absence",
            )

        is_teacher = bool(
            current_user.role == UserRole.TEACHER
            or current_user.id == absence.teacher_id
        )
        kind = MessageKind.REPLY if is_teacher else MessageKind.INQUIRY

        inquirers: List[User] = []
        if kind == MessageKind.REPLY:
            inquirers = self._get_inquirers(absence_id, db)
            if not inquirers:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="No inquiry to reply to",
                )

        message = AbsenceMessage(
            absence_id=absence_id,
            author_id=current_user.id,
            kind=kind,
            body=body,
        )
        db.add(message)
        db.commit()
        db.refresh(message)

        audit_log(
            action=f"absence_{kind.value}",
            user_id=cast(int, current_user.id),
            resource_type="absence",
            resource_id=absence_id,
            details={"message_id": message.id},
            request=request,
        )

        if kind == MessageKind.INQUIRY:
            await absence_notification_service.send_inquiry_notification(
                absence, current_user, body
            )
        else:
            emails = [cast(str, u.email) for u in inquirers if u.email and u.is_active]
            await absence_notification_service.send_reply_notification(
                absence, emails, body
            )

        return message

    def _get_inquirers(self, absence_id: int, db: Session) -> List[User]:
        """Distinct authors of earlier inquiries on this absence"""
        authors = (
            db.query(User)
            .join(AbsenceMessage, AbsenceMessage.author_id == User.id)
            .filter(
                AbsenceMessage.absence_id == absence_id,
                AbsenceMessage.kind == MessageKind.INQUIRY,
            )
            .distinct()
            .all()
        )
        return list(authors)


# Singleton instance
absence_message_service = AbsenceMessageService()
