"""半截链装回滚 · 写侧。

归并与证同成败：一次归并里，符号簿定行、砍半证、重定位笺同进同退。
归并中途被掐断不会留下无证定符：
  - 正常中断（异常/写中断夹具）→ 归并口当场回收，搭一票“半截事件”留档；
  - 硬掐断（进程消失）→ 库里先落 `链装中` 标记，下一次归并/回滚按标记收口。
残态权威是符号簿定行：有定符而无砍半证即无证定符，回滚只清它。
重定位笺未写侧只旁听（水位可回翻，回滚后待笺不杀）。
"""
from __future__ import annotations

import json
import time

from app.db import connect
from app.modules.半截链装回滚 import half_link_gate as gate


class 掐断(Exception):
    def __init__(self, 符号: str):
        self.符号 = 符号


class 撞符(Exception):
    def __init__(self, 符号: str):
        self.符号 = 符号


# ---------------------------------------------------------------- 小工具

def _记账(con, 键: str, 值: str) -> None:
    con.execute(
        "INSERT INTO 元(键,值) VALUES(?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (键, str(值)),
    )


def _取号(con, prefix: str) -> str:
    n = gate.元号(con, "序号") + 1
    _记账(con, "序号", str(n))
    return f"{prefix}-{n:04d}"


def _址(con) -> str:
    n = int(gate.元值(con, "下一址", "4096") or "4096")
    _记账(con, "下一址", str(n + 64))
    return hex(n)


def _事件(con, 件号, 归并号, 世代, 符数, 决断, 态) -> str:
    号 = _取号(con, "事")
    con.execute(
        "INSERT INTO 半截事件(事件号,件号,归并号,砍半世代,符号数,决断文,态,时刻) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (号, 件号, 归并号, 世代, 符数, 决断, 态, time.strftime("%Y-%m-%dT%H:%M:%S")),
    )
    return 号


# ---------------------------------------------------------------- 事务

def 开启(timeout: float = 8.0):
    """BEGIN IMMEDIATE：同窗第二笔写拿不到写锁，当场被拒。"""
    con = connect(timeout=timeout, isolation_level=None)
    con.execute("BEGIN IMMEDIATE")
    return con


def 收(con) -> None:
    con.execute("COMMIT")
    con.close()


def 弃(con) -> None:
    try:
        con.execute("ROLLBACK")
    finally:
        con.close()


# ---------------------------------------------------------------- 闸门

def 阻写(con) -> str | None:
    if gate.栏色(con)["色"] == "红":
        return "链眉红"
    if gate.元值(con, "维护锁", "0") == "1":
        return "维护冻链"
    return None


def 维护锁(con, 主: str, 值: str) -> None:
    _记账(con, "维护锁", "1" if 值 == "1" else "0")
    _记账(con, "维护主", 主 if 值 == "1" else "")
    _记账(con, "维护始", time.strftime("%Y-%m-%dT%H:%M:%S") if 值 == "1" else "")


# ---------------------------------------------------------------- 清匣

def 链面清匣(con) -> dict:
    for t in ("目标匣", "符号簿", "重定位笺", "映像本", "段映轨", "装载谱", "砍半证", "半截事件"):
        con.execute(f"DELETE FROM {t}")
    for 键, 值 in (
        ("半截脏", "0"),
        ("半截根", ""),
        ("回滚截至", ""),
        ("序号", "0"),
        ("下一址", "4096"),
        ("重定位水位", "0"),
        ("归并世代", "0"),
        ("砍链世代", "0"),
        ("待并符", "{}"),
        ("链装中", ""),
        ("归并中号", ""),
        ("归并中世", "0"),
    ):
        _记账(con, 键, 值)
    return {"ok": True, "件入": 0, "像落": 0}


# ---------------------------------------------------------------- 纳入件

def _预置件(con) -> dict:
    raw = gate.元值(con, "预置件", "[]")
    try:
        return {p["件名"]: p for p in json.loads(raw)}
    except (ValueError, KeyError, TypeError):
        return {}


