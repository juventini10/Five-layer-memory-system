#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.1
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§四|board=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/03-进度看板.md
"""tsl_round.py — TSL round 绑定与 fenced block 解析单一真源。

职责：
1. 定位当前端配置根与 UPS bundle。
2. 读写原子 tsl_round.json。
3. 从回复中只提取 fenced TSL block，并做 session/bundle/hash 绑定。
4. 提供自测夹具，⛔不接触真实台账。
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import datetime as _dt
import hashlib
import json
import os
import re
import sys
import tempfile

VERSION = "v0.1"
ARTIFACT_NAME = "tsl_round.json"
BLOCK_RE = re.compile(r"```text\s*\n(.*?)\n```", re.DOTALL)
STAMP_RE = re.compile(r"TSL-stamp\s+([0-9a-f]{8})")


def config_root() -> str:
    explicit = os.environ.get("TSL_CONFIG_ROOT") or os.environ.get("DOENGLINGZ_CONFIG_DIR")
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    home = os.path.expanduser("~")
    for name in (".qoder-cn", ".qoder", ".workbuddy"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            return p
    return os.path.join(home, ".workbuddy")


def _safe_sid(session_id: str) -> str:
    s = re.sub(r"[^0-9A-Za-z._-]", "_", str(session_id or ""))[:80]
    return s or "unknown"


def round_path(root: str | None = None, session_id: str = "") -> str:
    # 2026-11-30 Qoder Desktop 并发根治：同端双窗口共用一个 tsl_round.json 时，
    # A 窗口的 Stop 会读到 B 窗口的 round，按 session 校验必红。按 session 分文件，
    # 无 session 的旧调用仍落 legacy 路径（向后兼容）。
    explicit = os.environ.get("TSL_ROUND_PATH")
    if explicit:
        return explicit
    base = root or config_root()
    if session_id:
        return os.path.join(base, "tsl_round.%s.json" % _safe_sid(session_id))
    return os.path.join(base, ARTIFACT_NAME)


def load_round_for(session_id: str, root: str | None = None) -> dict | None:
    return load_round(round_path(root, session_id))


def cache_root(root: str | None = None) -> str:
    # 2026-11-30 Qoder Desktop 双本账根治：stamps/trees 统一落全局 ~/.cache/tsl_verify。
    # 旧实现按端根拼 <root>/tsl_verify，而 Stop 侧默认读 ~/.cache → emit 产出的 stamp
    # 在另一本账里，钩子判 stamp-unverifiable 后每轮重产树。root 参数保留兼容老调用方。
    return os.environ.get("TSL_VERIFY_CACHE") or os.path.join(
        os.path.expanduser("~"), ".cache", "tsl_verify")


def sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def stamp_of(text: str) -> str:
    m = STAMP_RE.search(text or "")
    return m.group(1) if m else ""


def atomic_write_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp.%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_round(path: str | None = None) -> dict | None:
    try:
        with open(path or round_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def latest_bundle(session_id: str, root: str | None = None, max_age_min: int = 1440) -> dict | None:
    if not session_id:
        return None
    path = os.path.join(root or config_root(), "ups_aggregator_ledger.jsonl")
    now = _dt.datetime.now()
    rows = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if str(d.get("session_id", "")) != str(session_id):
                    continue
                try:
                    ts = _dt.datetime.strptime(str(d.get("ts", ""))[:19], "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                if _dt.timedelta(0) <= now - ts <= _dt.timedelta(minutes=max_age_min):
                    rows.append((ts, d))
    except OSError:
        return None
    return max(rows, key=lambda x: x[0])[1] if rows else None


def extract_tsl_blocks(text: str) -> list[dict]:
    out = []
    for m in BLOCK_RE.finditer(text or ""):
        body = m.group(1)
        if "🧾 TSL 机械核验" not in body or not stamp_of(body):
            continue
        out.append({"body": body, "stamp": stamp_of(body), "start": m.start(), "end": m.end()})
    return out


def round_text_from_transcript(path: str) -> str:
    if not path or not os.path.isfile(path):
        return ""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import transcript_reader as tr
        msgs = tr.iter_messages(path)
    except Exception:
        return ""
    last_user = -1
    for i, (role, _txt) in enumerate(msgs):
        if role == "user" and _txt.strip():
            last_user = i
    return "\n\n".join(txt for role, txt in msgs[last_user + 1:] if role == "assistant" and txt.strip())


def validate_artifact(d: dict | None, session_id: str = "", bundle_id: str = "") -> tuple[bool, str]:
    if not d:
        return False, "tsl_round.json 不存在或不可解析"
    required = ("round_id", "session_id", "bundle_id", "since", "stamp", "stdout_sha256", "tree_sha256", "full_stdout")
    missing = [k for k in required if not d.get(k)]
    if missing:
        return False, "round artifact 缺字段: " + ",".join(missing)
    if session_id and str(d.get("session_id")) != str(session_id):
        return False, "round session 不匹配: %s != %s" % (d.get("session_id"), session_id)
    if bundle_id and str(d.get("bundle_id")) != str(bundle_id):
        return False, "round bundle 不匹配: %s != %s" % (d.get("bundle_id"), bundle_id)
    full = str(d.get("full_stdout", ""))
    if sha256_text(full) != d.get("stdout_sha256"):
        return False, "round stdout 哈希不匹配"
    if stamp_of(full) != d.get("stamp"):
        return False, "round stamp 与 stdout 不一致"
    return True, ""


def validate_reply(text: str, artifact: dict | None, session_id: str = "", bundle_id: str = "") -> tuple[bool, str]:
    ok, why = validate_artifact(artifact, session_id, bundle_id)
    if not ok:
        return False, why
    blocks = extract_tsl_blocks(text or "")
    if len(blocks) != 1:
        return False, "TSL fenced block 数量=%d，必须=1" % len(blocks)
    if blocks[0]["body"] != str(artifact["full_stdout"]).rstrip("\n"):
        return False, "TSL block 与 round stdout 非逐字一致"
    if blocks[0]["stamp"] != artifact["stamp"]:
        return False, "TSL block stamp 与 round artifact 不一致"
    return True, ""


def fenced_block(body: str) -> str:
    return "```text\n" + (body or "").rstrip("\n") + "\n```"


def _selftest() -> int:
    ok = bad = 0
    def ck(name, cond):
        nonlocal ok, bad
        print(("  ✅ " if cond else "  ❌ ") + name)
        ok += int(cond); bad += int(not cond)
    td = tempfile.mkdtemp(prefix="tslround_")
    try:
        root = os.path.join(td, ".qoder-cn")
        os.makedirs(root)
        ledger = os.path.join(root, "ups_aggregator_ledger.jsonl")
        now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(ledger, "w", encoding="utf-8") as f:
            f.write(json.dumps({"ts": now, "session_id": "s1", "bundle_id": "b1"}) + "\n")
            f.write(json.dumps({"ts": now, "session_id": "s2", "bundle_id": "b2"}) + "\n")
        ck("T1 当前会话 bundle 精确过滤", latest_bundle("s1", root)["bundle_id"] == "b1")
        ck("T2 错会话不取他端 bundle", latest_bundle("none", root) is None)
        body = "🧾 TSL 机械核验 v0.11.16\n├─ L0 接入态 ✅做到\n🔏 TSL-stamp deadbeef\n📌 归因总览：本窗口✅=L0"
        art = {"round_id": "b1", "session_id": "s1", "bundle_id": "b1", "since": "2026-11-29 13:00",
               "stamp": "deadbeef", "stdout_sha256": sha256_text(body), "tree_sha256": "cafebabe",
               "full_stdout": body, "created_at": now}
        p = os.path.join(root, ARTIFACT_NAME)
        atomic_write_json(p, art)
        ck("T3 原子 artifact 往返", load_round(p)["bundle_id"] == "b1")
        ck("T4 标准 block 通过", validate_reply(fenced_block(body), art, "s1", "b1")[0])
        ck("T5 错 bundle 拒绝", not validate_reply(fenced_block(body), art, "s1", "b2")[0])
        ck("T6 改一字拒绝", not validate_reply(fenced_block(body.replace("L0", "L1", 1)), art, "s1", "b1")[0])
        ck("T7 双 block 拒绝", not validate_reply(fenced_block(body) + "\n" + fenced_block(body), art, "s1", "b1")[0])
        ck("T8 裸树拒绝", not validate_reply(body, art, "s1", "b1")[0])
        ck("T9 哈希篡改拒绝", not validate_artifact({**art, "stdout_sha256": "00000000"}, "s1", "b1")[0])
        tp = os.path.join(td, "transcript.jsonl")
        with open(tp, "w", encoding="utf-8") as f:
            f.write(json.dumps({"role": "user", "content": "旧问题"}) + "\n")
            f.write(json.dumps({"role": "assistant", "content": "旧回复 TSL-stamp old"}) + "\n")
            f.write(json.dumps({"role": "user", "content": "新问题"}) + "\n")
            f.write(json.dumps({"role": "assistant", "content": fenced_block(body)}) + "\n")
        rt = round_text_from_transcript(tp)
        ck("T10 只取最后 user 后回复", "旧回复" not in rt and "deadbeef" in rt)
        p1, p2 = round_path(root, "s1"), round_path(root, "s2")
        ck("T11 双会话 round 分文件", p1 != p2 and p1.endswith("tsl_round.s1.json") and p2.endswith("tsl_round.s2.json"))
        ck("T12 无 session 仍落 legacy", round_path(root).endswith(ARTIFACT_NAME))
    finally:
        import shutil
        shutil.rmtree(td, ignore_errors=True)
    print("自测 %d/%d" % (ok, ok + bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(_selftest())
    print(VERSION)
