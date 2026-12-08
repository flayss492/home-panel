const BASE = import.meta.env.VITE_API_URL ?? ''

async function request(method, path, { params, body } = {}) {
  const qs = params ? '?' + new URLSearchParams(params) : ''
  const res = await fetch(`${BASE}${path}${qs}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw new Error((await res.text()) || `Ошибка ${res.status}`)
  return res.status === 204 ? null : res.json()
}

export const api = {
  get: (path, params) => request('GET', path, { params }),
  post: (path, body) => request('POST', path, { body }),
  patch: (path, body) => request('PATCH', path, { body }),
  delete: (path) => request('DELETE', path),
}
