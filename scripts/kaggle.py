"""Drives the Kaggle side: dataset upload, kernel push, status and output collection.

Needs the kaggle CLI (>= 1.8) with ``KAGGLE_API_TOKEN`` set, and ``KAGGLE_USER`` (your Kaggle username).

    python scripts/kaggle.py dataset          # build wheel + upload/version the private dataset
    python scripts/kaggle.py push 01          # push and run notebooks/01_baselines.ipynb on a T4 x2
    python scripts/kaggle.py status 01
    python scripts/kaggle.py output 01        # download outputs, validate and copy results/*.json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from finreason.evals.metrics import CI_METHOD, bootstrap_ci
from finreason.evals.results import validate_result

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "kaggle" / "_build"
DATASET_SLUG = "indiafinbench"
NOTEBOOKS = {"01": "01_baselines", "02": "02_sft", "03": "03_grpo", "04": "04_serving"}
PARENT = {"02": "01", "03": "02", "04": "03"}


def user() -> str:
    name = os.environ.get("KAGGLE_USER")
    if not name:
        sys.exit("set KAGGLE_USER to your Kaggle username")
    return name


def kernel_slug(key: str) -> str:
    return f"finreason-{NOTEBOOKS[key].replace('_', '-')}"


def kaggle(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    print("$ kaggle", " ".join(args), flush=True)
    return subprocess.run(["kaggle", *args], check=check, text=True, capture_output=True)


def dataset(message: str) -> None:
    out = BUILD / "dataset"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "-q", "-w", str(out), str(ROOT)], check=True)
    for f in (ROOT / "data").glob("*.jsonl"):
        shutil.copy(f, out / f.name)
    meta = {"title": "IndiaFinBench", "id": f"{user()}/{DATASET_SLUG}", "licenses": [{"name": "MIT"}]}
    (out / "dataset-metadata.json").write_text(json.dumps(meta, indent=1))
    exists = kaggle("datasets", "status", f"{user()}/{DATASET_SLUG}", check=False).returncode == 0
    res = kaggle("datasets", "version", "-p", str(out), "-m", message) if exists else kaggle("datasets", "create", "-p", str(out))
    print(res.stdout.strip())


def push(key: str) -> None:
    out = BUILD / key
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    nb = f"{NOTEBOOKS[key]}.ipynb"
    shutil.copy(ROOT / "notebooks" / nb, out / nb)
    meta = {
        "id": f"{user()}/{kernel_slug(key)}",
        "title": kernel_slug(key),
        "code_file": nb,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [f"{user()}/{DATASET_SLUG}"],
        "kernel_sources": [f"{user()}/{kernel_slug(PARENT[key])}"] if key in PARENT else [],
        "competition_sources": [],
    }
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=1))
    # no --accelerator: the default GPU is T4 x2, and the single-T4 queue never started our runs
    print(kaggle("kernels", "push", "-p", str(out)).stdout.strip())


def output(key: str) -> None:
    dest = BUILD / f"{key}_output"
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    kaggle("kernels", "output", f"{user()}/{kernel_slug(key)}", "-p", str(dest), "--force")
    for f in sorted(dest.rglob("results/*.json")):
        doc = json.loads(f.read_text())
        if "metrics" in doc:
            # runs started before CIs existed: add them from the stored per-question predictions
            doc["metrics"].setdefault("accuracy_ci95", bootstrap_ci([p["correct"] for p in doc["predictions"]]))
            doc["metrics"].setdefault("ci_method", CI_METHOD)
            validate_result(doc)
        (ROOT / "results" / f.name).write_text(json.dumps(doc, indent=1, ensure_ascii=False))
        print("collected", f.name)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["dataset", "push", "status", "output"])
    ap.add_argument("notebook", nargs="?", choices=list(NOTEBOOKS))
    ap.add_argument("-m", "--message", default="update")
    args = ap.parse_args()
    if args.action == "dataset":
        dataset(args.message)
    elif not args.notebook:
        ap.error("notebook key required")
    elif args.action == "push":
        push(args.notebook)
    elif args.action == "status":
        print(kaggle("kernels", "status", f"{user()}/{kernel_slug(args.notebook)}").stdout.strip())
    else:
        output(args.notebook)


if __name__ == "__main__":
    main()
