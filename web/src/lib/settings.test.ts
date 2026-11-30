import assert from "node:assert/strict";
import { describe, it } from "node:test";

import {
  EMPTY_OVERRIDES,
  type ParsedProfile,
  OverridesInput,
  SearchListUpdate,
  applyOverrides,
  boardToken,
  cleanList,
  diffOverrides,
  readOverrides,
} from "./settings.ts";

const PARSED: ParsedProfile = {
  skills: ["Python", "TypeScript", "Angular"],
  years_by_skill: [
    { skill: "Python", years: 3 },
    { skill: "Angular", years: 1 },
  ],
  domains: ["web"],
  seniority: "mid",
  target_titles: ["AI Engineer"],
  total_years: 3.5,
  education: ["B.E."],
};

describe("cleanList", () => {
  it("trims, collapses spaces, drops blanks and case-insensitive duplicates", () => {
    assert.deepEqual(cleanList(["  LLM  engineer ", "", "llm engineer", "Remote"]), [
      "LLM engineer",
      "Remote",
    ]);
  });
});

describe("SearchListUpdate", () => {
  it("accepts a known field and cleans its values", () => {
    const parsed = SearchListUpdate.parse({ field: "locations", values: [" Pune", "pune"] });
    assert.deepEqual(parsed.values, ["Pune"]);
  });

  it("rejects unknown fields, long entries and huge lists", () => {
    assert.ok(!SearchListUpdate.safeParse({ field: "drop_table", values: [] }).success);
    assert.ok(
      !SearchListUpdate.safeParse({ field: "locations", values: ["x".repeat(81)] }).success,
    );
    assert.ok(
      !SearchListUpdate.safeParse({ field: "locations", values: Array(61).fill("a") }).success,
    );
  });
});

describe("profile overrides", () => {
  it("mirror the pipeline: remove, add, retitle and correct years", () => {
    const edited = applyOverrides(PARSED, {
      add_skills: ["LangGraph", "python"],
      remove_skills: ["angular"],
      target_titles: ["GenAI Engineer"],
      years: { python: 4 },
    });
    assert.deepEqual(edited.skills, ["Python", "TypeScript", "LangGraph"]);
    assert.deepEqual(edited.years_by_skill, [{ skill: "Python", years: 4 }]);
    assert.deepEqual(edited.target_titles, ["GenAI Engineer"]);
  });

  it("diff back to the same overrides, and to none when nothing changed", () => {
    assert.deepEqual(
      diffOverrides(PARSED, PARSED.skills, PARSED.target_titles, { Python: 3, Angular: 1 }),
      EMPTY_OVERRIDES,
    );
    assert.deepEqual(
      diffOverrides(PARSED, ["Python", "TypeScript", "RAG"], ["LLM Engineer"], {
        Python: 4,
        Angular: 1,
      }),
      {
        add_skills: ["RAG"],
        remove_skills: ["Angular"],
        target_titles: ["LLM Engineer"],
        years: { Python: 4 },
      },
    );
  });

  it("treat malformed stored overrides as no edit, and bound years", () => {
    assert.deepEqual(readOverrides({ years: { Python: -1 } }), EMPTY_OVERRIDES);
    assert.deepEqual(readOverrides(null), EMPTY_OVERRIDES);
    assert.ok(!OverridesInput.safeParse({ ...EMPTY_OVERRIDES, years: { Go: 99 } }).success);
  });
});

describe("boardToken", () => {
  it("accepts bare tokens and pasted board URLs", () => {
    assert.equal(boardToken("greenhouse", "gitlab"), "gitlab");
    assert.equal(
      boardToken("greenhouse", "https://job-boards.greenhouse.io/anthropic/jobs/1"),
      "anthropic",
    );
    assert.equal(boardToken("lever", "https://jobs.lever.co/sarvam?team=x"), "sarvam");
    assert.equal(boardToken("ashby", "jobs.ashbyhq.com/composio"), "composio");
  });

  it("rejects anything that could change the request URL", () => {
    for (const bad of ["", "../admin", "a b", "evil.com/x?y", "%2e%2e", "x".repeat(81)]) {
      assert.equal(boardToken("greenhouse", bad), null, bad);
    }
  });
});
