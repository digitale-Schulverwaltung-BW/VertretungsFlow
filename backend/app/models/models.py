"""
SQLAlchemy Database Models für VertretungsFlow
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    Text,
    Enum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship, Mapped
from app.core.database import Base
import enum


class UserRole(str, enum.Enum):
    """Benutzerrollen"""

    TEACHER = "teacher"  # Lehrkraft
    DEPARTMENT_HEAD = "dept_head"  # Abteilungsleiter
    PLANNER = "planner"  # Vertretungsplaner
    ADMIN = "admin"  # Administrator


class AbsenceStatus(str, enum.Enum):
    """Status einer Abwesenheit"""

    DRAFT = "draft"  # Entwurf
    SUBMITTED = "submitted"  # Eingereicht
    APPROVED = "approved"  # Genehmigt
    COMPLETED = "completed"  # Eingetragen/Erledigt
    REJECTED = "rejected"  # Abgelehnt


class User(Base):
    """
    Benutzer-Modell
    Speichert zusätzliche Informationen zu LDAP-Benutzern
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True)
    full_name = Column(String(255))
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    role: Mapped[UserRole] = Column(Enum(UserRole), default=UserRole.TEACHER)
    webuntis_teacher_code = Column(String(20), nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    absences = relationship(
        "Absence", back_populates="teacher", foreign_keys="Absence.teacher_id"
    )
    approvals = relationship(
        "Absence", back_populates="approved_by_user", foreign_keys="Absence.approved_by"
    )


class Absence(Base):
    """
    Abwesenheits-Modell
    Haupttabelle für Abwesenheitsmeldungen
    """

    __tablename__ = "absences"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Abwesenheitsdetails
    reason = Column(String(100), nullable=False)  # z.B. "Fortbildung", "Krankheit"
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    start_period = Column(Integer, nullable=False)  # Startstunde (1-10)
    end_period = Column(Integer, nullable=False)  # Endstunde (1-10)

    # Status & Workflow
    status: Mapped[AbsenceStatus] = Column(
        Enum(AbsenceStatus), default=AbsenceStatus.SUBMITTED
    )
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Conditional fields
    excursion_classes = Column(
        Text, nullable=True
    )  # Klassen bei Exkursion (Pflichtfeld wenn reason='excursion')
    personal_reason = Column(
        Text, nullable=True
    )  # Begründung bei Privat/Sonstiges (Pflichtfeld wenn reason='personal'/'other')
    admin_notes = Column(
        Text, nullable=True
    )  # Bemerkungen für Schulleitung/Vertretungsplaner (optional)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    teacher = relationship("User", back_populates="absences", foreign_keys=[teacher_id])
    approved_by_user = relationship(
        "User", back_populates="approvals", foreign_keys=[approved_by]
    )
    affected_lessons = relationship(
        "AffectedLesson", back_populates="absence", cascade="all, delete-orphan"
    )
    attachments = relationship(
        "AbsenceAttachment", back_populates="absence", cascade="all, delete-orphan"
    )
    messages = relationship(
        "AbsenceMessage",
        back_populates="absence",
        cascade="all, delete-orphan",
        order_by="AbsenceMessage.created_at",
    )


class AffectedLesson(Base):
    """
    Betroffene Stunden
    Speichert Details zu einzelnen Stunden, die durch eine Abwesenheit ausfallen
    """

    __tablename__ = "affected_lessons"

    id = Column(Integer, primary_key=True, index=True)
    absence_id = Column(Integer, ForeignKey("absences.id"), nullable=False)

    # Stundendetails (aus WebUntis)
    date = Column(DateTime, nullable=False)
    period = Column(Integer, nullable=False)  # Start-Stundennummer (1-10)
    end_period = Column(Integer, nullable=True)  # End-Stundennummer (für Doppelstunden)
    start_time = Column(
        Integer, nullable=True
    )  # WebUntis startTime format (e.g., 730 = 07:30)
    end_time = Column(
        Integer, nullable=True
    )  # WebUntis endTime format (e.g., 815 = 08:15)
    subject = Column(String(100))
    class_name = Column(String(50))
    room = Column(String(50))

    # Vertretungshinweise
    notes = Column(Text)  # Hinweise für Vertretungsplaner
    can_be_canceled = Column(Boolean, default=False)  # Kann die Stunde entfallen?

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    absence = relationship("Absence", back_populates="affected_lessons")


class AbsenceAttachment(Base):
    """
    Datei-Anhänge zu Abwesenheiten
    Speichert Metadaten, Datei liegt außerhalb webroot
    """

    __tablename__ = "absence_attachments"

    id = Column(Integer, primary_key=True, index=True)
    absence_id = Column(Integer, ForeignKey("absences.id"), nullable=False)

    # File metadata
    filename = Column(String(255), nullable=False)  # Original filename
    stored_filename = Column(String(255), nullable=False)  # UUID-based filename
    file_path = Column(String(512), nullable=False)  # Full path in storage
    mime_type = Column(String(100), nullable=False)  # e.g. 'application/pdf'
    file_size = Column(Integer, nullable=False)  # in bytes

    # Timestamp
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    absence = relationship("Absence", back_populates="attachments")


class MessageKind(str, enum.Enum):
    """Art eines Eintrags im Nachrichtenverlauf einer Abwesenheit"""

    INQUIRY = "inquiry"  # Rückfrage von Planung/Abteilungsleitung
    REPLY = "reply"  # Antwort der Lehrkraft
    CHANGE = "change"  # Automatischer Eintrag: Lehrkraft hat nach Genehmigung geändert


class AbsenceMessage(Base):
    """
    Nachrichtenverlauf zu einer Abwesenheit
    Rückfragen, Antworten und nachträgliche Änderungen
    """

    __tablename__ = "absence_messages"

    id = Column(Integer, primary_key=True, index=True)
    absence_id = Column(
        Integer, ForeignKey("absences.id", ondelete="CASCADE"), nullable=False
    )
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    kind: Mapped[MessageKind] = Column(Enum(MessageKind), nullable=False)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    absence = relationship("Absence", back_populates="messages")
    author = relationship("User", foreign_keys=[author_id])


class Notification(Base):
    """
    Benachrichtigungen
    Tracking von versendeten E-Mails
    """

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    absence_id = Column(Integer, ForeignKey("absences.id"), nullable=True)

    # Notification Details
    notification_type = Column(
        String(50)
    )  # z.B. "absence_submitted", "absence_approved"
    subject = Column(String(255))
    body = Column(Text)

    # Status
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    error = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)


class WebUntisCache(Base):
    """
    Cache für WebUntis Stammdaten
    Persistiert Subjects, Classes, Rooms, Timegrid mit TTL
    """

    __tablename__ = "webuntis_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(100), unique=True, nullable=False, index=True)
    cache_data = Column(JSONB, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
