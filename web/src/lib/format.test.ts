import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { formatAgo, formatMatchedDay, sourceCredit } from "./format.ts";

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

describe("formatMatchedDay", () => {
  const now = new Date("2026-11-29T15:00:00Z"); // 20:30 IST on 29 Nov
  it("names today and yesterday by the IST calendar day", () => {
    assert.equal(formatMatchedDay("2026-11-29T00:30:00Z", now), "Today"); // 06:00 IST
    assert.equal(formatMatchedDay("2026-11-28T10:00:00Z", now), "Yesterday");
    assert.equal(formatMatchedDay("2026-11-28T19:00:00Z", now), "Today"); // 00:30 IST on 29 Nov
  });

  it("uses a short date for older days", () => {
    assert.equal(formatMatchedDay("2026-11-20T10:00:00Z", now), "20 Nov");
  });
});
