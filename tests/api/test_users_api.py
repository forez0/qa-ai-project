"""API-тести ресурсу /api/users.

Згенеровано командою `/gen-test POST /api/users` на основі тест-дизайну
docs/test-design/TD-001-user-registration.md (скіл test-design: EP + BVA + decision table).
"""

import allure
import pytest

pytestmark = [pytest.mark.api, allure.feature("Users API")]

VALID = {"name": "Olena Test", "age": 30}

# BVA для age: межі 18 і 120 (валідні 18, 19, 119, 120; невалідні 17, 121)
AGE_BOUNDARIES = [
    pytest.param(17, 422, id="age=17 (min-1) -> 422"),
    pytest.param(18, 201, id="age=18 (min) -> 201"),
    pytest.param(19, 201, id="age=19 (min+1) -> 201"),
    pytest.param(119, 201, id="age=119 (max-1) -> 201"),
    pytest.param(120, 201, id="age=120 (max) -> 201"),
    pytest.param(121, 422, id="age=121 (max+1) -> 422"),
]

# EP для name: класи «порожнє», «закоротке», «валідне», «задовге», «не рядок»
NAME_CLASSES = [
    pytest.param("", 422, id="EP name empty -> 422"),
    pytest.param("A", 422, id="EP name len=1 -> 422"),
    pytest.param("Al", 201, id="EP name len=2 (min) -> 201"),
    pytest.param("N" * 50, 201, id="EP name len=50 (max) -> 201"),
    pytest.param("N" * 51, 422, id="EP name len=51 -> 422"),
    pytest.param(12345, 422, id="EP name not string -> 422"),
]


@allure.story("Створення користувача")
@allure.title("POST /api/users: гранична перевірка age={age} → {expected}")
@pytest.mark.parametrize(("age", "expected"), AGE_BOUNDARIES)
def test_create_user_age_boundaries(api, unique_email, age, expected):
    resp = api.post("/api/users", json={**VALID, "email": unique_email, "age": age})

    assert resp.status_code == expected, resp.text
    if expected == 201:
        body = resp.json()
        assert body["age"] == age
        assert isinstance(body["id"], int)
        api.delete(f"/api/users/{body['id']}")  # прибирання даних
    else:
        assert "age" in resp.json()["error"]


@allure.story("Створення користувача")
@allure.title("POST /api/users: клас еквівалентності name → {expected}")
@pytest.mark.parametrize(("name", "expected"), NAME_CLASSES)
def test_create_user_name_equivalence_classes(api, unique_email, name, expected):
    resp = api.post("/api/users", json={**VALID, "name": name, "email": unique_email})

    assert resp.status_code == expected, resp.text
    if expected == 201:
        api.delete(f"/api/users/{resp.json()['id']}")


@allure.story("Отримання користувача")
@allure.title("GET /api/users/{id} повертає створеного користувача")
def test_get_user_by_id_returns_created_user(api, created_user):
    resp = api.get(f"/api/users/{created_user['id']}")

    assert resp.status_code == 200
    assert resp.json() == created_user


@allure.story("Негативні сценарії")
@allure.title("GET неіснуючого користувача → 404")
def test_get_missing_user_returns_404(api):
    resp = api.get("/api/users/999999")

    assert resp.status_code == 404
    assert resp.json()["error"] == "user not found"


@allure.story("Негативні сценарії")
@allure.title("Невалідний email → 422")
@pytest.mark.parametrize("email", ["no-at-sign.test", "@example.test", "user@"])
def test_create_user_invalid_email_rejected(api, email):
    resp = api.post("/api/users", json={**VALID, "email": email})

    assert resp.status_code == 422
    assert resp.json()["error"] == "email is invalid"


@allure.story("Безпека")
@allure.title("Запити без токена → 401")
@pytest.mark.parametrize(
    ("method", "path"), [("GET", "/api/users"), ("POST", "/api/users"), ("DELETE", "/api/users/1")]
)
def test_users_endpoints_require_auth(anon_api, method, path):
    resp = anon_api.request(method, path, json={})

    assert resp.status_code == 401
