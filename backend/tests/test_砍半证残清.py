"""test_砍半证残清：半写清残只清无证那一半，不碰已成、不假定符，水位保留。"""
from __future__ import annotations

from conftest import client, 造半截


def test_半写只清无证半张():
    造半截("half_link_torn.o")
    检 = client.get("/api/半截自检").json()
    无证 = 检["无证定符"]
    assert len(无证) >= 1
    无证符 = {x["符号"] for x in 无证}

    r = client.post("/api/半写清残").json()
    assert r["ok"] is True
    assert r["清残数"] == len(无证)

    符 = client.get("/api/列表/符号簿").json()
    assert not 无证符 & {x["符号"] for x in 符}  # 无证半张已离簿

    # 第二次半写：没有可清的，须拒
    r2 = client.post("/api/半写清残").json()
    assert r2["ok"] is False and r2["错码"] == "无半写残"


def test_半写不清有证_水位保留():
    造半截("half_link_torn.o")
    符前 = client.get("/api/列表/符号簿").json()
    笺前 = client.get("/api/列表/重定位笺").json()
    有证 = [x for x in 符前 if x["态"] == "定"]
    无证符 = {x["符号"] for x in client.get("/api/半截自检").json()["无证定符"]}
    有证符 = {x["符号"] for x in 有证} - 无证符
    有证待笺 = [x for x in 笺前 if x["态"] == "待" and x["符号"] in 有证符]

    r = client.post("/api/半写清残").json()
    assert r["ok"] is True

    符后 = client.get("/api/列表/符号簿").json()
    笺后 = client.get("/api/列表/重定位笺").json()
    assert {x["符号"] for x in 符后} == 有证符
    # 有证待笺原样停在水位，可回翻
    assert {x["笺号"] for x in 笺后} >= {x["笺号"] for x in 有证待笺}
    assert r["待笺余"] >= len(有证待笺)

    assert client.get("/api/半截自检").json()["残"] is False
