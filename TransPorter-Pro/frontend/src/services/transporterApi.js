import apiClient from './apiClient';

/**
 * Versioned FastAPI endpoint wrappers (/api/v1/*).
 * Never returns fabricated fallback data on API errors.
 */
export const transporterApi = {
  auth: {
    login: (payload) => apiClient.post('/auth/login', payload),
    refresh: (payload) => apiClient.post('/auth/refresh', payload),
    logout: (payload) => apiClient.post('/auth/logout', payload),
    logoutAll: () => apiClient.post('/auth/logout-all'),
    sessions: () => apiClient.get('/auth/sessions'),
    me: () => apiClient.get('/auth/me'),
    updateMe: (payload) => apiClient.patch('/auth/me', payload),
    changePassword: (payload) => apiClient.post('/auth/change-password', payload),
    forgotPassword: (payload) => apiClient.post('/auth/forgot-password', payload),
    resetPassword: (payload) => apiClient.post('/auth/reset-password', payload),
    acceptInvite: (payload) => apiClient.post('/auth/accept-invite', payload),
  },
  users: {
    list: (params) => apiClient.get('/users', { params }),
    get: (userId) => apiClient.get(`/users/${userId}`),
    create: (payload) => apiClient.post('/users', payload),
    invite: (payload) => apiClient.post('/users/invite', payload),
    update: (userId, payload) => apiClient.patch(`/users/${userId}`, payload),
    deactivate: (userId) => apiClient.delete(`/users/${userId}`),
    activate: (userId) => apiClient.post(`/users/${userId}/activate`),
    revokeSessions: (userId) => apiClient.post(`/users/${userId}/revoke-sessions`),
    auditEvents: (userId, params) => apiClient.get(`/users/${userId}/audit-events`, { params }),
  },
  branches: {
    list: () => apiClient.get('/branches'),
    get: (branchId) => apiClient.get(`/branches/${branchId}`),
    create: (payload) => apiClient.post('/branches', payload),
    update: (branchId, payload) => apiClient.patch(`/branches/${branchId}`, payload),
    deactivate: (branchId) => apiClient.delete(`/branches/${branchId}`),
    performance: (branchId) => apiClient.get(`/branches/${branchId}/performance`),
  },
  hubs: {
    list: (params) => apiClient.get('/hubs', { params }),
    create: (payload) => apiClient.post('/hubs', payload),
    update: (hubId, payload) => apiClient.patch(`/hubs/${hubId}`, payload),
    deactivate: (hubId) => apiClient.delete(`/hubs/${hubId}`),
  },
  fleet: {
    list: (params) => apiClient.get('/fleet', { params }),
    get: (vehicleId) => apiClient.get(`/fleet/${vehicleId}`),
    create: (payload) => apiClient.post('/fleet', payload),
    update: (vehicleId, payload) => apiClient.patch(`/fleet/${vehicleId}`, payload),
    deactivate: (vehicleId) => apiClient.delete(`/fleet/${vehicleId}`),
    maintenance: (vehicleId) => apiClient.get(`/fleet/${vehicleId}/maintenance`),
    addMaintenance: (vehicleId, payload) => apiClient.post(`/fleet/${vehicleId}/maintenance`, payload),
    assignments: (vehicleId) => apiClient.get(`/fleet/${vehicleId}/assignments`),
    assignDriver: (vehicleId, payload) => apiClient.post(`/fleet/${vehicleId}/assignments`, payload),
    releaseAssignment: (vehicleId, assignmentId, payload) =>
      apiClient.post(`/fleet/${vehicleId}/assignments/${assignmentId}/release`, payload),
  },
  drivers: {
    list: (params) => apiClient.get('/drivers', { params }),
    get: (driverId) => apiClient.get(`/drivers/${driverId}`),
    create: (payload) => apiClient.post('/drivers', payload),
    update: (driverId, payload) => apiClient.patch(`/drivers/${driverId}`, payload),
    deactivate: (driverId) => apiClient.delete(`/drivers/${driverId}`),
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
