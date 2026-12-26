#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.3
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§四|board=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/03-进度看板.md
"""stop_hook_aggregator.py — Stop 单一聚合入口（Qoder CN 静默日志＋异常提醒；ZCode 并行分组＋出口中继）

职责：
1. 读取 stop_hooks_registry.json，统一执行全部 Stop provider。
2. 每个 provider 独立超时、独立记录，⛔ 一个失败不阻断其他 provider。
3. 绿色流水只写 append-only 台账，不上屏。
4. 严重异常立即上屏；同指纹警告按冷却期抑制，避免每轮重复。
5. 输出协议只有一个 JSON 对象或零输出，⛔ 多个 JSON 对象导致宿主解析失败。

本件不改变 provider 业务逻辑，只收敛调度、输出与可观测性。
v0.2：同步 provider 保持注册顺序，异步 provider 才并行；JSON 绿色告警不因 warn 空键误报。
v0.3（2026-12-26·ZCode·`--profile zcode`）：ZCode 的两条宿主特性决定了这个档位的形状——
  ① 同事件的钩子串行内联执行（19 条收尾钩子实测每轮 5.07 秒，约等于各条之和），并行只能做在入口里面：
     名册里带组名，同组保序（写账、读账有先后的守卫放一组），异组并行。
  ② 钩子 stdout 按严格 JSON 解析或走退出码（0 放行、2 拦截、其他非零报错），拦截理由只有 stderr 会回给模型；
     成员 exit 0 时的纯文本 stdout 不进对话。所以：任一成员 exit 2 ⇒ 本件归一 exit 2，在 stderr 中继首个违者
     （守卫编写规范 §2.5 出口中继律）；单个成员的 JSON 信封原样透传，多个带注入内容的才合并成一个；
     要报的事（critical 每次报、同指纹 warning 按冷却期）写进待报告队列，由下一轮提示的喂数件送达。
  名册 ZCODE_PROVIDERS 是单一事实源（一行一件，路径是 ~/ 开头的字面量）：三道守卫用正则读这一块反推
  「被承载」的脚本与关键参数，⛔不 import、⛔不硬编码。qodercn 档位的执行路径与 v0.2 逐字一致。
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 L3 既有声明 `# version: v0.2`；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v0.3"  # v0.3 登记于 2026-12-26（ZCode 档位）·v0.2 登记于 2026-12-06


import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta

VERSION = "v0.3"
DEFAULT_REGISTRY = os.path.expanduser("~/.qoder-cn/stop_hooks_registry.json")
DEFAULT_LEDGER = os.path.expanduser("~/.qoder-cn/stop_hook_ledger.jsonl")
DEFAULT_STATE = os.path.expanduser("~/.qoder-cn/stop_hook_state.json")
DEFAULT_TIMEOUT = 60
DEFAULT_TOTAL_TIMEOUT = 90
MAX_WORKERS = 8
WARN_COOLDOWN_MIN = 360

# ── v0.3 zcode 档位 ────────────────────────────────────────────────────────────────
ZCODE_LEDGER = os.path.expanduser("~/.zcode/stop_aggregator_ledger.jsonl")
ZCODE_STATE = os.path.expanduser("~/.zcode/stop_hook_state.json")
ZCODE_ALERTS = os.path.expanduser("~/.zcode/pending_alerts.jsonl")  # 待报告队列：下一轮提示由 ~/.zcode/hooks/pending_alert_feeder.py 读走
_SC = os.path.expanduser("[记忆共享中心]/脚本中心")
# 名册（单一事实源·一行一件）：(脚本路径, 参数表, 组名, 附加环境)
#   路径一律写成 ~/ 开头的字面量——zcode_config_guard、mount_liveness_guard、platform_adaptation_check
#   都是用正则读这一块来反推「被承载」（⛔不 import·⛔不硬编码），路径里出现表达式它们就读不出来。
#   组内按清单顺序串行，组间并行。组名相同的含义是「后一条要读前一条这一轮刚写的账」。
#   改名册的同步义务：加 zcode 成员不必动宿主配置（这正是单入口的用处），但 BASELINE 里登记的签名
#   必须能在这里找到（zcode_config_guard 反推不到即报缺）。
ZCODE_PROVIDERS = [
    ("[记忆共享中心]/脚本中心/route_unknown_unknown.py", (), "route", {}),
    ("[记忆共享中心]/脚本中心/audit_search_kb.py", (), "route", {}),
    ("[记忆共享中心]/脚本中心/route_audit.py", ("--src", "zcode"), "route", {}),
    ("[记忆共享中心]/自定义层/待完成工作/路由家族/scripts/route_guard_audit.py", (), "route", {}),
    ("[记忆共享中心]/脚本中心/zcode_config_guard.py", ("hook",), "route", {}),  # 活性腿读路由审计这一轮刚写的账，排在它后面
    ("[记忆共享中心]/脚本中心/doenglingz_guard.py", ("--check", "--src", "zcode"), "twin",
     {"DOENGLINGZ_CONFIG_DIR": "~/.zcode", "WORKBUDDY_CONFIG_DIR": "~/.zcode"}),
    ("[记忆共享中心]/脚本中心/doenglingz_level_declare_guard.py", (), "twin",
     {"DOENGLINGZ_CONFIG_DIR": "~/.zcode", "WORKBUDDY_CONFIG_DIR": "~/.zcode"}),
    ("[记忆共享中心]/脚本中心/tsl_closeout_guard.py", (), "twin",
     {"DOENGLINGZ_CONFIG_DIR": "~/.zcode", "WORKBUDDY_CONFIG_DIR": "~/.zcode"}),
    ("[记忆共享中心]/脚本中心/twin_verdict_ledger.py", (), "twin", {}),
    ("[记忆共享中心]/脚本中心/twin_changelog_guard.py", (), "twin", {}),
    ("[记忆共享中心]/脚本中心/card_id_guard.py", ("hook",), "card_id", {"CARD_GUARD_HOST": "zcode"}),
    ("[记忆共享中心]/脚本中心/feedback_detect.py", (), "feedback_detect", {}),
    ("[记忆共享中心]/脚本中心/rule_three_layer_guard.py", ("--deliver",), "rule_deliver", {}),
    ("[记忆共享中心]/脚本中心/delivery_boundary_guard.py", ("Stop",), "delivery_boundary", {}),
    ("[记忆共享中心]/脚本中心/manifest_registrar.py", ("--apply", "--quiet"), "manifest_registrar", {}),
    ("[记忆共享中心]/脚本中心/systemlog_stophook_check.py", (), "systemlog_check", {}),
    ("[记忆共享中心]/脚本中心/triwich_closeout_guard.py", (), "triwich_closeout", {}),
    ("[记忆共享中心]/脚本中心/zcode_skill_health_guard.py", (), "skill_health", {}),
    ("[记忆共享中心]/脚本中心/record_card_trigger.py", (), "record_card_trigger",
     {"TRIGGER_HOST": "zcode", "TRIGGER_LEDGER": "~/[日记仓库]/2-知识库/09-AI学习库/触发台账.md"}),
]

CRITICAL_RE = re.compile(
    r'"alarm"\s*:\s*true|🔴|❌|Traceback|\bENOENT\b|\bMISSING\b|'
    r"\bfailed\b|\bFailure\b|\bException\b|error:|exit code [1-9]|rc=[1-9]|"
    r"从未执行|真崩|超时|判弃|违规|异常", re.I)
WARN_RE = re.compile(r"⚠️|WARN|warning|stale|陈旧|残留|断链|幽灵", re.I)


def _now():
    return datetime.now()


def _fp(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:12]


def _append_jsonl(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"warn_last": {}, "critical_last": {}}


def _save_state(path, state):
    tmp = path + ".tmp"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _classify(rc, stdout, stderr):
    text = (stdout or "") + "\n" + (stderr or "")
    if rc != 0 or CRITICAL_RE.search(text):
        return "critical"
    try:
        obj = json.loads(stdout)
    except Exception:
        obj = None
    if isinstance(obj, dict):
        if obj.get("alarm") is True:
            return "critical"
        evaluation = obj.get("evaluation")
        if isinstance(evaluation, dict) and evaluation.get("warn"):
            return "warning"
        if obj.get("status") in {"warning", "warn", "degraded"}:
            return "warning"
        if obj.get("alarm") is False and not (isinstance(evaluation, dict) and evaluation.get("warn")):
            return "green"
    if WARN_RE.search(text):
        return "warning"
    return "green"


def _run_one(entry, payload_text, cwd, budget=None):
    name = entry.get("name") or entry.get("id") or "hook"
    cmd = entry.get("command", "")
    timeout = int(entry.get("timeout") or entry.get("timeout_seconds") or DEFAULT_TIMEOUT)
    if budget is not None:
        timeout = max(1, min(timeout, int(budget)))
    started = time.monotonic()
    rec = {
        "ts": _now().strftime("%Y-%m-%d %H:%M:%S"),
        "name": name,
        "command": " ".join(entry["cmd"]) if entry.get("cmd") else cmd,
        "timeout": timeout,
        "rc": None,
        "status": "error",
        "stdout": "",
        "stderr": "",
        "duration_sec": None,
    }
    env = os.environ.copy()  # v0.3：成员自带的附加环境叠在宿主环境之上（zcode 名册的 env 列）
    env.update({str(k): str(v) for k, v in (entry.get("env") or {}).items()})
    run_kw = dict(cwd=cwd, input=payload_text, capture_output=True, text=True,
                  encoding="utf-8", errors="replace", timeout=timeout, env=env)
    try:
        if entry.get("cmd"):
            proc = subprocess.run(entry["cmd"], **run_kw)  # v0.3：argv 形态，不过 shell
        else:
            proc = subprocess.run(cmd, shell=True, **run_kw)
        rec["rc"] = proc.returncode
        rec["stdout"] = (proc.stdout or "")[-8000:]
        rec["stderr"] = (proc.stderr or "")[-4000:]
        rec["status"] = "ok" if proc.returncode == 0 else "nonzero"
    except subprocess.TimeoutExpired as e:
        rec["status"] = "timeout"
        rec["stdout"] = ((e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))[-2000:]
        rec["stderr"] = ((e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or ""))[-2000:]
    except Exception as e:
        rec["status"] = "error"
        rec["stderr"] = "%s: %s" % (type(e).__name__, e)
    rec["duration_sec"] = round(time.monotonic() - started, 3)
    rec["level"] = entry.get("severity_override") or _classify(rec["rc"], rec["stdout"], rec["stderr"])
    rec["fingerprint"] = _fp(rec["stdout"] + "\n" + rec["stderr"])
    return rec


def aggregate(registry_path, payload_text, cwd, ledger_path, state_path, dry=False,
              total_timeout=DEFAULT_TOTAL_TIMEOUT):
    with open(registry_path, encoding="utf-8") as f:
        registry = json.load(f)
    entries = registry if isinstance(registry, list) else registry.get("hooks", [])
    sync = [e for e in entries if not e.get("async")]
    async_entries = [e for e in entries if e.get("async")]
    results = []
    wall_started = time.monotonic()
    deadline = wall_started + float(total_timeout)
    # 同步 provider 保持原注册顺序，避免并发改变写台账/补账类守卫的先后语义。
    for e in sync:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            results.append({
                "ts": _now().strftime("%Y-%m-%d %H:%M:%S"),
                "name": e.get("name") or e.get("id") or "hook",
                "command": e.get("command", ""), "rc": None,
                "status": "skipped_budget", "stdout": "", "stderr": "Stop 总预算耗尽，未执行",
                "duration_sec": 0, "level": "warning", "fingerprint": _fp("skipped_budget"),
            })
            continue
        results.append(_run_one(e, payload_text, cwd, budget=remaining))
    # 异步 provider 才并行；它们原本就声明为 async，不承担同步顺序契约。
    if async_entries:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(async_entries))) as ex:
            futs = [ex.submit(_run_one, e, payload_text, cwd,
                              budget=max(1, deadline - time.monotonic()))
                    for e in async_entries]
            for fu in concurrent.futures.as_completed(futs):
                try:
                    results.append(fu.result())
                except Exception as e:
                    results.append({
                        "ts": _now().strftime("%Y-%m-%d %H:%M:%S"),
                        "name": "aggregator-future", "command": "", "rc": None,
                        "status": "error", "stdout": "", "stderr": str(e),
                        "duration_sec": 0, "level": "critical", "fingerprint": _fp(str(e)),
                    })
    results.sort(key=lambda r: (r.get("name") or ""))
    state = _load_state(state_path)
    emitted = []
    for r in results:
        if not dry:
            _append_jsonl(ledger_path, r)
        if r["level"] == "critical":
            emitted.append({"name": r["name"], "kind": "critical", "status": r["status"],
                            "rc": r["rc"], "reason": (r["stderr"] or r["stdout"])[-1200:]})
            state.setdefault("critical_last", {})[r["name"]] = r["ts"]
        elif r["level"] == "warning":
            last = state.setdefault("warn_last", {}).get(r["name"], "")
            try:
                last_dt = datetime.strptime(last, "%Y-%m-%d %H:%M:%S")
            except Exception:
                last_dt = None
            if last_dt is None or _now() - last_dt >= timedelta(minutes=WARN_COOLDOWN_MIN):
                emitted.append({"name": r["name"], "kind": "warning", "status": r["status"],
                                "rc": r["rc"], "reason": (r["stdout"] or r["stderr"])[-1200:]})
                state["warn_last"][r["name"]] = r["ts"]
    if not dry:
        _save_state(state_path, state)
    summary = {
        "ts": _now().strftime("%Y-%m-%d %H:%M:%S"),
        "version": VERSION,
        "total": len(results),
        "green": sum(1 for r in results if r["level"] == "green"),
        "warning": sum(1 for r in results if r["level"] == "warning"),
        "critical": sum(1 for r in results if r["level"] == "critical"),
        "emitted": emitted,
        "duration_sec": round(time.monotonic() - wall_started, 3),
        "provider_duration_sec": round(sum((r.get("duration_sec") or 0) for r in results), 3),
    }
    if not dry:
        _append_jsonl(ledger_path, {"summary": summary})
    return summary


# ── v0.3 zcode 档位：分组并行 + 出口中继 + 待报告队列 ──────────────────────────────

def _zc_entries():
    return [{"name": os.path.basename(p), "cmd": ["python3", os.path.expanduser(p)] + list(a),
             "env": {k: os.path.expanduser(v) for k, v in e.items()}, "group": g}
            for p, a, g, e in ZCODE_PROVIDERS]


def _load_registry(path):
    with open(path, encoding="utf-8") as f:
        registry = json.load(f)
    return registry if isinstance(registry, list) else registry.get("hooks", [])


def _skipped_row(entry, why):
    return {
        "ts": _now().strftime("%Y-%m-%d %H:%M:%S"),
        "name": entry.get("name") or entry.get("id") or "hook",
        "command": " ".join(entry["cmd"]) if entry.get("cmd") else entry.get("command", ""), "rc": None,
        "status": "skipped_budget", "stdout": "", "stderr": why,
        "duration_sec": 0, "level": "warning", "fingerprint": _fp("skipped_budget"),
    }


_ZERO_SUMMARY = re.compile(r"RED\s+0\b[^\n]*WARN\s+0\b")  # 族内健康报告的汇总行：两个计数都是 0


def _collect_zcode(results, state):
    """要报的事：critical 每次都报，但同一成员同一段文字在冷却期内只报一次（否则一条恒红每轮都灌进提示）；
    warning 同 CN 档位按冷却期。汇总行写着 RED 0 / WARN 0 的，行里的 WARN 字样不是告警，不报。"""
    emitted = []
    for r in results:
        level = r["level"]
        if level not in ("critical", "warning"):
            continue
        if level == "warning" and _ZERO_SUMMARY.search((r.get("stdout") or "") + "\n" + (r.get("stderr") or "")):
            continue
        last = state.setdefault(level + "_last", {}).get(r["name"], "")
        try:
            last_dt = datetime.strptime(last, "%Y-%m-%d %H:%M:%S")
        except Exception:
            last_dt = None
        same = state.setdefault(level + "_fp", {}).get(r["name"]) == r.get("fingerprint")
        if last_dt is not None and same and _now() - last_dt < timedelta(minutes=WARN_COOLDOWN_MIN):
            continue
        emitted.append({"name": r["name"], "kind": level, "status": r["status"], "rc": r["rc"],
                        "fingerprint": r.get("fingerprint"),
                        "reason": (r["stderr"] or r["stdout"])[-1200:] if level == "critical"
                        else (r["stdout"] or r["stderr"])[-1200:]})
        state[level + "_last"][r["name"]] = r["ts"]
        state[level + "_fp"][r["name"]] = r.get("fingerprint")
    return emitted


def _queue_alerts(alerts_path, emitted, session=""):
    """ZCode 的收尾没有上屏通道：要报的事追加进待报告队列，下一轮提示时由喂数件送达。写失败静默（台账律）。"""
    if not alerts_path or not emitted:
        return 0
    n = 0
    try:
        os.makedirs(os.path.dirname(alerts_path), exist_ok=True)
        with open(alerts_path, "a", encoding="utf-8") as f:
            for e in emitted:
                f.write(json.dumps(dict(e, ts=_now().strftime("%Y-%m-%d %H:%M:%S"), session=session,
                                        source="stop_aggregator"), ensure_ascii=False) + "\n")
                n += 1
    except Exception:
        pass
    return n


def _zcode_exit(results, ledger_path):
    """ZCode 出口收口 → (rc, stdout, stderr)。
    任一成员 exit 2（或 JSON 里 decision=block）⇒ 归一 exit 2，stderr 中继首个违者：成员 stderr 原文在后 4000 字内照录，
    没写 stderr 的用 stdout 尾 200 顶上，末行给出是谁、注册序第几位、台账在哪（出口中继律）。
    全过 ⇒ exit 0、零 stderr；stdout 只在成员出了 JSON 信封时才有：一个成员出的原样透传，多个带注入内容的合并成一个。
    成员 exit 0 时的纯文本 stdout 不进对话（宿主本来也不注入），只留台账。"""
    blocks, json_members, ctxs = [], [], []
    for r in results:
        out = (r.get("stdout") or "").strip()
        # 成员可能先打横幅再出信封：整段解析不了就认最后一个非空行
        obj = None
        for cand in ([out] if out.startswith("{") else []) + ([out.splitlines()[-1].strip()] if out else []):
            try:
                o_ = json.loads(cand)
            except Exception:
                continue
            if isinstance(o_, dict):
                obj = o_
                break
        if obj is not None:
            json_members.append(r)
            if obj.get("decision") == "block":
                blocks.append(r)
            hso = obj.get("hookSpecificOutput")
            c = (hso.get("additionalContext") if isinstance(hso, dict) else None) or obj.get("additionalContext")
            if isinstance(c, str) and c:
                ctxs.append((r["name"], c))
        if r.get("rc") == 2:
            blocks.append(r)
    if blocks:
        v = blocks[0]  # results 按注册序，首个违者
        seen, uniq = set(), []
        for b in blocks:
            if b["name"] not in seen:
                seen.add(b["name"])
                uniq.append(b)
        lines = []
        for b in uniq:
            err = (b.get("stderr") or "").strip()
            if err:
                lines.append(err[-4000:])
            else:
                lines.append("[Stop聚合器] 成员 %s 拦截但没写 stderr；它 stdout 的末尾：%s" % (b["name"], (b.get("stdout") or "")[-200:]))
        others = [c for n, c in ctxs if n not in seen]
        if others:
            lines.append("〔其余成员这一轮要注入的内容〕\n" + "\n".join(others)[:2000])
        lines.append("[Stop聚合器·zcode] 以上来自 %s；逐成员台账 %s" % (
            "、".join("%s（注册序第 %d 位）" % (b["name"], results.index(b) + 1) for b in uniq), ledger_path))
        return 2, "", "\n".join(lines)
    if len(json_members) == 1:
        return 0, json_members[0]["stdout"].strip(), ""
    if len(json_members) >= 2 and ctxs:
        return 0, json.dumps({"hookSpecificOutput": {"hookEventName": "Stop",
                                                      "additionalContext": "\n\n".join(c for _, c in ctxs)}},
                             ensure_ascii=False), ""
    return 0, "", ""


def run_zcode(entries, payload_text, cwd, ledger_path, state_path, dry=False,
              total_timeout=DEFAULT_TOTAL_TIMEOUT, alerts_path=None, session=""):
    """ZCode 档位一次收尾：同组保序、异组并行 → 逐成员台账 → 出口收口。返回 (rc, stdout, stderr, summary, results)。"""
    groups = {}
    for idx, e in enumerate(entries):
        groups.setdefault(e.get("group") or e.get("name") or "hook", []).append((idx, e))
    results = [None] * len(entries)
    wall_started = time.monotonic()
    deadline = wall_started + float(total_timeout)

    def _run_group(items):
        for idx, e in items:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                results[idx] = _skipped_row(e, "Stop 总预算耗尽，未执行")
            else:
                results[idx] = _run_one(e, payload_text, cwd, budget=remaining)

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(MAX_WORKERS, max(1, len(groups)))) as ex:
        for fu in [ex.submit(_run_group, items) for items in groups.values()]:
            fu.result()
    state = _load_state(state_path)
    for r in results:
        if not dry:
            _append_jsonl(ledger_path, dict(r, session=session))
    emitted = _collect_zcode(results, state)
    queued = 0
    if not dry:
        _save_state(state_path, state)
        queued = _queue_alerts(alerts_path, emitted, session=session)
    summary = {
        "ts": _now().strftime("%Y-%m-%d %H:%M:%S"),
        "version": VERSION,
        "profile": "zcode",
        "session": session,
        "total": len(results),
        "green": sum(1 for r in results if r["level"] == "green"),
        "warning": sum(1 for r in results if r["level"] == "warning"),
        "critical": sum(1 for r in results if r["level"] == "critical"),
        "emitted": emitted,
        "queued": queued,
        "groups": len(groups),
        "duration_sec": round(time.monotonic() - wall_started, 3),
        "provider_duration_sec": round(sum((r.get("duration_sec") or 0) for r in results), 3),
    }
    rc, out, err = _zcode_exit(results, ledger_path)
    summary.update(rc=rc, blocked=sorted({r["name"] for r in results if r.get("rc") == 2}))
    if not dry:
        _append_jsonl(ledger_path, {"summary": summary})
    return rc, out, err, summary, results


def self_test():
    import tempfile
    # 分母由实跑计数派生（§3.0·5 配套纪律·v0.2 原写死 "SELFTEST:OK 6/6" 与实际 7 组断言不符）
    chk = []
    with tempfile.TemporaryDirectory(prefix="stop_agg_") as tmp:
        ok = os.path.join(tmp, "ok.py")
        warn = os.path.join(tmp, "warn.py")
        bad = os.path.join(tmp, "bad.py")
        green_json = os.path.join(tmp, "green_json.py")
        open(ok, "w", encoding="utf-8").write("print('OK')\n")
        open(green_json, "w", encoding="utf-8").write("import json; print(json.dumps({'alarm': False, 'evaluation': {'warn': []}}))\n")
        open(warn, "w", encoding="utf-8").write("print('⚠️ fixture warning')\n")
        open(bad, "w", encoding="utf-8").write("import sys\nprint('🔴 fixture critical')\nsys.exit(2)\n")
        reg = os.path.join(tmp, "registry.json")
        json.dump([
            {"name": "ok", "command": "python3 %s" % ok},
            {"name": "warn", "command": "python3 %s" % warn},
            {"name": "bad", "command": "python3 %s" % bad},
            {"name": "audit", "command": "python3 %s" % bad, "severity_override": "warning"},
            {"name": "green_json", "command": "python3 %s" % green_json},
        ], open(reg, "w", encoding="utf-8"))
        s = aggregate(reg, "{}", tmp, os.path.join(tmp, "ledger.jsonl"),
                      os.path.join(tmp, "state.json"), dry=True)
        chk.append(("S1 五级判定 total/green/warning/critical",
                    s["total"] == 5 and s["green"] == 2 and s["warning"] == 2 and s["critical"] == 1))
        chk.append(("S2 异常条目显形（⛔不静默）",
                    {e["name"] for e in s["emitted"]} == {"warn", "bad", "audit"}))
        chk.append(("S3 耗时字段有值",
                    s["duration_sec"] >= 0 and s["provider_duration_sec"] > 0))
        skipped = aggregate(reg, "{}", tmp, os.path.join(tmp, "ledger2.jsonl"),
                            os.path.join(tmp, "state2.json"), dry=True, total_timeout=0)
        chk.append(("S4 总预算耗尽→全条 skipped_budget 记为 warning",
                    skipped["total"] == 5 and skipped["green"] == 0 and skipped["warning"] == 5))
        # S5 E2E 真跑入口（2026-12-06 批 A 补·守卫编写规范 §3.0·5）
        #   病根同 stop_aggregator v0.6：上面 S1–S4 全在调 aggregate() 内部函数，
        #   stdin 读取（main 里 sys.stdin.read）→ payload_text 转发（_run_one 的 input=）
        #   → 台账/状态落盘这三条腿一次也测不到；入口改坏即"守卫死了也全绿"。
        #   本用例按链上真实形态起子进程（qoder-cn settings.json Stop 挂法：
        #   python3 本件 + stdin Stop 载荷），造 3 个读 stdin 的同构 provider，
        #   断言三条都读到完整载荷 + rc + 绿不上屏 + 台账/状态落盘。
        N = 3
        probe = os.path.join(tmp, "probe_stdin.py")
        open(probe, "w", encoding="utf-8").write(
            "import sys\nraw = sys.stdin.read()\n"
            "print('LEN=%d HASID=%s' % (len(raw), 'e2e-sid' in raw))\n")
        reg2 = os.path.join(tmp, "registry_e2e.json")
        json.dump([{"name": "p%d" % i, "command": "%s %s" % (sys.executable, probe)}
                   for i in range(N)], open(reg2, "w", encoding="utf-8"))
        led = os.path.join(tmp, "ledger_e2e.jsonl")
        stt = os.path.join(tmp, "state_e2e.json")
        payload = json.dumps({"hook_event_name": "Stop", "session_id": "e2e-sid",
                              "cwd": tmp, "transcript_path": os.path.join(tmp, "t.jsonl"),
                              "last_assistant_message": "E2E 载荷·验证 stdin 转发腿"},
                             ensure_ascii=False)
        def _entry_run(entry_path, led_path, state_path):
            """按链上形态跑一次入口，回读台账结构化判据（正例与突变体共用同一把尺子）。"""
            rr = subprocess.run([sys.executable, entry_path,
                                 "--registry", reg2, "--ledger", led_path, "--state", state_path],
                                input=payload, capture_output=True, text=True, timeout=60)
            _recs = []
            if os.path.isfile(led_path):
                for ln in open(led_path, encoding="utf-8"):
                    ln = ln.strip()
                    if ln:
                        try:
                            _recs.append(json.loads(ln))
                        except Exception:
                            pass
            _prov = [x for x in _recs if "summary" not in x]
            _lens = [int(mm.group(1)) for x in _prov
                     for mm in [re.search(r"LEN=(\d+)", x.get("stdout") or "")] if mm]
            return dict(rc=rr.returncode, out=(rr.stdout or "").strip(), nprov=len(_prov),
                        lens=_lens, allid=all("HASID=True" in (x.get("stdout") or "") for x in _prov),
                        summ=any("summary" in x for x in _recs),
                        state=os.path.isfile(state_path))

        def _green(d):
            return bool(d["rc"] == 0 and d["nprov"] == N and len(d["lens"]) == N
                        and all(v == len(payload) for v in d["lens"]) and d["allid"]
                        and d["summ"] and d["state"] and d["out"] == "")
        try:
            g = _entry_run(os.path.abspath(__file__), led, stt)
            chk.append(("S5 E2E 真跑入口·%d 条 provider 都读到完整 stdin（台账+状态落盘·绿不上屏）" % N,
                        _green(g)))
        except Exception as e:
            chk.append(("S5 E2E 真跑入口·%d 条 provider 都读到完整 stdin（台账+状态落盘·绿不上屏）" % N, False))
            print("  ⚠️ S5 异常: %r" % (e,))
        # S6 MUT 突变验牙（§3.9 出厂红线·2026-12-06 批 A）：把转发腿 input=payload_text 改坏，
        #     写成临时突变副本（⛔不改本体·锚点每轮从活体现取，非陈旧副本），用同一把尺子跑它，
        #     断言必红——不红＝S5 的断言从未在检 stdin。锚点未命中同样判红（⛔静默跳过=假绿）。
        _src = open(os.path.abspath(__file__), encoding="utf-8").read()
        _anchor = "input=" + "payload_text,"
        _broken = "input=" + "None,"
        _name = "S6 MUT 突变验牙：转发腿改坏后 E2E 必红"
        if _src.count(_anchor) != 1:
            chk.append((_name + "（锚点未命中 count=%d）" % _src.count(_anchor), False))
            print("MUT:FAIL")
        else:
            _mpath = os.path.join(tmp, "mutant_entry.py")
            open(_mpath, "w", encoding="utf-8").write(_src.replace(_anchor, _broken))
            gm = _entry_run(_mpath, os.path.join(tmp, "ledger_mut.jsonl"),
                            os.path.join(tmp, "state_mut.json"))
            mut_red = not _green(gm)
            chk.append((_name + "（突变体 lens=%s·正例应为 %d×%d 字节）" % (gm["lens"], N, len(payload)),
                        mut_red))
            print("MUT:OK" if mut_red else "MUT:FAIL")

        # ── v0.3 zcode 档位（2026-12-26）──
        # 通用桩：zm.py <名> <时序文件> <行为>；行为 = ok | slow | sleep | block | warn | json | jsonblock
        zm = os.path.join(tmp, "zm.py")
        open(zm, "w", encoding="utf-8").write(
            "import sys, time, json\n"
            "raw = sys.stdin.read(); n, tf, act = sys.argv[1], sys.argv[2], sys.argv[3]\n"
            "with open(tf, 'a', encoding='utf-8') as f: f.write('%s S %.3f\\n' % (n, time.monotonic()))\n"
            "if act == 'slow': time.sleep(0.6)\n"
            "elif act == 'sleep': time.sleep(8)\n"
            "else: time.sleep(0.05)\n"
            "with open(tf, 'a', encoding='utf-8') as f: f.write('%s E %.3f\\n' % (n, time.monotonic()))\n"
            "if act == 'block':\n"
            "    sys.stderr.write('原因甲：桩成员拦截\\n'); sys.exit(2)\n"
            "if act == 'warn': print('⚠️ fixture warning')\n"
            "if act in ('json', 'jsonblock'):  # 信封是最后一行（LEN 行不出），与真实成员的出口形态一致\n"
            "    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'Stop', 'additionalContext': '信封' + n}} if act == 'json' else {'decision': 'block', 'reason': 'JSON 拦截理由'}, ensure_ascii=False))\n"
            "    sys.exit(0)\n"
            "print('LEN=%d' % len(raw))\n")
        trace = os.path.join(tmp, "trace_z.txt")

        def _zent(name, act, group=None, timeout=None):
            e = {"name": name, "cmd": [sys.executable, zm, name, trace, act], "group": group or name}
            if timeout:
                e["timeout"] = timeout
            return e

        _P = lambda sfx: (os.path.join(tmp, "zl_%s.jsonl" % sfx), os.path.join(tmp, "zs_%s.json" % sfx))
        _prod_ledger_size = os.path.getsize(ZCODE_LEDGER) if os.path.isfile(ZCODE_LEDGER) else -1
        # Z1 同组保序、异组并行、stdin 原样转发、全绿零输出
        if os.path.exists(trace):
            os.remove(trace)
        rc, out, err, s, res = run_zcode([_zent("a1", "slow", "A"), _zent("a2", "ok", "A"),
                                          _zent("b1", "ok", "B"), _zent("c1", "ok")],
                                         payload, tmp, _P("1")[0], _P("1")[1], dry=True)
        starts, ends = {}, {}
        for ln in open(trace, encoding="utf-8"):
            n_, ph, t_ = ln.split()
            (starts if ph == "S" else ends)[n_] = float(t_)
        lens = [int(mm.group(1)) for r in res for mm in [re.search(r"LEN=(\d+)", r.get("stdout") or "")] if mm]
        chk.append(("Z1 同组保序（a1 先于 a2）·异组并行（b1、c1 在 a1 结束前已起跑）·stdin 原样转发·全绿零输出",
                    rc == 0 and starts["a2"] >= ends["a1"] and starts["b1"] < ends["a1"]
                    and starts["c1"] < ends["a1"] and len(lens) == 4
                    and all(v == len(payload) for v in lens) and out == "" and err == ""))
        # Z2 成员 exit 2 → 归一 exit 2、stderr 中继首个违者
        rc, out, err, s, res = run_zcode([_zent("k1", "ok"), _zent("k2", "block")], payload, tmp, *_P("2"), dry=True)
        chk.append(("Z2 成员 exit 2→归一 exit 2·stderr 照录成员理由并说明是谁、第几位、台账在哪",
                    rc == 2 and "原因甲：桩成员拦截" in err and "k2" in err and "第 2 位" in err
                    and "zl_2.jsonl" in err and out == ""))
        # Z3 决策型拦截：成员 rc 0 但 JSON 里 decision=block
        rc, out, err, s, res = run_zcode([_zent("j1", "jsonblock")], payload, tmp, *_P("3"), dry=True)
        chk.append(("Z3 JSON decision=block（rc 0）→也判拦截", rc == 2 and "JSON 拦截理由" in err))
        # Z4 单信封原样透传，其余成员的纯文本不上屏
        rc, out, err, s, res = run_zcode([_zent("j2", "json"), _zent("p2", "ok")], payload, tmp, *_P("4"), dry=True)
        _exp = [r for r in res if r["name"] == "j2"][0]["stdout"].strip()
        chk.append(("Z4 单个成员的 JSON 信封原样透传·其余纯文本不上屏",
                    rc == 0 and out == _exp and err == "" and "LEN=" not in out))
        # Z5 多信封合并成一个
        rc, out, err, s, res = run_zcode([_zent("j3", "json"), _zent("j4", "json")], payload, tmp, *_P("5"), dry=True)
        _ac = (json.loads(out).get("hookSpecificOutput") or {}).get("additionalContext", "") if out.startswith("{") else ""
        chk.append(("Z5 多个信封合并成一个·注入内容都在", rc == 0 and "信封j3" in _ac and "信封j4" in _ac))
        # Z6 成员超时：记 timeout，整体放行不挂
        t0 = time.monotonic()
        rc, out, err, s, res = run_zcode([_zent("t1", "sleep", timeout=1), _zent("t2", "ok")], payload, tmp, *_P("6"), dry=True)
        dt = time.monotonic() - t0
        _t1 = [r for r in res if r["name"] == "t1"][0]
        chk.append(("Z6 成员超时→记 timeout·整体放行不挂（实测 %.1f 秒）" % dt,
                    rc == 0 and _t1["status"] == "timeout" and dt < 6))
        # Z7 总预算耗尽 → 未执行的记 skipped_budget
        rc, out, err, s, res = run_zcode([_zent("u1", "ok"), _zent("u2", "ok", "u")], payload, tmp, *_P("7"),
                                         dry=True, total_timeout=0)
        chk.append(("Z7 总预算耗尽→全条 skipped_budget 记 warning",
                    s["total"] == 2 and s["warning"] == 2 and all(r["status"] == "skipped_budget" for r in res)))
        # Z8 逐成员台账带 session、要报的进待报告队列、同成员同文冷却期内只报一次（非 dry）
        za = os.path.join(tmp, "zalerts.jsonl")
        for _ in range(2):
            run_zcode([_zent("w1", "block"), _zent("w2", "warn")], payload, tmp, *_P("8"), alerts_path=za, session="e2e-sid")
        q = [json.loads(l) for l in open(za, encoding="utf-8") if l.strip()] if os.path.isfile(za) else []
        led = [json.loads(l) for l in open(_P("8")[0], encoding="utf-8") if l.strip()]
        _prov = [x for x in led if "summary" not in x]
        chk.append(("Z8 逐成员台账带 session·要报的进待报告队列·同成员同文冷却期内只报一次",
                    len(_prov) == 4 and all(x.get("session") == "e2e-sid" and "duration_sec" in x for x in _prov)
                    and len(q) == 2 and {x["name"] for x in q} == {"w1", "w2"}
                    and all(x.get("source") == "stop_aggregator" for x in q)))
        # Z9 生产台账零污染（上面全用临时路径）
        _after = os.path.getsize(ZCODE_LEDGER) if os.path.isfile(ZCODE_LEDGER) else -1
        chk.append(("Z9 自测不碰生产台账（前后大小一致 %d）" % _after, _after == _prod_ledger_size))
        # Z10/Z11 E2E 真入口（--profile zcode + 外部清单）
        def _entry_z(reg_path, sfx):
            rr = subprocess.run([sys.executable, os.path.abspath(__file__), "--profile", "zcode",
                                 "--registry", reg_path, "--ledger", _P(sfx)[0], "--state", _P(sfx)[1],
                                 "--alerts", os.path.join(tmp, "zal_%s.jsonl" % sfx)],
                                input=payload, capture_output=True, text=True, timeout=60)
            _rows = []
            if os.path.isfile(_P(sfx)[0]):
                _rows = [json.loads(l) for l in open(_P(sfx)[0], encoding="utf-8") if l.strip()]
            return rr.returncode, rr.stdout, rr.stderr, _rows

        regz = os.path.join(tmp, "registry_z.json")
        json.dump([_zent("e1", "ok"), _zent("e2", "block")], open(regz, "w", encoding="utf-8"))
        rc_e, out_e, err_e, rows_e = _entry_z(regz, "10")
        chk.append(("Z10 E2E 真入口：拦截→进程 rc 2·stderr 中继·台账有成员行与汇总行",
                    rc_e == 2 and "原因甲" in err_e and out_e == ""
                    and any("summary" in x for x in rows_e) and sum(1 for x in rows_e if "summary" not in x) == 2))
        regg = os.path.join(tmp, "registry_g.json")
        json.dump([_zent("g1", "ok"), _zent("g2", "ok")], open(regg, "w", encoding="utf-8"))
        rc_g, out_g, err_g, _rows_g = _entry_z(regg, "11")
        chk.append(("Z11 E2E 真入口：全绿→rc 0·零 stdout·零 stderr", rc_g == 0 and out_g == "" and err_g == ""))
        # Z12 真名册对账（非作者机没有脚本中心 → 显式跳过，不计入分母）
        if os.path.isdir(_SC):
            _ents = _zc_entries()
            _missing = [e["cmd"][1] for e in _ents if not os.path.isfile(e["cmd"][1])]
            _twin = [e["name"] for e in _ents if e["group"] == "twin"]
            chk.append(("Z12 真名册 %d 件脚本全在盘上·分身链头两件顺序正确·各组名唯一归类" % len(_ents),
                        not _missing and len({e["name"] for e in _ents}) == len(_ents)
                        and _twin[:2] == ["doenglingz_guard.py", "doenglingz_level_declare_guard.py"]
                        and len(_twin) == 5))
        else:
            print("  ⏭ Z12 跳过（本机没有脚本中心，非作者机）")
        # Z13 突变验牙：转发腿改坏后 zcode 入口必红（⛔不改本体·锚点从活体现取）
        _name_z = "Z13 突变验牙：转发腿改坏后 zcode 入口必红"
        if _src.count(_anchor) != 1:
            chk.append((_name_z + "（锚点未命中 count=%d）" % _src.count(_anchor), False))
            print("MUTZ:FAIL")
        else:
            mpz = os.path.join(tmp, "mutant_z.py")
            open(mpz, "w", encoding="utf-8").write(_src.replace(_anchor, _broken))
            regm = os.path.join(tmp, "registry_m.json")
            json.dump([_zent("m1", "ok"), _zent("m2", "ok")], open(regm, "w", encoding="utf-8"))
            subprocess.run([sys.executable, mpz, "--profile", "zcode", "--registry", regm,
                            "--ledger", _P("13")[0], "--state", _P("13")[1],
                            "--alerts", os.path.join(tmp, "zal_13.jsonl")],
                           input=payload, capture_output=True, text=True, timeout=60)
            _rowsm = [json.loads(l) for l in open(_P("13")[0], encoding="utf-8") if l.strip()] if os.path.isfile(_P("13")[0]) else []
            _lensm = [int(mm.group(1)) for x in _rowsm for mm in [re.search(r"LEN=(\d+)", x.get("stdout") or "")] if mm]
            _red = not (len(_lensm) == 2 and all(v == len(payload) for v in _lensm))
            chk.append((_name_z + "（突变体 lens=%s·正例应为 2×%d 字节）" % (_lensm, len(payload)), _red))
            print("MUTZ:OK" if _red else "MUTZ:FAIL")
    n_total = len(chk)
    n_ok = sum(1 for _, p in chk if p)
    for name, passed in chk:
        print(("  ✅ " if passed else "  ❌ ") + name)
    print("SELFTEST:%s %d/%d" % ("OK" if n_ok == n_total else "FAIL", n_ok, n_total))
    return 0 if n_ok == n_total else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", choices=("qodercn", "zcode"), default="qodercn")  # v0.3：默认档行为逐字不变
    ap.add_argument("--registry", default=None)
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--state", default=None)
    ap.add_argument("--alerts", default=None, help="zcode：待报告队列路径（默认 ~/.zcode/pending_alerts.jsonl）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--total-timeout", type=float, default=DEFAULT_TOTAL_TIMEOUT)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        payload = {}
    cwd = str(payload.get("cwd") or os.getcwd())
    if args.profile == "zcode":
        ledger = args.ledger or ZCODE_LEDGER
        state = args.state or ZCODE_STATE
        alerts = args.alerts or ZCODE_ALERTS
        session = str(payload.get("session_id") or payload.get("sessionId") or "")
        try:
            entries = _load_registry(args.registry) if args.registry else _zc_entries()
            rc, out, err, _summary, _ = run_zcode(
                entries, raw, cwd, ledger, state, dry=args.dry_run,
                total_timeout=args.total_timeout, alerts_path=None if args.dry_run else alerts,
                session=session)
        except Exception as e:
            # 聚合器自身异常：放行不拦（守卫三纪律），但留台账、进待报告队列
            why = "%s: %s" % (type(e).__name__, e)
            try:
                if not args.dry_run:
                    _append_jsonl(ledger, {"ts": _now().strftime("%Y-%m-%d %H:%M:%S"), "name": "stop_hook_aggregator",
                                           "command": "", "rc": None, "status": "aggregator_error", "stdout": "",
                                           "stderr": why[:500], "duration_sec": 0, "level": "critical",
                                           "fingerprint": _fp(why), "session": session})
                    _queue_alerts(alerts, [{"name": "stop_hook_aggregator", "kind": "critical", "status": "aggregator_error",
                                            "rc": None, "fingerprint": _fp(why), "reason": why[-600:]}], session=session)
            except Exception:
                pass
            return 0
        if out:
            print(out)
        if err:
            print(err, file=sys.stderr)
        return rc
    registry = args.registry or DEFAULT_REGISTRY
    ledger = args.ledger or DEFAULT_LEDGER
    state = args.state or DEFAULT_STATE
    try:
        summary = aggregate(registry, raw, cwd, ledger, state,
                            dry=args.dry_run, total_timeout=args.total_timeout)
    except Exception as e:
        summary = {"alarm": True, "kind": "aggregator_error",
                   "reason": "%s: %s" % (type(e).__name__, e)}
        print(json.dumps(summary, ensure_ascii=False))
        return 0
    if summary.get("emitted"):
        print(json.dumps({"alarm": True, "kind": "stop_aggregator", "summary": summary},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
