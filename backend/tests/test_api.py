"""接口 smoke 测试（不依赖历史数据）。"""
from fastapi.testclient import TestClient

from app.main import app
from app.db import init_db


def test_api_smoke():
    init_db()
    client = TestClient(app)
    assert client.get("/api/health").json()["code"] == 0
    prize = client.get("/api/prize/ssq").json()
    assert prize["code"] == 0
    assert len(prize["data"]["prizes"]) == 6
    kinds = client.get("/api/strategy/kinds").json()
    assert set(kinds["data"]) == {"hot", "cold", "fixed", "random", "composite", "kilkeep"}
    status = client.get("/api/data/status").json()
    assert status["code"] == 0
    assert set(status["data"]) >= {"ssq", "dlt", "updated_at"}
    # 无数据时分析接口应报错
    summary = client.get("/api/analysis/ssq/summary").json()
    assert summary["code"] == 1