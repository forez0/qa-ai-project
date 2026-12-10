---
name: failure-triage
description: Аналізує лог падіння pytest/behave або результати Allure (allure-results/*.json), класифікує причину (дефект продукту / проблема автотесту / нестабільне середовище) і формує рекомендацію щодо виправлення або баг-репорт у форматі Jira. Використовуй, коли тест упав, є traceback, лог CI, «чому впав тест», «зроби баг-репорт».
allowed-tools: Read, Grep, Glob, Bash(python -m pytest:*), Write
---

# Skill: Failure Triage & Bug Report

## Коли активується
- Користувач вставляє traceback / лог / шлях до `reports/pytest.log`, `.claude/hooks/last_verification.log`,
  `allure-results/`.
- Викликається командою `/analyze-fail`.
- Stop-хук повідомив про падіння змінених тестів.

## Вхідні дані
- Лог або шлях до звіту (обов'язково).
- Опційно: вимога/тест-дизайн (`docs/test-design/`), щоб звірити очікувану поведінку.

## Послідовність дій
1. **Збери факти.** Назва тесту, параметри (ID), assertion message, expected vs actual, тип винятку,
   HTTP-статус/тіло, крок Allure, на якому впало. Для `allure-results/*-result.json` — поля
   `status`, `statusDetails.message`, `steps[]`, `parameters[]`.
2. **Відтвори (якщо можливо)**: `python -m pytest "<nodeid>" -q` 2–3 рази → стабільне чи flaky.
3. **Класифікуй** за матрицею:

| Ознаки | Категорія |
|---|---|
| `AssertionError`, SUT повертає не те, що каже вимога/тест-дизайн; відтворюється стабільно | 🐞 **Product defect** |
| `NoSuchElementException`, `StaleElementReference`, неправильний локатор/очікувані дані, `fixture not found`, `KeyError` у тесті, порушення правил (sleep, залежність тестів) | 🧪 **Test issue** |
| `ConnectionError`, `ReadTimeout`, `TimeoutException` у waits, 502/503/504, `SessionNotCreated`, проходить при повторі | 🌩 **Environment / flaky** |

4. **Перевір вимогу.** Якщо очікування тесту суперечить вимозі — це test issue, не баг.
5. **Сформуй результат:**
   - Product defect → баг-репорт за шаблоном нижче → `docs/bug-reports/BUG-<NNN>-<slug>.md`.
   - Test issue → конкретний diff/рекомендація (файл:рядок), посилання на правило з `.claude/rules/`.
   - Environment → що перевірити (стенд, мережа, версія драйвера), рекомендація ретраю/карантину.
6. Вкажи **впевненість** (High/Medium/Low) і що ще потрібно для підтвердження.

## Шаблон баг-репорту (Jira)
```markdown
# BUG-<NNN>: <Summary — [Компонент] Що не так за якої умови>
| Поле | Значення |
|---|---|
| Project / Component | QA Demo Shop / <API Users> |
| Type | Bug |
| Severity | Blocker / Critical / Major / Minor / Trivial |
| Priority | P1 / P2 / P3 / P4 |
| Environment | <BASE_URL, commit, Python, браузер> |
| Found by | <тест nodeid> |
| Requirement | <REQ-ID / TD-ID> |

## Preconditions
## Steps to Reproduce
1. ...
## Actual Result
## Expected Result
## Evidence
(фрагмент логу, curl, Allure-крок)
## Triage notes
Класифікація, впевненість, гіпотеза причини.
```

## Severity / Priority
- **Severity** — вплив на систему: Blocker (блокує ключовий флоу, немає обходу), Critical (втрата/псування даних,
  безпека), Major (функція працює неправильно, є обхід), Minor (некритична неточність), Trivial (косметика).
- **Priority** — терміновість виправлення з точки зору бізнесу (P1 — негайно … P4 — коли буде час).
