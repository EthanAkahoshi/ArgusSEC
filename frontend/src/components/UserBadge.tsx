import { UserRound } from 'lucide-react'

import { useSession } from '@/lib/auth'

// Who is signed in, top right of every page inside the app.
export default function UserBadge() {
  const email = useSession()?.user.email
  if (!email) return null

  return (
    <div className="flex min-w-0 items-center gap-2" title={`Signed in as ${email}`}>
      <span className="truncate text-[13px] text-foreground max-sm:sr-only">{email}</span>
      <span className="inline-flex size-8 shrink-0 items-center justify-center rounded-full bg-accent text-accent-foreground" aria-hidden="true">
        <UserRound className="size-4" />
      </span>
    </div>
  )
}
