"""Evaluates the small model with MCP tools (system ``agent_small_mcp``).

Example:
    python -m finreason.agent.run --backend hf --model Qwen/Qwen2.5-1.5B-Instruct --out results/agent_small_mcp.json
"""

from __future__ import annotations

import argparse
import asyncio
import time
from pathlib import Path
from typing import Any

from finreason.agent.loop import MAX_TOOL_CALLS, mcp_tools, run_agent
from finreason.data.io import load_split
from finreason.evals.backends import HFBackend, MockBackend
from finreason.evals.metrics import compute_metrics
from finreason.evals.prompts import user_prompt
from finreason.evals.results import build_result, save_result
from finreason.evals.run import DEFAULT_GPU_HOURLY_USD, score
from finreason.evals.tracking import log_result


async def evaluate_agent(args: argparse.Namespace) -> dict[str, Any]:
    """Runs the agent over the split and builds a results document."""
    items = load_split(args.data, args.split)[: args.limit]
    if args.backend == "mock":
        backend = MockBackend({user_prompt(it): it["gold_answer"] for it in items}, seed="agent")
    else:
        backend = HFBackend(args.model, None, False, args.max_new_tokens, args.batch_size)
    async with mcp_tools() as (specs, call):
        t0 = time.perf_counter()
        outputs = await run_agent(items, backend, specs, call, args.max_tool_calls)
        wall = time.perf_counter() - t0
    preds = []
    for it, (gen, log) in zip(items, outputs, strict=True):
        p = score(it, gen)
        p["tool_calls"] = log
        preds.append(p)
    metrics = compute_metrics(preds, items, wall, args.gpu_hourly_usd)
    metrics["avg_tool_calls"] = sum(len(p["tool_calls"]) for p in preds) / len(preds)
    return build_result(
        "agent_small_mcp",
        args.model,
        metrics,
        preds,
        is_smoke=args.backend == "mock",
        backend=f"{backend.name}+mcp",
        hardware=args.hardware,
        split=args.split,
        config={k: str(v) for k, v in vars(args).items()},
    )


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backend", choices=["mock", "hf"], default="hf")
    ap.add_argument("--model", default="mock")
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--split", default="eval")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--max-tool-calls", type=int, default=MAX_TOOL_CALLS)
    ap.add_argument("--hardware", default="CPU (smoke)")
    ap.add_argument("--gpu-hourly-usd", type=float, default=DEFAULT_GPU_HOURLY_USD)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-wandb", action="store_true")
    args = ap.parse_args()
    doc = asyncio.run(evaluate_agent(args))
    save_result(doc, args.out)
    m = doc["metrics"]
    print(f"[{doc['label']}] agent_small_mcp: accuracy={m['accuracy']:.3f} avg_tool_calls={m['avg_tool_calls']:.2f}")
    if not args.no_wandb:
        log_result(doc)


if __name__ == "__main__":
    main()
