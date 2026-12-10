#!/usr/bin/env bash
# Stop / pre-commit verification hook.
# Знаходить змінені/нові тести (git diff + untracked) і запускає їх:
#   tests/**/*.py   → pytest (для змінених pages/, utils/, app/ → увесь api-набір)
#   features/*.feature, features/steps/*.py → behave --dry-run (синтаксис) + реальний прогін
# Якщо щось падає → exit 2: агент НЕ може завершити задачу, поки тести не зелені.
set -uo pipefail

ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$ROOT" || exit 0

# Захист від нескінченного циклу Stop-хука (Claude Code передає stop_hook_active)
if [ ! -t 0 ]; then
  INPUT="$(cat || true)"
  if echo "$INPUT" | grep -q '"stop_hook_active"[[:space:]]*:[[:space:]]*true'; then
    exit 0
  fi
fi

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "[run_affected_tests] не git-репозиторій — пропускаю" >&2
  exit 0
fi

CHANGED="$( { git diff --name-only HEAD 2>/dev/null; git diff --name-only --cached 2>/dev/null;
              git ls-files --others --exclude-standard; } | sort -u )"

PY_TESTS=$(echo "$CHANGED" | grep -E '^tests/.*test_.*\.py$' || true)
NEEDS_API=$(echo "$CHANGED" | grep -E '^(pages|utils|app|config)/.*\.py$|^tests/conftest\.py$' || true)
BDD=$(echo "$CHANGED" | grep -E '^features/.*\.(feature|py)$' || true)

STATUS=0
LOG=".claude/hooks/last_verification.log"
: > "$LOG"

if [ -n "$NEEDS_API" ]; then
  PY_TESTS="$PY_TESTS tests/api"
fi

if [ -n "${PY_TESTS// /}" ]; then
  echo "▶ [verify] pytest $PY_TESTS" >&2
  # shellcheck disable=SC2086
  python -m pytest -q -p no:cacheprovider $PY_TESTS --alluredir=allure-results >>"$LOG" 2>&1 || STATUS=1
  tail -n 15 "$LOG" >&2
fi

if [ -n "$BDD" ]; then
  echo "▶ [verify] behave --dry-run (перевірка синтаксису Gherkin)" >&2
  python -m behave --dry-run --no-summary -f null features >>"$LOG" 2>&1 || STATUS=1
  echo "▶ [verify] behave features" >&2
  python -m behave -f progress features >>"$LOG" 2>&1 || STATUS=1
  tail -n 6 "$LOG" >&2
fi

if [ -z "${PY_TESTS// /}" ] && [ -z "$BDD" ]; then
  echo "[verify] змінених тестів немає — ок" >&2
  exit 0
fi

if [ "$STATUS" -ne 0 ]; then
  echo "🛑 [verify] Змінені тести НЕ пройшли. Задачу не можна завершити — виправте падіння (див. $LOG, /analyze-fail $LOG)." >&2
  exit 2
fi
echo "✅ [verify] Усі змінені тести пройшли." >&2
exit 0
