# QA Review: tests/api/test_users_api.py

> Створено командою `/review-qa tests/api/test_users_api.py` (субагент **qa-reviewer**, лише читання).

**Вердикт:** ⚠️ Approve with comments

## Детерміновані перевірки
- `ruff check tests/api/test_users_api.py` → All checks passed
- `lint_and_check.py --files tests/api/test_users_api.py` → без зауважень (QA001–QA004)

## Підсумок: PASS 6 / FAIL 3
| # | Правило | Результат |
|---|---|---|
| R1 | Assert і на статус, і на тіло | ⚠️ FAIL (частково) |
| R2 | Незалежність тестів | ✅ PASS: унікальний email, дані з фікстур |
| R3 | Стабільні локатори | ✅ PASS (не UI) |
| R4 | Без sleep | ✅ PASS |
| R5 | Негативні сценарії | ⚠️ FAIL: див. «Відсутні сценарії» |
| R6 | Без секретів/URL | ✅ PASS: токен з фікстури `auth_token` |
| R7 | Параметризація | ✅ PASS: EP/BVA через `pytest.param(id=...)` |
| R8 | Allure/назви | ✅ PASS |
| R9 | Прибирання даних | ⚠️ FAIL (Minor) |

## Знахідки
| Severity | Правило | Файл:рядок | Проблема | Рекомендація |
|---|---|---|---|---|
| Minor | R1 | test_users_api.py:95 | `test_users_endpoints_require_auth` перевіряє лише статус 401 | Додати `assert resp.json()["error"] == "unauthorized"` |
| Minor | R9 | test_users_api.py:46, 59 | Видалення створеного користувача всередині тіла тесту: якщо assert на тіло впаде раніше, дані залишаться | Винести створення в фікстуру з `yield` або використати `request.addfinalizer` |
| Major | R5 | — | Немає тестів для `DELETE /api/users/{id}` (204 і повторне видалення → 404) | `/gen-test DELETE /api/users/{id}` |
| Minor | R5 | — | Не покрито `GET /api/users` (список) та фільтр `min_age` (межі 17/18) | `/gen-test GET /api/users?min_age` |

## Відсутні сценарії (для /gen-test)
1. DELETE існуючого → 204, потім GET → 404.
2. DELETE двічі → другий раз 404.
3. GET /api/users?min_age=18 повертає лише користувачів з age ≥ 18 (BVA 17/18/19).
4. POST з тілом-масивом `[]` → 400 `body must be a JSON object`.
