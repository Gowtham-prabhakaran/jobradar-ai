import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { finalScore, scoreTier, signalBars } from "./scoring.ts";

describe("finalScore", () => {
  it("matches the pipeline formula 0.7 * llm + 30 * vector", () => {
    assert.equal(finalScore(80, 0.6), 0.7 * 80 + 30 * 0.6);
    assert.equal(finalScore(100, 1), 100);
  });

  it("uses only the vector part when there is no LLM score", () => {
    assert.equal(finalScore(null, 0.5), 15);
  });
});

describe("scoreTier (PLAN.md: green >= 75, amber 60-74, grey < 60)", () => {
  for (const [score, tier] of [
    [100, "strong"],
    [75, "strong"],
    [74, "possible"],
    [60, "possible"],
    [59, "weak"],
    [0, "weak"],
  ] as const) {
    it(`${score} -> ${tier}`, () => assert.equal(scoreTier(score), tier));
  }

  it("treats a missing LLM score as weak", () => {
    assert.equal(scoreTier(null), "weak");
  });
});

describe("signalBars", () => {
  it("maps 0-100 onto 0-4 bars", () => {
    assert.equal(signalBars(null), 0);
    assert.equal(signalBars(10), 1);
    assert.equal(signalBars(59), 2);
    assert.equal(signalBars(60), 3);
    assert.equal(signalBars(74), 3);
    assert.equal(signalBars(75), 4);
  });
});
