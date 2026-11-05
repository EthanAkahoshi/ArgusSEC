import { excerptBlocks } from '@/lib/excerpt'
import { cn } from '@/lib/utils'

export default function Excerpt({ content, quote }: { content: string; quote: string }) {
  return (
    <div className="flex flex-col gap-2 text-sm">
      {excerptBlocks(content, quote).map((block, i) =>
        block.kind === 'text' ? (
          <p key={i} className="m-0 max-w-[720px]">
            {block.hit ? (
              <>
                {block.text.slice(0, block.hit[0])}
                <mark className="rounded-sm bg-quote text-foreground">{block.text.slice(...block.hit)}</mark>
                {block.text.slice(block.hit[1])}
              </>
            ) : (
              block.text
            )}
          </p>
        ) : (
          <div key={i} className="overflow-x-auto rounded-lg border">
            <table className="w-full border-collapse text-[13px] tabular-nums">
              <tbody>
                {block.rows.map((row, r) => (
                  <tr key={r} className={cn(r === 0 && 'border-b text-muted-foreground', row.hit && 'bg-quote font-medium')}>
                    {row.cells.map((cell, c) => (
                      <td key={c} className={cn('px-2.5 py-1.5', c > 0 && 'text-right whitespace-nowrap')}>
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ),
      )}
    </div>
  )
}
