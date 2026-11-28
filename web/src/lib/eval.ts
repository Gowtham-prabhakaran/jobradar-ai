import { z } from "zod";

// Phase 6 ranking evaluation: the owner rates jobs 0–100 (eval_labels.human_score) and
// pipeline/scripts/run_eval.py compares those ratings with the pipeline's scores.

/** Labels needed before run_eval.py reports metrics (PLAN.md, Phase 6). */
export const EVAL_TARGET = 50;

export const HumanScore = z.number().int().min(0).max(100);

export const RateInput = z.object({ matchId: z.uuid(), score: HumanScore });

/** Parse what was typed in the rating box: a whole number 0–100, or null if it isn't one. */
export function parseScoreInput(text: string): number | null {
  const trimmed = text.trim();
  if (!/^\d{1,3}$/.test(trimmed)) return null;
  const parsed = HumanScore.safeParse(Number(trimmed));
  return parsed.success ? parsed.data : null;
}
