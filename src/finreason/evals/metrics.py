"""Aggregate metrics over scored predictions."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from finreason.evals.scoring import ERROR_TYPES


def percentile(values: list[float], q: float) -> float:
    """Linear-interpolated percentile (q in [0, 100]) of a non-empty list."""
    xs = sorted(values)
    k = (len(xs) - 1) * q / 100
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def _group(preds: list[dict[str, Any]], items: dict[str, dict[str, Any]], key: str) -> dict[str, dict[str, float]]:
    groups: dict[str, list[bool]] = defaultdict(list)
    for p in preds:
        groups[items[p["id"]][key]].append(p["correct"])
    return {k: {"n": len(v), "accuracy": sum(v) / len(v)} for k, v in sorted(groups.items())}


def compute_metrics(preds: list[dict[str, Any]], items: list[dict[str, Any]], wall_time_s: float, gpu_hourly_usd: float) -> dict[str, Any]:
    """Computes the headline metrics stored in a results file.

    Args:
        preds: Scored predictions (``id``, ``correct``, ``format_valid``, ``error_type``, ``output_tokens``, ``latency_s``).
        items: The evaluated items.
        wall_time_s: Total generation wall time for the run.
        gpu_hourly_usd: Assumed accelerator price used for the cost estimate.

    Returns:
        Metrics dict matching ``results/schema.json``.
    """
    by_id = {it["id"]: it for it in items}
    n = len(preds)
    lat = [p["latency_s"] for p in preds]
    errors = Counter(p["error_type"] for p in preds if p["error_type"])
    return {
        "n": n,
        "accuracy": sum(p["correct"] for p in preds) / n,
        "format_valid_rate": sum(p["format_valid"] for p in preds) / n,
        "by_category": _group(preds, by_id, "category"),
        "by_difficulty": _group(preds, by_id, "difficulty"),
        "avg_output_tokens": sum(p["output_tokens"] for p in preds) / n,
        "latency_p50_s": percentile(lat, 50),
        "latency_p95_s": percentile(lat, 95),
        "wall_time_s": wall_time_s,
        "throughput_qps": n / wall_time_s if wall_time_s > 0 else 0.0,
        "cost_per_1k_usd": gpu_hourly_usd * wall_time_s / 3600 / n * 1000,
        "error_taxonomy": {e: errors.get(e, 0) for e in ERROR_TYPES},
    }
