# AI_WORKFLOW_DEMO — доказ роботи ШІ-системи

Усі логи нижче — реальний вивід хуків і тестів цього репозиторію (Python 3.13, pytest 8.3, behave 1.2.6, ruff).
Відтворити їх можна командами з розділу «Як відтворити».

**Поточний стан набору:** `pytest` → **32 passed, 2 xfailed (BUG-001), 4 skipped (UI без браузера локально)**;
`behave` → **4 scenarios passed**; `pre-commit run --all-files` → усі 5 хуків Passed.

| Автотест | Як створено |
|---|---|
| `tests/api/test_users_api.py` (17 кейсів) | `/gen-test POST /api/users` + скіл `test-design` (EP, BVA) |
| `tests/api/test_auth_api.py` (8 кейсів) | `/gen-test POST /api/login` + таблиця рішень R1–R5 |
| `tests/api/test_email_format_api.py` (5 кейсів) | `/gen-test REQ-USR-03` → падіння → `/analyze-fail` → BUG-001 |
| `tests/api/test_health_contract_api.py` | `/gen-test GET /api/health` → Stop-хук зловив помилку тесту → виправлено |
| `tests/ui/test_login_ui.py` + `pages/` (4 кейси) | `/gen-test сторінка /login` + рефакторинг скілом `locator-healer` |
| `features/login.feature` (4 сценарії) | скіл `bdd-gherkin` з REQ-AUTH-01 |

---

## 1. Виклик кастомної команди: `/gen-test`

**Промпт у Claude Code:**
```
/gen-test REQ-USR-03: email користувача має формат local@domain.tld
```

**Що зробив агент (за `.claude/commands/gen-test.md`):**
1. Визначив тип → API → `tests/api/test_email_format_api.py`.
2. Прочитав `CLAUDE.md`, `.claude/rules/api-requests.md`, `reporting-logging.md`, фікстури з `tests/conftest.py`.
3. Скіл `test-design` доповнив `docs/test-design/TD-001-user-registration.md`: новий невалідний клас **N11** (домен без крапки) → TC-16.
4. Згенерував параметризований тест (3 позитивні + 2 негативні кейси) з `allure.feature/story/title`.
5. PostToolUse-хук: ruff + QA-антипатерни → без зауважень. Прогін:

```
$ python -m pytest tests/api/test_email_format_api.py -q
E   AssertionError: expected 422 for 'user@localhost', got 201: {"id": 4, "name": "Email Check", "email": "user@localhost", "age": 25}
E   assert 201 == 422
FAILED tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected[user@localhost]
FAILED tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected[user@domain]
2 failed, 3 passed in 0.55s
```
6. За правилом «не підганяти тест під SUT» агент не змінив очікування й запропонував `/analyze-fail`.

**Підсумок команди:**
```
✅ /gen-test: API тест для REQ-USR-03 (email format)
Файли: tests/api/test_email_format_api.py, docs/test-design/TD-001-user-registration.md
Тест-дизайн: TD-001 (техніки: EP, BVA, decision table)
Кейси: 5 (позитивні: 3, негативні: 2)
Прогін: 3 passed, 2 failed → поведінка SUT суперечить REQ-USR-03 → /analyze-fail
```

## 2. Баг-репорт від скіла `failure-triage` (`/analyze-fail`)

```
/analyze-fail tests/api/test_email_format_api.py::test_email_without_domain_dot_rejected
```
```
🔎 /analyze-fail — test_email_without_domain_dot_rejected[user@localhost|user@domain]
Категорія: 🐞 Product defect (впевненість: High)
Факти: expected 422 "email is invalid" / actual 201 Created; відтворюваність: 3/3
Причина (гіпотеза): validate_user() перевіряє лише наявність '@', домен не валідується
Дія: баг-репорт docs/bug-reports/BUG-001-email-domain-validation.md; тест → xfail(strict=True, reason="BUG-001")
```
Повний баг-репорт у форматі Jira (Summary, Steps to Reproduce, Actual/Expected, Severity **Major**, Priority **P2**):
👉 [`docs/bug-reports/BUG-001-email-domain-validation.md`](docs/bug-reports/BUG-001-email-domain-validation.md)

Результат тест-дизайну (EP + BVA + таблиця рішень + трасування на автотести):
👉 [`docs/test-design/TD-001-user-registration.md`](docs/test-design/TD-001-user-registration.md)

## 3. Спрацювання хуків

### 3.1 PreToolUse — `block_secrets.py` (захисний guardrail)
Агент намагається записати тест із токеном і паролем, прочитати `.env` і зробити force-push:
```
$ PreToolUse: Write tests/api/test_payments_api.py (з хардкодом)
🛑 [block_secrets] Дію заблоковано guardrail-хуком:
  - tests/api/test_payments_api.py: GitHub token: 'ghp_FAKEexam…'
  - tests/api/test_payments_api.py: Hardcoded password/secret/token: 'API_KEY = "g…'
Підказка: читайте секрети з env (config/settings.py, os.getenv) або .env.example з плейсхолдером; небезпечні команди виконує лише людина.
exit code: 2

$ PreToolUse: Bash  cat .env
🛑 [block_secrets] Дію заблоковано guardrail-хуком:
  - Небезпечна команда (читання/вивід .env із секретами): cat .env
exit code: 2

$ PreToolUse: Bash  git push --force origin main
🛑 [block_secrets] Дію заблоковано guardrail-хуком:
  - Небезпечна команда (git push --force): git push --force origin main
exit code: 2

$ PreToolUse: Write tests/api/test_ok.py (пароль з env)
exit code: 0
```
`exit 2` → Claude Code скасовує виклик інструмента і показує агенту stderr, тож він переписує код через `settings.API_PASSWORD`.

