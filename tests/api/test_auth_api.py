"""API-тести логіну. Decision table: username/password (порожній / невірний / вірний).

Згенеровано `/gen-test POST /api/login`, таблиця рішень — docs/test-design/TD-001-user-registration.md.
"""

import allure
import pytest

pytestmark = [pytest.mark.api, pytest.mark.smoke, allure.feature("Auth API")]


@allure.title("Health-check сервісу")
def test_health_endpoint_is_ok(anon_api):
    resp = anon_api.get("/api/health")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@allure.title("Успішний логін повертає токен")
def test_login_with_valid_credentials_returns_token(anon_api, credentials):
    resp = anon_api.post("/api/login", json=credentials)

    assert resp.status_code == 200
    body = resp.json()
    assert body["username"] == credentials["username"]
    assert len(body["token"]) == 32


@allure.title("Decision table логіну: {case}")
@pytest.mark.parametrize(
    ("case", "username", "password", "expected_status", "expected_error"),
    [
        ("R1 обидва поля порожні", "", "", 400, "Username and password are required"),
        ("R2 порожній пароль", "qa_user", "", 400, "Username and password are required"),
        ("R3 порожній логін", "", "any", 400, "Username and password are required"),
        ("R4 невірний пароль", "qa_user", "wrong-pass", 401, "Invalid username or password"),
        ("R5 неіснуючий користувач", "ghost", "wrong-pass", 401, "Invalid username or password"),
    ],
)
def test_login_negative_decision_table(anon_api, case, username, password, expected_status, expected_error):
    resp = anon_api.post("/api/login", json={"username": username, "password": password})

    assert resp.status_code == expected_status
    assert resp.json()["error"] == expected_error
    assert "token" not in resp.json()


@allure.title("Невалідне JSON-тіло → 400")
def test_login_with_malformed_json_returns_400(anon_api):
    resp = anon_api.post("/api/login", data="{not json", headers={"Content-Type": "application/json"})

    assert resp.status_code == 400
