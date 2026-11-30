---
version: 1
slug: "web-src-app-app-matches-page-tsx"
primary_target: "web/src/app/(app)/matches/page.tsx"
related_targets: []
---

# Matches (/matches)

Scope: the Matches list page in the web dashboard. Mode: Operate. Detail page (/matches/[id]) is out of scope.

Audience and job: the owner, on phone and laptop equally, triaging daily matches fast: see what is new since the last visit, decide Interested / Applied / Not relevant without opening each job, open the strong ones.

Constraints: keep the established JobRadar world (Instrument Sans, cool paper neutrals, radar teal, green/amber/grey score tiers, ScoreBadge signal glyph). URL-driven filters. Status changes are optimistic with a toast. "New" must agree across devices, so the last-visit cutoff lives in the database.

## Direction contract

THESIS: Matches is a triage table: every job is one scannable row whose status can be set in place; it refuses the feed of tall cards that has to be opened to act on.

OWN-WORLD: cool paper ground, white table sheet with hairline row rules, ink text, radar teal for "new" and the primary action, score tiers green/amber/grey in the signal glyph and numeral, Instrument Sans with tabular numerals, 6-8px radii, no card stacks.

STORY: the owner sees how many jobs arrived since the last visit and the best of them, filters to new or by region if needed, sets status inline, and opens or applies to the few worth it.

FIRST VIEWPORT: thin app bar; title row with open count; full-width teal new-since-last-visit band (count, best new match, Show new only toggle); one row of filter chips and a period select; the table with Fit, Role (company and top skill line), Where, Matched, Status segmented control, Apply. On phones each row becomes a two-line item with the segmented control below.

FORM: Triage table, my list position 7 of 7 (dense sortable work list), dealt lead. seed:c0b4a0729ce55ded. Signature move: the radar ping, a teal dot that pulses once on rows that are new since the last visit and in the band.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
