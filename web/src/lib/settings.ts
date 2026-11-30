import { z } from "zod";

// Settings the owner edits in the dashboard. The pipeline reads the same values on its next run
// (search_settings table, profile.overrides, companies table; migration 0005).

export const SEARCH_FIELDS = [
  "search_queries",
  "locations",
  "allowed_locations",
  "remote_regions",
  "exclude_title_keywords",
  "aggregator_company_watchlist",
] as const;
export type SearchField = (typeof SEARCH_FIELDS)[number];
export type SearchSettings = Record<SearchField, string[]>;

export const FIELD_COPY: Record<
  SearchField,
  { label: string; help: string; placeholder: string; noun: string }
> = {
  search_queries: {
    label: "Search queries",
    help: "Keyword searches on Workday, Adzuna and Jooble. Company boards are read in full, so these only widen what aggregators return.",
    placeholder: "e.g. GenAI engineer",
    noun: "query",
  },
  locations: {
    label: "Search locations",
    help: "Every query runs in every one of these places.",
    placeholder: "e.g. Pune",
    noun: "location",
  },
  allowed_locations: {
    label: "Places you'd work",
    help: "A job passes when its location names one of these, as a whole word.",
    placeholder: "e.g. Singapore",
    noun: "place",
  },
  remote_regions: {
    label: "Remote regions open to you",
    help: "A remote job passes when it is open anywhere, or names one of these regions.",
    placeholder: "e.g. APAC",
    noun: "region",
  },
  exclude_title_keywords: {
    label: "Skip titles containing",
    help: "Whole words, any case. A job whose title contains one is dropped before ranking.",
    placeholder: "e.g. principal",
    noun: "word",
  },
  aggregator_company_watchlist: {
    label: "Watchlist companies",
    help: "Aggregator jobs from these companies get a star in Matches and Telegram.",
    placeholder: "e.g. Zoho",
    noun: "company",
  },
};

const MAX_ITEMS = 60;
const MAX_ITEM = 80;

/** Trim, drop blanks, drop case-insensitive duplicates (first spelling wins). */
export function cleanList(values: readonly string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const raw of values) {
    const value = raw.replace(/\s+/g, " ").trim();
    const key = value.toLowerCase();
    if (!value || seen.has(key)) continue;
    seen.add(key);
    out.push(value);
  }
  return out;
}

export const ListInput = z
  .array(z.string().max(MAX_ITEM, `Keep each entry under ${MAX_ITEM} characters.`))
  .max(MAX_ITEMS, `Keep it to ${MAX_ITEMS} entries or fewer.`)
  .transform(cleanList);

export const SearchListUpdate = z.object({ field: z.enum(SEARCH_FIELDS), values: ListInput });

// --- profile corrections -----------------------------------------------------------------------

export type ProfileOverrides = {
  add_skills: string[];
  remove_skills: string[];
  target_titles: string[] | null;
  years: Record<string, number>;
};

export const EMPTY_OVERRIDES: ProfileOverrides = {
  add_skills: [],
  remove_skills: [],
  target_titles: null,
  years: {},
};

export const OverridesInput = z.object({
  add_skills: ListInput,
  remove_skills: ListInput,
  target_titles: ListInput.nullable(),
  years: z
    .record(z.string().max(MAX_ITEM), z.number().min(0).max(50))
    .refine((r) => Object.keys(r).length <= MAX_ITEMS, "Too many entries."),
});

export type ParsedProfile = {
  skills: string[];
  years_by_skill: { skill: string; years: number }[];
  domains: string[];
  seniority: string;
  target_titles: string[];
  total_years: number;
  education: string[];
};

/** Read whatever is stored in profile.overrides; anything malformed counts as no edit. */
export function readOverrides(value: unknown): ProfileOverrides {
  const parsed = OverridesInput.safeParse({ ...EMPTY_OVERRIDES, ...(value as object) });
  return parsed.success ? parsed.data : EMPTY_OVERRIDES;
}

