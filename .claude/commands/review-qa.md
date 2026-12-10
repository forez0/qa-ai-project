---
description: QA-рев'ю тестового коду на антипатерни (assertions, залежності, локатори, негативні сценарії)
argument-hint: <шлях до файлу/директорії | номер PR>
allowed-tools: Read, Grep, Glob, Bash(ruff check:*), Bash(git diff:*), Bash(python .claude/hooks/lint_and_check.py:*)
---

# /review-qa $ARGUMENTS

Проведи QA code review для: **$ARGUMENTS**. Делегуй виконання субагенту **qa-reviewer** (read-only):
він не змінює файли, лише повертає звіт.

## Що зібрати
- Якщо аргумент — номер PR: `git diff origin/main...HEAD -- tests pages features` (або MCP `github` → файли PR).
- Якщо шлях — прочитай файли; для директорії — усі `test_*.py`, `pages/*.py`, `*.feature`.
- Детерміновані перевірки: `python .claude/hooks/lint_and_check.py --files <файли>` і `ruff check <файли>`.

## Чекліст (кожен пункт — PASS / FAIL з file:line)
| # | Антипатерн | Як шукати |
|---|---|---|
| R1 | Тест без assert / assert лише на статус без тіла | AST, `assert resp.status_code` без подальших перевірок |
| R2 | Залежність тестів одне від одного (спільний mutable стан, порядок, глобальні змінні, ID з іншого тесту) | `global`, module-level списки, `pytest.mark.order`, хардкод ID |
| R3 | Нестабільні локатори | абсолютний/індексний XPath, генеровані класи, `find_element` у тестах (поза POM) |
| R4 | `time.sleep` / implicit waits | Grep `sleep(`, `implicitly_wait` |
| R5 | Пропущені негативні сценарії | для кожного ендпоінта/форми: 400/401/404/422, межі, порожні значення |
| R6 | Хардкод секретів / URL | Grep `password=`, `token`, `http://` у тестах |
| R7 | Відсутня параметризація (копіпаст тестів) | схожі тіла функцій |
| R8 | Allure/назви | немає `allure.title`/`feature`, назви `test_1`, `test_api` |
| R9 | Прибирання даних | створені сутності не видаляються в teardown |

## Формат звіту → також зберегти в `docs/reviews/REVIEW-<дата>-<slug>.md`
```markdown
# QA Review: <ціль>
**Вердикт:** ✅ Approve | ⚠️ Approve with comments | ❌ Request changes
## Підсумок (PASS x / FAIL y)
## Знахідки
| Severity | Правило | Файл:рядок | Проблема | Рекомендація |
## Відсутні сценарії (запропонувати /gen-test)
```
