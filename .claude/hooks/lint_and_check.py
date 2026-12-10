#!/usr/bin/env python3
"""PostToolUse quality hook.

Після того як агент змінив *.py файл:
  1. запускає `ruff check` для цього файлу;
  2. перевіряє заборонені QA-антипатерни (AST + regex):
     - time.sleep() у UI-тестах / Page Objects  → треба WebDriverWait;
     - тест-функція без жодного assert;
     - requests.* без timeout у тестах;
     - абсолютні XPath (/html/body/...) та індексні локатори.
Exit 2 → stderr повертається агенту, і він мусить виправити файл.
Режим pre-commit: `lint_and_check.py --files a.py b.py`.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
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


ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))
ABS_XPATH = re.compile(r"""["']/html/body|["']//\w+\[\d+\]/""")


def is_ui_file(path: Path) -> bool:
    parts = path.as_posix()
    return "/tests/ui/" in parts or "/pages/" in parts or parts.startswith(("tests/ui/", "pages/"))


def ast_checks(path: Path, source: str) -> list[str]:
    issues: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [f"{path}:{exc.lineno}: SyntaxError: {exc.msg}"]

    for node in ast.walk(tree):
        # time.sleep(...) / sleep(...)
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            owner = getattr(getattr(fn, "value", None), "id", "")
            if name == "sleep" and owner in ("time", "") and is_ui_file(path):
                issues.append(
                    f"{path}:{node.lineno}: QA001 time.sleep() в UI-коді заборонено — "
                    f"використайте WebDriverWait/expected_conditions (BasePage.visible)"
                )
            if (
                owner == "requests"
                and name in {"get", "post", "put", "patch", "delete"}
                and not any(k.arg == "timeout" for k in node.keywords)
            ):
                issues.append(
                    f"{path}:{node.lineno}: QA003 requests.{name}() без timeout — "
                    f"використайте utils.api_client.ApiClient"
                )
        # test_* без assert
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_") and path.name.startswith("test_"):
            has_assert = any(isinstance(n, ast.Assert) for n in ast.walk(node))
            has_raises = "raises" in ast.unparse(node)
            if not (has_assert or has_raises):
                issues.append(f"{path}:{node.lineno}: QA002 тест '{node.name}' не містить assert")

    for i, line in enumerate(source.splitlines(), 1):
        if ABS_XPATH.search(line):
            issues.append(
                f"{path}:{i}: QA004 крихкий локатор (абсолютний/індексний XPath) — "
                f"використайте data-test CSS (скіл locator-healer)"
            )
    return issues


def run_ruff(path: Path) -> list[str]:
    ruff = shutil.which("ruff")
    if not ruff:
        return []
    proc = subprocess.run(  # noqa: S603 — фіксований бінарник ruff, без shell
        [ruff, "check", "--quiet", "--output-format=concise", str(path)],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    return [ln for ln in proc.stdout.splitlines() if ln.strip()] if proc.returncode else []


def check(path: Path) -> list[str]:
    if path.suffix != ".py" or not path.exists() or ".claude/hooks" in path.as_posix():
        return []
    try:
        rel = path.resolve().relative_to(ROOT.resolve())
    except ValueError:
        rel = path
    return run_ruff(path) + ast_checks(Path(rel), path.read_text(encoding="utf-8-sig"))


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--files":
        files = [Path(f) for f in sys.argv[2:]]
    else:
        payload = read_payload()
        if payload is None:
            return 0
        fp = (payload.get("tool_input") or {}).get("file_path")
        files = [Path(fp)] if fp else []

    issues = [i for f in files for i in check(f)]
    if issues:
        print("⚠️  [lint_and_check] Знайдено проблеми якості — виправте перед продовженням:", file=sys.stderr)
        for i in issues:
            print(f"  {i}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
