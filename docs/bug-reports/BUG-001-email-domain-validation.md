# BUG-001: [Users API] POST /api/users приймає email без крапки в домені (`user@localhost`)

> Створено скілом **failure-triage** через `/analyze-fail tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected`.

| Поле | Значення |
|---|---|
| Project / Component | QA Demo Shop / Users API — валідація |
| Type | Bug |
| **Severity** | **Major** — у систему потрапляють невалідні контакти; листи на них не доставляться, є обхід (ручне виправлення) |
| **Priority** | **P2** — виправити в поточному спринті (впливає на якість даних, не блокує ключові флоу) |
| Environment | локальний SUT `app/demo_server.py` (QADemoShop/1.0), Python 3.13, pytest 8.3 |
| Found by | `tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected[user@localhost]`, `[user@domain]` |
| Requirement | REQ-USR-03, TD-001 / TC-16 |
| Reproducibility | 3/3 (стабільно) |

## Preconditions
- Сервіс запущено; отримано токен: `POST /api/login` з обліковим записом `qa_user`.

## Steps to Reproduce
1. Надіслати `POST /api/users` з заголовком `Authorization: Bearer <token>` і тілом
   `{"name": "Email Check", "email": "user@localhost", "age": 25}`.
2. Подивитися на статус-код і тіло відповіді.
3. Повторити з `"email": "user@domain"`.

## Actual Result
`201 Created`, користувача створено:
```json
{"id": 4, "name": "Email Check", "email": "user@localhost", "age": 25}
```

## Expected Result
`422 Unprocessable Entity` з тілом `{"error": "email is invalid"}`: за REQ-USR-03 домен має містити крапку та TLD ≥ 2 символів.

## Evidence
```
E   AssertionError: expected 422 for 'user@localhost', got 201: {"id": 4, ... "email": "user@localhost", "age": 25}
E   assert 201 == 422
tests/api/test_email_format_api.py:32: AssertionError
FAILED tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected[user@localhost]
FAILED tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected[user@domain]
```
Позитивні кейси того ж модуля (`qa.user@example.com` тощо) проходять → проблема саме у валідації домену.

## Triage notes
- **Класифікація:** 🐞 Product defect, впевненість **High**: стабільне відтворення, `AssertionError` на бізнес-правилі,
  очікування тесту відповідає тексту вимоги, середовище стабільне (health 200, сусідні тести зелені).
- **Гіпотеза причини:** `app/demo_server.py::validate_user` перевіряє лише наявність `@` і що він не на краях;
  частину після `@` не валідовано.
- **Рекомендація розробникам:** перевіряти email regex-ом на зразок `^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$`.
- **Дії QA:** тест позначено `xfail(strict=True, reason="BUG-001")`; після виправлення він дасть XPASS → зняти маркер.
