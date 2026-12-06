import { useCallback, useEffect, useState } from 'react'
import { useMatch, useNavigate, useParams } from 'react-router-dom'

import Composer from '@/components/chat/Composer'
import EmptyState from '@/components/chat/EmptyState'
import ThreadView from '@/components/chat/ThreadView'
import DocumentsView from '@/components/DocumentsView'
import ProjectView from '@/components/ProjectView'
import Sidebar from '@/components/Sidebar'
import UserBadge from '@/components/UserBadge'
import { api, type CoveredCompany, type Filings, type Project, type Thread } from '@/lib/api'

const MAX_NAMED = 6

function corpusLabel(companies: CoveredCompany[]): string {
  if (companies.length === 0) return '10-K filings'
  const names = companies.length <= MAX_NAMED ? companies.map((c) => c.company).join(', ') : `${companies.length} companies`
  const years = companies.flatMap((c) => c.fiscal_years)
  const first = Math.min(...years)
  const last = Math.max(...years)
  const span = first === last ? `FY${first}` : `FY${first}–${String(last).slice(-2)}`
  return `10-K filings: ${names} · ${span}`
}

export default function ChatPage() {
  const { threadId, projectId } = useParams()
  const navigate = useNavigate()
  const onDocuments = useMatch('/documents') !== null
  const [companies, setCompanies] = useState<CoveredCompany[]>([])
  const [threads, setThreads] = useState<Thread[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [projectsAvailable, setProjectsAvailable] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadThreads = useCallback(() => {
    api.listThreads().then(setThreads, (e: Error) => setError(e.message))
  }, [])

  useEffect(loadThreads, [loadThreads])

  useEffect(() => {
    api.listFilings().then((filings) => setCompanies(filings.companies), () => {})
  }, [])

  const filingsLoaded = useCallback((filings: Filings) => setCompanies(filings.companies), [])

  useEffect(() => {
    api.listProjects().then(setProjects, () => setProjectsAvailable(false))
  }, [])

  async function startChat(question: string, inProject?: string) {
    try {
      const thread = await api.createThread(inProject)
      setThreads((current) => [thread, ...current])
      setError(null)
      navigate(`/chat/${thread.id}`, { state: { question } })
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function newProject() {
    try {
      const project = await api.createProject('Untitled project')
      setProjects((current) => [project, ...current])
      navigate(`/projects/${project.id}`)
    } catch {
      setProjectsAvailable(false)
    }
  }

  async function deleteChat(thread: Thread) {
    if (!window.confirm(`Delete "${thread.title ?? 'New chat'}"? This can't be undone. Pins saved from it stay in their project.`)) return
    try {
      await api.deleteThread(thread.id)
      setThreads((current) => current.filter((item) => item.id !== thread.id))
      setError(null)
      if (thread.id === threadId) navigate('/')
    } catch {
      setError("Couldn't delete that chat. Try again in a moment.")
    }
  }

  function projectChanged(project: Project) {
    setProjects((current) => current.map((item) => (item.id === project.id ? project : item)))
  }

  const threadProjectId = threads.find((thread) => thread.id === threadId)?.project_id
  const threadProject = projects.find((project) => project.id === threadProjectId) ?? null

  return (
    <div className="flex h-svh">
      <Sidebar threads={threads} projects={projects} projectsAvailable={projectsAvailable} onNewProject={newProject} onDeleteThread={deleteChat} />
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex min-h-14 items-center justify-between gap-4 border-b px-6 text-[13px] text-muted-foreground">
          <span className="min-w-0 truncate">{corpusLabel(companies)}</span>
          <UserBadge />
        </header>
        {error && (
          <p role="alert" className="m-0 px-6 pt-3 text-sm text-destructive">
            {error}
          </p>
        )}
        {onDocuments ? (
          <DocumentsView onLoaded={filingsLoaded} />
        ) : threadId ? (
          <ThreadView key={threadId} threadId={threadId} onTurnFinished={loadThreads} project={threadProject} />
        ) : projectId ? (
          <ProjectView
            key={projectId}
            projectId={projectId}
            threads={threads}
            onChanged={projectChanged}
            onAsk={(question) => startChat(question, projectId)}
          />
        ) : (
          <>
            <div className="min-h-0 flex-1 overflow-y-auto">
              <EmptyState onAsk={(question) => startChat(question)} />
            </div>
            <Composer onSend={(question) => startChat(question)} />
          </>
        )}
      </main>
    </div>
  )
}
