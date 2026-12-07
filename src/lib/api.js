const configuredApiUrl = import.meta.env.VITE_API_URL;
const isLocalHost = typeof window === 'undefined'
  || window.location.hostname === 'localhost'
  || window.location.hostname === '127.0.0.1';
const configuredApiIsLocal = configuredApiUrl
  && /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?(?:\/|$)/i.test(configuredApiUrl);
const productionApiHost = typeof window !== 'undefined' && window.location.hostname.startsWith('admin.')
  ? window.location.hostname.slice('admin.'.length)
  : typeof window !== 'undefined' ? window.location.hostname : '';
const productionApiUrl = typeof window === 'undefined'
  ? configuredApiUrl
  : `${window.location.protocol}//api.${productionApiHost}`;
const API_BASE = isLocalHost
  ? (configuredApiUrl || 'http://127.0.0.1:8000')
  : (configuredApiUrl && !configuredApiIsLocal ? configuredApiUrl : productionApiUrl);

export function apiUrl(path) {
  if (!path) return '';
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE}${path.startsWith('/') ? path : `/${path}`}`;
}

export async function request(path, options = {}) {
  const headers = { ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}), ...options.headers };
  let response;
  try {
    response = await fetch(apiUrl(path), { ...options, headers, body: options.body instanceof FormData ? options.body : options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body });
  } catch (cause) {
    if (cause.name === 'AbortError') throw cause;
    const error = new Error('Tidak dapat terhubung ke server. Periksa koneksi dan pastikan backend sedang berjalan.');
    error.cause = cause;
    throw error;
  }
  if (response.status === 204) return null;
  if (options.responseType === 'blob' && response.ok) {
    const disposition = response.headers.get('content-disposition') || '';
    const encodedName = disposition.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
    const plainName = disposition.match(/filename="?([^";]+)"?/i)?.[1];
    const filename = encodedName ? decodeURIComponent(encodedName) : (plainName || 'portfolio-backup.dump');
    return { blob: await response.blob(), filename };
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail ?? data.message;
    const missingDatabaseRoute = response.status === 404 && path.startsWith('/api/admin/database/');
    const message = missingDatabaseRoute
      ? `Endpoint ${path} tidak ditemukan di ${API_BASE}. Backend belum memuat route terbaru atau alamat API salah. Restart/redeploy backend dan pastikan VITE_API_URL mengarah ke backend ini.`
      : typeof detail === 'string'
      ? detail
      : Array.isArray(detail)
        ? detail.map(item => item.msg).filter(Boolean).join(', ')
        : `Request gagal (${response.status})`;
    const error = new Error(response.status === 429 ? 'Terlalu banyak percobaan login. Silakan tunggu beberapa menit lalu coba lagi.' : message);
    error.status = response.status;
    throw error;
  }
  return data;
}

export const adminApi = {
  login: (credentials) => request('/api/auth/login', { method: 'POST', body: credentials }),
  me: (token, signal) => request('/api/auth/me', { token, signal }),
  changePassword: (token, body) => request('/api/auth/change-password', { method: 'POST', token, body }),
  backupDatabase: (token, password) => request('/api/admin/database/backup', { method: 'POST', token, body: { password }, responseType: 'blob' }),
  clearDatabase: (token, password) => request('/api/admin/database/clear', { method: 'POST', token, body: { password } }),
  getDatabaseBackups: (token) => request('/api/admin/database/backups', { token }),
  restoreDatabase: (token, password, backupName) => { const body = new FormData(); body.append('password', password); body.append('backup_name', backupName); return request('/api/admin/database/restore', { method: 'POST', token, body }); },
  changeDatabaseUserPassword: (token, body) => request('/api/admin/database/change-user-password', { method: 'POST', token, body }),
  overview: (token) => request('/api/admin/overview', { token }),
  getProfile: (token) => request('/api/admin/profile', { token }),
  saveProfile: (token, body) => request('/api/admin/profile', { method: 'PUT', token, body }),
  deleteProfile: (token) => request('/api/admin/profile', { method: 'DELETE', token }),
  getSkills: (token) => request('/api/admin/skills', { token }),
  saveSkill: (token, body, id) => request(id ? `/api/admin/skills/${id}` : '/api/admin/skills', { method: id ? 'PUT' : 'POST', token, body }),
  deleteSkill: (token, id) => request(`/api/admin/skills/${id}`, { method: 'DELETE', token }),
  getExperiences: (token) => request('/api/admin/experiences', { token }),
  saveExperience: (token, body, id) => request(id ? `/api/admin/experiences/${id}` : '/api/admin/experiences', { method: id ? 'PUT' : 'POST', token, body }),
  deleteExperience: (token, id) => request(`/api/admin/experiences/${id}`, { method: 'DELETE', token }),
  getPortfolios: (token) => request('/api/admin/portfolio', { token }),
  savePortfolio: (token, body, id) => request(id ? `/api/admin/portfolio/${id}` : '/api/admin/portfolio', { method: id ? 'PUT' : 'POST', token, body }),
  deletePortfolio: (token, id) => request(`/api/admin/portfolio/${id}`, { method: 'DELETE', token }),
  getProjects: (token) => request('/api/admin/projects', { token }),
  saveProject: (token, body, id) => request(id ? `/api/admin/projects/${id}` : '/api/admin/projects', { method: id ? 'PUT' : 'POST', token, body }),
  deleteProject: (token, id) => request(`/api/admin/projects/${id}`, { method: 'DELETE', token }),
  getProjectCategories: (token, projectId) => request(`/api/admin/projects/${projectId}/categories`, { token }),
  getProjectSpecializations: (token, projectId) => request(`/api/admin/projects/${projectId}/specializations`, { token }),
  getProjectTechnologies: (token, projectId) => request(`/api/admin/projects/${projectId}/technologies`, { token }),
  getProjectSkills: (token, projectId) => request(`/api/admin/projects/${projectId}/skills`, { token }),
  getProjectMethodologies: (token, projectId) => request(`/api/admin/projects/${projectId}/methodologies`, { token }),
  getProjectSections: (token, projectId) => request(`/api/admin/projects/${projectId}/sections`, { token }),
  saveProjectSection: (token, projectId, body, id) => request(id ? `/api/admin/project-sections/${id}` : `/api/admin/projects/${projectId}/sections`, { method: id ? 'PUT' : 'POST', token, body }),
  deleteProjectSection: (token, sectionId) => request(`/api/admin/project-sections/${sectionId}`, { method: 'DELETE', token }),
  getProjectSectionBlocks: (token, sectionId) => request(`/api/admin/project-sections/${sectionId}/blocks`, { token }),
  saveProjectSectionBlock: (token, sectionId, body, id) => request(id ? `/api/admin/project-content-blocks/${id}` : `/api/admin/project-sections/${sectionId}/blocks`, { method: id ? 'PUT' : 'POST', token, body }),
  deleteProjectSectionBlock: (token, blockId) => request(`/api/admin/project-content-blocks/${blockId}`, { method: 'DELETE', token }),
  getProjectResources: (token, projectId) => request(`/api/admin/projects/${projectId}/resources`, { token }),
  saveProjectResource: (token, projectId, body, id) => request(id ? `/api/admin/project-resources/${id}` : `/api/admin/projects/${projectId}/resources`, { method: id ? 'PUT' : 'POST', token, body }),
  deleteProjectResource: (token, resourceId) => request(`/api/admin/project-resources/${resourceId}`, { method: 'DELETE', token }),
  getPortfolioCategories: (token) => request('/api/admin/portfolio-categories', { token }),
  savePortfolioCategory: (token, body, id) => request(id ? `/api/admin/portfolio-categories/${id}` : '/api/admin/portfolio-categories', { method: id ? 'PUT' : 'POST', token, body }),
  deletePortfolioCategory: (token, id) => request(`/api/admin/portfolio-categories/${id}`, { method: 'DELETE', token }),
  getPortfolioSpecializations: (token, categoryId) => request(`/api/admin/portfolio-specializations${categoryId ? `?category_id=${categoryId}` : ''}`, { token }),
  savePortfolioSpecialization: (token, body, id) => request(id ? `/api/admin/portfolio-specializations/${id}` : '/api/admin/portfolio-specializations', { method: id ? 'PUT' : 'POST', token, body }),
  deletePortfolioSpecialization: (token, id) => request(`/api/admin/portfolio-specializations/${id}`, { method: 'DELETE', token }),
  getTechnologies: (token) => request('/api/admin/technologies', { token }),
  saveTechnology: (token, body, id) => request(id ? `/api/admin/technologies/${id}` : '/api/admin/technologies', { method: id ? 'PUT' : 'POST', token, body }),
  deleteTechnology: (token, id) => request(`/api/admin/technologies/${id}`, { method: 'DELETE', token }),
  getMethodologies: (token) => request('/api/admin/methodologies', { token }),
  saveMethodology: (token, body, id) => request(id ? `/api/admin/methodologies/${id}` : '/api/admin/methodologies', { method: id ? 'PUT' : 'POST', token, body }),
  deleteMethodology: (token, id) => request(`/api/admin/methodologies/${id}`, { method: 'DELETE', token }),
  assignProjectCategories: (token, projectId, categoryIds) => request(`/api/admin/projects/${projectId}/categories`, { method: 'POST', token, body: { category_ids: categoryIds } }),
  assignProjectSpecializations: (token, projectId, specializationIds) => request(`/api/admin/projects/${projectId}/specializations`, { method: 'POST', token, body: { specialization_ids: specializationIds } }),
  assignProjectTechnologies: (token, projectId, technologyIds) => request(`/api/admin/projects/${projectId}/technologies`, { method: 'POST', token, body: { technology_ids: technologyIds } }),
  assignProjectSkills: (token, projectId, skillIds) => request(`/api/admin/projects/${projectId}/skills`, { method: 'POST', token, body: { skill_ids: skillIds } }),
  assignProjectMethodologies: (token, projectId, methodologyIds) => request(`/api/admin/projects/${projectId}/methodologies`, { method: 'POST', token, body: { methodology_ids: methodologyIds } }),
  getPages: (token) => request('/api/admin/pages', { token }),
  savePage: (token, slug, body) => request(`/api/admin/pages/${slug}`, { method: 'PUT', token, body }),
  deletePage: (token, slug) => request(`/api/admin/pages/${slug}`, { method: 'DELETE', token }),
  getTranslations: (token, entity, id) => request(`/api/admin/translations/${entity}/${id}`, { token }),
  saveTranslation: (token, entity, id, language, content) => request(`/api/admin/translations/${entity}/${id}/${language}`, { method: 'PUT', token, body: { content } }),
  getSettings: (token) => request('/api/admin/settings', { token }),
  saveSetting: (token, body) => request('/api/admin/settings', { method: 'PUT', token, body }),
  getMessages: (token) => request('/api/admin/messages', { token }),
  readMessage: (token, id) => request(`/api/admin/messages/${id}/read`, { method: 'PATCH', token }),
  deleteMessage: (token, id) => request(`/api/admin/messages/${id}`, { method: 'DELETE', token }),
  upload: (token, file) => { const data = new FormData(); data.append('file', file); return request('/api/admin/upload', { method: 'POST', token, body: data }); },
};
