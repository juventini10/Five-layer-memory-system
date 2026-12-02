#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.3
"""tsl_relay_ready.py — TSL relay 前置验章与唯一代码框出口。

v0.3（2026-11-29·Qoder CN）：
- 识别 `.qoder-cn`，只读本端 tsl_round.json，⛔不再回退 WorkBuddy 树。
- 支持 --emit-block，验章后只输出 fenced text block。
- 支持 --session/--bundle，拒绝错会话、错 round。
- 保留 WB/Desktop 旧载体与 --code-block 兼容。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import os
import re
import shutil
import sys
import tempfile

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import tsl_round as tr

MARK = "【TSL 上回合核验树"


def _default_tree():
    explicit = os.environ.get("TSL_RELAY_TREE")
    if explicit:
        return explicit
    root = tr.config_root()
    if os.path.basename(os.path.normpath(root)) == ".qoder-cn":
        return tr.round_path(root)
    if os.path.basename(os.path.normpath(root)) == ".qoder":
        return os.path.join(tr.cache_root(root), "last_tree.txt")
    return os.path.join(root, "tsl_last_tree.md")


TREE = _default_tree()
STAMPS = os.environ.get("TSL_RELAY_STAMPS") or os.path.join(HOME, ".cache", "tsl_verify", "stamps.log")
TREES_DIR = os.environ.get("TSL_RELAY_TREES") or os.path.join(HOME, ".cache", "tsl_verify", "trees")


def read_tree(path):
    try:
        raw = open(path, encoding="utf-8").read()
    except OSError:
        return None, None, "权威树文件不存在: %s" % path
    if path.endswith(".json") or raw.lstrip().startswith("{"):
        art = tr.load_round(path)
        ok, err = tr.validate_artifact(art)
        if not ok:
            return None, None, err
        return str(art["full_stdout"]), str(art["stamp"]), None
    lines = raw.splitlines()
    m = re.search(r"stamp=([0-9a-f]{8})", lines[0] if lines else "")
    if not m:
        m = re.search(r"🔏\s*TSL-stamp\s+([0-9a-f]{8})", raw)
    if not m:
        return None, None, "权威树无 stamp"
    stamp = m.group(1)
    idx = next((i for i, l in enumerate(lines) if l.startswith(MARK)), None)
    if idx is not None:
        return "\n".join(lines[idx:]), stamp, None
    if "🧾 TSL 机械核验" in raw or "├─ L0" in raw:
        return raw.strip(), stamp, None
    return None, stamp, "权威树无 relay 标记行且非 TSL stdout"


def verify(stamp, stamps_p, trees_dir):
    try:
        in_log = stamp in open(stamps_p, encoding="utf-8").read()
    except OSError:
        in_log = False
    has_tree = os.path.isfile(os.path.join(trees_dir, stamp + ".txt"))
    if in_log and has_tree:
        return True, "stamp 双证：stamps.log 命中 + trees/%s.txt 在盘" % stamp
    if in_log:
        return True, "stamp 单证：stamps.log 命中（钩子主判据）"
    if has_tree:
        return True, "stamp 单证：trees/%s.txt 在盘（v1.5 自跑树路径）"
    return False, "❌ stamp %s 无落账证据：stamps.log 零命中且 trees/ 无文件（手绘/假账）" % stamp


def render(body, why, code_block=False, emit_only=False):
    if emit_only:
        return tr.fenced_block(body)
    head = "【验章通过】%s\n=== 以下逐行原样 relay，⛔不得改写压缩 ===" % why
    if code_block:
        return head + "\n" + tr.fenced_block(body)
    return head + "\n" + body


def _selftest():
    tmp = tempfile.mkdtemp(prefix="tslrelay_")
    ok = bad = 0
    def ck(n, c):
        nonlocal ok, bad
        print(("  ✅ " if c else "  ❌ ") + n); ok += int(c); bad += int(not c)
    try:
        root = os.path.join(tmp, ".qoder-cn")
        os.makedirs(root)
        body = "🧾 TSL 机械核验 v0.11.16\n├─ L0 接入态 ✅做到\n🔏 TSL-stamp deadbeef\n"
        art = {"round_id": "b1", "session_id": "s1", "bundle_id": "b1", "since": "2026-11-29 13:00",
               "stamp": "deadbeef", "stdout_sha256": tr.sha256_text(body), "tree_sha256": "cafebabe",
               "full_stdout": body, "created_at": "2026-11-29T13:00:00"}
        rp = tr.round_path(root)
        tr.atomic_write_json(rp, art)
        old = os.environ.get("DOENGLINGZ_CONFIG_DIR")
        os.environ["DOENGLINGZ_CONFIG_DIR"] = root
        try:
            ck("T0 Qoder CN 默认只读本端 round artifact", _default_tree() == rp)
        finally:
            if old is None: os.environ.pop("DOENGLINGZ_CONFIG_DIR", None)
            else: os.environ["DOENGLINGZ_CONFIG_DIR"] = old
        b, s, e = read_tree(rp)
        ck("T1 round artifact 读取", e is None and s == "deadbeef" and b == body)
        ck("T2 emit-block 只输出代码框", render(body, "fixture", emit_only=True) == tr.fenced_block(body))
        ck("T3 错 session 拒绝", not tr.validate_artifact(art, "s2", "b1")[0])
        ck("T4 错 bundle 拒绝", not tr.validate_artifact(art, "s1", "b2")[0])
        tree = os.path.join(tmp, "tree.md")
        open(tree, "w", encoding="utf-8").write(
            "<!-- tsl_tree since=2026-11-29 13:00 stamp=deadbeef -->\n" + MARK + " · 测试\n\n" + body)
        sl = os.path.join(tmp, "stamps.log"); td = os.path.join(tmp, "trees"); os.makedirs(td)
        ck("T5 双无不可 relay", not verify("deadbeef", sl, td)[0])
        open(sl, "w", encoding="utf-8").write("x\tdeadbeef\n")
        ck("T6 stamps.log 单证可 relay", verify("deadbeef", sl, td)[0])
        os.remove(sl); open(os.path.join(td, "deadbeef.txt"), "w").write("x")
        ck("T7 trees 单证可 relay", verify("deadbeef", sl, td)[0])
        raw = "🧾 TSL 机械核验\n├─ L0 ✅\n🔏 TSL-stamp deadbeef\n"
        rawp = os.path.join(tmp, "raw.txt"); open(rawp, "w", encoding="utf-8").write(raw)
        b3, s3, e3 = read_tree(rawp)
        ck("T8 原始 stdout 载体兼容", e3 is None and s3 == "deadbeef" and b3 == raw.strip())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("自测 %d/%d" % (ok, ok + bad))
    return 0 if bad == 0 else 1


def main():
    if "--selftest" in sys.argv:
        return _selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="")
    ap.add_argument("--session", default="")
    ap.add_argument("--bundle", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--code-block", action="store_true")
    ap.add_argument("--emit-block", action="store_true")
    a = ap.parse_args()
    if not a.tree:
        root = tr.config_root()
        if os.path.basename(os.path.normpath(root)) == ".qoder-cn":
            # 2026-11-30 并发根治：round 按 session 分文件，有 session 时优先读本会话。
            a.tree = tr.round_path(root, a.session) if a.session else TREE
        else:
            a.tree = TREE
    body, stamp, err = read_tree(a.tree)
    if err:
        print(err); return 1
    if a.tree.endswith(".json"):
        art = tr.load_round(a.tree)
        ok, why = tr.validate_artifact(art, a.session, a.bundle)
        if not ok:
            print(why); return 1
        if a.check:
            print("✅ 可 relay " + why); return 0
        print(render(body, why or "round artifact 验章通过", emit_only=a.emit_block or a.code_block))
        return 0
    ok, why = verify(stamp, STAMPS, TREES_DIR)
    if a.check:
        print(("✅ 可 relay " if ok else "") + why); return 0 if ok else 1
    if not ok:
        print(why); return 1
    print(render(body, why, code_block=a.code_block, emit_only=a.emit_block))
    return 0


if __name__ == "__main__":
    sys.exit(main())
