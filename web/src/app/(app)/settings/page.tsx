import type { Metadata } from "next";

import { getProfileView, getSearchSettings, listCompanies } from "@/lib/data/settings";
import { type SearchField, applyOverrides } from "@/lib/settings";

import { CompaniesPanel } from "./CompaniesPanel";
import { ProfileEditor } from "./ProfileEditor";
import { SearchListEditor } from "./SearchListEditor";

export const metadata: Metadata = { title: "Settings" };
export const dynamic = "force-dynamic";

const SECTIONS = [
  { id: "profile", label: "Your profile" },
  { id: "search", label: "Search" },
  { id: "filters", label: "Filters" },
  { id: "companies", label: "Company boards" },
];

const SEARCH: SearchField[] = ["search_queries", "locations"];
const FILTERS: SearchField[] = [
  "allowed_locations",
  "remote_regions",
  "exclude_title_keywords",
  "aggregator_company_watchlist",
];

function Section({
  id,
  title,
  intro,
  children,
}: {
  id: string;
  title: string;
  intro: string;
  children: React.ReactNode;
}) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="scroll-mt-20 border-t pt-8">
      <h2 id={`${id}-title`} className="text-lg font-semibold">
        {title}
      </h2>
      <p className="mt-1 mb-5 max-w-prose text-sm text-muted-foreground">{intro}</p>
      {children}
    </section>
  );
}

export default async function SettingsPage() {
  const [profile, search, companies] = await Promise.all([
    getProfileView(),
    getSearchSettings(),
    listCompanies(),
  ]);
  const effective = profile ? applyOverrides(profile.parsed, profile.overrides) : null;

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 max-w-prose text-sm text-muted-foreground">
          What JobRadar knows about you and where it looks. Changes apply from the next daily run.
        </p>
        <nav aria-label="Settings sections" className="mt-4 flex flex-wrap gap-1.5">
          {SECTIONS.map((s) => (
            <a
              key={s.id}
              href={`#${s.id}`}
              className="inline-flex h-8 items-center rounded-full border border-input bg-card px-3 text-sm transition-colors hover:border-foreground/40 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              {s.label}
            </a>
          ))}
        </nav>
      </div>

      <Section
        id="profile"
        title="Your profile"
        intro="How Gemini read your resume, with your corrections. Matching compares every job with this. To upload a new resume, run scripts/upload_resume.py on your computer so personal details never leave it."
      >
        {profile && effective ? (
          <>
            <dl className="mb-6 grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-4">
              <div>
                <dt className="text-muted-foreground">Seniority</dt>
                <dd className="mt-0.5 font-medium capitalize">{effective.seniority}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Experience</dt>
                <dd className="mt-0.5 font-medium tabular-nums">
                  {effective.total_years.toFixed(1)} years
                </dd>
              </div>
              <div className="col-span-2">
                <dt className="text-muted-foreground">Domains</dt>
                <dd className="mt-0.5 font-medium">{effective.domains.join(", ") || "None"}</dd>
              </div>
              <div className="col-span-2 sm:col-span-4">
                <dt className="text-muted-foreground">Education</dt>
                <dd className="mt-0.5 font-medium">{effective.education.join(" · ") || "None"}</dd>
              </div>
            </dl>
            <ProfileEditor profile={effective} pending={profile.pending} />
            {profile.resumeText && (
              <details className="group mt-6 rounded-lg border bg-card">
                <summary className="cursor-pointer list-none px-4 py-3 text-sm font-medium select-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
                  The resume text Gemini sees
                  <span className="ml-2 font-normal text-muted-foreground">
                    (personal details removed)
                  </span>
                </summary>
                <pre className="max-h-96 overflow-auto border-t px-4 py-3 font-sans text-sm leading-relaxed whitespace-pre-wrap text-foreground/90">
                  {profile.resumeText}
                </pre>
              </details>
            )}
          </>
        ) : (
          <p className="rounded-lg border border-dashed px-5 py-8 text-center text-sm text-muted-foreground">
            No resume yet. Run <code>uv run python scripts/upload_resume.py your-resume.pdf</code>{" "}
            in the pipeline folder.
          </p>
        )}
      </Section>

      <Section
        id="search"
        title="Search"
        intro="Company boards are read in full every day. These searches add jobs from Workday, Adzuna and Jooble."
      >
        {search ? (
          <div className="divide-y">
            {SEARCH.map((field) => (
              <SearchListEditor key={field} field={field} initial={search[field]} />
            ))}
          </div>
        ) : (
          <NoSettings />
        )}
      </Section>

      <Section
        id="filters"
        title="Filters"
        intro="Every fetched job must pass these before it is compared with your resume."
      >
        {search ? (
          <div className="divide-y">
            {FILTERS.map((field) => (
              <SearchListEditor key={field} field={field} initial={search[field]} />
            ))}
          </div>
        ) : (
          <NoSettings />
        )}
      </Section>

      <Section
        id="companies"
        title="Company boards"
        intro="Careers pages JobRadar reads every day, in full."
      >
        <CompaniesPanel companies={companies} />
      </Section>
    </div>
  );
}

function NoSettings() {
  return (
    <p className="rounded-lg border border-dashed px-5 py-8 text-center text-sm text-muted-foreground">
      Settings haven&apos;t been created yet. Run{" "}
      <code>uv run python scripts/seed_companies.py</code> once.
    </p>
  );
}
