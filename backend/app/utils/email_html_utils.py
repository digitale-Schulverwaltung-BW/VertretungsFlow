"""
E-Mail HTML Templates
Pure Functions für die Generierung von HTML-E-Mail-Inhalten
"""

from html import escape as _esc
from typing import Optional

# Gemeinsame Inline-Styles (viele Mail-Clients ignorieren <style>-Tags)
_BODY_STYLE = (
    "font-family: Arial, sans-serif; background: #f3f4f6; margin: 0; padding: 20px;"
)
_CARD_STYLE = (
    "max-width: 600px; margin: 0 auto; background: #ffffff; "
    "border-radius: 8px; padding: 32px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);"
)
_FOOTER_STYLE = (
    "max-width: 600px; margin: 16px auto 0; text-align: center; "
    "font-size: 12px; color: #9ca3af;"
)
_TABLE_STYLE = (
    "width: 100%; border-collapse: collapse; margin: 16px 0; "
    "font-size: 14px; color: #374151;"
)
_TD_LABEL_STYLE = (
    "padding: 8px 12px 8px 0; color: #6b7280; white-space: nowrap; "
    "vertical-align: top; width: 120px;"
)
_TD_VALUE_STYLE = "padding: 8px 0; font-weight: 500;"
_FEEDBACK_STYLE = (
    "margin: 16px 0; padding: 12px 16px; background: #f9fafb; "
    "border-left: 4px solid #9ca3af; font-size: 14px; color: #374151;"
)
_DIVIDER_STYLE = "border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;"

_BTN_GREEN = (
    "display: inline-block; margin-top: 20px; padding: 12px 28px; "
    "background: #16a34a; color: #ffffff; text-decoration: none; "
    "border-radius: 6px; font-weight: bold; font-size: 15px;"
)
_BTN_BLUE = (
    "display: inline-block; margin-top: 20px; padding: 12px 28px; "
    "background: #2563eb; color: #ffffff; text-decoration: none; "
    "border-radius: 6px; font-weight: bold; font-size: 15px;"
)

_HEADER_GREEN = "color: #15803d; font-size: 20px; margin: 0 0 4px 0;"
_HEADER_GREY = "color: #606060; font-size: 20px; margin: 0 0 4px 0;"
_HEADER_BLUE = "color: #1d4ed8; font-size: 20px; margin: 0 0 4px 0;"
_HEADER_RED = "color: #dc2626; font-size: 20px; margin: 0 0 4px 0;"
_HEADER_GRAY = "color: #374151; font-size: 20px; margin: 0 0 4px 0;"
_SUBTITLE_STYLE = "color: #6b7280; font-size: 13px; margin: 0 0 20px 0;"


def _detail_row(label: str, value: str) -> str:
    return (
        f"<tr>"
        f'<td style="{_TD_LABEL_STYLE}">{label}</td>'
        f'<td style="{_TD_VALUE_STYLE}">{value}</td>'
        f"</tr>"
    )


def _wrap(header_html: str, content_html: str) -> str:
    return (
        f'<html><body style="{_BODY_STYLE}">'
        f'<div style="{_CARD_STYLE}">'
        f"{header_html}"
        f'<hr style="{_DIVIDER_STYLE}">'
        f"{content_html}"
        f"</div>"
        f'<div style="{_FOOTER_STYLE}">VertretungsFlow System &ndash; Diese Nachricht wurde automatisch generiert.</div>'
        f"</body></html>"
    )


def submitted_html(
    teacher_name: str,
    reason: str,
    start_date: str,
    end_date: str,
    absence_url: str,
) -> str:
    """
    HTML-Template: Neue Abwesenheitsmeldung (an Abteilungsleitung + Planer)

    Args:
        teacher_name: Name der Lehrkraft
        reason: Abwesenheitsgrund (bereits übersetzt)
        start_date: Startdatum (DD.MM.YYYY)
        end_date: Enddatum (DD.MM.YYYY)
        absence_url: Direktlink zur Abwesenheit

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_GREY}">Neue Abwesenheitsmeldung</h2>'
        f'<p style="{_SUBTITLE_STYLE}">Eine neue Abwesenheit wurde zur Genehmigung eingereicht.</p>'
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Lehrkraft", _esc(teacher_name))
        + _detail_row("Grund", _esc(reason))
        + _detail_row("Von", _esc(start_date))
        + _detail_row("Bis", _esc(end_date))
        + "</table>"
        + f'<a href="{_esc(absence_url)}" style="{_BTN_GREEN}">Abwesenheit genehmigen</a>'
    )
    return _wrap(header, content)


def approved_teacher_html(absence_id: int, approver_name: str) -> str:
    """
    HTML-Template: Genehmigungsbestätigung (an Lehrkraft)

    Args:
        absence_id: ID der Abwesenheit
        approver_name: Name der genehmigenden Person

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_BLUE}">Abwesenheit genehmigt</h2>'
        f'<p style="{_SUBTITLE_STYLE}">Ihre Abwesenheitsmeldung wurde genehmigt.</p>'
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Genehmigt von", _esc(approver_name))
        + "</table>"
        + f'<p style="color: #374151; font-size: 14px; margin-top: 16px;">'
        f"Ihre Abwesenheit wurde von {_esc(approver_name)} genehmigt und an die "
        f"Vertretungsplanung weitergeleitet.</p>"
    )
    return _wrap(header, content)


