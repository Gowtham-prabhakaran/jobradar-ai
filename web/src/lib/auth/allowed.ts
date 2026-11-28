/** Only the owner may use the dashboard (PLAN.md Phase 5). No configured email = nobody. */
export function isAllowedEmail(
  email: string | null | undefined,
  allowed: string | null | undefined,
): boolean {
  const want = allowed?.trim().toLowerCase();
  return Boolean(want) && email?.trim().toLowerCase() === want;
}

/** Post-login redirect target: same-site paths only (no open redirects). */
export function safeNextPath(next: string | null | undefined): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\")) {
    return "/matches";
  }
  return next;
}
