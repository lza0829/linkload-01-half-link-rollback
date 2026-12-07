from __future__ import annotations

import os
import sqlite3
from pathlib import Path

_ISO = None


def data_dir() -> Path:
    return Path(os.environ.get("数据目录", "data-smoke"))


def connect(timeout: float = 8.0, isolation_level=None) -> sqlite3.Connection:
    """isolation_level=None：显式 BEGIN/COMMIT，由 service 掌控事务边界。"""
    data_dir().mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(
        data_dir() / "linkload.db", timeout=timeout, isolation_level=isolation_level
    )
    con.row_factory = sqlite3.Row
    return con


def rows(con: sqlite3.Connection, sql: str, args=()) -> list[dict]:
    return [dict(r) for r in con.execute(sql, args).fetchall()]
