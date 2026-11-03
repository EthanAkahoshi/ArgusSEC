import { useChat } from '@ai-sdk/react'
import { DefaultChatTransport, type UIMessage } from 'ai'
import { type FormEvent, useEffect, useRef } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { env } from '@/lib/env'
import { authHeaders } from '@/lib/http'
import { cn } from '@/lib/utils'

const transport = new DefaultChatTransport({
  api: `${env.API_BASE_URL}/chat/stream`,
  headers: authHeaders,
  prepareSendMessagesRequest: ({ id, messages }) => ({ body: { threadId: id, messages } }),
})

type Props = { threadId: string; initialMessages: UIMessage[]; onFinish: () => void }

export default function Chat({ threadId, initialMessages, onFinish }: Props) {
  const { messages, sendMessage, status, error } = useChat({
    id: threadId,
    messages: initialMessages,
    transport,
    onFinish,
  })
  const bottomRef = useRef<HTMLDivElement>(null)
  const busy = status === 'submitted' || status === 'streaming'

  useEffect(() => bottomRef.current?.scrollIntoView({ block: 'end' }), [messages])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const text = String(new FormData(form).get('message')).trim()
    if (!text) return
    sendMessage({ text })
    form.reset()
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-1 flex-col gap-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <p className="m-auto text-sm text-muted-foreground">Ask a question about the filings.</p>
        )}
        {messages.map((message) => (
          <div
            key={message.id}
            className={cn(
              'max-w-[80%] rounded-lg px-3 py-2 whitespace-pre-wrap',
              message.role === 'user' ? 'self-end bg-primary text-primary-foreground' : 'self-start bg-muted',
            )}
          >
            {message.parts.map((part, i) => (part.type === 'text' ? <span key={i}>{part.text}</span> : null))}
          </div>
        ))}
        {busy && (
          <p role="status" className="text-sm text-muted-foreground">
            {status === 'submitted' ? 'Thinking…' : 'Writing…'}
          </p>
        )}
        {error && (
          <p role="alert" className="text-sm text-destructive">
            {error.message}
          </p>
        )}
        <div ref={bottomRef} />
      </div>
      <form onSubmit={handleSubmit} className="flex gap-2 border-t p-4">
        <Input name="message" placeholder="Ask about the filings…" autoComplete="off" aria-label="Message" />
        <Button type="submit" disabled={busy}>
          Send
        </Button>
      </form>
    </div>
  )
}
