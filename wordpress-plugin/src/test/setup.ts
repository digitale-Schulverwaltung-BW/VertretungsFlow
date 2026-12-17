import '@testing-library/jest-dom'

// Node >= 25 bringt ein eigenes globales localStorage/sessionStorage mit, das
// ohne --localstorage-file undefined liefert und das von jsdom verdeckt.
// Dann die Storage-Objekte von jsdom einsetzen.
const jsdomWindow = (globalThis as { jsdom?: { window: Window } }).jsdom?.window
if (jsdomWindow) {
  for (const key of ['localStorage', 'sessionStorage'] as const) {
    if (globalThis[key] === undefined) {
      Object.defineProperty(globalThis, key, {
        value: jsdomWindow[key],
        configurable: true,
        writable: true,
      })
    }
  }
}
