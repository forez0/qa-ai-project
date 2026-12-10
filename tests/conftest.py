"""Спільні фікстури: SUT-сервер, креденшели, API-клієнт, ізольовані дані, WebDriver."""

from __future__ import annotations

import logging
import os
import uuid

import allure
import pytest

from config import settings
from utils.api_client import ApiClient

logger = logging.getLogger(__name__)


@pytest.fixture(scope="session")
def base_url():
    """BASE_URL з env або локальний SUT на вільному порту (ізольований стан на сесію)."""
    if settings.BASE_URL:
        yield settings.BASE_URL
        return
    from app.demo_server import start_server

    server, url = start_server()
    logger.info("Local SUT started at %s", url)
    yield url
    server.shutdown()


@pytest.fixture(scope="session")
def credentials():
    """Креденшели лише з env. Для локального SUT — його seed-акаунт (не продакшн-секрет)."""
    password = settings.API_PASSWORD
    if not password and not settings.BASE_URL:
        from app.demo_server import SEED_USERS

        password = SEED_USERS[settings.API_USERNAME]
    if not password:
        pytest.skip("API_PASSWORD не задано в оточенні")
    return {"username": settings.API_USERNAME, "password": password}


@pytest.fixture(scope="session")
def auth_token(base_url, credentials):
    with allure.step("Отримати токен авторизації"):
        resp = ApiClient(base_url).post("/api/login", json=credentials)
    assert resp.status_code == 200, f"Login failed: {resp.status_code} {resp.text}"
    return resp.json()["token"]


@pytest.fixture
def api(base_url, auth_token) -> ApiClient:
    return ApiClient(base_url, token=auth_token)


@pytest.fixture
def anon_api(base_url) -> ApiClient:
    return ApiClient(base_url)


@pytest.fixture
def unique_email() -> str:
    return f"qa_{uuid.uuid4().hex[:8]}@example.test"


@pytest.fixture
def created_user(api, unique_email):
    """Створює користувача для тесту і прибирає його після (ізоляція даних)."""
    with allure.step("Setup: створити тестового користувача"):
        resp = api.post("/api/users", json={"name": "Fixture User", "email": unique_email, "age": 30})
        assert resp.status_code == 201, resp.text
        user = resp.json()
    yield user
    with allure.step("Teardown: видалити тестового користувача"):
        api.delete(f"/api/users/{user['id']}")


# ---------------- UI ----------------
@pytest.fixture
def driver(request):
    selenium = pytest.importorskip("selenium.webdriver")
    options = selenium.ChromeOptions()
    if settings.HEADLESS:
        options.add_argument("--headless=new")
    for arg in ("--no-sandbox", "--disable-dev-shm-usage", "--window-size=1280,900"):
        options.add_argument(arg)
    service = None
    if os.getenv("CHROMEDRIVER_PATH"):
        service = selenium.ChromeService(executable_path=os.environ["CHROMEDRIVER_PATH"])
    try:
        drv = selenium.Chrome(options=options, service=service)
    except Exception as exc:  # браузер недоступний у середовищі → skip, а не fail
        pytest.skip(f"Chrome/WebDriver недоступний: {exc.__class__.__name__}")
    yield drv
    if getattr(request.node, "rep_call", None) and request.node.rep_call.failed:
        allure.attach(
            drv.get_screenshot_as_png(), name="screenshot-on-failure", attachment_type=allure.attachment_type.PNG
        )
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)
