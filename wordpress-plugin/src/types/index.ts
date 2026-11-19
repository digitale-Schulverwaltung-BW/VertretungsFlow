/**
 * TypeScript Types for VertretungsFlow
 */

export type UserRole = 'teacher' | 'dept_head' | 'planner' | 'admin';

export type AbsenceStatus = 'draft' | 'submitted' | 'approved' | 'completed' | 'rejected';

export type AbsenceReason =
  | 'undefined'   // Bitte wählen (Platzhalter)
  | 'training'    // Fortbildung
  | 'exam'        // Prüfung
  | 'excursion'   // Exkursion
  | 'sick'        // Krank
  | 'personal'    // Privat
  | 'official'    // Dienstlich
  | 'other';      // Sonstiges

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  webuntis_teacher_code?: string;
}

export interface Lesson {
  id?: number;
  date: string;
  period: number;
  end_period?: number;  // Für Doppelstunden-Blöcke
  subject: string;
  class_name: string;
  room?: string;
  notes?: string;
  can_be_canceled?: boolean;
}

export interface Attachment {
  id: number;
  absence_id: number;
  filename: string;
  stored_filename: string;
  mime_type: string;
  file_size: number;
  uploaded_at: string;
}

export interface Absence {
  id?: number;
  teacher_id: number;
  teacher?: Pick<User, 'id' | 'username' | 'full_name'>;
  reason: AbsenceReason;
  start_date: string;
  end_date: string;
  start_period: number;
  end_period: number;
  status: AbsenceStatus;
  approved_by?: number;
  approved_at?: string;
  completed_at?: string;
  created_at?: string;
  updated_at?: string;
  affected_lessons?: Lesson[];
  excursion_classes?: string;
  personal_reason?: string;
  admin_notes?: string;
  attachments?: Attachment[];
}

export type MessageKind = 'inquiry' | 'reply' | 'change';

export interface AbsenceMessage {
  id: number;
  absence_id: number;
  kind: MessageKind;
  body: string;
  created_at: string;
  author: Pick<User, 'id' | 'username' | 'full_name' | 'role'>;
}

export interface AbsenceRevisionRequest {
  admin_notes?: string | null;
  lessons: Array<{
    id: number;
    notes?: string | null;
    can_be_canceled?: boolean;
  }>;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export interface TeacherInfo {
  username: string;
  full_name: string;
  email: string;
  webuntis_code: string;
}

export interface FetchLessonsRequest {
  start_date: string;
  end_date: string;
  start_period: number;
  end_period: number;
  teacher_username?: string;
  teacher_webuntis_code?: string;
}

export interface CreateAbsenceRequest {
  reason: AbsenceReason;
  start_date: string;
  end_date: string;
  start_period: number;
  end_period: number;
  excursion_classes?: string;
  personal_reason?: string;
  admin_notes?: string;
  teacher_username?: string;
  teacher_webuntis_code?: string;
  affected_lessons: Array<{
    date: string;
    period: number;
    end_period?: number;
    subject: string;
    class_name: string;
    room?: string;
    notes?: string;
    can_be_canceled?: boolean;
  }>;
}

export interface WordPressConfig {
  apiUrl: string;
  pluginUrl?: string;
  useProxy?: boolean;
  proxyUrl?: string;
  nonce?: string;
  deptHeadsCanComplete?: boolean;
  user: {
    id: number;
    username: string;
    email: string;
    displayName: string;
    role: UserRole;
  };
}

declare global {
  interface Window {
    vertretungsflowConfig: WordPressConfig;
  }
}
