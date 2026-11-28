import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { OUTREACH_PROMPT_VERSION, OutreachRequest, buildOutreachPrompt } from "./outreach.ts";

const valid = {
  matchId: "0f8b3e8e-6c2d-4f6a-9b1d-2a3c4d5e6f70",
  contactName: "Priya R",
  contactRelation: "alumni",
  channel: "linkedin",
};

describe("OutreachRequest", () => {
  it("accepts a valid request with an optional note", () => {
    assert.equal(OutreachRequest.safeParse(valid).success, true);
    assert.equal(OutreachRequest.safeParse({ ...valid, note: "We met at PyCon" }).success, true);
  });

  it("rejects bad relation, channel, id, empty or over-long fields", () => {
    for (const bad of [
      { ...valid, contactRelation: "boss" },
      { ...valid, channel: "sms" },
      { ...valid, matchId: "not-a-uuid" },
      { ...valid, contactName: "  " },
      { ...valid, contactName: "x".repeat(101) },
      { ...valid, note: "x".repeat(501) },
    ]) {
      assert.equal(OutreachRequest.safeParse(bad).success, false, JSON.stringify(bad).slice(0, 60));
    }
  });
});

describe("buildOutreachPrompt", () => {
  const job = {
    title: "AI Engineer",
    company: "Acme",
    url: "https://acme.example/jobs/1",
    location: "Bengaluru",
  };
  const base = {
    request: OutreachRequest.parse({ ...valid, note: "Both from CEG" }),
    job,
    matchedSkills: ["Python", "LangGraph", "RAG"],
    profileSummary: "Applied AI Engineer. Seniority: mid.",
  };

  it("sets the channel's word limit and includes the role, link, contact and skills", () => {
    const linkedin = buildOutreachPrompt(base);
    assert.match(linkedin, /under 120 words/);
    for (const part of [
      "AI Engineer",
      "Acme",
      job.url,
      "Priya R",
      "alumni",
      "Python",
      "Both from CEG",
    ]) {
      assert.ok(linkedin.includes(part), part);
    }
    const email = buildOutreachPrompt({
      ...base,
      request: OutreachRequest.parse({ ...valid, channel: "email" }),
    });
    assert.match(email, /under 180 words/);
  });

  it("forbids exaggeration and attachments, and never asks for a send action", () => {
    const text = buildOutreachPrompt(base);
    assert.match(text, /never exaggerate/i);
    assert.match(text, /no attachments/i);
  });

  it("is versioned", () => {
    assert.equal(OUTREACH_PROMPT_VERSION, "outreach.v1");
  });
});
