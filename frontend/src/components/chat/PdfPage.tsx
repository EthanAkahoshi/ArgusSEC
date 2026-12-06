import type { PDFDocumentLoadingTask } from 'pdfjs-dist'
import { useEffect, useRef, useState } from 'react'

import { api } from '@/lib/api'
import { quoteItems } from '@/lib/pdf-quote'

type Props = { documentId: string; page: number; quote: string; title: string }

// Loaded on first use: pdf.js is large, and only citations of uploads need it.
async function loadPdfjs() {
  const [pdfjs, worker] = await Promise.all([import('pdfjs-dist'), import('pdfjs-dist/build/pdf.worker.min.mjs?url')])
  // Served from our own origin, so the CSP's script-src 'self' covers the worker.
  pdfjs.GlobalWorkerOptions.workerSrc = worker.default
  return pdfjs
}

// One page of the user's uploaded PDF, with the quote highlighted. Give it key={documentId + page}.
export default function PdfPage({ documentId, page, quote, title }: Props) {
  const scrollRef = useRef<HTMLDivElement>(null)
  const hostRef = useRef<HTMLDivElement>(null)
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading')
  const [found, setFound] = useState<boolean | null>(null)

  useEffect(() => {
    let cancelled = false
    let task: PDFDocumentLoadingTask | undefined
    async function show() {
      const [pdfjs, blob] = await Promise.all([loadPdfjs(), api.getDocumentFile(documentId)])
      // No wasmUrl, so no WebAssembly and no 'wasm-unsafe-eval' in the CSP; JPEG 2000 and JBIG2 images won't draw.
      task = pdfjs.getDocument({ data: new Uint8Array(await blob.arrayBuffer()), useWasm: false })
      const pdf = await task.promise
      const pdfPage = await pdf.getPage(page)
      const host = hostRef.current
      if (cancelled || !host) return
      const viewport = pdfPage.getViewport({ scale: host.clientWidth / pdfPage.getViewport({ scale: 1 }).width })
      const ratio = window.devicePixelRatio || 1
      const canvas = document.createElement('canvas')
      canvas.width = Math.floor(viewport.width * ratio)
      canvas.height = Math.floor(viewport.height * ratio)
      canvas.className = 'block size-full'
      const layer = document.createElement('div')
      layer.className = 'textLayer'
      const sheet = document.createElement('div')
      sheet.className = 'relative bg-white'
      sheet.style.width = `${viewport.width}px`
      sheet.style.height = `${viewport.height}px`
      // The text layer sizes and places its runs from this.
      sheet.style.setProperty('--total-scale-factor', String(viewport.scale))
      sheet.append(canvas, layer)
      host.replaceChildren(sheet)
      await pdfPage.render({ canvas, viewport, transform: ratio === 1 ? undefined : [ratio, 0, 0, ratio, 0, 0] }).promise
      const textLayer = new pdfjs.TextLayer({ textContentSource: pdfPage.streamTextContent(), container: layer, viewport })
      await textLayer.render()
      if (cancelled) return
      setState('ready')
      const hits = quoteItems(textLayer.textContentItemsStr, quote)
      setFound(hits !== null)
      if (!hits) return
      const marked = hits.map((index) => textLayer.textDivs[index])
      for (const div of marked) div.classList.add('bg-amber-300/50', 'rounded-sm')
      const scroller = scrollRef.current
      if (scroller) {
        const top = marked[0].getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop
        scroller.scrollTo({ top: top - scroller.clientHeight / 3 })
      }
    }
    show().catch(() => !cancelled && setState('failed'))
    return () => {
      cancelled = true
      // Ends the worker too, so closed panels don't keep PDFs in memory.
      void task?.destroy()
    }
  }, [documentId, page, quote])

  return (
    <div className="flex flex-col gap-1.5">
      <div ref={scrollRef} role="region" aria-label={`${title}, page ${page}`} className="relative h-[60vh] min-h-80 overflow-auto rounded-lg border bg-white">
        <div ref={hostRef} className="w-full" />
        {state !== 'ready' && (
          <p className="absolute inset-0 m-0 flex items-center justify-center bg-card text-sm text-muted-foreground">
            {state === 'loading' ? 'Loading the page…' : "Couldn't show this page. The excerpt below shows the passage."}
          </p>
        )}
      </div>
      {found === false && (
        <p className="m-0 text-xs text-muted-foreground">Couldn't find the exact spot on the page. The excerpt below shows the passage.</p>
      )}
    </div>
  )
}
