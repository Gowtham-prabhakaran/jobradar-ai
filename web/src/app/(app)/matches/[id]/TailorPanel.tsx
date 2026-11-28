"use client";

import { FileText } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import type { TailorSuggestions } from "@/lib/ai/tailor";

/** Resume suggestions for this job: reorder, rephrase existing lines, keywords (only if true). */
export function TailorPanel({ matchId }: { matchId: string }) {
  const [result, setResult] = useState<TailorSuggestions | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run() {
    setPending(true);
    setError(null);
    try {
      const response = await fetch("/api/tailor-resume", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ matchId }),
      });
      const body = await response.json();
      if (!response.ok) setError(body.error ?? "Couldn't create suggestions.");
      else setResult(body);
    } catch {
      setError("Couldn't reach the server. Check your connection.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div>
      <Button variant="outline" onClick={run} disabled={pending} className="gap-1.5">
        <FileText className="size-4" aria-hidden />
        {pending ? "Reading your resume…" : result ? "Suggest again" : "Tailor my resume"}
      </Button>
      {error && (
        <p role="alert" className="mt-2 text-sm text-destructive">
          {error}
        </p>
      )}
      {result && (
        <div className="mt-5 space-y-6" aria-live="polite">
          {result.rephrase_suggestions.length > 0 && (
            <section>
              <h3 className="font-medium">Reword for this job</h3>
              <ul className="mt-2 space-y-4">
                {result.rephrase_suggestions.map((item) => (
                  <li key={item.original} className="text-sm">
                    <p className="text-muted-foreground line-through decoration-muted-foreground/50">
                      {item.original}
                    </p>
                    <p className="mt-1">{item.suggested}</p>
                    <p className="mt-1 text-xs text-muted-foreground">{item.reason}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {result.reorder_suggestions.length > 0 && (
            <section>
              <h3 className="font-medium">Reorder</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                {result.reorder_suggestions.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </section>
          )}
          {result.keywords_to_add_if_true.length > 0 && (
            <section>
              <h3 className="font-medium">Keywords to add, only if they&apos;re true for you</h3>
              <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Keywords">
                {result.keywords_to_add_if_true.map((k) => (
                  <li
                    key={k}
                    className="rounded-full border border-dashed border-input px-2.5 py-0.5 text-xs text-muted-foreground"
                  >
                    {k}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {result.rephrase_suggestions.length === 0 &&
            result.reorder_suggestions.length === 0 &&
            result.keywords_to_add_if_true.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No changes suggested: your resume already lines up with this job.
              </p>
            )}
        </div>
      )}
    </div>
  );
}
