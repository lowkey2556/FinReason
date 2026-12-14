#!/usr/bin/env bash
# Pre-push secret scan: fails if a token-like string or secret file is in the tree or in git history.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
PATTERN='KGAT_[A-Za-z0-9]|github_pat_[A-Za-z0-9]|ghp_[A-Za-z0-9]{20}|hf_[A-Za-z0-9]{30}|sk-[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY'
FILES='(^|/)(kaggle_token\.txt|github_token\.txt|kaggle\.json|\.env)$'
fail=0
if git ls-files | grep -Eq "$FILES"; then echo "secret file tracked:"; git ls-files | grep -E "$FILES"; fail=1; fi
if git log --all --name-only --format= | grep -Eq "$FILES"; then echo "secret file in history"; fail=1; fi
if git grep -nIE "$PATTERN" -- ':!scripts/secret_scan.sh' >/dev/null; then echo "token-like string in tree:"; git grep -lIE "$PATTERN" -- ':!scripts/secret_scan.sh'; fail=1; fi
for c in $(git rev-list --all); do
  if git grep -lIE "$PATTERN" "$c" -- ':!scripts/secret_scan.sh' >/dev/null 2>&1; then echo "token-like string in commit $c"; fail=1; fi
done
[ "$fail" = 0 ] && echo "secret scan: clean"
exit "$fail"
