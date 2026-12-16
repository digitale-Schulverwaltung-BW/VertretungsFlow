import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import AbsenceDetail from './index'
import type { Absence, AbsenceMessage, User } from '../../types'

vi.mock('../../api/client', () => ({
  default: {
    getAbsence: vi.fn(),
    getCurrentUser: vi.fn(),
    getAbsences: vi.fn(),
    getMessages: vi.fn(),
    postMessage: vi.fn(),
    reviseAbsence: vi.fn(),
    getAttachmentDownloadUrl: vi.fn(),
  },
}))

import api from '../../api/client'

const makeUser = (id: number, role: User['role'], name: string): User => ({
  id,
  username: name.toLowerCase(),
  email: `${name.toLowerCase()}@school.com`,
  full_name: name,
  role,
  is_active: true,
  created_at: '2024-01-01T00:00:00Z',
})

const teacher = makeUser(1, 'teacher', 'Doe')
const otherTeacher = makeUser(9, 'teacher', 'Other')
const planner = makeUser(3, 'planner', 'Planner')

const makeAbsence = (status: Absence['status']): Absence => ({
  id: 1,
  teacher_id: 1,
  teacher,
  reason: 'training',
  start_date: '2024-02-15',
  end_date: '2024-02-15',
  start_period: 1,
  end_period: 2,
  status,
  created_at: '2024-02-10T10:00:00Z',
  affected_lessons: [
    {
      id: 11,
      date: '2024-02-15',
      period: 1,
      subject: 'Mathe',
      class_name: '10a',
      can_be_canceled: false,
      notes: 'alt',
    },
    {
      id: 12,
      date: '2024-02-15',
      period: 2,
      subject: 'Physik',
      class_name: '10b',
      can_be_canceled: false,
      notes: '',
    },
  ],
  attachments: [],
})

const inquiry: AbsenceMessage = {
  id: 1,
  absence_id: 1,
  kind: 'inquiry',
  body: 'Welche Klasse ist betroffen?',
  created_at: '2024-02-11T09:00:00Z',
  author: { id: 3, username: 'planner', full_name: 'Planner', role: 'planner' },
}

const setup = (user: User, status: Absence['status'], messages: AbsenceMessage[] = []) => {
  vi.mocked(api.getAbsence).mockResolvedValue(makeAbsence(status))
  vi.mocked(api.getCurrentUser).mockResolvedValue(user)
  vi.mocked(api.getAbsences).mockResolvedValue([makeAbsence(status)])
  vi.mocked(api.getMessages).mockResolvedValue(messages)

  return render(
    <MemoryRouter initialEntries={['/absence/1']}>
      <Routes>
        <Route path="/absence/:id" element={<AbsenceDetail />} />
      </Routes>
    </MemoryRouter>
  )
}

describe('AbsenceDetail - Bearbeiten durch die Lehrkraft', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('sends only changed fields when saving', async () => {
    vi.mocked(api.reviseAbsence).mockResolvedValue(makeAbsence('submitted'))
    setup(teacher, 'submitted')

    fireEvent.click(await screen.findByRole('button', { name: /Bearbeiten/ }))
    fireEvent.change(screen.getByLabelText(/Hinweis: Physik 2/), {
      target: { value: 'Aufgaben im Moodle' },
    })
    fireEvent.click(screen.getByLabelText(/Kann entfallen: Mathe 1/))
    fireEvent.click(screen.getByRole('button', { name: /Änderungen speichern/ }))

    await waitFor(() =>
      expect(api.reviseAbsence).toHaveBeenCalledWith(1, {
        lessons: [
          { id: 11, can_be_canceled: true },
          { id: 12, notes: 'Aufgaben im Moodle' },
        ],
      })
    )
  })

  it('does not call the API when nothing changed', async () => {
    setup(teacher, 'submitted')

    fireEvent.click(await screen.findByRole('button', { name: /Bearbeiten/ }))
    fireEvent.click(screen.getByRole('button', { name: /Änderungen speichern/ }))

    expect(api.reviseAbsence).not.toHaveBeenCalled()
    await screen.findByRole('button', { name: /Bearbeiten/ })
  })

  it('warns that everyone is informed once the absence is approved', async () => {
    setup(teacher, 'approved')

    fireEvent.click(await screen.findByRole('button', { name: /Bearbeiten/ }))

    expect(screen.getByText(/bereits genehmigt/)).toBeInTheDocument()
    expect(screen.getByText(/neue Abwesenheit an/)).toBeInTheDocument()
  })

  it('does not warn while the absence is only submitted', async () => {
    setup(teacher, 'submitted')

    fireEvent.click(await screen.findByRole('button', { name: /Bearbeiten/ }))

    expect(screen.queryByText(/bereits genehmigt/)).not.toBeInTheDocument()
  })

  it.each(['completed', 'rejected'] as const)('hides edit button when %s', async status => {
    setup(teacher, status)

    await screen.findByText('Betroffene Stunden (2)')
    expect(screen.queryByRole('button', { name: /Bearbeiten/ })).not.toBeInTheDocument()
  })

  it('hides edit button for other teachers and planners', async () => {
    setup(otherTeacher, 'submitted')
    await screen.findByText('Betroffene Stunden (2)')
    expect(screen.queryByRole('button', { name: /Bearbeiten/ })).not.toBeInTheDocument()
  })
})

describe('AbsenceDetail - Verlauf', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('lets the planner send an inquiry', async () => {
    vi.mocked(api.postMessage).mockResolvedValue(inquiry)
    setup(planner, 'submitted')

    fireEvent.change(await screen.findByLabelText(/Rückfrage an die Lehrkraft/), {
      target: { value: '  Welche Klasse?  ' },
    })
    fireEvent.click(screen.getByRole('button', { name: /Rückfrage senden/ }))

    await waitFor(() => expect(api.postMessage).toHaveBeenCalledWith(1, 'Welche Klasse?'))
  })

  it('hides the form for the teacher until an inquiry exists', async () => {
    setup(teacher, 'submitted')

    await screen.findByText('Betroffene Stunden (2)')
    expect(screen.queryByLabelText('Antwort')).not.toBeInTheDocument()
    expect(screen.queryByText('Verlauf')).not.toBeInTheDocument()
  })

  it('lets the teacher reply to an inquiry', async () => {
    vi.mocked(api.postMessage).mockResolvedValue({ ...inquiry, id: 2, kind: 'reply' })
    setup(teacher, 'submitted', [inquiry])

    expect(await screen.findByText('Welche Klasse ist betroffen?')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Antwort'), { target: { value: '10a' } })
    fireEvent.click(screen.getByRole('button', { name: /Antwort senden/ }))

    await waitFor(() => expect(api.postMessage).toHaveBeenCalledWith(1, '10a'))
  })

  it('shows history read-only once the absence is completed', async () => {
    setup(planner, 'completed', [inquiry])

    expect(await screen.findByText('Welche Klasse ist betroffen?')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Rückfrage senden/ })).not.toBeInTheDocument()
  })
})
