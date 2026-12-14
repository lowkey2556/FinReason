"""GRPO reward functions and reward-hacking diagnostics."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from finreason.evals.scoring import is_correct, parse_answer

LENGTH_BUDGET_TOKENS = 400
LENGTH_PENALTY_PER_TOKEN = 0.0005
LENGTH_PENALTY_CAP = 0.2
FORMAT_REWARD = 0.2


def _text(completion: Any) -> str:
    return completion[-1]["content"] if isinstance(completion, list) else str(completion)


def correctness_reward(completions: list[Any], gold_answer: list[float], tolerance: list[float], **_: Any) -> list[float]:
    """1.0 when the ANSWER line is within tolerance of gold, else 0.0."""
    out = []
    for c, g, t in zip(completions, gold_answer, tolerance, strict=True):
        pred, valid = parse_answer(_text(c))
        out.append(1.0 if valid and is_correct(pred, g, t) else 0.0)
    return out


def format_reward(completions: list[Any], **_: Any) -> list[float]:
    """Small bonus for ending with a parseable ``ANSWER: <number>`` line."""
    return [FORMAT_REWARD if parse_answer(_text(c))[1] else 0.0 for c in completions]


def length_penalty(completions: list[Any], **_: Any) -> list[float]:
    """Linear penalty for words beyond the budget (a cheap token proxy), capped."""
    out = []
    for c in completions:
        excess = max(0, int(len(_text(c).split()) * 1.3) - LENGTH_BUDGET_TOKENS)
        out.append(-min(LENGTH_PENALTY_CAP, excess * LENGTH_PENALTY_PER_TOKEN))
    return out


def answer_stats(preds: list[float | None]) -> dict[str, float]:
    """Diagnostics for collapse: normalised entropy of answers and share of the most common answer.

    Args:
        preds: Parsed answers on a fixed probe set (None for unparseable).

    Returns:
        ``answer_entropy`` in [0, 1] (1 = all distinct) and ``constant_answer_frac``.
    """
    keys = ["none" if p is None else f"{p:.4g}" for p in preds]
    counts = Counter(keys)
    n = len(keys)
    ent = -sum(c / n * math.log(c / n) for c in counts.values())
    return {
        "answer_entropy": ent / math.log(n) if n > 1 else 0.0,
        "constant_answer_frac": counts.most_common(1)[0][1] / n if n else 0.0,
    }
