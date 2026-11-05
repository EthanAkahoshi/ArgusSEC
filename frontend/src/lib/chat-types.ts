import type { UIMessage } from 'ai'

export type Source = {
  company: string
  ticker: string
  fiscal_year: number
  form: string
  filing_date: string
  section: string | null
  page: number | null
  source_url: string
  content: string
  location: string
}

export type Citation = { number: number; chunk_id: string; quote: string; source: Source }

export type StatusRow = { label: string; state: 'active' | 'done' }

export type FailureReason = 'grounding' | 'limit' | 'upstream'

export type CopilotMessage = UIMessage<
  unknown,
  {
    citations: { insufficient_evidence: boolean; citations: Citation[] }
    status: StatusRow
    failure: { reason: FailureReason }
  }
>

export function citationData(message: CopilotMessage) {
  return message.parts.find((part) => part.type === 'data-citations')?.data
}

export function statusRows(message: CopilotMessage): StatusRow[] {
  return message.parts.flatMap((part) => (part.type === 'data-status' ? [part.data] : []))
}

export function failureReason(message: CopilotMessage | undefined): FailureReason | undefined {
  return message?.parts.find((part) => part.type === 'data-failure')?.data.reason
}

export function messageText(message: CopilotMessage): string {
  return message.parts.flatMap((part) => (part.type === 'text' ? [part.text] : [])).join('')
}
