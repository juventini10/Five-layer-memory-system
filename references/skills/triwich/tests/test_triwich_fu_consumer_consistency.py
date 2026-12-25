#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tests/test_triwich_fu_consumer_consistency.py — 消费面读数一致性闸夹具（v1.0.0·triwich v1.6.8）

测的是生产入口本身：`scripts/fu_consumer_consistency.py` 被 run.sh 以子进程调用，本夹具同样
子进程调用它（⛔在测试里另写一套判据当尺——那正是本刀要根治的病）。

夹具卡型取自 2026-12-25 实盘四张真卡（⛔用理想化状态串）：
  · FU-126 型 `状态:已落地·待回访验证`   —— 被 `[^·]+` 截断尺读成「已落地」而隐身 79 天
  · FU-256 型 `状态:待回访（…原批量作废误杀）` —— 被「作废」子串尺误判离场
  · FU-123 型 `状态:已闭环 ｜ 关联:FU-122`   —— 既非在队也非已回访（旧「有效−已回访」倒推会把它算进待回访）
  · `状态:作废（原待回访·批量裁决）`       —— 出队注记里带「待回访」三字，⛔让它复活成假红
  · `状态:已回访(YYYY-MM-DD) · 发起方式:mechanism` —— resolve 出厂写法

变异体（每条必须让闸变红）：把某个消费面退回它 2026-12-24 以前的真实旧尺。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
GATE = os.path.join(SKILL, "scripts", "fu_consumer_consistency.py")
CARD = """
## FU-{seq} · 状态:{status}
- 任务：夹具卡 {seq}
- 深度：L2
- 预测：夹具预测
- 到期日：{deadline}
- 到期默认：no-op：维持现状
- 判假方式：夹具判假
- 回访窗口：2周
- 登记：{reg} · 发起方式:mechanism
- 实际：（待回访）
- 偏差类型：（待回访）
- 归因：（待回访）
- 修正动作：（待回访）
"""


