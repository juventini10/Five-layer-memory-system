#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_triwich_followup_buckets.py v1.2.0 —— triwich_seal v1.6.5「超期显形分桶」+ v1.6.6「滞留连击升红」+ v1.6.7「状态注解不吞卡」夹具

治什么：出队侧唯一信号自己变成噪音——183 条待回访逐条铺开＝单轮 32.8KB（2026-12-24 实测），
48 天 0 销账。v1.6.5 起超期项 >OVERDUE_DETAIL_MAX 条时改出「批量裁决桶」。
本夹具锁四件事（缺一不可，否则等于把显形换成隐身）：
  B1 阈值以上出桶，且桶内序号并集 = 超期项全集（⛔折叠不得丢件）
  B2 阈值以下仍逐条（⛔不拿新格式吃掉小队列的可读性）
  B3 --full 回到 v1.6.4 全量形态（信息只换形态不删）
  B4 留痕 seqs 口径一字不变（mechanism 物理锚的覆盖面⛔随呈现层缩水）
  B5 消费者前缀「N 条待回访」仍在首段
  B6 同端两写法（`Qoder CN`/`qodercn`）归并到同一桶键
  B7 未到期/黑洞卡仍逐条显形（分桶只作用于超期项）
  S1-S8（v1.1.0 新增）滞留连击的假阳性/假阴性两侧：首轮不红、连 3 个筛查日必红、处置过即断击、
     同日多行只算一天、无活动日不断击、未到期不追、逐条档同显、留痕 seqs 口径不被新信号改动
  S9（v1.2.0 新增）状态行带注解的卡不得从筛查里消失——`待回访（抽验复活）`/`已落地·待回访验证` 入队，
     `作废（原待回访…）`/`已回访(…)` 不入队（整段相等判定曾把 FU-126 吞了 79 天）

用法：env -u PYTHONHOME -u PYTHONPATH python3 test_triwich_followup_buckets.py
退出码：0=全绿 1=有红
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SEAL = os.path.join(HERE, "..", "scripts", "triwich_seal.py")

CARD = """## FU-{seq} · 状态:待回访
- 任务：{task}
- 深度：L1
- 预测：X
- 到期日：{deadline}
- 到期默认：no-op：夹具不动作
- 判假方式：夹具内不判定
- 登记：2026-01-01 00:00:00 · 发起方式:机制封口自动登记 · 会话:{end}:aaa
- 实际：（待回访）
- 偏差类型：（待回访）
- 归因：（待回访）
- 修正动作：（待回访）
"""


def load_seal(room, ledger):
    spec = importlib.util.spec_from_file_location("ts_bucket_fixture", SEAL)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.DECISION_ROOM_PATH = room
    m.FOLLOWUP_LEDGER = ledger
    return m


def days_ago(n):
    return (datetime.now() - timedelta(days=n)).strftime("%Y-%m-%d")


def card(seq, deadline, end, task=None):
    return CARD.format(seq=seq, deadline=deadline, end=end, task=task or "夹具卡 %s" % seq)


