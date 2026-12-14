import { describe, expect, it } from "vitest";
import { frontier } from "./frontier";

describe("frontier", () => {
  it("keeps only non-dominated systems", () => {
    const set = frontier([
      { id: "base_small", x: 1, y: 0.3 },
      { id: "base_large", x: 5, y: 0.6 },
      { id: "sft_small", x: 2, y: 0.25 },
      { id: "grpo_small", x: 1, y: 0.5 },
    ]);
    expect([...set].sort()).toEqual(["base_large", "grpo_small"]);
  });
});
