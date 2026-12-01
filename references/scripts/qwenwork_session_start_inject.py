#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qwenwork_session_start_inject.py — Qwen Work（千问办公）端 SessionStart 钩子：注入 K2 恒驻核。

═══ 为什么有这个件 ═══
数字分身（童灵）的「恒驻核」= K2 core_slice（L1 全量 + 运行时注入声明）+ L6 反向约束层。
规格书真源 = 数字分身/童灵·人格规格书.md；切片产物 = k2_slice_generator.py 从规格书单向蒸馏，
落 数字分身/K2切片蒸馏/slices/。**⛔禁止手抄进 USER.md**（WB 端 USER.md 里那段是生成器产物·
禁手抄·规格书更新须重跑生成器整段替换）——本件直接读切片产物，天然免漂移。

═══ 契约依据（本端 runtime 实测源码·非他端外推）═══
证据 = /Applications/QwenWorkCN.app/.../qoder-worker-runtime.obf.mjs
  · stdout→模型白名单  RAo = new Set(["SessionStart","UserPromptSubmit"])
  · hook_success→user 消息白名单 $5l = new Set(["SessionStart","UserPromptSubmit",...])
  · hook_output→user 消息白名单  _5l = new Set(["SessionStart","Setup","UserPromptSubmit",...])
  · 命令钩子裸文本 stdout（不以 "{" / '"' 开头）→ {decision:"allow", stdoutContent:raw}
    ⇒ **本件无需 JSON 信封，print 纯文本即可进模型上下文**。
  · 多钩子 stdout 是**拼接**语义（mergeWithOrDecision: o.join("\n")）⇒ 不覆盖、可共存。

═══ 设计纪律 ═══
  · 形态构造权归单一真源 hook_protocol（argv --hook-protocol=text 最高优先）；本件不自造 envelope。
  · fail-open：任何异常都收敛成 exit 0 零输出——钩子崩了绝不阻断会话（守卫编写规范原则1/2）。
  · 只读切片产物，⛔不改规格书、⛔不改切片、⛔不写用户档案（除本端运行台账）。
  · 留痕：每次派发 append 一行到本端台账（⛔只记键名/长度/哈希·不落正文·隐私红线）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import hashlib
import json
import os
import pathlib
import sys
import time

__version__ = "v1.2"   # v1.2 记忆中心根改为上溯解析（⛔去硬编码目录名·包内/作者态通用）

# ── 记忆中心根解析（包内/作者态通用·⛔不硬编码任何目录名）──
#   包内落点 = <MC>/脚本中心/ → 上溯即得 MC；作者态落点 = <MC>/脚本中心/分身/ → 上溯亦得 MC。
#   env 缝 DONGLINGZ_SLICES_DIR 优先（守卫夹具可指向空目录）。
def _find_mc(start=None):
    d = pathlib.Path(start or os.path.dirname(os.path.abspath(__file__))).resolve()
    for _ in range(6):
        if (d / "数字分身" / "K2切片蒸馏" / "slices").is_dir():
            return d
        if d.parent == d:
            break
        d = d.parent
    return None


_MC_ROOT = _find_mc()
SLICES_DIR = (os.environ.get("DONGLINGZ_SLICES_DIR")
              or (str(_MC_ROOT / "数字分身" / "K2切片蒸馏" / "slices") if _MC_ROOT else ""))
SSOT_SPEC = (str(_MC_ROOT / "数字分身" / "童灵·人格规格书.md") if _MC_ROOT else "")

# 恒驻核两件：core_slice（注入声明+L1）必注；L6 反向约束层必注
CORE_FILES = ("core_slice.md", "L6_反向约束.md")

# 「每会话首轮」模式的落点标记目录（会话 id → 已注入）
MARK_DIR = os.path.expanduser("~/.qwenworkcn/state/qwenwork_core_injected")

# 本端运行台账（本端根下·⛔不写共享档案）
LEDGER = os.path.expanduser("~/.qwenworkcn/logs/runtime/qwenwork_session_start.jsonl")
MAX_LEDGER_LINES = 2000

# 注入形态上限（字节）——超限截断并标注，避免单块撑爆上下文
MAX_BLOCK_BYTES = 24000

HDR_CORE = "【童灵·K2 恒驻核（core_slice·L1 全量 + 运行时注入声明）｜本端 Qwen Work 🐙】"
HDR_L6 = "【童灵·L6 反向约束层（SHADOW + 自我状态·对抗性重注）｜本端 Qwen Work 🐙】"


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def _trim(text, limit=MAX_BLOCK_BYTES):
    if len(text.encode("utf-8")) <= limit:
        return text
    # 按字节安全截断（不切碎 UTF-8 字符）
    b = text.encode("utf-8")[:limit]
    return b.decode("utf-8", errors="ignore") + "\n…（本块超出单块预算已截断）"


