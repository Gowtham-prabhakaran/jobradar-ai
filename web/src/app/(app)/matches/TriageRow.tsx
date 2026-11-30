"use client";

import { ExternalLink, Star } from "lucide-react";
import Link from "next/link";
import { useOptimistic, useState, useTransition } from "react";
import { toast } from "sonner";

import { ScoreBadge } from "@/components/features/ScoreBadge";
import type { MatchStatus } from "@/lib/matches/filters";
import { cn } from "@/lib/utils";

import { updateMatchStatus } from "./actions";
import { STATUS_LABEL } from "./status";

export type TriageItem = {
  id: string;
  title: string;
  company: string;
  where: string;
  matched: string;
  url: string;
  credit: string | null;
  isWatchlist: boolean;
  isNew: boolean;
  llmScore: number | null;
  status: MatchStatus;
  has: string[];
  missing: string[];
};

const ACTIONS: { status: MatchStatus; label: string; on: string }[] = [
  { status: "interested", label: "Interested", on: "bg-accent text-accent-foreground" },
  { status: "applied", label: "Applied", on: "bg-primary text-primary-foreground" },
  { status: "not_relevant", label: "Not relevant", on: "bg-secondary text-foreground" },
];

type Props = { item: TriageItem; visible: MatchStatus[] };

export function TriageRow({ item, visible }: Props) {
  const [pending, startTransition] = useTransition();
  const [status, setStatus] = useOptimistic(item.status);
  const [gone, setGone] = useState(false);

  function choose(next: MatchStatus, undoFrom?: MatchStatus) {
    const target = next === status && !undoFrom ? "new" : next;
    const previous = undoFrom ?? status;
    startTransition(async () => {
      setStatus(target);
      const result = await updateMatchStatus(item.id, target);
      if (!result.ok) {
        toast.error(result.error);
        return;
      }
      const leaves = !visible.includes(target);
      setGone(leaves);
      if (undoFrom) return;
      toast.success(
        target === "new" ? `Cleared: ${item.title}` : `${STATUS_LABEL[target]}: ${item.title}`,
        leaves ? { action: { label: "Undo", onClick: () => choose(previous, target) } } : undefined,
      );
    });
  }

  if (gone) return null;

  return (
    <tr
      className={cn(
        "grid grid-cols-[3.5rem_1fr_auto] gap-x-3 gap-y-2 border-t px-4 py-3.5 transition-colors first:border-t-0 hover:bg-muted/40 md:table-row md:p-0",
        pending && "opacity-70",
      )}
    >
      <td className="row-span-2 md:py-2.5 md:pr-2 md:pl-5 md:align-middle">
        <ScoreBadge llmScore={item.llmScore} />
      </td>

      <td className="min-w-0 md:py-2.5 md:pr-4 md:align-middle">
        <p className="leading-snug font-medium">
          {item.isNew && (
            <>
              <span aria-hidden className="radar-dot mr-2 -translate-y-px align-middle" />
              <span className="sr-only">New: </span>
            </>
          )}
          <Link
            href={`/matches/${item.id}`}
            className="min-w-0 rounded-sm text-[0.95rem] hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            {item.isWatchlist && (
              <Star
                className="mr-1 inline size-3.5 -translate-y-px fill-score-possible text-score-possible"
                aria-label="Watchlist company"
              />
            )}
            {item.title}
          </Link>
        </p>
        <p className="mt-0.5 truncate text-sm text-muted-foreground">
          {item.company}
          {item.status === "rejected" && <span className="text-foreground"> · Rejected</span>}
          {item.missing.length > 0 && (
            <span className="max-lg:hidden">
              <span aria-hidden> · </span>
              <span className="font-medium text-score-possible-ink">Missing</span>{" "}
              {item.missing.slice(0, 2).join(", ")}
            </span>
          )}
          {item.has.length > 0 && (
            <span className="max-lg:hidden">
              <span aria-hidden> · </span>
              <span className="font-medium text-score-strong-ink">Has</span>{" "}
              {item.has.slice(0, 2).join(", ")}
            </span>
          )}
        </p>
        <p className="mt-0.5 flex min-w-0 gap-1 text-sm text-muted-foreground md:hidden">
          <span className="truncate">{item.where}</span>
          <span className="shrink-0">· {item.matched}</span>
        </p>
      </td>

      <td className="hidden text-sm md:table-cell md:py-2.5 md:pr-4 md:align-middle">
        {item.where}
      </td>
      <td className="hidden text-sm whitespace-nowrap text-muted-foreground md:table-cell md:py-2.5 md:pr-4 md:align-middle">
        {item.matched}
      </td>

      <td className="col-span-2 col-start-2 md:py-2.5 md:pr-4 md:align-middle">
        <div
          role="group"
          aria-label={`Status for ${item.title}`}
          className="inline-flex overflow-hidden rounded-md border border-input bg-card"
        >
          {ACTIONS.map(({ status: value, label, on }) => {
            const active = status === value;
            return (
              <button
                key={value}
                type="button"
                aria-pressed={active}
                disabled={pending}
                onClick={() => choose(value)}
                className={cn(
                  "h-8 border-l border-input px-2.5 text-xs font-medium whitespace-nowrap transition-colors first:border-l-0 focus-visible:z-10 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none focus-visible:ring-inset sm:px-3 sm:text-[0.8125rem]",
                  active ? on : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
              >
                {label}
              </button>
            );
          })}
        </div>
      </td>

      <td className="col-start-3 row-start-1 md:py-2.5 md:pr-5 md:text-right md:align-middle">
        {item.url && (
          <a
            href={item.url}
            target="_blank"
            rel="noopener"
            title={item.credit ?? undefined}
            className="inline-flex h-8 items-center gap-1 rounded-md px-1.5 text-sm font-medium text-primary hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            Apply
            <ExternalLink className="size-3.5" aria-hidden />
            <span className="sr-only">
              {" "}
              to {item.title} (opens in a new tab{item.credit ? `, ${item.credit}` : ""})
            </span>
          </a>
        )}
      </td>
    </tr>
  );
}
