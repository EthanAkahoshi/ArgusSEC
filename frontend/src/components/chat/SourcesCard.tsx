import { Check, ExternalLink, FileText, Pin } from 'lucide-react'
import { useState } from 'react'

import { type Citation, isUpload, sourceName } from '@/lib/chat-types'
import { cn } from '@/lib/utils'

type Props = {
  citations: Citation[]
  selected: number | null
  onSelect: (number: number) => void
  // Absent outside a project, where there is nowhere to pin to.
  pin?: { isPinned: (citation: Citation) => boolean; onPin: (citation: Citation) => Promise<void> }
}

// One row per filing page, so three quotes from one table read as one source.
export default function SourcesCard({ citations, selected, onSelect, pin }: Props) {
  const [pinError, setPinError] = useState(false)
  const rows = new Map<string, { citation: Citation; numbers: number[]; group: Citation[] }>()
  for (const citation of citations) {
    const { company, form, fiscal_year, location } = citation.source
    const key = `${company}|${form}|${fiscal_year}|${location}`
    const row = rows.get(key)
    if (row) {
      row.numbers.push(citation.number)
      row.group.push(citation)
    } else rows.set(key, { citation, numbers: [citation.number], group: [citation] })
  }

  // A row is one filing page, so pinning it pins every quote cited from that page.
  async function pinRow(group: Citation[]) {
    if (!pin) return
    setPinError(false)
    try {
      for (const citation of group) if (!pin.isPinned(citation)) await pin.onPin(citation)
    } catch {
      setPinError(true)
    }
  }

  return (
    <aside aria-label="Sources" className="flex flex-col gap-2.5 rounded-xl border border-border bg-card p-4">
      <div className="flex items-center gap-2 text-sm font-medium">
        <FileText className="size-4 text-muted-foreground" aria-hidden="true" />
        Sources
      </div>
      <ul className="m-0 flex list-none flex-col gap-2 p-0">
        {[...rows.values()].map(({ citation: { source }, numbers, group }) => {
          const pinned = !!pin && group.every(pin.isPinned)
          return (
          <li key={numbers[0]} className="flex items-center gap-2 text-[13px]">
            <span className="flex shrink-0 gap-1">
              {numbers.map((number) => (
                <button
                  key={number}
                  type="button"
                  aria-pressed={number === selected}
                  aria-label={`Open source ${number}`}
                  onClick={() => onSelect(number)}
                  className={cn(
                    'inline-flex h-[18px] min-w-[18px] items-center justify-center rounded px-1 text-[11px] leading-none font-semibold',
                    number === selected ? 'bg-primary text-primary-foreground' : 'bg-accent text-accent-foreground hover:bg-[#2C3E52]',
                  )}
                >
                  {number}
                </button>
              ))}
            </span>
            <span className="min-w-0 flex-1 truncate">
              {isUpload(source) ? source.company : `${source.company} ${source.form} FY${source.fiscal_year}`}
              {source.location && <span className="text-muted-foreground"> · {source.location}</span>}
            </span>
            {/* Stored URLs aren't trusted: only https links render, never javascript: */}
            {source.source_url?.startsWith('https://') && (
              <a
                href={source.source_url}
                target="_blank"
                rel="noreferrer"
                aria-label={`Open ${sourceName(source)} on SEC.gov`}
                className="inline-flex size-7 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-foreground"
              >
                <ExternalLink className="size-3.5" aria-hidden="true" />
              </a>
            )}
            {pin && (
              <button
                type="button"
                disabled={pinned}
                aria-label={pinned ? `Source ${numbers.join(', ')} pinned` : `Pin source ${numbers.join(', ')} to project`}
                onClick={() => pinRow(group)}
                className="inline-flex size-7 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-foreground disabled:text-primary disabled:hover:bg-transparent"
              >
                {pinned ? <Check className="size-3.5" aria-hidden="true" /> : <Pin className="size-3.5" aria-hidden="true" />}
              </button>
            )}
          </li>
          )
        })}
      </ul>
      {pinError && (
        <p role="alert" className="m-0 text-xs text-muted-foreground">
          Couldn't pin that. Try again.
        </p>
      )}
    </aside>
  )
}
