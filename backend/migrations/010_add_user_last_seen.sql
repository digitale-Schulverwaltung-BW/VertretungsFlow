-- Letzte Anmeldung je Benutzer, für das automatische Löschen inaktiver Benutzer
-- Migration: 010_add_user_last_seen.sql
-- Date: 2026-12-17
--
-- Bestehende Benutzer starten mit dem Zeitpunkt der Migration, damit niemand
-- sofort gelöscht wird. Gelöscht wird erst nach ABSENCE_RETENTION_DAYS ohne
-- Anmeldung und nur, wenn keine Abwesenheit/Nachricht mehr auf den Benutzer zeigt.

ALTER TABLE users ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMP;
UPDATE users SET last_seen_at = NOW() WHERE last_seen_at IS NULL;
