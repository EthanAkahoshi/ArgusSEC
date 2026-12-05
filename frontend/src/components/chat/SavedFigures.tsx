import { Pin as PinIcon } from 'lucide-react'
import { Link } from 'react-router-dom'

import type { Pin, Project } from '@/lib/api'

const SHOWN = 5

type Props = { project: Project; pins: Pin[] }

export default function SavedFigures({ project, pins }: Props) {
  return (
    <aside aria-label="Saved in this project" className="flex flex-col gap-2.5 rounded-xl border border-border bg-card p-4">
      <div className="flex items-center gap-2 text-sm font-medium">
        <PinIcon className="size-4 text-muted-foreground" aria-hidden="true" />
        Saved in {project.name}
      </div>
      {pins.length === 0 ? (
        <p className="m-0 text-[13px] text-muted-foreground">Pin a chart column or a source to keep it here.</p>
      ) : (
        <ul className="m-0 flex list-none flex-col gap-2 p-0">
          {pins.slice(0, SHOWN).map((pin) => (
            <li key={pin.id} className="rounded-lg bg-muted/50 px-2.5 py-2 text-[13px]">
              <p className="m-0 font-medium">
                {pin.company} <span className="font-normal text-muted-foreground">· {pin.filing}</span>
              </p>
              <p className="m-0 line-clamp-2 whitespace-pre-line text-muted-foreground tabular-nums">{pin.quote}</p>
            </li>
          ))}
        </ul>
      )}
      <Link to={`/projects/${project.id}`} className="w-fit text-[13px] text-primary hover:text-foreground">
        {pins.length > SHOWN ? `View all ${pins.length} in the project` : 'Open the project'}
      </Link>
    </aside>
  )
}
