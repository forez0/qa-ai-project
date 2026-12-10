---
description: Правила для pytest-фікстур, логування та Allure-звітів
paths:
  - "tests/**/*.py"
  - "**/conftest.py"
  - "features/**/*.py"
  - "utils/**/*.py"
---

# Фікстури pytest, логування, Allure

## Allure
- Модуль: `pytestmark = [pytest.mark.<type>, allure.feature("<Функціональність>")]`.
- Тест: `@allure.title("Зрозуміла назва — що перевіряємо → очікування")`, за потреби `@allure.story`.
- Кроки: `with allure.step("...")` у тестах/фікстурах або `@allure.step` на методах Page Object / клієнта.
- Вкладення: JSON запиту/відповіді (вже робить `ApiClient`), скриншот при падінні UI (фікстура `driver`).
- Результати — у `allure-results/` (`--alluredir=allure-results`), не комітити.

## Логування
- `logger = logging.getLogger(__name__)`, без `print()`.
- Рівні: `DEBUG` — деталі (заголовки, DOM), `INFO` — кроки та запити, `WARNING` — ретраї/деградація,
  `ERROR` — неочікувані винятки. Файл — `reports/pytest.log` (налаштовано в `pyproject.toml`).
- Ніколи не логуйте секрети/токени повністю.

## Фікстури
- Спільні фікстури — у `tests/conftest.py`; scope мінімально потрібний (`session` для SUT/токена, `function` для даних).
- Setup/teardown через `yield`; teardown має прибрати створені дані навіть після падіння.
- Фікстура називається іменником (`created_user`, `api`), не дієсловом.

## Назви тестів
- `test_<об'єкт>_<умова>_<очікуваний результат>`; ID параметрів читаються як тест-кейси
  (`"age=17 (min-1) -> 422"`).
