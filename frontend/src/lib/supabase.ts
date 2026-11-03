import { createClient } from '@supabase/supabase-js'

import { env } from '@/lib/env'

// Defaults persist the session in localStorage and refresh the access token automatically.
export const supabase = createClient(env.SUPABASE_URL, env.SUPABASE_ANON_KEY)
