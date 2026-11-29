"use server";

import { revalidatePath } from "next/cache";
import { z } from "zod";

import { markMatchesSeen, saveEvalLabel, setMatchStatus } from "@/lib/data/matches";
import { RateInput } from "@/lib/eval";
import { MATCH_STATUSES } from "@/lib/matches/filters";

const Input = z.object({
  id: z.uuid(),
  status: z.enum(MATCH_STATUSES),
});

export type UpdateStatusResult = { ok: true } | { ok: false; error: string };

export async function updateMatchStatus(id: string, status: string): Promise<UpdateStatusResult> {
  const parsed = Input.safeParse({ id, status });
  if (!parsed.success) return { ok: false, error: "That status change isn't valid." };
  try {
    await setMatchStatus(parsed.data.id, parsed.data.status);
  } catch {
    return { ok: false, error: "Couldn't save the status. Check the connection and try again." };
  }
  revalidatePath("/matches");
  revalidatePath(`/matches/${parsed.data.id}`);
  return { ok: true };
}

export async function rateMatch(matchId: string, score: number): Promise<UpdateStatusResult> {
  const parsed = RateInput.safeParse({ matchId, score });
  if (!parsed.success) return { ok: false, error: "Enter a whole number from 0 to 100." };
  try {
    await saveEvalLabel(parsed.data.matchId, parsed.data.score);
  } catch {
    return { ok: false, error: "Couldn't save the rating. Check the connection and try again." };
  }
  revalidatePath(`/matches/${parsed.data.matchId}`);
  return { ok: true };
}

export async function markAllSeen(): Promise<UpdateStatusResult> {
  try {
    await markMatchesSeen();
  } catch {
    return { ok: false, error: "Couldn't update. Check the connection and try again." };
  }
  revalidatePath("/matches");
  return { ok: true };
}
