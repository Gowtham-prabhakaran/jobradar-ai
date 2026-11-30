---
name: JobRadar
description: A personal radar for daily job matches, ranked against one resume, triaged in place.
colors:
  paper: "#f6f7f9"
  ink: "#16191d"
  sheet: "#ffffff"
  radar-teal: "#0f6b6b"
  teal-mist: "#f2fbfa"
  fog: "#eceff3"
  slate: "#5f6773"
  teal-wash: "#e3f0ef"
  deep-teal: "#0c4d4d"
  rust: "#c2410c"
  hairline: "#e2e5ea"
  control-stroke: "#d3d8df"
  score-strong: "#1e8a4e"
  score-possible: "#a86d12"
  score-weak: "#8b929c"
  score-strong-ink: "#18723f"
  score-possible-ink: "#8a5a0e"
  band: "#0f6b6b"
  band-foreground: "#f2fbfa"
  paper-dark: "#101316"
  ink-dark: "#e7eaee"
  sheet-dark: "#171b20"
  radar-teal-dark: "#4fb7b0"
  teal-night: "#062221"
  fog-dark: "#20262d"
  slate-dark: "#9aa2ad"
  teal-wash-dark: "#14302f"
  deep-teal-dark: "#bfe6e2"
  rust-dark: "#f97316"
  hairline-dark: "#262d35"
  control-stroke-dark: "#303842"
  score-strong-dark: "#43c27a"
  score-possible-dark: "#e2a54a"
  score-weak-dark: "#7f8791"
  band-dark: "#164e4b"
  band-foreground-dark: "#e6f6f4"
typography:
  score-display:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "2.25rem"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.025em"
    fontFeature: "\"tnum\" 1"
  score-inline:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1
    fontFeature: "\"tnum\" 1"
  headline:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.556
  row-title:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.95rem"
    fontWeight: 500
    lineHeight: 1.375
  body:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.625
  body-sm:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.43
    fontFeature: "\"tnum\" 1"
  label:
    fontFamily: "Instrument Sans, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.33
rounded:
  hair: "1px"
  sm: "4.8px"
  md: "6.4px"
  lg: "8px"
  xl: "11.2px"
  full: "9999px"
spacing:
  hairline-gap: "6px"
  control: "32px"
  stack: "16px"
  row-y-phone: "14px"
  row-y-table: "10px"
  gutter-phone: "16px"
  gutter-wide: "24px"
  section: "32px"
  app-bar: "56px"
components:
  button-primary:
    backgroundColor: "{colors.radar-teal}"
    textColor: "{colors.teal-mist}"
    rounded: "{rounded.lg}"
    height: "32px"
    padding: "0 10px"
    typography: "{typography.body-sm}"
  button-ghost:
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    height: "32px"
    padding: "0 10px"
  filter-chip:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    rounded: "{rounded.full}"
    height: "32px"
    padding: "0 12px"
    typography: "{typography.body-sm}"
  filter-chip-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.full}"
    height: "32px"
    padding: "0 12px"
  status-segment:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.slate}"
    rounded: "{rounded.md}"
    height: "32px"
    padding: "0 12px"
    typography: "{typography.label}"
  status-segment-interested:
    backgroundColor: "{colors.teal-wash}"
    textColor: "{colors.deep-teal}"
  status-segment-applied:
    backgroundColor: "{colors.radar-teal}"
    textColor: "{colors.teal-mist}"
  status-segment-not-relevant:
    backgroundColor: "{colors.fog}"
    textColor: "{colors.ink}"
  new-since-band:
    backgroundColor: "{colors.band}"
    textColor: "{colors.band-foreground}"
    rounded: "{rounded.lg}"
    padding: "14px 20px"
  band-toggle:
    backgroundColor: "{colors.band-foreground}"
    textColor: "{colors.band}"
    rounded: "{rounded.md}"
    height: "32px"
    padding: "0 12px"
  triage-sheet:
    backgroundColor: "{colors.sheet}"
    rounded: "{rounded.lg}"
  table-header:
    backgroundColor: "{colors.fog}"
    textColor: "{colors.slate}"
    typography: "{typography.label}"
    padding: "10px 16px"
  period-select:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "32px"
    padding: "0 8px"
  text-input:
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    height: "32px"
    padding: "4px 10px"
  nav-link:
    textColor: "{colors.slate}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
    typography: "{typography.body-sm}"
  nav-link-active:
    backgroundColor: "{colors.teal-wash}"
    textColor: "{colors.deep-teal}"
  skill-chip-has:
    backgroundColor: "{colors.teal-wash}"
    textColor: "{colors.deep-teal}"
    rounded: "{rounded.full}"
    padding: "2px 10px"
    typography: "{typography.label}"
  skill-chip-missing:
    textColor: "{colors.slate}"
    rounded: "{rounded.full}"
    padding: "2px 10px"
    typography: "{typography.label}"
