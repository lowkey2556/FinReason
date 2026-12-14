PY ?= python
SMOKE := results/smoke
MOCK := $(PY) -m finreason.evals.run --backend mock --no-wandb
TINY := .cache/tiny-qwen

.PHONY: install data validate test lint format smoke notebooks dashboard dashboard-dev demo clean

install:
	$(PY) -m pip install -e ".[dev,track,charts]"

data:
	$(PY) -m finreason.data.generate --out data
	$(PY) scripts/validate_dataset.py

validate:
	$(PY) scripts/validate_dataset.py

test:
	$(PY) -m pytest -q

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .
	ruff check --fix .

## CPU-only end-to-end run. Every output is labelled "SMOKE TEST — mock model, not a real result".
smoke: validate
	for s in base_small base_large sft_small grpo_small grpo_small_int4; do \
		$(MOCK) --system $$s --out $(SMOKE)/$$s.json || exit 1; done
	$(PY) -m finreason.agent.run --backend mock --no-wandb --out .cache/agent_smoke.json  # oracle mock: plumbing test only, not shown as a result
	$(MOCK) --system base_large --split train --out .cache/teacher_train.json
	$(PY) scripts/make_tiny_model.py --out $(TINY)
	$(PY) -m finreason.train.sft --model $(TINY) --finqa 0 --teacher .cache/teacher_train.json --max-steps 4 \
		--batch-size 2 --grad-accum 1 --max-length 1024 --out .cache/tiny-sft
	$(PY) -m finreason.train.grpo --model $(TINY) --sft-adapter .cache/tiny-sft --max-steps 6 --num-generations 4 \
		--batch-size 8 --max-completion-length 48 --probe-every 2 --probe-size 8 --smoke \
		--out .cache/tiny-grpo --curves $(SMOKE)/grpo_curves.json

notebooks:
	$(PY) scripts/build_notebooks.py

dashboard:
	cd dashboard && npm ci && npm run build

dashboard-dev:
	cd dashboard && npm ci && npm run dev

demo:
	cd demo && $(PY) app.py

clean:
	rm -rf .cache build dist *.egg-info .pytest_cache .ruff_cache wandb
