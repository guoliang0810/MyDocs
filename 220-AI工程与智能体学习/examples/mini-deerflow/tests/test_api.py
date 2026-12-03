"""FastAPI 适配层测试；未安装 fastapi 时自动跳过。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["error"] is None


def test_thread_and_message() -> None:
    r = client.post("/threads", json={"title": "api-test"})
    assert r.status_code == 201
    tid = r.json()["data"]["thread_id"]

    r = client.post(f"/threads/{tid}/messages", json={"content": "写报告"})
    assert r.status_code == 200
    body = r.json()
    assert body["error"] is None
    assert body["data"]["artifact"]["title"] == "report"

    r = client.get(f"/threads/{tid}/artifacts")
    assert r.status_code == 200
    assert len(r.json()["data"]) == 1
