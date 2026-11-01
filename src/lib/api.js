const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export function apiUrl(path) {
  if (!path) return '';
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE}${path.startsWith('/') ? path : `/${path}`}`;
}

export async function request(path, options = {}) {
  const headers = { ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}), ...options.headers };
  const response = await fetch(apiUrl(path), { ...options, headers, body: options.body instanceof FormData ? options.body : options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || data.message || `Request gagal (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return data;
}

export const adminApi = {
  login: (credentials) => request('/api/auth/login', { method: 'POST', body: credentials }),
  me: (token, signal) => request('/api/auth/me', { token, signal }),
  changePassword: (token, body) => request('/api/auth/change-password', { method: 'POST', token, body }),
  overview: (token) => request('/api/admin/overview', { token }),
  getProfile: (token) => request('/api/admin/profile', { token }),
  saveProfile: (token, body) => request('/api/admin/profile', { method: 'PUT', token, body }),
  getSkills: (token) => request('/api/admin/skills', { token }),
  saveSkill: (token, body, id) => request(id ? `/api/admin/skills/${id}` : '/api/admin/skills', { method: id ? 'PUT' : 'POST', token, body }),
  deleteSkill: (token, id) => request(`/api/admin/skills/${id}`, { method: 'DELETE', token }),
  getPortfolios: (token) => request('/api/admin/portfolio', { token }),
  savePortfolio: (token, body, id) => request(id ? `/api/admin/portfolio/${id}` : '/api/admin/portfolio', { method: id ? 'PUT' : 'POST', token, body }),
  deletePortfolio: (token, id) => request(`/api/admin/portfolio/${id}`, { method: 'DELETE', token }),
  getProjects: (token) => request('/api/admin/projects', { token }),
  saveProject: (token, body, id) => request(id ? `/api/admin/projects/${id}` : '/api/admin/projects', { method: id ? 'PUT' : 'POST', token, body }),
  deleteProject: (token, id) => request(`/api/admin/projects/${id}`, { method: 'DELETE', token }),
  getPages: (token) => request('/api/admin/pages', { token }),
  savePage: (token, slug, body) => request(`/api/admin/pages/${slug}`, { method: 'PUT', token, body }),
  getSettings: (token) => request('/api/admin/settings', { token }),
  saveSetting: (token, body) => request('/api/admin/settings', { method: 'PUT', token, body }),
  getMessages: (token) => request('/api/admin/messages', { token }),
  readMessage: (token, id) => request(`/api/admin/messages/${id}/read`, { method: 'PATCH', token }),
  deleteMessage: (token, id) => request(`/api/admin/messages/${id}`, { method: 'DELETE', token }),
  upload: (token, file) => { const data = new FormData(); data.append('file', file); return request('/api/admin/upload', { method: 'POST', token, body: data }); },
};
