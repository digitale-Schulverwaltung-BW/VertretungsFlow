import { describe, it, expect, beforeEach, vi } from 'vitest'
import axios, { AxiosError, type AxiosAdapter } from 'axios'
import {
  isSessionExpiredError,
  notifySessionExpired,
  onSessionExpired,
  resetSessionExpired,
} from './sessionExpired'
import './client' // registriert den axios-Interceptor

const err = (status: number, data: unknown) => ({ response: { status, data } })

describe('isSessionExpiredError', () => {
  it('erkennt eine abgelaufene Nonce', async () => {
    expect(await isSessionExpiredError(err(403, { code: 'rest_cookie_invalid_nonce' }))).toBe(true)
  })

  it('erkennt eine abgelaufene Anmeldung (401 rest_forbidden)', async () => {
    expect(await isSessionExpiredError(err(401, { code: 'rest_forbidden' }))).toBe(true)
  })

  it('ignoriert fehlende Berechtigung bei bestehender Anmeldung (403 rest_forbidden)', async () => {
    expect(await isSessionExpiredError(err(403, { code: 'rest_forbidden' }))).toBe(false)
  })

  it('ignoriert Fehler des Backends', async () => {
    expect(await isSessionExpiredError(err(403, { detail: 'Not authorized' }))).toBe(false)
    expect(await isSessionExpiredError(err(401, { detail: 'Invalid proxy secret' }))).toBe(false)
  })

  it('liest den Code aus Blob-Antworten (PDF-Download)', async () => {
    const blob = new Blob([JSON.stringify({ code: 'rest_cookie_invalid_nonce' })])
    expect(await isSessionExpiredError(err(403, blob))).toBe(true)
  })

  it('ignoriert Netzwerkfehler ohne Antwort', async () => {
    expect(await isSessionExpiredError(new Error('Network Error'))).toBe(false)
  })
})

describe('Benachrichtigung', () => {
  beforeEach(() => resetSessionExpired())

  it('benachrichtigt nur einmal', () => {
    const listener = vi.fn()
    onSessionExpired(listener)
    notifySessionExpired()
    notifySessionExpired()
    expect(listener).toHaveBeenCalledTimes(1)
  })

  it('benachrichtigt spät angemeldete Listener sofort', () => {
    notifySessionExpired()
    const listener = vi.fn()
    onSessionExpired(listener)
    expect(listener).toHaveBeenCalledTimes(1)
  })

  it('der axios-Interceptor meldet eine abgelaufene Nonce', async () => {
    const listener = vi.fn()
    onSessionExpired(listener)
    const adapter: AxiosAdapter = async (config) => {
      throw new AxiosError('Forbidden', '403', config, null, {
        status: 403,
        statusText: 'Forbidden',
        headers: {},
        config,
        data: { code: 'rest_cookie_invalid_nonce' },
      })
    }

    await expect(axios.post('/wp-json/vertretungsflow/v1/proxy', {}, { adapter })).rejects.toThrow()
    expect(listener).toHaveBeenCalledTimes(1)
  })
})
