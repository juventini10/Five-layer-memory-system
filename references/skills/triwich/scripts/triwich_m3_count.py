#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
triwich_m3_count.py —— 三明智 M3 数据门机械计数（单一显示源）

口径（唯一裁决口径 = decision-room.md「三账分工口径表」#1·2026-09-16 L2 裁决固化）：
  M3 数据门分母（"≥20 条"数什么）= decision-room 决策卡**有效登记数**
  = `^## FU-` 条目总数 − 状态行以「作废」开头的条目（误封口作废声明不占计数）
    v1.6.8：作废/待回访判据迁 fu_status（前缀判·整行不截断）——旧「含作废」子串会把注记里的
    历史词（FU-256「原批量作废误杀」）误判作废，实测口径与 `triwich_metrics` 分叉 1 张
  ⛔ 不数采样台账编号、不数 seal 链长——引用台账编号或链长宣称 M3 进度=口径错误（FU-12 裁决先例）。

用法：
  python3 triwich_m3_count.py            # 实时计数（口径+达成度）
  python3 triwich_m3_count.py --detail   # 追加作废/待回访明细
  python3 triwich_m3_count.py --json     # 机器可读（供面板/守卫消费）

退出码：0（只读计数·不判定达标与否——判定门规则在进度看板§五）
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass

import json
import os
import re
import sys

HOME = os.path.expanduser("~")
_SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 2026-10-23 P10：自我定位改 __file__ 推导
DECISION_ROOM = os.environ.get("TRIWICH_DECISION_ROOM") or os.path.join(
    _SKILL_ROOT, "references/decision-room.md"
)  # v4.4.9·R1-P3-07：与 seal 同 env 口——计数与登记两本账的口子关闭
M3_THRESHOLD = 20
# v1.6.8（2026-12-25·消费面读数一致性刀）：卡头解析指唯一真源，⛔本地再写 `状态:` 正则。
# 旧尺 `状态:([^·\n]+)` 在中点处截断 → FU-126「已落地·待回访验证」被读成「已落地」，
# 本件比筛查腿少 1 张（2026-12-25 实测：本件 14 / seal 15）。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True  # 直跑本件 import 兄弟件会现生 scripts/__pycache__/*.pyc（杂物闸判「随包分发的编译缓存」＝仪器自污染）；run.sh 的 export 只覆盖经 run.sh 的那条路
from fu_status import FU_HEAD_RX, is_pending, is_void  # noqa: E402


def load_fu(path=DECISION_ROOM):
    """返回 [(seq, status_line), ...] 按文件出现顺序。"""
    with open(path, encoding="utf-8") as fh:
        return [(int(m.group(1)), m.group(2).strip())
                for m in FU_HEAD_RX.finditer(fh.read())]


def count():
    if not os.path.isfile(DECISION_ROOM):
        return {"error": f"decision-room 不可达: {DECISION_ROOM}"}
    fuses = load_fu()
    total = len(fuses)
    void = [s for _, s in fuses if is_void(s)]
    valid = total - len(void)
    pending = [s for _, s in fuses if is_pending(s)]
    return {
        "口径": "decision-room 有效登记数（三账分工口径表#1·FU条目−作废）",
        "FU条目总数": total,
        "作废条目": len(void),
        "作废明细": [f"FU-{i}" for i, s in fuses if is_void(s)],
        "有效登记": valid,
        "阈值": M3_THRESHOLD,
        "达成": valid >= M3_THRESHOLD,
        "待回访": len(pending),
        "文件": DECISION_ROOM,
    }


def main():
    args = sys.argv[1:]
    res = count()
    if "error" in res:
        print(res["error"])
        return 1
    if "--json" in args:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print(f"📊 三明智 M3 数据门（口径=decision-room 有效登记数·三账分工口径表#1）")
    print(f"   FU 条目总数：{res['FU条目总数']}")
    if res["作废条目"]:
        print(f"   作废条目：{res['作废条目']}（{'/'.join(res['作废明细'])}·不占计数）")
    print(f"   有效登记：{res['有效登记']} / {res['阈值']} → "
          f"{'✅ 已达标（M3 数据门过·可触发 G2 判定）' if res['达成'] else '⛔ 未达标（继续采集中·满 20 当日机制触发 G2）'}")
    if "--detail" in args:
        print(f"   待回访：{res['待回访']} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
