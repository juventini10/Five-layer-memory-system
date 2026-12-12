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
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 L3 既有声明 `# version: v0.2`；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v0.2"  # 登记于 2026-12-06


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
    n_total = len(chk)
    n_ok = sum(1 for _, p in chk if p)
    for name, passed in chk:
        print(("  ✅ " if passed else "  ❌ ") + name)
    print("SELFTEST:%s %d/%d" % ("OK" if n_ok == n_total else "FAIL", n_ok, n_total))
    return 0 if n_ok == n_total else 1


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
