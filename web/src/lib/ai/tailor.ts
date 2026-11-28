import { z } from "zod";

export const TAILOR_PROMPT_VERSION = "tailor_resume.v1";

export const TailorRequest = z.object({ matchId: z.uuid() });

const Rephrase = z.object({ original: z.string(), suggested: z.string(), reason: z.string() });
export type Rephrase = z.infer<typeof Rephrase>;

export const TailorSuggestions = z.object({
  reorder_suggestions: z.array(z.string()),
  rephrase_suggestions: z.array(Rephrase),
  keywords_to_add_if_true: z.array(z.string()),
});
export type TailorSuggestions = z.infer<typeof TailorSuggestions>;

const squash = (s: string) => s.replace(/\s+/g, " ").trim().toLowerCase();

/** Drop rephrase suggestions whose "original" is not actually in the resume (hallucinated). */
export function keepGroundedRephrases(items: Rephrase[], resumeText: string): Rephrase[] {
  const resume = squash(resumeText);
  return items.filter((item) => item.original.trim() && resume.includes(squash(item.original)));
}

export function buildTailorPrompt(input: {
  resumeText: string;
  job: { title: string; company: string; description: string };
  requirements: unknown;
}): string {
  const { resumeText, job, requirements } = input;
  return [
    `Help me tailor my resume for "${job.title}" at ${job.company}.`,
    "",
    "Rules:",
    "- Only rephrase or reorder experience that is already in my resume.",
    "- Never add skills, tools, employers, titles, numbers or achievements that are not in it.",
    "- In rephrase_suggestions, `original` must be a line copied verbatim from my resume.",
    "- Each `suggested` line must stay truthful to its original and be at most 30 words.",
    "- reorder_suggestions: up to 4 short instructions about what to move higher or lower.",
    "- rephrase_suggestions: up to 5 bullets where wording can better match this job.",
    "- keywords_to_add_if_true: job keywords missing from my resume. I will add them only if it is true for me, so never imply I have them.",
    "",
    `Job requirements (JSON): ${JSON.stringify(requirements ?? {})}`,
    `Job description (excerpt): ${job.description.slice(0, 3000)}`,
    "",
    "My resume (personal details removed):",
    '"""',
    resumeText.slice(0, 8000),
    '"""',
  ].join("\n");
}
