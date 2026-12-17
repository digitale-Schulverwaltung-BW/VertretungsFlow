/**
 * API Client for VertretungsFlow Backend
 */
import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';
import type {
  User,
  Absence,
  Lesson,
  LoginResponse,
  FetchLessonsRequest,
  CreateAbsenceRequest,
  TeacherInfo,
  Attachment,
  AbsenceMessage,
  AbsenceRevisionRequest,
} from '../types';
import { isSessionExpiredError, notifySessionExpired } from './sessionExpired';

// Note: Window.vertretungsflowConfig type is defined in types/index.ts

// Alle WordPress-Requests (Proxy, Upload, PDF, Lehrkräfte) laufen über die
// globale axios-Instanz: abgelaufene Nonce/Anmeldung dort einmal erkennen.
axios.interceptors.response.use(undefined, async (error: unknown) => {
  if (await isSessionExpiredError(error)) {
    notifySessionExpired();
  }
  return Promise.reject(error);
});

class APIClient {
  private baseURL: string;
  private token: string | null;
  private client: AxiosInstance;
  private useProxy: boolean;
  private proxyURL: string;

  constructor() {
    this.baseURL = 'http://localhost:8000/api';
    this.token = null;
    this.useProxy = false;
    this.proxyURL = '/wp-json/vertretungsflow/v1/proxy';
    this.client = axios.create({
      baseURL: this.baseURL,
    });

    // Initialize from WordPress config if available
    this.initializeFromConfig();
  }

  /**
   * Initialize from WordPress config
   */
  private initializeFromConfig(): void {
    if (typeof window !== 'undefined' && window.vertretungsflowConfig) {
      const config = window.vertretungsflowConfig;
      if (config.apiUrl) {
        this.setBaseURL(config.apiUrl);
      }
      if (config.useProxy) {
        this.useProxy = true;
      }
      if (config.proxyUrl) {
        this.proxyURL = config.proxyUrl;
      }
    }
  }

  /**
   * Set base URL
   */
  setBaseURL(url: string): void {
    this.baseURL = url;
    this.client = axios.create({
      baseURL: this.baseURL,
    });
    if (this.token) {
      this.setToken(this.token);
    }
  }

  /**
   * Enable/disable proxy mode
   */
  setUseProxy(useProxy: boolean): void {
    this.useProxy = useProxy;
  }

  /**
   * Set authentication token
   */
  setToken(token: string | null): void {
    this.token = token;
    if (token) {
      this.client.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      localStorage.setItem('absenzflow_token', token);
    } else {
      delete this.client.defaults.headers.common['Authorization'];
      localStorage.removeItem('absenzflow_token');
    }
  }

  /**
   * Get stored token
   */
  getToken(): string | null {
    return this.token || localStorage.getItem('absenzflow_token');
  }

  /**
   * Make request (with proxy support)
   */
  private async request<T>(config: AxiosRequestConfig): Promise<T> {
    if (this.useProxy) {
      // Use WordPress proxy
      const proxyData = {
        method: config.method || 'GET',
        endpoint: config.url,
        body: config.data,
        params: config.params,
        token: this.token,
      };

      // Get WordPress nonce from config
      const nonce = typeof window !== 'undefined' && window.vertretungsflowConfig?.nonce;

      const response = await axios.post(this.proxyURL, proxyData, {
        withCredentials: true, // WordPress session cookies for authentication
        headers: {
          'X-WP-Nonce': nonce || '',
        },
      });
      return response.data;
    } else {
      // Direct backend call
      const response = await this.client.request<T>(config);
      return response.data;
    }
  }

  /**
   * Login
   */
  async login(username: string, password: string): Promise<LoginResponse> {
    return this.request<LoginResponse>({
      method: 'POST',
      url: '/auth/login',
      data: { username, password },
    });
  }

  /**
   * Get current user
   */
  async getCurrentUser(): Promise<User> {
    return this.request<User>({
      method: 'GET',
      url: '/auth/me',
    });
  }

  /**
   * Get absence settings (minimum advance notice in days, 0 = no restriction)
   */
  async getAbsenceConfig(): Promise<{ min_advance_days: number }> {
    return this.request<{ min_advance_days: number }>({
      method: 'GET',
      url: '/absences/config',
    });
  }

  /**
   * Create absence
   */
  async createAbsence(data: CreateAbsenceRequest): Promise<Absence> {
    return this.request<Absence>({
      method: 'POST',
      url: '/absences/',  // Trailing slash to avoid 307 redirect
      data,
    });
  }

  /**
   * Get absences
   */
  async getAbsences(params?: Record<string, unknown>): Promise<Absence[]> {
    return this.request<Absence[]>({
      method: 'GET',
      url: '/absences/',  // Trailing slash to avoid 307 redirect
      params,
    });
  }

  /**
   * Get single absence
   */
  async getAbsence(id: number): Promise<Absence> {
    return this.request<Absence>({
      method: 'GET',
      url: `/absences/${id}`,
    });
  }

  /**
   * Fetch lessons from WebUntis
   */
  async fetchLessons(data: FetchLessonsRequest): Promise<Lesson[]> {
    return this.request<Lesson[]>({
      method: 'POST',
      url: '/absences/fetch-lessons',
      data,
    });
  }

  /**
   * Add lesson to absence
   */
  async addLesson(absenceId: number, lessonData: Lesson): Promise<Lesson> {
    return this.request<Lesson>({
      method: 'POST',
      url: `/absences/${absenceId}/lessons`,
      data: lessonData,
    });
  }

  /**
   * Update lesson in absence
   */
  async updateLesson(
    absenceId: number,
    lessonId: number,
    lessonData: Partial<Lesson>
  ): Promise<Lesson> {
    return this.request<Lesson>({
      method: 'PATCH',
      url: `/absences/${absenceId}/lessons/${lessonId}`,
      data: lessonData,
    });
  }

