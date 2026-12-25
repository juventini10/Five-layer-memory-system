#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fu_consumer_consistency.py — 决策卡状态消费面读数一致性闸（v1.0.0·triwich v1.6.8）

为什么有本件（第一性）：病根不是"哪一面数错了"，是**同一个「在队」语义被四面各自实现**。
2026-12-25 实测同一份 decision-room：`triwich_seal` 判 15、`triwich_m3_count` 判 14、
`triwich_improve_gen` 判 14、`triwich_metrics` 判 15 但**集合内容不同**（把 FU-123「已闭环」
算进待回访、把 FU-256「待回访（…原批量作废误杀）」算成作废）。四处都自洽、没人报警——
FU-126 因此 79 天只在其中一面可见。v1.6.8 把判据收进 `fu_status.py`，本件负责**让它无法再次分叉**：

两腿（任一命中=FAIL·rc=1）：
  ① 结构腿：`scripts/*.py` 里除 `fu_status.py` 外不得再写 `状态:(` 捕获正则——第二把尺的形态本身。
  ② 现网腿：逐个真生产入口取「在队」读数（seal.followup_list / m3_count.count / improve_gen.load_decision_room /
     metrics.calc_decision_room），与 `fu_status.pending_seqs` 基准比集合（能给集合的比集合，
     只给计数的比计数），分叉即点名差在哪张卡。

⛔本件不复现判据（那等于再养一把尺）：所有消费面一律调它们自己的出厂函数，跑的就是现网那条路径。
副作用隔离：seal 的 followup 会向 `followup_ledger.log` 追加留痕（=筛查日计数），本件把
`TRIWICH_FOLLOWUP_LEDGER` 指向临时文件——⛔让对账跑一次就冒充"今天筛过一轮"。
用法：`python3 scripts/fu_consumer_consistency.py [--room PATH] [--quiet]`
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import importlib.util
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True  # 本件 import 兄弟件会现生 scripts/__pycache__/*.pyc——杂物闸判"随包分发的编译缓存"=仪器自污染（run.sh 有 export，直跑没有）

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)
VERSION = "1.0.0"
# 结构腿白名单：唯一持有卡头状态正则的件
STATUS_RX_OWNER = "fu_status.py"


def _load(mod_name, filename):
    spec = importlib.util.spec_from_file_location(mod_name, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = m
    spec.loader.exec_module(m)
    return m


def _pattern_strings(path):
    """只取真正被当正则用的字面量：`re.compile/match/search/findall/finditer(…)` 的首参常量。
    ⛔扫全文行——那会把 docstring/注释里引述旧尺的 `状态:(…)` 当第二把尺（自证式假红）。"""
    import ast
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        fname = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
        if fname not in {"compile", "match", "search", "findall", "finditer", "sub", "split"}:
            continue
        if not node.args or not isinstance(node.args[0], ast.Constant):
            continue
        val = node.args[0].value
        if isinstance(val, str):
            out.append((node.lineno, val))
    return out


def structural():
    """① 结构腿：谁在 fu_status 之外又写了一把 `状态:(` 捕获尺。"""
    hits = []
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".py") or fn == STATUS_RX_OWNER:
            continue
        try:
            for lineno, pat in _pattern_strings(os.path.join(HERE, fn)):
                if "状态:(" in pat:
                    hits.append("%s:%d" % (fn, lineno))
        except (OSError, SyntaxError):
            continue
    return hits


def faces(room):
    """② 现网腿：{面名: (集合|None, 计数)}——集合为 None 表示该面只出计数。"""
    out = {}
    base = _load("csx_fu_status", "fu_status.py")
    with open(room, encoding="utf-8") as fh:
        ref = base.pending_seqs(fh.read())
    out["fu_status(基准)"] = (ref, len(ref))

    seal = _load("csx_seal", "triwich_seal.py")
    rc, text = seal.followup_list(full=True)
    seqs = re.findall(r"· FU-(\d+)「", text)
    claimed = re.match(r"\s*(\d+) 条待回访|^无待回访", text)
    n = int(claimed.group(1)) if claimed and claimed.group(1) else 0
    out["triwich_seal.followup"] = (["FU-%s" % s for s in seqs], n)

    m3 = _load("csx_m3", "triwich_m3_count.py")
    res = m3.count()
    out["triwich_m3_count"] = (None, res.get("待回访", -1))

    ig = _load("csx_improve", "triwich_improve_gen.py")
    rows = ig.load_decision_room(room) or []
    out["triwich_improve_gen"] = (sorted(("FU-%d" % r["seq"] for r in rows if r["pending"]),
                                         key=lambda x: int(x.split("-")[1])),
                                  sum(1 for r in rows if r["pending"]))

    mt = _load("csx_metrics", "triwich_metrics.py")
    with open(room, encoding="utf-8") as fh:
        d = mt.calc_decision_room(fh.read())
    out["triwich_metrics"] = (None, d.get("待回访", -1))
    return ref, out


def check(room=None):
    room = room or os.environ.get("TRIWICH_DECISION_ROOM") or os.path.join(
        SKILL_ROOT, "references", "decision-room.md")
    if not os.path.isfile(room):
        return 2, "FU-CONSISTENCY:FAIL decision-room 不可达 %s" % room
    hits = structural()
    # m3_count / triwich_seal 在 import 期读 TRIWICH_DECISION_ROOM 定盘——夹具测试要先钉住
    os.environ["TRIWICH_DECISION_ROOM"] = room
    ref, out = faces(room)
    bad = []
    lines = []
    for name, (seqs, n) in out.items():
        if n != len(ref):
            bad.append("%s 计数 %s≠基准 %d" % (name, n, len(ref)))
        if seqs is not None and name != "fu_status(基准)" and sorted(seqs) != sorted(ref):
            miss = sorted(set(ref) - set(seqs), key=lambda x: int(x.split("-")[1]))
            extra = sorted(set(seqs) - set(ref), key=lambda x: int(x.split("-")[1]))
            bad.append("%s 集合分叉（缺 %s／多 %s）" % (name, miss or "—", extra or "—"))
        lines.append("  · %s = %d%s" % (name, n, "" if seqs is None else "（集合可比）"))
    if hits:
        bad.append("结构腿：%d 处在 fu_status 之外又写了 `状态:(` 捕获正则 → %s"
                   % (len(hits), ", ".join(hits[:6])))
    head = ("FU-CONSISTENCY:OK v%s faces=%d pending=%d structural=OK room=%s"
            % (VERSION, len(out) - 1, len(ref), os.path.basename(room)) if not bad else
            "FU-CONSISTENCY:FAIL v%s faces=%d 基准=%d 分叉=%d" % (VERSION, len(out) - 1, len(ref), len(bad)))
    body = "\n".join(lines + [("  🔴 " + b) for b in bad])
    return (0 if not bad else 1), head + "\n" + body


def main():
    argv = sys.argv[1:]
    room = None
    if "--room" in argv:
        room = argv[argv.index("--room") + 1]
    rc, text = check(room)
    print(text)
    return rc


if __name__ == "__main__":
    # 台账隔离：本件跑的是真入口，seal.followup 会追加留痕——指到临时文件，⛔污染筛查日计数
    os.environ["TRIWICH_FOLLOWUP_LEDGER"] = os.path.join(tempfile.mkdtemp(prefix="fu_csx_"),
                                                          "followup_ledger.log")
    sys.exit(main())
