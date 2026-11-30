# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

One user: the owner, a software engineer in India looking for AI/GenAI engineering roles in Chennai, Bengaluru, Hyderabad, remote (India/APAC), Singapore, Malaysia and the UAE. They use the dashboard about equally on a phone (a quick look right after the morning Telegram digest) and on a laptop (a proper sitting to decide and apply).

## Product Purpose

JobRadar finds newly posted jobs that fit the owner's resume, every day, at ₹0. A daily GitHub Actions pipeline pulls public job-board APIs, filters by rules and local embeddings, has Gemini score the best candidates (score, verdict, matched and missing skills, summary), and sends a Telegram digest. The dashboard is where the owner triages matches, applies, drafts referral requests, tailors the resume and sees skill-gap trends. Success: the owner spends little time per day and never misses a strong new match.

## Positioning

A personal radar, not a job board: a small, ranked shortlist scored against one real resume, with the reasons visible, rather than an endless feed of listings.

## Operating Context

- New matches arrive once a day (the cron is scheduled for 08:00 IST but GitHub often starts it hours late). Typical day: 0–5 new matches; backfills can add dozens.
- Matches accumulate; the list shows open matches from the last 30 days by default. Statuses: new, interested, applied, rejected, not relevant.
- The owner rates jobs 0–100 for the ranking evaluation (50 ratings needed).
- Telegram is the notification channel; the dashboard is the working surface.

## Capabilities and Constraints

- Next.js 15 App Router, Tailwind v4, shadcn/ui, Supabase (owner-only RLS), deployed on Vercel. Email + password sign-in for one allowed email.
- Score data: `llm_score` 0–100 (may be null when Gemini did not score), `vector_score` 0–1, final score = 0.7 × llm + 30 × vector. Verdict: strong / possible / weak.
- Job fields: title, company, location, remote flag, source (credit Remotive / Remote OK when linked), watchlist flag, posted date, description, apply URL.
- Outreach is draft-only: the app never sends messages. No scraping of personal data.
- Free tiers only (Gemini free quota shared with the pipeline).

## Brand Commitments

Name: JobRadar (rendered "Job" + accent "Radar"). No other binding brand assets.

## Evidence on Hand

Real match data in Supabase (81 matches as of 2026-11-29). No testimonials, users or metrics to show; none may be invented.

## Product Principles

1. Fast triage first: the owner should know within seconds what is new and whether it is worth acting on.
2. Show the reasons: a score without Gemini's why is not trustworthy.
3. The human decides and sends: drafts and suggestions only, never automatic actions.
4. Calm, daily habit: a few minutes a day, not an engagement loop.

## Accessibility & Inclusion

No product-specific requirement beyond WCAG AA: keyboard reachable controls, visible focus, sufficient contrast in light and dark themes, respect for reduced motion.
