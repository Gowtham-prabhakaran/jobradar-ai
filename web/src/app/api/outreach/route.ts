import { NextResponse } from "next/server";

import { GeminiUnavailableError, generateJson } from "@/lib/ai/gemini";
import { OutreachDraft, OutreachRequest, buildOutreachPrompt } from "@/lib/ai/outreach";
import { isOwnerRequest } from "@/lib/auth/owner";
import { getAiContext, saveOutreachDraft } from "@/lib/data/matches";

export const runtime = "nodejs";
// DECISION: Gemini calls can take up to 60 s (SDK timeout); give the function room on Vercel.
export const maxDuration = 75;

/** Draft a referral request for a match. Draft only: the app never sends messages. */
export async function POST(request: Request) {
  if (!(await isOwnerRequest())) {
    return NextResponse.json({ error: "Sign in to continue." }, { status: 401 });
  }
  const parsed = OutreachRequest.safeParse(await request.json().catch(() => null));
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Check the contact details and try again." },
      { status: 400 },
    );
  }
  const context = await getAiContext(parsed.data.matchId);
  if (!context) return NextResponse.json({ error: "That match doesn't exist." }, { status: 404 });

  const { match } = context;
  const prompt = buildOutreachPrompt({
    request: parsed.data,
    job: {
      title: match.job.title,
      company: match.job.company,
      url: match.job.url,
      location: match.job.location,
    },
    matchedSkills: match.reasons.matchedSkills.slice(0, 4),
    profileSummary: context.profileSummary,
  });
  try {
    const { draft } = await generateJson(prompt, OutreachDraft, 0.5);
    await saveOutreachDraft({
      match_id: match.id,
      contact_name: parsed.data.contactName,
      contact_relation: parsed.data.contactRelation,
      channel: parsed.data.channel,
      draft,
    });
    return NextResponse.json({ draft });
  } catch (error) {
    const message =
      error instanceof GeminiUnavailableError ? error.message : "Couldn't create the draft.";
    return NextResponse.json({ error: message }, { status: 502 });
  }
}
