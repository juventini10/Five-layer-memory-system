#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.2
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§四|board=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/03-进度看板.md
"""stop_hook_aggregator.py — Qoder CN Stop 单一聚合入口（静默日志＋异常提醒）

职责：
1. 读取 stop_hooks_registry.json，统一执行全部 Stop provider。
2. 每个 provider 独立超时、独立记录，⛔ 一个失败不阻断其他 provider。
3. 绿色流水只写 append-only 台账，不上屏。
4. 严重异常立即上屏；同指纹警告按冷却期抑制，避免每轮重复。
5. 输出协议只有一个 JSON 对象或零输出，⛔ 多个 JSON 对象导致宿主解析失败。

本件不改变 provider 业务逻辑，只收敛调度、输出与可观测性。
v0.2：同步 provider 保持注册顺序，异步 provider 才并行；JSON 绿色告警不因 warn 空键误报。
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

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

VERSION = "v0.2"
DEFAULT_REGISTRY = os.path.expanduser("~/.qoder-cn/stop_hooks_registry.json")
DEFAULT_LEDGER = os.path.expanduser("~/.qoder-cn/stop_hook_ledger.jsonl")
DEFAULT_STATE = os.path.expanduser("~/.qoder-cn/stop_hook_state.json")
DEFAULT_TIMEOUT = 60
DEFAULT_TOTAL_TIMEOUT = 90
MAX_WORKERS = 8
WARN_COOLDOWN_MIN = 360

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
        "command": cmd,
        "timeout": timeout,
        "rc": None,
        "status": "error",
        "stdout": "",
        "stderr": "",
        "duration_sec": None,
    }
    try:
        proc = subprocess.run(
            cmd, shell=True, cwd=cwd, input=payload_text,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, env=os.environ.copy())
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


def self_test():
    import tempfile
    tmp = tempfile.mkdtemp(prefix="stop_agg_")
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
    assert s["total"] == 5 and s["green"] == 2 and s["warning"] == 2 and s["critical"] == 1, s
    assert {e["name"] for e in s["emitted"]} == {"warn", "bad", "audit"}, s
    assert s["duration_sec"] >= 0 and s["provider_duration_sec"] > 0, s
    skipped = aggregate(reg, "{}", tmp, os.path.join(tmp, "ledger2.jsonl"),
                        os.path.join(tmp, "state2.json"), dry=True, total_timeout=0)
    assert skipped["total"] == 5 and skipped["green"] == 0 and skipped["warning"] == 5, skipped
    print("SELFTEST:OK 6/6")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default=DEFAULT_REGISTRY)
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--state", default=DEFAULT_STATE)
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
    try:
        summary = aggregate(args.registry, raw, cwd, args.ledger, args.state,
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
