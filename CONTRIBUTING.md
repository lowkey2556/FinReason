# Contributing

1. `make install` and `pre-commit install`.
2. Keep `make lint test validate` green; CI runs the same checks plus the dashboard (`npm ci && npm run lint && npm test && npm run build` in `dashboard/`).
3. Use conventional commits: `feat(data): ...`, `fix(evals): ...`, `docs: ...`.
4. Adding a rule or template: cite an official source in `rules.SOURCES`, bump `RULE_VERSION`, regenerate with `make data` and add a row to `DECISIONS.md`.
5. Never commit results you did not produce, or secrets. Run `bash scripts/secret_scan.sh` before pushing.
