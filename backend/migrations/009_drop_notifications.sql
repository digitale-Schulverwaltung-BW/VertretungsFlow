-- Ungenutzte Tabelle "notifications" entfernen
-- Migration: 009_drop_notifications.sql
-- Date: 2026-12-17
--
-- Die Tabelle wurde nie beschrieben; versendete Mails werden nicht gespeichert.
-- Sie muss vor dem Löschen inaktiver Benutzer weg, da sie auf users verweist.

DROP TABLE IF EXISTS notifications;
