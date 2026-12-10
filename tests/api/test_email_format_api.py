"""API-тести формату email (REQ-USR-03, TD-001 TC-16).

Згенеровано `/gen-test REQ-USR-03 email format`. Під час першого прогону тест упав;
`/analyze-fail` класифікував падіння як дефект продукту → docs/bug-reports/BUG-001-email-domain-validation.md.
Позначено strict xfail: щойно баг виправлять, тест стане XPASS і змусить зняти маркер.
"""

import allure
import pytest

pytestmark = [pytest.mark.api, allure.feature("Users API"), allure.story("Валідація email")]


@allure.title("Email з коректним доменом приймається: {email}")
@pytest.mark.parametrize("email", ["qa.user@example.com", "a@b.io", "first.last+tag@sub.domain.org"])
def test_email_with_valid_format_accepted(api, email):
    resp = api.post("/api/users", json={"name": "Email Check", "email": email, "age": 25})

    assert resp.status_code == 201, resp.text
    assert resp.json()["email"] == email
    api.delete(f"/api/users/{resp.json()['id']}")


@allure.title("Email без крапки в домені відхиляється: {email}")
@pytest.mark.xfail(reason="BUG-001: SUT не перевіряє домен email (приймає user@localhost)", strict=True)
@pytest.mark.parametrize("email", ["user@localhost", "user@domain"])
def test_email_without_domain_dot_rejected(api, email):
    resp = api.post("/api/users", json={"name": "Email Check", "email": email, "age": 25})

    if resp.status_code == 201:  # прибрати дані навіть коли баг відтворився
        api.delete(f"/api/users/{resp.json()['id']}")
    assert resp.status_code == 422, f"expected 422 for '{email}', got {resp.status_code}: {resp.text}"
    assert resp.json()["error"] == "email is invalid"
