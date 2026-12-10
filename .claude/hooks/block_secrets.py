#!/usr/bin/env python3
"""PreToolUse guardrail (детермінований).

1. Write/Edit/MultiEdit: блокує запис секретів (API-ключі, токени, паролі, приватні ключі)
   у будь-які файли, крім *.example / документації з плейсхолдерами.
2. Bash: блокує небезпечні shell-команди (rm -rf /, force-push, curl | sh, читання .env, ...).

Протокол Claude Code: JSON у stdin; exit 2 = заблокувати дію, stderr повертається агенту.
Також можна викликати як pre-commit хук: `block_secrets.py --files a.py b.py`.
"""

from __future__ import annotations

import json
import re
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


SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("OpenAI/Anthropic key", re.compile(r"sk-(?:ant-)?[A-Za-z0-9_\-]{20,}")),
    ("Slack token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("JWT", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Bearer token literal", re.compile(r"Bearer\s+[A-Za-z0-9\-_\.]{20,}")),
    (
        "Hardcoded password/secret/token",
        re.compile(
            r"""(?ix)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\b
                \s*[:=]\s*["'](?!\s*["'])(?!<)(?!\$\{)(?!os\.getenv)[^"'\n]{6,}["']"""
        ),
    ),
]

# Файли, де значення-приклади дозволені (seed-дані SUT, шаблони, документація хуків).
ALLOWLIST = (".env.example", "app/demo_server.py", "AI_WORKFLOW_DEMO.md", ".claude/hooks/")

DANGEROUS_BASH: list[tuple[str, re.Pattern]] = [
    ("rm -rf на корінь/домашню/весь проєкт", re.compile(r"\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(/|~|\.|\*)(\s|$)")),
    ("git push --force", re.compile(r"\bgit\s+push\b.*(--force|-f\b)")),
    ("git reset --hard", re.compile(r"\bgit\s+reset\s+--hard")),
    ("pipe з інтернету в shell", re.compile(r"\b(curl|wget)\b[^|]*\|\s*(ba|z)?sh\b")),
    ("читання/вивід .env із секретами", re.compile(r"\b(cat|less|more|head|tail|type)\s+\S*\.env\b(?!\.example)")),
    ("chmod 777", re.compile(r"\bchmod\s+(-R\s+)?777\b")),
    ("DROP DATABASE/TABLE", re.compile(r"(?i)\bdrop\s+(database|table)\b")),
    ("--no-verify (обхід pre-commit)", re.compile(r"\bgit\s+commit\b.*--no-verify")),
]


def find_secrets(text: str) -> list[str]:
    hits = []
    for name, pattern in SECRET_PATTERNS:
        match = pattern.search(text)
        if match:
            snippet = match.group(0)
            hits.append(f"{name}: '{snippet[:12]}…'")
    return hits


def is_allowlisted(path: str) -> bool:
    norm = path.replace("\\", "/")
    return any(norm.endswith(a) or f"/{a}" in norm or norm.startswith(a) for a in ALLOWLIST)


def check_tool_call(payload: dict) -> list[str]:
    tool = payload.get("tool_name", "")
    tin = payload.get("tool_input", {}) or {}
    if tool == "Bash":
        cmd = tin.get("command", "")
        return [f"Небезпечна команда ({name}): {cmd}" for name, p in DANGEROUS_BASH if p.search(cmd)]
    if tool in ("Write", "Edit", "MultiEdit"):
        path = tin.get("file_path", "")
        if is_allowlisted(path):
            return []
        if Path(path).name == ".env":
            return [f"Заборонено редагувати {path}: секрети живуть лише локально / в CI secrets"]
        chunks = [tin.get("content", ""), tin.get("new_string", "")]
        chunks += [e.get("new_string", "") for e in tin.get("edits", []) or []]
        return [f"{path}: {h}" for h in find_secrets("\n".join(c for c in chunks if c))]
    return []


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--files":  # режим pre-commit
        problems = []
        for f in sys.argv[2:]:
            if not is_allowlisted(f) and Path(f).is_file():
                text = Path(f).read_text(encoding="utf-8-sig", errors="ignore")
                problems += [f"{f}: {h}" for h in find_secrets(text)]
    else:
        payload = read_payload()
        if payload is None:
            return 0
        problems = check_tool_call(payload)

    if problems:
        print("🛑 [block_secrets] Дію заблоковано guardrail-хуком:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        print(
            "Підказка: читайте секрети з env (config/settings.py, os.getenv) або .env.example "
            "з плейсхолдером; небезпечні команди виконує лише людина.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
