# AGENTS.md

Універсальний вхідний файл для ШІ-агентів (Codex, Cursor, Copilot, Gemini CLI тощо).
Єдине джерело правди — **[CLAUDE.md](CLAUDE.md)**: архітектура, команди запуску тестів і Allure,
стек та глобальні обмеження. Прочитайте його повністю перед роботою.

Коротко:
- Тести: `pytest` (API/UI), `behave features` (BDD). Звіт: `allure serve allure-results`.
- Жодних секретів у коді, жодного `time.sleep()`, Page Object Model для UI, явні очікування.
- Правила за типом файлів — `.claude/rules/*.md`; скіли — `.claude/skills/*/SKILL.md`;
  робочі процеси — `.claude/commands/*.md`.
