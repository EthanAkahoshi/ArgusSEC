import type { FailureReason } from '@/lib/chat-types'

export type NoticeContent = {
  tone: 'warning' | 'danger' | 'neutral'
  title: string
  body: string
  canRetry: boolean
}

const TITLES: Record<FailureReason, { tone: NoticeContent['tone']; title: string }> = {
  grounding: { tone: 'danger', title: "Couldn't verify an answer" },
  limit: { tone: 'warning', title: 'Too much for one answer' },
  upstream: { tone: 'neutral', title: 'Language model unavailable' },
}

function httpDetail(message: string): string | null {
  try {
    const detail: unknown = (JSON.parse(message) as { detail?: unknown }).detail
    return typeof detail === 'string' ? detail : null
  } catch {
    return null
  }
}

export function failureNotice(error: Error, reason?: FailureReason): NoticeContent {
  if (reason) return { ...TITLES[reason], body: error.message, canRetry: true }
  // fetch rejects with a TypeError when no response arrives or the connection drops mid-stream.
  if (error instanceof TypeError) {
    return {
      tone: 'neutral',
      title: 'Connection lost',
      body: "Can't reach the server. Check your connection and try again.",
      canRetry: true,
    }
  }
  const detail = httpDetail(error.message)
  return {
    tone: 'neutral',
    title: detail ? 'Request failed' : 'Something went wrong',
    body: detail ?? error.message,
    canRetry: true,
  }
}
