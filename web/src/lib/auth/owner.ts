import { isAllowedEmail } from "@/lib/auth/allowed";
import { createClient } from "@/lib/supabase/server";

/** Defence in depth for route handlers (middleware already guards /api): is this the owner? */
export async function isOwnerRequest(): Promise<boolean> {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  return isAllowedEmail(user?.email, process.env.ALLOWED_EMAIL);
}
