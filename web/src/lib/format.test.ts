import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { formatAgo, sourceCredit } from "./format.ts";

const NOW = new Date("2026-11-28T10:00:00Z");

describe("formatAgo", () => {
  it("describes recent times in plain words", () => {
    assert.equal(formatAgo("2026-11-28T09:59:30Z", NOW), "just now");
    assert.equal(formatAgo("2026-11-28T07:00:00Z", NOW), "3 hours ago");
    assert.equal(formatAgo("2026-11-27T10:00:00Z", NOW), "yesterday");
    assert.equal(formatAgo("2026-11-21T10:00:00Z", NOW), "7 days ago");
  });

  it("handles missing dates", () => {
    assert.equal(formatAgo(null, NOW), null);
  });
});

describe("sourceCredit", () => {
  it("credits the aggregators whose terms require it", () => {
    assert.equal(sourceCredit("remotive"), "via Remotive");
    assert.equal(sourceCredit("remoteok"), "via Remote OK");
    assert.equal(sourceCredit("greenhouse"), null);
  });
});
