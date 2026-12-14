"""Building, validating and saving results files (``results/schema.json``)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema

SMOKE_LABEL = "SMOKE TEST — mock model, not a real result"
REAL_LABEL = "Real run"
PRICING_ASSUMPTION = (
    "Cost = assumed accelerator price x measured wall time. The price is an assumption passed with "
    "--gpu-hourly-usd (default USD 0.35 per T4 GPU-hour; check current rates at "
    "https://cloud.google.com/products/compute/gpus-pricing). GPU time only, excludes CPU/RAM/storage."
)


def load_schema() -> dict[str, Any]:
    """Loads the results JSON schema bundled with the package."""
    return json.loads(resources.files("finreason.evals").joinpath("results_schema.json").read_text())


def build_result(
    system: str,
    model: str,
    metrics: dict[str, Any],
    predictions: list[dict[str, Any]],
    *,
    is_smoke: bool,
    backend: str,
    hardware: str,
    split: str,
    adapter: str | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assembles a results document; smoke runs are labelled so they can never pass as real."""
    return {
        "schema_version": "1.0",
        "system": system,
        "is_smoke": is_smoke,
        "label": SMOKE_LABEL if is_smoke else REAL_LABEL,
        "model": model,
        "adapter": adapter,
        "backend": backend,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hardware": hardware,
        "split": split,
        "config": config or {},
        "pricing_assumption": PRICING_ASSUMPTION,
        "metrics": metrics,
        "predictions": predictions,
    }


def validate_result(doc: dict[str, Any]) -> None:
    """Raises ``jsonschema.ValidationError`` if ``doc`` does not match the schema."""
    jsonschema.validate(doc, load_schema())
    if doc["is_smoke"] != (doc["label"] == SMOKE_LABEL):
        raise jsonschema.ValidationError("smoke flag and label disagree")


def save_result(doc: dict[str, Any], path: Path) -> None:
    """Validates and writes a results file."""
    validate_result(doc)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