  /**
   * Hinweise, "Kann entfallen" und Bemerkungen einer offenen Abwesenheit ändern
   * (Datum und Zeiten sind nicht änderbar)
   */
  async reviseAbsence(absenceId: number, revision: AbsenceRevisionRequest): Promise<Absence> {
    return this.request<Absence>({
      method: 'PATCH',
      url: `/absences/${absenceId}/details`,
      data: revision,
    });
  }

  /**
   * Nachrichtenverlauf (Rückfragen, Antworten, Änderungen) laden
   */
  async getMessages(absenceId: number): Promise<AbsenceMessage[]> {
    return this.request<AbsenceMessage[]>({
      method: 'GET',
      url: `/absences/${absenceId}/messages`,
    });
  }

  /**
   * Rückfrage (Planung/Abteilungsleitung) bzw. Antwort (Lehrkraft) senden
   */
  async postMessage(absenceId: number, body: string): Promise<AbsenceMessage> {
    return this.request<AbsenceMessage>({
      method: 'POST',
      url: `/absences/${absenceId}/messages`,
      data: { body },
    });
  }

  /**
   * Approve absence (department head)
   */
  async approveAbsence(
    absenceId: number,
    approved: boolean,
    feedback?: string
  ): Promise<Absence> {
    return this.request<Absence>({
      method: 'POST',
      url: `/absences/${absenceId}/approve`,
      data: { approved, feedback },
    });
  }

  /**
   * Complete absence (planner)
   */
  async completeAbsence(absenceId: number, feedback?: string): Promise<Absence> {
    return this.request<Absence>({
      method: 'POST',
      url: `/absences/${absenceId}/complete`,
      data: { feedback },
    });
  }

  /**
   * Delete absence (admin/planner)
   */
  async deleteAbsence(absenceId: number): Promise<{ message: string }> {
    return this.request<{ message: string }>({
      method: 'DELETE',
      url: `/absences/${absenceId}`,
    });
  }

  /**
   * Get teachers (admin only) — reads directly from WordPress user meta,
   * returns all WP users with an vertretungsflow_webuntis_code set.
   */
  async getTeachers(): Promise<TeacherInfo[]> {
    const nonce = typeof window !== 'undefined' && window.vertretungsflowConfig?.nonce;
    const response = await axios.get('/wp-json/vertretungsflow/v1/teachers', {
      withCredentials: true,
      headers: { 'X-WP-Nonce': nonce || '' },
    });
    return response.data;
  }

  /**
   * Get users (admin only)
   */
  async getUsers(params?: Record<string, unknown>): Promise<User[]> {
    return this.request<User[]>({
      method: 'GET',
      url: '/admin/users',
      params,
    });
  }

  /**
   * Update user (admin only)
   */
  async updateUser(userId: number, data: Partial<User>): Promise<User> {
    return this.request<User>({
      method: 'PATCH',
      url: `/users/${userId}`,
      data,
    });
  }

  /**
   * Upload attachment to absence
   */
  async uploadAttachment(absenceId: number, file: File): Promise<Attachment> {
    const formData = new FormData();
    formData.append('file', file);

    // Get WordPress nonce
    const nonce = typeof window !== 'undefined' && window.vertretungsflowConfig?.nonce;

    // Use dedicated file upload proxy endpoint (not the regular JSON proxy)
    const uploadUrl = `/wp-json/vertretungsflow/v1/proxy/upload/${absenceId}`;

    const response = await axios.post(uploadUrl, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        'X-WP-Nonce': nonce || '',
      },
      withCredentials: true, // WordPress session cookies
    });

    return response.data;
  }

  /**
   * Delete attachment
   */
  async deleteAttachment(absenceId: number, attachmentId: number): Promise<{ message: string }> {
    return this.request<{ message: string }>({
      method: 'DELETE',
      url: `/absences/${absenceId}/attachments/${attachmentId}`,
    });
  }

  /**
   * Get download URL for attachment
   */
  getAttachmentDownloadUrl(absenceId: number, attachmentId: number): string {
    // Use WordPress proxy for auth-protected download. A plain link cannot send
    // the X-WP-Nonce header, so the nonce goes in _wpnonce (WordPress checks
    // either one; without it the request counts as logged out).
    const url = `/wp-json/vertretungsflow/v1/proxy/download/${absenceId}/${attachmentId}`;
    const nonce = typeof window !== 'undefined' && window.vertretungsflowConfig?.nonce;
    return nonce ? `${url}?_wpnonce=${encodeURIComponent(nonce)}` : url;
  }

  /**
   * Download pre-filled PDF form for absence
   * Returns blob for immediate browser download
   */
  async downloadPDFForm(absenceId: number, formType: string): Promise<Blob> {
    if (this.useProxy) {
      // Use dedicated WordPress PDF proxy endpoint
      const nonce = typeof window !== 'undefined' && window.vertretungsflowConfig?.nonce;
      const pdfProxyUrl = `/wp-json/vertretungsflow/v1/proxy/pdf/${absenceId}/${formType}`;

      const response = await axios.get(
        pdfProxyUrl,
        {
          responseType: 'blob',
          withCredentials: true,
          headers: {
            'X-WP-Nonce': nonce || ''
          }
        }
      );

      return response.data;
    } else {
      // Direct backend call with blob response type
      const response = await this.client.get(
        `/absences/${absenceId}/pdf-forms/${formType}`,
        {
          responseType: 'blob'
        }
      );

      return response.data;
    }
  }
}

// Export singleton instance
const api = new APIClient();
export default api;
