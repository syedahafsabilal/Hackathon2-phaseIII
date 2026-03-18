// frontend/lib/api.js
// Set NEXT_PUBLIC_API_BASE_URL in .env.local for local dev,
// and in your Vercel/deployment env vars for production.
//
// Local:      NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
// Production: NEXT_PUBLIC_API_BASE_URL=https://hafsabilal-todoappxai.hf.space

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

function authHeaders() {
  const token =
    typeof window !== 'undefined' ? localStorage.getItem('token') : null;
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function handleResponse(res) {
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

// ── Auth ────────────────────────────────────────────────────────────────────

export async function register(name, email, password) {
  const res = await fetch(`${API_BASE_URL}/api/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, email, password }),
  });
  return handleResponse(res);
}

export async function login(email, password) {
  const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return handleResponse(res);
}

// ── Tasks ───────────────────────────────────────────────────────────────────

export async function fetchTasks(userId) {
  const res = await fetch(`${API_BASE_URL}/api/${userId}/tasks`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function addTask(userId, title, description = null) {
  const res = await fetch(`${API_BASE_URL}/api/${userId}/tasks`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ title, description }),
  });
  return handleResponse(res);
}

export async function updateTask(userId, taskId, fields) {
  const res = await fetch(`${API_BASE_URL}/api/${userId}/tasks/${taskId}`, {
    method: 'PUT',
    headers: authHeaders(),
    body: JSON.stringify(fields),
  });
  return handleResponse(res);
}

export async function completeTask(userId, taskId) {
  const res = await fetch(
    `${API_BASE_URL}/api/${userId}/tasks/${taskId}/complete`,
    { method: 'PATCH', headers: authHeaders() }
  );
  return handleResponse(res);
}

export async function deleteTask(userId, taskId) {
  const res = await fetch(`${API_BASE_URL}/api/${userId}/tasks/${taskId}`, {
    method: 'DELETE',
    headers: authHeaders(),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Delete failed (${res.status})`);
  }
}

// ── Chat ────────────────────────────────────────────────────────────────────

export async function sendMessage(userId, message) {
  const res = await fetch(`${API_BASE_URL}/api/${userId}/chat`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ message }),
  });
  return handleResponse(res);
}

export async function getConversation(userId) {
  const res = await fetch(`${API_BASE_URL}/api/${userId}/conversations`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}
