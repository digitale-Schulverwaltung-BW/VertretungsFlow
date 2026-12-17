import React, { useEffect, useState } from 'react';
import { onSessionExpired } from '../api/sessionExpired';

/**
 * Hinweis, wenn die WordPress-Anmeldung abgelaufen ist (z.B. weil die Seite
 * lange offen war). Ein Neuladen holt eine frische Nonce.
 */
const SessionExpiredBanner: React.FC = () => {
  const [expired, setExpired] = useState(false);

  useEffect(() => onSessionExpired(() => setExpired(true)), []);

  if (!expired) return null;

  return (
    <div
      role="alert"
      className="sticky top-0 z-50 bg-amber-50 border-b border-amber-300 px-4 py-3"
    >
      <div className="max-w-7xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <p className="text-sm text-amber-900">
          <strong>Ihre Sitzung ist abgelaufen</strong> – zum Beispiel, weil die Seite
          lange geöffnet war. Bitte laden Sie die Seite neu. Noch nicht gespeicherte
          Eingaben kopieren Sie am besten vorher.
        </p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="shrink-0 px-4 py-2 bg-amber-600 text-white text-sm font-medium rounded-lg hover:bg-amber-700"
        >
          Seite neu laden
        </button>
      </div>
    </div>
  );
};

export default SessionExpiredBanner;
