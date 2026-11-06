const MARKER = /\[\d+\]/
// A marker can sit after the full stop, as in "$5 million.[1] Next" or "$5 million. [1] Next".
const SENTENCE_GAP = /((?<=[.!?](?:\s*\[\d+\])*)\s+(?!\[\d))/
const NUMBER = String.raw`(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?`
const SCALE = 'percent|basis points|thousand|million|billion|trillion'
// Money, percentages, scaled amounts and comma-grouped numbers. Years, page numbers and "10-K" don't match.
const FIGURE = new RegExp(
  String.raw`(\$\s?${NUMBER}(?:\s?(?:${SCALE})\b)?|\b${NUMBER}(?:%|\s?(?:${SCALE})\b)|\b\d{1,3}(?:,\d{3})+(?:\.\d+)?)`,
  'i',
)

export type Piece = { text: string; uncited: boolean }

export function sentencesOf(line: string): string[] {
  return line.split(SENTENCE_GAP)
}

/** Splits a sentence so its figures can be marked. A sentence with any [n] marker counts as cited. */
export function figurePieces(sentence: string): Piece[] {
  if (MARKER.test(sentence)) return [{ text: sentence, uncited: false }]
  return sentence
    .split(FIGURE)
    .map((text, i) => ({ text, uncited: i % 2 === 1 }))
    .filter((piece) => piece.text)
}

export function uncitedFigureCount(text: string): number {
  return text
    .split('\n')
    .flatMap(sentencesOf)
    .flatMap(figurePieces)
    .filter((piece) => piece.uncited).length
}
