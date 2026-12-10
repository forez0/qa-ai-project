"""Базовий Page Object: лише явні очікування (WebDriverWait), жодного time.sleep()."""

from __future__ import annotations

import allure
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from config import settings

Locator = tuple[str, str]


class BasePage:
    path = "/"

    def __init__(self, driver: WebDriver, base_url: str) -> None:
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.wait = WebDriverWait(driver, settings.EXPLICIT_WAIT)

    def open(self):
        with allure.step(f"Відкрити сторінку {self.path}"):
            self.driver.get(f"{self.base_url}{self.path}")
        return self

    def visible(self, locator: Locator) -> WebElement:
        return self.wait.until(ec.visibility_of_element_located(locator))

    def clickable(self, locator: Locator) -> WebElement:
        return self.wait.until(ec.element_to_be_clickable(locator))

    def type(self, locator: Locator, text: str) -> None:
        field = self.visible(locator)
        field.clear()
        field.send_keys(text)

    def text_of(self, locator: Locator) -> str:
        return self.visible(locator).text