def approved_planner_html(
    absence_id: int,
    approver_name: str,
    absence_url: str,
) -> str:
    """
    HTML-Template: Genehmigung weitergeleitet (an Planer)

    Args:
        absence_id: ID der Abwesenheit
        approver_name: Name der genehmigenden Person
        absence_url: Direktlink zur Abwesenheit

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_GREEN}">Abwesenheit zur Vertretungsplanung</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"Abwesenheit #{absence_id} wurde genehmigt und wartet auf Eintragung.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Genehmigt von", _esc(approver_name))
        + "</table>"
        + f'<a href="{_esc(absence_url)}" style="{_BTN_GREEN}">Erledigt melden</a>'
    )
    return _wrap(header, content)


def _feedback_block(feedback: Optional[str]) -> str:
    """Rückmeldungs-Box für Lehrkraft-Mails (leer wenn kein Text vorhanden)"""
    if not feedback:
        return ""
    return (
        f'<div style="{_FEEDBACK_STYLE}">'
        f'<div style="font-weight: bold; margin-bottom: 4px;">Rückmeldung:</div>'
        f'{_esc(feedback).replace(chr(10), "<br>")}'
        f"</div>"
    )


def _message_block(title: str, text: str) -> str:
    """Hervorgehobener Textblock (Rückfrage, Antwort, Änderungen); Zeilenumbrüche bleiben erhalten"""
    return (
        f'<div style="{_FEEDBACK_STYLE}">'
        f'<div style="font-weight: bold; margin-bottom: 4px;">{_esc(title)}</div>'
        f'{_esc(text).replace(chr(10), "<br>")}'
        f"</div>"
    )


def inquiry_html(
    absence_id: int, author_name: str, message: str, absence_url: str
) -> str:
    """
    HTML-Template: Rückfrage zur Abwesenheit (an Lehrkraft)

    Args:
        absence_id: ID der Abwesenheit
        author_name: Name der fragenden Person
        message: Text der Rückfrage
        absence_url: Direktlink zur Abwesenheit

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_BLUE}">Rückfrage zu Ihrer Abwesenheit</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"{_esc(author_name)} hat eine Rückfrage zu Ihrer Abwesenheitsmeldung.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Von", _esc(author_name))
        + "</table>"
        + _message_block("Rückfrage:", message)
        + f'<a href="{_esc(absence_url)}" style="{_BTN_BLUE}">Antworten</a>'
    )
    return _wrap(header, content)


def reply_html(
    absence_id: int, teacher_name: str, message: str, absence_url: str
) -> str:
    """
    HTML-Template: Antwort der Lehrkraft auf eine Rückfrage (an Fragende)

    Args:
        absence_id: ID der Abwesenheit
        teacher_name: Name der Lehrkraft
        message: Text der Antwort
        absence_url: Direktlink zur Abwesenheit

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_BLUE}">Antwort auf Ihre Rückfrage</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"{_esc(teacher_name)} hat auf Ihre Rückfrage zu Abwesenheit "
        f"#{absence_id} geantwortet.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Lehrkraft", _esc(teacher_name))
        + "</table>"
        + _message_block("Antwort:", message)
        + f'<a href="{_esc(absence_url)}" style="{_BTN_BLUE}">Details ansehen</a>'
    )
    return _wrap(header, content)


def changed_html(
    absence_id: int, teacher_name: str, changes: str, absence_url: str
) -> str:
    """
    HTML-Template: Lehrkraft hat eine genehmigte Abwesenheit geändert (an Beteiligte)

    Args:
        absence_id: ID der Abwesenheit
        teacher_name: Name der Lehrkraft
        changes: Beschreibung der Änderungen (eine pro Zeile)
        absence_url: Direktlink zur Abwesenheit

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_BLUE}">Abwesenheit geändert</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"{_esc(teacher_name)} hat die bereits genehmigte Abwesenheit "
        f"#{absence_id} geändert.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Lehrkraft", _esc(teacher_name))
        + "</table>"
        + _message_block("Änderungen:", changes)
        + f'<a href="{_esc(absence_url)}" style="{_BTN_BLUE}">Details ansehen</a>'
    )
    return _wrap(header, content)


