"""Builds SFT and GRPO training records (FinQA + IndiaFinBench traces)."""

from __future__ import annotations

import json
import random
import re
import urllib.request
from typing import Any

from finreason.evals.prompts import SYSTEM_PROMPT, build_messages
from finreason.evals.scoring import is_correct, parse_answer

FINQA_URL = "https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/train.json"
_OPS = {"add": "+", "subtract": "-", "multiply": "*", "divide": "/"}
_STEP_RE = re.compile(r"(\w+)\(([^,()]+),\s*([^,()]+)\)")


def _arg(token: str, results: list[float]) -> float:
    token = token.strip()
    if token.startswith("#"):
        return results[int(token[1:])]
    if token.startswith("const_"):
        token = token[len("const_") :].replace("m1", "-1")
    return float(token.replace("%", "").replace(",", ""))


def finqa_trace(program: str) -> tuple[list[str], float] | None:
    """Turns a FinQA program such as ``subtract(5829, 5735), divide(#0, 5735)`` into readable steps.

    Args:
        program: The FinQA ``qa.program`` string.

    Returns:
        (step lines, final value), or None for programs using non-arithmetic ops (``greater``, ``table_*``).
    """
    steps, results = [], []
    for i, (op, a, b) in enumerate(_STEP_RE.findall(program)):
        if op not in _OPS:
            return None
        try:
            x, y = _arg(a, results), _arg(b, results)
            val = {"add": x + y, "subtract": x - y, "multiply": x * y, "divide": x / y}[op]
        except (ValueError, IndexError, ZeroDivisionError):
            return None
        results.append(val)
        steps.append(f"Step {i + 1}: {x:g} {_OPS[op]} {y:g} = {val:.6g}")
    return (steps, results[-1]) if results else None


def _table_md(table: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(c.strip() for c in row) + " |" for row in table)


def load_finqa(limit: int, seed: int = 0, url: str = FINQA_URL) -> list[dict[str, Any]]:
    """Downloads FinQA train and converts arithmetic examples into prompt/completion records.

    Args:
        limit: Maximum number of records.
        seed: Shuffle seed.
        url: Source of FinQA ``train.json``.

    Returns:
        Prompt/completion records in TRL conversational format.
    """
    with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 - fixed https URL
        raw = json.load(r)
    random.Random(seed).shuffle(raw)
    out = []
    for ex in raw:
        qa = ex["qa"]
        trace = finqa_trace(qa.get("program", ""))
        if trace is None or not isinstance(qa.get("exe_ans"), (int, float)):
            continue
        steps, value = trace
        if abs(value - qa["exe_ans"]) > 1e-3 * max(1.0, abs(qa["exe_ans"])):
            continue
        context = " ".join(ex["pre_text"])[-1500:] + "\n" + _table_md(ex["table"]) + "\n" + " ".join(ex["post_text"])[:800]
        user = f"{context}\n\nQuestion: {qa['question']}\nUnit of the answer: as in the source (ratios as decimals)"
        out.append(record(user, "\n".join(steps) + f"\nANSWER: {qa['exe_ans']:.6g}"))
        if len(out) >= limit:
            break
    return out


def record(user: str, answer: str) -> dict[str, Any]:
    """One TRL conversational prompt/completion record."""
    return {
        "prompt": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}],
        "completion": [{"role": "assistant", "content": answer}],
    }


def ifb_traces(items: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keeps teacher outputs that are correct and well-formatted (rejection sampling).

    Args:
        items: IndiaFinBench training items.
        predictions: Teacher ``predictions`` from a results file on the same items.

    Returns:
        Prompt/completion records for the correct traces.
    """
    by_id = {it["id"]: it for it in items}
    out = []
    for p in predictions:
        it = by_id.get(p["id"])
        pred, valid = parse_answer(p["output"])
        if it and valid and is_correct(pred, it["gold_answer"], it["tolerance"]):
            msgs = build_messages(it)
            out.append({"prompt": msgs, "completion": [{"role": "assistant", "content": p["output"].strip()}]})
    return out


def grpo_records(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Prompt-only records with the gold answer and tolerance as reward columns."""
    return [{"prompt": build_messages(it), "gold_answer": it["gold_answer"], "tolerance": it["tolerance"], "id": it["id"]} for it in items]
