import { type FormEvent, useCallback, useEffect, useState } from 'react'

import UploadsSection from '@/components/UploadsSection'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { api, type Filings, type FilingRequest, type OwnFiling } from '@/lib/api'
import { cn } from '@/lib/utils'

const POLL_MS = 4_000
const THIS_YEAR = new Date().getFullYear()

const STATUS: Record<FilingRequest['status'], { label: string; tone: string }> = {
  queued: { label: 'Waiting', tone: 'text-muted-foreground' },
  running: { label: 'Adding… this takes a few minutes', tone: 'text-muted-foreground' },
  done: { label: 'Added', tone: 'text-foreground' },
  failed: { label: 'Failed', tone: 'text-destructive' },
}

type Props = { onLoaded: (filings: Filings) => void }

// Off on the live site, which takes PDF uploads only; the server refuses ticker adds without SEC_USER_AGENT.
const TICKER_ADDS = false

export default function DocumentsView({ onLoaded }: Props) {
  const [filings, setFilings] = useState<Filings | null>(null)
  const [unavailable, setUnavailable] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)

  const load = useCallback(() => {
    api.listFilings().then(
      (loaded) => {
        setFilings(loaded)
        onLoaded(loaded)
      },
      () => setUnavailable(true),
    )
  }, [onLoaded])

  useEffect(load, [load])

  const busy = [...(filings?.requests ?? []), ...(filings?.upload_requests ?? [])].some(
    (request) => request.status === 'queued' || request.status === 'running',
  )
  useEffect(() => {
    if (!busy) return
    const timer = window.setInterval(load, POLL_MS)
    return () => window.clearInterval(timer)
  }, [busy, load])

  async function remove(filing: OwnFiling) {
    const name = `${filing.ticker} FY${filing.fiscal_year}`
    if (!window.confirm(`Remove ${name} from your filings? Answers can no longer search or cite it. Saved quotes stay.`)) return
    try {
      await api.deleteFiling(filing.id)
      setError(null)
      load()
    } catch {
      setError(`Couldn't remove ${name}. Try again.`)
    }
  }

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    setSending(true)
    try {
      await api.addFiling(String(form.get('ticker')).trim().toUpperCase(), Number(form.get('fiscalYear')))
      setError(null)
      formElement.reset()
      load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }

  if (unavailable) return <p className="m-auto text-sm text-muted-foreground">Documents aren't available right now.</p>
  if (!filings) return <p className="m-auto text-sm text-muted-foreground">Loading…</p>

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto flex max-w-[720px] flex-col gap-8 px-6 pt-10 pb-8">
        <div>
          <h1 className="m-0 text-[28px] leading-tight font-semibold tracking-tight">Documents</h1>
          <p className="m-0 mt-1 text-sm text-muted-foreground">
            The shared 10-K filings and your own PDFs the assistant answers from. PDFs you upload are private to your
            account: only you can search or cite them.
          </p>
        </div>

        {TICKER_ADDS && (
        <form onSubmit={add} className="flex flex-wrap items-end gap-3">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="ticker">Ticker</Label>
            <Input id="ticker" name="ticker" required maxLength={6} pattern="[A-Za-z.]{1,6}" placeholder="TSLA" className="w-32 uppercase" />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="fiscal-year">Fiscal year</Label>
            <Input id="fiscal-year" name="fiscalYear" type="number" required min={2001} max={THIS_YEAR} placeholder={String(THIS_YEAR - 1)} className="w-32" />
          </div>
          <Button type="submit" className="h-9" disabled={sending}>
            {sending ? 'Adding…' : 'Add 10-K'}
          </Button>
          {error && (
            <p role="alert" className="m-0 w-full text-sm text-destructive">
              {error}
            </p>
          )}
        </form>
        )}

        {filings.requests.length > 0 && (
          <section>
            <h2 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Your recent requests</h2>
            <ul className="m-0 flex list-none flex-col gap-2 p-0" aria-live="polite">
              {filings.requests.map((request) => (
                <li key={request.id} className="rounded-lg border px-3 py-2.5 text-sm">
                  <span className="font-medium">
                    {request.ticker} FY{request.fiscal_year}
                  </span>
                  <span className={cn('ml-2', STATUS[request.status].tone)}>{STATUS[request.status].label}</span>
                  {request.error && <p className="m-0 mt-1 text-[13px] text-muted-foreground">{request.error}</p>}
                </li>
              ))}
            </ul>
          </section>
        )}

        {(TICKER_ADDS || filings.documents.length > 0) && (
        <section>
          <h2 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Your filings · private to you</h2>
          {filings.documents.length === 0 ? (
            <p className="m-0 text-sm text-muted-foreground">You haven't added any filings yet.</p>
          ) : (
            <ul className="m-0 flex list-none flex-col gap-2 p-0">
              {filings.documents.map((filing) => (
                <li key={filing.id} className="flex items-center justify-between gap-4 rounded-lg border px-3 py-2 text-sm">
                  <span>
                    <span className="font-medium">{filing.company ?? filing.ticker}</span>
                    <span className="ml-2 text-muted-foreground">
                      {filing.ticker} FY{filing.fiscal_year}
                    </span>
                  </span>
                  <Button type="button" variant="ghost" size="sm" aria-label={`Remove ${filing.ticker} FY${filing.fiscal_year}`} onClick={() => remove(filing)}>
                    Remove
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </section>
        )}

        <UploadsSection filings={filings} onChange={load} />

        <section>
          <h2 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Shared filings · everyone can use these</h2>
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {filings.shared.map((company) => (
              <li key={company.ticker} className="flex justify-between gap-4 rounded-lg border px-3 py-2.5 text-sm">
                <span>
                  <span className="font-medium">{company.company}</span>
                  <span className="ml-2 text-muted-foreground">{company.ticker}</span>
                </span>
                <span className="text-muted-foreground">{company.fiscal_years.map((year) => `FY${year}`).join(', ')}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
