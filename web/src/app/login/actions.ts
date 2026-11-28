"use server";

import { headers } from "next/headers";
import { z } from "zod";

import { isAllowedEmail, safeNextPath } from "@/lib/auth/allowed";
import { createClient } from "@/lib/supabase/server";

export type LoginState = { status: "idle" | "sent" | "error"; message?: string };

const Email = z.email();

export async function sendMagicLink(_prev: LoginState, form: FormData): Promise<LoginState> {
  const parsed = Email.safeParse(String(form.get("email") ?? "").trim());
  if (!parsed.success) return { status: "error", message: "Enter a valid email address." };

  // Same reply whether or not the email is allowed, so the page doesn't reveal the owner's
  // address. Only the allowed email gets a link (and only it can pass the callback check).
  const sent: LoginState = {
    status: "sent",
    message: "If that address can sign in, a link is on its way. Check your inbox.",
  };
  if (!isAllowedEmail(parsed.data, process.env.ALLOWED_EMAIL)) return sent;

  const h = await headers();
  const origin = `${h.get("x-forwarded-proto") ?? "http"}://${h.get("host")}`;
  const next = safeNextPath(String(form.get("next") ?? ""));
  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithOtp({
    email: parsed.data,
    options: { emailRedirectTo: `${origin}/auth/callback?next=${encodeURIComponent(next)}` },
  });
  if (error) {
    return {
      status: "error",
      message:
        error.status === 429
          ? "Too many sign-in emails. Wait a minute and try again."
          : "Couldn't send the link. Try again in a moment.",
    };
  }
  return sent;
}
