import type { UIMessage } from 'ai'
import { useEffect, useState } from 'react'

import Chat from '@/components/chat/Chat'
import { api } from '@/lib/api'

type Props = { threadId: string; onTurnFinished: () => void }

// Mount with key={threadId} so switching threads starts from a clean load.
export default function ThreadView({ threadId, onTurnFinished }: Props) {
  const [messages, setMessages] = useState<UIMessage[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.listMessages(threadId).then(setMessages, (e: Error) => setError(e.message))
  }, [threadId])

  if (error) {
    return (
      <p role="alert" className="m-auto text-sm text-destructive">
        {error}
      </p>
    )
  }
  if (!messages) return <p className="m-auto text-sm text-muted-foreground">Loading…</p>
  return <Chat threadId={threadId} initialMessages={messages} onFinish={onTurnFinished} />
}
