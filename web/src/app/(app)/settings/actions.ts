"use server";

import { revalidatePath } from "next/cache";
import { z } from "zod";

import { checkBoard } from "@/lib/boards";
import {
  addCompany,
  getProfileView,
  saveOverrides,
  saveSearchList,
  setCompanyActive,
} from "@/lib/data/settings";
import {
  AddBoardInput,
  ListInput,
  SearchListUpdate,
  boardToken,
  diffOverrides,
} from "@/lib/settings";

export type ActionResult = { ok: true; message?: string } | { ok: false; error: string };

function failed(error: unknown, fallback: string): ActionResult {
  console.error(fallback, error instanceof Error ? error.message : error);
  return { ok: false, error: fallback };
}

export async function saveSearchListAction(field: string, values: string[]): Promise<ActionResult> {
  const parsed = SearchListUpdate.safeParse({ field, values });
  if (!parsed.success) {
    return { ok: false, error: parsed.error.issues[0]?.message ?? "Those values aren't valid." };
  }
  try {
    await saveSearchList(parsed.data.field, parsed.data.values);
  } catch (error) {
    return failed(error, "Couldn't save. Check the connection and try again.");
  }
  revalidatePath("/settings");
  return { ok: true };
}

const ProfileInput = z.object({
  skills: ListInput,
  titles: ListInput,
  years: z.record(z.string().max(80), z.number().min(0).max(50)),
});

export async function saveProfileAction(input: {
  skills: string[];
  titles: string[];
  years: Record<string, number>;
}): Promise<ActionResult> {
  const parsed = ProfileInput.safeParse(input);
  if (!parsed.success) {
    return { ok: false, error: parsed.error.issues[0]?.message ?? "Those values aren't valid." };
  }
  if (parsed.data.skills.length === 0) return { ok: false, error: "Keep at least one skill." };
  if (parsed.data.titles.length === 0) return { ok: false, error: "Keep at least one title." };
  try {
    const profile = await getProfileView();
    if (!profile) return { ok: false, error: "No profile yet: upload your resume first." };
    const { skills, titles, years } = parsed.data;
    await saveOverrides(diffOverrides(profile.parsed, skills, titles, years));
  } catch (error) {
    return failed(error, "Couldn't save your profile. Try again.");
  }
  revalidatePath("/settings");
  return { ok: true };
}

export async function toggleCompanyAction(id: string, active: boolean): Promise<ActionResult> {
  if (!z.uuid().safeParse(id).success) return { ok: false, error: "Unknown company." };
  try {
    await setCompanyActive(id, active);
  } catch (error) {
    return failed(error, "Couldn't update the company. Try again.");
  }
  revalidatePath("/settings");
  return { ok: true };
}

export async function addBoardAction(input: {
  source: string;
  token: string;
  name?: string;
}): Promise<ActionResult> {
  const parsed = AddBoardInput.safeParse(input);
  if (!parsed.success)
    return { ok: false, error: "Pick a board type and paste its link or token." };
  const { source } = parsed.data;
  const token = boardToken(source, parsed.data.token);
  if (!token) return { ok: false, error: "That isn't a board link or token we can read." };

  const check = await checkBoard(source, token);
  if (!check.ok) return check;
  const name =
    parsed.data.name || token.replace(/[-_.]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  try {
    await addCompany(source, token, name);
  } catch (error) {
    return failed(error, "Couldn't save the board. Try again.");
  }
  revalidatePath("/settings");
  return {
    ok: true,
    message: `Added ${name}: ${check.jobs} open ${check.jobs === 1 ? "job" : "jobs"} right now.`,
  };
}
