import { normalized } from '@/lib/excerpt'

// Filings are served from our own origin under their SEC file name, so a page can open in a same-origin frame.
const FILE_NAME = /^[a-z0-9_-]+\.htm$/

export function filingUrl(sourceUrl: string): string | null {
  const name = sourceUrl.split('/').pop() ?? ''
  return FILE_NAME.test(name) ? `/filings/${name}` : null
}

const MIN_PARTIAL_MATCH = 15
const LEAF_BLOCKS = 'p, div, li, td'

function rowMatch(rows: HTMLTableRowElement[], line: string): HTMLTableRowElement | undefined {
  const quote = normalized(line)
  if (!quote) return undefined
  return (
    rows.find((row) => normalized(row.textContent ?? '') === quote) ??
    (quote.length >= MIN_PARTIAL_MATCH ? rows.find((row) => normalized(row.textContent ?? '').includes(quote)) : undefined)
  )
}

/** Where a quote sits in a filing: table rows for a table quote, else the paragraph that holds it. */
export function findQuote(doc: Document, quote: string): { target: HTMLElement; marked: HTMLElement[] } | null {
  // Stored chunk text keeps some HTML entities, which the page shows decoded.
  const lines = quote.replace(/&amp;/g, '&').split('\n').filter((line) => line.trim())
  const tableLines = lines.filter((line) => line.trim().startsWith('|'))

  if (tableLines.length > 0) {
    // The last quoted row is the data row: specific enough to find first, then its header rows in the same table.
    const data = rowMatch([...doc.querySelectorAll('tr')], tableLines.at(-1)!)
    if (!data) return null
    const table = data.closest('table')
    const rows = table ? [...table.querySelectorAll('tr')] : [data]
    const marked = tableLines.flatMap((line) => rowMatch(rows, line) ?? [])
    return { target: data, marked: [...new Set([...marked, data])] }
  }

  const longest = lines.reduce((a, b) => (b.length > a.length ? b : a), '')
  const leaves = [...doc.body.querySelectorAll<HTMLElement>(LEAF_BLOCKS)].filter((el) => !el.querySelector(LEAF_BLOCKS))
  // A quote that runs across two paragraphs is found by its start.
  for (const text of [normalized(longest), normalized(longest.slice(0, 80))]) {
    if (text.length < MIN_PARTIAL_MATCH) continue
    const leaf = leaves.find((el) => normalized(el.textContent ?? '').includes(text))
    if (leaf) return { target: leaf, marked: [leaf] }
  }
  return null
}
