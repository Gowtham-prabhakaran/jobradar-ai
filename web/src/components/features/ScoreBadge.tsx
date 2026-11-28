import { type ScoreTier, scoreTier, signalBars } from "@/lib/matches/scoring";
import { cn } from "@/lib/utils";

const TIER_TEXT: Record<ScoreTier, string> = {
  strong: "text-score-strong",
  possible: "text-score-possible",
  weak: "text-score-weak",
};
const TIER_FILL: Record<ScoreTier, string> = {
  strong: "bg-score-strong",
  possible: "bg-score-possible",
  weak: "bg-score-weak",
};
const TIER_WORD: Record<ScoreTier, string> = {
  strong: "strong fit",
  possible: "possible fit",
  weak: "weak fit",
};

type Props = { llmScore: number | null; size?: "md" | "lg"; className?: string };

/** Fit score as a numeral plus a 4-bar signal-strength glyph (green >= 75, amber 60-74, grey). */
export function ScoreBadge({ llmScore, size = "md", className }: Props) {
  const tier = scoreTier(llmScore);
  const bars = signalBars(llmScore);
  const label =
    llmScore === null ? "Not scored yet" : `Fit score ${llmScore} of 100, ${TIER_WORD[tier]}`;
  const large = size === "lg";
  return (
    <div
      role="img"
      aria-label={label}
      title={label}
      className={cn("inline-flex items-end gap-2", className)}
    >
      <span aria-hidden className={cn("flex items-end gap-[3px]", large ? "h-7" : "h-5")}>
        {[1, 2, 3, 4].map((bar) => (
          <span
            key={bar}
            className={cn(
              "rounded-[1px]",
              large ? "w-[5px]" : "w-[3px]",
              bar <= bars ? TIER_FILL[tier] : "bg-border",
            )}
            style={{ height: `${bar * 25}%` }}
          />
        ))}
      </span>
      <span
        aria-hidden
        className={cn(
          "leading-none font-semibold tabular-nums",
          large ? "text-4xl tracking-tight" : "text-2xl",
          TIER_TEXT[tier],
        )}
      >
        {llmScore ?? "–"}
      </span>
    </div>
  );
}
