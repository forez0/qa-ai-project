#!/usr/bin/env python3
"""Stop / pre-commit verification hook (крос-платформний: Windows, macOS, Linux).

Знаходить змінені/нові тести (git diff + untracked) і запускає їх:
  tests/**/test_*.py                      → pytest
  зміни в pages/ utils/ app/ config/ conftest.py → увесь tests/api
  features/*.feature, features/steps/*.py → behave --dry-run (синтаксис) + реальний прогін
Якщо щось падає → exit 2: агент НЕ може завершити задачу, поки тести не зелені.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):  # емодзі/кирилиця в консолі Windows (cp1251/cp866)
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def read_payload() -> dict | None:
    """Читає JSON зі stdin. Терпить BOM (Windows PowerShell) і будь-яке кодування консолі."""
    raw = sys.stdin.buffer.read()
    if not raw.strip():
        return {}
    for enc in ("utf-8-sig", "utf-16"):
        try:
            data = json.loads(raw.decode(enc))
            return data if isinstance(data, dict) else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    print("⚠️  [hook] не вдалося розібрати JSON зі stdin — перевірку пропущено", file=sys.stderr)
    return None


ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
LOG = ROOT / ".claude" / "hooks" / "last_verification.log"


def git(*args: str) -> list[str]:
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)  # noqa: S603, S607
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()] if proc.returncode == 0 else []


def run(cmd: list[str], log) -> bool:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)  # noqa: S603
    log.write(proc.stdout + proc.stderr)
    return proc.returncode == 0


def tail(n: int) -> str:
    return "\n".join(LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-n:])


def main() -> int:
    if not sys.stdin.isatty():
        payload = read_payload() or {}
        if payload.get("stop_hook_active"):  # захист від нескінченного циклу Stop-хука
            return 0

    if not git("rev-parse", "--is-inside-work-tree"):
        print("[verify] не git-репозиторій — пропускаю", file=sys.stderr)
        return 0

    changed = set(git("diff", "--name-only", "HEAD")) | set(git("diff", "--name-only", "--cached"))
    changed |= set(git("ls-files", "--others", "--exclude-standard"))
    changed = {c.replace("\\", "/") for c in changed if (ROOT / c).exists()}

    py_tests = sorted(c for c in changed if re.match(r"^tests/.*test_.*\.py$", c))
    if any(re.match(r"^(pages|utils|app|config)/.*\.py$|^tests/conftest\.py$", c) for c in changed):
        py_tests.append("tests/api")
    bdd = [c for c in changed if re.match(r"^features/.*\.(feature|py)$", c)]

    if not py_tests and not bdd:
        print("[verify] змінених тестів немає — ок", file=sys.stderr)
        return 0

    ok = True
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("w", encoding="utf-8") as log:
        if py_tests:
            print(f"▶ [verify] pytest {' '.join(py_tests)}", file=sys.stderr)
            ok &= run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *py_tests], log)
        if bdd:
            print("▶ [verify] behave --dry-run (перевірка синтаксису Gherkin)", file=sys.stderr)
            ok &= run([sys.executable, "-m", "behave", "--dry-run", "--no-summary", "-f", "null", "features"], log)
            print("▶ [verify] behave features", file=sys.stderr)
            ok &= run([sys.executable, "-m", "behave", "-f", "progress", "features"], log)

    print(tail(15), file=sys.stderr)
    if not ok:
        print(
            f"🛑 [verify] Змінені тести НЕ пройшли. Задачу не можна завершити — виправте падіння "
            f"(див. {LOG.relative_to(ROOT)}, /analyze-fail {LOG.relative_to(ROOT).as_posix()}).",
            file=sys.stderr,
        )
        return 2
    print("✅ [verify] Усі змінені тести пройшли.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
