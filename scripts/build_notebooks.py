"""Generates the four Kaggle notebooks in notebooks/ (outputs cleared).

The notebooks stay thin: each cell calls a ``finreason`` CLI, so the logic is tested locally and
the notebooks only orchestrate. Re-run after editing: ``python scripts/build_notebooks.py``.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "notebooks"

SETUP = r'''import contextlib
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path("/kaggle/working")
DATA, RESULTS, OUTPUTS = WORK / "data", WORK / "results", WORK / "outputs"
for d in (DATA, RESULTS, OUTPUTS):
    d.mkdir(parents=True, exist_ok=True)


def find(pattern: str) -> list[str]:
    """Finds files in attached Kaggle inputs (datasets and previous notebooks' outputs)."""
    hits = sorted(glob.glob(f"/kaggle/input/**/{pattern}", recursive=True))
    if not hits:
        raise FileNotFoundError(f"{pattern} not found under /kaggle/input")
    return hits


for name in ("train.jsonl", "val.jsonl", "test.jsonl", "handcrafted.jsonl"):
    shutil.copy(find(name)[0], DATA / name)
wheel = find("finreason-*.whl")[-1]
subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"{wheel}[train,track]", *EXTRA_PIP], check=True)
# Kaggle ships torchao 0.10, which recent peft rejects at LoRA setup; nothing here uses torchao.
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=False)

# Optional secrets (Add-ons -> Secrets). Without them W&B runs offline and HF push is skipped.
try:
    from kaggle_secrets import UserSecretsClient

    for key in ("HF_TOKEN", "WANDB_API_KEY"):
        with contextlib.suppress(Exception):
            os.environ[key] = UserSecretsClient().get_secret(key)
except ImportError:
    pass
if not os.environ.get("WANDB_API_KEY"):
    os.environ["WANDB_MODE"] = "offline"
print("W&B mode:", os.environ.get("WANDB_MODE", "online"), "| HF push:", bool(os.environ.get("HF_TOKEN")))


def run(*args: str, gpu: str = "0") -> None:
    """Runs a finreason module on one GPU (one process per GPU avoids DataParallel)."""
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": gpu, "PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false"}
    print("$ python -m", " ".join(args), f"[GPU {gpu}]", flush=True)
    subprocess.run([sys.executable, "-m", *args], check=True, env=env, cwd=WORK)


def summary() -> None:
    """Prints headline metrics for every results file produced so far."""
    for f in sorted(RESULTS.glob("*.json")):
        doc = json.loads(f.read_text())
        if "metrics" in doc:
            m = doc["metrics"]
            print(f"{doc['system']:<26} acc={m['accuracy']:.3f} fmt={m['format_valid_rate']:.3f} "
                  f"tok={m['avg_output_tokens']:.0f} p50={m['latency_p50_s']:.1f}s cost/1k=${m['cost_per_1k_usd']:.3f}")
