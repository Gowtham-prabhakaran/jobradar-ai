"use client";

import { useOptimistic, useState, useTransition } from "react";
import { toast } from "sonner";

import type { CompanyRow } from "@/lib/data/settings";
import { BOARD_HELP, BOARD_SOURCES, type BoardSource } from "@/lib/settings";
import { cn } from "@/lib/utils";

import { addBoardAction, toggleCompanyAction } from "./actions";

const SOURCE_LABEL: Record<string, string> = {
  greenhouse: "Greenhouse",
  lever: "Lever",
  ashby: "Ashby",
  workday: "Workday",
  aggregator_only: "Aggregators only",
};

const ORDER = ["greenhouse", "lever", "ashby", "workday", "aggregator_only"];

function CompanyToggle({ company }: { company: CompanyRow }) {
  const [active, setActive] = useOptimistic(company.active);
  const [pending, startTransition] = useTransition();
  return (
    <button
      type="button"
      role="switch"
      aria-checked={active}
      aria-label={`Fetch ${company.name}`}
      disabled={pending}
      onClick={() =>
        startTransition(async () => {
          setActive(!active);
          const result = await toggleCompanyAction(company.id, !active);
          if (!result.ok) toast.error(result.error);
        })
      }
      className={cn(
        "relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:outline-none disabled:opacity-60",
        active ? "bg-primary" : "bg-input",
      )}
    >
      <span
        aria-hidden
        className={cn(
          "inline-block size-4 rounded-full bg-card shadow-sm transition-transform",
          active ? "translate-x-[1.125rem]" : "translate-x-0.5",
        )}
      />
    </button>
  );
}

function AddBoardForm() {
  const [source, setSource] = useState<BoardSource>("greenhouse");
  const [token, setToken] = useState("");
  const [name, setName] = useState("");
  const [pending, startTransition] = useTransition();

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        startTransition(async () => {
          const result = await addBoardAction({ source, token, name: name || undefined });
          if (result.ok) {
            toast.success(result.message ?? "Board added.");
            setToken("");
            setName("");
          } else {
            toast.error(result.error);
          }
        });
      }}
      className="mt-5 rounded-lg border bg-card p-4"
    >
      <h3 className="font-medium">Add a company board</h3>
      <p className="mt-0.5 text-sm text-muted-foreground">
        Paste the careers page link or just its token, like {BOARD_HELP[source].example}. JobRadar
        checks the board exists before saving it.
      </p>
      <div className="mt-3 grid gap-2 sm:grid-cols-[9rem_1fr_12rem_auto]">
        <label className="sr-only" htmlFor="board-source">
          Board type
        </label>
        <select
          id="board-source"
          value={source}
          onChange={(e) => setSource(e.target.value as BoardSource)}
          disabled={pending}
          className="h-8 rounded-md border border-input bg-card px-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        >
          {BOARD_SOURCES.map((s) => (
            <option key={s} value={s}>
              {BOARD_HELP[s].label}
            </option>
          ))}
        </select>
        <label className="sr-only" htmlFor="board-token">
          Board link or token
        </label>
        <input
          id="board-token"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          disabled={pending}
          required
          maxLength={300}
          placeholder="Link or token"
          className="h-8 min-w-0 rounded-md border border-input bg-card px-2.5 text-sm placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        />
        <label className="sr-only" htmlFor="board-name">
          Company name (optional)
        </label>
        <input
          id="board-name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={pending}
          maxLength={80}
          placeholder="Name (optional)"
          className="h-8 min-w-0 rounded-md border border-input bg-card px-2.5 text-sm placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        />
        <button
          type="submit"
          disabled={pending || !token.trim()}
          className="inline-flex h-8 items-center justify-center rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:outline-none disabled:opacity-60"
        >
          {pending ? "Checking…" : "Add board"}
        </button>
      </div>
    </form>
  );
}

export function CompaniesPanel({ companies }: { companies: CompanyRow[] }) {
  const groups = ORDER.map((source) => ({
    source,
    rows: companies.filter((c) => c.source === source),
  })).filter((g) => g.rows.length > 0);
  const active = companies.filter((c) => c.active).length;

  return (
    <div>
      <p className="text-sm text-muted-foreground">
        {active} of {companies.length} boards fetched every day. Switching one off keeps its jobs;
        it just stops being checked.
      </p>
      {groups.map(({ source, rows }) => {
        const editable = source !== "workday" && source !== "aggregator_only";
        return (
          <section key={source} className="mt-5" aria-label={SOURCE_LABEL[source]}>
            <h3 className="mb-1.5 text-xs font-medium text-muted-foreground">
              {SOURCE_LABEL[source] ?? source}
              {!editable && " · edit in companies.yaml"}
            </h3>
            <ul className="divide-y rounded-lg border bg-card">
              {rows.map((company) => (
                <li key={company.id} className="flex items-center gap-3 px-4 py-2.5">
                  <div className="min-w-0 flex-1">
                    <p
                      className={cn(
                        "truncate text-sm font-medium",
                        !company.active && "text-muted-foreground",
                      )}
                    >
                      {company.name}
                    </p>
                    <p className="truncate text-xs text-muted-foreground">{company.boardToken}</p>
                  </div>
                  {editable ? (
                    <CompanyToggle company={company} />
                  ) : (
                    <span className="text-xs text-muted-foreground">
                      {company.active ? "On" : "Off"}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      <AddBoardForm />
    </div>
  );
}
