"""behave hooks: підняти локальний SUT (або взяти BASE_URL з env)."""

from app.demo_server import start_server
from config import settings


def before_all(context):
    context.server = None
    if settings.BASE_URL:
        context.base_url = settings.BASE_URL
    else:
        context.server, context.base_url = start_server()


def after_all(context):
    if context.server:
        context.server.shutdown()
