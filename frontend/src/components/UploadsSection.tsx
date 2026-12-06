import { type FormEvent, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { api, type Filings, type OwnUpload, type UploadRequest } from '@/lib/api'
import { cn } from '@/lib/utils'

// The server refuses more; checking here saves sending 20 MB to be told so.
const MAX_BYTES = 20 * 1024 * 1024

const STATUS: Record<UploadRequest['status'], { label: string; tone: string }> = {
  queued: { label: 'Waiting', tone: 'text-muted-foreground' },
  running: { label: 'Reading the PDF…', tone: 'text-muted-foreground' },
  done: { label: 'Ready', tone: 'text-foreground' },
  failed: { label: 'Failed', tone: 'text-destructive' },
}

type Props = { filings: Filings; onChange: () => void }

export default function UploadsSection({ filings, onChange }: Props) {
  const [error, setError] = useState<string | null>(null)
  const [sending, setSending] = useState(false)

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const formElement = event.currentTarget
    const file = new FormData(formElement).get('file')
    if (!(file instanceof File) || !file.name) return
    if (file.size > MAX_BYTES) {
      setError('PDFs can be up to 20 MB.')
      return
    }
    setSending(true)
    try {
      await api.uploadPdf(file)
      setError(null)
      formElement.reset()
      onChange()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSending(false)
    }
  }

  async function remove(upload: OwnUpload) {
    if (!window.confirm(`Remove "${upload.title}"? Answers can no longer search or cite it, and the PDF is deleted. Saved quotes stay.`)) return
    try {
      await api.deleteFiling(upload.id)
      setError(null)
      onChange()
    } catch {
      setError(`Couldn't remove "${upload.title}". Try again.`)
    }
  }

  return (
    <section className="flex flex-col gap-3">
      <div>
        <h2 className="m-0 text-[15px] font-semibold">Your PDFs</h2>
        <p className="m-0 mt-1 text-sm text-muted-foreground">
          Upload any PDF with selectable text, up to 20 MB and 300 pages. Scanned pages can't be read. Only you can search or cite your uploads.
        </p>
      </div>

      <form onSubmit={send} className="flex flex-wrap items-end gap-3">
        <div className="flex min-w-0 flex-col gap-1.5">
          <Label htmlFor="pdf-file">PDF file</Label>
          <Input id="pdf-file" name="file" type="file" accept="application/pdf" required className="w-72 max-w-full" />
        </div>
        <Button type="submit" className="h-9" disabled={sending}>
          {sending ? 'Uploading…' : 'Upload a PDF'}
        </Button>
        {error && (
          <p role="alert" className="m-0 w-full text-sm text-destructive">
            {error}
          </p>
        )}
      </form>

      {filings.upload_requests.length > 0 && (
        <ul aria-label="Recent uploads" aria-live="polite" className="m-0 flex list-none flex-col gap-2 p-0">
          {filings.upload_requests.map((request) => (
            <li key={request.id} className="rounded-lg border px-3 py-2.5 text-sm">
              <span className="font-medium [overflow-wrap:anywhere]">{request.title}</span>
              <span className={cn('ml-2', STATUS[request.status].tone)}>{STATUS[request.status].label}</span>
              {request.error && <p className="m-0 mt-1 text-[13px] text-muted-foreground">{request.error}</p>}
            </li>
          ))}
        </ul>
      )}

      <div>
        <h3 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Your uploads · private to you</h3>
        {filings.uploads.length === 0 ? (
          <p className="m-0 text-sm text-muted-foreground">You haven't uploaded any PDFs yet.</p>
        ) : (
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {filings.uploads.map((upload) => (
              <li key={upload.id} className="flex items-center justify-between gap-4 rounded-lg border px-3 py-2 text-sm">
                <span className="min-w-0">
                  <span className="font-medium [overflow-wrap:anywhere]">{upload.title}</span>
                  <span className="ml-2 text-muted-foreground">
                    {upload.page_count} {upload.page_count === 1 ? 'page' : 'pages'}
                  </span>
                </span>
                <Button type="button" variant="ghost" size="sm" aria-label={`Remove ${upload.title}`} onClick={() => remove(upload)}>
                  Remove
                </Button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
