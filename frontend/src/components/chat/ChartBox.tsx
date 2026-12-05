import { BarChart3, Check, Pin } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import type { ChartData } from '@/lib/chat-types'
import { cn } from '@/lib/utils'

const full = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 })
// One colour per column, picked to read on the dark card.
const COLORS = ['#60A5FA', '#34D399', '#FBBF24', '#F472B6', '#A78BFA', '#22D3EE', '#FB923C', '#F87171', '#A3E635', '#E879F9', '#2DD4BF', '#FACC15']
const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 })

type Props = {
  chart: ChartData
  selected: number | null
  onSelect: (number: number) => void
  // Absent outside a project, where there is nowhere to pin to.
  pin?: { isPinned: (citation: number) => boolean; onPin: (citation: number) => Promise<void> }
}

// Offered, not shown: the answer stays the main thing, and the chart is one click away.
export default function ChartBox({ chart, selected, onSelect, pin }: Props) {
  const [open, setOpen] = useState(false)
  const [pinError, setPinError] = useState(false)
  const selectedBar = chart.bars.find((bar) => bar.citation === selected)

  async function pinSelected(citation: number) {
    setPinError(false)
    try {
      await pin?.onPin(citation)
    } catch {
      setPinError(true)
    }
  }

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
            <ul
              className="m-0 flex h-44 list-none items-end gap-3 border-b border-border p-0 @[1040px]:h-80"
              // Faint gridlines at each quarter of the height.
              style={{ backgroundImage: 'linear-gradient(to top, var(--border) 1px, transparent 1px)', backgroundSize: '100% 25%' }}
            >
              {chart.bars.map((bar, i) => (
                <li key={`${bar.label}-${bar.citation}`} className="flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-1">
                  <span className="text-[11px] whitespace-nowrap tabular-nums">{format.format(bar.value)}</span>
                  <div
                    className={cn('w-full max-w-16 rounded-t-md transition-opacity', selected !== null && bar.citation !== selected && 'opacity-40')}
                    // 85% at most leaves room for the value label above the tallest column.
                    style={{
                      height: `${Math.max((bar.value / max) * 85, 1)}%`,
                      background: `linear-gradient(to top, ${COLORS[i % COLORS.length]}99, ${COLORS[i % COLORS.length]})`,
                    }}
                    aria-hidden="true"
                  />
                  <span className="sr-only">
                    {bar.label}: {full.format(bar.value)} {chart.unit}
                  </span>
                </li>
              ))}
            </ul>
            <div className="mt-1.5 flex gap-3" aria-hidden="true">
              {chart.bars.map((bar, i) => (
                <span
                  key={`${bar.label}-${bar.citation}`}
                  className="min-w-0 flex-1 truncate text-center text-[11px] font-medium"
                  style={{ color: COLORS[i % COLORS.length] }}
                >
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
          {pin &&
            (selectedBar ? (
              <Button
                variant="outline"
                className="h-9 w-fit"
                disabled={pin.isPinned(selectedBar.citation)}
                onClick={() => pinSelected(selectedBar.citation)}
              >
                {pin.isPinned(selectedBar.citation) ? <Check aria-hidden="true" /> : <Pin aria-hidden="true" />}
                {pin.isPinned(selectedBar.citation) ? `${selectedBar.label} pinned` : `Pin ${selectedBar.label} to project`}
              </Button>
            ) : (
              <p className="m-0 text-xs text-muted-foreground">Click a column's number to open its source and pin it.</p>
            ))}
          {pinError && (
            <p role="alert" className="m-0 text-xs text-muted-foreground">
              Couldn't pin this figure. Try again.
            </p>
          )}
          <Button variant="ghost" className="h-8 w-fit px-2 text-muted-foreground" onClick={() => setOpen(false)}>
            Hide chart
          </Button>
        </>
      )}
    </aside>
  )
}
