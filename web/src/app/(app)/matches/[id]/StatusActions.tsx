"use client";

import { useOptimistic, useTransition } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import type { MatchStatus } from "@/lib/matches/filters";

import { updateMatchStatus } from "../actions";
import { STATUS_LABEL } from "../status";

const ACTIONS: MatchStatus[] = ["interested", "applied", "not_relevant"];

export function StatusActions({ id, status }: { id: string; status: MatchStatus }) {
  const [pending, startTransition] = useTransition();
  const [current, setCurrent] = useOptimistic(status);

  function choose(next: MatchStatus) {
    const target = next === current ? "new" : next; // pressing the active status clears it
    startTransition(async () => {
      setCurrent(target);
      const result = await updateMatchStatus(id, target);
      if (result.ok) {
        toast.success(target === "new" ? "Status cleared" : `Marked as ${STATUS_LABEL[target]}`);
      } else {
        toast.error(result.error);
      }
    });
  }

  return (
    <div
      role="group"
      aria-label="Set status"
      className="fixed inset-x-0 bottom-0 z-10 border-t bg-background/95 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] backdrop-blur sm:static sm:border-0 sm:bg-transparent sm:p-0 sm:backdrop-blur-none"
    >
      <div className="mx-auto flex max-w-3xl gap-2">
        {ACTIONS.map((action) => {
          const active = current === action;
          return (
            <Button
              key={action}
              variant={active ? "default" : "outline"}
              aria-pressed={active}
              disabled={pending}
              onClick={() => choose(action)}
              className="flex-1 sm:flex-none"
            >
              {STATUS_LABEL[action]}
            </Button>
          );
        })}
      </div>
    </div>
  );
}