/** Same rules as the pipeline's apply_overrides (pipeline/src/jobradar/resume/profile.py). */
export function applyOverrides(parsed: ParsedProfile, edits: ProfileOverrides): ParsedProfile {
  const removed = new Set(edits.remove_skills.map((s) => s.toLowerCase()));
  const skills = parsed.skills.filter((s) => !removed.has(s.toLowerCase()));
  const seen = new Set(skills.map((s) => s.toLowerCase()));
  for (const skill of edits.add_skills) {
    const key = skill.toLowerCase();
    if (!seen.has(key) && !removed.has(key)) {
      skills.push(skill);
      seen.add(key);
    }
  }
  const years = new Map<string, number>();
  for (const { skill, years: y } of parsed.years_by_skill) {
    if (!removed.has(skill.toLowerCase())) years.set(skill, y);
  }
  for (const [skill, value] of Object.entries(edits.years)) {
    if (removed.has(skill.toLowerCase())) continue;
    const match = [...years.keys()].find((k) => k.toLowerCase() === skill.toLowerCase()) ?? skill;
    years.set(match, value);
  }
  return {
    ...parsed,
    skills,
    years_by_skill: [...years].map(([skill, y]) => ({ skill, years: y })),
    target_titles: edits.target_titles ?? parsed.target_titles,
  };
}

/** The corrections needed to turn `parsed` into the owner's edited skills, titles and years. */
export function diffOverrides(
  parsed: ParsedProfile,
  skills: string[],
  titles: string[],
  years: Record<string, number>,
): ProfileOverrides {
  const original = new Set(parsed.skills.map((s) => s.toLowerCase()));
  const kept = new Set(skills.map((s) => s.toLowerCase()));
  const parsedYears = new Map(parsed.years_by_skill.map((y) => [y.skill.toLowerCase(), y.years]));
  const changedYears: Record<string, number> = {};
  for (const [skill, value] of Object.entries(years)) {
    if (kept.has(skill.toLowerCase()) && parsedYears.get(skill.toLowerCase()) !== value) {
      changedYears[skill] = value;
    }
  }
  const sameTitles =
    titles.length === parsed.target_titles.length &&
    titles.every((t, i) => t === parsed.target_titles[i]);
  return {
    add_skills: skills.filter((s) => !original.has(s.toLowerCase())),
    remove_skills: parsed.skills.filter((s) => !kept.has(s.toLowerCase())),
    target_titles: sameTitles ? null : titles,
    years: changedYears,
  };
}

// --- company boards ----------------------------------------------------------------------------

export const BOARD_SOURCES = ["greenhouse", "lever", "ashby"] as const;
export type BoardSource = (typeof BOARD_SOURCES)[number];

export const BOARD_HELP: Record<BoardSource, { label: string; example: string }> = {
  greenhouse: { label: "Greenhouse", example: "boards.greenhouse.io/<token>" },
  lever: { label: "Lever", example: "jobs.lever.co/<token>" },
  ashby: { label: "Ashby", example: "jobs.ashbyhq.com/<token>" },
};

const BOARD_URL: Record<BoardSource, RegExp> = {
  greenhouse:
    /(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io\/(?:embed\/job_board\?for=)?([^/?#]+)/i,
  lever: /jobs\.(?:eu\.)?lever\.co\/([^/?#]+)/i,
  ashby: /jobs\.ashbyhq\.com\/([^/?#]+)/i,
};

/** Accept a bare token or a pasted board URL; return the token, or null if it isn't one. */
export function boardToken(source: BoardSource, input: string): string | null {
  const text = input.trim();
  const fromUrl = text.match(BOARD_URL[source])?.[1];
  const token = decodeURIComponent(fromUrl ?? text);
  return /^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/.test(token) ? token : null;
}

export const AddBoardInput = z.object({
  source: z.enum(BOARD_SOURCES),
  token: z.string().min(1).max(300),
  name: z.string().trim().max(80).optional(),
});
