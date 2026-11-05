import type { ReactNode } from 'react'

import type { NoticeContent } from '@/lib/failures'
import { cn } from '@/lib/utils'

const TONES: Record<NoticeContent['tone'], string> = {
  warning: 'border-warning-line bg-warning-soft text-warning',
  danger: 'border-danger-line bg-danger-soft text-danger',
  neutral: 'border-input bg-muted text-foreground',
}

type Props = { tone: NoticeContent['tone']; title: string; body: string; children?: ReactNode }

export default function Notice({ tone, title, body, children }: Props) {
  return (
    <div role={tone === 'warning' ? 'status' : 'alert'} className={cn('flex flex-col gap-1 rounded-lg border px-4 py-3.5', TONES[tone])}>
      <p className="m-0 font-semibold">{title}</p>
      <p className="m-0">{body}</p>
      {children}
    </div>
  )
}