---

# Design System: JobRadar

## Overview

**Creative North Star: "The Morning Scope"**

JobRadar reads like an instrument the owner checks once a day: a cool paper ground, white sheets ruled with hairlines, ink text, and a single radar teal that marks only two things, what is new and what to do next. Everything is a dense, scannable work surface. A match is one row, its status is set in place, and the reason it scored is printed on the row in plain words. There are no stacks of tall cards, no hero art, and no decoration that has to be read past to reach a decision.

Density is deliberate but calm. Controls share one 32px height, numerals are tabular everywhere so scores and counts align in columns, and the only motion is a single radar ping on a contact that appeared since the last visit. Depth comes from tone and hairlines, not shadow. Light and dark themes are both first-class; dark mode is a near-black slate with a lifted teal, not an inverted light theme.

The score is the product's central fact, and it has its own glyph: a four-bar signal-strength mark beside the numeral, tinted green, amber or grey by fit tier.

**Key Characteristics:**
- Cool paper ground, white sheet, hairline rules, ink text; one accent (radar teal).
- Score tiers green / amber / grey, carried by the signal glyph and the numeral.
- Instrument Sans throughout, tabular numerals on by default.
- One control height (32px), small radii (6.4-8px), pill chips for filters only.
- Flat: tonal layering and hairlines instead of shadows.
- One signature motion: the radar ping, once, on new items.

## Colors

A restrained cool-neutral palette with one teal accent and a three-step traffic-light scale reserved for fit.

### Primary
- **Radar Teal** (`radar-teal`, dark `radar-teal-dark`): primary buttons, the "Radar" half of the wordmark, the Apply link, the Applied status segment, focus rings, the radar dot, and text selection (28% mix). Its on-colour is **Teal Mist** (`teal-mist`) in light and **Teal Night** (`teal-night`) in dark.
- **Teal Wash / Deep Teal** (`teal-wash` + `deep-teal`, dark `teal-wash-dark` + `deep-teal-dark`): the quiet teal pairing for the active nav link, the Interested status segment, and "has" skill chips.

### Secondary
- **New-Since Band** (`band` + `band-foreground`, dark `band-dark` + `band-foreground-dark`): the full-width field announcing what arrived since the last visit. In light mode it is the same teal as the primary; in dark mode it drops to a quieter, deeper teal so the band does not shout louder than the primary button colour.

### Tertiary (fit tiers)
- **Strong Green** (`score-strong`): score 75 and up.
- **Possible Amber** (`score-possible`): score 60-74. Also fills the watchlist star.
- **Weak Grey** (`score-weak`): below 60 or unscored.
- **Tier inks** (`score-strong-ink`, `score-possible-ink`): darker text-size variants that clear 4.5:1 on the sheet, used for the "Has" and "Missing" words on a row. In dark mode the inks equal the tier colours.

### Neutral
- **Cool Paper** (`paper` / `paper-dark`): page ground, app bar (at 75-90% with backdrop blur).
- **Ink** (`ink` / `ink-dark`): body text, active filter chip fill.
- **Sheet** (`sheet` / `sheet-dark`): the triage table, chips, selects, popovers.
- **Fog** (`fog` / `fog-dark`): sticky table header, secondary and muted fills, the Not relevant segment.
- **Slate** (`slate` / `slate-dark`): secondary text, counts, column headers, inactive segments and nav.
- **Hairline** (`hairline` / `hairline-dark`): every border and row rule, inactive signal bars, filter dividers.
- **Control Stroke** (`control-stroke` / `control-stroke-dark`): outlines of chips, selects, the segmented control, dashed "missing" chips.
- **Rust** (`rust` / `rust-dark`): destructive and error states, including a failed pipeline run.

### Named Rules
**The Two Jobs Rule.** Radar teal means "new" or "the next action" and nothing else. Never use it for decoration, section tints or illustration.

**The Signal Scale Rule.** Green, amber and grey are a signal scale: fit tiers first, and the same good / pending reading for pipeline health on Runs (success green, running amber, failed rust). A match's triage status (interested, applied, not relevant) is never expressed in signal colours; it uses teal and neutrals, so a green beside a job always means a strong score.

**The Ink-for-Text Rule.** Tier colours are tuned for glyphs and large numerals; when a tier colour sets body-size text, use its `-ink` variant.

## Typography

**Display Font:** Instrument Sans (with ui-sans-serif, system-ui, sans-serif)
**Body Font:** Instrument Sans
**Label/Mono Font:** Instrument Sans; no mono face.

**Character:** One grotesque in a narrow weight band (400 / 500 / 600). Hierarchy comes from size and weight steps, not from a second family. `font-feature-settings: "tnum" 1` is set on the body so every numeral aligns.

