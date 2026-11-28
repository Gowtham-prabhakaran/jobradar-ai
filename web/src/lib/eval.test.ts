import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { RateInput, parseScoreInput } from "./eval.ts";

describe("parseScoreInput", () => {
  it("accepts whole numbers from 0 to 100", () => {
    assert.equal(parseScoreInput("0"), 0);
    assert.equal(parseScoreInput(" 73 "), 73);
    assert.equal(parseScoreInput("100"), 100);
  });

  it("rejects empty, out-of-range, decimal and non-numeric input", () => {
    for (const text of ["", " ", "101", "-5", "7.5", "abc", "1e2", "0x10"]) {
      assert.equal(parseScoreInput(text), null, text);
    }
  });
});

describe("RateInput", () => {
  it("needs a match uuid and an integer score in range", () => {
    const matchId = "0f8b3e8e-6c2d-4f6a-9b1d-2a3c4d5e6f70";
    assert.ok(RateInput.safeParse({ matchId, score: 80 }).success);
    assert.ok(!RateInput.safeParse({ matchId: "x", score: 80 }).success);
    assert.ok(!RateInput.safeParse({ matchId, score: 120 }).success);
    assert.ok(!RateInput.safeParse({ matchId, score: 50.5 }).success);
  });
});
