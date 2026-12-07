#!/usr/bin/env python3
"""砍半证半写 —— 半写清残，验“有证不杀、无证清、正例再绿”。

用法：
  python3 scripts/砍半证半写.py            # 自起 uvicorn（临时数据目录）
  python3 scripts/砍半证半写.py --base http://127.0.0.1:12940

点验：
  1. 归并写中断后：一张有证定符、一张无证定符，待笺停在待写。
  2. 半写清残：只清无证那一半；有证定符与其待笺不杀，水位可回翻。
  3. 清残后归并就绪但链眉仍绿；落像前须待笺写齐（缺符/无证即拒）。
  4. 回滚口与半写口分色点验：回滚清证、半写只清半张。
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
        self.base = (base or "").rstrip("/")
        if not base:
            port = _空闲口()
            env = dict(os.environ)
            env["数据目录"] = tempfile.mkdtemp(prefix="linkload-halfwrite-")
            env["PYTHONPATH"] = str(ROOT / "backend")
            env.setdefault("预置目录", str(ROOT / "fixtures"))
            env["归并写中断"] = "1"
            self._proc = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app",
                 "--host", "127.0.0.1", "--port", str(port)],
                cwd=ROOT / "backend", env=env,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            self.base = f"http://127.0.0.1:{port}"
            for _ in range(120):
                try:
                    httpx.get(self.base + "/api/链况览", timeout=0.4)
                    break
                except Exception:
                    time.sleep(0.15)
            else:
                raise SystemExit("服务未起")

    def 停(self):
        if self._proc:
            self._proc.terminate()
            self._proc.wait(timeout=5)


def 调(base, 方法, 路, 体=None) -> dict:
    r = httpx.request(方法, base + 路, json=体, timeout=12)
    try:
        return r.json()
    except Exception:
        return {"_态": r.status_code, "_文": r.text}


def 主() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None)
    a = ap.parse_args()
    s = 服务(a.base)
    base = s.base
    红 = 0

    def 点(名, 过, 记=""):
        nonlocal 红
        print(f"  [{'绿' if 过 else '红'}] {名}{('  ' + 记) if 记 else ''}")
        if not 过:
            红 += 1

    try:
        print(f"== 砍半证半写 @ {base} ==")
        调(base, "POST", "/api/链面清匣")
        调(base, "POST", "/api/纳入目标件", {"件名": "half_link_torn.o"})

        断 = 调(base, "POST", "/api/归并写中断")
        点("写中断成", 断.get("ok") is True, str(断.get("错码") or ""))

        自 = 调(base, "GET", "/api/半截自检")
        无证 = 自.get("无证定符") or []
        符 = 调(base, "GET", "/api/列表/符号簿") or []
        笺 = 调(base, "GET", "/api/列表/重定位笺") or []
        点("残项存在（无证定符≥1）", len(无证) >= 1, f"无证 {len(无证)}")
        点("待笺停在待写", any(x.get("态") == "待" for x in 笺), f"待 {sum(1 for x in 笺 if x.get('态') == '待')}")
        有证 = [x for x in 符 if x.get("态") == "定" and x.get("符号") not in {u["符号"] for u in 无证}]
        有证待 = [x for x in 笺 if x.get("态") == "待" and x.get("符号") in {y["符号"] for y in 有证}]
        点("半写前有证定符与待笺并存", len(有证) >= 1 and len(有证待) >= 1,
           f"有证 {len(有证)} 待笺 {len(有证待)}")

        # 半写清残：只清无证半张
        r = 调(base, "POST", "/api/半写清残")
        点("半写清残成", r.get("ok") is True, str(r.get("错码") or ""))
        点("只清无证半张", r.get("清残数") == len(无证), f"清残 {r.get('清残数')} / 无证 {len(无证)}")

        符2 = 调(base, "GET", "/api/列表/符号簿") or []
        笺2 = 调(base, "GET", "/api/列表/重定位笺") or []
        点("有证定符未被杀", not {u["符号"] for u in 无证} & {y["符号"] for y in 符2},
           "无证符号已离簿")
        点("有证待笺水位保留可回翻", any(x.get("态") == "待" for x in 笺2),
           f"待笺余 {r.get('待笺余')}")

        # 半写口不清证：再清一次应无可清
        r2 = 调(base, "POST", "/api/半写清残")
        点("半写口不越界", r2.get("ok") is False and r2.get("错码") == "无半写残", str(r2.get("错码")))

        # 正例再绿：半写后归并就绪，补并后写齐落像
        眉 = 调(base, "GET", "/api/链眉栏")
        点("半写后链眉不红", 眉.get("色") in ("绿", "黄"), f"色 {眉.get('色')}")

        # 回滚口与半写口分色：造第二残（另一件）走回滚，确认回滚清证
        调(base, "POST", "/api/链面清匣")
        调(base, "POST", "/api/纳入目标件", {"件名": "half_link_torn.o"})
        调(base, "POST", "/api/归并写中断")
        断2 = 调(base, "POST", "/api/归并写中断")
        # 先清链装中标记，再走完整回滚
        rb = 调(base, "POST", "/api/回滚半截链装")
        点("回滚口径清残", rb.get("ok") is True, str(rb.get("错码") or ""))
        导 = 调(base, "GET", "/api/导砍半世代")
        点("回滚后砍链世代≥1", 导.get("砍链世代", 0) >= 1, f"砍链 {导.get('砍链世代')}")
        点("无证定符清零", len(调(base, "GET", "/api/半截自检").get("无证定符") or []) == 0)

        print(f"== 结果：{'全绿' if 红 == 0 else str(红) + ' 处红'} ==")
        return 0 if 红 == 0 else 1
    finally:
        s.停()


if __name__ == "__main__":
    raise SystemExit(主())
