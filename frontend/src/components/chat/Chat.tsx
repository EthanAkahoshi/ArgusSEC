import { useChat } from '@ai-sdk/react'
import { DefaultChatTransport } from 'ai'
import { ArrowLeft } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import AssistantMessage from '@/components/chat/AssistantMessage'
import ChartBox from '@/components/chat/ChartBox'
import Composer from '@/components/chat/Composer'
import EmptyState from '@/components/chat/EmptyState'
import Notice from '@/components/chat/Notice'
import SavedFigures from '@/components/chat/SavedFigures'
import SourcePanel from '@/components/chat/SourcePanel'
import SourcesCard from '@/components/chat/SourcesCard'
import StatusTimeline from '@/components/chat/StatusTimeline'
import { Button } from '@/components/ui/button'
import { api, type ChartPin, type Pin, type Project } from '@/lib/api'
import { type Citation, citationData, type CopilotMessage, failureReason, messageText } from '@/lib/chat-types'
import { env } from '@/lib/env'
import { failureNotice } from '@/lib/failures'
import { authHeaders } from '@/lib/http'
import { cn } from '@/lib/utils'

const transport = new DefaultChatTransport<CopilotMessage>({
  api: `${env.API_BASE_URL}/chat/stream`,
  headers: authHeaders,
  prepareSendMessagesRequest: ({ id, messages }) => ({ body: { threadId: id, messages } }),
})

type Props = {
  threadId: string
  initialMessages: CopilotMessage[]
  onFinish: () => void
  project: Project | null
  firstQuestion: string | null
  onFirstQuestionSent: () => void
}

type Selection = { messageId: string; number: number }

// The chat is a centred 680px column. From 1040px, once any answer in the thread has a chart, the whole
// conversation (questions, answers, composer) moves left as one 60% column and the right 40% holds each
// answer's chart, sources and saved figures. Without a chart, from 1280px an answer stays centred with its
// sources to the right. Narrower (or with the source panel open) the chart drops below its answer.
// Class names are written out in full because Tailwind only finds literal ones.
const COLUMN = '@[1040px]:w-[calc(60%-2rem)]'

