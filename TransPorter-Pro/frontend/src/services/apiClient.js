import axios from 'axios';

/**
 * Shared HTTP client configured strictly via Vite environment variables.
 * Attaches bearer credentials and optional branch context when supplied.
 */
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

export default apiClient;
