import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { isAllowedEmail, safeNextPath } from "./allowed.ts";

describe("isAllowedEmail", () => {
  it("matches the configured email, ignoring case and spaces", () => {
    assert.equal(isAllowedEmail("Owner@Example.com ", "owner@example.com"), true);
  });

  it("rejects other emails", () => {
    assert.equal(isAllowedEmail("someone@example.com", "owner@example.com"), false);
  });

  it("rejects everyone when ALLOWED_EMAIL is not configured", () => {
    assert.equal(isAllowedEmail("owner@example.com", undefined), false);
    assert.equal(isAllowedEmail("owner@example.com", ""), false);
    assert.equal(isAllowedEmail(undefined, "owner@example.com"), false);
  });
});

describe("safeNextPath", () => {
  it("keeps same-site paths", () => {
    assert.equal(safeNextPath("/matches/abc?x=1"), "/matches/abc?x=1");
  });

  it("falls back to /matches for missing or off-site targets", () => {
    for (const bad of [null, "", "https://evil.example", "//evil.example", "/\\evil", "matches"]) {
      assert.equal(safeNextPath(bad), "/matches");
    }
  });
});