def 纳入目标件(con, 件名: str = "boot.o") -> dict:
    by = _预置件(con)
    if 件名 not in by:
        return {"ok": False, "错码": "无此件"}
    if gate.元值(con, "链装中", "") != "":
        return {"ok": False, "错码": "链装中"}  # 邻件票禁串
    if con.execute("SELECT 1 FROM 目标匣 WHERE 件名=?", (件名,)).fetchone():
        return {"ok": False, "错码": "件已入"}
    p = by[件名]
    件号 = _取号(con, "件")
    con.execute(
        "INSERT INTO 目标匣(件号,件名,架构文,态,砍半世代) VALUES(?,?,?,?,?)",
        (件号, p["件名"], p["架构文"], "入", 0),
    )
    stash = json.loads(gate.元值(con, "待并符", "{}"))
    stash[件号] = list(p.get("符号", []))
    _记账(con, "待并符", json.dumps(stash, ensure_ascii=False))
    return {
        "ok": True,
        "件号": 件号,
        "件名": 件名,
        "行": [dict(con.execute("SELECT * FROM 目标匣 WHERE 件号=?", (件号,)).fetchone())],
    }


# ---------------------------------------------------------------- 归并

def _立证(con, 件号, 符号, 世代, 归并号, 注) -> str:
    证号 = _取号(con, "证")
    con.execute(
        "INSERT INTO 砍半证(证号,件号,符号,砍半世代,归并号,态,注文) VALUES(?,?,?,?,?,?,?)",
        (证号, 件号, 符号, 世代, 归并号, "立", 注),
    )
    return 证号


def _撤证(con, 证号: str) -> None:
    con.execute("UPDATE 砍半证 SET 态='撤' WHERE 证号=?", (证号,))


def _收半截(con, 件号, 归并号, 世代, 清符, 清笺, 证号表, 决断) -> str:
    """中断当场回收：删半张定符/待笺、撤已立证、清标记、记半截事件。"""
    for s in 清符:
        con.execute("DELETE FROM 符号簿 WHERE 符号=? AND 砍半世代=?", (s, 世代))
    for 号 in 清笺:
        con.execute("DELETE FROM 重定位笺 WHERE 笺号=?", (号,))
    for 证 in 证号表:
        _撤证(con, 证)
    con.execute("UPDATE 目标匣 SET 态='入', 归并号='' WHERE 件号=?", (件号,))
    _记账(con, "链装中", "")
    _记账(con, "半截脏", "1")
    _记账(con, "半截根", f"{件号}/{归并号}")
    return _事件(con, 件号, 归并号, 世代, len(清符) + len(证号表), 决断, "半截")


