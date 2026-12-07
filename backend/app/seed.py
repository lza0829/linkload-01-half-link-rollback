from __future__ import annotations

import os
from pathlib import Path

from app.db import connect, data_dir


DDL = """
CREATE TABLE IF NOT EXISTS 元(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS 目标匣(
  件号 TEXT PRIMARY KEY, 件名 TEXT, 架构文 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 符号簿(
  符号 TEXT PRIMARY KEY, 名文 TEXT, 件号 TEXT, 址值 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 重定位笺(
  笺号 TEXT PRIMARY KEY, 符号 TEXT, 偏移 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 映像本(
  像号 TEXT PRIMARY KEY, 入口址 TEXT, 字节长 INTEGER, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 段映轨(
  轨号 TEXT PRIMARY KEY, 像号 TEXT, 段名 TEXT, 起址 TEXT, 结果文 TEXT
);
CREATE TABLE IF NOT EXISTS 装载谱(
  谱号 TEXT PRIMARY KEY, 像号 TEXT, 符数 INTEGER, 重定条数 INTEGER
);
CREATE TABLE IF NOT EXISTS 砍半证(
  证号 TEXT PRIMARY KEY, 件号 TEXT, 符号 TEXT,
  砍半世代 INTEGER, 归并号 TEXT, 态 TEXT, 注文 TEXT
);
CREATE TABLE IF NOT EXISTS 半截事件(
  事件号 TEXT PRIMARY KEY, 件号 TEXT, 归并号 TEXT,
  砍半世代 INTEGER, 符号数 INTEGER, 决断文 TEXT, 态 TEXT, 时刻 TEXT
);
"""

# 旧库补列：语法 表/列/类型。只增不改。
MIGRATE = [
    ("目标匣", "归并号", "TEXT"),
    ("目标匣", "砍半世代", "INTEGER DEFAULT 0"),
    ("符号簿", "砍半世代", "INTEGER DEFAULT 0"),
    ("重定位笺", "归并号", "TEXT"),
    ("重定位笺", "砍半世代", "INTEGER DEFAULT 0"),
]

DEFAULTS = {
    "序号": "0",
    "半截脏": "0",
    "下一址": "4096",
    "链眉态": "正常",
    "半截根": "",
    "回滚截至": "",
    "维护锁": "0",
    "维护主": "",
    "维护始": "",
    "重定位水位": "0",
    "归并世代": "0",
    "砍链世代": "0",
    "归并写中断": "0",
    "归并迟滞": "0",
}


def _补列(con) -> None:
    for table, col, typ in MIGRATE:
        have = {r["name"] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
        if col not in have:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")


def 初始化库() -> None:
    data_dir().mkdir(parents=True, exist_ok=True)
    con = connect()
    con.executescript(DDL)
    _补列(con)
    for 键, 值 in DEFAULTS.items():
        if not con.execute("SELECT 1 FROM 元 WHERE 键=?", (键,)).fetchone():
            con.execute("INSERT INTO 元(键,值) VALUES(?,?)", (键, 值))
    # seed 归并写中断：环境给值则覆盖，供“归并中杀进程”夹具使用
    中断 = os.environ.get("归并写中断")
    if 中断 is not None:
        con.execute(
            "INSERT INTO 元(键,值) VALUES('归并写中断',?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
            (str(int(中断)),),
        )
    # seed 归并迟滞(ms)：仅对撞夹具用，拉长写窗让同窗第二笔撞锁
    迟滞 = os.environ.get("归并迟滞")
    if 迟滞 is not None:
        con.execute(
            "INSERT INTO 元(键,值) VALUES('归并迟滞',?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
            (str(int(迟滞)),),
        )
    fx = Path(os.environ.get("预置目录", str(Path(__file__).resolve().parents[2] / "fixtures")))
    pref = fx / "预置件.json"
    if pref.exists():
        raw = pref.read_text(encoding="utf-8")
    else:
        raw = '[{"件名":"boot.o","架构文":"amd64","符号":["_start","init"]}]'
    con.execute(
        "INSERT INTO 元(键,值) VALUES('预置件',?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (raw,),
    )
    con.commit()
    con.close()
