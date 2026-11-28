const relative = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

/** "just now", "3 hours ago", "yesterday", "7 days ago"; null for a missing date. */
export function formatAgo(iso: string | null, now: Date = new Date()): string | null {
  if (!iso) return null;
  const seconds = (new Date(iso).getTime() - now.getTime()) / 1000;
  const abs = Math.abs(seconds);
  if (abs < 60) return "just now";
  if (abs < 3600) return relative.format(Math.round(seconds / 60), "minute");
  if (abs < 86400) return relative.format(Math.round(seconds / 3600), "hour");
  if (abs < 86400 * 60) return relative.format(Math.round(seconds / 86400), "day");
  return relative.format(Math.round(seconds / (86400 * 30)), "month");
}

// Remotive and Remote OK API terms require crediting them next to the job link.
const CREDITS: Record<string, string> = { remotive: "Remotive", remoteok: "Remote OK" };

export function sourceCredit(source: string): string | null {
  return source in CREDITS ? `via ${CREDITS[source]}` : null;
}