def _ledger(rec):
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        lines = []
        if os.path.exists(LEDGER):
            with open(LEDGER, encoding="utf-8") as f:
                lines = f.readlines()
        if len(lines) >= MAX_LEDGER_LINES:
            lines = lines[-MAX_LEDGER_LINES // 2:]
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _emit(body):
    """输出形态委托 hook_protocol 单一真源；真源不可用时回落裸文本（本端 text 形态）。"""
    if not body.strip():
        return
    hp = None
    for cand in (os.path.dirname(os.path.abspath(__file__)),
                 os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))):
        if cand and cand not in sys.path:
            sys.path.insert(0, cand)
    try:
        import hook_protocol as hp  # noqa
    except Exception:
        hp = None
    if hp is not None:
        try:
            hp.emit(body, payload={"hook_event_name": "SessionStart"},
                    argv=sys.argv[1:], event="SessionStart",
                    script="qwenwork_session_start_inject.py")
            return
        except Exception:
            pass
    sys.stdout.write(body)


def _already_injected(session_id):
    """该会话是否已注入过恒驻核（每会话首轮模式用）。"""
    if not session_id:
        return False
    try:
        safe = "".join(c if (c.isalnum() or c in "-_") else "_" for c in str(session_id))[:120]
        return os.path.exists(os.path.join(MARK_DIR, safe))
    except Exception:
        return False


def _mark_injected(session_id):
    if not session_id:
        return
    try:
        os.makedirs(MARK_DIR, exist_ok=True)
        safe = "".join(c if (c.isalnum() or c in "-_") else "_" for c in str(session_id))[:120]
        with open(os.path.join(MARK_DIR, safe), "w", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S"))
    except Exception:
        pass


def main():
    payload = {}
    raw = ""
    try:
        raw = sys.stdin.read()
        if raw.strip():
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {}
    except Exception:
        payload = {}

    # 模式：session-start（默认·SessionStart 事件）/ once-per-session（UPS 侧兜底）
    # ⚠️ 为什么要有兜底：本端宿主 runtime 的 SessionStart 只在 thread-session / ACP 两条路上触发；
    #    bare headless 路由**不一定触发** ⇒ 恒驻核有落空风险。
    #    双通道兜底＝SessionStart 主路 + UPS 侧「每会话首轮」补路，任一生效即恒驻核在场，
    #    且「每会话首轮」保证**不会每轮重复注入**（12.7KB 每轮灌上下文＝上下文膨胀且违反单开口律）。
    mode = "session-start"
    if "--mode" in sys.argv:
        i = sys.argv.index("--mode")
        if i + 1 < len(sys.argv):
            mode = sys.argv[i + 1].strip()
    session_id = str(payload.get("session_id") or "").strip()
    transcript_path = str(payload.get("transcript_path") or "")

    # 来源判据（三值·⛔不可二元）：
    #   guard_probe＝守卫自测跑（env 置位）
    #   app       ＝宿主 App 真实派发（transcript_path 落在本端宿主 transcript 目录下·唯一宿主特征）
    #   manual    ＝人手/脚本直跑（无宿主 transcript 特征）
    # ⚠️ 二值判据（「非守卫即宿主」）会把人工直跑误读成宿主在派发＝假绿同族（2026-11-30 自曝二次）。
    if os.environ.get("QWENWORK_GUARD_PROBE"):
        caller = "guard_probe"
    elif transcript_path and os.path.expanduser("~/.qwenworkcn/logs/hooks/") in transcript_path:
        caller = "app"
    else:
        caller = "manual"

    if mode == "once-per-session":
        if _already_injected(session_id):
            _ledger({"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                     "script": "qwenwork_session_start_inject.py", "version": __version__,
                     "mode": mode, "caller": caller,
                     "event": payload.get("hook_event_name"), "session_id": session_id,
                     "transcript_path": transcript_path,
                     "stdin_len": len(raw), "skipped": "already_injected", "bytes": 0})
            return 0

    blocks = []
    missing = []
    total = 0
    for name in CORE_FILES:
        path = os.path.join(SLICES_DIR, name)
        text = _read(path)
        if not text.strip():
            missing.append(name)
            continue
        hdr = HDR_CORE if name.startswith("core_slice") else HDR_L6
        block = hdr + "\n" + _trim(text.strip())
        blocks.append(block)
        total += len(block.encode("utf-8"))

    _ledger({
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "script": "qwenwork_session_start_inject.py",
        "version": __version__,
        "mode": mode,
        "event": payload.get("hook_event_name"),
        "session_id": session_id,
        "transcript_path": transcript_path,
        # 来源标记：⛔守卫自测跑（env 置位）与宿主真实派发必须可区分——
        # 否则「守卫自己触发的记录」会被误读成「宿主在派发」＝假绿同族（2026-11-30 自曝）。
        "caller": caller,
        "stdin_len": len(raw),
        "slices_dir": SLICES_DIR,
        "blocks": len(blocks),
        "missing": missing,
        "bytes": total,
        "spec_exists": os.path.exists(SSOT_SPEC),
    })

    if missing:
        # 切片缺失 ⇒ 不注空壳（⛔不伪造恒驻核），但也不阻断会话
        sys.stderr.write("[qwenwork_session_start] 切片缺失：%s\n" % ",".join(missing))
        return 0

    if mode == "once-per-session":
        _mark_injected(session_id)

    _emit("\n\n".join(blocks) + "\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # fail-open：钩子自身崩了绝不阻断会话
        try:
            sys.stderr.write("[qwenwork_session_start] fail-open: %s: %s\n"
                             % (type(e).__name__, e))
        except Exception:
            pass
        sys.exit(0)
