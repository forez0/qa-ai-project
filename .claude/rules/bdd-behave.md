---
description: Правила для BDD (Gherkin + behave)
paths:
  - "features/**"
---

# BDD: Gherkin + behave

- Один `Feature` на файл, з user story (`As a / I want / So that` або українською).
- `Background` — лише спільні передумови. Кроки — декларативні (що, а не як): без локаторів і URL.
- Негативні варіанти — через `Scenario Outline` + `Examples`.
- Теги: `@api`/`@ui`, `@smoke`, номер вимоги (`@REQ-AUTH-01`) за наявності.
- Кроки в `features/steps/*_steps.py` перевикористовують `ApiClient` / Page Objects; жодних секретів —
  лише `config.settings`.
- Перевірка синтаксису: `behave --dry-run features` (виконує Stop-хук для змінених `.feature`).
