"use client";

import { useActionState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import { type LoginState, sendMagicLink } from "./actions";

export function LoginForm({ next, error }: { next: string; error: string | null }) {
  const [state, action, pending] = useActionState<LoginState, FormData>(sendMagicLink, {
    status: "idle",
  });
  const message =
    state.message ??
    (error === "not_allowed"
      ? "That account can't use this dashboard."
      : error
        ? "That sign-in link didn't work. Open it in the same browser you requested it from; links also expire after one use or an hour."
        : null);
  const isError = state.status === "error" || (state.status === "idle" && Boolean(error));

  return (
    <form action={action} className="mt-6 space-y-3">
      <input type="hidden" name="next" value={next} />
      <label htmlFor="email" className="block text-sm font-medium">
        Email
      </label>
      <Input
        id="email"
        name="email"
        type="email"
        autoComplete="email"
        required
        placeholder="you@example.com"
        className="h-10"
      />
      <Button type="submit" disabled={pending} className="h-10 w-full">
        {pending ? "Sending link…" : "Email me a sign-in link"}
      </Button>
      {message && (
        <p
          role="status"
          className={isError ? "text-sm text-destructive" : "text-sm text-muted-foreground"}
        >
          {message}
        </p>
      )}
    </form>
  );
}
