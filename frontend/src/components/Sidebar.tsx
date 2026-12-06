import { FileText, Plus, Trash2 } from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import type { Project, Thread } from '@/lib/api'
import { supabase } from '@/lib/supabase'
import { cn } from '@/lib/utils'

const ITEM = 'block min-h-10 w-full truncate rounded-lg px-2.5 py-2 text-left text-sm hover:bg-muted'
const LABEL = 'shrink-0 px-2.5 pt-2.5 pb-1 text-xs font-medium text-muted-foreground'

function itemClass({ isActive }: { isActive: boolean }) {
  return cn(ITEM, isActive && 'bg-accent font-medium text-accent-foreground')
}

type Props = {
  threads: Thread[]
  projects: Project[]
  projectsAvailable: boolean
  onNewProject: () => void
  onDeleteThread: (thread: Thread) => void
}

export default function Sidebar({ threads, projects, projectsAvailable, onNewProject, onDeleteThread }: Props) {
  return (
    <aside className="flex w-64 shrink-0 flex-col gap-4 border-r bg-sidebar px-3 py-4">
      <div className="px-2 py-1">
        <p className="m-0 font-semibold tracking-tight">Document Copilot</p>
        <p className="m-0 text-[13px] text-muted-foreground">ArgusSEC</p>
      </div>
      <Link
        to="/"
        className="flex h-11 items-center justify-center gap-2 rounded-lg bg-primary text-sm font-medium text-primary-foreground hover:bg-primary/80"
      >
        <Plus className="size-4" aria-hidden="true" />
        New chat
      </Link>
      <NavLink to="/documents" className={(state) => cn(itemClass(state), 'flex items-center gap-2')}>
        <FileText className="size-4" aria-hidden="true" />
        Documents
      </NavLink>
      <nav aria-label="Projects and chats" className="flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto">
        <div className={LABEL}>Projects</div>
        {projects.map((project) => (
          <NavLink key={project.id} to={`/projects/${project.id}`} className={itemClass}>
            {project.name}
          </NavLink>
        ))}
        {projectsAvailable ? (
          <button type="button" onClick={onNewProject} className={cn(ITEM, 'text-muted-foreground')}>
            + New project
          </button>
        ) : (
          <p className="m-0 px-2.5 py-1 text-sm text-muted-foreground">Projects aren't available right now.</p>
        )}
        <div className={LABEL}>Recent chats</div>
        {threads.map((thread) => (
          <div key={thread.id} className="group relative">
            <NavLink to={`/chat/${thread.id}`} className={(state) => cn(itemClass(state), 'pr-10')}>
              {thread.title ?? 'New chat'}
            </NavLink>
            {/* Shown on hover or keyboard focus, so the list stays calm. */}
            <button
              type="button"
              aria-label={`Delete chat ${thread.title ?? 'New chat'}`}
              onClick={() => onDeleteThread(thread)}
              className="absolute top-1/2 right-1 inline-flex size-8 -translate-y-1/2 items-center justify-center rounded-md text-muted-foreground opacity-0 group-hover:opacity-100 [@media(hover:none)]:opacity-100 hover:bg-background hover:text-destructive focus-visible:opacity-100"
            >
              <Trash2 className="size-4" aria-hidden="true" />
            </button>
          </div>
        ))}
      </nav>
      <Button variant="outline" className="h-11" onClick={() => supabase.auth.signOut()}>
        Sign out
      </Button>
    </aside>
  )
}
