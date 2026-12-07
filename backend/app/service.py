"""链装服务层：每个写口一事务，模块内读写复用同一连接。"""
from __future__ import annotations

import sqlite3

from app.db import connect
from app.modules.半截链装回滚 import half_link_gate as gate
from app.modules.半截链装回滚 import rollback as roll
from app.modules.半截链装回滚.rollback import _取号


def _写(动作, *参数, 超时: float = 1.5) -> dict:
    """开写事务跑一个动作：正常返回则提交，异常则回滚。"""
    try:
        con = roll.开启(timeout=超时)
    except sqlite3.OperationalError:
        return {"ok": False, "错码": "双写撞"}
    try:
        r = 动作(con, *参数)
    except sqlite3.OperationalError as e:
        roll.弃(con)
        if "locked" in str(e) or "busy" in str(e):
            return {"ok": False, "错码": "双写撞"}
        raise
    except BaseException:
        roll.弃(con)
        raise
    roll.收(con)
    return r


def _读(动作, *参数):
    con = connect()
    con.execute("BEGIN")
    try:
        return 动作(con, *参数)
    finally:
        con.execute("ROLLBACK")
        con.close()


# ---------------------------------------------------------------- 读口

def 链况览() -> dict:
    def 算(con):
        n = {
            "件入": con.execute(
                "SELECT COUNT(*) c FROM 目标匣 WHERE 态 IN ('入','并')"
            ).fetchone()["c"],
            "符定": con.execute(
                "SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'"
            ).fetchone()["c"],
            "笺写": con.execute(
                "SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'"
            ).fetchone()["c"],
            "像落": con.execute(
                "SELECT COUNT(*) c FROM 映像本 WHERE 态='落'"
            ).fetchone()["c"],
            "轨成": con.execute(
                "SELECT COUNT(*) c FROM 段映轨 WHERE 结果文='成'"
            ).fetchone()["c"],
            "谱行": con.execute("SELECT COUNT(*) c FROM 装载谱").fetchone()["c"],
            "半截脏": gate.元值(con, "半截脏", "0") == "1",
            "无证定符": len(gate.无证定符(con)),
            "砍链世代": gate.元号(con, "砍链世代"),
        }
        return n

    return _读(算)


def 列表(名: str) -> list[dict]:
    table = {
        "目标匣": "目标匣",
        "符号簿": "符号簿",
        "重定位笺": "重定位笺",
        "映像本": "映像本",
        "段映轨": "段映轨",
        "装载谱": "装载谱",
        "砍半证": "砍半证",
        "半截事件": "半截事件",
    }.get(名)
    if not table:
        return []
    return _读(lambda con: [dict(r) for r in con.execute(
        f"SELECT * FROM {table} ORDER BY 1"
    ).fetchall()])


def 链核位() -> dict:
    return _读(gate.链核位)


def 链眉栏() -> dict:
    return _读(gate.栏色)


def 朝榜() -> dict:
    return _读(gate.朝榜)


def 读砍半证(件号: str | None = None) -> dict:
    return _读(roll.读砍半证, 件号)


def 导砍半世代(件号: str | None = None) -> dict:
    return _读(roll.导砍半世代, 件号)


def 半截自检() -> dict:
    return _读(roll.半截自检)


def 半截事件() -> list[dict]:
    return _读(lambda con: [dict(r) for r in con.execute(
        "SELECT * FROM 半截事件 ORDER BY 事件号"
    ).fetchall()])


# ---------------------------------------------------------------- 写口

def 链面清匣() -> dict:
    return _写(roll.链面清匣)


def 纳入目标件(件名: str = "boot.o") -> dict:
    return _写(roll.纳入目标件, 件名)


def 归并符号() -> dict:
    return _写(roll.归并符号)


def 归并写中断() -> dict:
    return _写(roll.归并写中断)


def 回滚半截链装() -> dict:
    return _写(roll.回滚半截链装)


def 半写清残() -> dict:
    return _写(roll.半写清残)


def 维护冻链(主: str = "ops", 值: str = "1") -> dict:
    def 动(con):
        roll.维护锁(con, 主, 值)
        return {"ok": True, "维护锁": gate.元值(con, "维护锁"), "维护主": 主}

    return _写(动)


def _阻(con) -> str | None:
    return roll.阻写(con)


