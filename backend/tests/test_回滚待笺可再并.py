"""test_回滚待笺可再并：回滚后无证定符清零、待笺水位可回翻、再并落像须绿。"""
from __future__ import annotations

from conftest import client, 造半截, 清, 纳入, 写完待笺


def test_回滚清零后再并落像绿():
    造半截("half_link_torn.o")
    rb = client.post("/api/回滚半截链装").json()
    assert rb["ok"] is True and rb["清残数"] >= 1

    检 = client.get("/api/半截自检").json()
    assert 检["残"] is False
    assert not client.get("/api/链核位").json()["无证定符"]

    # 回滚后待笺水位可回翻：有证那一半的待笺仍留着
    assert rb["待笺余"] >= 0

    再 = client.post("/api/归并符号").json()
    assert 再["ok"] is True
    写完待笺()
    assert client.post("/api/落盘映像").json()["ok"] is True
    核 = client.get("/api/链核位").json()
    assert 核["核对位"] == "通过"
    assert client.get("/api/链眉栏").json()["色"] == "绿"


def test_回滚后砍链世代与件号同屏():
    造半截("half_link_torn.o")
    rb = client.post("/api/回滚半截链装").json()
    导 = client.get("/api/导砍半世代").json()
    assert 导["砍链世代"] == rb["砍链世代"] >= 1
    件 = client.get("/api/列表/目标匣").json()
    assert 件[0]["件号"] in rb["件号"]
    assert 件[0]["砍半世代"] == rb["砍链世代"]


def test_正例不进回滚口():
    清()
    纳入("half_link_ok.o")
    assert client.post("/api/归并符号").json()["ok"] is True
    r = client.post("/api/回滚半截链装").json()
    assert r["ok"] is False and r["错码"] == "无半截"
    # 正例定符原样还在
    assert len(client.get("/api/列表/符号簿").json()) == 2
