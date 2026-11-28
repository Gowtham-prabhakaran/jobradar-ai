import { z } from "zod";

// Prompts are versioned like the pipeline's (`<name>.v<N>`); bump the version when the text
// changes. The draft is only ever shown for the owner to copy — the app never sends it.
export const OUTREACH_PROMPT_VERSION = "outreach.v1";

export const CONTACT_RELATIONS = ["alumni", "ex-colleague", "same-role", "other"] as const;
export const CHANNELS = ["linkedin", "email"] as const;

export const OutreachRequest = z.object({
  matchId: z.uuid(),
  contactName: z.string().trim().min(1).max(100),
  contactRelation: z.enum(CONTACT_RELATIONS),
  channel: z.enum(CHANNELS),
  note: z.string().trim().max(500).optional(),
});
export type OutreachRequest = z.infer<typeof OutreachRequest>;

export const OutreachDraft = z.object({ draft: z.string().min(1) });

const RELATION_TEXT: Record<OutreachRequest["contactRelation"], string> = {
  alumni: "a fellow alumnus/alumna of my college",
  "ex-colleague": "a former colleague",
  "same-role": "someone working in a similar role",
  other: "a professional contact",
};

const WORD_LIMIT: Record<OutreachRequest["channel"], number> = { linkedin: 120, email: 180 };

export function buildOutreachPrompt(input: {
  request: OutreachRequest;
  job: { title: string; company: string; url: string; location: string };
  matchedSkills: string[];
  profileSummary: string;
}): string {
  const { request, job, matchedSkills, profileSummary } = input;
  const limit = WORD_LIMIT[request.channel];
  const channel = request.channel === "linkedin" ? "LinkedIn message" : "email";
  return [
    `Write a short, polite ${channel} asking ${request.contactName} for a referral.`,
    "",
    `Relationship: ${request.contactName} is ${RELATION_TEXT[request.contactRelation]} (${request.contactRelation}).`,
    request.note ? `Extra context from me: ${request.note}` : "",
    `Role: ${job.title} at ${job.company} (${job.location}). Job link: ${job.url}`,
    `About me: ${profileSummary}`,
    `Skills of mine this role needs: ${matchedSkills.join(", ") || "none listed"}`,
    "",
    "Rules:",
    `- Keep it under ${limit} words${request.channel === "email" ? ", including a one-line subject" : ""}.`,
    "- Mention the specific role and include the job link.",
    "- Mention our shared connection naturally, once.",
    "- Mention exactly two of my relevant skills, as plain facts.",
    "- Never exaggerate or invent experience, titles, numbers or achievements.",
    "- No attachments; do not mention attaching a resume.",
    "- Friendly and respectful; make it easy to say no.",
    "- Sign off with [Your name] (I'll fill it in).",
    "",
    'Return JSON: {"draft": "<the message text>"}',
  ]
    .filter((line) => line !== "")
    .join("\n");
}
