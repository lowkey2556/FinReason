import subprocess
import sys
from pathlib import Path

import pytest

from finreason.data import rules
from finreason.data.generate import generate, largest_remainder
from finreason.data.templates import TEMPLATES, inr

ROOT = Path(__file__).resolve().parents[1]


def test_validator_passes():
    r = subprocess.run([sys.executable, "scripts/validate_dataset.py"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_generation_is_deterministic():
    a, b = generate(7), generate(7)
    assert [x["id"] for x in a["test"]] == [x["id"] for x in b["test"]]
    assert {k: len(v) for k, v in a.items()} == {"train": 250, "val": 50, "test": 100}


def test_largest_remainder_sums():
    assert sum(largest_remainder(100, {"a": 50, "b": 50, "c": 50}).values()) == 100


@pytest.mark.parametrize(
    ("taxable", "regime", "expected"),
    [
        (1_200_000, "new", 0.0),  # full 87A rebate
        (1_215_000, "new", 15_000 * 1.04),  # marginal relief
        (2_455_000, "new", (300_000 + 55_000 * 0.30) * 1.04),
        (500_000, "old", 0.0),
        (1_090_000, "old", (12_500 + 100_000 + 27_000) * 1.04),
    ],
)
def test_income_tax(taxable, regime, expected):
    assert rules.income_tax(taxable, regime) == pytest.approx(expected)


def test_inr_grouping():
    assert inr(1234567) == "Rs 12,34,567"
    assert inr(999.5) == "Rs 999.50"


def test_every_template_renders():
    import random

    rng = random.Random(0)
    for t in TEMPLATES.values():
        p = t.sample(rng)
        q, c = t.render(p, rng)
        assert q and c and isinstance(t.solve(p), float | int)
