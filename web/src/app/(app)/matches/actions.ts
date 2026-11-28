"use server";

import { revalidatePath } from "next/cache";
import { z } from "zod";

import { setMatchStatus } from "@/lib/data/matches";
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
