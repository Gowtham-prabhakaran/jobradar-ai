import { type NextRequest, NextResponse } from "next/server";

import { isAllowedEmail, safeNextPath } from "@/lib/auth/allowed";
import { createClient } from "@/lib/supabase/server";

/** Magic-link landing: exchange the code for a session, then admit only the owner. */
export async function GET(request: NextRequest) {
  const url = request.nextUrl;
  const code = url.searchParams.get("code");
  const next = safeNextPath(url.searchParams.get("next"));
  const toLogin = (error: string) => NextResponse.redirect(new URL(`/login?error=${error}`, url));

  if (!code) return toLogin("link");
  const supabase = await createClient();
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  if (error) return toLogin("link");

  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!isAllowedEmail(user?.email, process.env.ALLOWED_EMAIL)) {
    await supabase.auth.signOut();
    return toLogin("not_allowed");
  }
  return NextResponse.redirect(new URL(next, url));
}
