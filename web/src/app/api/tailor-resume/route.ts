import { NextResponse } from "next/server";

import { GeminiUnavailableError, generateJson } from "@/lib/ai/gemini";
import {
  TailorRequest,
  TailorSuggestions,
  buildTailorPrompt,
  keepGroundedRephrases,
} from "@/lib/ai/tailor";
import { isOwnerRequest } from "@/lib/auth/owner";
import { getAiContext } from "@/lib/data/matches";

export const runtime = "nodejs";
// DECISION: Gemini calls can take up to 60 s (SDK timeout); give the function room on Vercel.
export const maxDuration = 75;

/** Suggestions to tailor the resume to one match. Only rephrases what's already there. */
export async function POST(request: Request) {
  if (!(await isOwnerRequest())) {
    return NextResponse.json({ error: "Sign in to continue." }, { status: 401 });
  }
  const parsed = TailorRequest.safeParse(await request.json().catch(() => null));
  if (!parsed.success) return NextResponse.json({ error: "Unknown match." }, { status: 400 });

  const context = await getAiContext(parsed.data.matchId);
  if (!context) return NextResponse.json({ error: "That match doesn't exist." }, { status: 404 });
  if (!context.resumeText) {
    return NextResponse.json(
      {
        error:
          "Your resume text isn't stored yet. Run scripts/upload_resume.py once (no Gemini call needed).",
      },
      { status: 409 },
    );
  }

  const prompt = buildTailorPrompt({
    resumeText: context.resumeText,
    job: {
      title: context.match.job.title,
      company: context.match.job.company,
      description: context.match.job.description,
    },
    requirements: context.requirements,
  });
  try {
    const suggestions = await generateJson(prompt, TailorSuggestions, 0.3);
    return NextResponse.json({
      ...suggestions,
      rephrase_suggestions: keepGroundedRephrases(
        suggestions.rephrase_suggestions,
        context.resumeText,
      ),
    });
  } catch (error) {
    const message =
      error instanceof GeminiUnavailableError ? error.message : "Couldn't create suggestions.";
    return NextResponse.json({ error: message }, { status: 502 });
  }
}
