import type { Metadata } from "next";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { listRuns, type RunRow } from "@/lib/data/matches";
import { cn } from "@/lib/utils";

export const metadata: Metadata = { title: "Runs" };
export const dynamic = "force-dynamic";

const dateFormat = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
  timeZone: "Asia/Kolkata",
});

function duration(run: RunRow): string {
  if (!run.finished_at) return "–";
  const seconds = Math.round(
    (new Date(run.finished_at).getTime() - new Date(run.started_at).getTime()) / 1000,
  );
  return seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
}

const STATUS_STYLE: Record<string, string> = {
  success: "text-score-strong",
  failed: "text-destructive",
  running: "text-score-possible",
};

export default async function RunsPage() {
  const runs = await listRuns(30);
  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-5 flex items-baseline justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">Runs</h1>
        <p className="text-sm text-muted-foreground">Last {runs.length}, times in IST</p>
      </div>
      {runs.length === 0 ? (
        <p className="rounded-lg border border-dashed px-5 py-10 text-center text-sm text-muted-foreground">
          No pipeline runs yet. The first one runs at 8 AM IST.
        </p>
      ) : (
        <div className="-mx-4 overflow-x-auto px-4">
          <Table className="min-w-[36rem]">
            <TableHeader>
              <TableRow>
                <TableHead>Started</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Fetched</TableHead>
                <TableHead className="text-right">New</TableHead>
                <TableHead className="text-right">Re-ranked</TableHead>
                <TableHead className="text-right">Gemini calls</TableHead>
                <TableHead className="text-right">Took</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {runs.map((run) => (
                <TableRow key={run.id}>
                  <TableCell className="whitespace-nowrap">
                    {dateFormat.format(new Date(run.started_at))}
                  </TableCell>
                  <TableCell>
                    <span
                      className={cn("font-medium capitalize", STATUS_STYLE[run.status])}
                      title={run.error ?? undefined}
                    >
                      {run.status}
                    </span>
                    {run.error && (
                      <span className="block max-w-[14rem] truncate text-xs text-muted-foreground">
                        {run.error}
                      </span>
                    )}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {run.jobs_fetched.toLocaleString("en-IN")}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">{run.jobs_new}</TableCell>
                  <TableCell className="text-right tabular-nums">{run.jobs_reranked}</TableCell>
                  <TableCell className="text-right tabular-nums">{run.gemini_calls}</TableCell>
                  <TableCell className="text-right whitespace-nowrap tabular-nums">
                    {duration(run)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