def completed_html(
    absence_id: int, absence_url: str, feedback: Optional[str] = None
) -> str:
    """
    HTML-Template: Abwesenheit eingetragen (an Lehrkraft)

    Args:
        absence_id: ID der Abwesenheit
        absence_url: Direktlink zur Abwesenheit
        feedback: Optionale Rückmeldung der Vertretungsplanung

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_BLUE}">Abwesenheit eingetragen</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"Ihre Abwesenheit wurde in den Vertretungsplan eingetragen.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Status", "Erledigt")
        + "</table>"
        + _feedback_block(feedback)
        + f'<a href="{_esc(absence_url)}" style="{_BTN_BLUE}">Details ansehen</a>'
    )
    return _wrap(header, content)


def rejected_html(
    absence_id: int, rejector_name: str, feedback: Optional[str] = None
) -> str:
    """
    HTML-Template: Abwesenheit abgelehnt (an Lehrkraft)

    Args:
        absence_id: ID der Abwesenheit
        rejector_name: Name der ablehnenden Person
        feedback: Optionale Begründung/Rückmeldung der ablehnenden Person

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_RED}">Abwesenheit abgelehnt</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"Ihre Abwesenheitsmeldung wurde leider abgelehnt.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Abgelehnt von", _esc(rejector_name))
        + "</table>"
        + _feedback_block(feedback)
        + f'<p style="color: #374151; font-size: 14px; margin-top: 16px;">'
        f"Bitte wenden Sie sich bei Rückfragen direkt an {_esc(rejector_name)}.</p>"
    )
    return _wrap(header, content)


def deleted_html(
    teacher_name: str,
    reason: str,
    start_date: str,
    end_date: str,
    absence_id: int,
    deleted_by_name: str = "",
) -> str:
    """
    HTML-Template: Abwesenheit gelöscht (an Admins)

    Args:
        teacher_name: Name der betroffenen Lehrkraft
        reason: Abwesenheitsgrund (bereits übersetzt)
        start_date: Startdatum (DD.MM.YYYY)
        end_date: Enddatum (DD.MM.YYYY)
        absence_id: ID der gelöschten Abwesenheit
        deleted_by_name: Name der Person, die gelöscht hat

    Returns:
        HTML-String
    """
    deleter = deleted_by_name or teacher_name
    header = (
        f'<h2 style="{_HEADER_GRAY}">Abwesenheitsmeldung gelöscht</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"{deleter} hat die Abwesenheitsmeldung von {teacher_name} gelöscht.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Lehrkraft", teacher_name)
        + _detail_row("Gelöscht von", deleter)
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Grund", _esc(reason))
        + _detail_row("Von", _esc(start_date))
        + _detail_row("Bis", _esc(end_date))
        + "</table>"
        + f'<p style="color: #6b7280; font-size: 13px; margin-top: 16px;">'
        f"Die Meldung wurde aus dem VertretungsFlow-System entfernt.</p>"
    )
    return _wrap(header, content)


def deleted_teacher_html(
    teacher_name: str,
    reason: str,
    start_date: str,
    end_date: str,
    absence_id: int,
    deleted_by_name: str,
) -> str:
    """
    HTML-Template: Abwesenheit gelöscht (an betroffene Lehrkraft)

    Args:
        teacher_name: Name der Lehrkraft
        reason: Abwesenheitsgrund (bereits übersetzt)
        start_date: Startdatum (DD.MM.YYYY)
        end_date: Enddatum (DD.MM.YYYY)
        absence_id: ID der gelöschten Abwesenheit
        deleted_by_name: Name der Person, die gelöscht hat

    Returns:
        HTML-String
    """
    header = (
        f'<h2 style="{_HEADER_RED}">Ihre Abwesenheitsmeldung wurde gelöscht</h2>'
        f'<p style="{_SUBTITLE_STYLE}">'
        f"Ihre Abwesenheitsmeldung wurde von {deleted_by_name} entfernt.</p>"
    )
    content = (
        f'<table style="{_TABLE_STYLE}">'
        + _detail_row("Abwesenheits-ID", f"#{absence_id}")
        + _detail_row("Grund", reason)
        + _detail_row("Von", start_date)
        + _detail_row("Bis", end_date)
        + _detail_row("Gelöscht von", deleted_by_name)
        + "</table>"
        + f'<p style="color: #6b7280; font-size: 13px; margin-top: 16px;">'
        f"Falls Sie Fragen haben, wenden Sie sich bitte an die Schulleitung.</p>"
    )
    return _wrap(header, content)
