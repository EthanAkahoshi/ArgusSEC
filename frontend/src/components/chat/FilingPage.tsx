import { useEffect, useRef, useState } from 'react'

import { findQuote } from '@/lib/filing'

type Props = { url: string; quote: string; title: string }

// The real filing page, scrolled to the quote with it highlighted. Give it key={url} so a new filing starts fresh.
export default function FilingPage({ url, quote, title }: Props) {
  const frameRef = useRef<HTMLIFrameElement>(null)
  const [loaded, setLoaded] = useState(false)
  const [found, setFound] = useState<boolean | null>(null)

  useEffect(() => {
    const frame = frameRef.current
    const doc = frame?.contentDocument
    if (!loaded || !frame || !doc?.body) return
    const hit = findQuote(doc, quote)
    setFound(hit !== null)
    if (!hit) return
    const cells = hit.marked.flatMap((el) => [el, ...el.querySelectorAll<HTMLElement>('td')])
    const saved = cells.map((el) => el.style.cssText)
    for (const el of cells) el.style.setProperty('background-color', '#FDE68A', 'important')
    hit.target.style.setProperty('outline', '2px solid #F59E0B')
    // Scrolled by hand: scrollIntoView would also scroll the panel around the frame.
    const top = hit.target.getBoundingClientRect().top + (doc.scrollingElement?.scrollTop ?? 0)
    frame.contentWindow?.scrollTo({ top: top - frame.clientHeight / 3 })
    return () => cells.forEach((el, i) => (el.style.cssText = saved[i]))
  }, [loaded, quote])

  return (
    <div className="flex flex-col gap-1.5">
      <div className="relative h-[60vh] min-h-80 overflow-hidden rounded-lg border bg-white">
        <iframe
          ref={frameRef}
          src={url}
          title={title}
          // Same origin so the quote can be found and marked; no scripts from the filing ever run.
          sandbox="allow-same-origin"
          onLoad={() => setLoaded(true)}
          className="size-full"
        />
        {!loaded && (
          <p className="absolute inset-0 m-0 flex items-center justify-center bg-card text-sm text-muted-foreground">Loading the filing…</p>
        )}
      </div>
      {found === false && (
        <p className="m-0 text-xs text-muted-foreground">Couldn't find the exact spot on the page. The excerpt below shows the passage.</p>
      )}
    </div>
  )
}
