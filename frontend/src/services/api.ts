const BASE_URL = (import.meta.env.VITE_API_URL as string) || ''

export function getToken(role: 'organizer' | 'guest'): string | null {
  return localStorage.getItem(role === 'organizer' ? 'ss_org_token' : 'ss_guest_token')
}

export function setToken(role: 'organizer' | 'guest', token: string | null) {
  const key = role === 'organizer' ? 'ss_org_token' : 'ss_guest_token'
  if (token) {
    localStorage.setItem(key, token)
  } else {
    localStorage.removeItem(key)
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { role?: 'organizer' | 'guest' | 'none' } = {},
): Promise<T> {
  const { role = 'organizer', headers, ...rest } = options
  const h: Record<string, string> = { ...(headers as Record<string, string>) }

  if (!(rest.body instanceof FormData) && !h['Content-Type']) {
    h['Content-Type'] = 'application/json'
  }
  if (role !== 'none') {
    const token = getToken(role)
    if (token) h['Authorization'] = `Bearer ${token}`
  }

  const res = await fetch(`${BASE_URL}${path}`, { ...rest, headers: h })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (typeof data?.detail === 'string') detail = data.detail
      else if (Array.isArray(data?.detail) && data.detail[0]?.msg) detail = data.detail[0].msg
    } catch {
      // ignore json parse error
    }
    throw new Error(detail)
  }
  return res.json()
}

export const api = {
  get: <T>(path: string, role: 'organizer' | 'guest' | 'none' = 'organizer') =>
    request<T>(path, { method: 'GET', role }),
  post: <T>(path: string, body?: any, role: 'organizer' | 'guest' | 'none' = 'organizer') =>
    request<T>(path, {
      method: 'POST',
      body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
      role,
    }),
  put: <T>(path: string, body?: any, role: 'organizer' | 'guest' | 'none' = 'organizer') =>
    request<T>(path, {
      method: 'PUT',
      body: JSON.stringify(body ?? {}),
      role,
    }),
}

export function buildWsUrl(path: string): string {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const host = BASE_URL ? new URL(BASE_URL).host : window.location.host
  return `${protocol}//${host}${path}`
}

export async function fetchAuthorizedAudioBlobUrl(audioPath: string, role: 'organizer' | 'guest'): Promise<string> {
  const token = getToken(role)
  const res = await fetch(`${BASE_URL}${audioPath}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) throw new Error('Unable to load audio recording')
  const blob = await res.blob()
  return URL.createObjectURL(blob)
}
