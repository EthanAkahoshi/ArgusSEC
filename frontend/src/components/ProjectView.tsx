import { Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import ColumnChart from '@/components/chat/ColumnChart'
import { shownInBillions } from '@/lib/chart'
import Composer from '@/components/chat/Composer'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { api, type ChartPin, type Pin, type Project, type Thread } from '@/lib/api'

const NOTES_SAVE_DELAY_MS = 800

type Props = {
  projectId: string
  threads: Thread[]
  onChanged: (project: Project) => void
  onAsk: (question: string) => void
}

// Mount with key={projectId} so switching projects starts from a clean load.
export default function ProjectView({ projectId, threads, onChanged, onAsk }: Props) {
  const [project, setProject] = useState<Project | null>(null)
  const [pins, setPins] = useState<Pin[]>([])
  const [chartPins, setChartPins] = useState<ChartPin[]>([])
  const [name, setName] = useState('')
  const [notes, setNotes] = useState('')
  const [unavailable, setUnavailable] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const savedNotes = useRef('')
  const latestNotes = useRef('')

  useEffect(() => {
    Promise.all([api.getProject(projectId), api.listPins(projectId)]).then(
      ([loaded, loadedPins]) => {
        setProject(loaded)
        setPins(loadedPins)
        setName(loaded.name)
        setNotes(loaded.notes)
        savedNotes.current = loaded.notes
        latestNotes.current = loaded.notes
      },
      () => setUnavailable(true),
    )
    // Loaded apart so a failure here still shows the rest of the project.
    api.listChartPins(projectId).then(setChartPins, () => setChartPins([]))
  }, [projectId])

  async function save(changes: { name?: string; notes?: string }): Promise<boolean> {
    try {
      const updated = await api.updateProject(projectId, changes)
      setProject(updated)
      onChanged(updated)
      setSaveError(null)
      return true
    } catch {
      setSaveError("Couldn't save. Your text is still here, so try again in a moment.")
      return false
    }
  }

  function saveNotes() {
    if (latestNotes.current === savedNotes.current) return
    const previous = savedNotes.current
    savedNotes.current = latestNotes.current
    // Forget a failed save so the next edit or blur tries again.
    void save({ notes: latestNotes.current }).then((saved) => {
      if (!saved) savedNotes.current = previous
    })
  }

  function saveName() {
    const trimmed = name.trim()
    if (!trimmed || !project) setName(project?.name ?? '')
    else if (trimmed !== project.name) void save({ name: trimmed })
  }

  useEffect(() => {
    const timer = setTimeout(saveNotes, NOTES_SAVE_DELAY_MS)
    return () => clearTimeout(timer)
  }, [notes])

  // Catches leaving by the browser's back button, where the notes box never blurs.
  useEffect(() => saveNotes, [])

  async function removePin(pinId: string) {
    try {
      await api.deletePin(projectId, pinId)
      setPins((current) => current.filter((pin) => pin.id !== pinId))
    } catch {
      setSaveError("Couldn't remove that pin. Try again in a moment.")
    }
  }

  async function removeChartPin(pinId: string) {
    try {
      await api.deleteChartPin(projectId, pinId)
      setChartPins((current) => current.filter((pin) => pin.id !== pinId))
    } catch {
      setSaveError("Couldn't remove that chart. Try again in a moment.")
    }
  }

  if (unavailable) {
    return <p className="m-auto text-sm text-muted-foreground">This project isn't available right now.</p>
  }
  if (!project) return <p className="m-auto text-sm text-muted-foreground">Loading…</p>

  const chats = threads.filter((thread) => thread.project_id === projectId)

  return (
    <>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto max-w-[960px] px-6 pt-10 pb-8">
          <label htmlFor="project-name" className="sr-only">
            Project name
          </label>
          <input
            id="project-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            onBlur={saveName}
            autoComplete="off"
            maxLength={120}
            className="-ml-2 w-full rounded-lg border border-transparent bg-transparent px-2 py-1 text-[28px] leading-tight font-semibold tracking-tight outline-none hover:border-input focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
          />
          <p className="m-0 mt-1 mb-7 text-sm text-muted-foreground">{chats.length === 1 ? '1 chat' : `${chats.length} chats`}</p>
          {saveError && (
            <p role="alert" className="m-0 mb-4 text-sm text-destructive">
              {saveError}
            </p>
          )}
          <div className="grid grid-cols-[minmax(0,1fr)_300px] gap-8 max-[900px]:grid-cols-1">
            <div>
              <Label htmlFor="project-notes" className="mb-1.5 text-[13px] font-medium text-muted-foreground">
                Notes
              </Label>
              <Textarea
                id="project-notes"
                value={notes}
                onChange={(event) => {
                  latestNotes.current = event.target.value
                  setNotes(event.target.value)
                }}
                onBlur={saveNotes}
                maxLength={20_000}
                placeholder="What you're tracking, open questions, things to check…"
                className="min-h-80 bg-card px-3.5 py-3 text-[15px] leading-relaxed md:text-[15px] dark:bg-card"
              />
              <p className="m-0 mt-2 text-[13px] text-muted-foreground">
                Notes are for you. Answers come only from the filings and never cite your notes.
              </p>
            </div>
            <div className="flex flex-col gap-6">
              <section>
                <h2 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Chats in this project</h2>
                <div className="flex flex-col gap-2">
                  {chats.map((chat) => (
                    <Link key={chat.id} to={`/chat/${chat.id}`} className="block min-h-11 rounded-lg border px-3 py-2.5 text-sm hover:border-primary hover:bg-muted">
                      {chat.title ?? 'New chat'}
                    </Link>
                  ))}
                  {chats.length === 0 && (
                    <p className="m-0 text-sm text-muted-foreground">No chats yet. Ask a question below to start one here.</p>
                  )}
                </div>
              </section>
              <section>
                <h2 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Pinned passages</h2>
                <div className="flex flex-col gap-2">
                  {pins.map((pin) => (
                    <article key={pin.id} className="rounded-lg border p-3 text-sm">
                      <div className="flex items-start justify-between gap-2">
                        <p className="m-0 font-medium">
                          {pin.company}
                          <span className="block text-[13px] font-normal text-muted-foreground">
                            {[pin.filing, pin.location].filter(Boolean).join(' · ')}
                          </span>
                        </p>
                        <Button variant="ghost" size="icon-lg" aria-label={`Remove pin from ${pin.company}`} onClick={() => removePin(pin.id)}>
                          <Trash2 aria-hidden="true" />
                        </Button>
                      </div>
                      <p className="m-0 mt-2 rounded-md bg-quote px-2.5 py-2 whitespace-pre-line tabular-nums">{pin.quote}</p>
                      {pin.thread_id && (
                        <Link to={`/chat/${pin.thread_id}`} className="mt-2 inline-block text-[13px] text-primary hover:text-foreground">
                          Open the chat
                        </Link>
                      )}
                    </article>
                  ))}
                  {pins.length === 0 && (
                    <p className="m-0 text-sm text-muted-foreground">Pin a passage from a chat's source panel to keep it here.</p>
                  )}
                </div>
              </section>
              <section>
                <h2 className="m-0 mb-1.5 text-[13px] font-medium text-muted-foreground">Pinned visuals</h2>
                <div className="flex flex-col gap-2">
                  {chartPins.map((pin) => (
                    <article key={pin.id} className="rounded-lg border p-3 text-sm">
                      <div className="mb-3 flex items-start justify-between gap-2">
                        <p className="m-0 font-medium">
                          {pin.chart.title}
                          <span className="block text-[13px] font-normal text-muted-foreground">{shownInBillions(pin.chart).unit}</span>
                        </p>
                        <Button variant="ghost" size="icon-lg" aria-label={`Remove chart ${pin.chart.title}`} onClick={() => removeChartPin(pin.id)}>
                          <Trash2 aria-hidden="true" />
                        </Button>
                      </div>
                      <ColumnChart chart={shownInBillions(pin.chart)} />
                      {pin.thread_id && (
                        <Link to={`/chat/${pin.thread_id}`} className="mt-2 inline-block text-[13px] text-primary hover:text-foreground">
                          Open the chat
                        </Link>
                      )}
                    </article>
                  ))}
                  {chartPins.length === 0 && (
                    <p className="m-0 text-sm text-muted-foreground">Pin a chart from an answer in this project to keep it here.</p>
                  )}
                </div>
              </section>
            </div>
          </div>
        </div>
      </div>
      <Composer onSend={onAsk} placeholder="Start a chat in this project…" />
    </>
  )
}
