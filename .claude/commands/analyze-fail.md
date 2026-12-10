---
description: Тріаж падіння тесту з логу/звіту Allure → рекомендація з виправлення або баг-репорт Jira
argument-hint: <лог | шлях до reports/pytest.log | allure-results/ | nodeid тесту>
allowed-tools: Read, Grep, Glob, Write, Bash(python -m pytest:*), Bash(python -m behave:*)
---

# /analyze-fail $ARGUMENTS

Застосуй скіл **failure-triage** до: **$ARGUMENTS**

## Workflow
1. **Отримай дані:**
   - текст логу в аргументі → аналізуй його;
   - шлях до файлу логу (`reports/pytest.log`, `.claude/hooks/last_verification.log`) → прочитай;
   - `allure-results/` → знайди `*-result.json` зі `status` у (`failed`, `broken`), прочитай `statusDetails`, `steps`, `parameters`;
   - `nodeid` → `python -m pytest "<nodeid>" -q -rA` (до 3 повторів для перевірки flaky).
2. **Звір з очікуванням:** знайди вимогу/тест-дизайн у `docs/test-design/` або docstring тесту.
3. **Класифікуй** (Product defect / Test issue / Environment-flaky) з рівнем упевненості.
4. **Видай результат:**
   - 🐞 Product defect → баг-репорт за шаблоном скіла → `docs/bug-reports/BUG-<NNN>-<slug>.md`;
     познач тест `@pytest.mark.xfail(reason="BUG-NNN", strict=True)` лише з дозволу користувача.
   - 🧪 Test issue → конкретне виправлення (diff) з посиланням на правило `.claude/rules/*`; запропонуй застосувати.
   - 🌩 Environment → кроки перевірки середовища, рекомендація (ретрай/карантин/фікс конфігурації).

## Формат відповіді
```
🔎 /analyze-fail — <nodeid>
Категорія: <🐞|🧪|🌩> <назва> (впевненість: High/Medium/Low)
Факти: expected <...> / actual <...>; відтворюваність: <n/3>
Причина (гіпотеза): ...
Дія: <баг-репорт: docs/bug-reports/BUG-NNN.md | diff | рекомендація>
```
