# Datenschutz: technische Gestaltung von VertretungsFlow

Hier steht, wie VertretungsFlow mit personenbezogenen Daten umgeht und welche
Entscheidungen dahinterstehen. Die Beschreibung ist als Grundlage für das
Verzeichnis von Verarbeitungstätigkeiten und für Datenschutz-Audits gedacht,
z. B. mit dem DSV-BW-Generator. Stand: 2026-12-17 (nach dem Audit v1.1.0).

## Keine Gesundheitsdaten

- Die Gründe sind Fortbildung, Exkursion, Prüfung, Privat, Dienstlich und Sonstiges. Krankmeldungen
  gehören bewusst nicht in VertretungsFlow (Art. 9 DSGVO). Ältere Datensätze mit
  „Krank“ bleiben lesbar, bis die automatische Löschung sie entfernt.
- Freitext- und Upload-Felder (Begründung, Bemerkungen, Nachrichten, Anhänge)
  tragen den Hinweis, dass dort keine Gesundheitsangaben und keine Atteste hingehören.

## Wer sieht was

| Rolle | Sicht |
|-------|-------|
| Lehrkraft | nur eigene Abwesenheiten |
| Abteilungsleitung | **alle** Abwesenheiten der Schule |
| Vertretungsplanung, Admin | alle Abwesenheiten |

**Entscheidung: Die Abteilungsleitungen sehen bewusst alle Abwesenheiten.**
Die Abteilungen koordinieren sich untereinander, und viele Lehrkräfte
unterrichten in mehreren Abteilungen. Für die Vertretung braucht jede
Abteilungsleitung deshalb den Gesamtüberblick. Abteilungen gibt es im
Datenmodell darum nicht. Braucht eine Schule eine Einschränkung, wird das als
Feature umgesetzt und sollte dann konfigurierbar sein.

## E-Mail-Benachrichtigungen

- Die Mails nennen die Lehrkraft (auch im Betreff), den Zeitraum und einen Link
  zur Meldung. Der Name ist für die Abteilungsleitungen der Einstieg, wer sich
  kümmert.
- Den **Grund** (z. B. „Privat“) enthält keine Mail. Er ist nur nach der
  Anmeldung in VertretungsFlow sichtbar.
- Rückfragen, Antworten und Rückmeldungen an die Lehrkraft werden samt Text
  verschickt. Sie sind ausdrücklich als Nachricht geschrieben, und das
  Eingabefeld weist darauf hin, dass keine Gesundheitsangaben hineingehören.

## Protokolle (Logs)

- Personen erscheinen in den Anwendungs-Logs nur als interne Benutzer-ID.
  E-Mail-Adressen, Mail-Betreffzeilen und Original-Dateinamen von Anhängen
  werden nicht protokolliert. Gespeicherte Anhänge tragen UUID-Dateinamen.
- Das Audit-Log (Anlegen bzw. Ändern von Benutzern, Statuswechsel) enthält
  Benutzernamen und Rollenänderungen. Bei geänderter E-Mail-Adresse oder
  geändertem Namen wird nur die Tatsache der Änderung festgehalten, nicht der Wert.

## Löschfristen

Die Aufbewahrungsfrist steht in `ABSENCE_RETENTION_DAYS` (Standard 90 Tage).
Der Löschlauf läuft jede Nacht um 02:00 Uhr.

| Daten | Gelöscht |
|-------|----------|
| Anhänge | sobald die Abwesenheit auf „Erledigt“ gesetzt wird |
| Abwesenheiten samt Stunden und Nachrichtenverlauf | `ABSENCE_RETENTION_DAYS` nach dem Ende der Abwesenheit |
| Benutzerdatensätze | nach `ABSENCE_RETENTION_DAYS` ohne Anmeldung, sobald keine Abwesenheit und keine Nachricht mehr auf sie verweist |

Wer nach der Löschung wieder in WordPress angemeldet ist, wird beim nächsten
Aufruf automatisch neu angelegt. Datenbank-Backups unterliegen der
Löschfrist der Schule für Backups.

## Sicherheit der Anmeldung

- Das Frontend authentifiziert sich über das WordPress-Session-Cookie. Den
  Proxy-Routen wird die Cookie-Anmeldung nur zusammen mit gültiger REST-Nonce
  gewährt (WordPress-Standardprüfung, CSRF-Schutz). Download-Links tragen die
  Nonce als `_wpnonce`.
- WordPress und das Backend sind über ein gemeinsames Secret verbunden
  (konstante Vergleichszeit). Siehe [AUTHENTICATION.md](../AUTHENTICATION.md).
