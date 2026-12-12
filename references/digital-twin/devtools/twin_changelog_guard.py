#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/分身/twin_changelog_guard.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
# version: v0.1
"""twin_changelog_guard.py —— 童灵规格书↔CHANGELOG 同步守卫

🔴 立脚本原因（2026-08-29 你提出"更新信息应集中到更新文件"）：
  版本记录与机制说明外置到 `数字分身/CHANGELOG.md` 后，引入**新风险**：
  改了规格书却没更新 CHANGELOG = 另一处文档与实盘脱钩（同源漂移病）。

判据（两条，任一命中即提示）：
  1. 规格书 mtime **晚于** CHANGELOG mtime（超过容忍窗口）→ 改了正文没记变更
  2. 规格书内容 hash 与上次记录不同 → 正文实质变化，须在 CHANGELOG 留痕

契约：--check(JSON,含 alarm) / --report / --selfcheck / --baseline（写入基线）
⛔ 提示级（alarm 恒 false）——同 vision_gate：提醒别漏，不拦交付。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import re
import json
import hashlib
import tempfile
from datetime import datetime

BASE = os.path.expanduser("[记忆共享中心]/数字分身")
SPEC = os.path.join(BASE, "童灵·人格规格书.md")
CHG = os.path.join(BASE, "CHANGELOG.md")
def _state_path():
    """状态文件落点随系统临时目录走（tempfile.gettempdir()·v0.2 跨端归一·2026-12-12 WB端反馈#8）。
    旧硬编码 POSIX 路径在 Windows 解析为当前盘根 tmp——状态换盘即丢、盘根不可写时静默失败。
    Mac 行为变化说明：gettempdir() 在 macOS 返回 var/folders 临时区，旧落点的基线态首跑
    会记一次 sha 变化（提示级 alarm 恒 false·可接受漂移）。"""
    return os.path.join(tempfile.gettempdir(), "twin_changelog_state.json")
TOLERATE_SEC = 300  # 5 分钟内视为同批修改，不算漂移


def beat(mark=True):
    pass


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def mtime(p):
    return os.path.getmtime(p) if os.path.exists(p) else 0.0


def last_change_date():
    """CHANGELOG 里最近一次 ## YYYY-MM-DD 标题"""
    if not os.path.exists(CHG):
        return None
    txt = open(CHG, encoding="utf-8").read()
    ds = re.findall(r"^## (\d{4}-\d{2}-\d{2})", txt, re.M)
    return max(ds) if ds else None


def check():
    if not os.path.exists(SPEC):
        return {"error": "规格书不存在"}
    if not os.path.exists(CHG):
        return {"drift": True, "reason": "CHANGELOG.md 不存在（外置后未建立）"}
    d = mtime(SPEC) - mtime(CHG)
    h = sha(SPEC)
    prev = None
    if os.path.exists(_state_path()):
        try:
            prev = json.load(open(_state_path(), encoding="utf-8")).get("sha")
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "spec_mtime": round(mtime(SPEC), 1),
        "changelog_mtime": round(mtime(CHG), 1),
        "spec_newer_by_sec": round(d, 1),
        "time_drift": d > TOLERATE_SEC,
        "sha": h,
        "sha_changed": bool(prev and prev != h),
        "last_change_date": last_change_date(),
        "drift": (d > TOLERATE_SEC) or bool(prev and prev != h),
    }


def mode_check():
    r = check()
    r["alarm"] = False  # 提示级
    if r.get("drift"):
        r["reminder"] = ("⚠️ 规格书已变更但 CHANGELOG 未同步——补一条 `## YYYY-MM-DD` 变更记录"
                         "（外置后新引入的漂移风险，靠本守卫兜底）")
    else:
        r["reminder"] = None
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def mode_selftest():
    """--selftest（v0.2·2026-12-12 /tmp 归一配套·三向：环境重定向/真实落盘/静态断言）"""
    import tempfile as _tf
    results = []

    def ck(name, cond):
        results.append((name, bool(cond)))
        print(("  ✅ " if cond else "  ❌ ") + name)

    _d = _tf.mkdtemp(prefix="tcg_st_")
    _saved = {k: os.environ.get(k) for k in ("TMPDIR", "TEMP", "TMP")}
    _old_td = _tf.tempdir
    try:
        for k in _saved:
            os.environ[k] = _d
        _tf.tempdir = None
        ck("T1 重置 tempfile.tempdir + 设 TEMP/TMP/TMPDIR 后状态路径随临时目录走（不落盘根）",
           _state_path().startswith(_d) and not _state_path().startswith(os.sep + "tmp"))
        json.dump({"sha": "probe"}, open(_state_path(), "w", encoding="utf-8"))
        ck("T2 状态文件真实落盘于重定向临时目录", os.path.isfile(_state_path()))
    finally:
        for k, v in _saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        _tf.tempdir = _old_td
    # ③ 静态断言：本件运行面无未声明 /tmp 字面量（注释行豁免）
    _src = open(os.path.abspath(__file__), encoding="utf-8").read()
    _pat = "/" + "tmp/"  # 拼装避免自指：本行源码不得含连续字面量（否则 T3 抓自己）
    _hits = [ln for ln in _src.split("\n")
             if _pat in ln and not ln.strip().startswith("#")]
    ck("T3 静态扫描断言：运行面（非注释行）无未声明 /tmp 字面量", len(_hits) == 0)
    if _hits:
        for h in _hits[:3]:
            print("     未声明命中: %s" % h.strip()[:80])
    _npass = sum(1 for _, ok in results if ok)
    print("[twin_changelog_guard self-test] %d/%d 通过" % (_npass, len(results)))
    return 0 if _npass == len(results) else 1


def mode_baseline():
    json.dump({"sha": sha(SPEC), "ts": datetime.now().isoformat(timespec="seconds")},
              open(_state_path(), "w", encoding="utf-8"))
    print(json.dumps({"ok": True, "baseline": sha(SPEC)}, ensure_ascii=False))
    return 0


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        return mode_selftest()
    if "--selfcheck" in a:
        print(f"规格书: {SPEC} {'✅' if os.path.exists(SPEC) else '❌'}")
        print(f"CHANGELOG: {CHG} {'✅' if os.path.exists(CHG) else '❌'}")
        print("用法: twin_changelog_guard.py [--check|--report|--selfcheck|--baseline]")
        return 0
    if "--baseline" in a:
        sys.exit(mode_baseline())
    sys.exit(mode_check())


if __name__ == "__main__":
    raise SystemExit(main())
