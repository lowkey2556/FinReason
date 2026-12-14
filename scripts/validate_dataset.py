"""Validates IndiaFinBench: schema, recomputed gold answers, duplicates and split leakage.

Exits non-zero on any failure. Usage: ``python scripts/validate_dataset.py [--data data]``.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import Counter
from pathlib import Path

import jsonschema

from finreason.agent.calculator import calculate
from finreason.data.io import ITEM_SCHEMA, load_split
from finreason.data.templates import TEMPLATES, worked_solution

EXPECTED = {"train": 250, "val": 50, "test": 100, "handcrafted": 40}


def recompute(item: dict) -> float:
    if item["template"] == "handcrafted":
        return calculate(item["check_expr"])
    return TEMPLATES[item["template"]].solve(item["params"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data"))
    args = ap.parse_args()
    errors: list[str] = []
    splits = {s: load_split(args.data, s) for s in EXPECTED}

    for split, n in EXPECTED.items():
        if len(splits[split]) != n:
            errors.append(f"{split}: expected {n} items, found {len(splits[split])}")
    for items in splits.values():
        for it in items:
            try:
                jsonschema.validate(it, ITEM_SCHEMA)
            except jsonschema.ValidationError as e:
                errors.append(f"{it.get('id')}: schema: {e.message}")
                continue
            got = recompute(it)
            if not math.isclose(got, it["gold_answer"], rel_tol=1e-6, abs_tol=1e-3):
                errors.append(f"{it['id']}: gold {it['gold_answer']} != recomputed {got}")
            if it["template"] != "handcrafted" and it.get("steps") != worked_solution(it["template"], it["params"]):
                errors.append(f"{it['id']}: worked solution steps are missing or stale")
            elif it["template"] != "handcrafted" and not math.isclose(it["steps"][-1]["value"], it["gold_answer"], abs_tol=1e-3):
                errors.append(f"{it['id']}: last worked step does not equal the gold answer")
            if it["template"] == "handcrafted" and not it.get("solution"):
                errors.append(f"{it['id']}: handcrafted item has no worked solution")

    everything = [it for items in splits.values() for it in items]
    for key, count in Counter(it["id"] for it in everything).items():
        if count > 1:
            errors.append(f"duplicate id {key}")
    texts = Counter(it["question"] + "\n" + it["context"] for it in everything)
    errors += [f"duplicate question text: {t[:60]!r}" for t, c in texts.items() if c > 1]
    train_texts = {it["context"] for it in splits["train"] + splits["val"]}
    leaks = [it["id"] for it in splits["test"] + splits["handcrafted"] if it["context"] in train_texts]
    errors += [f"train/test leakage: {i}" for i in leaks]

    cats = Counter(it["category"] for it in splits["test"] + splits["handcrafted"])
    print(f"items: {len(everything)} | eval set by category: {dict(sorted(cats.items()))}")
    if errors:
        print(f"FAILED with {len(errors)} errors:")
        print("\n".join(f"  - {e}" for e in errors[:50]))
        return 1
    print("OK: schema, gold answers, duplicates and leakage checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
