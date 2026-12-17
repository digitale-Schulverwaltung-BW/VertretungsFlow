"""
User Cleanup Service
Löscht Benutzerdatensätze, die nicht mehr gebraucht werden (Datenminimierung)
"""

import logging
from datetime import datetime, timedelta
from typing import Dict

from sqlalchemy.orm import Session

from app.models.models import Absence, AbsenceMessage, User

logger = logging.getLogger(__name__)


class UserCleanupService:
    """Service für das Löschen inaktiver Benutzer"""

    def cleanup_inactive_users(
        self, db: Session, retention_days: int
    ) -> Dict[str, int]:
        """
        Löscht Benutzer, die lange nicht angemeldet waren und nirgends mehr vorkommen

        Ein Benutzer wird gelöscht, wenn er sich länger als ``retention_days``
        nicht angemeldet hat und weder als Lehrkraft noch als Genehmigende/r
        einer Abwesenheit noch als Autor/in einer Nachricht eingetragen ist.
        Meldet er sich später wieder an, wird er aus WordPress neu angelegt.

        Benutzer ohne ``last_seen_at`` werden nie gelöscht.

        Args:
            db: Database session
            retention_days: Tage ohne Anmeldung, nach denen gelöscht wird

        Returns:
            Dict mit Statistik: {"deleted_users": int}
        """
        if retention_days <= 0:
            return {"deleted_users": 0}

        cutoff = datetime.utcnow() - timedelta(days=retention_days)

        query = db.query(User).filter(
            User.last_seen_at.isnot(None),
            User.last_seen_at < cutoff,
            ~db.query(Absence).filter(Absence.teacher_id == User.id).exists(),
            ~db.query(Absence).filter(Absence.approved_by == User.id).exists(),
            ~db.query(AbsenceMessage)
            .filter(AbsenceMessage.author_id == User.id)
            .exists(),
        )
        user_ids = [user_id for (user_id,) in query.with_entities(User.id).all()]

        if user_ids:
            db.query(User).filter(User.id.in_(user_ids)).delete(
                synchronize_session=False
            )
            db.commit()

        logger.info(f"User cleanup: {len(user_ids)} inactive users deleted")
        return {"deleted_users": len(user_ids)}


# Singleton instance
user_cleanup_service = UserCleanupService()
