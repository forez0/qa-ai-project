---
description: Створює параметризований автотест (API / UI / BDD) за вимогою, ендпоінтом або сторінкою
argument-hint: <вимога | METHOD /api/endpoint | сторінка /path | bdd: текст вимоги>
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(python -m pytest:*), Bash(python -m behave:*), Bash(ruff check:*)
---

# /gen-test $ARGUMENTS

Ти — QA automation engineer цього репозиторію. Згенеруй автотест для: **$ARGUMENTS**

## Workflow
1. **Визнач тип тесту:**
   - `GET|POST|PUT|DELETE /api/...` або згадка API → **API** → `tests/api/test_<resource>_api.py`
   - сторінка/форма/`/path`/UI → **UI** → Page Object у `pages/<name>_page.py` + `tests/ui/test_<name>_ui.py`
   - префікс `bdd:` або «сценарій/Gherkin» → **BDD** → скіл `bdd-gherkin` → `features/<name>.feature` + steps
2. **Контекст.** Прочитай `CLAUDE.md` і правило для типу (`.claude/rules/api-requests.md` /
   `ui-selenium-pom.md` / `bdd-behave.md` + `reporting-logging.md`). Переглянь `tests/conftest.py` — використовуй
   наявні фікстури (`api`, `anon_api`, `created_user`, `driver`, `credentials`), не дублюй.
3. **Тест-дизайн.** Якщо в `docs/test-design/` немає дизайну для цього об'єкта — застосуй скіл `test-design`
   (мінімум EP + BVA; decision table для комбінацій умов) і збережи `TD-<NNN>`.
4. **Згенеруй код:**
   - позитивні + негативні сценарії, межі — через `@pytest.mark.parametrize` з `pytest.param(..., id=...)`;
   - `pytestmark = [pytest.mark.<api|ui>, allure.feature(...)]`, `@allure.title` на кожен тест;
   - assert статус-коду **і** тіла/видимого результату; дані ізольовані (фікстури, `unique_email`);
   - UI: лише POM + явні очікування, локатори `data-test`/id; **без time.sleep**; без секретів.
5. **Перевір:** `ruff check <файли>` → `python -m pytest <новий файл> -q` (або `python -m behave features/<file>`).
   Якщо тест падає — визнач: помилка тесту (виправ) чи поведінка SUT суперечить вимозі (не «підганяй» тест,
   залиш `pytest.mark.xfail(reason="BUG-NNN", strict=True)` і запусти `/analyze-fail`).
6. Хуки зроблять решту: PostToolUse перевірить лінтер/антипатерни, Stop запустить змінені тести.

## Формат відповіді
```
✅ /gen-test: <тип> тест для <об'єкт>
Файли: <список>
Тест-дизайн: docs/test-design/TD-NNN-...md (техніки: ...)
Кейси: N (позитивні: a, негативні: b, граничні: c)
Прогін: <k passed / xfailed> за <t>s
Далі: /review-qa <файл>
```
