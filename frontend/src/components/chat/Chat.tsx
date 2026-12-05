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
import SourcePanel from '@/components/chat/SourcePanel'
import StatusTimeline from '@/components/chat/StatusTimeline'
import { Button } from '@/components/ui/button'
import type { Project } from '@/lib/api'
import { citationData, type CopilotMessage, failureReason, messageText } from '@/lib/chat-types'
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

// From 1040px the page splits: 60% for the chat, a 2rem gap, 40% for the chart.
// Narrower (or with the source panel open) the chart drops below its answer.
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

  function retry() {
    setStopped(false)
    regenerate()
  }

  function handleStop() {
    stop()
    setStopped(true)
  }

  const selectedMessage = messages.find((message) => message.id === selection?.messageId)
  const selectedCitations = selectedMessage ? (citationData(selectedMessage)?.citations ?? []) : []
  const failure = status === 'error' && error ? failureNotice(error, failureReason(last)) : null
  const panelOpen = selection !== null && selectedCitations.some((citation) => citation.number === selection.number)

  return (
    <div className="relative flex min-h-0 flex-1">
      <div className={cn('@container flex min-w-0 flex-col', panelOpen ? 'flex-[0_1_680px] max-[1100px]:flex-1' : 'flex-1')}>
        <div className="min-h-0 flex-1 overflow-y-auto">
          {messages.length === 0 && !firstQuestion ? (
            <EmptyState onAsk={send} />
          ) : (
            <div className={'mx-auto flex max-w-[680px] flex-col gap-4 px-6 py-8 @[1040px]:max-w-[1600px] @[1040px]:[&>*]:max-w-[calc(60%-2rem)]'}>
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
                    <div key={message.id} className={cn('flex flex-col', COLUMN)}>
                      <div className="max-w-[80%] self-end rounded-xl bg-muted px-3.5 py-2.5 whitespace-pre-wrap">{messageText(message)}</div>
                    </div>
                  )
                }
                const chart = citationData(message)?.chart
                const selected = selection?.messageId === message.id ? selection.number : null
                const select = (number: number) => setSelection({ messageId: message.id, number })
                return (
                  <div
                    key={message.id}
                    className="flex flex-col gap-4 @[1040px]:max-w-none! @[1040px]:flex-row @[1040px]:items-start @[1040px]:gap-8"
                  >
                    <div className={cn('flex min-w-0 flex-col gap-4', COLUMN)}>
                      <AssistantMessage message={message} running={busy && message === last} selected={selected} onSelect={select} />
                    </div>
                    {chart && !(busy && message === last) && (
                      <div className="@[1040px]:-mt-18 @[1040px]:w-[40%] @[1040px]:shrink-0">
                        <ChartBox chart={chart} selected={selected} onSelect={select} />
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
        <div className="mx-auto w-full @[1040px]:max-w-[1600px] @[1040px]:px-6 @[1040px]:[&_form]:max-w-none @[1040px]:[&_form]:px-0">
          <div className={COLUMN}>
            <Composer onSend={send} busy={busy} onStop={handleStop} />
          </div>
        </div>
      </div>
      {panelOpen && (
        <SourcePanel
          citations={selectedCitations}
          number={selection.number}
          onSelect={(number) => setSelection({ ...selection, number })}
          onClose={() => setSelection(null)}
          threadId={threadId}
          projectId={project?.id ?? null}
        />
      )}
    </div>
  )
}