def 归并符号(con, 中断: bool = False) -> dict:
    """归并一票。证与定符同进同退；中断则当场回收、留票、可再并。"""
    阻 = 阻写(con)
    if 阻:
        return {"ok": False, "错码": 阻}
    if gate.元值(con, "链装中", "") != "":
        # 上次硬掐断的标记未收：这里不收新票
        return {"ok": False, "错码": "半截脏"}
    obj = con.execute("SELECT * FROM 目标匣 WHERE 态='入' ORDER BY 件号 LIMIT 1").fetchone()
    if not obj:
        return {"ok": False, "错码": "无入件"}

    # 对撞夹具：在写事务里故意拉长窗口，让同窗第二笔撞上写锁
    迟滞 = int(gate.元值(con, "归并迟滞", "0") or "0")
    if 迟滞:
        time.sleep(迟滞 / 1000.0)

    件号 = obj["件号"]
    归并号 = _取号(con, "并")
    世代 = gate.元号(con, "归并世代") + 1
    _记账(con, "归并世代", str(世代))
    _记账(con, "链装中", 件号)
    _记账(con, "归并中号", 归并号)
    _记账(con, "归并中世", str(世代))
    con.execute(
        "UPDATE 目标匣 SET 态='并', 归并号=?, 砍半世代=? WHERE 件号=?",
        (归并号, 世代, 件号),
    )

    syms = gate.清单符(con, 件号)
    added, 证号表, 清符, 清笺 = [], [], [], []
    已定 = {
        r["符号"]
        for r in con.execute(
            "SELECT 符号 FROM 符号簿 WHERE 件号=? AND 态='定'", (件号,)
        ).fetchall()
    }
    try:
        for i, name in enumerate(syms):
            if name in 已定:
                continue  # 同符幂等：本件同符不另立、不另笺
            if con.execute("SELECT 1 FROM 符号簿 WHERE 符号=?", (name,)).fetchone():
                raise 撞符(name)  # 邻件借符：别件已有此符
            址 = _址(con)
            证号 = _立证(con, 件号, name, 世代, 归并号, "归并即时立证")
            con.execute(
                "INSERT INTO 符号簿(符号,名文,件号,址值,态,砍半世代) VALUES(?,?,?,?,?,?)",
                (name, name, 件号, 址, "定", 世代),
            )
            笺号 = _取号(con, "笺")
            con.execute(
                "INSERT INTO 重定位笺(笺号,符号,偏移,态,归并号,砍半世代) VALUES(?,?,?,?,?,?)",
                (笺号, name, "0x10", "待", 归并号, 世代),
            )
            added.append(name)
            证号表.append(证号)
            if 中断 and i == 0:
                # 只落一张定符：模拟进程在第二符号前被掐
                raise 掐断(name)
    except 掐断 as e:
        清符 += added
        清笺 += [
            r["笺号"]
            for r in con.execute(
                "SELECT 笺号 FROM 重定位笺 WHERE 归并号=? AND 态='待'", (归并号,)
            ).fetchall()
        ]
        事号 = _收半截(
            con, 件号, 归并号, 世代, 清符, 清笺, 证号表, "归并中断当场回收"
        )
        return {
            "ok": False,
            "错码": "半截链装",
            "件号": 件号,
            "归并号": 归并号,
            "砍半世代": 世代,
            "事件": 事号,
        }
    except 撞符 as e:
        con.execute("DELETE FROM 重定位笺 WHERE 归并号=? AND 态='待'", (归并号,))
        con.execute("DELETE FROM 符号簿 WHERE 件号=? AND 砍半世代=?", (件号, 世代))
        for 证 in 证号表:
            _撤证(con, 证)
        con.execute("UPDATE 目标匣 SET 态='入', 归并号='' WHERE 件号=?", (件号,))
        _记账(con, "链装中", "")
        return {"ok": False, "错码": "符已属别件", "符号": e.符号, "件号": 件号}

    _记账(con, "链装中", "")
    con.execute("UPDATE 目标匣 SET 态='并' WHERE 件号=?", (件号,))
    return {
        "ok": True,
        "件号": 件号,
        "归并号": 归并号,
        "砍半世代": 世代,
        "归并数": len(added),
        "符号": added,
        "证号": 证号表,
    }


# ---------------------------------------------------------------- 写中断夹具

