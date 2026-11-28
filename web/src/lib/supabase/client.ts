import { createBrowserClient } from "@supabase/ssr";

import type { Database } from "@/types/db";

/** Browser client (anon key, RLS applies). Used for sign-in from Phase 5. */
export function createClient() {
  return createBrowserClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
  );
}
