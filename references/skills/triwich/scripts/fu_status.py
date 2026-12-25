#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fu_status.py — decision-room 卡头「状态」token 的唯一解析真源（triwich v1.6.8）

病名=一个语义四套尺：`followup` 筛查、待回访计数、改进建议生成、指标看板各自手写卡头正则与
「在队」判据。任何一种截断都会让卡片在部分面上静默消失，且没有任何告警——
2026-12-25 实测同一份台账：`triwich_seal v1.6.7` 判 15 条，`triwich_m3_count` 与
`triwich_improve_gen` 各判 14 条，差的正是 FU-126「已落地·待回访验证」
（被 `状态:([^·\\n]+)` 在中点处截成「已落地」）。`triwich_metrics` 更是第三种口径
（整行捕获但按「有效数−已回访数」算计数，不产出集合）。

修法：①状态行整行捕获（⛔在 `·`／空白处截断）；②「在队」判据只住本件；
消费面一律 import。⛔任何消费面再写一条 `状态:` 正则＝第二本账——
机检见 `scripts/run.sh` 的「消费面读数一致性」段（结构腿＋现网集合相等腿，分叉即红）。

判据：pending = 状态 token 含「待回访」且不以 CLOSED_PREFIXES 开头。
前缀优先（非子串）＝⛔让「作废（原待回访·批量裁决）」复活成假红，
同时⛔让「待回访（2026-12-24 抽验复活·原批量作废误杀）」被「作废」二字误杀。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import os
import re
import sys

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ROOM = os.environ.get("TRIWICH_DECISION_ROOM") or os.path.join(
    SKILL_ROOT, "references", "decision-room.md")

# 整行捕获（行尾空白不入 token）：FU 卡头唯一尺
FU_HEAD_RX = re.compile(r"^## FU-(\d+)\s*·\s*状态:([^\n]*?)\s*$", re.MULTILINE)
# 已出队前缀：命中即不再算在队（⛔用子串，那会让注记里的历史词误杀卡片）
CLOSED_PREFIXES = ("作废", "已回访", "已闭环", "已完成")
PENDING_KW = "待回访"

VERSION = "1.0.0"


def heads(text):
    """返回 [(seq:int, status:str), …]，按文件出现顺序。"""
    return [(int(m.group(1)), m.group(2).strip()) for m in FU_HEAD_RX.finditer(text)]


def is_pending(status):
    """「在队」唯一判据：含「待回访」且非出队前缀。"""
    st = (status or "").strip()
    return bool(st) and not st.startswith(CLOSED_PREFIXES) and PENDING_KW in st


def is_void(status):
    """「作废」判据：前缀命中——⛔用子串，那会把注记里的历史词（FU-256「原批量作废误杀」）当作废。"""
    return (status or "").strip().startswith("作废")


def is_resolved(status):
    """「已回访」判据：前缀命中（与 resolve 改写出的 `状态:已回访(YYYY-MM-DD)` 对齐）。"""
    return (status or "").strip().startswith("已回访")


def pending_seqs(text):
    """在队卡号集合（排序后的 FU-N 列表）——消费面对账用。"""
    return sorted(("FU-%d" % s for s, st in heads(text) if is_pending(st)),
                  key=lambda x: int(x.split("-")[1]))


def read_pending(path=None):
    """读盘取在队集合。返回 (seqs, None) 或 (None, 原因)——⛔把不可达当 0 条。"""
    p = path or DEFAULT_ROOM
    if not os.path.isfile(p):
        return None, "decision-room 不可达: %s" % p
    try:
        with open(p, encoding="utf-8") as fh:
            return pending_seqs(fh.read()), None
    except OSError as exc:
        return None, "decision-room 读取失败: %s" % exc


def main():
    seqs, err = read_pending(sys.argv[1] if len(sys.argv) > 1 else None)
    if err:
        print("FU-STATUS:FAIL %s" % err)
        return 2
    print("FU-STATUS:OK v%s n=%d %s" % (VERSION, len(seqs), " ".join(seqs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