def 写重定位() -> dict:
    def 动(con):
        阻 = _阻(con)
        if 阻:
            return {"ok": False, "错码": 阻}
        note = con.execute(
            "SELECT * FROM 重定位笺 WHERE 态='待' ORDER BY 笺号 LIMIT 1"
        ).fetchone()
        if not note:
            return {"ok": False, "错码": "无待笺"}
        sym = con.execute(
            "SELECT * FROM 符号簿 WHERE 符号=? AND 态='定'", (note["符号"],)
        ).fetchone()
        if not sym:
            return {"ok": False, "错码": "符未定"}
        证 = con.execute(
            "SELECT 1 FROM 砍半证 WHERE 符号=? AND 态='立'", (note["符号"],)
        ).fetchone()
        if not 证:
            return {"ok": False, "错码": "符无证"}
        con.execute("UPDATE 重定位笺 SET 态='写' WHERE 笺号=?", (note["笺号"],))
        return {
            "ok": True,
            "笺号": note["笺号"],
            "符号": note["符号"],
            "址值": sym["址值"],
        }

    return _写(动)


def 落盘映像() -> dict:
    def 动(con):
        阻 = _阻(con)
        if 阻:
            return {"ok": False, "错码": 阻}
        if gate.元值(con, "链装中", "") != "":
            return {"ok": False, "错码": "半截脏"}
        n_sym = con.execute(
            "SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'"
        ).fetchone()["c"]
        n_rel = con.execute(
            "SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'"
        ).fetchone()["c"]
        n_待 = con.execute(
            "SELECT COUNT(*) c FROM 重定位笺 WHERE 态='待'"
        ).fetchone()["c"]
        if n_sym < 1 or n_rel < 1:
            return {"ok": False, "错码": "未齐链"}
        if n_待:
            return {"ok": False, "错码": "笺未写齐"}
        无证 = gate.无证定符(con)
        if 无证:
            return {"ok": False, "错码": "无证定符"}
        entry = con.execute(
            "SELECT 址值 FROM 符号簿 WHERE 态='定' ORDER BY 符号 LIMIT 1"
        ).fetchone()["址值"]
        像号 = _取号(con, "像")
        字节长 = 256 + n_sym * 32 + n_rel * 8
        con.execute(
            "INSERT INTO 映像本(像号,入口址,字节长,态) VALUES(?,?,?,?)",
            (像号, entry, 字节长, "落"),
        )
        轨号 = _取号(con, "轨")
        con.execute(
            "INSERT INTO 段映轨(轨号,像号,段名,起址,结果文) VALUES(?,?,?,?,?)",
            (轨号, 像号, ".text", entry, "成"),
        )
        谱号 = _取号(con, "谱")
        con.execute(
            "INSERT INTO 装载谱(谱号,像号,符数,重定条数) VALUES(?,?,?,?)",
            (谱号, 像号, n_sym, n_rel),
        )
        return {"ok": True, "像号": 像号, "入口址": entry, "字节长": 字节长}

    return _写(动)


def 钉段映轨() -> dict:
    def 动(con):
        img = con.execute(
            "SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1"
        ).fetchone()
        if not img:
            return {"ok": False, "错码": "无落像"}
        轨号 = _取号(con, "轨")
        con.execute(
            "INSERT INTO 段映轨(轨号,像号,段名,起址,结果文) VALUES(?,?,?,?,?)",
            (轨号, img["像号"], ".data", hex(int(img["入口址"], 16) + 0x200), "成"),
        )
        return {"ok": True, "轨号": 轨号, "像号": img["像号"]}

    return _写(动)


def 抽装载谱() -> dict:
    def 动(con):
        img = con.execute(
            "SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1"
        ).fetchone()
        if not img:
            return {"ok": False, "错码": "无落像"}
        n_sym = con.execute(
            "SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'"
        ).fetchone()["c"]
        n_rel = con.execute(
            "SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'"
        ).fetchone()["c"]
        谱号 = _取号(con, "谱")
        con.execute(
            "INSERT INTO 装载谱(谱号,像号,符数,重定条数) VALUES(?,?,?,?)",
            (谱号, img["像号"], n_sym, n_rel),
        )
        return {"ok": True, "谱号": 谱号, "像号": img["像号"]}

    return _写(动)


def 打半截链票() -> dict:
    def 动(con):
        roll._记账(con, "半截脏", "1")
        img = con.execute(
            "SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1"
        ).fetchone()
        if img:
            con.execute("UPDATE 映像本 SET 态='脏' WHERE 像号=?", (img["像号"],))
        return {"ok": True, "半截脏": True}

    return _写(动)


def 断点自检() -> dict:
    """启动时收口：库里有 `链装中` 标记（硬掐断残留）则按符号簿回滚。"""
    检 = 半截自检()
    if 检.get("链装中"):
        return _写(roll.回滚半截链装)
    return {"ok": True, "残": 检.get("残", False), "自检": 检}
