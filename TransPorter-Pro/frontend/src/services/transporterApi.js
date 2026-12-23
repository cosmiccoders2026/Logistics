import apiClient from './apiClient';

/**
 * Versioned FastAPI endpoint wrappers (/api/v1/*).
 * Currently UI pages operate against isolated demonstration datasets inside
 * src/data/mockData.js. Flip VITE_USE_MOCK_DATA=false to bind live endpoints.
 */
export const transporterApi = {
  auth: {
    login: (payload) => apiClient.post('/auth/login', payload),
    refresh: (payload) => apiClient.post('/auth/refresh', payload),
    logout: () => apiClient.post('/auth/logout'),
  },
  branches: {
    list: () => apiClient.get('/branches'),
  },
  hubs: {
    list: (params) => apiClient.get('/hubs', { params }),
  },
  fleet: {
    list: (params) => apiClient.get('/fleet', { params }),
    create: (payload) => apiClient.post('/fleet', payload),
  },
  drivers: {
    list: (params) => apiClient.get('/drivers', { params }),
    create: (payload) => apiClient.post('/drivers', payload),
  },
  shipments: {
    list: (params) => apiClient.get('/shipments', { params }),
    create: (payload) => apiClient.post('/shipments', payload),
  },
  trips: {
    list: (params) => apiClient.get('/trips', { params }),
    create: (payload) => apiClient.post('/trips', payload),
  },
  tracking: {
    byTrip: (tripId) => apiClient.get(`/tracking/trips/${tripId}`),
  },
  optimization: {
    plan: (payload) => apiClient.post('/optimization/plan', payload),
  },
  billing: {
    invoices: (params) => apiClient.get('/billing/invoices', { params }),
  },
  reports: {
    summary: (params) => apiClient.get('/reports/summary', { params }),
  },
};