def 归并写中断(con) -> dict:
    """模拟“纳入目标件后归并中杀进程”。

    先提交一张有证定符、一张无证定符和一条待笺，再把 `链装中` 标记留在库里，
    中止事务之外的收口——这就是硬掐断后库里的真实残态。
    不走正常回收口，留给自检/回滚读出来。
    """
    if gate.元值(con, "归并写中断", "0") != "1":
        return {"ok": False, "错码": "未设归并写中断"}
    obj = con.execute("SELECT * FROM 目标匣 WHERE 态='入' ORDER BY 件号 LIMIT 1").fetchone()
    if not obj:
        return {"ok": False, "错码": "无入件"}
    件号 = obj["件号"]
    归并号 = _取号(con, "并")
    世代 = gate.元号(con, "归并世代") + 1
    _记账(con, "归并世代", str(世代))
    _记账(con, "链装中", 件号)
    _记账(con, "归并中号", 归并号)
    _记账(con, "归并中世", str(世代))
    syms = gate.清单符(con, 件号)
    if syms:
        name = syms[0]
        _立证(con, 件号, name, 世代, 归并号, "中断夹具：半程已证")
        con.execute(
            "INSERT INTO 符号簿(符号,名文,件号,址值,态,砍半世代) VALUES(?,?,?,?,?,?)",
            (name, name, 件号, _址(con), "定", 世代),
        )
        con.execute(
            "INSERT INTO 重定位笺(笺号,符号,偏移,态,归并号,砍半世代) VALUES(?,?,?,?,?,?)",
            (_取号(con, "笺"), name, "0x10", "待", 归并号, 世代),
        )
    if len(syms) >= 2:
        name = syms[1]
        # 无证定符：半张定符落库后进程被杀
        con.execute(
            "INSERT INTO 符号簿(符号,名文,件号,址值,态,砍半世代) VALUES(?,?,?,?,?,?)",
            (name, name, 件号, _址(con), "定", 世代),
        )
    con.execute(
        "UPDATE 目标匣 SET 态='并', 归并号=?, 砍半世代=? WHERE 件号=?",
        (归并号, 世代, 件号),
    )
    return {
        "ok": True,
        "件号": 件号,
        "归并号": 归并号,
        "砍半世代": 世代,
        "残项": "无证定符 ×1，另有无笺定符，链装中未收",
    }


# ---------------------------------------------------------------- 读证

def 读砍半证(con, 件号: str | None = None) -> dict:
    证 = gate.立证(con, 件号)
    return {
        "件号": 件号 or "（全）",
        "证数": len(证),
        "砍半世代": max((c["砍半世代"] for c in 证), default=0),
        "证": 证,
    }


def 导砍半世代(con, 件号: str | None = None) -> dict:
    """导出砍半世代：件号全称 + 世代 + 证号表，供存证。"""
    证 = gate.立证(con, 件号)
    件 = {
        r["件号"]: r
        for r in con.execute("SELECT 件号, 件名, 砍半世代 FROM 目标匣").fetchall()
    }
    行 = [
        {
            "证号": c["证号"],
            "件号": c["件号"],
            "件名": 件[c["件号"]]["件名"] if c["件号"] in 件 else "",
            "符号": c["符号"],
            "砍半世代": c["砍半世代"],
            "归并号": c["归并号"],
            "件世代": 件[c["件号"]]["砍半世代"] if c["件号"] in 件 else 0,
        }
        for c in 证
    ]
    return {
        "世代": max((c["砍半世代"] for c in 证), default=0),
        "证数": len(证),
        "行": 行,
        "砍链世代": gate.元号(con, "砍链世代"),
    }


# ---------------------------------------------------------------- 回滚

def 半截自检(con) -> dict:
    """按库里状态报残：无证定符、悬笺、链装中标记、半截脏。"""
    无证 = gate.无证定符(con)
    悬 = gate.悬笺(con)
    中 = gate.元值(con, "链装中", "")
    脏 = gate.元值(con, "半截脏", "0") == "1"
    孤 = 孤符(con)
    return {
        "残": bool(无证 or 悬 or 中 or 脏),
        "无证定符": 无证,
        "悬笺": 悬,
        "链装中": 中,
        "孤符": 孤,
        "半截根": gate.元值(con, "半截根", ""),
    }


def 孤符(con) -> list[dict]:
    """旁证：件已回“入”而簿里仍有定符。

    只报不杀——有证定符受“有证不杀”保护，回口后由同符幂等再并接管。
    不计数落 `残`，避免回滚口与半写口对同一张有证符反复下手。
    """
    out = []
    for r in con.execute(
        "SELECT b.符号, b.件号, b.砍半世代, o.态 AS 件态, o.砍半世代 AS 件世代 "
        "FROM 符号簿 b JOIN 目标匣 o ON b.件号=o.件号 "
        "WHERE b.态='定' AND o.态='入'"
    ).fetchall():
        out.append(dict(r))
    return out


