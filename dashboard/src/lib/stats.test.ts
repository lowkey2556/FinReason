import { describe, expect, it } from "vitest";
import { bootstrapCi, overlaps, takeaway } from "./stats";

describe("stats", () => {
  it("bootstrap CI is reproducible and brackets the mean", () => {
    const c = Array.from({ length: 100 }, (_, i) => i % 4 !== 0);
    const a = bootstrapCi(c);
    expect(bootstrapCi(c)).toEqual(a);
    expect(a[0]).toBeLessThan(0.75);
    expect(a[1]).toBeGreaterThan(0.75);
  });
  it("overlap", () => {
    expect(overlaps([0.1, 0.3], [0.25, 0.4])).toBe(true);
    expect(overlaps([0.1, 0.2], [0.25, 0.4])).toBe(false);
  });
  it("takeaway is null without real results", () => {
    expect(takeaway({ systems: {}, curves: null, items: [] })).toBeNull();
  });
});
