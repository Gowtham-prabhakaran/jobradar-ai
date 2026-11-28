"use server";

import { redirect } from "next/navigation";
import { z } from "zod";

import { isAllowedEmail, safeNextPath } from "@/lib/auth/allowed";
import { createClient } from "@/lib/supabase/server";

export type LoginState = { status: "idle" | "error"; message?: string };

const Credentials = z.object({ email: z.email(), password: z.string().min(1).max(200) });

// One message for every failure, so the form never reveals which email may sign in.
const WRONG: LoginState = { status: "error", message: "Email or password is incorrect." };

export async function signIn(_prev: LoginState, form: FormData): Promise<LoginState> {
  const parsed = Credentials.safeParse({
    email: String(form.get("email") ?? "").trim(),
    password: String(form.get("password") ?? ""),
  });
  if (!parsed.success) return WRONG;
  if (!isAllowedEmail(parsed.data.email, process.env.ALLOWED_EMAIL)) return WRONG;

  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithPassword(parsed.data);
  if (error) {
    return error.status === 429
      ? { status: "error", message: "Too many attempts. Wait a few minutes and try again." }
      : WRONG;
  }
  redirect(safeNextPath(String(form.get("next") ?? "")));
}
