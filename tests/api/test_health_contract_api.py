"""Контракт /api/health — згенеровано /gen-test GET /api/health."""

import allure
import pytest

pytestmark = [pytest.mark.api, pytest.mark.smoke, allure.feature("Health")]


@allure.title("Health повертає JSON з content-type")
def test_health_returns_json_content_type(anon_api):
    resp = anon_api.get("/api/health")

    assert resp.status_code == 200
    assert resp.headers["Content-Type"].startswith("application/json")
    assert resp.json() == {"status": "ok"}
