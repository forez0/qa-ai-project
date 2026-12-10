"""QA Demo Shop — невеликий тестовий застосунок (System Under Test).

Сервер на чистій стандартній бібліотеці Python: REST API + HTML-сторінка логіну.
Запускається автоматично фікстурою `sut_server` (tests/conftest.py) або вручну:

    python -m app.demo_server --port 8000
"""

from __future__ import annotations

import argparse
import json
import logging
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

logger = logging.getLogger("demo_server")

# Демо-облікові записи тестового стенду (не секрети, а seed-дані SUT).
SEED_USERS = {"qa_user": "Passw0rd!", "admin": "Adm1nPass!"}

LOGIN_PAGE = """<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><title>QA Demo Shop — Login</title>
<style>body{font-family:sans-serif;max-width:420px;margin:60px auto}
.error{color:#b00020}.hidden{display:none}</style></head>
<body>
<h1 data-test="page-title">QA Demo Shop</h1>
<form id="login-form" data-test="login-form">
  <label>Логін <input id="username" name="username" data-test="username" autocomplete="off"></label><br>
  <label>Пароль <input id="password" name="password" type="password" data-test="password"></label><br>
  <button id="login-btn" type="submit" data-test="login-button">Увійти</button>
</form>
<p id="error" class="error hidden" data-test="error-message"></p>
<div id="welcome" class="hidden" data-test="welcome-banner"></div>
<script>
document.getElementById('login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const err = document.getElementById('error');
  const body = JSON.stringify({username: document.getElementById('username').value,
                               password: document.getElementById('password').value});
  // Навмисна затримка 400 мс: імітує мережу й ловить тести без явних очікувань.
  await new Promise(r => setTimeout(r, 400));
  const resp = await fetch('/api/login', {method: 'POST', headers: {'Content-Type': 'application/json'}, body});
  const data = await resp.json();
  if (resp.ok) {
    err.classList.add('hidden');
    const w = document.getElementById('welcome');
    w.textContent = 'Вітаємо, ' + data.username + '!';
    w.classList.remove('hidden');
  } else {
    err.textContent = data.error;
    err.classList.remove('hidden');
  }
});
</script>
</body></html>
"""


class Store:
    """In-memory сховище з блокуванням: кожен сервер має власний ізольований стан."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.users: dict[str, dict] = {}
        self.tokens: dict[str, str] = {}
        self.next_id = 1

    def create_user(self, name: str, email: str, age: int) -> dict:
        with self.lock:
            user = {"id": self.next_id, "name": name, "email": email, "age": age}
            self.users[str(self.next_id)] = user
            self.next_id += 1
            return user


def validate_user(payload: dict) -> str | None:
    """Бізнес-правила: name 2..50 символів, email містить '@', age 18..120 (ціле)."""
    name, email, age = payload.get("name"), payload.get("email"), payload.get("age")
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 50:
        return "name must be 2..50 characters"
    if not isinstance(email, str) or "@" not in email or email.startswith("@") or email.endswith("@"):
        return "email is invalid"
    if isinstance(age, bool) or not isinstance(age, int) or not 18 <= age <= 120:
        return "age must be an integer in range 18..120"
    return None


def make_handler(store: Store):
    class Handler(BaseHTTPRequestHandler):
        server_version = "QADemoShop/1.0"

        def log_message(self, fmt, *args):  # noqa: D401 — тихий лог у logging замість stderr
            logger.debug("%s - %s", self.address_string(), fmt % args)

        # ---------- helpers ----------
        def _send(self, status: int, body, content_type: str = "application/json") -> None:
            raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _json(self) -> dict | None:
            length = int(self.headers.get("Content-Length") or 0)
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return None
            return data if isinstance(data, dict) else None

        def _authorized(self) -> bool:
            auth = self.headers.get("Authorization", "")
            return auth.startswith("Bearer ") and auth[7:] in store.tokens

        # ---------- routes ----------
        def do_GET(self):  # noqa: N802
            path = urlparse(self.path).path
            if path in ("/", "/login"):
                return self._send(200, LOGIN_PAGE, "text/html")
            if path == "/api/health":
                return self._send(200, {"status": "ok"})
            if path == "/api/users":
                if not self._authorized():
                    return self._send(401, {"error": "unauthorized"})
                q = parse_qs(urlparse(self.path).query)
                users = list(store.users.values())
                if "min_age" in q:
                    users = [u for u in users if u["age"] >= int(q["min_age"][0])]
                return self._send(200, {"items": users, "count": len(users)})
            if path.startswith("/api/users/"):
                if not self._authorized():
                    return self._send(401, {"error": "unauthorized"})
                user = store.users.get(path.rsplit("/", 1)[-1])
                return self._send(200, user) if user else self._send(404, {"error": "user not found"})
            return self._send(404, {"error": "not found"})

        def do_POST(self):  # noqa: N802
            path = urlparse(self.path).path
            data = self._json()
            if data is None:
                return self._send(400, {"error": "body must be a JSON object"})
            if path == "/api/login":
                username, password = data.get("username", ""), data.get("password", "")
                if not username or not password:
                    return self._send(400, {"error": "Username and password are required"})
                if SEED_USERS.get(username) != password:
                    return self._send(401, {"error": "Invalid username or password"})
                token = uuid.uuid4().hex
                store.tokens[token] = username
                return self._send(200, {"token": token, "username": username})
            if path == "/api/users":
                if not self._authorized():
                    return self._send(401, {"error": "unauthorized"})
                error = validate_user(data)
                if error:
                    return self._send(422, {"error": error})
                user = store.create_user(data["name"].strip(), data["email"], data["age"])
                return self._send(201, user)
            return self._send(404, {"error": "not found"})

        def do_DELETE(self):  # noqa: N802
            path = urlparse(self.path).path
            if not path.startswith("/api/users/"):
                return self._send(404, {"error": "not found"})
            if not self._authorized():
                return self._send(401, {"error": "unauthorized"})
            with store.lock:
                removed = store.users.pop(path.rsplit("/", 1)[-1], None)
            return self._send(204, "") if removed else self._send(404, {"error": "user not found"})

    return Handler


def start_server(host: str = "127.0.0.1", port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    """Стартує сервер у фоні. port=0 → вільний порт. Повертає (server, base_url)."""
    server = ThreadingHTTPServer((host, port), make_handler(Store()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://{host}:{server.server_address[1]}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="QA Demo Shop SUT")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    srv = ThreadingHTTPServer(("0.0.0.0", args.port), make_handler(Store()))
    logger.info("QA Demo Shop on http://localhost:%s", args.port)
    srv.serve_forever()
