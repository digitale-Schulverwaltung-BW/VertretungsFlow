import { describe, it, expect, afterEach } from 'vitest'
import api from './client'

// Downloads laufen als einfacher Link: ohne _wpnonce würde WordPress den
// Request als nicht angemeldet behandeln (CSRF-Schutz der REST-API).
describe('getAttachmentDownloadUrl', () => {
  afterEach(() => {
    delete (window as unknown as { vertretungsflowConfig?: unknown }).vertretungsflowConfig
  })

  it('appends the WordPress REST nonce as _wpnonce', () => {
    window.vertretungsflowConfig = { nonce: 'abc 123' } as typeof window.vertretungsflowConfig
    expect(api.getAttachmentDownloadUrl(1, 42)).toBe(
      '/wp-json/vertretungsflow/v1/proxy/download/1/42?_wpnonce=abc%20123'
    )
  })

  it('returns the plain URL when no nonce is configured', () => {
    expect(api.getAttachmentDownloadUrl(1, 42)).toBe(
      '/wp-json/vertretungsflow/v1/proxy/download/1/42'
    )
  })
})
