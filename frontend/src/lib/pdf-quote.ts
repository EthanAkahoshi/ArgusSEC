import { normalized } from '@/lib/excerpt'

// Below this a quote would match unrelated text on the page.
const MIN_MATCH = 15

/** Which text-layer items a quote covers, or null. pdf.js splits lines differently from the server's
 * extractor, so both sides are compared with whitespace and punctuation removed. */
export function quoteItems(items: string[], quote: string): number[] | null {
  let text = ''
  const owners: number[] = []
  items.forEach((item, index) => {
    const part = normalized(item)
    text += part
    owners.push(...Array<number>(part.length).fill(index))
  })
  const longest = quote.split('\n').reduce((a, b) => (b.length > a.length ? b : a), '')
  // The whole quote first; then its longest line, then its start, for a quote split by a column or footnote.
  for (const needle of [normalized(quote), normalized(longest), normalized(quote.slice(0, 80))]) {
    if (needle.length < MIN_MATCH) continue
    const start = text.indexOf(needle)
    if (start >= 0) return [...new Set(owners.slice(start, start + needle.length))]
  }
  return null
}
