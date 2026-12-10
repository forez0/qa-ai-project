---
description: Правила для UI-тестів (Selenium) і Page Objects
paths:
  - "tests/ui/**/*.py"
  - "pages/**/*.py"
---

# UI-тести: Selenium + Page Object Model

## Архітектура
- **Обов'язково POM.** Тест не знає локаторів і не викликає `driver.find_element` напряму.
  Усі локатори — атрибути класу сторінки в `pages/` у форматі `NAME = (By.CSS_SELECTOR, "...")`.
- Кожна сторінка наслідує `pages.base_page.BasePage`, має `path` і методи-дії (`login()`),
  які повертають `self` або наступну сторінку (fluent-інтерфейс).
- Методи-дії сторінки позначайте `@allure.step("...")`.

## Локатори (пріоритет)
1. CSS за стабільним атрибутом: `[data-test='login-button']`, `#id`
2. Відносний XPath за атрибутом/текстом: `//div[@data-test='welcome-banner']`, `//button[normalize-space()='Увійти']`
3. ❌ Заборонено: абсолютний XPath (`/html/body/div[2]/...`), індексні (`//form/input[1]`),
   генеровані класи (`.css-1x2y3z`), `By.LINK_TEXT` для локалізованого тексту.

## Очікування
- ❌ **`time.sleep()` заборонено** (хук `lint_and_check.py` блокує — QA001).
- ✅ Лише явні очікування: `BasePage.visible()`, `BasePage.clickable()` або
  `WebDriverWait(driver, settings.EXPLICIT_WAIT).until(ec....)`.
- ❌ Не використовуйте `implicitly_wait` разом з явними очікуваннями.

## Тести
- Фікстура `driver` з `tests/conftest.py` (headless, скриншот в Allure при падінні, `quit()` у teardown).
- Один тест = одна поведінка; негативні сценарії параметризуйте.
- Assert на видимий результат для користувача (текст, стан елемента), а не на внутрішні деталі.
- Маркер `pytestmark = [pytest.mark.ui, allure.feature("...")]`.
