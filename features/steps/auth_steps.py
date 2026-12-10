"""Кроки behave для features/login.feature."""

from behave import given, then, when

from config import settings
from utils.api_client import ApiClient


def _seed_password() -> str:
    if settings.API_PASSWORD:
        return settings.API_PASSWORD
    from app.demo_server import SEED_USERS

    return SEED_USERS[settings.API_USERNAME]


@given("the Demo Shop API is running")
def step_api_running(context):
    context.api = ApiClient(context.base_url)
    assert context.api.get("/api/health").status_code == 200


@when('I log in as "{username}" with the seed password')
def step_login_seed(context, username):
    context.response = context.api.post("/api/login", json={"username": username, "password": _seed_password()})


@when('I log in as "{username}" with password "{password}"')
@when('I log in as "{username}" with password ""')
def step_login(context, username, password=""):
    context.response = context.api.post("/api/login", json={"username": username, "password": password})


@then("the response status is {status:d}")
def step_status(context, status):
    assert context.response.status_code == status, context.response.text


@then("the response contains a token")
def step_token(context):
    assert len(context.response.json()["token"]) == 32


@then('the error message is "{error}"')
def step_error(context, error):
    assert context.response.json()["error"] == error
