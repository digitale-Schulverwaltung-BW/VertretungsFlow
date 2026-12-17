import { describe, it, expect, beforeEach } from 'vitest'
import { render, screen, act } from '@testing-library/react'
import SessionExpiredBanner from './SessionExpiredBanner'
import { notifySessionExpired, resetSessionExpired } from '../api/sessionExpired'

describe('SessionExpiredBanner', () => {
  beforeEach(() => resetSessionExpired())

  it('ist zunächst unsichtbar', () => {
    render(<SessionExpiredBanner />)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('erscheint, wenn die Sitzung abläuft', () => {
    render(<SessionExpiredBanner />)
    act(() => notifySessionExpired())
    expect(screen.getByRole('alert')).toHaveTextContent('Ihre Sitzung ist abgelaufen')
    expect(screen.getByRole('button', { name: 'Seite neu laden' })).toBeInTheDocument()
  })
})
