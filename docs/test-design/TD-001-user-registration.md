# TD-001: Створення користувача та логін (QA Demo Shop API)

> Створено скілом **test-design** (`.claude/skills/test-design/SKILL.md`) через `/gen-test POST /api/users`.

**Вимоги:**
- **REQ-USR-01** `name` — рядок 2..50 символів (пробіли по краях обрізаються).
- **REQ-USR-02** `age` — ціле число в діапазоні 18..120 включно.
- **REQ-USR-03** `email` — формат `local@domain.tld`: непорожня локальна частина, домен з крапкою, TLD ≥ 2 літер.
- **REQ-USR-04** Створення/читання/видалення користувачів — лише з Bearer-токеном, інакше 401.
- **REQ-AUTH-01** Логін: обидва поля обов'язкові (400), невірна пара → 401 без розкриття, що саме невірне; успіх → токен.

**Техніки:** класи еквівалентності (EP), аналіз граничних значень (BVA), таблиця рішень (DT).

## Припущення
- Межі `age` і довжини `name` — включні (за формулюванням «в діапазоні … включно»).
- `age` типу `bool`/`float` вважається невалідним типом (JSON `true` не є цілим віком).

## 1. Класи еквівалентності
| Параметр | Валідні класи | Невалідні класи |
|---|---|---|
| name | V1: рядок 2..50 | N1: порожній; N2: довжина 1; N3: довжина > 50; N4: не рядок (число) |
| age | V2: ціле 18..120 | N5: < 18; N6: > 120; N7: не ціле (рядок, float, bool) |
| email | V3: `local@domain.tld` | N8: без `@`; N9: порожня локальна частина `@x.y`; N10: порожній домен `user@`; **N11: домен без крапки `user@localhost`** |
| token | V4: валідний Bearer | N12: відсутній |

## 2. Граничні значення
| Параметр | min-1 | min | min+1 | max-1 | max | max+1 |
|---|---|---|---|---|---|---|
| age | 17 → 422 | 18 → 201 | 19 → 201 | 119 → 201 | 120 → 201 | 121 → 422 |
| len(name) | 1 → 422 | 2 → 201 | 3 → 201 | 49 → 201 | 50 → 201 | 51 → 422 |

## 3. Таблиця рішень — логін (REQ-AUTH-01)
| Умова / Правило | R1 | R2 | R3 | R4 | R5 | R6 |
|---|---|---|---|---|---|---|
| username заповнено | N | Y | N | Y | Y | Y |
| password заповнено | N | N | Y | Y | Y | Y |
| користувач існує | – | – | – | Y | N | Y |
| пароль вірний | – | – | – | N | – | Y |
| **Дія: статус** | 400 | 400 | 400 | 401 | 401 | 200 + token |
| **Повідомлення** | required | required | required | Invalid… | Invalid… | – |

R4 і R5 мають однакову відповідь — навмисно (не розкривати існування логіна).

## 4. Тест-кейси
| ID | Назва | Техніка | Дані | Очікуваний результат | Пріоритет |
|---|---|---|---|---|---|
| TC-01..06 | Межі age | BVA | 17,18,19,119,120,121 | 422/201/201/201/201/422 | High |
| TC-07..12 | Класи name | EP+BVA | "", "A", "Al", 50×N, 51×N, 12345 | 422/422/201/201/422/422 | Medium |
| TC-13..15 | Невалідний email N8–N10 | EP | `no-at-sign.test`, `@example.test`, `user@` | 422 `email is invalid` | High |
| TC-16 | Email без крапки в домені N11 | EP | `user@localhost` | 422 `email is invalid` | Medium |
| TC-17 | GET існуючого | EP | id з фікстури | 200, тіло = створене | High |
| TC-18 | GET неіснуючого | EP | 999999 | 404 | Medium |
| TC-19..21 | Без токена | EP | GET/POST/DELETE | 401 | High |
| TC-22..27 | Логін R1–R6 | DT | див. таблицю | див. таблицю | High |

## 5. Трасування на автотести
| TC | Автотест |
|---|---|
| TC-01..06 | `tests/api/test_users_api.py::test_create_user_age_boundaries` |
| TC-07..12 | `tests/api/test_users_api.py::test_create_user_name_equivalence_classes` |
| TC-13..15 | `tests/api/test_users_api.py::test_create_user_invalid_email_rejected` |
| TC-16 | `tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected` → **BUG-001** |
| TC-17,18 | `test_get_user_by_id_returns_created_user`, `test_get_missing_user_returns_404` |
| TC-19..21 | `test_users_endpoints_require_auth` |
| TC-22..26 | `tests/api/test_auth_api.py::test_login_negative_decision_table` (R1–R5) |
| TC-27 | `test_login_with_valid_credentials_returns_token` (R6), `features/login.feature` |
