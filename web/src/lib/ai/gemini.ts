import { GoogleGenAI } from "@google/genai";
import { z } from "zod";

// Server-only. Uses the same key and ranker model as the pipeline (GEMINI_SMART_MODEL) and shares
// its free-tier quota; calls here are owner-triggered, one at a time.

export class GeminiUnavailableError extends Error {}

let client: GoogleGenAI | null = null;

function getClient(): GoogleGenAI {
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey || !process.env.GEMINI_SMART_MODEL) {
    throw new GeminiUnavailableError("Set GEMINI_API_KEY and GEMINI_SMART_MODEL.");
  }
  client ??= new GoogleGenAI({ apiKey, httpOptions: { timeout: 60_000 } });
  return client;
}

/** One structured call: JSON constrained by `schema`, validated before it is returned. */
export async function generateJson<T>(
  prompt: string,
  schema: z.ZodType<T>,
  temperature = 0.4,
): Promise<T> {
  let text: string | undefined;
  try {
    const response = await getClient().models.generateContent({
      model: process.env.GEMINI_SMART_MODEL!,
      contents: prompt,
      config: {
        responseMimeType: "application/json",
        responseJsonSchema: z.toJSONSchema(schema),
        temperature,
      },
    });
    text = response.text;
  } catch (error) {
    const status = (error as { status?: number }).status;
    // Server log only; the SDK's messages don't include the API key.
    console.error("Gemini call failed:", status ?? "", (error as Error).message?.slice(0, 300));
    throw new GeminiUnavailableError(
      status === 429
        ? "Gemini's free-tier limit is used up for now. Try again later."
        : "Gemini didn't respond. Try again in a minute.",
    );
  }
  const unexpected = new GeminiUnavailableError("Gemini returned an unexpected answer. Try again.");
  let raw: unknown;
  try {
    raw = JSON.parse(text ?? "");
  } catch {
    throw unexpected;
  }
  const parsed = schema.safeParse(raw);
  if (!parsed.success) throw unexpected;
  return parsed.data;
}
