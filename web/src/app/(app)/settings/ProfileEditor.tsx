"use client";

import { useMemo, useState, useTransition } from "react";
import { toast } from "sonner";

import type { ParsedProfile } from "@/lib/settings";

import { saveProfileAction } from "./actions";
import { ChipEditor, SaveBar } from "./ChipEditor";

type Props = {
  /** Gemini's parse with the saved corrections already applied. */
  profile: ParsedProfile;
  pending: boolean;
};

function yearsOf(profile: ParsedProfile): Record<string, number> {
  return Object.fromEntries(profile.years_by_skill.map((y) => [y.skill, y.years]));
}

/** Skills, target titles and years per skill: the parts of the resume the owner can correct. */
export function ProfileEditor({ profile, pending: reembedPending }: Props) {
  const initial = useMemo(
    () => ({ skills: profile.skills, titles: profile.target_titles, years: yearsOf(profile) }),
    [profile],
  );
  const [saved, setSaved] = useState(initial);
  const [skills, setSkills] = useState(initial.skills);
  const [titles, setTitles] = useState(initial.titles);
  const [years, setYears] = useState(initial.years);
  const [waiting, setWaiting] = useState(reembedPending);
  // Skills with a years row. Clearing a box keeps its row until the next save.
  const [shown, setShown] = useState(Object.keys(initial.years));
  const [busy, startTransition] = useTransition();

  const yearRows = shown.filter((s) => skills.includes(s));
  const withoutYears = skills.filter((s) => !shown.includes(s));
  const maxYears = Math.max(1, ...yearRows.map((s) => years[s]));
  const dirty =
    JSON.stringify([skills, titles, years]) !==
    JSON.stringify([saved.skills, saved.titles, saved.years]);

  function setYear(skill: string, text: string) {
    const value = Number(text);
    setYears((prev) => {
      const next = { ...prev };
      if (text.trim() === "" || Number.isNaN(value)) delete next[skill];
      else next[skill] = Math.min(50, Math.max(0, Math.round(value * 2) / 2));
      return next;
    });
  }

  function save() {
    startTransition(async () => {
      const kept = Object.fromEntries(Object.entries(years).filter(([s]) => skills.includes(s)));
      const result = await saveProfileAction({ skills, titles, years: kept });
      if (result.ok) {
        setSaved({ skills, titles, years: kept });
        setYears(kept);
        setShown(Object.keys(kept));
        setWaiting(true);
        toast.success("Profile saved. Matching uses it from the next run.");
      } else {
        toast.error(result.error);
      }
    });
  }

  function reset() {
    setSkills(saved.skills);
    setTitles(saved.titles);
    setYears(saved.years);
    setShown(Object.keys(saved.years));
  }

  return (
    <div>
      {waiting && (
        <p className="mb-5 flex items-center gap-2 rounded-md bg-accent px-3 py-2 text-sm text-accent-foreground">
          <span aria-hidden className="radar-dot" />
          Your edits are saved. The next daily run rebuilds your profile match from them.
        </p>
      )}

      <div className="py-5 first:pt-0">
        <h3 className="font-medium">Target titles</h3>
        <p className="mt-0.5 mb-3 text-sm text-muted-foreground">
          The roles you want. They lead the text your resume is matched with.
        </p>
        <ChipEditor
          label="Target titles"
          values={titles}
          onChange={setTitles}
          placeholder="e.g. GenAI Engineer"
          noun="title"
          disabled={busy}
        />
      </div>

      <div className="border-t py-5">
        <h3 className="font-medium">Skills</h3>
        <p className="mt-0.5 mb-3 text-sm text-muted-foreground">
          Remove what Gemini over-read, add what it missed. Only list skills you can back up in an
          interview.
        </p>
        <ChipEditor
          label="Skills"
          values={skills}
          onChange={setSkills}
          placeholder="e.g. LangGraph"
          noun="skill"
          disabled={busy}
        />
      </div>

      <div className="border-t py-5">
        <h3 className="font-medium">Years per skill</h3>
        <p className="mt-0.5 mb-3 text-sm text-muted-foreground">
          Gemini compares these with each job&apos;s minimum years. Clear a box if you&apos;d rather
          not state it.
        </p>
        <ul className="grid gap-x-8 gap-y-2 sm:grid-cols-2">
          {yearRows.map((skill) => {
            const value = years[skill];
            return (
              <li key={skill} className="grid grid-cols-[1fr_4.5rem] items-center gap-3">
                <div className="min-w-0">
                  <p className="truncate text-sm">{skill}</p>
                  <div aria-hidden className="mt-1 h-1 rounded-full bg-muted">
                    {value !== undefined && (
                      <div
                        className="h-1 rounded-full bg-primary"
                        style={{ width: `${(value / maxYears) * 100}%` }}
                      />
                    )}
                  </div>
                </div>
                <label className="relative">
                  <span className="sr-only">Years of {skill}</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    min={0}
                    max={50}
                    step={0.5}
                    value={value ?? ""}
                    disabled={busy}
                    onChange={(e) => setYear(skill, e.target.value)}
                    placeholder="–"
                    className="h-8 w-full rounded-md border border-input bg-card pr-7 pl-2 text-right text-sm tabular-nums focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
                  />
                  <span
                    aria-hidden
                    className="pointer-events-none absolute top-1/2 right-2 -translate-y-1/2 text-xs text-muted-foreground"
                  >
                    yr
                  </span>
                </label>
              </li>
            );
          })}
        </ul>
        {withoutYears.length > 0 && (
          <div className="mt-3 flex items-center gap-2">
            <label htmlFor="add-years" className="text-sm text-muted-foreground">
              Add years for
            </label>
            <select
              id="add-years"
              value=""
              disabled={busy}
              onChange={(e) => e.target.value && setShown([...shown, e.target.value])}
              className="h-8 max-w-[14rem] rounded-md border border-input bg-card px-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <option value="">a skill…</option>
              {withoutYears.map((skill) => (
                <option key={skill} value={skill}>
                  {skill}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      <SaveBar dirty={dirty} pending={busy} onSave={save} onReset={reset} />
    </div>
  );
}
