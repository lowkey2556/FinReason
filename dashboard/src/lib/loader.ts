import {
  SYSTEM_IDS,
  type CurvesDoc,
  type DashboardData,
  type Item,
  type Manifest,
  type ResultsDoc,
  type SystemId,
} from "./types";

export const SMOKE_LABEL = "SMOKE TEST — mock model, not a real result";

const isObject = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null;
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** Structural check for a results file; returns a reason when it is not one. */
export function checkResults(doc: unknown): string | null {
  if (!isObject(doc)) return "not a JSON object";
  if (doc.schema_version !== "1.0") return "schema_version must be 1.0";
  if (!SYSTEM_IDS.includes(doc.system as SystemId)) return `unknown system ${String(doc.system)}`;
  if (typeof doc.is_smoke !== "boolean") return "is_smoke missing";
  if (doc.is_smoke !== (doc.label === SMOKE_LABEL)) return "smoke flag and label disagree";
  const m = doc.metrics;
  if (!isObject(m)) return "metrics missing";
  for (const k of [
    "n",
    "accuracy",
    "format_valid_rate",
    "avg_output_tokens",
    "latency_p50_s",
    "latency_p95_s",
    "cost_per_1k_usd",
  ]) {
    if (!isNum(m[k])) return `metrics.${k} must be a number`;
  }
  if (!isObject(m.by_category) || !isObject(m.error_taxonomy)) return "metrics breakdowns missing";
  if (!Array.isArray(doc.predictions)) return "predictions missing";
  return null;
}

/** Structural check for a GRPO curves file. */
export function checkCurves(doc: unknown): string | null {
  if (!isObject(doc)) return "not a JSON object";
  if (doc.system !== "grpo_small") return "curves must be for grpo_small";
  if (!Array.isArray(doc.steps) || !Array.isArray(doc.probes)) return "steps/probes missing";
  if (doc.is_smoke !== (doc.label === SMOKE_LABEL)) return "smoke flag and label disagree";
  return null;
}

export type Parsed = { kind: "results"; doc: ResultsDoc } | { kind: "curves"; doc: CurvesDoc };

/** Classifies and validates one parsed JSON document. Throws with a readable reason. */
export function classify(doc: unknown, name = "file"): Parsed {
  if (isObject(doc) && "steps" in doc) {
    const why = checkCurves(doc);
    if (why) throw new Error(`${name}: ${why}`);
    return { kind: "curves", doc: doc as unknown as CurvesDoc };
  }
  const why = checkResults(doc);
  if (why) throw new Error(`${name}: ${why}`);
  return { kind: "results", doc: doc as unknown as ResultsDoc };
}

/** Real results replace smoke ones; among equals the later file wins. */
export function mergeParsed(base: DashboardData, parsed: Parsed[]): DashboardData {
  const systems = { ...base.systems };
  let curves = base.curves;
  for (const p of parsed) {
    if (p.kind === "curves") {
      if (!curves || curves.is_smoke || !p.doc.is_smoke) curves = p.doc;
      continue;
    }
    const current = systems[p.doc.system];
    if (!current || current.is_smoke || !p.doc.is_smoke) systems[p.doc.system] = p.doc;
  }
  // Once any real result exists, smoke runs are hidden so mock numbers never sit beside real ones.
  const anyReal = Object.values(systems).some((d) => d && !d.is_smoke);
  const shown = anyReal
    ? Object.fromEntries(Object.entries(systems).filter(([, d]) => d && !d.is_smoke))
    : systems;
  return { ...base, systems: shown, curves };
}

export function parseJsonl(text: string, split?: string): Item[] {
  return text
    .split("\n")
    .filter((l) => l.trim())
    .map((l) => ({ ...(JSON.parse(l) as Item), split }));
}

/** Loads everything the manifest lists. Bad files are skipped and reported, never fatal. */
export async function loadAll(
  base: string,
  fetcher: typeof fetch = fetch,
): Promise<{ data: DashboardData; errors: string[] }> {
  const errors: string[] = [];
  const res = await fetcher(`${base}data/manifest.json`);
  if (!res.ok) throw new Error(`manifest.json: HTTP ${res.status}`);
  const manifest = (await res.json()) as Manifest;

  const parsed: Parsed[] = [];
  for (const f of [...manifest.smoke, ...manifest.results]) {
    try {
      const r = await fetcher(`${base}data/${f}`);
      parsed.push(classify(await r.json(), f));
    } catch (e) {
      errors.push(e instanceof Error ? e.message : String(e));
    }
  }
  const items: Item[] = [];
  for (const f of manifest.dataset) {
    const r = await fetcher(`${base}data/${f}`);
    items.push(...parseJsonl(await r.text(), f.split(".")[0] ?? f));
  }
  return { data: mergeParsed({ systems: {}, curves: null, items }, parsed), errors };
}

/** Reads dropped files in the browser and merges them into the current data. */
export async function readDropped(files: File[], current: DashboardData) {
  const parsed: Parsed[] = [];
  const errors: string[] = [];
  for (const f of files) {
    try {
      parsed.push(classify(JSON.parse(await f.text()), f.name));
    } catch (e) {
      errors.push(e instanceof Error ? e.message : String(e));
    }
  }
  return { data: mergeParsed(current, parsed), errors, added: parsed.length };
}