def 回滚半截链装(con) -> dict:
    """按符号簿定行当家清残（回滚口）。

    - 定符无证者删；其待笺若因此失去定行，一并清（笺对不上账的残项）；
    - 其余未写侧待笺不杀，水位保留可回翻；
    - 半截证撤、链装中标记清、半截脏清，砍链世代 +1；
    - 件态回“入”，可再并。
    无残则拒（正例不进此口）。
    """
    自检 = 半截自检(con)
    if not 自检["残"]:
        return {"ok": False, "错码": "无半截"}

    无证 = 自检["无证定符"]
    清符 = [x["符号"] for x in 无证]
    清笺 = []
    for s in 清符:
        # 笺不论待/写：符号一离簿，笺就对不上账，按符号簿定行一并清
        for n in con.execute(
            "SELECT 笺号 FROM 重定位笺 WHERE 符号=?", (s,)
        ).fetchall():
            清笺.append(n["笺号"])

    for s in 清符:
        con.execute("DELETE FROM 符号簿 WHERE 符号=? AND 态='定'", (s,))
    if 清符:
        con.execute(
            "UPDATE 砍半证 SET 态='撤' WHERE 态='立' AND 符号 IN (%s)"
            % ",".join("?" * len(清符)),
            tuple(清符),
        )
    for 号 in 清笺:
        con.execute("DELETE FROM 重定位笺 WHERE 笺号=?", (号,))

    件号集 = {x["件号"] for x in 无证}
    中 = 自检["链装中"]
    if 中:
        件号集.add(中)
    世次 = gate.元号(con, "砍链世代") + 1
    for 件 in 件号集:
        con.execute(
            "UPDATE 目标匣 SET 态='入', 归并号='', 砍半世代=? WHERE 件号=?", (世次, 件)
        )
    _记账(con, "砍链世代", str(世次))
    _记账(con, "半截脏", "0")
    _记账(con, "半截根", "")
    _记账(con, "链装中", "")
    _记账(con, "回滚截至", time.strftime("%Y-%m-%dT%H:%M:%S"))
    # 待笺水位：回滚后留下未写的待笺，记数可回翻
    待余 = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='待'").fetchone()["c"]
    _记账(con, "重定位水位", str(待余))
    事号 = _事件(
        con,
        ",".join(sorted(件号集)),
        gate.元值(con, "归并中号", ""),
        世次,
        len(清符),
        "按符号簿定行清无证定符/孤符",
        "回滚",
    )
    return {
        "ok": True,
        "砍链世代": 世次,
        "清残数": len(清符),
        "清证数": len(清符),
        "清笺数": len(清笺),
        "待笺余": 待余,
        "事件": 事号,
        "件号": sorted(件号集),
    }


def 半写清残(con) -> dict:
    """半写清残：只清未成那一半，不碰已成、不假定符。

    未成半张 = 无证/孤定符 + 其笺（不论待/写，符号离簿即对不上账）。
    有证成符、旁听表里的未写待笺保水位；返回剩余待笺数。
    """
    无证 = gate.无证定符(con)
    清符, 清笺 = [], []
    for x in 无证:
        清符.append(x["符号"])
        con.execute("DELETE FROM 符号簿 WHERE 符号=? AND 态='定'", (x["符号"],))
        for n in con.execute(
            "SELECT 笺号 FROM 重定位笺 WHERE 符号=?", (x["符号"],)
        ).fetchall():
            con.execute("DELETE FROM 重定位笺 WHERE 笺号=?", (n["笺号"],))
            清笺.append(n["笺号"])
    if not 清符:
        return {"ok": False, "错码": "无半写残"}
    _记账(con, "半截脏", "0")
    _记账(con, "链装中", "")
    剩余 = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='待'").fetchone()["c"]
    _记账(con, "重定位水位", str(剩余))
    return {"ok": True, "清残数": len(清符), "清笺数": len(清笺), "待笺余": 剩余}
