// Centralised API layer — all fetch() calls live here.
// Vite proxies /api → localhost:8000 in dev; nginx proxies it in Docker.

async function request(path, options = {}) {
  const res = await fetch(path, options)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export const api = {
  // State
  getState:   () => fetch('/api/state').then(r => r.ok ? r.json() : null).catch(() => null),
  clearState: () => request('/api/state/clear', { method: 'POST' }),

  // Resume
  uploadResume: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/api/upload-resume', { method: 'POST', body: fd })
  },

  // Run
  startRun: (config) => request('/api/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  }),
  streamRun: (runId) => new EventSource(`/api/run/${runId}/stream`),

  // Emails
  getEmails:    ()         => request('/api/emails'),
  updateEmail:  (id, data) => request(`/api/emails/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }),
  approveEmail: (id) => request(`/api/emails/${id}/approve`, { method: 'POST' }),
  skipEmail:    (id) => request(`/api/emails/${id}/skip`,    { method: 'POST' }),
  unskipEmail:  (id) => request(`/api/emails/${id}/unskip`,  { method: 'POST' }),

  // Send & export
  sendEmails:   (body = {}) => request('/api/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }),
  exportEmails: () => window.open('/api/export', '_blank'),

  // History
  getHistory: () => request('/api/history'),
}
