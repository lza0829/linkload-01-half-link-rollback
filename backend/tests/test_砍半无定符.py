"""test_砍半无定符：归并中断后，符号簿里必有“无证定符”，链眉禁画可并绿。"""
from __future__ import annotations

import os

from app import seed
from conftest import client, 造半截, 清, 纳入, 写完待笺


def test_归并中断落无证定符():
    造半截("half_link_torn.o")
    检 = client.get("/api/半截自检").json()
    assert 检["残"] is True
    assert len(检["无证定符"]) >= 1
    assert 检["链装中"]  # 硬掐断标记未收，等回滚口钉

    核 = client.get("/api/链核位").json()
    assert 核["核对位"] == "未齐"
    assert 核["无证定符"]
    # 有证那一半与无证那一半并存在簿里
    符 = client.get("/api/列表/符号簿").json()
    assert len(符) == 2


def test_归并有证定符可翻证():
    """正例每次归并都落砍半证：件号、符号、砍半世代、证号四件齐。"""
    清()
    r = 纳入("half_link_ok.o")
    assert r["ok"] is True
    并 = client.post("/api/归并符号").json()
    assert 并["ok"] is True
    证 = client.get("/api/读砍半证").json()
    assert 证["证数"] == 并["归并数"]
    件号 = 并["件号"]
    for c in 证["证"]:
        assert c["件号"] == 件号
        assert c["符号"] in 并["符号"]
        assert c["砍半世代"] == 并["砍半世代"]
        assert c["证号"].startswith("证-")
    无证 = client.get("/api/链核位").json()["无证定符"]
    assert 无证 == []


def test_链眉禁无证画可并绿():
    造半截("half_link_torn.o")
    眉 = client.get("/api/链眉栏").json()
    assert 眉["色"] == "红"
    assert 眉["可并"] is False
    assert 眉["无证定符数"] >= 1
    # 正例时才是绿
    清()
    纳入("half_link_ok.o")
    assert client.post("/api/归并符号").json()["ok"] is True
    眉2 = client.get("/api/链眉栏").json()
    assert 眉2["色"] == "绿" and 眉2["可并"] is True


def test_中断后归并口拒收新票():
    造半截("boot.o")
    r = client.post("/api/归并符号").json()
    assert r["ok"] is False
    assert r["错码"] in ("半截脏", "链眉红")  # 链装中未收 / 无证即红，二选一皆闭
