/**
 * Erkennt eine abgelaufene WordPress-Anmeldung bzw. REST-Nonce und meldet sie
 * an die Oberfläche (Banner "Seite neu laden").
 *
 * WordPress antwortet bei abgelaufener Nonce mit 403 rest_cookie_invalid_nonce
 * (typisch: Seite länger als 12–24 Stunden offen) und bei abgelaufener
 * Anmeldung mit 401 rest_forbidden. Fehler des Backends (z.B. 403 "Not
 * authorized") haben andere Codes und lösen den Hinweis nicht aus.
 */

type Listener = () => void;

const listeners = new Set<Listener>();
let expired = false;

/** Meldet sich für den Hinweis an; ruft sofort auf, falls schon abgelaufen. */
export function onSessionExpired(listener: Listener): () => void {
  listeners.add(listener);
  if (expired) listener();
  return () => {
    listeners.delete(listener);
  };
}

/** Markiert die Sitzung als abgelaufen (einmalig) und benachrichtigt. */
export function notifySessionExpired(): void {
  if (expired) return;
  expired = true;
  listeners.forEach((listener) => listener());
}

/** Nur für Tests: Zustand zurücksetzen. */
export function resetSessionExpired(): void {
  expired = false;
  listeners.clear();
}

interface ErrorLike {
  response?: { status?: number; data?: unknown };
}

function blobToText(blob: Blob): Promise<string> {
  if (typeof blob.text === 'function') return blob.text();
  // Fallback für Umgebungen ohne Blob.text() (z.B. jsdom)
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(blob);
  });
}

async function readCode(data: unknown): Promise<string | undefined> {
  if (typeof Blob !== 'undefined' && data instanceof Blob) {
    // Blob-Antworten (PDF-Download): Fehler kommt als JSON im Blob
    try {
      return (JSON.parse(await blobToText(data)) as { code?: string }).code;
    } catch {
      return undefined;
    }
  }
  if (data && typeof data === 'object' && 'code' in data) {
    const code = (data as { code: unknown }).code;
    return typeof code === 'string' ? code : undefined;
  }
  return undefined;
}

/** Ist der Fehler eine abgelaufene WordPress-Nonce bzw. -Anmeldung? */
export async function isSessionExpiredError(error: unknown): Promise<boolean> {
  const response = (error as ErrorLike | null)?.response;
  if (!response) return false;
  const code = await readCode(response.data);
  return (
    code === 'rest_cookie_invalid_nonce' ||
    (response.status === 401 && code === 'rest_forbidden')
  );
}
