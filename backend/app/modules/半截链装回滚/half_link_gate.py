"""半截链装回滚 · 判定与自检（纯读侧）。

本模块只读：从库里读出砍半证与各表定态，拼链核位/链眉栏，并给对账残项。
写侧一律在 service.py；本模块不落盘。

残态权威：符号簿定行当家。
  有定符而无砍半证 = 无证定符，回滚只以它为据清残；
  重定位笺未写侧只做旁听：悬笺只报不杀，除非其符号已被回滚拖走。
"""
from __future__ import annotations

import json


def 元值(con, 键: str, 缺省: str = "") -> str:
    r = con.execute("SELECT 值 FROM 元 WHERE 键=?", (键,)).fetchone()
    return r["值"] if r else 缺省


def 元号(con, 键: str) -> int:
    try:
        return int(元值(con, 键, "0") or "0")
    except (TypeError, ValueError):
        return 0


def 清单符(con, 件号: str) -> list[str]:
    r = con.execute("SELECT 值 FROM 元 WHERE 键='待并符'").fetchone()
    stash = json.loads(r["值"]) if r else {}
    return list(stash.get(件号, []))


def 立证(con, 件号: str | None = None) -> list[dict]:
    if 件号 is None:
        cur = con.execute(
            "SELECT * FROM 砍半证 WHERE 态='立' ORDER BY 件号, 砍半世代, 证号"
        )
    else:
        cur = con.execute(
            "SELECT * FROM 砍半证 WHERE 件号=? AND 态='立' ORDER BY 砍半世代, 证号",
            (件号,),
        )
    return [dict(r) for r in cur.fetchall()]


def 有证符(con) -> set[str]:
    return {
        r["符号"]
        for r in con.execute("SELECT 符号 FROM 砍半证 WHERE 态='立'").fetchall()
    }


def 无证定符(con) -> list[dict]:
    """符号簿态='定' 而无对应砍半证——回滚的权威残项。"""
    证符 = 有证符(con)
    out = []
    for r in con.execute(
        "SELECT 符号, 名文, 件号, 址值, 砍半世代 FROM 符号簿 WHERE 态='定' ORDER BY 符号"
    ).fetchall():
        if r["符号"] not in 证符:
            out.append(dict(r))
    return out


def 悬笺(con) -> list[dict]:
    """对不上账的笺：笺上符号在符号簿没有定行（未写/已写都一样）。

    重定位笺只是旁听：悬笺只报不杀（回滚/半写才按符号簿清）。
    """
    out = []
    for r in con.execute(
        "SELECT 笺号, 符号, 偏移, 态, 归并号, 砍半世代 FROM 重定位笺 ORDER BY 笺号"
    ).fetchall():
        sym = con.execute("SELECT 态 FROM 符号簿 WHERE 符号=?", (r["符号"],)).fetchone()
        if not sym or sym["态"] != "定":
            out.append(dict(r))
    return out


def 件列(con) -> list[dict]:
    out = []
    for o in con.execute("SELECT * FROM 目标匣 ORDER BY 件号").fetchall():
        证 = 立证(con, o["件号"])
        符定 = con.execute(
            "SELECT COUNT(*) c FROM 符号簿 WHERE 件号=? AND 态='定'", (o["件号"],)
        ).fetchone()["c"]
        笺 = con.execute(
            "SELECT 态 FROM 重定位笺 WHERE 符号 IN "
            "(SELECT 符号 FROM 符号簿 WHERE 件号=?) ORDER BY 笺号",
            (o["件号"],),
        ).fetchall()
        态序 = [x["态"] for x in 笺]
        笺态 = "待" if "待" in 态序 else ("写" if "写" in 态序 else "无")
        out.append(
            {
                "件号": o["件号"],
                "件名": o["件名"],
                "件态": o["态"],
                "砍半证有无": "有" if 证 else "无",
                "证号": 证[0]["证号"] if 证 else "",
                "砍半世代": 证[-1]["砍半世代"] if 证 else 0,
                "符定": 符定,
                "笺态": 笺态,
                "归并号": o["归并号"] or "",
            }
        )
    return out


def 链核位(con) -> dict:
    无证 = 无证定符(con)
    悬 = 悬笺(con)
    半截 = 元值(con, "半截脏", "0") == "1"
    根 = 元值(con, "半截根", "")
    n件 = con.execute(
        "SELECT COUNT(*) c FROM 目标匣 WHERE 态 IN ('入','并')"
    ).fetchone()["c"]
    n符 = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    n写 = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"]
    n待 = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='待'").fetchone()["c"]
    n像 = con.execute("SELECT COUNT(*) c FROM 映像本 WHERE 态='落'").fetchone()["c"]
    齐 = (
        (not 半截)
        and not 无证
        and not 悬
        and n件 > 0
        and n符 > 0
        and n像 > 0
        and n待 == 0
    )
    return {
        "核对位": "通过" if 齐 else "未齐",
        "件入": n件,
        "符定": n符,
        "笺写": n写,
        "笺待": n待,
        "像落": n像,
        "半截脏": 半截,
        "半截根": 根,
        "砍链世代": 元号(con, "砍链世代"),
        "无证定符": 无证,
        "悬笺": 悬,
        "列": 件列(con),
    }


def 栏色(con) -> dict:
    """链眉栏：禁无证画可并绿。无证定符或悬笺（对不上账）都按红。"""
    无证 = 无证定符(con)
    悬 = 悬笺(con)
    半截 = 元值(con, "半截脏", "0") == "1"
    if 半截 or 无证 or 悬:
        态, 色 = "脏", "红"
    elif 元值(con, "维护锁", "0") == "1":
        态, 色 = "维护", "黄"
    else:
        态, 色 = "正常", "绿"
    return {
        "链眉态": 态,
        "色": 色,
        "半截根": 元值(con, "半截根", ""),
        "无证定符数": len(无证),
        "悬笺数": len(悬),
        "可并": 色 == "绿",
    }


def 朝榜(con) -> list[dict]:
    """旁听三表：目标匣、符号簿、重定位笺，供链核位页并览。"""
    return {
        "目标匣": [
            dict(r)
            for r in con.execute(
                "SELECT 件号, 件名, 态, 归并号, 砍半世代 FROM 目标匣 ORDER BY 件号"
            ).fetchall()
        ],
        "符号簿": [
            dict(r)
            for r in con.execute(
                "SELECT 符号, 件号, 址值, 态, 砍半世代 FROM 符号簿 ORDER BY 符号"
            ).fetchall()
        ],
        "重定位笺": [
            dict(r)
            for r in con.execute(
                "SELECT 笺号, 符号, 偏移, 态, 归并号, 砍半世代 FROM 重定位笺 ORDER BY 笺号"
            ).fetchall()
        ],
    }
