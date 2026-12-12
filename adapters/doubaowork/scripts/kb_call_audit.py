#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kb_call_audit.py v1.3 — 知识联邦"有没有真的查"的机械抽检

v1.3（2026-12-02 长期记忆链路批1·皮叔令"并入第 3 步做"）：新增周期卡真实命中计数
  （period_card_hits/period_queries）入状态件，并 append 到 logs/period_card_hits.jsonl。
  缘起=任务卡 §八「30 天内真实命中计数留痕（扩卡与否以此为准）」把裁决挂在计数上，
  而计数无生产者 ⇒ 30 天后拿空表当"没人用"读数（=把仪器故障读成需求不存在）。
  本件已日频在排（com.buluotuo.kb-call-audit），加计数=零新脚本零新排期。
  判据：`tail -30 logs/period_card_hits.jsonl` 有非零日 ⇒ 扩卡闸可用；恒 0 ⇒ 先查词面通道
  （schema §二 tags 必填）再查意愿。

立此脚本的第一性原理：
  豆包办公端无 UserPromptSubmit 钩子、无会话转录，平台内不落 transcript，
  所以 audit_search_kb 类守卫在本端物理上无从执行（接入率 2/13 的根因）。
  唯一可机械化的替代，是把"查过"变成磁盘物证再抽检：
    ① kbask 每次调用自动追加 .kb_call_log.jsonl（AI 碰不到、不需要自觉）
    ② 本脚本每日比对"当日系统日志条目数"与"当日检索次数"
    ③ 条目≥阈值而检索=0 → 报警（这是可被机器证明的欠账，不是印象）

判定规则：
  ALARM-1 引擎不可达（kbask --probe 非 0）：路径类病根复发
  ALARM-2 当日系统日志条目 ≥ 3 且当日成功检索 = 0：做了多件事一次没查
  OK      其余（含"当日确实无事可记"的低负载日）

用法：
  python3 kb_call_audit.py            # 审今天
  python3 kb_call_audit.py --day 2026-11-28
  python3 kb_call_audit.py --quiet    # 只写状态文件，不打印

退出码：0=健康 / 1=报警 / 2=脚本自身异常
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import json
import os
import re
import subprocess
import sys
import datetime

ROOT = os.environ.get("BULUOTU_MC") or os.path.expanduser("[记忆共享中心]")  # 可移植：端装机置 BULUOTU_MC
ENGINE = next((p for p in (os.path.join(ROOT, "脚本中心", "知识联邦引擎"),
                          os.path.join(ROOT, "知识联邦引擎")) if os.path.isdir(p)),
             os.path.join(ROOT, "脚本中心", "知识联邦引擎"))  # 端用户机引擎落 <MC>/知识联邦引擎
LOG = os.path.join(ENGINE, ".kb_call_log.jsonl")
KBASK = os.path.join(ROOT, "脚本中心", "kbask")
STATE_DIR = os.path.join(ROOT, "自定义层", "待完成工作", "路由家族", ".patrol")
STATE = os.path.join(STATE_DIR, "kb_call_audit_state.json")
QUEUE_DIR = os.path.join(ROOT, "自定义层", "待完成工作")
SYSLOG_DIR = os.path.join(ROOT, "工作日志", "系统日志")
TRAIL = os.path.join(ENGINE, "logs", "kb_query_trail.jsonl")
PERIOD_LEDGER = os.path.join(ENGINE, "logs", "period_card_hits.jsonl")
PERIOD_SRC = "周期索引卡"
ENTRY_THRESHOLD = 3


def today_str():
    d = None
    for i, a in enumerate(sys.argv):
        if a == "--day" and i + 1 < len(sys.argv):
            d = sys.argv[i + 1]
    return d or datetime.datetime.now().strftime("%Y-%m-%d")


