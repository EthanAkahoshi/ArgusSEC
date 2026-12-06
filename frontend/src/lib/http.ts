import { getAccessToken } from '@/lib/auth'
import { env } from '@/lib/env'

const TIMEOUT_MS = 15_000
// Uploading or downloading a PDF of up to 20 MB on a slow connection.
const FILE_TIMEOUT_MS = 120_000

export class ApiError extends Error {
  status: number | null
  // True when no response arrived at all: offline, CORS rejection, DNS failure or timeout.
  isNetworkError: boolean

  constructor(message: string, status: number | null) {
    super(message)
    this.status = status
    this.isNetworkError = status === null
  }
}

export async function authHeaders(): Promise<Record<string, string>> {
  const token = await getAccessToken()
  return token ? { authorization: `Bearer ${token}` } : {}
}

async function send(method: string, path: string, init: RequestInit, timeout = TIMEOUT_MS): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`${env.API_BASE_URL}${path}`, {
      ...init,
      method,
      headers: { ...init.headers, ...(await authHeaders()) },
      signal: AbortSignal.timeout(timeout),
    })
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running.", null)
  }
  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null)
    const detail = (payload as { detail?: unknown } | null)?.detail
    throw new ApiError(typeof detail === 'string' ? detail : `Request failed (${response.status})`, response.status)
  }
  return response
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await send(method, path, {
    headers: { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

// The browser sets the multipart content type, with its boundary, from the FormData itself.
export async function upload<T>(path: string, form: FormData): Promise<T> {
  return (await (await send('POST', path, { body: form }, FILE_TIMEOUT_MS)).json()) as T
}

export async function download(path: string): Promise<Blob> {
  return (await send('GET', path, {}, FILE_TIMEOUT_MS)).blob()
}
