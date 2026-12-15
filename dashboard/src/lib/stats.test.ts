import { describe, expect, it } from "vitest";
import { bootstrapCi, significant, takeaway } from "./stats";
import type { ResultsDoc } from "./types";

describe("stats", () => {
  it("bootstrap CI is reproducible and brackets the mean", () => {
    const c = Array.from({ length: 100 }, (_, i) => i % 4 !== 0);
    const a = bootstrapCi(c);
    expect(bootstrapCi(c)).toEqual(a);
    expect(a[0]).toBeLessThan(0.75);
    expect(a[1]).toBeGreaterThan(0.75);
  });
  it("paired significance", () => {
    const doc = (ok: (i: number) => boolean) =>
      ({
        predictions: Array.from({ length: 100 }, (_, i) => ({ id: `q${i}`, correct: ok(i) })),
      }) as unknown as ResultsDoc;
    const base = doc((i) => i < 20);
    expect(
      significant(
        doc((i) => i < 35),
        base,
      ),
    ).toBe(true); // +15 pts on the same questions
    expect(
      significant(
        doc((i) => i < 21),
        base,
      ),
    ).toBe(false); // +1 pt
  });
  it("takeaway is null without real results", () => {
    expect(takeaway({ systems: {}, curves: null, items: [] })).toBeNull();
  });
});