'''

COMMON_ARGS = '"--data", str(DATA), "--hardware", HARDWARE, "--gpu-hourly-usd", str(GPU_HOURLY_USD)'

HF_PUSH = r"""if os.environ.get("HF_TOKEN"):
    from huggingface_hub import HfApi

    api = HfApi(token=os.environ["HF_TOKEN"])
    repo = f"{api.whoami()['name']}/{HF_REPO_NAME}"
    api.create_repo(repo, private=True, exist_ok=True)
    api.upload_folder(folder_path=str(ADAPTER_DIR), repo_id=repo)
    print("pushed adapter to", repo)
else:
    print("HF_TOKEN not set: skipping Hub push (adapter is in this notebook's output).")
"""


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip().splitlines(keepends=True)}


def code(text: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": text.strip().splitlines(keepends=True)}


def header(title: str, purpose: str, runtime: str, toc: list[str]) -> dict:
    items = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(toc))
    return md(
        f"# {title}\n\n{purpose}\n\n**Runs on:** Kaggle T4 x2, {runtime}. Internet on. "
        "Inputs: the `indiafinbench` dataset (JSONL splits + `finreason` wheel)"
        f"{' and the previous notebook output' if '01' not in title else ''}.\n\n## Contents\n{items}"
    )


def notebook(cells: list[dict]) -> dict:
    for i, c in enumerate(cells):
        c["id"] = f"cell-{i:02d}"
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def nb01() -> dict:
    return notebook(
        [
            header(
                "01 · Baselines: base_small, base_large and the MCP agent",
                "Evaluates the untuned small model, the larger model in 4-bit, and the small model with MCP "
                "calculator tools on the 140-question IndiaFinBench eval set. The large model also answers the "
                "train split; its correct answers become SFT traces for notebook 02 (rejection sampling).",
                "~1.5-2.5 h",
                ["Config", "Setup", "base_small (GPU 0) and base_large + teacher traces (GPU 1) in parallel", "agent_small_mcp", "Summary"],
            ),
            md("## 1. Config"),
            code(
                'SMALL_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"\nLARGE_MODEL = "Qwen/Qwen2.5-7B-Instruct"\n'
                "MAX_NEW_TOKENS = 768\nBATCH_SMALL, BATCH_LARGE = 16, 8\n"
                'HARDWARE = "Kaggle T4 (1 GPU per run)"\nGPU_HOURLY_USD = 0.35  # assumption, see results pricing_assumption\n'
                "EXTRA_PIP = []"
            ),
            md("## 2. Setup"),
            code(SETUP),
            md("## 3. base_small and base_large (+ teacher traces on train)"),
            code(
                "from concurrent.futures import ThreadPoolExecutor\n\n\n"
                "def small():\n"
                f'    run("finreason.evals.run", "--system", "base_small", "--model", SMALL_MODEL, {COMMON_ARGS},\n'
                '        "--batch-size", str(BATCH_SMALL), "--max-new-tokens", str(MAX_NEW_TOKENS), "--out", str(RESULTS / "base_small.json"), gpu="0")\n\n'
                "def large():\n"
                f'    common = ["--model", LARGE_MODEL, "--load-in-4bit", {COMMON_ARGS}, "--batch-size", str(BATCH_LARGE), "--max-new-tokens", str(MAX_NEW_TOKENS)]\n'
                '    run("finreason.evals.run", "--system", "base_large", *common, "--out", str(RESULTS / "base_large.json"), gpu="1")\n'
                '    run("finreason.evals.run", "--system", "base_large", "--split", "train", *common, "--no-wandb",\n'
                '        "--out", str(OUTPUTS / "teacher_train.json"), gpu="1")\n\n'
                "with ThreadPoolExecutor(2) as pool:\n"
                "    for f in [pool.submit(small), pool.submit(large)]:\n"
                "        f.result()\n"
                "summary()"
            ),
            md("## 4. agent_small_mcp\nThe small model calls the MCP server's `calculator` and `gst_split` tools (max 5 calls)."),
            code(
                f'run("finreason.agent.run", "--backend", "hf", "--model", SMALL_MODEL, {COMMON_ARGS},\n'
                '    "--batch-size", str(BATCH_SMALL), "--max-new-tokens", "512", "--out", str(RESULTS / "agent_small_mcp.json"), gpu="0")'
            ),
            md("## 5. Summary"),
            code("summary()"),
        ]
    )


def nb02() -> dict:
    return notebook(
        [
            header(
                "02 · LoRA SFT on FinQA + IndiaFinBench traces",
                "Fine-tunes the small model with LoRA on arithmetic FinQA examples (downloaded here) plus the "
                "teacher's correct IndiaFinBench train traces from notebook 01, then evaluates `sft_small`.",
                "~1-1.5 h",
                ["Config", "Setup", "Train", "Evaluate sft_small", "Push adapter (optional)", "Summary"],
            ),
            md("## 1. Config"),
            code(
                'SMALL_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"\nFINQA_EXAMPLES = 1200\nEPOCHS = 2\nLR = 2e-4\n'
                "BATCH_SIZE, GRAD_ACCUM, MAX_LENGTH = 4, 4, 1536\nMAX_NEW_TOKENS = 768\n"
                'HARDWARE = "Kaggle T4 (1 GPU per run)"\nGPU_HOURLY_USD = 0.35\nHF_REPO_NAME = "finreason-qwen2.5-1.5b-sft-lora"\n'
                "EXTRA_PIP = []"
            ),
            md("## 2. Setup"),
            code(
                SETUP
                + '\nTEACHER = find("teacher_train.json")[0]\nADAPTER_DIR = OUTPUTS / "sft_adapter"\nprint("teacher traces:", TEACHER)'
            ),
            md("## 3. Train"),
            code(
                'run("finreason.train.sft", "--model", SMALL_MODEL, "--data", str(DATA), "--teacher", TEACHER,\n'
                '    "--finqa", str(FINQA_EXAMPLES), "--epochs", str(EPOCHS), "--lr", str(LR), "--batch-size", str(BATCH_SIZE),\n'
                '    "--grad-accum", str(GRAD_ACCUM), "--max-length", str(MAX_LENGTH), "--out", str(ADAPTER_DIR))\n'
                'print(json.loads((ADAPTER_DIR / "sft_stats.json").read_text())["n_records"], "training records")'
            ),
            md("## 4. Evaluate sft_small"),
            code(
                f'run("finreason.evals.run", "--system", "sft_small", "--model", SMALL_MODEL, "--adapter", str(ADAPTER_DIR), {COMMON_ARGS},\n'
                '    "--batch-size", "16", "--max-new-tokens", str(MAX_NEW_TOKENS), "--out", str(RESULTS / "sft_small.json"))'
            ),
            md("## 5. Push adapter (optional)"),
            code(HF_PUSH),
            md("## 6. Summary"),
            code("summary()"),
        ]
    )


def nb03() -> dict:
    return notebook(
        [
            header(
                "03 · GRPO from the SFT checkpoint",
                "Merges the SFT adapter, then trains a new LoRA with GRPO using three rewards: correctness, "
                "format and a length penalty. Every N steps it probes the policy on validation questions and logs "
                "answer entropy, the constant-answer share and sampled completions to catch reward hacking.",
                "~1.5-2.5 h",
                ["Config", "Setup", "Train with GRPO", "Evaluate grpo_small", "Push adapter (optional)", "Summary"],
            ),
            md("## 1. Config"),
            code(
                'SMALL_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"\nMAX_STEPS = 150\nNUM_GENERATIONS = 8\nBATCH_SIZE = 16  # completions per step\n'
                "MAX_COMPLETION_LENGTH = 512\nLR = 2e-5\nBETA = 0.0\nPROBE_EVERY = 25\nMAX_NEW_TOKENS = 768\n"
                'HARDWARE = "Kaggle T4 (1 GPU per run)"\nGPU_HOURLY_USD = 0.35\nHF_REPO_NAME = "finreason-qwen2.5-1.5b-grpo-lora"\n'
                "EXTRA_PIP = []"
            ),
            md("## 2. Setup"),
            code(
                SETUP + '\nSFT_ADAPTER = str(Path(find("sft_adapter/adapter_config.json")[0]).parent)\n'
                'GRPO_DIR = OUTPUTS / "grpo"\nADAPTER_DIR = GRPO_DIR / "grpo_adapter"\nprint("SFT adapter:", SFT_ADAPTER)'
            ),
            md("## 3. Train with GRPO"),
            code(
                'run("finreason.train.grpo", "--model", SMALL_MODEL, "--sft-adapter", SFT_ADAPTER, "--data", str(DATA),\n'
                '    "--max-steps", str(MAX_STEPS), "--num-generations", str(NUM_GENERATIONS), "--batch-size", str(BATCH_SIZE),\n'
                '    "--max-completion-length", str(MAX_COMPLETION_LENGTH), "--lr", str(LR), "--beta", str(BETA),\n'
                '    "--probe-every", str(PROBE_EVERY), "--out", str(GRPO_DIR), "--curves", str(RESULTS / "grpo_curves.json"))\n'
                'curves = json.loads((RESULTS / "grpo_curves.json").read_text())\n'
                'for p in curves["probes"]:\n'
                '    print(p["step"], "val_acc", round(p["val_accuracy"], 3), "entropy", round(p["answer_entropy"], 3), "const", round(p["constant_answer_frac"], 3))'
            ),
            md("## 4. Evaluate grpo_small"),
            code(
                f'run("finreason.evals.run", "--system", "grpo_small", "--model", str(GRPO_DIR / "merged"), {COMMON_ARGS},\n'
                '    "--batch-size", "16", "--max-new-tokens", str(MAX_NEW_TOKENS), "--out", str(RESULTS / "grpo_small.json"))'
            ),
            md("## 5. Push adapter (optional)\nThe GRPO adapter applies on top of the base model with the SFT adapter merged."),
            code(HF_PUSH),
            md("## 6. Summary"),
            code("summary()"),
        ]
    )


def nb04() -> dict:
    return notebook(
        [
            header(
                "04 · Serving: 4-bit vs fp16 with vLLM",
                "Serves the merged GRPO model with vLLM in fp16 and with in-flight bitsandbytes 4-bit weights, and "
                "measures accuracy, latency, throughput and estimated cost. If vLLM cannot be installed or does not "
                "start on the T4, it falls back to transformers (fp16 vs bitsandbytes 4-bit) and records that backend.",
                "~45-90 min",
                ["Config", "Setup", "Pick a backend", "fp16 run", "4-bit run", "Summary"],
            ),
            md("## 1. Config"),
            code(
                "BATCH_SIZE = 8  # concurrent requests per submission\nMAX_NEW_TOKENS = 768\n"
                'HARDWARE = "Kaggle T4 (1 GPU)"\nGPU_HOURLY_USD = 0.35\nEXTRA_PIP = []'
            ),
            md("## 2. Setup"),
            code(SETUP + '\nMERGED = str(Path(find("grpo/merged/config.json")[0]).parent)\nprint("model:", MERGED)'),
            md("## 3. Pick a backend\nInstall vLLM in a check that cannot break the session; fall back to transformers if it fails."),
            code(
                'ok = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "vllm"]).returncode == 0\n'
                'ok = ok and subprocess.run([sys.executable, "-c", "import vllm, torch; assert torch.cuda.is_available()"]).returncode == 0\n'
                'BACKEND = "vllm" if ok else "hf"\nprint("backend:", BACKEND)'
            ),
            md("## 4. fp16"),
            code(
                f'common = ["--model", MERGED, {COMMON_ARGS}, "--batch-size", str(BATCH_SIZE), "--max-new-tokens", str(MAX_NEW_TOKENS)]\n'
                "def serve(system: str, quantized: bool) -> None:\n"
                '    extra = (["--quantization", "bitsandbytes"] if BACKEND == "vllm" else ["--load-in-4bit"]) if quantized else []\n'
                "    try:\n"
                '        run("finreason.evals.run", "--system", system, "--backend", BACKEND, *common, *extra, "--out", str(RESULTS / f"{system}.json"))\n'
                "    except subprocess.CalledProcessError:\n"
                '        if BACKEND != "vllm":\n'
                "            raise\n"
                '        print("vLLM run failed; falling back to transformers for", system)\n'
                '        extra = ["--load-in-4bit"] if quantized else []\n'
                '        run("finreason.evals.run", "--system", system, "--backend", "hf", *common, *extra, "--out", str(RESULTS / f"{system}.json"))\n\n'
                'serve("grpo_small_fp16_serving", quantized=False)'
            ),
            md("## 5. 4-bit"),
            code('serve("grpo_small_int4", quantized=True)'),
            md("## 6. Summary"),
            code("summary()"),
        ]
    )


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, nb in {"01_baselines.ipynb": nb01(), "02_sft.ipynb": nb02(), "03_grpo.ipynb": nb03(), "04_serving.ipynb": nb04()}.items():
        (OUT / name).write_text(json.dumps(nb, indent=1) + "\n")
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()
