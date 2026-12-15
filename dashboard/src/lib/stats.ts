import { SYSTEM_META } from "./systems";
import type { DashboardData, ResultsDoc } from "./types";

/** Same method as the Python harness: percentile bootstrap, 1000 resamples, fixed seed. */
export const CI_METHOD_SHORT = "95% bootstrap CI (1000 resamples over questions, fixed seed)";

function mulberry32(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Fallback when a results file predates stored CIs. */
export function bootstrapCi(correct: boolean[], resamples = 1000, seed = 2025): [number, number] {
  const n = correct.length;
  if (n === 0) return [0, 0];
  const rand = mulberry32(seed);
  const means: number[] = [];
  for (let r = 0; r < resamples; r++) {
    let k = 0;
    for (let i = 0; i < n; i++) if (correct[Math.floor(rand() * n)]) k++;
    means.push(k / n);
  }
  means.sort((a, b) => a - b);
  return [means[Math.floor(0.025 * (resamples - 1))] ?? 0, means[Math.ceil(0.975 * (resamples - 1))] ?? 0];
}

export function ciOf(doc: ResultsDoc): [number, number] {
  return doc.metrics.accuracy_ci95 ?? bootstrapCi(doc.predictions.map((p) => p.correct));
}

/** Paired bootstrap 95% CI of accuracy(a) - accuracy(b) over the questions both answered (same seed as above). */
export function pairedDiffCi(a: ResultsDoc, b: ResultsDoc, resamples = 1000, seed = 2025): [number, number] {
  const bOk = new Map(b.predictions.map((p) => [p.id, p.correct]));
  const diffs = a.predictions
    .filter((p) => bOk.has(p.id))
    .map((p) => Number(p.correct) - Number(bOk.get(p.id)));
  const n = diffs.length;
  if (n === 0) return [0, 0];
  const rand = mulberry32(seed);
  const means: number[] = [];
  for (let r = 0; r < resamples; r++) {
    let k = 0;
    for (let i = 0; i < n; i++) k += diffs[Math.floor(rand() * n)] ?? 0;
    means.push(k / n);
  }
  means.sort((x, y) => x - y);
  return [means[Math.floor(0.025 * (resamples - 1))] ?? 0, means[Math.ceil(0.975 * (resamples - 1))] ?? 0];
}

/** Significant when the paired 95% CI of the difference excludes zero. */
export const significant = (a: ResultsDoc, b: ResultsDoc) => {
  const [lo, hi] = pairedDiffCi(a, b);
  return lo > 0 || hi < 0;
};

/** Half-width for "x% ± y" display. */
export const halfWidth = (ci: [number, number]) => (ci[1] - ci[0]) / 2;

/** One plain sentence from real (non-smoke) results only; null when there is nothing real to say. */
export function takeaway(data: DashboardData): string | null {
  const real = Object.values(data.systems).filter((d): d is ResultsDoc => !!d && !d.is_smoke);
  if (real.length === 0) return null;
  const g = data.systems.grpo_small;
  const b = data.systems.base_small;
  const L = data.systems.base_large;
  const p = (x: number) => `${(x * 100).toFixed(1)}%`;
  if (g && b && !g.is_smoke && !b.is_smoke) {
    const d = (g.metrics.accuracy - b.metrics.accuracy) * 100;
    const sig = significant(g, b);
    let s = `Training by trial and reward took the small model from ${p(b.metrics.accuracy)} to ${p(g.metrics.accuracy)} (${d >= 0 ? "+" : ""}${d.toFixed(1)} points${sig ? "" : ", not statistically significant"})`;
    if (L && !L.is_smoke) {
      const vs = g.metrics.accuracy >= L.metrics.accuracy ? "matching or beating" : "behind";
      const sigL = significant(g, L);
      s += `, ${vs} the 5× larger model at ${p(L.metrics.accuracy)}${sigL ? "" : " (the gap is not statistically significant)"}`;
    }
    return s + ".";
  }
  const best = [...real].sort((x, y) => y.metrics.accuracy - x.metrics.accuracy)[0];
  if (!best) return null;
  return `Best result so far: ${SYSTEM_META[best.system].name} at ${p(best.metrics.accuracy)} on ${best.metrics.n} questions.`;
}