### 3.2 PostToolUse — `lint_and_check.py` (якість коду)
Агент згенерував «поганий» UI-тест `tests/ui/test_cart_ui.py` (sleep, абсолютний XPath, тест без assert, requests без timeout):
```
$ PostToolUse після Write tests/ui/test_cart_ui.py
⚠️  [lint_and_check] Знайдено проблеми якості — виправте перед продовженням:
  tests/ui/test_cart_ui.py:14:12: S113 Probable use of `requests` call without timeout
  tests/ui/test_cart_ui.py:7: QA002 тест 'test_add_to_cart' не містить assert
  tests/ui/test_cart_ui.py:10: QA001 time.sleep() в UI-коді заборонено — використайте WebDriverWait/expected_conditions (BasePage.visible)
  tests/ui/test_cart_ui.py:14: QA003 requests.get() без timeout — використайте utils.api_client.ApiClient
  tests/ui/test_cart_ui.py:9: QA004 крихкий локатор (абсолютний/індексний XPath) — використайте data-test CSS (скіл locator-healer)
exit code: 2
```

### 3.3 Stop — `run_affected_tests.sh` (верифікація)
Агент додав `tests/api/test_health_contract_api.py` і хоче завершити задачу. Хук запускає лише змінені тести:
```
$ Stop hook (агент намагається завершити задачу)
▶ [verify] pytest tests/api/test_health_contract_api.py
>       assert resp.headers["Content-Type"] == "application/json"
E       AssertionError: assert 'application/...charset=utf-8' == 'application/json'
E         - application/json
E         + application/json; charset=utf-8
FAILED tests/api/test_health_contract_api.py::test_health_returns_json_content_type
1 failed in 0.52s
🛑 [verify] Змінені тести НЕ пройшли. Задачу не можна завершити — виправте падіння (див. .claude/hooks/last_verification.log, /analyze-fail .claude/hooks/last_verification.log).
exit code: 2
```
Тріаж: 🧪 **Test issue** (надто строга перевірка заголовка; специфікація HTTP дозволяє `; charset=utf-8`).
Агент замінив перевірку на `.startswith("application/json")` і додав assert на тіло:
```
$ Stop hook (після виправлення)
▶ [verify] pytest tests/api/test_health_contract_api.py
.                                                                        [100%]
1 passed in 0.51s
✅ [verify] Усі змінені тести пройшли.
exit code: 0

$ Stop hook (змінено features/login.feature)
▶ [verify] behave --dry-run (перевірка синтаксису Gherkin)
▶ [verify] behave features
4 scenarios passed, 0 failed, 0 skipped
✅ [verify] Усі змінені тести пройшли.
exit code: 0
```

### 3.4 Git pre-commit (ті самі перевірки для людей і CI)
```
$ pre-commit run --all-files
Guardrail: блокування секретів.............................................................Passed
Quality: ruff..............................................................................Passed
Quality: QA-антипатерни (sleep в UI, тести без assert, крихкі XPath).......................Passed
Verification: behave --dry-run.............................................................Passed
Verification: запуск змінених тестів.......................................................Passed
```

## 4. `/review-qa` (субагент `qa-reviewer`, read-only)
```
/review-qa tests/api/test_users_api.py
```
Вердикт **⚠️ Approve with comments**: PASS 6 / FAIL 3. Знайдено відсутні сценарії DELETE (204/404),
фільтр `min_age`, assert лише на статус у 401-тесті, прибирання даних у тілі тесту.
👉 [`docs/reviews/REVIEW-2026-12-11-test_users_api.md`](docs/reviews/REVIEW-2026-12-11-test_users_api.md)

## 5. Скіл `locator-healer` (рефакторинг UI)
| Елемент | Було | Бал | Стало | Бал |
|---|---|---|---|---|
| Поле логіну | `//form/input[1]` | 1 | `[data-test='username']` | 5 |
| Поле пароля | `//form/input[2]` | 1 | `[data-test='password']` | 5 |
| Кнопка | `/html/body/form/button` | 1 | `[data-test='login-button']` | 5 |
| Помилка | `.error` | 2 | `[data-test='error-message']` | 5 |
| Привітання | `//div[3]` | 1 | `//div[@data-test='welcome-banner']` | 5 |

Тести змін не потребували: вони працюють через методи `LoginPage`.

## 6. BDD (скіл `bdd-gherkin`)
```
$ python -m behave -f progress features
features/login.feature  ....
1 feature passed, 0 failed, 0 skipped
4 scenarios passed, 0 failed, 0 skipped
16 steps passed, 0 failed, 0 skipped
```

## 7. Allure
```
$ pytest --alluredir=allure-results
32 passed, 4 skipped, 2 xfailed in 3.32s
$ behave -f allure_behave.formatter:AllureFormatter -o allure-results features
4 scenarios passed
$ allure serve allure-results
```
Кожен API-виклик — окремий `allure.step` з JSON-вкладенням запиту/відповіді; UI-падіння — зі скриншотом.
У CI (`.github/workflows/qa.yml`) звіт збирається з історією та публікується в GitHub Pages.

## Як відтворити
```bash
export CLAUDE_PROJECT_DIR=$PWD
echo '{"tool_name":"Bash","tool_input":{"command":"cat .env"}}' | python3 .claude/hooks/block_secrets.py; echo $?
echo '{"tool_name":"Write","tool_input":{"file_path":"tests/ui/test_login_ui.py"}}' | python3 .claude/hooks/lint_and_check.py; echo $?
echo '{"stop_hook_active": false}' | bash .claude/hooks/run_affected_tests.sh; echo $?
pre-commit run --all-files
```
