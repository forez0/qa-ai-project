# QA Review: tests/api/test_users_api.py

> Створено командою `/review-qa tests/api/test_users_api.py` (субагент **qa-reviewer**, лише читання).
> Замінює попередню версію рев'ю від 2026-12-11. Висновки ті самі, деталізація більша.

**Вердикт:** ⚠️ Approve with comments

Файл структурно добре зроблений: BVA для age, EP для name, фікстури `api`/`anon_api`/`created_user`/`unique_email`, `allure.feature` на модуль, `allure.title` на кожен тест. Є 2 Major-зауваження (R1 і R9). Критичних проблем немає. Зауваження змінюють тільки глибину перевірок і надійність прибирання даних.

## Підсумок (PASS 6 / FAIL 3)

| Правило | Статус | Коментар |
|---|---|---|
| R1 assert без перевірки тіла | ❌ FAIL | `test_create_user_name_equivalence_classes` (L54-59) перевіряє лише статус. `test_users_endpoints_require_auth` (L95-98) перевіряє лише 401 без тіла. У `test_create_user_age_boundaries` (L44-45) для 201 не перевірено `name`/`email`. |
| R2 Залежність тестів | ✅ PASS | Спільного mutable стану немає: `VALID` (L12) копіюється через `{**VALID}`. Незначні хардкод-ID: `999999` (L74), `/api/users/1` (L93). |
| R3 Нестабільні локатори | ✅ PASS (N/A) | API-файл, локаторів немає. |
| R4 sleep / implicit waits | ✅ PASS | Відсутні. |
| R5 Негативні сценарії | ❌ FAIL | Не покрито 400 (невалідний JSON), 401 з невалідним токеном, відсутні поля, `bool` як age, `name` із пробілів. Немає тестів `GET /api/users` і `DELETE`. |
| R6 Секрети / URL | ✅ PASS | Токен і base_url беруться з фікстур. |
| R7 Параметризація | ✅ PASS | Використано `parametrize` і `pytest.param(id=...)`. Параметри в L82 і L92-94 без `id=` (Minor). |
| R8 Allure / назви | ✅ PASS | `allure.feature` (L10), `allure.title` і `allure.story` на кожному тесті. Явних `allure.step` у тестах немає, кроки з `ApiClient.request` (`utils/api_client.py:27`). |
| R9 Прибирання даних | ❌ FAIL | Прибирання виконується inline і лише при `expected == 201` (L46, L59), без `try/finally` чи фікстури. |

## Детерміновані перевірки

```
$ python .claude/hooks/lint_and_check.py --files tests/api/test_users_api.py
(порожній вивід, exit=0)

$ ruff check tests/api/test_users_api.py
All checks passed!   (exit=0)
```

## Знахідки

