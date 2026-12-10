"""UI-тести логіну (Selenium + Page Object Model, лише явні очікування).

Відрефакторено скілом locator-healer: крихкі `//form/input[1]` → `[data-test='username']`.
"""

import allure
import pytest

from pages.login_page import LoginPage

pytestmark = [pytest.mark.ui, allure.feature("Login UI")]


@allure.title("Сторінка логіну відкривається")
def test_login_page_opens(driver, base_url):
    page = LoginPage(driver, base_url).open()

    assert page.text_of(LoginPage.TITLE) == "QA Demo Shop"
    assert "Login" in driver.title


@allure.title("Успішний вхід показує привітання")
def test_successful_login_shows_welcome(driver, base_url, credentials):
    page = LoginPage(driver, base_url).open().login(**credentials)

    assert page.welcome_text() == f"Вітаємо, {credentials['username']}!"


@allure.title("Невірні дані: {case}")
@pytest.mark.parametrize(
    ("case", "username", "password", "expected"),
    [
        ("невірний пароль", "qa_user", "bad-pass", "Invalid username or password"),
        ("порожні поля", "", "", "Username and password are required"),
    ],
)
def test_login_with_invalid_data_shows_error(driver, base_url, case, username, password, expected):
    page = LoginPage(driver, base_url).open().login(username, password)

    assert page.error_text() == expected
