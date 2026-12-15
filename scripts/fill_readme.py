"""Fills the README results table and resume bullets from REAL results files only.

Sections between ``<!-- RESULTS:START -->``/``<!-- RESULTS:END -->`` and
``<!-- BULLETS:START -->``/``<!-- BULLETS:END -->`` are regenerated. A bullet whose
placeholders have no real result keeps its ``{placeholder}`` text and is marked pending,
so nothing is ever invented.
"""

from __future__ import annotations

import re
import string
import sys

from results_io import FRIENDLY, ROOT, SYSTEMS, load_results

README = ROOT / "README.md"
LABELS = {
    "base_small": "Qwen2.5-1.5B-Instruct (no tuning)",
    "base_large": "Qwen2.5-7B-Instruct, 4-bit",
    "sft_small": "1.5B + LoRA SFT",
    "grpo_small": "1.5B + SFT + GRPO",
    "agent_small_mcp": "1.5B + MCP calculator tools",
    "grpo_small_int4": "GRPO model, 4-bit serving",
    "grpo_small_fp16_serving": "GRPO model, fp16 serving",
}
# Serving runs can fall back from vLLM to transformers, so the table names the backend each run used.
BACKEND = {"vllm": " (vLLM)", "hf": " (transformers)"}
BULLETS = [
    "Built IndiaFinBench, a 440-question Indian tax and finance benchmark (GST, TDS, income tax, Ind AS) with "
    "programmatically verified gold answers and rules frozen to official CBIC and Income Tax Department sources.",
    "Post-trained Qwen2.5-1.5B with LoRA SFT + GRPO, lifting accuracy from {base_small_acc} to {grpo_small_acc} "
    "({grpo_delta_pts} pts) versus {base_large_acc} for a 7B model.",
    "Compared post-training with tool use: the same 1.5B model calling an MCP calculator scored {agent_acc}.",
    "Served the tuned model with 4-bit weights at {int4_acc} accuracy, {int4_p50} p50 latency and an estimated "
    "{int4_cost} per 1k questions on a T4.",
]


def values(res: dict) -> dict[str, str]:
    """Placeholder values computable from the real results present."""
    v: dict[str, str] = {}

    def acc(s: str) -> float | None:
        return res[s]["metrics"]["accuracy"] if s in res else None

    for key, sys_id in [
        ("base_small_acc", "base_small"),
        ("grpo_small_acc", "grpo_small"),
        ("base_large_acc", "base_large"),
        ("agent_acc", "agent_small_mcp"),
        ("int4_acc", "grpo_small_int4"),
    ]:
        if (a := acc(sys_id)) is not None:
            v[key] = f"{a:.1%}"
    if acc("grpo_small") is not None and acc("base_small") is not None:
        v["grpo_delta_pts"] = f"{(acc('grpo_small') - acc('base_small')) * 100:+.1f}"
    if "grpo_small_int4" in res:
        m = res["grpo_small_int4"]["metrics"]
        v["int4_p50"] = f"{m['latency_p50_s']:.1f} s"
        v["int4_cost"] = f"${m['cost_per_1k_usd']:.2f}"
    return v


def table(res: dict) -> str:
    rows = [
        "| Model | What it is | Accuracy (95% CI) | Format valid | Avg tokens | p50 latency | Cost / 1k Q |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in SYSTEMS:
        if s in res:
            m = res[s]["metrics"]
            lo, hi = m.get("accuracy_ci95") or (m["accuracy"], m["accuracy"])
            label = LABELS[s] + (BACKEND.get(res[s].get("backend"), "") if s.startswith("grpo_small_") else "")
            rows.append(
                f"| {FRIENDLY[s]}<br><sub>`{s}`</sub> | {label} | **{m['accuracy']:.1%}** ({lo:.1%}–{hi:.1%}) "
                f"| {m['format_valid_rate']:.1%} | {m['avg_output_tokens']:.0f} "
                f"| {m['latency_p50_s']:.1f} s | ${m['cost_per_1k_usd']:.3f} |"
            )
        else:
            rows.append(f"| {FRIENDLY[s]}<br><sub>`{s}`</sub> | {LABELS[s]} | Not run yet | | | | |")
    note = (
        "<sub>Eval set: 100 templated test questions + 40 handcrafted hard ones. Cost = assumed T4 price x "
        "measured wall time (see `pricing_assumption` in each results file). 95% CI: percentile bootstrap over questions, "
        "1,000 resamples, fixed seed 2025.</sub>"
    )
    return "\n".join(rows) + "\n\n" + note


def bullets(v: dict[str, str]) -> str:
    out = []
    for b in BULLETS:
        needed = {f for _, f, _, _ in string.Formatter().parse(b) if f}
        out.append(f"- {b.format(**v)}" if needed <= v.keys() else f"- {b} *(pending real results)*")
    return "\n".join(out)


def replace(text: str, tag: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- {tag}:START -->\n).*?(\n?<!-- {tag}:END -->)", re.DOTALL)
    if not pattern.search(text):
        sys.exit(f"README is missing the {tag} markers")
    return pattern.sub(lambda m: m.group(1) + body + "\n<!-- " + tag + ":END -->", text)


def main() -> None:
    res = load_results(include_smoke=False)
    text = README.read_text()
    text = replace(text, "RESULTS", table(res))
    text = replace(text, "BULLETS", bullets(values(res)))
    README.write_text(text)
    print(f"README filled from {len(res)} real results file(s): {sorted(res)}")


if __name__ == "__main__":
    main()
