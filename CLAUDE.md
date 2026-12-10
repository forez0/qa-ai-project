# CLAUDE.md — контекст AI-Native QA репозиторію

> Головний файл інструкцій для ШІ-агента (Claude Code). Для Cursor/Codex та інших агентів той самий
> зміст у `AGENTS.md`. Читайте цей файл перед будь-якою задачею — тут архітектура, команди та межі.

## 1. Що це за проєкт
Навчальний QA-репозиторій з вбудованою ШІ-системою. Об'єкт тестування (SUT) — **QA Demo Shop**
(`app/demo_server.py`): REST API (`/api/login`, `/api/users`, `/api/health`) + HTML-сторінка логіну.
SUT піднімається автоматично фікстурою `base_url` на вільному порту, тому тести працюють офлайн.

## 2. Стек
- Python 3.11+, **pytest** (раннер), **requests** (API), **Selenium 4** (UI, Page Object Model),
  **behave** (BDD/Gherkin), **allure-pytest / allure-behave** (звіти), **ruff** (лінтер).
- CI: GitHub Actions (`.github/workflows/qa.yml`) + Docker (`Dockerfile`), pre-commit (`.pre-commit-config.yaml`).

## 3. Структура
```
app/            SUT (не тестовий код; змінювати лише за прямим запитом)
config/         settings.py — усі налаштування з env (BASE_URL, API_PASSWORD, HEADLESS…)
utils/          api_client.py — обгортка над requests з allure.step і логуванням
pages/          Page Objects (BasePage + сторінки). Локатори ЛИШЕ тут.
tests/api/      API-тести (marker: api)
tests/ui/       UI-тести (marker: ui)
tests/conftest.py  фікстури: base_url, credentials, auth_token, api, created_user, driver
features/       *.feature + steps/ + environment.py (behave)
docs/           test-design/, bug-reports/, reviews/ — артефакти, створені скілами
.claude/        rules/, skills/, commands/, agents/, hooks/, settings.json
```

## 4. Команди
| Дія | Команда |
|---|---|
| Встановити залежності | `pip install -r requirements.txt` |
| Усі pytest-тести | `pytest` |
| Лише API / UI / smoke | `pytest -m api` · `pytest -m ui` · `pytest -m smoke` |
| BDD | `behave features` (синтаксис: `behave --dry-run features`) |
| Allure-результати | `pytest --alluredir=allure-results && behave -f allure_behave.formatter:AllureFormatter -o allure-results features` |
| Allure-звіт | `allure serve allure-results` або `allure generate allure-results -o allure-report --clean` |
| Лінтер | `ruff check .` · `ruff format .` |
| Хуки вручну | `pre-commit run --all-files` |
| Проти іншого стенду | `BASE_URL=https://staging.example API_PASSWORD=*** pytest -m api` |

## 5. Глобальні правила (обов'язкові завжди)
1. **Жодних секретів у коді.** Паролі/токени — лише через `config/settings.py` (env). Хук `block_secrets.py` блокує порушення.
2. **Жодного `time.sleep()`** у тестах і Page Objects — лише явні очікування (`BasePage.visible/clickable`).
3. **Кожен тест має assert** і перевіряє і статус-код, і тіло відповіді (для API).
4. **Тести незалежні**: дані створюються фікстурою та прибираються в teardown; порядок запуску не важливий.
5. **Параметризація** замість копіпасту (`@pytest.mark.parametrize` з `id=`).
6. **Allure**: `allure.feature` на модуль, `allure.title` на тест, кроки через `allure.step`.
7. Нові тести кладіть у правильну директорію (`tests/api`, `tests/ui`, `features`) і з правильним маркером.
8. Не змінюйте `app/` для того, щоб тест «позеленів» — якщо SUT поводиться не за вимогою, це **баг** → `/analyze-fail`.
9. Задача вважається завершеною лише після зеленого Stop-хука `run_affected_tests.sh`.

## 6. Контекстні правила (підвантажуються за шляхами)
- `.claude/rules/ui-selenium-pom.md` → `tests/ui/**`, `pages/**`
- `.claude/rules/api-requests.md` → `tests/api/**`, `utils/**`
- `.claude/rules/reporting-logging.md` → `tests/**`, `conftest.py`, `features/**`
- `.claude/rules/bdd-behave.md` → `features/**`

## 7. ШІ-інструменти репозиторію
- **Скіли**: `test-design`, `failure-triage`, `bdd-gherkin`, `locator-healer` (`.claude/skills/*/SKILL.md`)
- **Команди**: `/gen-test`, `/review-qa`, `/analyze-fail` (`.claude/commands/`)
- **Субагенти**: `qa-reviewer` (read-only), `test-writer` (write + pytest) (`.claude/agents/`)
- **MCP**: `.mcp.json` — playwright (інспекція DOM), sqlite (стан тестових даних), github (PR/issues)
- **Хуки**: PreToolUse `block_secrets.py`, PostToolUse `lint_and_check.py`, Stop `run_affected_tests.sh`

## 8. Мова
Відповіді, баг-репорти, тест-кейси — українською. Ідентифікатори коду, назви тестів, Gherkin-ключові слова — англійською.
