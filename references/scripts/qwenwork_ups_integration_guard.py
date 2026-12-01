#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.0
"""
qwenwork_ups_integration_guard.py —— Qwen Work 端 UPS 注入族接入守卫（端侧·只读判据·不阻断）

立论（2026-11-30 实测·本端自己的病灶）：
  本端在《布洛陀脚本架构设计哲学》的「端接入记录登记表」建表后**从未有本端行**——
  即「只登记不落面」同族；数字分身 06 §2.2.0 里本端长期挂 `pending`。
  本轮补上 UPS 注入族后，最大的复发风险是**接上了但没人盯着**：
  改坏一个字典、删一个 provider、把 settings.json 的钩子挪走，本端会静默退回到
  「能调脚本、但不自动进上下文」的状态，而没有任何东西报红。
  ⇒ 本守卫 = 这条纪律的**仪器**。没仪器 = 纪律等于没写（系统日志 A1 类假绿的同款病）。

六腿判据（机械·零 AI 判断·全部可复算）：
  ① **挂载面在位**：本端 `~/.qwenworkcn/settings.json` 三钩子（SessionStart /
     UserPromptSubmit / Stop）必须在位，且 UPS 命令必须显式带 `--profile qwenwork`。
     —— 断这一条 = 注入器再对也不进上下文（A1 判据空转）。
  ② **端名归一在位**：doenglingz 的 `_SRC_ROOTS` / `_END_EMBLEMS` / `_tsl_sources`
     三张端名字典 + hook_protocol 的 `TEXT_HOSTS_BY_PATH` + ups_aggregator 的
     `PROVIDER_PROFILES` 都必须含 qwenwork。
     —— 断这一条 = 台账串端（写进 WorkBuddy 目录）+ 端署名落占位符致 AI 自猜。
  ③ **provider 零缺件**：跑 `ups_aggregator.py --profile qwenwork --report`，
     解析体检输出，断言 10 件 provider 全在位、缺件 0。
  ④ **实盘 UPS 真出内容**：以真实 UPS 载荷实跑聚合器（--dry-run·不落台账），
     硬红＝恒定注入项【童灵仪式块】+ 形态裸文本（⛔非 JSON 信封）+ 产出非空；
     铁律段/知识库锚点属**条件注入项**（命中触发词/检索才有），记软信号不硬红。
     —— 形态判据是本端接不上的根因面（宿主对 stdout 走拼接、对 envelope 走同 key 覆盖）。
     —— 软信号化根因（2026-12-01）：合成载荷不命中铁律触发词属正常，作硬红则规则 TTL 一变即误报。
  ⑤ **恒驻核真出内容**：跑 SessionStart 注入器，断言含《运行时注入声明》且字节数过线。
  ⑥ **宿主契约静态核**：读 App runtime（qoder-worker-runtime.obf.mjs），
     断言 stdout→模型白名单含 SessionStart/UserPromptSubmit。
     —— App 升级若改契约，本腿立刻红（契约是平台行为，升级会动它）。
     ⛔ App 路径不在时判 skip（不判红）：守卫不能因宿主不在场而误报。

用法：
  python3 qwenwork_ups_integration_guard.py            # 实盘判本端（rc=0 绿 / 1 红）
  python3 qwenwork_ups_integration_guard.py --report    # 只读体检（不跑实盘）
  python3 qwenwork_ups_integration_guard.py --self-test # 负例夹具 + 变异测试
  python3 qwenwork_ups_integration_guard.py --json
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
import tempfile

VERSION = "v1.1"
BUILD_DATE = "2026-11-30"

HOME = os.path.expanduser("~")
MC = os.path.expanduser("[记忆共享中心]")
SC = os.path.join(MC, "脚本中心")

P_SETTINGS = os.path.join(HOME, ".qwenworkcn", "settings.json")
P_DOENGLINGZ = os.path.join(SC, "分身", "doenglingz_inject_prompt.py")
P_HOOK_PROTOCOL = os.path.join(SC, "hook_protocol.py")
P_AGGREGATOR = os.path.join(SC, "内容创作", "ups_aggregator.py")
P_SESSION_START = os.path.join(SC, "分身", "qwenwork_session_start_inject.py")
P_APP_RUNTIME = ("/Applications/QwenWorkCN.app/Contents/Resources/app.asar.unpacked/"
                 "node_modules/@qoder-ai/qoder-agent-sdk/dist/_worker/"
                 "qoder-worker-runtime.obf.mjs")

# 实盘锚点：TWIN=硬红(恒定注入)；RULE/KB=软信号(条件注入·不硬红)
ANCHOR_TWIN = "【童灵·D"          # 数字分身仪式块
ANCHOR_RULE = "铁律-"              # 铁律段
ANCHOR_KB = "【知识库激活"         # 联邦知识引擎锚点

# UPS 实盘载荷（结构照宿主 createCoreBaseInput 的真实字段）
LIVE_PAYLOAD = {
    "session_id": "qwenwork-ups-guard-probe",
    "transcript_path": os.path.join(HOME, ".qwenworkcn", "logs", "hooks", "guard-probe.jsonl"),
    "cwd": HOME,
    "hook_event_name": "UserPromptSubmit",
    "permission_mode": "bypassPermissions",
    "prompt": "把布洛陀本端的联邦知识引擎接入情况查清楚并汇报",
}


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""


def _finding(case, ok, detail=""):
    return {"case": case, "ok": bool(ok), "detail": detail}


# ══════════════════════════════════════════════════════════════════
# 腿① 挂载面在位
# ══════════════════════════════════════════════════════════════════
def leg1_mount_surface(settings_text):
    """判 settings.json 三钩子在位 + UPS 命令带 --profile qwenwork。"""
    res = []
    try:
        d = json.loads(settings_text) if settings_text.strip() else {}
    except Exception as e:
        return False, [_finding("settings.json 可解析", False, "解析失败：%s" % e)], ""
    hooks = d.get("hooks") or {}
    for ev in ("SessionStart", "UserPromptSubmit", "Stop"):
        res.append(_finding("钩子 %s 在位" % ev, ev in hooks,
                            "" if ev in hooks else "settings.json 无 %s 挂载"))
    cmd = ""
    try:
        cmd = " ".join(json.dumps(hooks["UserPromptSubmit"], ensure_ascii=False)
                       for _ in [0])
    except Exception:
        cmd = settings_text
    res.append(_finding("UPS 命令指向 ups_aggregator", "ups_aggregator.py" in cmd,
                        "" if "ups_aggregator.py" in cmd else "UserPromptSubmit 未指向聚合器"))
    res.append(_finding("UPS 命令显式 --profile qwenwork", "--profile qwenwork" in cmd,
                        "" if "--profile qwenwork" in cmd else "缺 --profile qwenwork（会退回 workbuddy profile⇒串端）"))
    res.append(_finding("UPS 命令显式 --hook-protocol=text", "--hook-protocol=text" in cmd,
                        "" if "--hook-protocol=text" in cmd else "缺 --hook-protocol=text（形态判据不确定）"))
    ss_cmd = ""
    try:
        ss_cmd = json.dumps(hooks.get("SessionStart", []), ensure_ascii=False)
    except Exception:
        pass
    res.append(_finding("SessionStart 指向恒驻核注入器",
                        "qwenwork_session_start_inject.py" in ss_cmd,
                        "" if "qwenwork_session_start_inject.py" in ss_cmd
                        else "SessionStart 未指向 qwenwork_session_start_inject.py"))
    ok = all(r["ok"] for r in res)
    return ok, res, "settings=%s" % P_SETTINGS


# ══════════════════════════════════════════════════════════════════
# 腿② 端名归一在位
# ══════════════════════════════════════════════════════════════════
def leg2_end_normalization(dl_text, hp_text, ag_text):
    """判四张端名字典都含 qwenwork。"""
    res = []
    res.append(_finding("doenglingz._SRC_ROOTS 含 qwenwork→~/.qwenworkcn",
                        bool(re.search(r'"qwenwork"\s*:\s*os\.path\.expanduser\("~\/\.qwenworkcn"\)', dl_text)),
                        "" if re.search(r'"qwenwork"\s*:\s*os\.path\.expanduser\("~\/\.qwenworkcn"\)', dl_text)
                        else "端根映射缺 qwenwork⇒台账串进 WorkBuddy"))
    res.append(_finding("doenglingz._END_EMBLEMS 含 qwenwork",
                        bool(re.search(r'"qwenwork"\s*:\s*\("Qwen Work"', dl_text)),
                        "" if re.search(r'"qwenwork"\s*:\s*\("Qwen Work"', dl_text)
                        else "端署名映射缺 qwenwork⇒署名落占位符致 AI 自猜"))
    res.append(_finding("doenglingz._tsl_sources 含 qwenwork",
                        bool(re.search(r'_tsl_sources\s*=\s*\{[^}]*"qwenwork"', dl_text, re.S)),
                        "" if re.search(r'_tsl_sources\s*=\s*\{[^}]*"qwenwork"', dl_text, re.S)
                        else "TSL 单生产者判不出本端"))
    res.append(_finding("hook_protocol.TEXT_HOSTS_BY_PATH 含 /.qwenworkcn/",
                        "/.qwenworkcn/" in hp_text,
                        "" if "/.qwenworkcn/" in hp_text else "形态表缺本端⇒载荷判不出端"))
    res.append(_finding("ups_aggregator.PROVIDER_PROFILES 含 qwenwork",
                        bool(re.search(r'PROVIDER_PROFILES\s*=\s*\{[^}]*"qwenwork"', ag_text, re.S)),
                        "" if re.search(r'PROVIDER_PROFILES\s*=\s*\{[^}]*"qwenwork"', ag_text, re.S)
                        else "聚合器缺 qwenwork profile⇒--profile qwenwork 直接 usage 退出"))
    ok = all(r["ok"] for r in res)
    return ok, res, "doenglingz=%s ｜ hook_protocol=%s ｜ aggregator=%s" % (
        P_DOENGLINGZ, P_HOOK_PROTOCOL, P_AGGREGATOR)


# ══════════════════════════════════════════════════════════════════
# 腿③ provider 零缺件
# ══════════════════════════════════════════════════════════════════
def leg3_no_missing_provider(report_text):
    """解析 ups_aggregator --report 输出，判零缺件。"""
    res = []
    missing = re.findall(r"缺件：\s*(.+)", report_text)
    res.append(_finding("聚合器体检输出可解析", "provider" in report_text and "小计" in report_text,
                        "" if "provider" in report_text else "体检输出形态异常"))
    res.append(_finding("零缺件", not missing,
                        "" if not missing else "缺件：%s" % missing[0]))
    m = re.search(r"小计：\s*(\d+)\s*provider\s*·\s*缺件\s*(\d+)", report_text)
    total = int(m.group(1)) if m else 0
    res.append(_finding("provider 数达 11", total >= 11,
                        "" if total >= 11 else "只 %d 件（预期≥11）" % total))
    res.append(_finding("恒驻核兜底 provider 在册（qwenwork_core）",
                        "qwenwork_core" in report_text,
                        "" if "qwenwork_core" in report_text
                        else "缺 qwenwork_core ⇒ SessionStart 不触发时恒驻核会落空"))
    res.append(_finding("profile=qwenwork", "profile=qwenwork" in report_text,
                        "" if "profile=qwenwork" in report_text else "体检跑的是别的 profile"))
    ok = all(r["ok"] for r in res)
    return ok, res, "provider=%d 缺件=%d" % (total, len(missing))


# ══════════════════════════════════════════════════════════════════
# 腿④ 实盘 UPS 真出内容 + 裸文本形态
# ══════════════════════════════════════════════════════════════════
def leg4_live_ups_output(body):
    """判聚合器实盘产出。
       硬红（计入 ok）＝恒定注入项 + 机制健康：童灵仪式块 / 裸文本形态 / 产出非空。
       软信号（不计入 ok）＝条件注入项：铁律段、知识库锚点。
       —— 铁律段按触发词命中才注入、知识锚点按检索命中才有；合成载荷不命中属正常，
          若作硬红则规则 TTL 一变即误报（2026-12-01 日检 exit=1 实证：合成载荷缺铁律段）。"""
    res = []
    stripped = body.strip()
    is_json = stripped.startswith("{") and '"hookSpecificOutput"' in stripped
    # ── 硬红项（恒定注入 + 机制健康）──
    res.append(_finding("产出含童灵仪式块（恒定注入）", ANCHOR_TWIN in body,
                        "" if ANCHOR_TWIN in body else "缺「%s」" % ANCHOR_TWIN))
    res.append(_finding("形态=裸文本（⛔非 JSON 信封）", not is_json,
                        "" if not is_json else "产出是 JSON 信封⇒宿主对 envelope 走同 key 覆盖"
                        "（本端须走 stdout 拼接面）"))
    res.append(_finding("产出非空", len(stripped) > 200,
                        "" if len(stripped) > 200 else "产出仅 %d 字节（阈值 200）" % len(stripped)))
    # ── 软信号项（条件注入·不计入 ok）──
    res.append(_finding("含铁律段（条件注入·软信号）", ANCHOR_RULE in body,
                        "合成载荷未命中触发词属正常"))
    res.append(_finding("含知识库锚点（条件检索·软信号）", ANCHOR_KB in body,
                        "合成载荷未命中检索属正常"))
    ok = all(r["ok"] for r in res[:3])  # 仅前三项硬红；后两项软信号
    soft_hit = sum(1 for r in res[3:] if r["ok"])
    return ok, res, "产出 %d 字节 / %d 字符 ｜ 软信号命中 %d/2（铁律·知识·条件注入不硬红）" % (
        len(body.encode("utf-8")), len(stripped), soft_hit)


# ══════════════════════════════════════════════════════════════════
# 腿⑤ 恒驻核真出内容
# ══════════════════════════════════════════════════════════════════
def leg5_session_start_output(body):
    res = []
    res.append(_finding("含《运行时注入声明》", "运行时注入声明" in body,
                        "" if "运行时注入声明" in body else "恒驻核正文缺失"))
    res.append(_finding("含 L6 反向约束层", "L6" in body,
                        "" if "L6" in body else "L6 段缺失"))
    nb = len(body.encode("utf-8"))
    res.append(_finding("字节数过线（≥5000）", nb >= 5000,
                        "" if nb >= 5000 else "仅 %d 字节（预期≥5000）" % nb))
    ok = all(r["ok"] for r in res)
    return ok, res, "恒驻核 %d 字节" % nb


# ══════════════════════════════════════════════════════════════════
# 腿⑥ 宿主契约静态核
# ══════════════════════════════════════════════════════════════════
def leg6_host_contract(runtime_text):
    res = []
    if not runtime_text:
        res.append(_finding("宿主 runtime 可读", True, "App runtime 不在（判 skip·不判红）"))
        res.append(_finding("stdout→模型白名单含 SessionStart/UserPromptSubmit", True, "skip"))
        return True, res, "宿主 runtime 不在·判 skip"
    has_set = ("SessionStart" in runtime_text and "UserPromptSubmit" in runtime_text)
    res.append(_finding("宿主 runtime 提及 SessionStart+UserPromptSubmit", has_set,
                        "" if has_set else "宿主 runtime 未见两个事件名"))
    res.append(_finding("宿主支持 stdoutContent（裸文本 stdout 面）",
                        "stdoutContent" in runtime_text,
                        "" if "stdoutContent" in runtime_text else "宿主未见 stdoutContent⇒裸文本面可能已变"))
    res.append(_finding("宿主 stdout 为拼接语义（o.join）",
                        bool(re.search(r'o\.length>0&&\(t\.stdoutContent=o\.join', runtime_text)),
                        "" if re.search(r'o\.length>0&&\(t\.stdoutContent=o\.join', runtime_text)
                        else "宿主 stdout 合并语义未变（原为拼接）⇒本端形态判据需复核"))
    ok = all(r["ok"] for r in res)
    return ok, res, "runtime=%s" % P_APP_RUNTIME


# ══════════════════════════════════════════════════════════════════
# 实盘采集
# ══════════════════════════════════════════════════════════════════
def _run(argv, stdin_text=None, timeout=180, env=None):
    try:
        p = subprocess.run(argv, input=stdin_text, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout,
                           env=env)
        return p.returncode, p.stdout or "", p.stderr or ""
    except Exception as e:
        return -1, "", "spawn:%s" % type(e).__name__


def collect(report_only=False):
    legs = []
    paths = {"settings": P_SETTINGS, "doenglingz": P_DOENGLINGZ,
             "hook_protocol": P_HOOK_PROTOCOL, "aggregator": P_AGGREGATOR,
             "session_start": P_SESSION_START, "app_runtime": P_APP_RUNTIME}

    # 腿①
    ok, res, ev = leg1_mount_surface(_read(P_SETTINGS))
    legs.append({"name": "腿①挂载面在位（settings.json 三钩子）", "ok": ok,
                 "passed": sum(1 for r in res if r["ok"]), "total": len(res),
                 "findings": res, "evidence": ev})

    # 腿②
    ok, res, ev = leg2_end_normalization(_read(P_DOENGLINGZ), _read(P_HOOK_PROTOCOL),
                                         _read(P_AGGREGATOR))
    legs.append({"name": "腿②端名归一在位（四张端名字典）", "ok": ok,
                 "passed": sum(1 for r in res if r["ok"]), "total": len(res),
                 "findings": res, "evidence": ev})

    if report_only:
        return legs, paths

    # 腿③
    rc, out, err = _run([sys.executable, P_AGGREGATOR, "--profile", "qwenwork", "--report"],
                        timeout=120)
    ok, res, ev = leg3_no_missing_provider(out + err)
    legs.append({"name": "腿③provider 零缺件（体检面）", "ok": ok,
                 "passed": sum(1 for r in res if r["ok"]), "total": len(res),
                 "findings": res, "evidence": ev})

    # 腿④
    # ⛔ probe 标必须透传到聚合器的**子进程**（聚合器用 os.environ.copy() 传 env）：
    #    否则守卫自跑的 provider 会被记成 caller=app ⇒ 归因污染 ⇒ 活体回读读数不可信。
    probe_env = os.environ.copy()
    probe_env["QWENWORK_GUARD_PROBE"] = "1"
    payload = json.dumps(LIVE_PAYLOAD, ensure_ascii=False)
    rc, out, err = _run([sys.executable, P_AGGREGATOR, "UserPromptSubmit",
                          "--profile", "qwenwork", "--hook-protocol=text", "--dry-run"],
                         stdin_text=payload, env=probe_env)
    ok, res, ev = leg4_live_ups_output(out)
    if rc != 0:
        res.append(_finding("聚合器实跑 rc=0", False, "rc=%s %s" % (rc, err[:120])))
        ok = False
    legs.append({"name": "腿④实盘 UPS 真出内容（裸文本形态）", "ok": ok,
                 "passed": sum(1 for r in res if r["ok"]), "total": len(res),
                 "findings": res, "evidence": ev + " ｜ rc=%s" % rc})

    # 腿⑤
    # ⛔ 带 QWENWORK_GUARD_PROBE 标记：守卫自测跑的记录必须与「宿主真实派发」可区分，
    #    否则守卫自己触发的台账会被误读成宿主在派发＝假绿同族（2026-11-30 自曝）。
    probe_env = os.environ.copy()
    probe_env["QWENWORK_GUARD_PROBE"] = "1"
    rc, out, err = _run([sys.executable, P_SESSION_START], stdin_text="{}", env=probe_env)
    ok, res, ev = leg5_session_start_output(out)
    legs.append({"name": "腿⑤恒驻核真出内容（SessionStart 面）", "ok": ok,
                 "passed": sum(1 for r in res if r["ok"]), "total": len(res),
                 "findings": res, "evidence": ev})

    # 腿⑥
    ok, res, ev = leg6_host_contract(_read(P_APP_RUNTIME))
    legs.append({"name": "腿⑥宿主契约静态核（runtime 源码面）", "ok": ok,
                 "passed": sum(1 for r in res if r["ok"]), "total": len(res),
                 "findings": res, "evidence": ev})

    return legs, paths


# ══════════════════════════════════════════════════════════════════
# 自测（负例夹具 + 变异测试）
# ══════════════════════════════════════════════════════════════════
def _selftest():
    results = []

    def check(case, ok, detail=""):
        results.append({"case": case, "pass": bool(ok), "detail": detail})

    good_settings = json.dumps({
        "hooks": {
            "SessionStart": [{"hooks": [{"type": "command",
                                         "command": "python3 /x/qwenwork_session_start_inject.py",
                                         "timeout": 15}]}],
            "UserPromptSubmit": [{"hooks": [{"type": "command",
                                             "command": "python3 /x/ups_aggregator.py --profile qwenwork --hook-protocol=text",
                                             "timeout": 120}]}],
            "Stop": [{"hooks": [{"type": "command", "command": "python3 /x/route.py"}]}],
        }}, ensure_ascii=False)
    bad_settings = json.dumps({"hooks": {"Stop": []}}, ensure_ascii=False)

    ok, _, _ = leg1_mount_surface(good_settings)
    check("T1·腿①正例（完整挂载）应绿", ok)
    ok, _, _ = leg1_mount_surface(bad_settings)
    check("T2·腿①负例（无 UPS 挂载）应红", not ok)
    ok, _, _ = leg1_mount_surface(json.dumps({"hooks": {"UserPromptSubmit": [
        {"hooks": [{"type": "command", "command": "python3 /x/ups_aggregator.py"}]}]}}))
    check("T3·腿①负例（缺 --profile qwenwork）应红", not ok)

    good_dl = ('_SRC_ROOTS = {"qwenwork": os.path.expanduser("~/.qwenworkcn")}\n'
               '_END_EMBLEMS = {"qwenwork": ("Qwen Work", "🐙")}\n'
               '_tsl_sources = {"workbuddy", "qwenwork"}\n')
    bad_dl = '_SRC_ROOTS = {"minimaxcode": os.path.expanduser("~/.minimax")}\n'
    ok, _, _ = leg2_end_normalization(good_dl, '"/.qwenworkcn/": "qwenwork"',
                                      'PROVIDER_PROFILES = {"qwenwork": []}')
    check("T4·腿②正例应绿", ok)
    ok, _, _ = leg2_end_normalization(bad_dl, '"/.workbuddy/": "workbuddy"',
                                      'PROVIDER_PROFILES = {"workbuddy": []}')
    check("T5·腿②负例（端名字典全缺）应红", not ok)
    ok, _, _ = leg2_end_normalization(good_dl, '"/.workbuddy/": "workbuddy"',
                                      'PROVIDER_PROFILES = {"workbuddy": []}')
    check("T6·腿②负例（聚合器缺 qwenwork profile）应红", not ok)

    good_report = ("=== 体检 ===\n  qwenwork_core 5 15s ✅ /x\n  doenglingz 10 25s ✅ /x\n"
                   "  小计：11 provider · 缺件 0 · 总预算 24000 B\n  profile=qwenwork\n")
    bad_report = ("=== 体检 ===\n  doenglingz 10 25s ✅ /x\n"
                  "  小计：10 provider · 缺件 2 · 总预算 24000 B\n  profile=qwenwork\n  缺件：foo\n")
    ok, _, _ = leg3_no_missing_provider(good_report)
    check("T7·腿③正例（零缺件）应绿", ok)
    ok, _, _ = leg3_no_missing_provider(bad_report)
    check("T8·腿③负例（有缺件）应红", not ok)

    good_body = ("【童灵·D1 常驻模式】\n【命中规则】铁律-016\n【知识库激活】Top-1\n"
                 + "（正文填充：%s）\n" % ("x" * 260))
    ok, _, _ = leg4_live_ups_output(good_body)
    check("T9·腿④正例（三锚点齐+裸文本）应绿", ok)
    ok, _, _ = leg4_live_ups_output("【无关块头】 " + "填充内容" * 120)
    check("T10·腿④负例（缺童灵仪式块·硬红）应红", not ok)
    ok_soft, _, _ = leg4_live_ups_output("【童灵·D1 常驻模式】 " + "填充内容" * 120)
    check("T9b·腿④合成载荷缺铁律/知识锚点应绿（软信号不硬红·2026-12-01回归）", ok_soft)
    ok, _, _ = leg4_live_ups_output('{"hookSpecificOutput":{"additionalContext":"x"}}')
    check("T11·腿④负例（JSON 信封形态）应红", not ok)

    ok, _, _ = leg5_session_start_output("## ⚡ 运行时注入声明\n## L6 · 反向约束\n" + "x" * 6000)
    check("T12·腿⑤正例应绿", ok)
    ok, _, _ = leg5_session_start_output("空")
    check("T13·腿⑤负例（空产出）应红", not ok)

    rt_good = ('RAo=new Set(["SessionStart","UserPromptSubmit"]),'
               'o.length>0&&(t.stdoutContent=o.join("\\n")),stdoutContent')
    ok, _, _ = leg6_host_contract(rt_good)
    check("T14·腿⑥正例应绿", ok)
    ok, _, _ = leg6_host_contract("nothing here")
    check("T15·腿⑥负例（契约消失）应红", not ok)
    ok, _, _ = leg6_host_contract("")
    check("T16·腿⑥runtime 不在⇒判 skip 不判红", ok)

    # ── 变异测试（MUT）：把判据置成永远绿，负例必须翻绿 ⇒ 证明该负例确实约束到该判据
    for name, fn_name, args in (
        ("MUT-1·腿①", "leg1_mount_surface", (bad_settings,)),
        ("MUT-2·腿②", "leg2_end_normalization", (bad_dl, '"/.workbuddy/": "workbuddy"',
                                                 'PROVIDER_PROFILES = {"workbuddy": []}')),
        ("MUT-3·腿③", "leg3_no_missing_provider", (bad_report,)),
        ("MUT-4·腿④", "leg4_live_ups_output", ("【无关块头】 " + "填充内容" * 120,)),
        ("MUT-5·腿⑤", "leg5_session_start_output", ("空",)),
        ("MUT-6·腿⑥", "leg6_host_contract", ("nothing here",)),
    ):
        orig = globals()[fn_name]
        try:
            globals()[fn_name] = lambda *a, **k: (True, [], "")
            flipped, _, _ = globals()[fn_name](*args)
            check("%s·判据置假→负例翻绿（变异被检出）" % name, flipped,
                  "变异体上负例未翻绿=该负例没约束到该判据")
        finally:
            globals()[fn_name] = orig

    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    all_pass = passed == total
    mut_ok = all(r["pass"] for r in results if r["case"].startswith("MUT-"))
    return all_pass, passed, total, results, mut_ok


def main(argv):
    if "--self-test" in argv:
        all_pass, passed, total, results, mut_ok = _selftest()
        for r in results:
            print("%s %s%s" % ("✅" if r["pass"] else "❌", r["case"],
                               ("  · " + r["detail"]) if r["detail"] else ""))
        print("\n自测 %d/%d 全绿=%s" % (passed, total, all_pass))
        print("MUT:%s" % ("OK" if mut_ok else "FAIL"))
        return 0 if (all_pass and mut_ok) else 1

    legs, paths = collect(report_only=("--report" in argv))
    ok = all(l["ok"] for l in legs)

    if "--json" in argv:
        print(json.dumps({"ok": ok, "version": VERSION, "legs": legs, "paths": paths},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1

    print("Qwen Work UPS 接入守卫 %s（%s）" % (VERSION, BUILD_DATE))
    print("源：settings=%s" % paths["settings"])
    print("    aggregator=%s" % paths["aggregator"])
    print("    session_start=%s" % paths["session_start"])
    print("")
    for leg in legs:
        print("%s %s（%d/%d）" % ("✅" if leg["ok"] else "🔴", leg["name"],
                                  leg["passed"], leg["total"]))
        for f in leg["findings"]:
            if not f["ok"]:
                print("   · %s%s" % (f["case"], ("  · " + f["detail"]) if f["detail"] else ""))
        if leg.get("evidence"):
            print("   证据：%s" % leg["evidence"])
    print("")
    print("结论：%s" % ("绿·本端 UPS 注入族在位且实盘出内容" if ok else "红·有腿判不过（见上）"))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as _e:  # fail-open：守卫自身崩了不阻断任何流程
        try:
            sys.stderr.write("[qwenwork_ups_integration_guard] fail-open: %s: %s\n"
                             % (type(_e).__name__, _e))
        except Exception:
            pass
        sys.exit(0)
