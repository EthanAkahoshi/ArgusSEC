import type { UIMessage } from 'ai'

import { request } from '@/lib/http'

export type Thread = { id: string; title: string | null; updated_at: string }

export const api = {
  listThreads: () => request<Thread[]>('GET', '/threads'),
  createThread: () => request<Thread>('POST', '/threads'),
  listMessages: (threadId: string) => request<UIMessage[]>('GET', `/threads/${threadId}/messages`),
}
