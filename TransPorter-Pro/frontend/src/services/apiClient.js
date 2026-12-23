import axios from 'axios';

/**
 * Shared Axios instance configured via Vite environment variables.
 * Holds Bearer access and refresh tokens strictly in JS memory rather than
 * localStorage/sessionStorage, with a single-flight 401 token-refresh interceptor.
 */
let inMemoryAccessToken = null;
let inMemoryRefreshToken = null;
let inMemoryBranchId = null;
let sessionExpiredHandler = null;
let tokenRotatedHandler = null;
let refreshPromise = null;

const AUTH_BYPASS_PATHS = [
  '/auth/login',
  '/auth/refresh',
  '/auth/logout',
  '/auth/forgot-password',
  '/auth/reset-password',
  '/auth/accept-invite',
];

export function setAuthToken(token) {
  inMemoryAccessToken = token || null;
}

export function getAuthToken() {
  return inMemoryAccessToken;
}

export function setRefreshToken(token) {
  inMemoryRefreshToken = token || null;
}

export function getRefreshToken() {
  return inMemoryRefreshToken;
}

export function setSessionHandlers({ onSessionExpired, onTokenRotated } = {}) {
  sessionExpiredHandler = typeof onSessionExpired === 'function' ? onSessionExpired : null;
  tokenRotatedHandler = typeof onTokenRotated === 'function' ? onTokenRotated : null;
}

export function setSelectedBranchHeader(branchId) {
  inMemoryBranchId = branchId && branchId !== 'ALL' ? branchId : null;
}

export function clearLegacyClientStorage() {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.removeItem('tp_access_token');
      window.localStorage.removeItem('tp_refresh_token');
      window.localStorage.removeItem('tp_branch_id');
    }
  } catch {
    // Ignore storage access errors in restricted iframe/browser contexts.
  }
}

export function extractApiErrorMessage(err, fallback = 'Request failed. Please try again.') {
  if (!err) return fallback;
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (err?.code === 'ECONNABORTED') return 'Request timed out while contacting the server.';
  if (!err?.response) return 'Unable to reach the backend API server.';
  return fallback;
}

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

const apiClient = axios.create({
  baseURL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

const refreshClient = axios.create({
  baseURL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  if (inMemoryAccessToken) {
    config.headers.Authorization = `Bearer ${inMemoryAccessToken}`;
  }
  if (inMemoryBranchId) {
    config.headers['X-Branch-ID'] = inMemoryBranchId;
  }
  return config;
});

function isBypassedAuthUrl(url = '') {
  return AUTH_BYPASS_PATHS.some((path) => url.includes(path));
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error?.config;
    const status = error?.response?.status;

    if (
      status !== 401 ||
      !originalRequest ||
      originalRequest._retried ||
      isBypassedAuthUrl(originalRequest.url || '')
    ) {
      return Promise.reject(error);
    }

    if (!inMemoryRefreshToken) {
      if (sessionExpiredHandler) sessionExpiredHandler();
      return Promise.reject(error);
    }

    originalRequest._retried = true;

    try {
      if (!refreshPromise) {
        const tokenToExchange = inMemoryRefreshToken;
        refreshPromise = refreshClient
          .post('/auth/refresh', { refresh_token: tokenToExchange })
          .then((resp) => {
            const data = resp.data;
            inMemoryAccessToken = data.access_token || null;
            inMemoryRefreshToken = data.refresh_token || null;
            if (tokenRotatedHandler) tokenRotatedHandler(data);
            return data.access_token;
          })
          .finally(() => {
            refreshPromise = null;
          });
      }

      const nextAccessToken = await refreshPromise;
      if (!nextAccessToken) {
        throw new Error('Refresh response did not include an access token.');
      }
      originalRequest.headers.Authorization = `Bearer ${nextAccessToken}`;
      return apiClient(originalRequest);
    } catch (refreshError) {
      inMemoryAccessToken = null;
      inMemoryRefreshToken = null;
      if (sessionExpiredHandler) sessionExpiredHandler();
      return Promise.reject(refreshError);
    }
  },
);

export default apiClient;
