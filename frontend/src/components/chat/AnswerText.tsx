import { cn } from '@/lib/utils'

const MARKER = /(\[\d+\])/
const BULLET = /^-\s+/

type Props = {
  text: string
  citationNumbers: number[]
  selected: number | null
  onSelect: (number: number) => void
}

type Block = { list: boolean; lines: string[] }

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

export default function AnswerText({ text, citationNumbers, selected, onSelect }: Props) {
  function inline(line: string) {
    return line.split(MARKER).map((piece, i) => {
      const number = MARKER.test(piece) ? Number(piece.slice(1, -1)) : null
      if (number === null || !citationNumbers.includes(number)) return piece
      const on = number === selected
      return (
        <button
          key={i}
          type="button"
          aria-pressed={on}
          aria-label={`Open source ${number}`}
          onClick={() => onSelect(number)}
          className={cn(
            'ml-0.5 inline-flex h-[22px] min-w-[22px] items-center justify-center rounded-md px-1 align-[2px] text-xs leading-none font-semibold tabular-nums',
            on ? 'bg-primary text-primary-foreground' : 'bg-accent text-accent-foreground hover:bg-[#2C3E52]',
          )}
        >
          {number}
        </button>
      )
    })
  }

  return (
    <div className="flex flex-col gap-3.5">
      {toBlocks(text).map((block, i) =>
        block.list ? (
          <ul key={i} className="m-0 flex list-disc flex-col gap-1.5 pl-5">
            {block.lines.map((line, j) => (
              <li key={j}>{inline(line)}</li>
            ))}
          </ul>
        ) : (
          <p key={i} className="m-0">
            {inline(block.lines[0])}
          </p>
        ),
      )}
    </div>
  )
}
