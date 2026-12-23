import axios from 'axios';

/**
 * Shared Axios instance configured strictly via Vite environment variables.
 * Automatically injects JWT Bearer credentials and optional branch context
 * once the FastAPI backend is connected.
 */
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('tp_access_token');
  const selectedBranchId = localStorage.getItem('tp_branch_id');

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (selectedBranchId && selectedBranchId !== 'ALL') {
    config.headers['X-Branch-ID'] = selectedBranchId;
  }
  return config;
});

export default apiClient;
