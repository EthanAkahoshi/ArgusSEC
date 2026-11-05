import { Check, ChevronRight } from 'lucide-react'

import type { StatusRow } from '@/lib/chat-types'
import { cn } from '@/lib/utils'

function Row({ label, state }: StatusRow) {
  const active = state === 'active'
  return (
    <li className={cn('flex items-center gap-2.5 text-sm', active ? 'text-foreground' : 'text-muted-foreground')}>
      <span className="flex size-3.5 items-center justify-center">
        {active ? (
          <span className="size-3 rounded-full border-2 border-input border-t-primary motion-safe:animate-spin" />
        ) : (
          <Check className="size-3.5" aria-hidden="true" />
        )}
      </span>
      {label}
    </li>
  )
}

type Props = { rows: StatusRow[]; running: boolean; summary: string }

export default function StatusTimeline({ rows, running, summary }: Props) {
  if (running) {
    const shown: StatusRow[] = rows.length ? rows : [{ label: 'Reading the question', state: 'active' }]
    return (
      <ul aria-live="polite" className="m-0 flex list-none flex-col gap-2 p-0">
        {shown.map((row) => (
          <Row key={row.label} {...row} />
        ))}
      </ul>
    )
  }
  if (!summary) return null
  if (!rows.length) return <p className="m-0 text-sm text-muted-foreground">{summary}</p>
  return (
    <details className="group text-sm text-muted-foreground">
      <summary className="flex min-h-8 w-fit cursor-pointer list-none items-center gap-1.5 rounded-sm hover:text-foreground [&::-webkit-details-marker]:hidden">
        <ChevronRight className="size-3.5 group-open:rotate-90 motion-safe:transition-transform" aria-hidden="true" />
        {summary}
      </summary>
      <ul className="m-0 mt-2 flex list-none flex-col gap-2 p-0">
        {rows.map((row) => (
          <Row key={row.label} label={row.label} state="done" />
        ))}
      </ul>
    </details>
  )
}
