import type { ChartData } from '@/lib/chat-types'

const MILLIONS = /^\$\s*millions?$/i

/** A chart in $ millions with any bar of $1 billion or more is shown in $ billions, like the answers. */
export function shownInBillions(chart: ChartData): ChartData {
  if (!MILLIONS.test(chart.unit.trim()) || chart.bars.every((bar) => bar.value < 1000)) return chart
  return {
    ...chart,
    unit: '$ billions',
    // Display only: the stored value stays as the quote writes it, which is what was checked.
    bars: chart.bars.map((bar) => ({ ...bar, value: Math.round(bar.value / 100) / 10 })),
  }
}