| Severity | Правило | Файл:рядок | Проблема | Рекомендація |
|---|---|---|---|---|
| Major | R1 | tests/api/test_users_api.py:57-59 | `test_create_user_name_equivalence_classes` перевіряє лише `status_code`. Для 422 не перевірено текст помилки (`"name must be 2..50 characters"`, `app/demo_server.py:83`). Для 201 не перевірено `body["name"]` та `id`. | При 422: `assert "name" in resp.json()["error"]`. При 201: `assert body["name"] == name`, `isinstance(body["id"], int)`. |
| Major | R9 | tests/api/test_users_api.py:46, 59 | Видалення в тілі тесту після asserts і лише при `expected == 201`. Падіння assert на L44-45 лишає запис. Якщо SUT помилково поверне 201 замість 422, запис теж лишиться. | Фікстура-реєстратор `created_ids` з `yield`, яка видаляє все в teardown, або `try/finally`. Видаляти за `resp.json().get("id")` при будь-якій відповіді 201. |
| Major | R1 | tests/api/test_users_api.py:95-98 | Тест 401 перевіряє лише статус. Тіло `{"error": "unauthorized"}` не перевірено. | `assert resp.json()["error"] == "unauthorized"`. |
| Minor | R1 | tests/api/test_users_api.py:43-46 | У гілці 201 не звіряються `name` і `email`. | `assert body["email"] == unique_email`, `assert body["name"] == VALID["name"]`. |
| Minor | R5/R2 | tests/api/test_users_api.py:74, 93 | Хардкод ID `999999` і `/api/users/1`. Проти зовнішнього `BASE_URL` запис 999999 може існувати. | Для 404 створити й видалити користувача та використати його id. Для L93 додати коментар. |
| Minor | R7 | tests/api/test_users_api.py:82, 92-94 | Параметри без `id=`. | `pytest.param(..., id="...")`. |
| Minor | R8 | tests/api/test_users_api.py:38-98 | Немає явних `allure.step` (CLAUDE.md п.5.6). | `with allure.step("Перевірити тіло відповіді")`, `with allure.step("Cleanup: ...")`. |
| Minor | R1/R5 | tests/api/test_users_api.py:95-96 | `do_POST` розбирає JSON до перевірки авторизації (`demo_server.py:143-145`): POST без токена з некоректним тілом дає 400, а не 401. Тест цього не фіксує. | Окремий тест на порядок перевірок. Якщо вимога «401 раніше за 400», це кандидат на `/analyze-fail`. |
| Info | R5 | tests/api/test_users_api.py:95 | Перевіряється лише відсутній токен. Невалідний токен не перевіряється. | Додати параметр `Bearer invalid`. |
| Info | R8 | tests/api/test_users_api.py:63 | `allure.title` містить `{id}` у тесті без параметра `id`. Крихко у разі параметризації. | Використати `GET /api/users/<id>`. |

> Посилання в docstring на `docs/test-design/TD-001-user-registration.md` коректне, файл існує.

## Відсутні сценарії (запропонувати /gen-test)

Очікування підтверджені кодом `app/demo_server.py`. Перед генерацією звірте з `test_auth_api.py`, `test_email_format_api.py`, `test_health_contract_api.py`, щоб уникнути дублювання.

**POST /api/users**
1. Невалідний JSON-body (`"not json"`, `[]`) з токеном. Очікується 400, `{"error": "body must be a JSON object"}` (L144-145).
2. Відсутнє обов'язкове поле (`name` / `email` / `age`). Очікується 422 (L81-87), параметризувати.
3. `age` = `"30"`, `30.5`, `True`. Очікується 422, `"age must be an integer in range 18..120"` (L86).
4. `name` = `"   "`, `" A "`. Очікується 422. `"  Al  "`: 201, `name == "Al"` (L82, L161).
5. `email` = `123`, `null`, `"@"`. Очікується 422, `"email is invalid"` (L84).
6. `Bearer invalid`. Очікується 401, `{"error": "unauthorized"}`.
7. POST без токена з тілом не-JSON. Фактично 400 (L143-145 перед L156). Зафіксувати поведінку або завести баг.
8. Дублікат email: SUT поверне 201 двічі. Узгодити з вимогами.

**GET /api/users**
9. 200, `{"items": [...], "count": N}`, створений користувач у `items`, `count == len(items)` (L133).
10. `?min_age=`: усі `age >= min_age`, межі 18/30/31.
11. `?min_age=abc`: необроблений `int(...)` (L132). Ймовірно 500 або обрив з'єднання, кандидат на `/analyze-fail`.

**GET /api/users/{id}**
12. `/api/users/abc`. Очікується 404, `{"error": "user not found"}` (L137-138).
13. Без токена або з невалідним токеном. Очікується 401 (L135-136).

**DELETE /api/users/{id}**
14. Успішне видалення: 204 з порожнім тілом (L173), потім GET дає 404.
15. Повторне видалення. Очікується 404.
16. Неіснуючий або нечисловий ID. Очікується 404.
17. Невалідний токен. Очікується 401.

**Інше**
18. `/api/unknown` (GET/POST/DELETE). Очікується 404, `{"error": "not found"}` (L139, L163, L168).