### Hierarchy
- **Score Display** (600, 36px, line-height 1, -0.025em): the score numeral on the match detail header, beside the large signal glyph.
- **Score Inline** (600, 24px, line-height 1): the score numeral in the triage row Fit column.
- **Headline** (600, 24px, -0.025em): page titles (Matches, Runs, Sign in, a job title on detail). Titles wrap with `text-balance`.
- **Title** (600, 18px): section headings on detail and insights ("Why it fits", "Act on it").
- **Row Title** (500, 15.2px, snug): the job title inside a triage row.
- **Body** (400, 15px, relaxed 1.625): long prose (Gemini's summary, job description), held to `max-w-prose` (65ch).
- **Body Small** (400, 14px): the working size of the app: row meta, chips, nav, buttons, empty states.
- **Label** (500, 12px): table column headers and segmented-control text on phones (13px from 640px up), skill chips.

### Named Rules
**The No-Kicker Rule.** No uppercase labels, eyebrows or letter-spaced tags. Headings stand on their own; meta sits after them in slate.

**The Tabular Default Rule.** Numerals are tabular everywhere; counts sit beside their labels in slate (or at 70% of the chip's text on an active chip).

## Layout

A centred column of 1280px max (`max-w-7xl`) with 16px gutters on phones and 24px from 640px; detail and runs narrow to 768px (`max-w-3xl`). A sticky 56px app bar sits on the paper ground with a hairline bottom rule. Page content starts 24px below it and ends with 96px of bottom room.

The Matches page stacks at a 16px rhythm: title row (headline plus a slate count line, period select on the right), the new-since band, the filter bar, then the triage table. Detail sections are separated by 32-40px.

**Breakpoints in use:** 640px (`sm`: wider gutters, sheet gains side borders and radius, band goes horizontal), 768px (`md`: rows become a true table with a sticky header; filters merge into one wrapping row), 1024px (`lg`: "Missing" and "Has" skill lines appear on rows), 1280px (`xl`: Where column widens).

**Phones:** the triage sheet runs edge to edge (negative gutter margin, top and bottom hairlines only). Each row is a three-column grid: score, title block, Apply; the status segmented control sits on its own line below. Filter chips form two sideways-scrolling rows with the scrollbar hidden.

**Table columns (md+):** Fit 96px, Role fluid, Where 144px (176px at xl), Matched 96px, Status 280px, Apply 80px right-aligned. Header cells stick at 56px, under the app bar.

### Named Rules
**The One Height Rule.** Chips, buttons, selects, segments and the band toggle are all 32px tall. A new control matches it.

**The Row, Not the Card Rule.** Lists of jobs, runs or items are rows on one sheet divided by hairlines. Do not stack cards.

## Elevation & Depth

The system is flat. Depth is conveyed by tone (paper ground, white sheet, fog header) and 1px hairlines. The app bar separates by a hairline and a translucent paper background with backdrop blur, not a shadow. The only shadows are the shadcn defaults on floating layers: `shadow-md` on the select popover and `shadow-sm` on an active tab. Dialogs and popovers separate with a 1px ring of ink at 10%.

### Named Rules
**The Flat Sheet Rule.** Surfaces at rest carry no shadow. Only something that floats above the page (popover, menu) may use the soft shadcn shadow.

## Shapes

Gently rounded and small. The base radius is 8px (`--radius: 0.5rem`) with derived steps at 4.8px (focus outlines on inline links), 6.4px (feature controls: segmented control, band toggle, period select, nav links) and 8px (the triage sheet, the band, empty states, shadcn buttons and inputs). Pills (fully round) are reserved for filter chips and skill chips; circles for the radar dot and the "nothing new" dot. Signal bars have a 1px radius. The segmented control clips its segments into one shape with hairline dividers between them. Empty states use a dashed hairline border; "missing" skill chips use a dashed control stroke.

## Components

### Buttons
Quiet and compact.
- **Shape:** gently rounded (8px), 32px tall.
- **Primary:** radar teal fill, teal mist text, 14px / 500, 10px side padding; hover drops to 80% opacity of the fill; active nudges down 1px.
- **Ghost:** transparent; hover fills fog. Used for the icon-only theme toggle and sign-out in the app bar.
- **Focus:** shadcn buttons and inputs use a 3px ring at 50% teal plus a teal border; feature controls use a 2px solid teal ring.
- **Text actions:** "Apply" and "Clear filters" are teal text links (14px / 500) that underline on hover; Apply carries an external-link icon and a 32px hit height.

### Filter Chips
- **Style:** pill, 32px, sheet fill, control-stroke outline, ink text, 12px side padding, optional tabular count in slate.
- **State:** active chips invert to an ink fill with paper text (count at 70%); hover darkens the outline to ink at 40%. Every chip is a link that rewrites the URL query; active ones carry `aria-current`.
- **Grouping:** status chips, then score chips, then region chips, separated by 1px x 20px hairline dividers.

### Status Segmented Control (signature)
Three joined segments, Interested / Applied / Not relevant, in a 6.4px-rounded sheet with a control-stroke outline and hairline dividers. Inactive segments are slate text that fill fog on hover. Active fills: Interested teal wash with deep teal text, Applied radar teal with teal mist text, Not relevant fog with ink text. Pressing the active segment clears back to new. Changes are optimistic; a toast confirms, and offers Undo when the row leaves the current filter. The row dims to 70% while pending.

### Triage Table (signature)
One white sheet, 8px radius and hairline border from 640px up, edge to edge on phones. Sticky fog header with 12px / 500 slate labels; sortable headers (Fit, Matched) show a 12px down arrow only when active. Rows are separated by hairline top rules, hover to fog at 40%, and contain: score badge, title (with radar dot if new, amber star if watchlist) over a slate meta line (company, then "Missing" and "Has" in tier inks at lg+), where, matched day, the status control, and Apply.

### Score Badge (signature)
A four-bar signal glyph (3px bars, 20px tall; 5px bars, 28px on detail; 3px gap, rising 25/50/75/100% heights) beside the tier-coloured numeral. Unlit bars use the hairline colour. Unscored shows an en dash in grey. Exposed to assistive tech as one image with "Fit score N of 100, strong fit".

### New-Since Band (signature)
A full-width band field (8px radius, 14px x 16-20px padding) opening the Matches page: radar dot on band, "N new since your last visit" in 16px / 600 with "· N strong fits" at 85%, then "Best: Company (score) · Title" linking to detail. On the right, a solid "Show new only" toggle (band-foreground fill, band text, 6.4px radius) that turns into a translucent outlined "Show all matches" when on, plus a ghost "Mark all seen". Stacks vertically on phones. When nothing is new it collapses to one slate sentence led by a hairline-coloured dot.

### Radar Ping (signature motion)
An 8px radar-teal circle marks a match that is new since the last visit (on band-foreground inside the band). On first paint a same-colour ring scales from 1 to 3.2 while fading from 55% to 0 opacity, once, over 1.4s with `cubic-bezier(0.16, 1, 0.3, 1)` after a 0.2s delay. It never loops. Under `prefers-reduced-motion` all animations and transitions collapse to 0.01ms.

### Inputs / Fields
- **Style:** 32px, 8px radius, control-stroke outline, transparent fill (input at 30% in dark), 10px side padding, 16px text on phones and 14px from 768px.
- **Focus:** teal border plus 3px teal ring at 50%.
- **Error / Disabled:** rust border and 20% rust ring; disabled at 50% opacity.
- **Period Select:** a native select, 32px, 6.4px radius, sheet fill, control stroke, visually hidden label.

### Skill Chips
Pills, 12px text, 2px x 10px padding. "Has" is teal wash with deep teal text; "Missing" is a dashed control-stroke outline with slate text. A "+N more" tail is plain slate text.

### Navigation
The wordmark ("Job" in ink + "Radar" in teal, 16px / 600, tight tracking) on the left; text nav links (14px slate, 6px x 10px, 6.4px radius) on the right, the active one filled teal wash with deep teal text and `aria-current="page"`; then icon-only ghost buttons for theme and sign-out. The same bar serves phones.

### Loading
Skeletons echo the real layout one to one: title and count bars, a 64px band block, seven pill chips, and seven ruled rows inside the same sheet.

## Do's and Don'ts

### Do:
- **Do** keep every interactive control at 32px tall (The One Height Rule).
- **Do** reserve radar teal for "new" and the next action; use teal wash for selected-but-quiet states.
- **Do** show fit with the Score Badge (signal glyph plus tier numeral), never a bare number.
- **Do** use `score-strong-ink` and `score-possible-ink` when a tier colour sets 14px text.
- **Do** separate rows and regions with 1px hairlines on a single sheet; let tone, not shadow, carry depth.
- **Do** run the radar ping once, only on items new since the last visit, and honour reduced motion.
- **Do** give every focusable element a visible 2px teal ring (band-foreground ring inside the band).
- **Do** design both light and dark values for any new token.

### Don't:
- **Don't** stack tall cards for lists; a list is ruled rows on one sheet.
- **Don't** colour a match's triage status green, amber or grey; those are the signal scale (fit tiers, run health, the amber watchlist star).
- **Don't** add uppercase eyebrows, kickers or letter-spaced labels above headings.
- **Don't** add resting shadows to sheets, bands or rows.
- **Don't** loop or repeat the radar ping, or add a second ambient animation.
- **Don't** introduce a second typeface or weights outside 400 / 500 / 600.
