import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { DEFAULT_FILTERS, filtersToQuery, parseFilters } from "./filters.ts";

describe("parseFilters", () => {
  it("uses defaults for empty params", () => {
    assert.deepEqual(parseFilters({}), DEFAULT_FILTERS);
    assert.deepEqual(DEFAULT_FILTERS, {
      status: "open",
      minScore: 0,
      remoteOnly: false,
      days: 30,
      region: "all",
      newOnly: false,
      sort: "fit",
    });
  });

  it("reads valid values", () => {
    assert.deepEqual(
      parseFilters({
        status: "applied",
        min: "75",
        remote: "1",
        days: "7",
        region: "abroad",
        new: "1",
        sort: "recent",
      }),
      {
        status: "applied",
        minScore: 75,
        remoteOnly: true,
        days: 7,
        region: "abroad",
        newOnly: true,
        sort: "recent",
      },
    );
  });

  it("accepts days=all as no date limit", () => {
    assert.equal(parseFilters({ days: "all" }).days, null);
  });

  it("falls back to defaults for invalid or hostile values", () => {
    assert.deepEqual(
      parseFilters({
        status: "drop table",
        min: "-5",
        remote: "yes",
        days: "9999",
        region: "mars",
        new: "true",
        sort: "random",
      }),
      DEFAULT_FILTERS,
    );
    assert.equal(parseFilters({ min: "101" }).minScore, 0);
  });

  it("takes the first value when a param repeats", () => {
    assert.equal(parseFilters({ status: ["new", "applied"] }).status, "new");
  });
});

describe("filtersToQuery", () => {
  it("omits defaults so URLs stay short", () => {
    assert.equal(filtersToQuery(DEFAULT_FILTERS), "");
    assert.equal(
      filtersToQuery({
        ...DEFAULT_FILTERS,
        status: "new",
        minScore: 60,
        remoteOnly: true,
        days: null,
      }),
      "status=new&min=60&remote=1&days=all",
    );
    assert.equal(
      filtersToQuery({ ...DEFAULT_FILTERS, region: "abroad", newOnly: true, sort: "recent" }),
      "region=abroad&new=1&sort=recent",
    );
  });
});
