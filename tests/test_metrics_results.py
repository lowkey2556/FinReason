import json
from pathlib import Path

import jsonschema
import pytest

from finreason.data.io import load_split
from finreason.evals.backends import MockBackend
from finreason.evals.metrics import percentile
from finreason.evals.prompts import user_prompt
from finreason.evals.results import SMOKE_LABEL, validate_result
from finreason.evals.run import evaluate

ROOT = Path(__file__).resolve().parents[1]


def test_percentile():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([5], 95) == 5


def test_schema_copies_identical():
    pkg = ROOT / "src/finreason/evals/results_schema.json"
    assert json.loads(pkg.read_text()) == json.loads((ROOT / "results/schema.json").read_text())


def test_mock_run_is_labelled_and_valid():
    items = load_split(ROOT / "data", "eval")[:20]
    backend = MockBackend({user_prompt(it): it["gold_answer"] for it in items}, seed="t")
    doc = evaluate(items, backend, system="base_small", model="mock", split="eval", hardware="cpu")
    validate_result(doc)
    assert doc["is_smoke"] and doc["label"] == SMOKE_LABEL
    m = doc["metrics"]
    assert m["n"] == 20 and 0 <= m["accuracy"] <= 1
    assert sum(m["error_taxonomy"].values()) == sum(not p["correct"] for p in doc["predictions"])
    assert sum(v["n"] for v in m["by_category"].values()) == 20


def test_smoke_label_cannot_be_dropped():
    items = load_split(ROOT / "data", "eval")[:3]
    doc = evaluate(
        items,
        MockBackend({user_prompt(it): it["gold_answer"] for it in items}),
        system="base_small",
        model="mock",
        split="eval",
        hardware="cpu",
    )
    doc["label"] = "Real run"
    with pytest.raises(jsonschema.ValidationError):
        validate_result(doc)


def test_bootstrap_ci_is_reproducible_and_brackets_accuracy():
    from finreason.evals.metrics import bootstrap_ci

    flags = [True] * 70 + [False] * 30
    lo, hi = bootstrap_ci(flags)
    assert bootstrap_ci(flags) == [lo, hi]
    assert lo < 0.7 < hi
    assert 0.05 < hi - lo < 0.25
    assert bootstrap_ci([True] * 10) == [1.0, 1.0]
