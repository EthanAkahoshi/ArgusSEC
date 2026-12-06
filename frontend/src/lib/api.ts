import type { ChartData, CopilotMessage } from '@/lib/chat-types'
import { request } from '@/lib/http'

export type Thread = { id: string; title: string | null; updated_at: string; project_id: string | null }

export type Project = { id: string; name: string; notes: string; created_at: string; updated_at: string }

export type Pin = {
  id: string
  project_id: string
  // Null once a re-ingest replaces the chunk; the quote and labels still display.
  chunk_id: string | null
  quote: string
  thread_id: string | null
  company: string
  filing: string
  location: string
  created_at: string
}

export type ChartPin = {
  id: string
  project_id: string
  thread_id: string | null
  message_id: string | null
  chart: ChartData
  created_at: string
}

export type CoveredCompany = { ticker: string; company: string; fiscal_years: number[] }

export type FilingRequest = {
  id: string
  ticker: string
  fiscal_year: number
  status: 'queued' | 'running' | 'done' | 'failed'
  // Safe to show; set when status is failed.
  error: string | null
  created_at: string
}

// A filing the user added; only they can see, search or cite it.
export type OwnFiling = { id: string; ticker: string; company: string | null; fiscal_year: number; filing_date: string }

// companies: what the user's answers cover (shared + own). shared: the corpus everyone has.
export type Filings = {
  companies: CoveredCompany[]
  shared: CoveredCompany[]
  documents: OwnFiling[]
  requests: FilingRequest[]
}

export const api = {
  listThreads: () => request<Thread[]>('GET', '/threads'),
  createThread: (projectId?: string) =>
    request<Thread>('POST', '/threads', projectId ? { projectId } : undefined),
  listMessages: (threadId: string) => request<CopilotMessage[]>('GET', `/threads/${threadId}/messages`),
  listProjects: () => request<Project[]>('GET', '/projects'),
  createProject: (name: string) => request<Project>('POST', '/projects', { name }),
  getProject: (id: string) => request<Project>('GET', `/projects/${id}`),
  updateProject: (id: string, changes: { name?: string; notes?: string }) =>
    request<Project>('PATCH', `/projects/${id}`, changes),
  listPins: (projectId: string) => request<Pin[]>('GET', `/projects/${projectId}/pins`),
  createPin: (projectId: string, pin: { chunkId: string; quote: string; threadId: string }) =>
    request<Pin>('POST', `/projects/${projectId}/pins`, pin),
  deleteThread: (threadId: string) => request<void>('DELETE', `/threads/${threadId}`),
  deletePin: (projectId: string, pinId: string) =>
    request<void>('DELETE', `/projects/${projectId}/pins/${pinId}`),
  listChartPins: (projectId: string) => request<ChartPin[]>('GET', `/projects/${projectId}/charts`),
  createChartPin: (projectId: string, messageId: string) =>
    request<ChartPin>('POST', `/projects/${projectId}/charts`, { messageId }),
  deleteChartPin: (projectId: string, pinId: string) =>
    request<void>('DELETE', `/projects/${projectId}/charts/${pinId}`),
  listFilings: () => request<Filings>('GET', '/filings'),
  addFiling: (ticker: string, fiscalYear: number) =>
    request<Pick<FilingRequest, 'id' | 'ticker' | 'fiscal_year' | 'status'>>('POST', '/filings', { ticker, fiscalYear }),
  deleteFiling: (documentId: string) => request<void>('DELETE', `/filings/documents/${documentId}`),
}
