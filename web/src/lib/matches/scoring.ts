// Mirrors pipeline/src/jobradar/scoring.py — keep the two in sync.

export type ScoreTier = "strong" | "possible" | "weak";

const LLM_WEIGHT = 0.7;
const VECTOR_WEIGHT = 30;

/** 0.7 * llm_score + 30 * vector_score; without an LLM score only the vector part counts. */
export function finalScore(llmScore: number | null, vectorScore: number): number {
  return LLM_WEIGHT * (llmScore ?? 0) + VECTOR_WEIGHT * vectorScore;
}

/** PLAN.md badge colours: green >= 75, amber 60-74, grey < 60 (or not yet scored). */
export function scoreTier(llmScore: number | null): ScoreTier {
  if (llmScore === null) return "weak";
  if (llmScore >= 75) return "strong";
  if (llmScore >= 60) return "possible";
  return "weak";
}

/** Signal-strength bars (0-4) for the score glyph: 4 = strong, 3 = possible, 1-2 = weak. */
export function signalBars(llmScore: number | null): number {
  if (llmScore === null) return 0;
  if (llmScore >= 75) return 4;
  if (llmScore >= 60) return 3;
  return llmScore >= 30 ? 2 : 1;
}