def run_cases(tag):
    results = []
    tmp = tempfile.mkdtemp(prefix="ts_bkt_")
    try:
        room, ledger = os.path.join(tmp, "room.md"), os.path.join(tmp, "ledger.log")
        m = load_seal(room, ledger)
        cap = m.OVERDUE_DETAIL_MAX

        # ── B1 阈值以上出桶 + 无损折叠 ──
        od = cap + 3                      # 超期件数 = 阈值+3（跨月分布）
        overdue_seqs = list(range(1, od + 1))
                # 同端两写法混排（实测 `Qoder CN` 41 / `qodercn` 30 同端）⇒ B6 断言的是归并，不是各算各的
        blocks = [card(s, days_ago(120 + (s % 40)),
                   "Qoder CN" if s % 2 else "qodercn") for s in overdue_seqs]
        open(room, "w", encoding="utf-8").write("# 夹具台账\n" + "".join(blocks))
        code, out = m.followup_list()
        listed = set(re.findall(r"^FU-(\d+)「", out, re.M)) | set(
            x.split("「")[0] for x in out.split(" · ") if x.startswith("FU-"))
        has_bucket = "批量裁决桶" in out
        # 桶里的序号：从「桶[...] n 条: 1-3,5」段解出
        bseqs = set()
        for seg in out.split(" · "):
            mm = re.match(r"^\s*桶\[[^\]]+\] \d+ 条: (.+)$", seg)
            if mm:
                for tok in mm.group(1).split("｜")[0].split(","):
                    if "-" in tok:
                        a, b = tok.split("-")
                        bseqs |= {str(x) for x in range(int(a), int(b) + 1)}
                    elif tok.strip():
                        bseqs.add(tok.strip())
        results.append(("%s B1 超期>%d → 出桶行" % (tag, cap), code == 0 and has_bucket, out[:120]))
        results.append(("%s B1 超期项不再逐条（桶不是叠加而非替换）" % tag,
                        not (set(map(str, overdue_seqs)) & listed), "逐条命中=%s" % sorted(listed)[:8]))
        results.append(("%s B1 桶内序号并集=超期全集（折叠不丢件）" % tag,
                        bseqs == set(map(str, overdue_seqs)), "桶=%d 应=%d" % (len(bseqs), len(overdue_seqs))))

        # ── B4 留痕口径不变（mechanism 锚覆盖面⛔随呈现层缩水）──
        rows = [json.loads(l) for l in open(ledger, encoding="utf-8") if l.strip()]
        results.append(("%s B4 留痕 seqs 仍含全部待回访序号" % tag,
                        set(rows[-1]["seqs"]) == set(map(str, overdue_seqs)) and rows[-1]["count"] == od,
                        "留痕=%d 卡=%d" % (len(rows[-1]["seqs"]), od)))

        # ── B5 消费者前缀 ──
        first = out.split(" · ")[0]
        results.append(("%s B5 首段仍是「N 条待回访」" % tag,
                        first == "%d 条待回访" % od, first[:60]))

        # ── B6 同端两写法归并 ──
        seg_end = [s for s in out.split(" · ") if s.startswith("按端:")]
        one_line = bool(seg_end) and seg_end[0].count("qodercn×") == 1
        want = "qodercn×%d" % od
        results.append(("%s B6 `Qoder CN`/`qodercn` 归为同一桶键（不拆两项）" % tag,
                        one_line and want in seg_end[0], (seg_end[0] if seg_end else "无按端行")[:110]))

        # ── B3 --full 回到全量逐条 ──
        _c, full_out = m.followup_list(full=True)
        per_card = [x for x in full_out.split(" · ") if re.match(r"^FU-\d+「", x)]
        results.append(("%s B3 --full 无桶行且逐条数=待回访数（信息只换形态）" % tag,
                        "批量裁决桶" not in full_out and len(per_card) == od,
                        "逐条=%d 应=%d 桶行=%s" % (len(per_card), od, "批量裁决桶" in full_out)))
        results.append(("%s B3 --full 每条仍带 🔴超期未裁 标" % tag,
                        full_out.count("🔴超期未裁(到期") == od, "标数=%d" % full_out.count("🔴超期未裁(到期")))
        # B8 改造的唯一目的＝显形量不再随「任务文本 × 条数」膨胀：
        #     把任务文本加长 6 倍，桶形态字节数须基本不动，全量形态须跟着涨（证明省的是逐条正文）
        long_room = os.path.join(tmp, "room_long.md")
        long_ledger = os.path.join(tmp, "ledger_long.log")
        lm = load_seal(long_room, long_ledger)
        pad = "这是一段被刻意加长的任务描述用于测膨胀" * 6
        open(long_room, "w", encoding="utf-8").write("# 夹具台账\n" + "".join(
            card(s, days_ago(120 + (s % 40)), "Qoder CN", task=pad + str(s)) for s in overdue_seqs))
        _c, l_out = lm.followup_list()
        _c, l_full = lm.followup_list(full=True)
        ob, lb = len(out.encode("utf-8")), len(l_out.encode("utf-8"))
        of, lf = len(full_out.encode("utf-8")), len(l_full.encode("utf-8"))
        results.append(("%s B8 桶形态不随任务文本膨胀（全量形态会）" % tag,
                        ob < of and abs(lb - ob) <= lb // 4 + 40 and lf > of * 2,
                        "桶 %d→%dB 全量 %d→%dB" % (ob, lb, of, lf)))

        # ── B2 阈值以下仍逐条 ──
        open(ledger, "w").close()
        small = [card(100 + i, days_ago(70), "workbuddy")
                 for i in range(cap)]
        open(room, "w", encoding="utf-8").write("# 夹具台账\n" + "".join(small))
        _c, out2 = m.followup_list()
        results.append(("%s B2 超期≤%d → 仍逐条且无桶行" % (tag, cap),
                        "批量裁决桶" not in out2 and out2.count("🔴超期未裁(到期") == cap, out2[:120]))

        # ── B7 未到期/黑洞卡仍逐条（分桶只作用于超期项）──
        open(ledger, "w").close()
        mix = [card(s, days_ago(120), "qodercn") for s in range(200, 200 + cap + 2)]
        mix.append(card(300, "2099-01-01", "qoderdesktop"))
        mix.append(card(301, days_ago(5), "qoderdesktop"))
        open(room, "w", encoding="utf-8").write("# 夹具台账\n" + "".join(mix))
        _c, out3 = m.followup_list()
        seg300 = [x for x in out3.split(" · ") if x.startswith("FU-300「")]
        results.append(("%s B7 未到期卡仍逐条显形（桶只吃超期）" % tag,
                        bool(seg300) and "🔴超期未裁" not in seg300[0], str(seg300)[:110]))
        # 无到期日卡 → 落「无到期默认/逐条」通道，不得被超期桶吞掉
        open(ledger, "w").close()
        open(room, "w", encoding="utf-8").write(
            "".join(card(s, days_ago(150), "qodercn") for s in range(400, 400 + cap + 2))
            + card(500, "（未填·⚠️到期不显形，只能靠人记得）", "qodercn"))
        _c, out4 = m.followup_list()
        seg500 = [x for x in out4.split(" · ") if x.startswith("FU-500「")]
        results.append(("%s B7 无到期日卡不被桶吞掉（仍逐条）" % tag, bool(seg500), str(seg500)[:110]))

        # ══ S 系（v1.6.6 滞留连击）══
        def seed(path, spec):
            """spec=[(几天前, [在场序号]), …] → 造历史留痕行（真 ledger 同构 {ts,count,seqs}）。"""
            with open(path, "w", encoding="utf-8") as fh:
                for off, seqs in spec:
                    ts = (datetime.now() - timedelta(days=off)).strftime("%Y-%m-%dT%H:%M:%S")
                    fh.write(json.dumps({"ts": ts, "count": len(seqs),
                                         "seqs": [str(s) for s in seqs]}, ensure_ascii=False) + "\n")

        def token(text):
            seg = [x for x in text.split(" · ") if x.startswith("FOLLOWUP-STALL:")]
            return seg[0] if seg else ""

        big = list(range(1, od + 1))
        room_s, led_s = os.path.join(tmp, "room_s.md"), os.path.join(tmp, "ledger_s.log")
        ms = load_seal(room_s, led_s)
        open(room_s, "w", encoding="utf-8").write("# 夹具台账\n" + "".join(
            card(s, days_ago(120 + (s % 40)), "qodercn") for s in big))

        # S1 首轮显形（无任何留痕）⇒ 滞留=1，⛔一上线就把全部超期打成红（假阳性=狼来了）
        open(led_s, "w").close()
        _c, out5 = ms.followup_list()
        results.append(("%s S1 无历史留痕 → STALL:OK max_days=1（⛔首轮即红）" % tag,
                        token(out5).startswith("FOLLOWUP-STALL:OK max_days=1")
                        and "🔴滞留升级" not in out5, token(out5)[:80]))

        # S2 连续 2 个历史日 + 本轮 = 3 个筛查日零处置 ⇒ 必红，且桶行带最久滞留
        seed(led_s, [(2, big), (1, big)])
        _c, out6 = ms.followup_list()
        bucket_lines = [x for x in out6.split(" · ") if x.startswith("桶[")]
        results.append(("%s S2 连续 3 个筛查日在场 → STALL:RED + 🔴滞留升级行" % tag,
                        token(out6).startswith("FOLLOWUP-STALL:RED max_days=3")
                        and "🔴滞留升级" in out6 and "三态出口" in out6, token(out6)[:90]))
        results.append(("%s S2 桶行带「｜最久滞留 3d」（裁决有先后依据）" % tag,
                        bool(bucket_lines) and all("最久滞留 3d" in b for b in bucket_lines),
                        str(bucket_lines[:1])[:110]))

        # S3 中间断过（某历史日跑了但卡不在场＝当时已被处置）⇒ 连击断，不延续红
        seed(led_s, [(2, big), (1, [s for s in big if s != 1])])
        _c, out7 = ms.followup_list()
        seg1 = [x for x in out7.split(" · ") if x.startswith("FU-1「")]
        results.append(("%s S3 断过一天的卡连击归 1（无⏳标）·其余仍 3 → 桶级不假降" % tag,
                        "⏳滞留" not in "".join(seg1)
                        and token(out7).startswith("FOLLOWUP-STALL:RED max_days=3"),
                        (str(seg1)[:60] + " | " + token(out7))[:110]))

        # S4 同日多行（dry-run+实跑各一行）⇒ 一天只算一次处置机会，⛔把连击吹起来
        seed(led_s, [(0, big), (0, big), (0, big)])
        _c, out8 = ms.followup_list()
        results.append(("%s S4 同日 3 行仍算 1 天（不膨胀）" % tag,
                        token(out8).startswith("FOLLOWUP-STALL:OK max_days=1"), token(out8)[:80]))

        # S5 无活动日不断击（周末没跑轮≠错过处置）
        seed(led_s, [(9, big), (1, big)])
        _c, out9 = ms.followup_list()
        results.append(("%s S5 中间无留痕的日期跳过（9d 前+昨天+本轮=3 → 红）" % tag,
                        token(out9).startswith("FOLLOWUP-STALL:RED max_days=3"), token(out9)[:80]))

        # S6 未到期卡不参与滞留（桶只吃超期，滞留也只追超期）
        open(led_s, "w").close()
        room_t, led_t = os.path.join(tmp, "room_t.md"), os.path.join(tmp, "ledger_t.log")
        mt = load_seal(room_t, led_t)
        open(room_t, "w", encoding="utf-8").write(card(900, "2099-01-01", "qodercn"))
        seed(led_t, [(5, [900]), (4, [900]), (3, [900])])
        _c, out10 = mt.followup_list()
        results.append(("%s S6 未到期卡即使长期在场也不判滞留（滞留只追超期）" % tag,
                        "⏳滞留" not in out10 and token(out10).startswith("FOLLOWUP-STALL:OK max_days=0"),
                        out10[:100]))

        # S7 小队列（≤阈值逐条档）同样带机器段——⛔让滞留红只在桶档显形（小积压继续静默腐烂）
        open(led_s, "w").close()
        room_sm, led_sm = os.path.join(tmp, "room_sm.md"), os.path.join(tmp, "ledger_sm.log")
        msm = load_seal(room_sm, led_sm)
        small2 = [100 + i for i in range(cap)]
        open(room_sm, "w", encoding="utf-8").write("# 夹具台账\n" + "".join(
            card(s, days_ago(70), "workbuddy") for s in small2))
        seed(led_sm, [(2, small2), (1, small2)])
        _c, out11 = msm.followup_list()
        results.append(("%s S7 逐条档（超期≤%d）仍出 STALL:RED + 🔴滞留升级 + ⏳滞留标" % (tag, cap),
                        token(out11).startswith("FOLLOWUP-STALL:RED max_days=3")
                        and "🔴滞留升级" in out11 and out11.count("⏳滞留3d") == cap,
                        (token(out11) + " | 升级行=%s" % ("🔴滞留升级" in out11))[:110]))

        # S8 加滞留显形后留痕 seqs 口径仍不变（⛔新信号顺手改锚）
        rows8 = [json.loads(l) for l in open(led_sm, encoding="utf-8") if l.strip()]
        results.append(("%s S8 滞留改造未动留痕口径（末行仍=全部待回访）" % tag,
                        set(rows8[-1]["seqs"]) == set(map(str, small2)) and rows8[-1]["count"] == cap,
                        "末行=%s" % rows8[-1]["seqs"]))

        # S9 状态行带注解的卡不得从筛查里消失（v1.6.7·实证 FU-126/FU-256 被整段相等吞掉）
        room_an, led_an = os.path.join(tmp, "room_an.md"), os.path.join(tmp, "ledger_an.log")
        man = load_seal(room_an, led_an)
        open(led_an, "w").close()
        revived = card(910, days_ago(3), "qoderdesktop").replace(
            "状态:待回访", "状态:待回访（2026-12-24 抽验复活·原批量作废误杀）", 1)
        landed = card(911, days_ago(3), "qodercn").replace(
            "状态:待回访", "状态:已落地·待回访验证", 1)
        voided = card(912, days_ago(3), "hermes").replace(
            "状态:待回访", "状态:作废（原待回访·2026-12-24 批量裁决）", 1)
        done = card(913, days_ago(3), "workbuddy").replace(
            "状态:待回访", "状态:已回访(2026-10-06)", 1)
        open(room_an, "w", encoding="utf-8").write("# 夹具台账\n" + revived + landed + voided + done)
        _c, out12 = man.followup_list()
        results.append(("%s S9 注解态仍入队·作废/已回访注解不入队（含待回访字样≠待回访）" % tag,
                        out12.startswith("2 条待回访") and "FU-910" in out12 and "FU-911" in out12
                        and "FU-912" not in out12 and "FU-913" not in out12,
                        out12[:110]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ok = 0
    for name, good, detail in results:
        print("  %s %s%s" % ("✅" if good else "❌", name, "" if good else "  ← " + str(detail)))
        ok += 1 if good else 0
    print("%s 结果: %d/%d 通过 %s" % (tag, ok, len(results), "✅" if ok == len(results) else "❌"))
    return ok, len(results)


MUTANTS = [
    # (说明, 原样行, 变异行) —— 出厂动作：每条判据各造一个变异体，短路后对应夹具必须变红
    ("状态回到整段相等判定（带注解的待回访卡再次被静默吞掉=FU-126/FU-256 那种消失复活）"
     "（v1.6.8 后判据住在 fu_status，本变异钉的是筛查腿有没有把判据交回本地）",
     '                       "pending": is_pending(m.group(2)),\n',
     '                       "pending": m.group(2) == "待回访",\n'),
    ("分桶短路（超期仍逐条铺开=旧噪音形态复活）",
     '    if full or len(overdue) <= OVERDUE_DETAIL_MAX:\n',
     '    if True:\n'),
    ("留痕随呈现缩水（只记逐条列出的序号→mechanism 锚被自己的显形改造削掉）",
     '    warn = _ledger_append([it["seq"] for it in items], len(items))\n',
     '    warn = _ledger_append([it["seq"] for it in items if not it["overdue"]], len(items))\n'),
    ("端名不归一（`Qoder CN`/`qodercn` 拆成两桶→按端派单漏一半）",
     '        it["end"] = _norm_end(m2.group(1).rsplit(":", 1)[0] if m2 else "")\n',
     '        it["end"] = (m2.group(1).rsplit(":", 1)[0] if m2 else "") or "未识别"\n'),
    ("滞留连击不累计（每张卡恒算 1 天→越拖越红永不触发）",
     '        it["stall"] = _stall_days(it["seq"], stall_rows, today)\n',
     '        it["stall"] = 1\n'),
    ("滞留阈值虚宽（3 个筛查日改成 30 个→现实里永远不会红）",
     'STALL_RED_DAYS = 3      #',
     'STALL_RED_DAYS = 30     #'),
    ("滞留升级行只在桶档显形（小队列继续静默腐烂）",
     '    if red:\n',
     '    if red and len(overdue) > OVERDUE_DETAIL_MAX:\n'),
    ("序号折叠丢件（桶只列前 5 个号）",
     '    ns = sorted({int(s) for s in seqs if str(s).isdigit()})\n',
     '    ns = sorted({int(s) for s in seqs if str(s).isdigit()})[:5]\n'),
]


def mutation():
    global SEAL
    src = open(SEAL, encoding="utf-8").read()
    all_ok = True
    for label, old, new in MUTANTS:
        mutated = src.replace(old, new, 1)
        if mutated == src:
            print("  ❌ 变异未生效（%s）——原样行未命中，夹具证据不成立" % label)
            all_ok = False
            continue
        tmp = tempfile.mkdtemp(prefix="ts_bkt_mut_")
        mpath = os.path.join(tmp, "triwich_seal_mut.py")
        open(mpath, "w", encoding="utf-8").write(mutated)
        # v1.6.8：seal 的状态判据住在同目录 fu_status.py——单独搬空壳=ModuleNotFoundError（实跑撞到）。
        # 变异体必须连依赖一起搬，测的才是「判据交回本地」这个短路点，⛔测到的是「文件没搬全」。
        shutil.copy2(os.path.join(os.path.dirname(SEAL), "fu_status.py"),
                     os.path.join(tmp, "fu_status.py"))
        real, SEAL = SEAL, mpath
        print("\n  ── 变异体：%s" % label)
        try:
            ok, tot = run_cases("变异体")
            red = ok < tot
            all_ok = all_ok and red
            print("  变异体短路点：%s ⇒ %s" % (label,
                  "❌ 该判据无夹具证据（短路仍全绿=恒真夹具）" if not red else "✅ 可证伪（出现红项）"))
        finally:
            SEAL = real
            shutil.rmtree(tmp, ignore_errors=True)
    return 0 if all_ok else 1


def main():
    print("=== triwich_seal v1.6.5 超期显形分桶 + v1.6.6 滞留连击 夹具 ===")
    if "--mutation" in sys.argv:
        return mutation()
    _ok, tot = run_cases("原样")
    print("提示：出厂动作=再跑 `--mutation` 证明本夹具可证伪（判据被短路时必须变红）")
    return 0 if _ok == tot else 1


if __name__ == "__main__":
    sys.exit(main())
