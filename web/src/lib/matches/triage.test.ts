import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { isAbroad, isNewMatch, shortLocation } from "./triage.ts";

describe("isAbroad", () => {
  it("recognises Singapore, Malaysia and the UAE as whole words", () => {
    for (const where of [
      "Singapore",
      "Kuala Lumpur, Malaysia",
      "Middle East; Dubai; United Arab Emirates",
      "Abu Dhabi, UAE",
    ]) {
      assert.equal(isAbroad(where), true, where);
    }
  });

  it("treats Indian cities, remote and look-alikes as not abroad", () => {
    for (const where of ["Bengaluru, India", "Remote", "", "Guaeville"]) {
      assert.equal(isAbroad(where), false, where);
    }
  });
});

describe("isNewMatch", () => {
  const cutoff = "2026-11-29T10:00:00Z";
  it("is new only when created after the cutoff and still untriaged", () => {
    assert.equal(isNewMatch("2026-11-29T12:00:00Z", "new", cutoff), true);
    assert.equal(isNewMatch("2026-11-29T09:00:00Z", "new", cutoff), false);
    assert.equal(isNewMatch("2026-11-29T12:00:00Z", "interested", cutoff), false);
  });

  it("marks nothing new without a cutoff", () => {
    assert.equal(isNewMatch("2026-11-29T12:00:00Z", "new", null), false);
  });
});

describe("shortLocation", () => {
  it("keeps the first place and drops the Indian state or country", () => {
    assert.equal(shortLocation("Bangalore, Karnataka", false), "Bengaluru");
    assert.equal(shortLocation("Hybrid in Bangalore, India", false), "Hybrid in Bengaluru");
    assert.equal(shortLocation("Bengaluru, India", false), "Bengaluru");
    assert.equal(shortLocation("Bengaluru, Karnataka, India", false), "Bengaluru");
    assert.equal(shortLocation("Middle East; Dubai; United Arab Emirates", true), "Dubai · Remote");
  });

  it("labels empty locations", () => {
    assert.equal(shortLocation("", true), "Remote");
    assert.equal(shortLocation("", false), "Not listed");
    assert.equal(shortLocation("Remote, worldwide", true), "Remote, worldwide");
  });
});
