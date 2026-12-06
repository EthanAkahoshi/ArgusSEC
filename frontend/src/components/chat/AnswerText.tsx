import { Fragment } from 'react'

import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import { type Citation, sourceName } from '@/lib/chat-types'
import { figurePieces, sentencesOf, uncitedFigureCount } from '@/lib/uncited'
import { cn } from '@/lib/utils'

const MARKER = /(\[\d+\])/
const BULLET = /^-\s+/
const PREVIEW_DELAY_MS = 150

type Props = {
  text: string
  citations: Citation[]
  selected: number | null
  onSelect: (number: number) => void
  // Off while text replays, because a sentence's marker arrives after its figures.
  markUncited: boolean
}

type Block = { list: boolean; lines: string[] }
type Row = { label: string; value: string }

// "Amazon FY2024 total net sales: $638.0 billion.[1]" -> label and value, for the figures card.
const FIGURE_LINE = /^([^:]{2,80}):\s+([-+−(]?\$?\d.*)$/
const MAX_LABEL_WORDS = 12

function figureRows(lines: string[]): Row[] | null {
  const rows = lines.map((line) => FIGURE_LINE.exec(line))
  if (rows.length < 2 || rows.some((row) => !row || row[1].split(' ').length > MAX_LABEL_WORDS)) return null
  // The sentence's full stop reads oddly at the end of a right-aligned figure.
  return rows.map((row) => ({ label: row![1], value: row![2].replace(/\.(?=(\[\d+\])*$)/, '') }))
}

// Rows grouped by their first word (the company) when the list covers more than one.
function groupsOf(rows: Row[]): { name: string | null; rows: Row[] }[] {
  const groups = new Map<string, Row[]>()
  for (const row of rows) {
    const [first, ...rest] = row.label.split(' ')
    groups.set(first, [...(groups.get(first) ?? []), { ...row, label: rest.join(' ') }])
  }
  const grouped = groups.size > 1 && [...groups.values()].every((group) => group.length > 1 && group.every((row) => row.label))
  return grouped ? [...groups].map(([name, rows]) => ({ name, rows })) : [{ name: null, rows }]
}

function trend(value: string): string {
  if (/^\+/.test(value)) return 'text-emerald-400'
  if (/^[-−]/.test(value)) return 'text-red-400'
  return ''
}

function toBlocks(text: string): Block[] {
  const blocks: Block[] = []
  for (const line of text.split('\n')) {
    if (!line.trim()) continue
    const list = BULLET.test(line)
    const last = blocks.at(-1)
    if (list && last?.list) last.lines.push(line.replace(BULLET, ''))
    else blocks.push({ list, lines: [line.replace(BULLET, '')] })
  }
  return blocks
}

export default function AnswerText({ text, citations, selected, onSelect, markUncited }: Props) {
  const uncited = markUncited ? uncitedFigureCount(text) : 0

  function chip(citation: Citation) {
    const { number, quote, source } = citation
    const filing = sourceName(source)
    const on = number === selected
    return (
      <Tooltip>
        <TooltipTrigger
          type="button"
          aria-pressed={on}
          aria-label={`Open source ${number}: ${filing}`}
          onClick={() => onSelect(number)}
          className={cn(
            'ml-0.5 inline-flex h-[22px] min-w-[22px] items-center justify-center rounded-md px-1 align-[2px] text-xs leading-none font-semibold tabular-nums',
            on ? 'bg-primary text-primary-foreground' : 'bg-accent text-accent-foreground hover:bg-[#2C3E52]',
          )}
        >
          {number}
        </TooltipTrigger>
        <TooltipContent className="max-w-sm flex-col items-start gap-1 text-[13px]">
          <span className="font-medium">{[filing, source.location].filter(Boolean).join(' · ')}</span>
          <span className="line-clamp-6 whitespace-pre-line tabular-nums">{quote}</span>
        </TooltipContent>
      </Tooltip>
    )
  }

  function withChips(sentence: string) {
    return sentence.split(MARKER).map((piece, i) => {
      const citation = MARKER.test(piece) ? citations.find((item) => `[${item.number}]` === piece) : undefined
      return <Fragment key={i}>{citation ? chip(citation) : piece}</Fragment>
    })
  }

  function withMarks(sentence: string) {
    return figurePieces(sentence).map((piece, i) =>
      piece.uncited ? (
        <mark
          key={i}
          title="No source attached"
          className="bg-transparent text-inherit underline decoration-warning decoration-dotted underline-offset-4"
        >
          {piece.text}
          <span className="sr-only"> (no source attached)</span>
        </mark>
      ) : (
        <Fragment key={i}>{withChips(piece.text)}</Fragment>
      ),
    )
  }

  function inline(line: string) {
    if (!markUncited) return withChips(line)
    return sentencesOf(line).map((sentence, i) => <Fragment key={i}>{withMarks(sentence)}</Fragment>)
  }

  return (
    <TooltipProvider delay={PREVIEW_DELAY_MS}>
      <div className="flex flex-col gap-3.5">
        {toBlocks(text).map((block, i) => {
          const rows = block.list ? figureRows(block.lines) : null
          if (rows) {
            return (
              <div key={i} className="rounded-xl border bg-card/60 px-4 py-1">
                {groupsOf(rows).map((group, g) => (
                  <section key={g} className={cn(g > 0 && 'border-t')}>
                    {group.name && (
                      <h4 className="m-0 pt-3 pb-1 text-xs font-semibold tracking-wide text-muted-foreground uppercase">{group.name}</h4>
                    )}
                    <dl className="m-0">
                      {group.rows.map((row, r) => (
                        <div key={r} className="flex items-baseline justify-between gap-4 border-b border-border/60 py-2 last:border-0">
                          <dt className="min-w-0 text-[15px] text-muted-foreground first-letter:uppercase">{row.label}</dt>
                          <dd className={cn('m-0 shrink-0 text-right text-[15px] font-semibold tabular-nums', trend(row.value))}>
                            {inline(row.value)}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  </section>
                ))}
              </div>
            )
          }
          return block.list ? (
            <ul key={i} className="m-0 flex list-disc flex-col gap-1.5 pl-5">
              {block.lines.map((line, j) => (
                <li key={j}>{inline(line)}</li>
              ))}
            </ul>
          ) : (
            <p key={i} className="m-0">
              {inline(block.lines[0])}
            </p>
          )
        })}
        {uncited > 0 && (
          <p className="m-0 text-sm text-warning">
            {uncited === 1 ? '1 figure has' : `${uncited} figures have`} no source attached. Check against the filing before
            using.
          </p>
        )}
      </div>
    </TooltipProvider>
  )
}
