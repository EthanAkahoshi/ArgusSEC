import { BarChart3 } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import type { ChartData } from '@/lib/chat-types'
import { cn } from '@/lib/utils'

const full = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 })
const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 })

type Props = { chart: ChartData; selected: number | null; onSelect: (number: number) => void }

// Offered, not shown: the answer stays the main thing, and the chart is one click away.
export default function ChartBox({ chart, selected, onSelect }: Props) {
  const [open, setOpen] = useState(false)
  const max = Math.max(...chart.bars.map((bar) => bar.value)) || 1
  // Full figures don't fit above narrow columns, so many bars get 16.7K-style labels.
  const format = chart.bars.length > 6 ? compact : full

  return (
    <aside aria-label="Visual" className="flex h-fit flex-col gap-3 rounded-xl border border-border bg-card p-4">
      <div className="flex items-center gap-2 text-sm font-medium">
        <BarChart3 className="size-4 text-muted-foreground" aria-hidden="true" />
        Visual
      </div>
      {!open ? (
        <>
          <p className="m-0 text-sm text-muted-foreground">These figures can be shown as a chart.</p>
          <Button variant="outline" className="h-9 w-fit" onClick={() => setOpen(true)}>
            Show chart
          </Button>
        </>
      ) : (
        <>
          <div>
            <p className="m-0 text-sm font-medium">{chart.title}</p>
            <p className="m-0 text-xs text-muted-foreground">{chart.unit}</p>
          </div>
          <figure className="m-0">
            <ul className="m-0 flex h-44 list-none @[1040px]:h-80 items-end gap-3 border-b border-border p-0">
              {chart.bars.map((bar) => (
                <li key={`${bar.label}-${bar.citation}`} className="flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-1">
                  <span className="text-[11px] whitespace-nowrap tabular-nums">{format.format(bar.value)}</span>
                  <div
                    className={cn('w-full max-w-16 rounded-t-md', bar.citation === selected ? 'bg-primary' : 'bg-primary/70')}
                    // 85% at most leaves room for the value label above the tallest column.
                    style={{ height: `${Math.max((bar.value / max) * 85, 1)}%` }}
                    aria-hidden="true"
                  />
                  <span className="sr-only">
                    {bar.label}: {full.format(bar.value)} {chart.unit}
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-1.5 flex gap-3" aria-hidden="true">
              {chart.bars.map((bar) => (
                <span key={`${bar.label}-${bar.citation}`} className="min-w-0 flex-1 truncate text-center text-[11px] text-muted-foreground">
                  {bar.label}
                </span>
              ))}
            </div>
            <div className="mt-1.5 flex gap-3">
              {chart.bars.map((bar) => (
                <div key={`${bar.label}-${bar.citation}`} className="flex min-w-0 flex-1 justify-center">
                  <button
                    type="button"
                    aria-pressed={bar.citation === selected}
                    aria-label={`Open source ${bar.citation} for ${bar.label}`}
                    onClick={() => onSelect(bar.citation)}
                    className={cn(
                      'inline-flex h-[18px] min-w-[18px] items-center justify-center rounded px-1 text-[11px] leading-none font-semibold',
                      bar.citation === selected ? 'bg-primary text-primary-foreground' : 'bg-accent text-accent-foreground hover:bg-[#2C3E52]',
                    )}
                  >
                    {bar.citation}
                  </button>
                </div>
              ))}
            </div>
          </figure>
          <Button variant="ghost" className="h-8 w-fit px-2 text-muted-foreground" onClick={() => setOpen(false)}>
            Hide chart
          </Button>
        </>
      )}
    </aside>
  )
}
