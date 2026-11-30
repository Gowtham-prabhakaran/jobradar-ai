// Server-only data access for the Settings page, through the owner's session (RLS: migration 0005).
import {
  type BoardSource,
  EMPTY_OVERRIDES,
  type ParsedProfile,
  type ProfileOverrides,
  SEARCH_FIELDS,
  type SearchField,
  type SearchSettings,
  readOverrides,
} from "@/lib/settings";
import { createClient } from "@/lib/supabase/server";
import type { Json } from "@/types/db";

export async function getSearchSettings(): Promise<SearchSettings | null> {
  const { data, error } = await (
    await createClient()
  )
    .from("search_settings")
    .select("*")
    .limit(1)
    .maybeSingle();
  if (error) throw new Error(`Could not load settings: ${error.message}`);
  if (!data) return null;
  return Object.fromEntries(SEARCH_FIELDS.map((f) => [f, data[f] ?? []])) as SearchSettings;
}

export async function saveSearchList(field: SearchField, values: string[]): Promise<void> {
  const patch: Partial<SearchSettings> & { updated_at: string } = {
    updated_at: new Date().toISOString(),
  };
  patch[field] = values;
  const { data, error } = await (
    await createClient()
  )
    .from("search_settings")
    .update(patch)
    .eq("singleton", true)
    .select("id");
  if (error) throw new Error(`Could not save: ${error.message}`);
  if (!data?.length) throw new Error("No settings row yet: run scripts/seed_companies.py once.");
}

export type ProfileView = {
  parsed: ParsedProfile;
  overrides: ProfileOverrides;
  resumeText: string | null;
  /** True when edits are saved but the pipeline has not re-embedded the profile yet. */
  pending: boolean;
  updatedAt: string;
};

export async function getProfileView(): Promise<ProfileView | null> {
  const { data, error } = await (
    await createClient()
  )
    .from("profile")
    .select("parsed, overrides, resume_text, overrides_updated_at, embedded_at, updated_at")
    .limit(1)
    .maybeSingle();
  if (error) throw new Error(`Could not load profile: ${error.message}`);
  if (!data) return null;
  const edited = data.overrides_updated_at ? Date.parse(data.overrides_updated_at) : 0;
  const embedded = data.embedded_at ? Date.parse(data.embedded_at) : 0;
  return {
    parsed: data.parsed as unknown as ParsedProfile,
    overrides: data.overrides ? readOverrides(data.overrides) : EMPTY_OVERRIDES,
    resumeText: data.resume_text,
    pending: edited > embedded,
    updatedAt: data.updated_at,
  };
}

export async function saveOverrides(overrides: ProfileOverrides): Promise<void> {
  const { data, error } = await (
    await createClient()
  )
    .from("profile")
    .update({
      overrides: overrides as unknown as Json,
      overrides_updated_at: new Date().toISOString(),
    })
    .eq("singleton", true)
    .select("id");
  if (error) throw new Error(`Could not save your profile: ${error.message}`);
  if (!data?.length) throw new Error("No profile yet: run scripts/upload_resume.py first.");
}

export type CompanyRow = {
  id: string;
  name: string;
  source: string;
  boardToken: string;
  active: boolean;
};

export async function listCompanies(): Promise<CompanyRow[]> {
  const { data, error } = await (
    await createClient()
  )
    .from("companies")
    .select("id, name, source, board_token, active")
    .order("name");
  if (error) throw new Error(`Could not load companies: ${error.message}`);
  return data.map((c) => ({
    id: c.id,
    name: c.name,
    source: c.source,
    boardToken: c.board_token,
    active: c.active,
  }));
}

export async function setCompanyActive(id: string, active: boolean): Promise<void> {
  const { error } = await (await createClient()).from("companies").update({ active }).eq("id", id);
  if (error) throw new Error(`Could not update the company: ${error.message}`);
}

/** Insert a board, or switch an existing one (same source and token) back on. */
export async function addCompany(source: BoardSource, token: string, name: string): Promise<void> {
  const supabase = await createClient();
  const { data: existing } = await supabase
    .from("companies")
    .select("id")
    .eq("source", source)
    .eq("board_token", token)
    .maybeSingle();
  const { error } = existing
    ? await supabase.from("companies").update({ active: true, name }).eq("id", existing.id)
    : await supabase.from("companies").insert({ source, board_token: token, name, active: true });
  if (error) throw new Error(`Could not add the board: ${error.message}`);
}
