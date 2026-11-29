#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.1
"""ups_receipt_guard.py — Qoder CN UPS 宿主收讫对账（Stop·只读审计·不阻断）。

判据：聚合器台账里的 bundle_id 是否真实出现在宿主 transcript。
- seen：宿主已把上下文包交给模型。
- lost：聚合器产出了，但宿主 transcript 找不到，属于静默失效。
- no_bundle：本轮没有聚合器台账，不冒充成功。

本件只追加收讫台账与状态文件，不修改回复、不 exit 2、不制造跨回合告警。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import glob
import json
import os
import sys
from datetime import datetime, timedelta

CFG_ROOT = os.environ.get("DOENGLINGZ_CONFIG_DIR") or os.path.expanduser("~/.qoder-cn")
AGG_LEDGER = os.path.join(CFG_ROOT, "ups_aggregator_ledger.jsonl")
RECEIPT_LEDGER = os.path.join(CFG_ROOT, "ups_receipt_ledger.jsonl")
STATE_FILE = os.path.join(CFG_ROOT, "ups_receipt_state.json")
WINDOW_MIN = 15


def _append(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _latest_bundle(session_id, now):
    rows = []
    try:
        with open(AGG_LEDGER, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if str(d.get("session_id", "")) != session_id:
                    continue
                try:
                    ts = datetime.strptime(str(d.get("ts", ""))[:19], "%Y-%m-%d %H:%M:%S")
                except Exception:
                    continue
                if now - timedelta(minutes=WINDOW_MIN) <= ts <= now + timedelta(minutes=1):
                    rows.append((ts, d))
    except FileNotFoundError:
        return None
    return max(rows, key=lambda x: x[0])[1] if rows else None


def _transcript_path(payload):
    p = str(payload.get("transcript_path", "")).strip()
    if p and os.path.isfile(p):
        return p
    sid = str(payload.get("session_id", "")).strip()
    if sid:
        hits = glob.glob(os.path.expanduser("~/.qoder-cn/projects/*/transcript/%s.jsonl" % sid))
        if hits:
            return max(hits, key=os.path.getmtime)
    return ""


def _contains_bundle(path, bundle_id):
    if not path or not bundle_id:
        return False
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if bundle_id in line:
                    return True
    except OSError:
        return False
    return False


def check(payload):
    now = datetime.now()
    sid = str(payload.get("session_id", "")).strip()
    bundle = _latest_bundle(sid, now) if sid else None
    if not bundle:
        rec = {"ts": now.isoformat(timespec="seconds"), "session_id": sid,
               "state": "no_bundle", "bundle_id": ""}
        _append(RECEIPT_LEDGER, rec)
        return rec
    bid = str(bundle.get("bundle_id", ""))
    tp = _transcript_path(payload)
    seen = _contains_bundle(tp, bid)
    rec = {"ts": now.isoformat(timespec="seconds"), "session_id": sid,
           "bundle_id": bid, "state": "seen" if seen else "lost",
           "transcript": tp, "critical_degraded": bundle.get("critical_degraded", [])}
    _append(RECEIPT_LEDGER, rec)
    try:
        state = {}
        if os.path.isfile(STATE_FILE):
            with open(STATE_FILE, encoding="utf-8") as f:
                state = json.load(f)
        state.update({"last_ts": rec["ts"], "last_session_id": sid,
                      "last_bundle_id": bid, "last_state": rec["state"]})
        if not seen:
            state["lost_count"] = int(state.get("lost_count", 0)) + 1
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STATE_FILE)
    except Exception:
        pass
    if not seen:
        sys.stderr.write("[ups_receipt] lost bundle_id=%s session=%s\n" % (bid, sid))
    return rec


def self_test():
    import tempfile
    global AGG_LEDGER, RECEIPT_LEDGER, STATE_FILE
    old = (AGG_LEDGER, RECEIPT_LEDGER, STATE_FILE)
    tmp = tempfile.mkdtemp(prefix="ups_receipt_")
    try:
        AGG_LEDGER = os.path.join(tmp, "agg.jsonl")
        RECEIPT_LEDGER = os.path.join(tmp, "receipt.jsonl")
        STATE_FILE = os.path.join(tmp, "state.json")
        now = datetime.now()
        _append(AGG_LEDGER, {"ts": now.strftime("%Y-%m-%d %H:%M:%S"),
                             "session_id": "s1", "bundle_id": "abc123def456",
                             "critical_degraded": []})
        tp = os.path.join(tmp, "t.jsonl")
        with open(tp, "w", encoding="utf-8") as f:
            f.write('{"text":"【UPS 上下文包】bundle_id=abc123def456"}\n')
        r1 = check({"session_id": "s1", "transcript_path": tp})
        r2 = check({"session_id": "s1", "transcript_path": os.path.join(tmp, "missing")})
        r3 = check({"session_id": "none"})
        assert r1["state"] == "seen", r1
        assert r2["state"] == "lost", r2
        assert r3["state"] == "no_bundle", r3
        print("S1 seen 正例通过")
        print("S2 lost 负例通过")
        print("S3 no_bundle 边界通过")
        return 0
    finally:
        AGG_LEDGER, RECEIPT_LEDGER, STATE_FILE = old


def main():
    if "--self-test" in sys.argv:
        return self_test()
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        payload = {}
    try:
        check(payload)
    except Exception as e:
        sys.stderr.write("[ups_receipt] audit-error: %s: %s\n" % (type(e).__name__, e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
