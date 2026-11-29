"use client";

import { useTransition } from "react";
import { toast } from "sonner";

import { markAllSeen } from "./actions";

export function MarkSeenButton() {
  const [pending, startTransition] = useTransition();
  return (
    <button
      type="button"
      disabled={pending}
      onClick={() =>
        startTransition(async () => {
          const result = await markAllSeen();
          if (!result.ok) toast.error(result.error);
        })
      }
      className="inline-flex h-8 items-center rounded-md px-3 text-sm font-medium text-band-foreground/90 transition-colors hover:bg-band-foreground/10 hover:text-band-foreground focus-visible:ring-2 focus-visible:ring-band-foreground focus-visible:outline-none disabled:opacity-60"
    >
      {pending ? "Marking…" : "Mark all seen"}
    </button>
  );
}
