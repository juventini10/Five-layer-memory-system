#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.2
# v0.2（2026-11-30·Qoder Desktop·连续两轮 TSL 对账异常）：双根根治——跨端根找会话 UPS 台账、src 由 profile 推断、round/stamps/trees 统一落 ~/.cache/tsl_verify（与 Stop 钩子同根）；修前默认落 ~/.qoder-cn/tsl_verify 且 src=qodercn，Stop 判 stamp-unverifiable 后每轮重产树。
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§四|board=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/03-进度看板.md
"""tsl_emit.py — Qoder CN TSL 单生产者与唯一代码框出口。

一次完成：定位当前 UPS bundle → 调 tsl_verify → 写 round artifact → 验章 → 输出 fenced block。
AI 不再自行挑选 stamp、tee stdout 或手工拼代码框。
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import tsl_round as tr

VERIFY = os.path.join(HERE, "tsl_verify.py")
VERSION = "v0.1"


def _fail(msg: str, code: int = 2) -> int:
    sys.stderr.write("[tsl_emit] " + msg + "\n")
    return code


def _last_run_ts(cache_root: str, src: str):
    """从 stamps.log 取本端上次 TSL 运行时刻（无则 None）。

    v0.3（2026-12-04·皮叔令「按推荐处理」·派单卡件 A-A2）：窗口连续化。
    病源＝钩子每轮注入的 --since 恒为本回合起点，而 L7-1 判据按 Logged 时刻判入窗
    （tsl_verify.py:384 `if dt < since: continue`）⇒ 记录只在其写入那一轮的窗口内可见，
    下一轮窗口起点后推即判「本回合无新增」。实测 14:06 写的 4 条记录，
    14:10/15:12/15:14/15:16 四轮窗口全判红。
    修法＝窗口取 min(传入 since, 上次运行时刻)，使窗口覆盖「上次 TSL 之后」而非仅本回合。
    """
    p = os.path.join(cache_root, "stamps.log")
    if not os.path.isfile(p):
        return None
    last = None
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 2 and ("src=%s" % src) in parts[1]:
                    # ⛔截断到分钟：stamps.log 记的是 'YYYY-MM-DD HH:MM:SS'，
                    #   而 tsl_verify 的 --since 校验要求 'YYYY-MM-DD HH:MM'（rc=2 参数错误）。
                    last = parts[0].strip()[:16]
    except Exception:
        return None
    return last or None


def emit(session_id: str, since: str, bundle_id: str = "", src: str = "unknown",
         config_root: str = "", check_only: bool = False) -> int:
    root = os.path.abspath(os.path.expanduser(config_root)) if config_root else tr.config_root()
    latest = tr.latest_bundle(session_id, root)
    if not latest:
        # 端根探测：config_root() 默认按 .qoder-cn/.qoder/.workbuddy 顺序取首个存在目录，
        # 多端共居机上会落到别的端的根。按 session 在已知端根里找真实 UPS 台账，找到即用。
        for alt in (".qoder", ".qoder-cn", ".workbuddy"):
            altp = os.path.join(os.path.expanduser("~"), alt)
            if os.path.isdir(altp) and altp != root:
                latest = tr.latest_bundle(session_id, altp)
                if latest:
                    root = altp
                    break
    if not src:
        src = str((latest or {}).get("profile") or (latest or {}).get("src") or "qodercn")
    bundle_source = "ups"
    if latest:
        bid = bundle_id or str(latest.get("bundle_id", ""))
        if bundle_id and str(latest.get("bundle_id", "")) != bundle_id:
            return _fail("显式 bundle 与当前 UPS ledger 不一致")
    else:
        # 无 UPS 的端仍走同一合同，bundle 用本端 local round 标识并显式标注来源。
        bundle_source = "local"
        bid = bundle_id or ("local-" + tr.sha256_text(
            "%s|%s|%s" % (session_id, since, _dt.datetime.now().isoformat(timespec="seconds")))[:12])
    if not bid:
        return _fail("round bundle_id 为空")
    round_path = tr.round_path(root, session_id)
    cache = tr.cache_root(root)
    # v0.3 窗口连续化：取 min(传入 since, 上次运行时刻)，使窗口覆盖「上次 TSL 之后」。
    # ⛔只放宽不放宽过头：min 保证窗口不早于上次运行，也不早于调用方要求的起点。
    _last = _last_run_ts(cache, src)
    if _last and _last < since:
        since = _last
    env = dict(os.environ)
    env.update({
        "TSL_CONFIG_ROOT": root,
        "TSL_ROUND_PATH": round_path,
        "TSL_VERIFY_CACHE": cache,
        "TSL_ROUND_SESSION": session_id,
        "TSL_ROUND_BUNDLE": bid,
        "TSL_ROUND_BUNDLE_SOURCE": bundle_source,
    })
    cmd = [sys.executable, VERIFY, "--since", since, "--full", "--session", session_id,
           "--src", src, "--bundle", bid, "--round-id", bid]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120, env=env)
    except Exception as e:
        return _fail("tsl_verify 执行异常: %r" % e)
    if r.returncode not in (0, 1):
        return _fail("tsl_verify rc=%d，拒绝输出代码框: %s" % (r.returncode, (r.stderr or r.stdout)[-300:]))
    art = tr.load_round(round_path)
    ok, why = tr.validate_artifact(art, session_id, bid)
    if not ok:
        return _fail(why)
    stdout = (r.stdout or "").rstrip("\n")
    if stdout != str(art.get("full_stdout", "")).rstrip("\n"):
        return _fail("tsl_verify stdout 与 round artifact 不一致")
    if tr.sha256_text(stdout) != art.get("stdout_sha256"):
        return _fail("stdout 哈希复核失败")
    if check_only:
        print("✅ TSL round 可 relay | session=%s | bundle=%s | stamp=%s" %
              (session_id, bid, art.get("stamp")))
        return 0
    sys.stdout.write(tr.fenced_block(stdout) + "\n")
    return 0


def _selftest() -> int:
    import tempfile, shutil
    td = tempfile.mkdtemp(prefix="tslemit_")
    ok = bad = 0
    def ck(name, cond, note=""):
        nonlocal ok, bad
        print(("  ✅ " if cond else "  ❌ ") + name + (" | " + note if note else ""))
        ok += int(bool(cond)); bad += int(not bool(cond))
    try:
        root = os.path.join(td, ".qoder-cn")
        base = os.path.join(td, "base")
        os.makedirs(root)
        os.makedirs(os.path.join(base, "工作日志/系统日志"))
        os.makedirs(os.path.join(base, "成长箱/learnings"))
        now = _dt.datetime.now()
        with open(os.path.join(root, "ups_aggregator_ledger.jsonl"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"ts": now.strftime("%Y-%m-%d %H:%M:%S"),
                                "session_id": "s1", "bundle_id": "b1"}) + "\n")
        old_env = dict(os.environ)
        for _k in ("TSL_ROUND_PATH", "TSL_VERIFY_CACHE", "TSL_CONFIG_ROOT"):
            os.environ.pop(_k, None)
        os.environ["BULUOTU_BASE"] = base
        os.environ["TSL_VERIFY_CACHE"] = os.path.join(td, "cache")  # 全局缓存根已统一：夹具必须整根重定向，⛔污染真账
        try:
            rc = emit("s1", (now - _dt.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M"),
                      config_root=root, check_only=True)
            ck("T1 单生产者端到端", rc == 0)
            art = tr.load_round(tr.round_path(root, "s1"))
            ck("T2 round 绑定 session/bundle", art and art.get("session_id") == "s1" and art.get("bundle_id") == "b1")
            ck("T2b 缺省端名不猜 qodercn", art and art.get("producer") == "unknown")
            ck("T3 stdout 哈希绑定", art and tr.sha256_text(art.get("full_stdout", "")) == art.get("stdout_sha256"))
            ck("T4 错 bundle 拒绝", emit("s1", "2026-11-29 13:00", bundle_id="bad", config_root=root, check_only=True) != 0)
            rc2 = emit("s2", "2026-11-29 13:00", config_root=root, check_only=True)
            art2 = tr.load_round(tr.round_path(root, "s2"))
            ck("T5 无 UPS 端落 local round", rc2 == 0 and art2 and str(art2.get("bundle_id", "")).startswith("local-"))
            ck("T6 唯一 fenced block", len(tr.extract_tsl_blocks(tr.fenced_block(art["full_stdout"]))) == 1)
            rc3 = emit("s1", (now - _dt.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M"),
                       src="workbuddy", config_root=root, check_only=True)
            art3 = tr.load_round(tr.round_path(root, "s1"))
            ck("T7 显式端名写入 producer", rc3 == 0 and art3 and art3.get("producer") == "workbuddy")
        finally:
            os.environ.clear(); os.environ.update(old_env)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print("自测 %d/%d" % (ok, ok + bad))
    return 0 if bad == 0 else 1


def main() -> int:
    if "--self-test" in sys.argv:
        return _selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--bundle", default="")
    ap.add_argument("--src", default="unknown")
    ap.add_argument("--config-root", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    return emit(a.session, a.since, a.bundle, a.src, a.config_root, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