def build_room(root=None):
    """隔离树：整份 scripts/ + references/ 副本，改一处即跑真入口（⛔碰真档）。
    root=被测树根——变异体传一个「原件已还原」的干净根，防上一轮变异经 .qoder/skills/triwich
    软链泄漏到真档（2026-12-25 实跑撞到的隔离缺陷）。"""
    root = root or SKILL
    d = tempfile.mkdtemp(prefix="fu_csx_case_")
    shutil.copytree(os.path.join(root, "scripts"), os.path.join(d, "scripts"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.log"))
    os.makedirs(os.path.join(d, "references"), exist_ok=True)
    today = datetime.now()
    rows = [(900, "状态:待回访"), (901, "状态:已落地·待回访验证"),
            (902, "状态:待回访（%s 抽验复活·原批量作废误杀）" % today.strftime("%Y-%m-%d")),
            (903, "状态:作废（2026-12-24 批量裁决·超期未裁桶[2026-10]处置）"),
            (904, "状态:已闭环 ｜ 关联:FU-903"),
            (905, "状态:已回访(%s) · 发起方式:mechanism" % (today - timedelta(days=1)).strftime("%Y-%m-%d"))]
    text = "# 夹具台账\n"
    for seq, st in rows:
        text += CARD.format(seq=seq, status=st, deadline=(today - timedelta(days=1)).strftime("%Y-%m-%d"),
                            reg=(today - timedelta(days=2)).strftime("%Y-%m-%d 09:00:00"))
    room = os.path.join(d, "references", "decision-room.md")
    open(room, "w", encoding="utf-8").write(text)
    return d, room


def run_gate(d, room):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
               TRIWICH_DECISION_ROOM=room,
               TRIWICH_FOLLOWUP_LEDGER=os.path.join(d, "ledger_isolated.log"))
    p = subprocess.run([sys.executable, os.path.join(d, "scripts", "fu_consumer_consistency.py"),
                        "--room", room], capture_output=True, text=True, env=env, timeout=120)
    return p.returncode, (p.stdout + p.stderr)


def cases():
    d, room = build_room()
    res = []
    try:
        rc, out = run_gate(d, room)
        res.append(("C1 六型卡混合台账：四面读数一致→闸绿", rc == 0 and "FU-CONSISTENCY:OK" in out, out[:220]))
        res.append(("C2 基准集合含 900/901/902 且不含 903/904/905",
                    "pending=3" in out, out.splitlines()[0] if out else ""))
        # C3 台账隔离：闸本身不得把「跑过一次对账」写成「今天筛过一轮」
        real = os.path.join(SKILL, "scripts", "followup_ledger.log")
        before = open(real, encoding="utf-8").read() if os.path.isfile(real) else ""
        run_gate(d, room)
        after = open(real, encoding="utf-8").read() if os.path.isfile(real) else ""
        res.append(("C3 闸跑完不向真 followup_ledger.log 追加留痕（隔离面≠生产面）", before == after,
                    "真台账字节数 %d→%d" % (len(before), len(after))))
        # C4 不可达 ≠ 0 条
        rc2, out2 = run_gate(d, os.path.join(d, "references", "查无此档.md"))
        res.append(("C4 decision-room 不可达时判 rc=2 点名，⛔回落成「0 条一致」",
                    rc2 == 2 and "不可达" in out2, out2[:120]))
        # C5 结构腿真能看见第二把尺（在隔离副本里造一次，⛔碰真档）
        m3 = os.path.join(d, "scripts", "triwich_m3_count.py")
        src = open(m3, encoding="utf-8").read()
        # 真实历史形态 = 该文件曾在自己体内定义 `状态:([^·\n]+)`（现被 import 取代）→ 把它加回去遮蔽真源
        open(m3, "w", encoding="utf-8").write(
            src.replace("M3_THRESHOLD = 20\n",
                        "M3_THRESHOLD = 20\n"
                        "FU_HEAD_RX = re.compile(r\"^## FU-(\\d+)\\s*·\\s*状态:([^·\\n]+)\", re.MULTILINE)\n", 1))
        rc3, out3 = run_gate(d, room)
        res.append(("C5 消费面自造截断尺→结构腿点名到文件行", rc3 == 1 and "结构腿" in out3
                    and "triwich_m3_count.py" in out3, out3[-260:]))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return res


MUTANTS = [
    # (说明, 目标文件, 原样行, 变异行=该面 2026-12-24 以前的真实旧尺)
    ("筛查腿回到整段相等判定（FU-126/FU-256 那种隐身复活）", "triwich_seal.py",
     '                       "pending": is_pending(m.group(2)),\n',
     '                       "pending": m.group(2) == "待回访",\n'),
    ("计数腿回到「作废」子串判据（把复活注记里的历史词当离场）", "triwich_m3_count.py",
     '    pending = [s for _, s in fuses if is_pending(s)]\n',
     '    pending = [s for _, s in fuses if "待回访" in s and "作废" not in s]\n'),
    ("建议生成腿自带中点截断尺（结构腿＋集合腿双抓）", "triwich_improve_gen.py",
     '        head_match = FU_HEAD_RX.search(m.group(0))\n',
     '        head_match = re.search(r"^## FU-(\\d+)\\s*·\\s*状态:([^·\\n]+)", m.group(0), re.M)\n'),
    ("指标腿回到作废子串判定（有效登记少 1、作废多 1 的那次误伤）", "triwich_metrics.py",
     '            "void": is_void(status),\n',
     '            "void": "作废" in status,\n'),
]


def mutation():
    all_ok = True
    for label, fname, old, new in MUTANTS:
        # 每轮从「确认无变异的干净根」起建：先备一份 pristine，改坏的是副本，⛔改真档
        pristine = tempfile.mkdtemp(prefix="fu_csx_pristine_")
        shutil.copytree(SKILL, os.path.join(pristine, "skill"), symlinks=False,
                        ignore=shutil.ignore_patterns("__pycache__", "*.log", ".git"))
        clean = os.path.join(pristine, "skill")
        d, room = build_room(clean)
        target = os.path.join(d, "scripts", fname)
        src = open(target, encoding="utf-8").read()
        mutated = src.replace(old, new, 1)
        if mutated == src:
            print("  ❌ 变异未生效（%s）——原样行未命中，夹具证据不成立" % label)
            all_ok = False
            shutil.rmtree(d, ignore_errors=True)
            continue
        open(target, "w", encoding="utf-8").write(mutated)
        rc, out = run_gate(d, room)
        red = rc != 0
        all_ok = all_ok and red
        print("  %s 变异体：%s ⇒ %s" % ("✅" if red else "❌", label,
              "闸变红（可证伪）" if red else "闸仍绿＝该判据无夹具证据"))
        if not red:
            print("     读数：" + out.replace("\n", " ⏎ ")[:200])
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(pristine, ignore_errors=True)
    return 0 if all_ok else 1


def main():
    print("── 消费面读数一致性闸夹具 v1.0.0（triwich v1.6.8）")
    ok = tot = 0
    for name, good, detail in cases():
        tot += 1
        ok += 1 if good else 0
        print("  %s %s%s" % ("✅" if good else "❌", name, "" if good else "  ← " + str(detail)))
    print("夹具: %d/%d 通过" % (ok, tot))
    print("── 变异体（每条短路一面判据，闸必须变红）")
    mrc = mutation()
    # 收口自检：变异全部只活在副本里——真档跑同一把闸必须仍绿
    live = subprocess.run([sys.executable, GATE], capture_output=True, text=True,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), timeout=120)
    live_ok = live.returncode == 0 and "FU-CONSISTENCY:OK" in live.stdout
    print("  %s C6 变异跑完真档闸仍绿（证明改动只落在副本，⛔泄漏进 .qoder 软链面）"
          % ("✅" if live_ok else "❌"))
    if not live_ok:
        print("     " + (live.stdout + live.stderr).replace("\n", " ⏎ ")[:260])
    # 末行措辞受 run.sh 判绿正则约束：必须含「N/N 通过」，⛔只写"全绿/自证"字样（会被读成无成功措辞=假红）
    print("%s 一致性闸自证: 夹具 %d/%d 通过 ＋ 变异体 %s"
          % ("✅" if (ok == tot and mrc == 0) else "❌", ok, tot,
             "4/4 全红" if mrc == 0 else "有漏网"))
    return 0 if (ok == tot and mrc == 0 and live_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
