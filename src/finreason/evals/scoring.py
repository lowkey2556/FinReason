"""Answer parsing, tolerance matching and the error taxonomy."""

from __future__ import annotations

import math
import re
from typing import Any

ANSWER_RE = re.compile(r"ANSWER\s*[:=]\s*(.+)", re.IGNORECASE)
NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?|-?\.\d+")
REFUSAL_RE = re.compile(r"\b(cannot|can't|unable to|not possible|insufficient information|I'm sorry)\b", re.IGNORECASE)

ERROR_TYPES = [
    "wrong_extraction",
    "wrong_formula_or_rule",
    "arithmetic_slip",
    "format_failure",
    "refused_or_no_answer",
]


def to_number(s: str) -> float | None:
    """Parses the first number in ``s``, accepting Indian/Western digit grouping.

    Args:
        s: Text such as ``"Rs 1,23,456.50"`` or ``"17.5%"``.

    Returns:
        The number, or None if there is none.
    """
    m = NUMBER_RE.search(s.replace("₹", " "))
    if not m:
        return None
    try:
        return float(m.group().replace(",", ""))
    except ValueError:
        return None


def parse_answer(text: str) -> tuple[float | None, bool]:
    """Extracts the final answer from a completion.

    Args:
        text: Model output that should end with ``ANSWER: <number>``.

    Returns:
        (value, format_valid). ``format_valid`` is True only when an ``ANSWER:`` line holds a number.
        Without one, value is the last number in the text (used for error tagging, never for accuracy).
    """
    matches = ANSWER_RE.findall(text or "")
    if matches:
        value = to_number(matches[-1])
        if value is not None:
            return value, True
    nums = NUMBER_RE.findall(text or "")
    return (float(nums[-1].replace(",", "")) if nums else None), False


def is_correct(pred: float | None, gold: float, tolerance: float) -> bool:
    """Relative-tolerance match (absolute floor of ``tolerance`` when gold is 0)."""
    if pred is None or not math.isfinite(pred):
        return False
    return abs(pred - gold) <= tolerance * max(abs(gold), 1.0)


def _input_numbers(item: dict[str, Any]) -> list[float]:
    nums = NUMBER_RE.findall(item["question"] + " " + item["context"])
    return [float(n.replace(",", "")) for n in nums if n.replace(",", "").replace(".", "").replace("-", "")]


def classify_error(item: dict[str, Any], text: str, pred: float | None, format_valid: bool) -> str | None:
    """Auto-tags a wrong answer with one taxonomy label (None when correct).

    Heuristics, applied in order: empty/refusal -> refused_or_no_answer; no ANSWER line ->
    format_failure; answer copied from an input number -> wrong_extraction; within 2% of gold or
    off by a power of ten -> arithmetic_slip; anything else -> wrong_formula_or_rule.

    Args:
        item: The benchmark item.
        text: Raw model output.
        pred: Parsed prediction.
        format_valid: Whether the output had a valid ANSWER line.

    Returns:
        An entry of ``ERROR_TYPES`` or None.
    """
    gold = item["gold_answer"]
    if format_valid and is_correct(pred, gold, item["tolerance"]):
        return None
    if not (text or "").strip() or (pred is None) or (not format_valid and REFUSAL_RE.search(text)):
        return "refused_or_no_answer"
    if not format_valid:
        return "format_failure"
    assert pred is not None
    if any(math.isclose(pred, n, rel_tol=1e-9) for n in _input_numbers(item)) and not math.isclose(pred, gold):
        return "wrong_extraction"
    if gold != 0 and pred != 0:
        rel = abs(pred - gold) / abs(gold)
        ratio = abs(pred / gold)
        if rel <= 0.02 or any(math.isclose(ratio, 10.0**k, rel_tol=0.01) for k in (-3, -2, -1, 1, 2, 3)):
            return "arithmetic_slip"
    return "wrong_formula_or_rule"


JUDGE_PROMPT = """You are grading a wrong answer to a finance question. Pick exactly one error type:
wrong_extraction (used a wrong number from the question), wrong_formula_or_rule (wrong method or tax rule),
arithmetic_slip (right method, calculation mistake), format_failure, refused_or_no_answer.

Question: {question}
Context: {context}
Gold answer: {gold}
Model output: {output}

Reply with only the error type."""


def parse_judge(text: str) -> str | None:
    """Maps an LLM judge reply to an error type (None if unparseable)."""
    low = text.lower()
    return next((e for e in ERROR_TYPES if e in low), None)
