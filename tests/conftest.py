import os
import tempfile

_fd, _path = tempfile.mkstemp(suffix=".db")
os.close(_fd)

os.environ["DATABASE_URL"] = f"sqlite:///{_path}"
os.environ["TURNSTILE_SECRET_KEY"] = ""
os.environ["ALLOW_DRY_RUN"] = "1"
os.environ["RATE_LIMIT_HOUR"] = "2/hour"
os.environ["RATE_LIMIT_DAY"] = "100/day"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.ratelimit import limiter  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(get_engine())
    Base.metadata.create_all(get_engine())
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def application_payload(**overrides):
    payload = {
        "full_name": "Иван Иванов",
        "email": "ivan@example.com",
        "phone": "+7 (999) 123-45-67",
        "telegram": "@ivan_test",
        "faculty": "ВМК",
        "course": 2,
        "direction": "web",
        "motivation": "Хочу делать сайты и научиться работать в команде, как в настоящей компании.",
        "consent": True,
    }
    payload.update(overrides)
    return payload
