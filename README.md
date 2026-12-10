# QA AI-Native Repository — Проєкт №3 «ШІ в тестуванні»

Тестовий репозиторій з вбудованою ШІ-системою для Claude Code (сумісний з Cursor/Codex через `AGENTS.md`):
правила, скіли, slash-команди, детерміновані хуки, субагенти, MCP і CI з Allure.
Об'єкт тестування — **QA Demo Shop** (`app/demo_server.py`, REST API + сторінка логіну), тому все працює офлайн.

## Швидкий старт
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # для чужого стенду: BASE_URL, API_PASSWORD
pre-commit install

pytest                         # API + UI (SUT стартує автоматично)
pytest -m api                  # лише API · -m ui · -m smoke
behave features                # BDD
pytest --alluredir=allure-results && behave -f allure_behave.formatter:AllureFormatter -o allure-results features
allure serve allure-results    # звіт Allure (потрібен allure CLI)
docker build -t qa-ai . && docker run --rm qa-ai              # усе в Docker
```
UI-тести потребують Chrome + сумісного ChromeDriver (`CHROMEDRIVER_PATH`); якщо браузера немає, вони
пропускаються (skip), а не падають. У CI драйвер ставиться автоматично.

## Архітектура ШІ-системи
```
qa-ai-project/
├── CLAUDE.md / AGENTS.md        # 2.1 головний контекст: структура, команди, стек, глобальні правила
├── .mcp.json                    # 2.5 MCP: playwright (DOM), sqlite (дані), github (PR) — без секретів
├── .claude/
│   ├── settings.json            # 2.4 права (allow/ask/deny) + хуки PreToolUse / PostToolUse / Stop
│   ├── rules/                   # 2.1 контекстні правила з frontmatter `paths:`
│   │   ├── ui-selenium-pom.md     → tests/ui/**, pages/**
│   │   ├── api-requests.md        → tests/api/**, utils/**
│   │   ├── reporting-logging.md   → tests/**, conftest.py, features/**
│   │   └── bdd-behave.md          → features/**
│   ├── skills/                  # 2.2 скіли: тригери, вхід, кроки, шаблон результату
│   │   ├── test-design/           EP, BVA, decision table, pairwise → тест-кейси
│   │   ├── failure-triage/        тріаж падінь + баг-репорт Jira
│   │   ├── bdd-gherkin/           вимоги → .feature + steps (behave)
│   │   └── locator-healer/        стабілізація XPath/CSS локаторів
│   ├── commands/                # 2.3 /gen-test, /review-qa, /analyze-fail
│   ├── agents/                  # 2.5 qa-reviewer (read-only), test-writer (write + pytest)
│   └── hooks/                   # 2.4 block_secrets.py, lint_and_check.py, run_affected_tests.sh
├── .pre-commit-config.yaml      # 2.4 ті самі хуки як git pre-commit
├── .github/workflows/qa.yml     # 2.5 CI: pre-commit → pytest + behave → Allure → GitHub Pages
├── Dockerfile                   # 2.5 запуск у контейнері
├── app/                         # SUT
├── config/ utils/ pages/        # налаштування з env, ApiClient, Page Objects
├── tests/api, tests/ui          # 2.6 автотести (38 pytest-кейсів)
├── features/                    # 2.6 BDD (4 сценарії)
├── docs/                        # артефакти скілів: test-design, bug-reports, reviews
└── AI_WORKFLOW_DEMO.md          # 2.6 доказ роботи: команди, хуки, баг-репорт, тест-дизайн
```

### Як компоненти працюють разом
```
 вимога ──/gen-test──► test-design skill ──► тест (test-writer)
                                              │ PreToolUse: block_secrets  (секрети, rm -rf, force-push → BLOCK)
                                              │ PostToolUse: lint_and_check (ruff + sleep/assert/XPath/timeout)
                                              ▼
                                   Stop: run_affected_tests (pytest / behave змінених) ──✗──► /analyze-fail
                                              │✓                                              │
                                 /review-qa (qa-reviewer, read-only)        failure-triage → BUG-NNN.md
                                              ▼
                           git commit → pre-commit → GitHub Actions → Allure report
```

### Хуки (детерміновані запобіжники)
| Хук | Подія | Що робить | Блокує |
|---|---|---|---|
| `block_secrets.py` | PreToolUse `Write\|Edit\|MultiEdit\|Bash`, pre-commit | шукає AWS/GitHub/OpenAI/Slack ключі, JWT, приватні ключі, `password="..."`; небезпечні команди (`rm -rf /`, `git push --force`, `curl \| sh`, `cat .env`, `--no-verify`, `DROP TABLE`) | exit 2 |
| `lint_and_check.py` | PostToolUse `Write\|Edit\|MultiEdit`, pre-commit | `ruff check` + AST: QA001 `time.sleep` в UI, QA002 тест без assert, QA003 requests без timeout, QA004 крихкий XPath | exit 2 → агент виправляє |
| `run_affected_tests.sh` | Stop, pre-commit | pytest для змінених тестів (для змін у `pages/ utils/ app/` — весь API-набір), `behave --dry-run` + прогін для `.feature` | exit 2 → задачу не можна завершити |

### Субагенти
| Агент | Інструменти | Роль |
|---|---|---|
| `qa-reviewer` | Read, Grep, Glob, `ruff check`, `git diff`, `lint_and_check.py` | рев'ю без права змінювати файли |
| `test-writer` | + Write, Edit, `pytest`, `behave`, `ruff format` | пише тести; не має доступу до `app/`, хуків, git push |

### MCP (`.mcp.json`)
- **playwright**: інспекція DOM для `locator-healer` (snapshot, перевірка унікальності локатора).
- **sqlite**: перевірка стану тестових даних (`reports/test_data.db`).
- **github**: файли PR для `/review-qa <PR>`; токен лише зі змінної середовища `GITHUB_PERSONAL_ACCESS_TOKEN`.

## Результати
`pytest`: 32 passed, 2 xfailed (відомий BUG-001), 4 UI skipped локально без браузера · `behave`: 4/4 ·
`pre-commit`: 5/5 Passed. Деталі в [AI_WORKFLOW_DEMO.md](AI_WORKFLOW_DEMO.md).
