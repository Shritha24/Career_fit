import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: attach JWT token if available
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (config.data instanceof FormData && config.headers) {
    delete config.headers['Content-Type'];
  }
  return config;
});

// Response interceptor: handle errors safely without destroying session prematurely
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const requestUrl = error.config?.url || '';
      // Only clear session and redirect if /auth/me or specific token renewal explicitly fails
      if (requestUrl.includes('/auth/me')) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        if (!window.location.pathname.includes('/login') && window.location.pathname !== '/') {
          window.location.href = '/';
        }
      }
    }
    return Promise.reject(error);
  }
);

export async function downloadAuthenticatedFile(
  url: string,
  defaultFilename?: string,
  method: 'GET' | 'POST' = 'GET',
  data?: any
): Promise<void> {
  // Normalize URL to start from baseURL if needed
  const targetUrl = url.startsWith('/api/v1') ? url.replace('/api/v1', '') : url;
  
  const response = method === 'POST'
    ? await api.post(targetUrl, data, { responseType: 'blob' })
    : await api.get(targetUrl, { responseType: 'blob' });
  
  let filename = defaultFilename || 'download';
  const disposition = String(response.headers['content-disposition'] || response.headers['Content-Disposition'] || '');
  if (disposition) {
    const filenameMatch = disposition.match(/filename\*?=(?:UTF-8'')?["']?([^"';]+)["']?/i);
    if (filenameMatch && filenameMatch[1]) {
      filename = decodeURIComponent(filenameMatch[1].trim());
    }
  }

  const contentType = String(response.headers['content-type'] || 'application/octet-stream');
  const blob = new Blob([response.data], { type: contentType });
  const downloadUrl = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = downloadUrl;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => window.URL.revokeObjectURL(downloadUrl), 1000);
}

export default api;

