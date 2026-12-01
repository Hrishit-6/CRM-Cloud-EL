const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

export function getToken() {
  return localStorage.getItem('crm_token');
}

export function setToken(token) {
  if (token) {
    localStorage.setItem('crm_token', token);
  } else {
    localStorage.removeItem('crm_token');
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json')
    ? await response.json()
    : { message: await response.text() };

  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/login')) {
      setToken(null);
      localStorage.removeItem('crm_user');
    }
    const err = new Error(data.error || data.message || `Request failed (${response.status})`);
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}

export const api = {
  // Auth
  login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  register: (payload) => request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  getMe: () => request('/auth/me'),
  updateMe: (payload) => request('/auth/me', { method: 'PUT', body: JSON.stringify(payload) }),

  // Users
  getUsers: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/users${qs ? `?${qs}` : ''}`);
  },
  createUser: (payload) => request('/users', { method: 'POST', body: JSON.stringify(payload) }),
  updateUser: (id, payload) => request(`/users/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteUser: (id) => request(`/users/${id}`, { method: 'DELETE' }),

  // Customers
  getCustomers: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/customers${qs ? `?${qs}` : ''}`);
  },
  getCustomer: (id) => request(`/customers/${id}`),
  createCustomer: (payload) => request('/customers', { method: 'POST', body: JSON.stringify(payload) }),
  updateCustomer: (id, payload) => request(`/customers/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteCustomer: (id) => request(`/customers/${id}`, { method: 'DELETE' }),
  addCustomerInteraction: (id, payload) =>
    request(`/customers/${id}/interactions`, { method: 'POST', body: JSON.stringify(payload) }),

  // Leads
  getLeads: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/leads${qs ? `?${qs}` : ''}`);
  },
  getLead: (id) => request(`/leads/${id}`),
  createLead: (payload) => request('/leads', { method: 'POST', body: JSON.stringify(payload) }),
  updateLead: (id, payload) => request(`/leads/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteLead: (id) => request(`/leads/${id}`, { method: 'DELETE' }),
  addLeadInteraction: (id, payload) =>
    request(`/leads/${id}/interactions`, { method: 'POST', body: JSON.stringify(payload) }),

  // Predictions
  getPredictions: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/predictions${qs ? `?${qs}` : ''}`);
  },
  regeneratePrediction: (leadId) =>
    request(`/predictions/leads/${leadId}/regenerate`, { method: 'POST' }),
  getPredictionMetrics: () => request('/predictions/metrics'),

  // Follow-ups
  getFollowups: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString();
    return request(`/followups${qs ? `?${qs}` : ''}`);
  },
  createFollowup: (payload) => request('/followups', { method: 'POST', body: JSON.stringify(payload) }),
  updateFollowup: (id, payload) => request(`/followups/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteFollowup: (id) => request(`/followups/${id}`, { method: 'DELETE' }),
  runFollowupAutomation: (payload = {}) =>
    request('/followups/run-automation', { method: 'POST', body: JSON.stringify(payload) }),

  // Analytics & Settings
  getDashboardAnalytics: () => request('/analytics/dashboard'),
  getSettings: () => request('/settings'),
  updateSettings: (payload) => request('/settings', { method: 'PUT', body: JSON.stringify(payload) }),
};
