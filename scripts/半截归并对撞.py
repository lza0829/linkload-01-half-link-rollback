#!/usr/bin/env python3
"""半截归并对撞 —— 真双线程打同一链面，收口须失败闭。

用法：
  python3 scripts/半截归并对撞.py            # 自起 uvicorn（临时数据目录）
  python3 scripts/半截归并对撞.py --base http://127.0.0.1:12940

点验：
  1. 归并对撞：两线程同发 /api/归并符号，只许一票成，另一票须“双写撞/半截脏”。
  2. 回滚对撞：链装中残态下两线程同发 /api/回滚半截链装，只许一票成。
  3. 收口后符号簿无无证定符，链眉禁画可并绿，砍链号与件号同屏。
退出码 0=全过，1=有红。
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def _空闲口() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class 服务:
    def __init__(self, base: str | None):
        self._proc = None
        self.base = base.rstrip("/") if base else ""
        if not base:
            self._port = _空闲口()
            self._dir = tempfile.mkdtemp(prefix="linkload-collide-")
            env = dict(os.environ)
            env["数据目录"] = self._dir
            env["PYTHONPATH"] = str(ROOT / "backend")
            env.setdefault("预置目录", str(ROOT / "fixtures"))
            env["归并写中断"] = "1"  # 供回滚对撞造残
            env["归并迟滞"] = "3000"  # 拉长写窗超过写锁超时，让第二笔真撞锁
            self._proc = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app",
                 "--host", "127.0.0.1", "--port", str(self._port)],
                cwd=ROOT / "backend", env=env,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            self.base = f"http://127.0.0.1:{self._port}"
            self._等起()

    def _等起(self):
        for _ in range(120):
            try:
                httpx.get(self.base + "/api/链况览", timeout=0.4)
                return
            except Exception:
                time.sleep(0.15)
        raise SystemExit("服务未起")

    def 停(self):
        if self._proc:
            self._proc.terminate()
            self._proc.wait(timeout=5)


def 调(base: str, 方法: str, 路: str, 体=None) -> dict:
    r = httpx.request(方法, base + 路, json=体, timeout=12)
    try:
        return r.json()
    except Exception:
        return {"_态": r.status_code, "_文": r.text}


def 双线程(base: str, 路: str, 体=None) -> list[dict]:
    """真双线程同发，barrier 对齐同一窗。"""
    栅 = threading.Barrier(2)
    出: list[dict] = [None, None]  # type: ignore

    def 击(i):
        栅.wait()
        出[i] = 调(base, "POST", 路, 体)

    t = [threading.Thread(target=击, args=(i,)) for i in range(2)]
    for x in t:
        x.start()
    for x in t:
        x.join()
    return 出


def 主() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None)
    a = ap.parse_args()
    s = 服务(a.base)
    base = s.base
    红 = 0

    def 点(名: str, 过: bool, 记=""):
        nonlocal 红
        print(f"  [{'绿' if 过 else '红'}] {名}{('  ' + 记) if 记 else ''}")
        if not 过:
            红 += 1

    try:
        print(f"== 半截归并对撞 @ {base} ==")
        调(base, "POST", "/api/链面清匣")
        调(base, "POST", "/api/纳入目标件", {"件名": "half_link_torn.o"})

        # 1) 归并对撞
        r2 = 双线程(base, "/api/归并符号")
        ok = [x for x in r2 if x and x.get("ok")]
        print("  归并对撞回执：", json.dumps(r2, ensure_ascii=False))
        点("归并只许一票成", len(ok) == 1, f"成 {len(ok)} 票")
        败 = [x for x in r2 if x and x.get("ok") is False]
        点("落败票失败闭", len(败) == 1, "另一票须 ok=False")
        点("落败票撞锁收口", bool(败) and 败[0].get("错码") in ("双写撞", "半截脏"),
           f"错码 {败[0].get('错码') if 败 else '—'}")

        核 = 调(base, "GET", "/api/链核位")
        点("收口后无无证定符", not 核.get("无证定符"), f"无证 {len(核.get('无证定符') or [])}")
        眉 = 调(base, "GET", "/api/链眉栏")
        点("链眉不许无证画可并", not (眉.get("可并") and 眉.get("无证定符数")), f"色 {眉.get('色')}")

        # 2) 回滚对撞：先造链装中残态
        调(base, "POST", "/api/链面清匣")
        调(base, "POST", "/api/纳入目标件", {"件名": "half_link_torn.o"})
        断 = 调(base, "POST", "/api/归并写中断")
        if not 断.get("ok"):
            print("  注：服务未开“归并写中断”种子，改用归并正常票造残不可行；跳过回滚对撞。")
            点("归并写中断种子可用", False, str(断.get("错码")))
        else:
            检 = 调(base, "GET", "/api/半截自检")
            点("造出无证定符", len(检.get("无证定符") or []) >= 1, f"无证 {len(检.get('无证定符') or [])}")
            r3 = 双线程(base, "/api/回滚半截链装")
            print("  回滚对撞回执：", json.dumps(r3, ensure_ascii=False))
            ok3 = [x for x in r3 if x and x.get("ok")]
            点("回滚只许一票成", len(ok3) == 1, f"成 {len(ok3)} 票")
            检2 = 调(base, "GET", "/api/半截自检")
            点("回滚后残清零", 检2.get("残") is False)
            导 = 调(base, "GET", "/api/导砍半世代")
            件 = (调(base, "GET", "/api/列表/目标匣") or [{}])[0]
            点("砍链号与件号同屏", bool(件.get("件号")) and 导.get("砍链世代", 0) >= 1,
               f"件号 {件.get('件号')} 砍链世代 {导.get('砍链世代')}")

        print(f"== 结果：{'全绿' if 红 == 0 else str(红) + ' 处红'} ==")
        return 0 if 红 == 0 else 1
    finally:
        s.停()


if __name__ == "__main__":
    raise SystemExit(主())
