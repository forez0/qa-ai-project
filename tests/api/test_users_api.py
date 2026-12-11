"""API-тести ресурсу /api/users.

Згенеровано командою `/gen-test POST /api/users` на основі тест-дизайну
docs/test-design/TD-001-user-registration.md (скіл test-design: EP + BVA + decision table).
"""

import uuid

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


# ---------------- DELETE /api/users/{id} (TD-002-user-deletion) ----------------
def _create_user(api, email: str) -> dict:
    resp = api.post("/api/users", json={**VALID, "email": email})
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture
def deleted_user_id(api, unique_email) -> int:
    """ID користувача, якого гарантовано немає: створений і одразу видалений (без хардкоду ID)."""
    with allure.step("Setup: створити й видалити користувача"):
        user = _create_user(api, unique_email)
        resp = api.delete(f"/api/users/{user['id']}")
        assert resp.status_code == 204, resp.text
    return user["id"]


@pytest.fixture
def another_user(api):
    """Другий ізольований користувач для перевірки, що DELETE не зачіпає чужі записи."""
    with allure.step("Setup: створити другого користувача"):
        user = _create_user(api, f"qa_{uuid.uuid4().hex[:8]}@example.test")
    yield user
    with allure.step("Teardown: видалити другого користувача"):
        api.delete(f"/api/users/{user['id']}")


def _auth_headers(kind: str, auth_token: str) -> dict:
    """Заголовки для невалідних варіантів авторизації (EP для Authorization)."""
    return {
        "missing": {},
        "unknown token": {"Authorization": f"Bearer {uuid.uuid4().hex}"},
        "wrong scheme": {"Authorization": f"Token {auth_token}"},
        "lowercase scheme": {"Authorization": f"bearer {auth_token}"},
        "empty bearer": {"Authorization": "Bearer "},
    }[kind]


UNAUTHORIZED = [
    pytest.param("missing", id="no Authorization -> 401"),
    pytest.param("unknown token", id="Bearer <unknown> -> 401"),
    pytest.param("wrong scheme", id="Token <valid> (wrong scheme) -> 401"),
    pytest.param("lowercase scheme", id="bearer <valid> (lowercase scheme) -> 401"),
    pytest.param("empty bearer", id="Bearer <empty> -> 401"),
]

MISSING_IDS = [
    pytest.param("0", id="id=0 (below first id) -> 404"),
    pytest.param("-1", id="id=-1 (negative) -> 404"),
    pytest.param("abc", id="id=abc (not numeric) -> 404"),
    pytest.param("", id="empty id (/api/users/) -> 404"),
]


@allure.story("Видалення користувача")
@allure.title("DELETE існуючого користувача → 204, після цього GET → 404")
def test_delete_user_existing_returns_204(api, created_user):
    path = f"/api/users/{created_user['id']}"

    resp = api.delete(path)

    with allure.step("Перевірити 204 без тіла"):
        assert resp.status_code == 204, resp.text
        assert resp.text == ""
    with allure.step("Перевірити, що користувача більше немає"):
        after = api.get(path)
        assert after.status_code == 404, after.text
        assert after.json()["error"] == "user not found"


@allure.story("Видалення користувача")
@allure.title("Повторний DELETE того самого користувача → 404")
def test_delete_user_twice_returns_404(api, created_user):
    path = f"/api/users/{created_user['id']}"
    first = api.delete(path)
    assert first.status_code == 204, first.text

    second = api.delete(path)

    assert second.status_code == 404, second.text
    assert second.json()["error"] == "user not found"


@allure.story("Негативні сценарії")
@allure.title("DELETE id щойно видаленого користувача (max) → 404 user not found")
def test_delete_user_deleted_id_returns_404(api, deleted_user_id):
    resp = api.delete(f"/api/users/{deleted_user_id}")

    assert resp.status_code == 404, resp.text
    assert resp.json()["error"] == "user not found"


@allure.story("Негативні сценарії")
@allure.title("DELETE неіснуючого id {user_id!r} → 404 user not found")
@pytest.mark.parametrize("user_id", MISSING_IDS)
def test_delete_user_missing_id_returns_404(api, user_id):
    resp = api.delete(f"/api/users/{user_id}")

    assert resp.status_code == 404, resp.text
    assert resp.json()["error"] == "user not found"


@allure.story("Безпека")
@allure.title("DELETE без валідного токена → 401, користувач не видалений")
@pytest.mark.parametrize("auth_kind", UNAUTHORIZED)
def test_delete_user_unauthorized_keeps_user(anon_api, api, auth_token, created_user, auth_kind):
    path = f"/api/users/{created_user['id']}"

    resp = anon_api.delete(path, headers=_auth_headers(auth_kind, auth_token))

    with allure.step("Перевірити 401 і тіло помилки"):
        assert resp.status_code == 401, resp.text
        assert resp.json()["error"] == "unauthorized"
    with allure.step("Перевірити, що користувач залишився"):
        after = api.get(path)
        assert after.status_code == 200, after.text
        assert after.json() == created_user


@allure.story("Безпека")
@allure.title("DELETE неіснуючого id без валідного токена → 401 (авторизація перед пошуком)")
def test_delete_missing_user_unauthorized_returns_401(anon_api, deleted_user_id):
    resp = anon_api.delete(f"/api/users/{deleted_user_id}", headers={"Authorization": f"Bearer {uuid.uuid4().hex}"})

    assert resp.status_code == 401, resp.text
    assert resp.json()["error"] == "unauthorized"


@allure.story("Негативні сценарії")
@allure.title("DELETE неіснуючого маршруту → 404 not found")
@pytest.mark.parametrize(
    "path",
    [
        pytest.param("/api/users", id="/api/users (no id) -> 404"),
        pytest.param("/api/unknown/1", id="/api/unknown/1 -> 404"),
    ],
)
def test_delete_unknown_route_returns_404(api, path):
    resp = api.delete(path)

    assert resp.status_code == 404, resp.text
    assert resp.json()["error"] == "not found"


@allure.story("Видалення користувача")
@allure.title("DELETE одного користувача не зачіпає інших")
def test_delete_user_does_not_affect_other_users(api, created_user, another_user):
    resp = api.delete(f"/api/users/{created_user['id']}")
    assert resp.status_code == 204, resp.text

    other = api.get(f"/api/users/{another_user['id']}")

    assert other.status_code == 200, other.text
    assert other.json() == another_user


@allure.story("Видалення користувача")
@allure.title("Після DELETE користувача немає у списку GET /api/users")
def test_delete_user_removed_from_list(api, created_user, another_user):
    resp = api.delete(f"/api/users/{created_user['id']}")
    assert resp.status_code == 204, resp.text

    listing = api.get("/api/users")

    with allure.step("Перевірити список: видаленого немає, інший користувач є"):
        assert listing.status_code == 200, listing.text
        body = listing.json()
        ids = [u["id"] for u in body["items"]]
        assert created_user["id"] not in ids
        assert another_user["id"] in ids
        assert body["count"] == len(body["items"])
