import { BarChart3 } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import type { ChartData } from '@/lib/chat-types'
import { cn } from '@/lib/utils'

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 })

type Props = { chart: ChartData; selected: number | null; onSelect: (number: number) => void }

// Offered, not shown: the answer stays the main thing, and the chart is one click away.
export default function ChartBox({ chart, selected, onSelect }: Props) {
  const [open, setOpen] = useState(false)
  const max = Math.max(...chart.bars.map((bar) => bar.value)) || 1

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
          <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
            {chart.bars.map((bar) => (
              <li key={`${bar.label}-${bar.citation}`} className="flex flex-col gap-1">
                <div className="flex items-baseline justify-between gap-2 text-[13px]">
                  <span className="truncate">{bar.label}</span>
                  <span className="flex items-center gap-1 tabular-nums">
                    {number.format(bar.value)}
                    <button
                      type="button"
                      aria-pressed={bar.citation === selected}
                      aria-label={`Open source ${bar.citation}`}
                      onClick={() => onSelect(bar.citation)}
                      className={cn(
                        'inline-flex h-[18px] min-w-[18px] items-center justify-center rounded px-1 text-[11px] leading-none font-semibold',
                        bar.citation === selected ? 'bg-primary text-primary-foreground' : 'bg-accent text-accent-foreground hover:bg-[#2C3E52]',
                      )}
                    >
                      {bar.citation}
                    </button>
                  </span>
                </div>
                <div className="h-2.5 rounded-full bg-muted" aria-hidden="true">
                  <div className="h-full rounded-full bg-primary" style={{ width: `${(bar.value / max) * 100}%` }} />
                </div>
              </li>
            ))}
          </ul>
          <Button variant="ghost" className="h-8 w-fit px-2 text-muted-foreground" onClick={() => setOpen(false)}>
            Hide chart
          </Button>
        </>
      )}
    </aside>
  )
}
