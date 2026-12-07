"""test_无砍半证再并红：无证却符定上涨即错；回滚后再并必绿；同窗双写必闭。"""
from __future__ import annotations

import re

from conftest import client, 造半截, 清, 纳入, 写完待笺


def _双打(路):
    """同窗双写：先成一票占位，第二票须失败闭（真并发对撞见 scripts/半截归并对撞.py）。"""
    一 = client.post(路).json()
    二 = client.post(路).json()
    return 一, 二


def test_无证定符不许链核通过():
    造半截("half_link_torn.o")
    核 = client.get("/api/链核位").json()
    # 无证却符定上涨：簿里 2 定符、1 无证 → 核对位不得通过
    assert 核["符定"] >= 1
    assert 核["无证定符"]
    assert 核["核对位"] == "未齐"


def test_无证落像被拒():
    造半截("half_link_torn.o")
    r = client.post("/api/落盘映像").json()
    assert r["ok"] is False


def test_回滚后正例再绿_且残项归零():
    造半截("half_link_torn.o")
    assert client.post("/api/回滚半截链装").json()["ok"] is True
    assert client.post("/api/归并符号").json()["ok"] is True
    写完待笺()
    assert client.post("/api/落盘映像").json()["ok"] is True
    核 = client.get("/api/链核位").json()
    assert 核["核对位"] == "通过"
    assert 核["无证定符"] == []
    assert client.get("/api/半截自检").json()["残"] is False
    眉 = client.get("/api/链眉栏").json()
    assert 眉["色"] == "绿" and 眉["可并"] is True


def test_同窗双写第二票失败闭():
    清()
    纳入("boot.o")
    一, 二 = _双打("/api/归并符号")
    assert 一["ok"] is True
    assert 二["ok"] is False


def test_回滚对撞只许一票成():
    """真并发对撞在 scripts/半截归并对撞.py；此处验语义：第二票必须撞闭。"""
    造半截("half_link_torn.o")
    一, 二 = _双打("/api/回滚半截链装")
    assert 一["ok"] is True
    assert 二["ok"] is False
    assert 二["错码"] in ("无半截", "双写撞")

