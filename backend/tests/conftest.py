import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture
def api():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _unique_email(prefix="TEST_user"):
    return f"{prefix}_{uuid.uuid4().hex[:10]}@muslimah.test"


@pytest.fixture
def unique_email():
    return _unique_email
