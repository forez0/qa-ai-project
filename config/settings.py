"""Централізована конфігурація: усе з env-змінних, жодних секретів у коді."""

import os

BASE_URL = os.getenv("BASE_URL", "")  # порожньо → conftest підніме локальний SUT
API_USERNAME = os.getenv("API_USERNAME", "qa_user")
API_PASSWORD = os.getenv("API_PASSWORD", "")  # береться з .env / CI secrets
HEADLESS = os.getenv("HEADLESS", "1") == "1"
EXPLICIT_WAIT = float(os.getenv("EXPLICIT_WAIT", "10"))
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "10"))
