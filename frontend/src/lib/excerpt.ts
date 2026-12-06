export type TextBlock = { kind: 'text'; text: string; hit: [number, number] | null }
export type TableRow = { cells: string[]; hit: boolean }
export type TableBlock = { kind: 'table'; rows: TableRow[] }

const SEPARATOR_ROW = /^\|[\s:|-]+\|?$/
// Below this length a quoted row, such as a bare "AWS" label, would match unrelated rows.
const MIN_PARTIAL_MATCH = 15

// Same layout rules as the backend validator, so a row it accepted is found here too.
export function normalized(text: string): string {
  return text
    .replace(/[‘’]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/[|•·\-–—$\s]/g, '')
}

function isQuotedRow(line: string, quoteLines: string[]): boolean {
  const row = normalized(line)
  return quoteLines.some((quote) => quote === row || (quote.length >= MIN_PARTIAL_MATCH && row.includes(quote)))
}

function textHit(line: string, quoteLines: string[]): [number, number] | null {
  for (const quote of quoteLines) {
    const start = line.indexOf(quote.trim())
    if (quote.trim() && start >= 0) return [start, start + quote.trim().length]
  }
  return null
}

export function excerptBlocks(content: string, quote: string): (TextBlock | TableBlock)[] {
  const quoteLines = quote.split('\n').filter((line) => line.trim())
  const quoteRows = quoteLines.map(normalized).filter(Boolean)
  const blocks: (TextBlock | TableBlock)[] = []

  for (const raw of content.split('\n')) {
    const line = raw.trim()
    if (!line || SEPARATOR_ROW.test(line)) continue
    if (!line.startsWith('|')) {
      blocks.push({ kind: 'text', text: line, hit: textHit(line, quoteLines) })
      continue
    }
    const cells = line.replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim())
    const row = { cells, hit: isQuotedRow(line, quoteRows) }
    const last = blocks.at(-1)
    if (last?.kind === 'table') last.rows.push(row)
    else blocks.push({ kind: 'table', rows: [row] })
  }
  return blocks
}
