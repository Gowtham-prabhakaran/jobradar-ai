import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { weeklyCounts } from "./insights.ts";

describe("weeklyCounts", () => {
  it("groups dates into Monday-starting weeks, oldest first, including empty weeks", () => {
    const now = new Date("2026-11-28T10:00:00Z"); // a Saturday
    const counts = weeklyCounts(
      ["2026-11-28T09:00:00Z", "2026-11-24T09:00:00Z", "2026-11-17T09:00:00Z"],
      3,
      now,
    );
    assert.deepEqual(counts, [
      { weekStart: "2026-11-09", count: 0 },
      { weekStart: "2026-11-16", count: 1 },
      { weekStart: "2026-11-23", count: 2 },
    ]);
  });

  it("ignores dates outside the window", () => {
    const now = new Date("2026-11-28T10:00:00Z");
    const counts = weeklyCounts(["2026-01-01T00:00:00Z"], 2, now);
    assert.equal(
      counts.reduce((sum, w) => sum + w.count, 0),
      0,
    );
  });
});
