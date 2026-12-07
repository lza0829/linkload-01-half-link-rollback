"""共用夹具：临时库 + 测试客户端 + 造残/推进的小工具。"""
from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

os.environ["数据目录"] = tempfile.mkdtemp(prefix="linkload-half-")
os.environ.setdefault("预置目录", os.path.join(os.path.dirname(__file__), "..", "..", "fixtures"))

from app import seed  # noqa: E402  数据目录先定，再导库
from app.main import app  # noqa: E402

seed.初始化库()
client = TestClient(app)


def 清():
    assert client.post("/api/链面清匣").json()["ok"] is True


def 纳入(件名: str) -> dict:
    return client.post("/api/纳入目标件", json={"件名": 件名}).json()


def 写完待笺() -> dict:
    while True:
        r = client.post("/api/写重定位").json()
        if not r.get("ok"):
            return r


def 造半截(件名: str = "half_link_torn.o"):
    """纳入件 → 归并写中断：落一张有证定符、一张无证定符、一条待笺。"""
    os.environ["归并写中断"] = "1"
    seed.初始化库()
    清()
    assert 纳入(件名)["ok"] is True
    r = client.post("/api/归并写中断").json()
    assert r["ok"] is True
    return r


@pytest.fixture(autouse=True)
def _复位种子():
    """每测前把中断种子关掉，免得上一测的残留带动下一测。"""
    os.environ["归并写中断"] = "0"
    seed.初始化库()
    yield
