"use client";

import { useState, useTransition } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EVAL_TARGET, parseScoreInput } from "@/lib/eval";

import { rateMatch } from "../actions";

type Props = { matchId: string; humanScore: number | null; rated: number };

/** The owner's own 0–100 rating of this job, used only to measure ranking quality. */
export function RateJob({ matchId, humanScore, rated }: Props) {
  const [value, setValue] = useState(humanScore === null ? "" : String(humanScore));
  const [saved, setSaved] = useState(humanScore);
  const [pending, startTransition] = useTransition();
  const score = parseScoreInput(value);
  const invalid = value.trim() !== "" && score === null;

  function save(event: React.FormEvent) {
    event.preventDefault();
    if (score === null) return;
    startTransition(async () => {
      const result = await rateMatch(matchId, score);
      if (result.ok) {
        setSaved(score);
        toast.success(`Rated ${score}`);
      } else {
        toast.error(result.error);
      }
    });
  }

  const total = rated + (saved !== null && humanScore === null ? 1 : 0);

  return (
    <form onSubmit={save} className="flex flex-col gap-2">
      <label htmlFor="human-score" className="text-sm font-medium">
        Rate this job (0–100)
      </label>
      <div className="flex max-w-xs gap-2">
        <Input
          id="human-score"
          inputMode="numeric"
          autoComplete="off"
          placeholder="e.g. 70"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          aria-invalid={invalid}
          aria-describedby="human-score-help"
          className="w-24 tabular-nums"
        />
        <Button
          type="submit"
          variant="outline"
          disabled={pending || score === null || score === saved}
        >
          {saved === null ? "Save rating" : "Update"}
        </Button>
      </div>
      <p id="human-score-help" className="text-sm text-muted-foreground">
        {invalid
          ? "Use a whole number from 0 to 100."
          : `How well this job really fits you, judged by you. Used only to check the ranking: ${Math.min(total, EVAL_TARGET)} of ${EVAL_TARGET} jobs rated.`}
      </p>
    </form>
  );
}
