"""Tes endpoint lokal: SQLite sementara, tanpa server di internet."""
import os
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(Path(tempfile.mkdtemp()) / 'test.db').as_posix()}"

import server  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(server.app) as c:
        yield c


def daftar(client, **isi):
    r = client.post("/api/auth/register", json={
        "email": f"{uuid.uuid4().hex[:10]}@muslimah.test", "password": "rahasia123",
        "full_name": "Uji", **isi})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_root_ok(client):
    assert client.get("/api/").status_code == 200
