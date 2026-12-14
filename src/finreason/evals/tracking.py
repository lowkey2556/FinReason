"""Weights & Biases (+ Weave) logging; offline mode when no API key is set."""

from __future__ import annotations

import os
from typing import Any


def log_result(doc: dict[str, Any], project: str = "finreason") -> None:
    """Logs a results document to W&B.

    Uses ``mode="offline"`` when ``WANDB_API_KEY`` is unset, so runs are kept locally under
    ``wandb/`` and can be synced later with ``wandb sync``. Weave tracing is only initialised
    when a key is present, because it needs the hosted service.

    Args:
        doc: A results document from ``finreason.evals.results.build_result``.
        project: W&B project name.
    """
    try:
        import wandb
    except ImportError:
        print("wandb not installed; skipping experiment logging")
        return
    online = bool(os.environ.get("WANDB_API_KEY"))
    m = doc["metrics"]
    run = wandb.init(
        project=project,
        name=doc["system"],
        mode="online" if online else "offline",
        config={**doc.get("config", {}), "model": doc["model"], "is_smoke": doc["is_smoke"]},
        tags=["smoke"] if doc["is_smoke"] else ["real"],
    )
    run.log({k: v for k, v in m.items() if isinstance(v, (int, float))})
    run.log({f"accuracy/{c}": v["accuracy"] for c, v in m["by_category"].items()})
    table = wandb.Table(columns=["id", "correct", "pred", "error_type", "output"])
    for p in doc["predictions"]:
        table.add_data(p["id"], p["correct"], p["pred"], p["error_type"], p["output"][:2000])
    run.log({"predictions": table})
    if online:
        import weave

        weave.init(project)
        weave.publish({"system": doc["system"], "metrics": m}, name=f"{doc['system']}-metrics")
    run.finish()
