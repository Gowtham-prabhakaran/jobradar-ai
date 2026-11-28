import type { MatchStatus } from "@/lib/matches/filters";

export const STATUS_LABEL: Record<MatchStatus, string> = {
  new: "New",
  interested: "Interested",
  applied: "Applied",
  rejected: "Rejected",
  not_relevant: "Not relevant",
};
