import type { UIMessage } from 'ai'

// A 10-K passage, or (kind 'upload') a passage from the user's own PDF, which has a title and page
// instead of ticker, year, form, filing date and SEC link. company is the upload's title then.
// kind, title and document_id are missing from answers saved before uploads existed.
export type Source = {
  kind?: 'sec_10k' | 'upload'
  title?: string | null
  document_id?: string
  company: string
  ticker: string | null
  fiscal_year: number | null
  form: string | null
  filing_date: string | null
  section: string | null
  page: number | null
  source_url: string | null
  content: string
  location: string
}

export function isUpload(source: Source): boolean {
  return source.kind === 'upload'
}

// How a citation names its document: "Amazon FY2024 10-K", or an upload's title.
export function sourceName(source: Source): string {
  return isUpload(source) ? source.company : `${source.company} FY${source.fiscal_year} ${source.form}`
}

export type Citation = { number: number; chunk_id: string; quote: string; source: Source }

export type ChartData = {
  title: string
  unit: string
  bars: { label: string; value: number; citation: number }[]
}

export type StatusRow ={ label: string; state: 'active' | 'done' }

export type FailureReason = 'grounding' | 'limit' | 'upstream'

export type CopilotMessage = UIMessage<
  unknown,
  {
    // chart is absent on answers saved before charts existed.
    citations: { insufficient_evidence: boolean; citations: Citation[]; chart?: ChartData | null }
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
