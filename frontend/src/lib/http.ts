import { getAccessToken } from '@/lib/auth'
import { env } from '@/lib/env'

const TIMEOUT_MS = 15_000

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

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${env.API_BASE_URL}${path}`, {
      method,
      headers: { 'content-type': 'application/json', ...(await authHeaders()) },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running.", null)
  }
  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null)
    const detail = (payload as { detail?: unknown } | null)?.detail
    throw new ApiError(typeof detail === 'string' ? detail : `Request failed (${response.status})`, response.status)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
