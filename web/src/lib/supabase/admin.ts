import { createClient } from "@supabase/supabase-js";

import type { Database } from "@/types/db";

/**
 * Service-role client: bypasses RLS. SERVER ONLY — the key has no NEXT_PUBLIC_ prefix, so Next
 * never ships it to the browser; still, import this only from server components/actions.
 *
 * DECISION (Phase 4): RLS is on with no policies until Phase 5 adds owner sign-in, so the anon
 * key reads nothing. Until then the dashboard reads through this client, which is safe only while
 * the app runs locally. Phase 5 must switch lib/data to the session client (lib/supabase/server)
 * and add owner-only RLS policies BEFORE any deployment.
 */
export function createAdminClient() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !key) {
    throw new Error(
      "Set NEXT_PUBLIC_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in the repo-root .env",
    );
  }
  return createClient<Database>(url, key, { auth: { persistSession: false } });
}
