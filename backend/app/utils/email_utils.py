"""
Email Utilities
Helper functions for email-related operations
"""

from typing import List, cast
from sqlalchemy.orm import Session

from app.models.models import User, UserRole


# Reason labels for emails (German). Ältere Datensätze mit "sick" erscheinen in Mails
# bewusst neutral als "Abwesenheit": kein Gesundheitsdatum im Klartext.
REASON_LABELS = {
    "training": "Fortbildung",
    "excursion": "Exkursion",
    "exam": "Prüfung",
    "personal": "Privat",
    "official": "Dienstlich",
    "other": "Sonstiges",
}

NEUTRAL_REASON_LABEL = "Abwesenheit"


def reason_label(reason: str) -> str:
    """Bezeichnung des Grundes für E-Mails; Unbekanntes (auch Altwerte) neutral."""
    return REASON_LABELS.get(reason, NEUTRAL_REASON_LABEL)


def get_recipients_by_roles(db: Session, roles: List[UserRole]) -> List[str]:
    """
    Get email addresses for users with specific roles

    Args:
        db: Database session
        roles: List of UserRole enums

    Returns:
        List of email addresses (non-null, active users only)
    """
    users = (
        db.query(User)
        .filter(User.role.in_(roles), User.is_active.is_(True), User.email.isnot(None))
        .all()
    )

    return [cast(str, user.email) for user in users]
