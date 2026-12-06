import { Check, ChevronLeft, ChevronRight, ExternalLink, Pin, X } from 'lucide-react'
import { type KeyboardEvent, lazy, Suspense, useEffect, useRef, useState } from 'react'

import Excerpt from '@/components/chat/Excerpt'
import FilingPage from '@/components/chat/FilingPage'
import { Button } from '@/components/ui/button'
import { api, type Pin as SavedPin } from '@/lib/api'
import { type Citation, isUpload, sourceName } from '@/lib/chat-types'
import { filingUrl } from '@/lib/filing'

// pdf.js only loads when an upload's source is opened.
const PdfPage = lazy(() => import('@/components/chat/PdfPage'))

const FILED_DATE = new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeZone: 'UTC' })

type Props = {
  citations: Citation[]
  number: number
  onSelect: (number: number) => void
  onClose: () => void
  threadId: string
  projectId: string | null
  onPinned: (pin: SavedPin) => void
}

export default function SourcePanel({ citations, number, onSelect, onClose, threadId, projectId, onPinned }: Props) {
  const [pinned, setPinned] = useState<string[]>([])
  const [pinError, setPinError] = useState<string | null>(null)
  const index = citations.findIndex((citation) => citation.number === number)
  const citation = citations[index]
  const { source } = citation
  const pinKey = `${citation.chunk_id}:${citation.quote}`
  const panelRef = useRef<HTMLElement>(null)
  const openerRef = useRef<HTMLElement | null>(null)

  // Previous and Next keep focus in the panel; a chip clicked in the answer becomes the new place to return to.
  useEffect(() => {
    if (panelRef.current?.contains(document.activeElement)) return
    openerRef.current = document.activeElement as HTMLElement | null
    panelRef.current?.focus()
  }, [number])

  useEffect(() => () => openerRef.current?.focus(), [])

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === 'Escape') onClose()
  }

  function move(delta: number) {
    onSelect(citations[(index + delta + citations.length) % citations.length].number)
  }

  async function pin() {
    if (!projectId) return
    setPinError(null)
    try {
      onPinned(await api.createPin(projectId, { chunkId: citation.chunk_id, quote: citation.quote, threadId }))
      setPinned((current) => [...current, pinKey])
    } catch {
      setPinError("Couldn't pin this passage. Try again.")
    }
  }

  const upload = isUpload(source)
  const page = source.source_url ? filingUrl(source.source_url) : null
  const where = [source.filing_date && `Filed ${FILED_DATE.format(new Date(source.filing_date))}`, source.location]
  if (source.page !== null && source.section) where.push(source.section)

  return (
    <aside
      ref={panelRef}
      tabIndex={-1}
      onKeyDown={handleKeyDown}
      aria-label="Source passage"
      className="flex min-w-0 flex-[1_0_420px] flex-col border-l bg-card outline-none motion-safe:animate-in motion-safe:slide-in-from-right-4 max-[1100px]:absolute max-[1100px]:inset-y-0 max-[1100px]:right-0 max-[1100px]:z-10 max-[1100px]:w-[420px] max-[1100px]:max-w-full max-[1100px]:shadow-2xl"
    >
      <div className="flex min-h-14 items-center justify-between border-b pr-3 pl-5">
        <h2 className="m-0 text-[15px] font-semibold">Source {number}</h2>
        <div className="flex items-center gap-0.5">
          <Button variant="ghost" size="icon-lg" aria-label="Previous source" onClick={() => move(-1)}>
            <ChevronLeft aria-hidden="true" />
          </Button>
          <span className="min-w-11 text-center text-[13px] text-muted-foreground tabular-nums">
            {index + 1} of {citations.length}
          </span>
          <Button variant="ghost" size="icon-lg" aria-label="Next source" onClick={() => move(1)}>
            <ChevronRight aria-hidden="true" />
          </Button>
          <Button variant="ghost" size="icon-lg" aria-label="Close source panel" onClick={onClose}>
            <X aria-hidden="true" />
          </Button>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto p-5">
        <div>
          <p className="m-0 text-lg leading-snug font-semibold [overflow-wrap:anywhere]">{source.company}</p>
          <p className="m-0 text-sm text-muted-foreground">{upload ? 'Your uploaded PDF · private to you' : `FY${source.fiscal_year} Form ${source.form}`}</p>
          <p className="m-0 text-sm text-muted-foreground">{where.filter(Boolean).join(' · ')}</p>
        </div>

        <div>
          <h3 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Quoted in the answer</h3>
          <p className="m-0 max-w-[720px] rounded-lg bg-quote px-3 py-2.5 text-sm whitespace-pre-line tabular-nums">{citation.quote}</p>
        </div>

        {page && (
          <div>
            <h3 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">On the page</h3>
            <FilingPage key={page} url={page} quote={citation.quote} title={sourceName(source)} />
          </div>
        )}

        {upload && source.document_id && source.page !== null && (
          <div>
            <h3 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">On the page</h3>
            <Suspense fallback={<p className="m-0 text-sm text-muted-foreground">Loading the page…</p>}>
              <PdfPage
                key={`${source.document_id}:${source.page}`}
                documentId={source.document_id}
                page={source.page}
                quote={citation.quote}
                title={source.company}
              />
            </Suspense>
          </div>
        )}

        <div>
          <h3 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">{upload ? 'In the document' : 'In the filing'}</h3>
          <Excerpt content={source.content} quote={citation.quote} />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Stored URLs aren't trusted: only https links render, never javascript: */}
          {source.source_url?.startsWith('https://') && (
            <a
              href={source.source_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:text-foreground"
            >
              Open on SEC.gov
              <ExternalLink className="size-3.5" aria-hidden="true" />
            </a>
          )}
          {projectId && (
            <Button variant="outline" className="h-9" disabled={pinned.includes(pinKey)} onClick={pin}>
              {pinned.includes(pinKey) ? <Check aria-hidden="true" /> : <Pin aria-hidden="true" />}
              {pinned.includes(pinKey) ? 'Pinned' : 'Pin to project'}
            </Button>
          )}
        </div>
        {pinError && (
          <p role="alert" className="m-0 text-sm text-muted-foreground">
            {pinError}
          </p>
        )}
      </div>
    </aside>
  )
}
