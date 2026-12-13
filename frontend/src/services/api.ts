import axios from 'axios';

const URL_STORAGE_KEY = 'pikachu_api_base_url';
const TOKEN_STORAGE_KEY = 'pikachu_api_token';

const isLocalHost =
  typeof window !== 'undefined' &&
  (window.location.hostname === 'localhost' ||
    window.location.hostname === '127.0.0.1' ||
    window.location.protocol === 'file:');

export function getStoredApiBaseUrl(): string {
  try {
    return localStorage.getItem(URL_STORAGE_KEY) || '';
  } catch {
    return '';
  }
}

export function setStoredApiBaseUrl(url: string): void {
  try {
    const cleaned = url.trim().replace(/\/+$/, '');
    if (cleaned) {
      localStorage.setItem(URL_STORAGE_KEY, cleaned);
    } else {
      localStorage.removeItem(URL_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

export function resolveApiBaseUrl(): string {
  const override = getStoredApiBaseUrl();
  if (override) return override;
  const envUrl = import.meta.env.VITE_API_BASE_URL;
  if (envUrl && envUrl.trim()) return envUrl.trim().replace(/\/+$/, '');
  return isLocalHost ? 'http://127.0.0.1:8765/api' : '';
}

export const API_BASE = resolveApiBaseUrl();

export function getStoredApiToken(): string {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY) || '';
  } catch {
    return '';
  }
}

export function setStoredApiToken(token: string): void {
  try {
    if (token.trim()) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token.trim());
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

export const api = axios.create({
  baseURL: API_BASE || '/api',
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const currentBase = resolveApiBaseUrl();
  if (!currentBase) {
    return Promise.reject(
      new Error('Backend Disconnected: VITE_API_BASE_URL is not configured. Open Settings to set your backend URL.')
    );
  }
  config.baseURL = currentBase;
  const tok = getStoredApiToken();
  if (tok) {
    config.headers['X-Pikachu-Token'] = tok;
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    const ctype = String(response.headers?.['content-type'] || '');
    if (typeof response.data === 'string' && (ctype.includes('text/html') || response.data.trim().startsWith('<'))) {
      return Promise.reject(
        new Error('Backend Disconnected: Received HTML instead of JSON API response. Check VITE_API_BASE_URL.')
      );
    }
    return response;
  },
  (error) => Promise.reject(error)
);

export const studioApi = {
  getHealth: () => api.get('/health').then((r) => r.data),
  getDashboard: () => api.get('/dashboard').then((r) => r.data),
  getHardware: () => api.get('/system/hardware').then((r) => r.data),
  getSystemStatus: () => api.get('/system/status').then((r) => r.data),

  generateTopic: (payload: Record<string, unknown>) => api.post('/topics/generate', payload).then((r) => r.data),
  getTopics: () => api.get('/topics').then((r) => (Array.isArray(r.data) ? r.data : [])),

  generateStory: (payload: Record<string, unknown>) => api.post('/stories/generate', payload).then((r) => r.data),
  getStories: () => api.get('/stories').then((r) => (Array.isArray(r.data) ? r.data : [])),

  generateCharacter: (payload: Record<string, unknown>) => api.post('/characters/generate', payload).then((r) => r.data),
  getCharacters: () => api.get('/characters').then((r) => (Array.isArray(r.data) ? r.data : [])),

  generateVideo: (payload: Record<string, unknown> = {}, sync = false) =>
    api.post(`/videos/generate?sync=${sync}`, payload).then((r) => r.data),
  getVideos: (status?: string) =>
    api.get('/videos', { params: status ? { status } : {} }).then((r) => (Array.isArray(r.data) ? r.data : [])),
  getVideo: (id: string) => api.get(`/videos/${id}`).then((r) => r.data),
  deleteVideo: (id: string) => api.delete(`/videos/${id}`).then((r) => r.data),
  approveVideo: (id: string, payload: { destinations: string[]; scheduled_publish_ist: string; notes?: string }) =>
    api.post(`/videos/${id}/approve`, payload).then((r) => r.data),
  rejectVideo: (id: string, reason: string) => api.post(`/videos/${id}/reject`, { reason }).then((r) => r.data),

  getYoutubeAuth: () => api.get('/youtube/auth').then((r) => r.data),
  getYoutubeStatus: () => api.get('/youtube/status').then((r) => r.data),
  disconnectYoutube: () => api.post('/youtube/disconnect').then((r) => r.data),
  uploadYoutubePrivateTest: (video_id: string, confirm_upload: boolean) =>
    api.post('/youtube/upload-private-test', { video_id, confirm_upload }).then((r) => r.data),
  publishYoutube: (payload: {
    video_id: string;
    mode: 'public_now' | 'scheduled' | 'private_test';
    scheduled_publish_ist?: string;
    confirm_publish: boolean;
  }) => api.post('/youtube/publish', payload).then((r) => r.data),
  changeYoutubeVisibility: (payload: {
    video_id: string;
    mode: 'public_now' | 'scheduled';
    scheduled_publish_ist?: string;
    confirm_change: boolean;
  }) => api.post('/youtube/change-visibility', payload).then((r) => r.data),
  getYoutubeUploadStatus: (video_id: string) =>
    api.get(`/youtube/upload-status/${video_id}`).then((r) => r.data),

  schedulePublishing: (payload: { video_id: string; platforms: string[]; scheduled_publish_ist: string }) =>
    api.post('/publishing/schedule', payload).then((r) => r.data),
  getPublishingHistory: () => api.get('/publishing/history').then((r) => (Array.isArray(r.data) ? r.data : [])),

  getDailyAnalytics: () => api.get('/analytics/daily').then((r) => r.data),

  startAutomation: () => api.post('/automation/start').then((r) => r.data),
  pauseAutomation: () => api.post('/automation/pause').then((r) => r.data),
  stopAutomation: () => api.post('/automation/stop').then((r) => r.data),
  getAutomationStatus: () => api.get('/automation/status').then((r) => r.data),

  getSettings: () => api.get('/settings').then((r) => r.data),
  updateSettings: (payload: Record<string, unknown>) => api.put('/settings', payload).then((r) => r.data),
  getLogs: () => api.get('/logs').then((r) => r.data),
};
