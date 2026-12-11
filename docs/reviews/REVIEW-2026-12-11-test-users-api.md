# QA Review: tests/api/test_users_api.py

**Дата:** 2026-12-11 · **Рев'юер:** qa-reviewer (read-only)

**Вердикт:** ⚠️ Approve with comments

Файл якісний: BVA/EP параметризовані з читабельними `id=`, дані ізольовані, `time.sleep` немає. Потрібно виправити неповні перевірки тіла відповіді, прибирання даних усередині тесту та прогалини в негативних сценаріях.

## Підсумок (PASS 6 / FAIL 3)

| Правило | Статус | Пояснення |
|---|---|---|
| R1 Assert / тіло відповіді | FAIL | Тіло не перевіряється в `test_create_user_name_equivalence_classes` (59–61) і `test_users_endpoints_require_auth` (100). |
| R2 Залежність тестів | PASS | Спільного mutable стану й залежності від порядку немає. `deleted_user_id` (111–117) створює дані сам. Є два хардкод-ID (76, 95), див. Minor. |
| R3 Локатори | PASS | N/A для API, `find_element` відсутній. |
| R4 sleep / implicit wait | PASS | Відсутні. |
| R5 Негативні сценарії | FAIL | `GET /api/users` не покритий. Для POST немає 400 і ряду 422. |
| R6 Секрети / URL | PASS | Токен з фікстури, шляхи відносні, тестові токени через `uuid`. |
| R7 Параметризація | PASS | Параметризовано age (39), name (55), email (84), auth (94, 198), missing id (185), route (224). |
| R8 Allure | PASS | `allure.feature` у `pytestmark` (12), `allure.title` на кожному тесті, кроки у фікстурах і `ApiClient`. |
| R9 Прибирання даних | FAIL | Прибирання в тілі тесту (48, 61), а не в teardown. |

## Детерміновані перевірки
- `python .claude/hooks/lint_and_check.py --files tests/api/test_users_api.py` → `exit=0`, порушень немає.
- `ruff check tests/api/test_users_api.py` → `All checks passed!`

## Знахідки

| Severity | Правило | Файл:рядок | Проблема | Рекомендація |
|---|---|---|---|---|
| Major | R1 | tests/api/test_users_api.py:59-61 | `test_create_user_name_equivalence_classes` перевіряє лише статус. Для 422 не перевірено текст помилки, для 201 — `name`, `id`, `email`. Тест може пройти з неправильною причиною відмови. | 422: `assert resp.json()["error"] == "name must be 2..50 characters"`. 201: `assert body["name"] == name`, `assert isinstance(body["id"], int)`. |
| Minor | R1 | tests/api/test_users_api.py:97-100 | `test_users_endpoints_require_auth` перевіряє лише 401 без тіла. | Додати `assert resp.json()["error"] == "unauthorized"`. |
| Minor | R9 | tests/api/test_users_api.py:44-48, 60-61 | `api.delete(...)` після assert-ів у тілі тесту: при падінні assert або хибному 201 користувач лишиться. | Фікстура-фабрика з `yield` + cleanup у `finally`, або `request.addfinalizer` одразу після створення. |
| Minor | R2 | tests/api/test_users_api.py:76, 95 | Хардкод `/api/users/999999` і `DELETE /api/users/1` — на спільному стенді ID може існувати. | Використати `deleted_user_id` (як у рядку 215). |
| Minor | R7 | tests/api/test_users_api.py:186-188 | Умовна логіка `if user_id == "deleted": request.getfixturevalue(...)`. | Розділити на два тести: `deleted_user_id` і параметризований для `"0"`, `"-1"`, `"abc"`, `""`. |
| Minor | R5 | tests/api/test_users_api.py:84 | У параметризації email немає `""`, `None`, `123`. | Додати ці кейси (`validate_user`, `app/demo_server.py:84`). |
| Minor | R8 | tests/api/test_users_api.py:40, 56, 85 | Немає явних `allure.step` у тестах (кроки лише з `ApiClient`). | За бажання обгорнути setup/assert-и в `allure.step`. |

## Відсутні сценарії (запропонувати /gen-test)

Звірено з `app/demo_server.py`.

**POST /api/users — 400 (`app/demo_server.py:144-145`)**
- Невалідний JSON (`b"{not json"`) → 400, `error == "body must be a JSON object"`.
- Тіло — JSON-масив або рядок (`[]`, `"x"`) → 400.

**POST /api/users — 422 (`validate_user`, 79-88)**
- `{}`; окремо без `name` / `email` / `age` → 422.
- `name = "   "` та `" A "` (після `strip`) → 422; `" Al "` → 201, `name == "Al"`.
- Межа `name` 49 символів → 201.
- `age`: `"30"`, `30.5`, `True`, `None` → 422, `"age" in error`.
- `email`: `""`, `None`, `123` → 422, `error == "email is invalid"`.

**GET /api/users (126-133) — не покритий**
- З токеном → 200, `items` містить створеного користувача, `count == len(items)`.
- `?min_age=30` фільтрує (age=20 vs age=40).
- `?min_age=abc` → очікувано 400/422; сервер робить `int(...)` без перевірки (рядок 132) — ймовірний 500, кандидат у баг для `/analyze-fail`.
- Без токена → 401 з `error == "unauthorized"`.

**Авторизація POST / GET**
- POST з невалідним токеном, схемою `Token <valid>`, порожнім Bearer → 401.
- GET `/api/users/{id}` без токена / з невалідним → 401.
- POST з невалідним body без токена → 401 (авторизація перед валідацією, 156-158).

**GET /api/users/{id}**
- `abc`, `-1`, `0` → 404, `error == "user not found"` (для DELETE вже є, для GET — ні).

**Інше**
- Дублікат email: SUT зараз повертає 201 обидва рази — потрібне уточнення вимоги (якщо унікальність передбачена → баг, 409/422).
- POST 201: перевіряти, що `email` і `name` збігаються з надісланими.