def read_calls(day):
    calls = []
    if not os.path.isfile(LOG):
        return calls
    with open(LOG, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if rec.get("day") == day:
                calls.append(rec)
    return calls


def count_entries(day):
    p = os.path.join(SYSLOG_DIR, "系统日志_%s.md" % day)
    if not os.path.isfile(p):
        return 0
    n = 0
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            if re.match(r"^### ", line):
                n += 1
    return n


def period_hits(day):
    """周期索引卡真实命中计数（2026-12-02 长期记忆链路·§八扩卡闸的数据腿）。

    数的是"这次查询真发生过且周期卡真进了 Top-K"，⛔数注入侧。数据源＝引擎出口
    单点留痕 kb_query_trail.jsonl（v0.3.14 起 CLI/serve/fallback 共写，端无关）。
    读数纪律：0 命中先疑仪器（词面通道是否覆盖）再疑意愿——把"测不到"当"没人用"
    是这台引擎 2026-12-02 实测过的病（#P2611 无 tags 时内容查询双路径零命中）。
    """
    hits = queries = 0
    if not os.path.isfile(TRAIL):
        return 0, 0
    with open(TRAIL, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if not str(rec.get("ts", "")).startswith(day):
                continue
            queries += 1
            hits += sum(1 for h in (rec.get("hits") or []) if h.get("src") == PERIOD_SRC)
    return hits, queries


def probe():
    if not os.path.isfile(KBASK):
        return 3, "kbask 入口文件不存在：%s" % KBASK
    try:
        r = subprocess.run(["/bin/bash", KBASK, "--probe"],
                           capture_output=True, text=True, timeout=120)
        return r.returncode, (r.stdout or r.stderr).strip().splitlines()[-1:] and \
            (r.stdout or r.stderr).strip()
    except Exception as e:
        return 9, "探针异常：%s" % e


def main():
    quiet = "--quiet" in sys.argv
    day = today_str()
    reasons = []

    rc_probe, probe_out = probe()
    if rc_probe != 0:
        reasons.append("ALARM-1 引擎不可达：%s" % probe_out.replace("\n", " "))

    calls = read_calls(day)
    ok_calls = [c for c in calls if c.get("status") == "ok"]
    entries = count_entries(day)
    p_hits, p_queries = period_hits(day)

    if len(ok_calls) == 0 and entries >= ENTRY_THRESHOLD:
        reasons.append("ALARM-2 当日 %d 条日志却 0 次检索（阈值 %d）"
                       % (entries, ENTRY_THRESHOLD))

    status = "ALARM" if reasons else "OK"
    rec = {
        "last_run": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "day": day,
        "status": status,
        "entries": entries,
        "kb_calls_ok": len(ok_calls),
        "kb_calls_total": len(calls),
        "period_card_hits": p_hits,
        "period_queries": p_queries,
        "probe_rc": rc_probe,
        "reasons": reasons,
    }
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
    except Exception as e:
        print("状态写入失败：%s" % e, file=sys.stderr)

    # 周期卡命中台账（append-only·30 天扩卡闸的数据源·消费端 `tail -30` 或按 day 求和）
    try:
        os.makedirs(os.path.dirname(PERIOD_LEDGER), exist_ok=True)
        with open(PERIOD_LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": rec["last_run"], "day": day,
                                "period_card_hits": p_hits,
                                "period_queries": p_queries}, ensure_ascii=False) + "\n")
    except Exception as e:
        print("周期卡台账写入失败：%s" % e, file=sys.stderr)

    if status == "ALARM":
        try:
            os.makedirs(QUEUE_DIR, exist_ok=True)
            qp = os.path.join(QUEUE_DIR, "知识检索欠账_%s.md" % day)
            with open(qp, "w", encoding="utf-8") as f:
                f.write("# 知识检索欠账 %s\n\n" % day)
                for x in reasons:
                    f.write("- %s\n" % x)
                f.write("\n处置：①跑 `bash %s \"任务描述\"` 补检索 ②核清是机制断还是当日确实无检索类任务\n" % KBASK)
        except Exception:
            pass

    if not quiet:
        print("KB_CALL_AUDIT %s | day=%s entries=%d calls=%d probe_rc=%d"
              % (status, day, entries, len(ok_calls), rc_probe))
        for x in reasons:
            print("  ⚠️ %s" % x)
        if status == "OK":
            print("  ✅ 无欠账证据")
        print("  📊 周期卡命中 %d（当日检索 %d 次）｜台账 %s" % (p_hits, p_queries, PERIOD_LEDGER))
    return 0 if status == "OK" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print("kb_call_audit 自身异常：%s" % e, file=sys.stderr)
        sys.exit(2)
