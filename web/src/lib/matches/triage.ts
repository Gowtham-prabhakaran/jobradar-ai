// Pure helpers for the Matches triage table: where a job is, and whether it is new to the owner.

// Keep in step with `allowed_locations` in companies.yaml (the places outside India).
const ABROAD = /\b(singapore|malaysia|kuala lumpur|dubai|abu dhabi|united arab emirates|uae)\b/i;

/** True when the location names one of the non-India places the pipeline accepts. */
export function isAbroad(location: string): boolean {
  return ABROAD.test(location);
}

/**
 * A match is new when it arrived after the owner's previous visit and has not been triaged.
 * `cutoff` is null when the visit could not be recorded; then nothing is marked new.
 */
export function isNewMatch(createdAt: string, status: string, cutoff: string | null): boolean {
  if (cutoff === null || status !== "new") return false;
  return Date.parse(createdAt) > Date.parse(cutoff);
}

const TRAILING_AREA = /\s*,\s*(india|karnataka|telangana|tamil nadu|maharashtra)$/i;
const CITY_ALIASES: Record<string, string> = {
  bangalore: "Bengaluru",
  bombay: "Mumbai",
  madras: "Chennai",
  gurgaon: "Gurugram",
};

const BROAD_REGION = /^(middle east|apac|asia|emea|europe|worldwide|anywhere|global)$/i;

/** Short "where" label for the table: the first specific place, without state or country. */
export function shortLocation(location: string, remote: boolean): string {
  const places = location
    .split(/[;|]/)
    .map((p) => p.trim())
    .filter(Boolean);
  let place = places.find((p) => !BROAD_REGION.test(p)) ?? places[0] ?? "";
  while (TRAILING_AREA.test(place)) place = place.replace(TRAILING_AREA, "").trim();
  place = place.replace(
    /\b(bangalore|bombay|madras|gurgaon)\b/gi,
    (city) => CITY_ALIASES[city.toLowerCase()],
  );
  if (!place) return remote ? "Remote" : "Not listed";
  if (remote && !/remote/i.test(place)) return `${place} · Remote`;
  return place;
}
