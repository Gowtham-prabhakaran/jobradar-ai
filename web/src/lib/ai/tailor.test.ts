import assert from "node:assert/strict";
import { describe, it } from "node:test";

import {
  TAILOR_PROMPT_VERSION,
  TailorSuggestions,
  buildTailorPrompt,
  keepGroundedRephrases,
} from "./tailor.ts";

const RESUME = `Experience
- Built RAG pipelines in Python serving 10,000 users;   cut latency 35%.
- Wrote REST APIs with FastAPI and PostgreSQL.`;

describe("keepGroundedRephrases", () => {
  it("keeps suggestions whose original line is really in the resume (whitespace-insensitive)", () => {
    const kept = keepGroundedRephrases(
      [
        {
          original: "Built RAG pipelines in Python serving 10,000 users; cut latency 35%.",
          suggested: "Built Python RAG pipelines for 10,000 users, cutting latency 35%.",
          reason: "Leads with the stack the job asks for.",
        },
        {
          original: "Led a team of 12 engineers at Google.",
          suggested: "Managed 12 engineers.",
          reason: "Invented",
        },
      ],
      RESUME,
    );
    assert.equal(kept.length, 1);
    assert.match(kept[0].original, /RAG pipelines/);
  });
});

describe("TailorSuggestions", () => {
  it("parses the documented shape", () => {
    const parsed = TailorSuggestions.parse({
      reorder_suggestions: ["Move the RAG project above the CRM work."],
      rephrase_suggestions: [{ original: "a", suggested: "b", reason: "c" }],
      keywords_to_add_if_true: ["LangGraph"],
    });
    assert.equal(parsed.keywords_to_add_if_true[0], "LangGraph");
  });
});

describe("buildTailorPrompt", () => {
  const text = buildTailorPrompt({
    resumeText: RESUME,
    job: { title: "LLM Engineer", company: "Acme", description: "Python, LangGraph, AWS" },
    requirements: { must_have: ["Python", "LangGraph"] },
  });

  it("only allows rephrasing existing experience and quoting originals verbatim", () => {
    assert.match(text, /only rephrase/i);
    assert.match(text, /verbatim/i);
    assert.match(text, /never add/i);
  });

  it("labels keywords as add-only-if-true and includes the resume and job", () => {
    assert.match(text, /only if (it is )?true/i);
    assert.ok(
      text.includes("FastAPI") && text.includes("LLM Engineer") && text.includes("LangGraph"),
    );
  });

  it("is versioned", () => {
    assert.equal(TAILOR_PROMPT_VERSION, "tailor_resume.v1");
  });
});
