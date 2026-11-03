import { useCallback, useEffect, useState } from 'react'
import { NavLink, useNavigate, useParams } from 'react-router-dom'

import ThreadView from '@/components/chat/ThreadView'
import { Button } from '@/components/ui/button'
import { api, type Thread } from '@/lib/api'
import { supabase } from '@/lib/supabase'
import { cn } from '@/lib/utils'

export default function ChatPage() {
  const { threadId } = useParams()
  const navigate = useNavigate()
  const [threads, setThreads] = useState<Thread[]>([])
  const [error, setError] = useState<string | null>(null)

  const loadThreads = useCallback(() => {
    api.listThreads().then(setThreads, (e: Error) => setError(e.message))
  }, [])

  useEffect(loadThreads, [loadThreads])

  async function newChat() {
    try {
      const thread = await api.createThread()
      setThreads((current) => [thread, ...current])
      navigate(`/chat/${thread.id}`)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="flex h-svh">
      <aside className="flex w-64 shrink-0 flex-col gap-2 border-r p-3">
        <Button onClick={newChat}>New chat</Button>
        {error && (
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>
        )}
        <nav className="flex flex-1 flex-col gap-1 overflow-y-auto">
          {threads.map((thread) => (
            <NavLink
              key={thread.id}
              to={`/chat/${thread.id}`}
              className={({ isActive }) =>
                cn('truncate rounded-md px-2 py-1.5 text-sm hover:bg-muted', isActive && 'bg-muted font-medium')
              }
            >
              {thread.title ?? 'New chat'}
            </NavLink>
          ))}
        </nav>
        <Button variant="outline" onClick={() => supabase.auth.signOut()}>
          Sign out
        </Button>
      </aside>
      <main className="flex min-w-0 flex-1 flex-col">
        {threadId ? (
          <ThreadView key={threadId} threadId={threadId} onTurnFinished={loadThreads} />
        ) : (
          <p className="m-auto text-sm text-muted-foreground">Start a new chat or pick one from the list.</p>
        )}
      </main>
    </div>
  )
}
