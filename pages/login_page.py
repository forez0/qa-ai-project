"""Page Object сторінки логіну. Локатори — стабільні CSS за data-test атрибутами."""

from __future__ import annotations

import allure
from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    TITLE = (By.CSS_SELECTOR, "[data-test='page-title']")
    USERNAME = (By.CSS_SELECTOR, "[data-test='username']")
    PASSWORD = (By.CSS_SELECTOR, "[data-test='password']")
    SUBMIT = (By.CSS_SELECTOR, "[data-test='login-button']")
    ERROR = (By.CSS_SELECTOR, "[data-test='error-message']")
    WELCOME = (By.XPATH, "//div[@data-test='welcome-banner']")

    @allure.step("Увійти як '{username}'")
    def login(self, username: str, password: str) -> LoginPage:
        self.type(self.USERNAME, username)
        self.type(self.PASSWORD, password)
        self.clickable(self.SUBMIT).click()
        return self

    def error_text(self) -> str:
        return self.text_of(self.ERROR)

    def welcome_text(self) -> str:
        return self.text_of(self.WELCOME)
