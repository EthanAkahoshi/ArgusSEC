import { useCallback, useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import Chat from '@/components/chat/Chat'
import { api, type Project } from '@/lib/api'
import type { CopilotMessage } from '@/lib/chat-types'

type Props = { threadId: string; onTurnFinished: () => void; project: Project | null }

// Mount with key={threadId} so switching threads starts from a clean load.
export default function ThreadView({ threadId, onTurnFinished, project }: Props) {
  const [messages, setMessages] = useState<CopilotMessage[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const location = useLocation()
  const navigate = useNavigate()
  const firstQuestion = (location.state as { question?: string } | null)?.question ?? null

  useEffect(() => {
    api.listMessages(threadId).then(setMessages, (e: Error) => setError(e.message))
  }, [threadId])

  // History state survives a reload, so it's cleared or the question would be asked twice.
  const clearFirstQuestion = useCallback(() => {
    navigate(location.pathname, { replace: true, state: null })
  }, [navigate, location.pathname])

  if (error) {
    return (
      <p role="alert" className="m-auto text-sm text-destructive">
        {error}
      </p>
    )
  }
  if (!messages) return <p className="m-auto text-sm text-muted-foreground">Loading…</p>
  return (
    <Chat
      threadId={threadId}
      initialMessages={messages}
      onFinish={onTurnFinished}
      project={project}
      firstQuestion={firstQuestion}
      onFirstQuestionSent={clearFirstQuestion}
    />
  )
}