export default function Chat({ threadId, initialMessages, onFinish, project, firstQuestion, onFirstQuestionSent }: Props) {
  const { messages, sendMessage, regenerate, stop, status, error } = useChat<CopilotMessage>({
    id: threadId,
    messages: initialMessages,
    transport,
    onFinish,
  })
  const [stopped, setStopped] = useState(false)
  const [selection, setSelection] = useState<Selection | null>(null)
  const [pins, setPins] = useState<Pin[]>([])
  const [chartPins, setChartPins] = useState<ChartPin[]>([])
  const projectId = project?.id ?? null
  const bottomRef = useRef<HTMLDivElement>(null)
  const busy = status === 'submitted' || status === 'streaming'
  const last = messages.at(-1)

  // Braces matter: scrollIntoView can return a Promise, which React would treat as a cleanup function.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' })
  }, [messages])

  const send = useCallback(
    (text: string) => {
      setStopped(false)
      sendMessage({ text })
    },
    [sendMessage],
  )

  // A timer rather than a direct send, because StrictMode's trial cleanup below would abort it.
  useEffect(() => {
    if (!firstQuestion) return
    const timer = setTimeout(() => {
      send(firstQuestion)
      onFirstQuestionSent()
    })
    return () => clearTimeout(timer)
  }, [firstQuestion, send, onFirstQuestionSent])

  // Leaving a thread mid-run cancels it, and the backend then saves nothing.
  useEffect(() => () => void stop(), [stop])

  // The saved card is a convenience, so a failed load just shows it empty.
  useEffect(() => {
    if (projectId) api.listPins(projectId).then(setPins, () => setPins([]))
    if (projectId) api.listChartPins(projectId).then(setChartPins, () => setChartPins([]))
  }, [projectId])

  function savePin(pin: Pin) {
    setPins((current) => (current.some((saved) => saved.id === pin.id) ? current : [pin, ...current]))
  }

  function isPinned(citation: Citation | undefined) {
    return !!citation && pins.some((pin) => pin.chunk_id === citation.chunk_id && pin.quote === citation.quote)
  }

  async function pinCitation(citation: Citation | undefined) {
    if (!projectId || !citation) return
    savePin(await api.createPin(projectId, { chunkId: citation.chunk_id, quote: citation.quote, threadId }))
  }

  async function pinChart(messageId: string) {
    if (!projectId) return
    const pin = await api.createChartPin(projectId, messageId)
    setChartPins((current) => (current.some((saved) => saved.id === pin.id) ? current : [pin, ...current]))
  }

  function retry() {
    setStopped(false)
    regenerate()
  }

  function handleStop() {
    stop()
    setStopped(true)
  }

  const sourcePin = projectId ? { isPinned, onPin: pinCitation } : undefined
  const selectedMessage = messages.find((message) => message.id === selection?.messageId)
  const selectedCitations = selectedMessage ? (citationData(selectedMessage)?.citations ?? []) : []
  const failure = status === 'error' && error ? failureNotice(error, failureReason(last)) : null
  const lastAnswer = messages.findLast((message) => message.role === 'assistant')
  const wide = messages.some((message) => message.role === 'assistant' && !!citationData(message)?.chart)
  const panelOpen = selection !== null && selectedCitations.some((citation) => citation.number === selection.number)

  return (
    <div className="relative flex min-h-0 flex-1">
      <div className={cn('@container flex min-w-0 flex-col', panelOpen ? 'flex-[0_1_680px] max-[1100px]:flex-1' : 'flex-1')}>
        <div className="min-h-0 flex-1 overflow-y-auto">
          {messages.length === 0 && !firstQuestion ? (
            <EmptyState onAsk={send} />
          ) : (
            <div
              className={cn(
                'mx-auto flex max-w-[680px] flex-col gap-4 px-6 py-8 @[1040px]:max-w-[1600px]',
                wide
                  ? '@[1040px]:[&>*]:w-[calc(60%-2rem)]'
                  : '@[1040px]:[&>*]:w-full @[1040px]:[&>*]:max-w-[680px] @[1040px]:[&>*]:self-center',
              )}
            >
              {project && (
                <Link
                  to={`/projects/${project.id}`}
                  className="inline-flex min-h-8 w-fit items-center gap-1 rounded-md text-sm text-muted-foreground hover:text-foreground"
                >
                  <ArrowLeft className="size-3.5" aria-hidden="true" />
                  {project.name}
                </Link>
              )}
              {messages.map((message) => {
                if (message.role === 'user') {
                  return (
                    <div key={message.id} className="flex flex-col">
                      <div className="max-w-[80%] self-end rounded-xl bg-muted px-3.5 py-2.5 whitespace-pre-wrap">{messageText(message)}</div>
                    </div>
                  )
                }
                const citations = citationData(message)?.citations ?? []
                const chart = citationData(message)?.chart
                const running = busy && message === last
                const saved = project && message === lastAnswer
                const byNumber = (number: number) => citations.find((citation) => citation.number === number)
                const selected = selection?.messageId === message.id ? selection.number : null
                const select = (number: number) => setSelection({ messageId: message.id, number })
                const side = !running && (citations.length > 0 || saved) && (
                  <>
                    {/* Wide screens only: on a phone these would push the next question far down. */}
                    {citations.length > 0 && <SourcesCard citations={citations} selected={selected} onSelect={select} pin={sourcePin} />}
                    {saved && <SavedFigures project={project} pins={pins} />}
                  </>
                )
                if (!wide) {
                  return (
                    <div
                      key={message.id}
                      className="flex flex-col @[1280px]:grid @[1280px]:max-w-none! @[1280px]:grid-cols-[1fr_minmax(0,680px)_1fr] @[1280px]:items-start @[1280px]:gap-8"
                    >
                      <div className="flex min-w-0 flex-col gap-4 @[1280px]:col-start-2">
                        <AssistantMessage message={message} running={running} selected={selected} onSelect={select} />
                      </div>
                      {side && <div className="hidden min-w-0 flex-col gap-4 @[1280px]:flex">{side}</div>}
                    </div>
                  )
                }
                return (
                  <div
                    key={message.id}
                    className="flex flex-col gap-4 @[1040px]:w-full! @[1040px]:flex-row @[1040px]:items-start @[1040px]:gap-8"
                  >
                    <div className={cn('flex min-w-0 flex-col gap-4', COLUMN)}>
                      <AssistantMessage message={message} running={running} selected={selected} onSelect={select} />
                    </div>
                    {!running && (chart || citations.length > 0 || saved) && (
                      <div className="flex flex-col gap-4 @[1040px]:-mt-18 @[1040px]:w-[40%] @[1040px]:shrink-0">
                        {chart && (
                          <ChartBox
                            chart={chart}
                            selected={selected}
                            onSelect={select}
                            pin={projectId ? { isPinned: (number) => isPinned(byNumber(number)), onPin: (number) => pinCitation(byNumber(number)) } : undefined}
                            pinChart={
                              projectId
                                ? { isPinned: chartPins.some((saved) => saved.message_id === message.id), onPin: () => pinChart(message.id) }
                                : undefined
                            }
                          />
                        )}
                        {/* Wide screens only: on a phone these would push the next question far down. */}
                        {citations.length > 0 && (
                          <div className="hidden @[1040px]:block">
                            <SourcesCard citations={citations} selected={selected} onSelect={select} pin={sourcePin} />
                          </div>
                        )}
                        {saved && (
                          <div className="hidden @[1040px]:block">
                            <SavedFigures project={project} pins={pins} />
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )
              })}
              {busy && last?.role === 'user' && <StatusTimeline rows={[]} running summary="" />}
              {failure && (
                <Notice tone={failure.tone} title={failure.title} body={failure.body}>
                  <Button variant="outline" className="mt-2 h-11 w-fit px-3" onClick={retry}>
                    Try again
                  </Button>
                </Notice>
              )}
              {stopped && !busy && (
                <Notice tone="neutral" title="Stopped" body="Nothing was saved. Your question is still here if you want to run it again.">
                  <Button variant="outline" className="mt-2 h-11 w-fit px-3" onClick={retry}>
                    Try again
                  </Button>
                </Notice>
              )}
              <div ref={bottomRef} />
            </div>
          )}
        </div>
        {wide ? (
          <div className="mx-auto w-full @[1040px]:max-w-[1600px] @[1040px]:px-6 @[1040px]:[&_form]:max-w-none @[1040px]:[&_form]:px-0">
            <div className={COLUMN}>
              <Composer onSend={send} busy={busy} onStop={handleStop} />
            </div>
          </div>
        ) : (
          <Composer onSend={send} busy={busy} onStop={handleStop} />
        )}
      </div>
      {panelOpen && (
        <SourcePanel
          citations={selectedCitations}
          number={selection.number}
          onSelect={(number) => setSelection({ ...selection, number })}
          onClose={() => setSelection(null)}
          threadId={threadId}
          projectId={projectId}
          onPinned={savePin}
        />
      )}
    </div>
  )
}
