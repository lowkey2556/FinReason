"""Loading IndiaFinBench splits and the item JSON schema."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from finreason.data.templates import CATEGORIES

DIFFICULTIES = ["easy", "med", "hard"]
SPLIT_FILES = {"train": "train.jsonl", "val": "val.jsonl", "test": "test.jsonl", "handcrafted": "handcrafted.jsonl"}

ITEM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "id",
        "category",
        "difficulty",
        "question",
        "context",
        "gold_answer",
        "unit",
        "tolerance",
        "rule_version",
        "source_url",
    ],
    "properties": {
        "id": {"type": "string", "pattern": "^ifb-"},
        "category": {"enum": CATEGORIES},
        "difficulty": {"enum": DIFFICULTIES},
        "question": {"type": "string", "minLength": 10},
        "context": {"type": "string", "minLength": 10},
        "gold_answer": {"type": "number"},
        "unit": {"enum": ["INR", "%", "ratio", "days"]},
        "tolerance": {"type": "number", "exclusiveMinimum": 0, "maximum": 0.05},
        "rule_version": {"type": "string"},
        "source_url": {"type": "string"},
    },
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Reads a JSON-lines file."""
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_split(data_dir: Path, split: str) -> list[dict[str, Any]]:
    """Loads a split; ``"eval"`` is the 100 templated test items plus the 40 handcrafted ones.

    Args:
        data_dir: Directory holding the JSONL files.
        split: One of train, val, test, handcrafted, eval.

    Returns:
        The list of items.
    """
    if split == "eval":
        return load_split(data_dir, "test") + load_split(data_dir, "handcrafted")
    return read_jsonl(Path(data_dir) / SPLIT_FILES[split])
