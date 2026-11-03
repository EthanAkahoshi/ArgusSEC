import type { Session } from '@supabase/supabase-js'
import { useEffect, useState } from 'react'

import { supabase } from '@/lib/supabase'

export async function getAccessToken(): Promise<string | undefined> {
  // getSession refreshes an expired token before returning it.
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token
}

// undefined while the stored session loads, null when signed out.
export function useSession(): Session | null | undefined {
  const [session, setSession] = useState<Session | null | undefined>(undefined)

  useEffect(() => {
    // Fires INITIAL_SESSION immediately, so no separate getSession() call is needed.
    const { data } = supabase.auth.onAuthStateChange((_event, next) => setSession(next))
    return () => data.subscription.unsubscribe()
  }, [])

  return session
}
