-- Nachrichtenverlauf (Rückfragen, Antworten, nachträgliche Änderungen)
-- Migration: 008_add_absence_messages.sql
-- Date: 2026-11-19

CREATE TYPE messagekind AS ENUM ('INQUIRY', 'REPLY', 'CHANGE');

CREATE TABLE absence_messages (
    id SERIAL PRIMARY KEY,
    absence_id INTEGER NOT NULL REFERENCES absences(id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES users(id),
    kind messagekind NOT NULL,
    body TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_absence_messages_id ON absence_messages (id);
CREATE INDEX ix_absence_messages_absence_id ON absence_messages (absence_id);

COMMENT ON TABLE absence_messages IS 'Verlauf zu einer Abwesenheit: Rückfrage (INQUIRY), Antwort (REPLY), Änderung nach Genehmigung (CHANGE)';
