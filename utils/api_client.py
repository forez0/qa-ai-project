"""Тонкий клієнт над requests: базовий URL, таймаути, токен із фікстури, Allure-кроки."""

from __future__ import annotations

import json
import logging

import allure
import requests

from config import settings

logger = logging.getLogger(__name__)


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers["Content-Type"] = "application/json"
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}{path}"
        kwargs.setdefault("timeout", settings.REQUEST_TIMEOUT)
        with allure.step(f"{method} {path}"):
            logger.info("→ %s %s body=%s", method, url, kwargs.get("json"))
            response = self.session.request(method, url, **kwargs)
            logger.info("← %s %s", response.status_code, response.text[:300])
            allure.attach(
                json.dumps(
                    {"request": kwargs.get("json"), "status": response.status_code, "response": response.text[:2000]},
                    ensure_ascii=False,
                    indent=2,
                ),
                name=f"{method} {path}",
                attachment_type=allure.attachment_type.JSON,
            )
            return response

    def get(self, path: str, **kw) -> requests.Response:
        return self.request("GET", path, **kw)

    def post(self, path: str, **kw) -> requests.Response:
        return self.request("POST", path, **kw)

    def delete(self, path: str, **kw) -> requests.Response:
        return self.request("DELETE", path, **kw)
