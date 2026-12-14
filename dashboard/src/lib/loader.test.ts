import { describe, expect, it } from "vitest";
import { classify, loadAll, mergeParsed, parseJsonl, SMOKE_LABEL } from "./loader";
import type { ResultsDoc } from "./types";

const doc = (over: Partial<ResultsDoc> = {}): ResultsDoc => ({
  schema_version: "1.0",
  system: "base_small",
  is_smoke: true,
  label: SMOKE_LABEL,
  model: "mock",
  created_at: "2026-01-01T00:00:00Z",
  hardware: "cpu",
  split: "eval",
  metrics: {
    n: 2,
    accuracy: 0.5,
    format_valid_rate: 1,
    by_category: { tds: { n: 2, accuracy: 0.5 } },
    by_difficulty: { easy: { n: 2, accuracy: 0.5 } },
    avg_output_tokens: 10,
    latency_p50_s: 0,
    latency_p95_s: 0,
    cost_per_1k_usd: 0,
    error_taxonomy: { arithmetic_slip: 1 },
  },
  predictions: [],
  ...over,
});

describe("classify", () => {
  it("accepts a results file", () => {
    expect(classify(doc()).kind).toBe("results");
  });
  it("rejects a smoke file that drops its label", () => {
    expect(() => classify(doc({ label: "Real run" }), "x.json")).toThrow(/smoke flag and label disagree/);
  });
  it("rejects unknown systems and missing metrics", () => {
    expect(() => classify({ ...doc(), system: "gpt" })).toThrow(/unknown system/);
    expect(() => classify({ ...doc(), metrics: { n: 1 } })).toThrow(/metrics\.accuracy/);
  });
  it("recognises a curves file", () => {
    const curves = { system: "grpo_small", steps: [], probes: [], is_smoke: false, label: "Real run" };
    expect(classify(curves).kind).toBe("curves");
  });
});

describe("mergeParsed", () => {
  const empty = { systems: {}, curves: null, items: [] };
  it("lets a real run replace a smoke run but never the reverse", () => {
    const smoke = doc();
    const real = doc({ is_smoke: false, label: "Real run", model: "Qwen" });
    const a = mergeParsed(empty, [
      { kind: "results", doc: smoke },
      { kind: "results", doc: real },
    ]);
    expect(a.systems.base_small?.model).toBe("Qwen");
    const b = mergeParsed(a, [{ kind: "results", doc: smoke }]);
    expect(b.systems.base_small?.is_smoke).toBe(false);
  });

  it("hides other systems' smoke runs once any real result exists", () => {
    const real = doc({ is_smoke: false, label: "Real run" });
    const otherSmoke = doc({ system: "sft_small" });
    const m = mergeParsed(empty, [
      { kind: "results", doc: otherSmoke },
      { kind: "results", doc: real },
    ]);
    expect(m.systems.sft_small).toBeUndefined();
    expect(m.systems.base_small?.is_smoke).toBe(false);
  });
});

describe("loadAll", () => {
  it("loads the manifest, skips bad files and reports them", async () => {
    const files: Record<string, unknown> = {
      "/data/manifest.json": { results: ["good.json", "bad.json"], smoke: [], dataset: ["test.jsonl"] },
      "/data/good.json": doc({ is_smoke: false, label: "Real run" }),
      "/data/bad.json": { hello: 1 },
    };
    const fetcher = (async (url: string) => {
      if (url.endsWith(".jsonl")) return new Response('{"id":"ifb-1","category":"tds"}\n');
      return new Response(JSON.stringify(files[url]));
    }) as typeof fetch;
    const { data, errors } = await loadAll("/", fetcher);
    expect(data.systems.base_small?.is_smoke).toBe(false);
    expect(data.items).toHaveLength(1);
    expect(errors).toEqual(["bad.json: schema_version must be 1.0"]);
  });
});

describe("parseJsonl", () => {
  it("tags items with their split", () => {
    expect(parseJsonl('{"id":"a"}\n\n{"id":"b"}\n', "val").map((i) => i.split)).toEqual(["val", "val"]);
  });
});
