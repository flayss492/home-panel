import { ApiError } from '../lib/apiError'

const BASE = import.meta.env.VITE_API_URL ?? ''
const TIMEOUT_MS = 30_000

async function parseErrorMessage(res) {
  const text = await res.text()
  if (!text) return `Ошибка ${res.status}`
  try {
    const json = JSON.parse(text)
    if (Array.isArray(json.detail)) {
      return json.detail
        .map((item) => {
          if (typeof item === 'string') return item
          if (item?.msg) return item.msg
          return String(item)
        })
        .join(' ')
    }
    if (typeof json.detail === 'string') return json.detail
  } catch {
    /* plain text body */
  }
  return text
}

async function request(method, path, { params, body, timeout } = {}) {
  const qs = params ? '?' + new URLSearchParams(params) : ''
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeout ?? TIMEOUT_MS)
  let res
  try {
    const headers = {}
    if (body) headers['Content-Type'] = 'application/json'

    res = await fetch(`${BASE}${path}${qs}`, {
      method,
      credentials: 'include',
      headers: Object.keys(headers).length ? headers : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    })
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw Object.assign(new Error('timeout'), { name: 'AbortError' })
    }
    throw err
  } finally {
    clearTimeout(timer)
  }

  if (!res.ok) {
    const message = await parseErrorMessage(res)
    throw new ApiError(message, { status: res.status, detail: message })
  }
  return res.status === 204 ? null : res.json()
}

export const api = {
  get: (path, params) => request('GET', path, { params }),
  post: (path, body, options) => request('POST', path, { body, ...options }),
  patch: (path, body) => request('PATCH', path, { body }),
  delete: (path) => request('DELETE', path),
}