"""Generates the templated part of IndiaFinBench and writes stratified splits."""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

from finreason.data import rules
from finreason.data.templates import CATEGORIES, TEMPLATES, worked_solution

SEED = 2025
PER_CATEGORY = 50
SPLIT_SIZES = {"test": 100, "val": 50}  # train gets the remainder (250)


def make_item(name: str, rng: random.Random, idx: int) -> dict[str, Any]:
    """Samples one item from template ``name``."""
    t = TEMPLATES[name]
    params = t.sample(rng)
    question, context = t.render(params, rng)
    return {
        "id": f"ifb-{t.category}-{idx:03d}",
        "category": t.category,
        "difficulty": t.difficulty,
        "question": question,
        "context": context,
        "gold_answer": round(t.solve(params), 4),
        "unit": t.unit,
        "tolerance": t.tolerance,
        "rule_version": rules.RULE_VERSION,
        "source_url": rules.SOURCES[t.source_key],
        "template": name,
        "params": params,
        "steps": worked_solution(name, params),
    }


def largest_remainder(total: int, weights: dict[str, int]) -> dict[str, int]:
    """Splits ``total`` across keys in proportion to ``weights`` (exact sum)."""
    denom = sum(weights.values())
    raw = {k: total * w / denom for k, w in weights.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: (raw[k] - out[k], k), reverse=True)[: total - sum(out.values())]:
        out[k] += 1
    return out


def generate(seed: int = SEED) -> dict[str, list[dict[str, Any]]]:
    """Builds all templated items and returns them keyed by split."""
    rng = random.Random(seed)
    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen: set[str] = set()
    for cat in CATEGORIES:
        names = sorted(n for n, t in TEMPLATES.items() if t.category == cat)
        i = 0
        while len(by_cat[cat]) < PER_CATEGORY:
            item = make_item(names[i % len(names)], rng, len(by_cat[cat]))
            i += 1
            key = item["question"] + item["context"]
            if key not in seen:
                seen.add(key)
                by_cat[cat].append(item)

    sizes = {cat: len(v) for cat, v in by_cat.items()}
    quotas = {s: largest_remainder(n, sizes) for s, n in SPLIT_SIZES.items()}
    splits: dict[str, list[dict[str, Any]]] = {"train": [], "val": [], "test": []}
    for cat in CATEGORIES:
        items = by_cat[cat][:]
        rng.shuffle(items)
        nt, nv = quotas["test"][cat], quotas["val"][cat]
        splits["test"] += items[:nt]
        splits["val"] += items[nt : nt + nv]
        splits["train"] += items[nt + nv :]
    return splits


def write_jsonl(path: Path, items: list[dict[str, Any]]) -> None:
    """Writes items as JSON lines."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")


def main() -> None:
    """CLI entry point: ``python -m finreason.data.generate --out data``."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("data"))
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    for split, items in generate(args.seed).items():
        write_jsonl(args.out / f"{split}.jsonl", items)
        print(f"{split}: {len(items)} items -> {args.out / f'{split}.jsonl'}")


if __name__ == "__main__":
    main()
