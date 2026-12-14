"""Runs one system on IndiaFinBench and writes a validated results file.

Example:
    python -m finreason.evals.run --system base_small --backend hf \
        --model Qwen/Qwen2.5-1.5B-Instruct --out results/base_small.json
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

from finreason.data.io import load_split
from finreason.evals.backends import Backend, Generation, HFBackend, MockBackend, VLLMBackend
from finreason.evals.metrics import compute_metrics
from finreason.evals.prompts import build_messages, user_prompt
from finreason.evals.results import build_result, save_result
from finreason.evals.scoring import JUDGE_PROMPT, classify_error, is_correct, parse_answer, parse_judge
from finreason.evals.tracking import log_result

DEFAULT_GPU_HOURLY_USD = 0.35


def score(item: dict[str, Any], gen: Generation) -> dict[str, Any]:
    """Scores one generation against its item."""
    pred, valid = parse_answer(gen.text)
    correct = valid and is_correct(pred, item["gold_answer"], item["tolerance"])
    return {
        "id": item["id"],
        "output": gen.text,
        "pred": pred,
        "correct": correct,
        "format_valid": valid,
        "error_type": classify_error(item, gen.text, pred, valid),
        "output_tokens": gen.output_tokens,
        "latency_s": round(gen.latency_s, 4),
    }


def judge_errors(items: list[dict[str, Any]], preds: list[dict[str, Any]], judge: Backend) -> None:
    """Optionally re-tags wrong answers with an LLM judge (keeps the auto tag if the reply is unparseable)."""
    by_id = {it["id"]: it for it in items}
    wrong = [p for p in preds if not p["correct"] and p["error_type"] not in ("format_failure", "refused_or_no_answer")]
    convs = [
        [
            {
                "role": "user",
                "content": JUDGE_PROMPT.format(
                    question=by_id[p["id"]]["question"],
                    context=by_id[p["id"]]["context"],
                    gold=by_id[p["id"]]["gold_answer"],
                    output=p["output"][-2000:],
                ),
            }
        ]
        for p in wrong
    ]
    for p, g in zip(wrong, judge.generate(convs) if convs else [], strict=True):
        p["error_type"] = parse_judge(g.text) or p["error_type"]


def evaluate(
    items: list[dict[str, Any]],
    backend: Backend,
    *,
    system: str,
    model: str,
    split: str,
    hardware: str,
    gpu_hourly_usd: float = DEFAULT_GPU_HOURLY_USD,
    adapter: str | None = None,
    config: dict[str, Any] | None = None,
    judge: Backend | None = None,
    smoke: bool = False,
) -> dict[str, Any]:
    """Generates, scores and aggregates; returns a results document."""
    t0 = time.perf_counter()
    gens = backend.generate([build_messages(it) for it in items])
    wall = time.perf_counter() - t0
    preds = [score(it, g) for it, g in zip(items, gens, strict=True)]
    if judge is not None:
        judge_errors(items, preds, judge)
    metrics = compute_metrics(preds, items, wall, gpu_hourly_usd)
    return build_result(
        system,
        model,
        metrics,
        preds,
        is_smoke=smoke or backend.name == "mock",
        backend=backend.name,
        hardware=hardware,
        split=split,
        adapter=adapter,
        config=config,
    )


def make_backend(args: argparse.Namespace, items: list[dict[str, Any]]) -> Backend:
    """Instantiates the backend selected on the command line."""
    if args.backend == "mock":
        return MockBackend({user_prompt(it): it["gold_answer"] for it in items}, seed=args.system)
    if args.backend == "vllm":
        return VLLMBackend(args.model, args.quantization, args.max_new_tokens, args.batch_size)
    return HFBackend(args.model, args.adapter, args.load_in_4bit, args.max_new_tokens, args.batch_size)


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--system", required=True)
    ap.add_argument("--backend", choices=["mock", "hf", "vllm"], default="hf")
    ap.add_argument("--model", default="mock")
    ap.add_argument("--adapter")
    ap.add_argument("--load-in-4bit", action="store_true")
    ap.add_argument("--quantization", help="vLLM quantization method, e.g. bitsandbytes")
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--split", default="eval")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=768)
    ap.add_argument("--hardware", default="CPU (smoke)")
    ap.add_argument("--gpu-hourly-usd", type=float, default=DEFAULT_GPU_HOURLY_USD)
    ap.add_argument("--judge", action="store_true", help="re-tag wrong answers with the same model as an LLM judge")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-wandb", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="label the run as a smoke test (e.g. tiny random model)")
    args = ap.parse_args()

    items = load_split(args.data, args.split)[: args.limit]
    backend = make_backend(args, items)
    config = {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()}
    doc = evaluate(
        items,
        backend,
        system=args.system,
        model=args.model,
        split=args.split,
        hardware=args.hardware,
        gpu_hourly_usd=args.gpu_hourly_usd,
        adapter=args.adapter,
        config=config,
        judge=backend if args.judge else None,
        smoke=args.smoke,
    )
    save_result(doc, args.out)
    m = doc["metrics"]
    print(f"[{doc['label']}] {args.system}: accuracy={m['accuracy']:.3f} format_valid={m['format_valid_rate']:.3f} n={m['n']}")
    if not args.no_wandb:
        log_result(doc)


if __name__ == "__main__":
    main()
