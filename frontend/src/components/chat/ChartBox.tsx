import { BarChart3, Check, Pin } from 'lucide-react'
import { useState } from 'react'

import ColumnChart from '@/components/chat/ColumnChart'
import { shownInBillions } from '@/lib/chart'
import { Button } from '@/components/ui/button'
import type { ChartData } from '@/lib/chat-types'

type Props = {
  chart: ChartData
  selected: number | null
  onSelect: (number: number) => void
  // Both absent outside a project, where there is nowhere to pin to.
  pin?: { isPinned: (citation: number) => boolean; onPin: (citation: number) => Promise<void> }
  pinChart?: { isPinned: boolean; onPin: () => Promise<void> }
}

// Offered, not shown: the answer stays the main thing, and the chart is one click away.
export default function ChartBox({ chart, selected, onSelect, pin, pinChart }: Props) {
  const [open, setOpen] = useState(false)
  const [pinError, setPinError] = useState(false)
  const selectedBar = chart.bars.find((bar) => bar.citation === selected)

  async function tryPin(action: (() => Promise<void>) | undefined) {
    setPinError(false)
    try {
      await action?.()
    } catch {
      setPinError(true)
    }
  }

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
            <p className="m-0 text-xs text-muted-foreground">{shownInBillions(chart).unit}</p>
          </div>
          <ColumnChart chart={shownInBillions(chart)} selected={selected} onSelect={onSelect} />
          {pinChart && (
            <Button variant="outline" className="h-9 w-fit" disabled={pinChart.isPinned} onClick={() => tryPin(pinChart.onPin)}>
              {pinChart.isPinned ? <Check aria-hidden="true" /> : <Pin aria-hidden="true" />}
              {pinChart.isPinned ? 'Chart pinned' : 'Pin chart to project'}
            </Button>
          )}
          {pin &&
            (selectedBar ? (
              <Button
                variant="outline"
                className="h-9 w-fit"
                disabled={pin.isPinned(selectedBar.citation)}
                onClick={() => tryPin(() => pin.onPin(selectedBar.citation))}
              >
                {pin.isPinned(selectedBar.citation) ? <Check aria-hidden="true" /> : <Pin aria-hidden="true" />}
                {pin.isPinned(selectedBar.citation) ? `${selectedBar.label} pinned` : `Pin ${selectedBar.label} to project`}
              </Button>
            ) : (
              <p className="m-0 text-xs text-muted-foreground">Click a column's number to open its source and pin it.</p>
            ))}
          {pinError && (
            <p role="alert" className="m-0 text-xs text-muted-foreground">
              Couldn't pin that. Try again.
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
