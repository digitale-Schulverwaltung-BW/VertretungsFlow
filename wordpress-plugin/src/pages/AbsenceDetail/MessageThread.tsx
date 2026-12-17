import React, { useEffect, useState } from 'react';
import { format } from 'date-fns';
import { de } from 'date-fns/locale';
import api from '../../api/client';
import HealthDataHint from '../../components/HealthDataHint';
import type { AbsenceMessage, AbsenceStatus, MessageKind, UserRole } from '../../types';

const MAX_MESSAGE_LENGTH = 2000;

interface MessageThreadProps {
  absenceId: number;
  absenceStatus: AbsenceStatus;
  userRole: UserRole;
  /** true, wenn der aktuelle User die Lehrkraft dieser Abwesenheit ist */
  isOwner: boolean;
  /** Wird hochgezählt, wenn der Verlauf neu geladen werden soll (z.B. nach einer Änderung) */
  reloadKey?: number;
}

const KIND_LABELS: Record<MessageKind, string> = {
  inquiry: 'Rückfrage',
  reply: 'Antwort',
  change: 'Änderung durch Lehrkraft',
};

const KIND_STYLES: Record<MessageKind, string> = {
  inquiry: 'bg-blue-50 border-blue-200',
  reply: 'bg-green-50 border-green-200',
  change: 'bg-yellow-50 border-yellow-200',
};

const MessageThread: React.FC<MessageThreadProps> = ({
  absenceId,
  absenceStatus,
  userRole,
  isOwner,
  reloadKey = 0,
}) => {
  const [messages, setMessages] = useState<AbsenceMessage[]>([]);
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Lokaler Zähler: erzwingt nach dem Senden ein erneutes Laden des Verlaufs
  const [localVersion, setLocalVersion] = useState(0);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const loaded = await api.getMessages(absenceId);
        if (!cancelled) setMessages(loaded);
      } catch {
        // Verlauf ist optional: bei Fehlern einfach nichts anzeigen
        if (!cancelled) setMessages([]);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [absenceId, reloadKey, localVersion]);

  const threadOpen = absenceStatus === 'submitted' || absenceStatus === 'approved';
  const isStaff = userRole === 'admin' || userRole === 'planner' || userRole === 'dept_head';
  const hasInquiry = messages.some(m => m.kind === 'inquiry');

  // Planung/Abteilungsleitung dürfen jederzeit fragen, die Lehrkraft nur antworten
  const canPost = threadOpen && (isStaff || (isOwner && hasInquiry));

  // Nichts anzeigen, wenn es weder Verlauf noch eine Schreibmöglichkeit gibt
  if (messages.length === 0 && !canPost) {
    return null;
  }

  const handleSend = async () => {
    const body = text.trim();
    if (!body) return;

    setSending(true);
    setError(null);
    try {
      await api.postMessage(absenceId, body);
      setText('');
      setLocalVersion(v => v + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Nachricht konnte nicht gesendet werden');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-6 mb-6">
      <h2 className="text-xl font-semibold text-gray-900 mb-4">Verlauf</h2>

      {messages.length === 0 ? (
        <p className="text-gray-500 mb-4">Noch keine Nachrichten.</p>
      ) : (
        <ul className="space-y-3 mb-4">
          {messages.map(message => (
            <li
              key={message.id}
              className={`border rounded-lg px-4 py-3 ${KIND_STYLES[message.kind]}`}
            >
              <div className="flex flex-wrap justify-between gap-2 text-xs text-gray-600 mb-1">
                <span className="font-semibold">
                  {KIND_LABELS[message.kind]} · {message.author.full_name || message.author.username}
                </span>
                <span>{format(new Date(message.created_at), 'dd.MM.yyyy HH:mm', { locale: de })}</span>
              </div>
              <p className="text-gray-900 whitespace-pre-wrap text-sm">{message.body}</p>
            </li>
          ))}
        </ul>
      )}

      {canPost && (
        <div>
          <label htmlFor="message-text" className="block text-sm font-bold text-blue-600 mb-1">
            {isStaff ? 'Rückfrage an die Lehrkraft' : 'Antwort'}
          </label>
          <textarea
            id="message-text"
            value={text}
            onChange={e => setText(e.target.value)}
            maxLength={MAX_MESSAGE_LENGTH}
            rows={3}
            disabled={sending}
            placeholder={
              isStaff
                ? 'Die Lehrkraft erhält Ihre Frage per E-Mail mit Link auf diese Seite.'
                : 'Ihre Antwort wird den Fragenden per E-Mail zugestellt.'
            }
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <HealthDataHint />
          <div className="flex items-center justify-between mt-1">
            <p className="text-xs text-gray-500">
              {text.length} / {MAX_MESSAGE_LENGTH}
            </p>
            <button
              onClick={handleSend}
              disabled={sending || !text.trim()}
              className="px-5 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium"
            >
              {sending ? 'Sendet...' : isStaff ? 'Rückfrage senden' : 'Antwort senden'}
            </button>
          </div>
          {error && <p className="text-sm text-red-600 mt-2">{error}</p>}
        </div>
      )}
    </div>
  );
};

export default MessageThread;
