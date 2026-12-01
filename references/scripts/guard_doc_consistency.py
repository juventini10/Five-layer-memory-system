#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.0
"""
guard_doc_consistency.py — 守卫「文档声称」vs「守卫全宇宙实挂」一致性巡检

v1.0（2026-11-29 WB·T1 能力回灌轮·守卫能力蒸发交接单闭环）：
    48 顶层单元整体回灌（10-06 21:30 [auto-backup] 提交整批吞回的 fc4b38429 终态）：
    ④c 调度声明源悬空（scan_scheduled_untracked 族）／⑪ 估算时间戳（原件⑦·scan_estimated_timestamps 族）
    ／⑫ 封禁守卫分发面（原件⑧·scan_banned_guard_channels 族）／⑬ U+FFFD（原件⑨·scan_replacement_char 族）
    ／⑭ 文档结构（原件⑩·check_doc_structure 族）／条文一待裁欠账（scan_verdict_debt 族）／handoff_claimed 有主无主分级。
    原 ⑦⑧⑨⑩ 号已被撞号/官方源/FM/help 占用 ⇒ 回灌腿顺延编号（撞号免疫·L53 先例）。
    存量名单外置：脚本中心/守卫/gdc_stock_20261129.json（1311 键实跑重建·死线 2026-12-31）。
    顺手根治三处绝对路径中段硬编码（os.path.join 遇绝对段重置前缀·L767/1576/1581 同病灶）。
    自测 49→98 全绿·Py3.11/3.14 双解释器实测。

v0.9（2026-11-29 WB·你充分授权「按最愿景最优解彻底根治」）：
    补真相源：WorkBuddy Stop 聚合器花名册（stop_hooks_registry.json）＋UPS 聚合器源。
    实证：WB 实际注册形态=三路（settings.json 直挂 / stop_hook_aggregator 读花名册
    代发 / registry 自动发现），原聚合只收第三路＋各宿主 JSON——花名册代发的守卫
    （2026-11-29 实测 4 件）被误判"文档虚报"。判据面必须覆盖全部真实注册形态，
    否则假红稀释真红（判据面缺=证据面与落点面不相交）。

根因修复（2026-08-20）：
    手工维护的文档名单 ≠ settings.json 实际挂载（同源漂移，
    与 kb-index-guard 沉默死同一根因）。本脚本让 settings.json 成为
    唯一真相源（SSOT），文档对挂载状态的声称必须对其负责——
    文档说「X 已挂 @Stop」但 settings.json 没有 → 即漂移，必须修文档/机制，
    不得 whack-a-mole 改名单。

检查方向：
    ① 正向（硬·exit 1）：文档 §二 成员表声称某脚本 Stop/UserPromptSubmit 实挂，
       但聚合 9 宿主真相源后该脚本在任一宿主均未实挂 → 文档虚报。
       （2026-08-24 根治：原仅以 WorkBuddy settings.json 为真相源→跨宿主守卫误报 phantom）
    ② 反向（可选 --reverse）：注册表(守卫编写规范 §四)成员且 settings.json 实际挂载，
       但 §二 未登记其挂载状态 → 文档遗漏（提示补登，不计入硬漂移）。
    ③ 三件套（硬·exit 1·2026-08-22 §3.0 立）：注册表登记的脚本必须在"守卫全宇宙"已落地——
       落点=多仓库 git 跟踪(~/个人AI档案+记忆琥珀) ∪ 跨系统宿主目录(~/.workbuddy/hooks、
       ~/.openclaw-autoclaw/hooks、记忆琥珀/engine、DSH/Skill路由引擎) ∪ git pre-commit Hook。
       仓库内脚本根存在但未跟踪（孤儿·§3.0 ①未入库）→ 硬漂移；
       全宇宙守卫目录均找不到（真缺失）→ 硬漂移。
       （2026-08-24 根治：原仅扫 3 仓库根→仓库外宿主原生守卫误报 ghost）
    ⑨⑩ 自身语法可解析（硬·exit 1·2026-11-11 v0.8）：⑨ 记忆蓝图 登记件的 frontmatter
        必须能 safe_load；⑩ 自有 .py 的 argparse help 串必须过 `help % {}`。
        两起自逮：03-进度看板 v1.223 summary 塞未转义引号→YAML 断了没人知（version 类
        消费者按行 grep 照读）；registrar --fill-missing help 含裸 %→Py3.14 import 即崩
        →巡检第4腿静默死、verdict=RUNFAIL、sha8 自愈停摆。只在正向腿跑（详见函数头）。

用法：
    python3 guard_doc_consistency.py
    python3 guard_doc_consistency.py --reverse
    python3 guard_doc_consistency.py --script-center   # 开发工具/ ↔ scripts_manifest 对账
    python3 guard_doc_consistency.py --settings ~/.workbuddy/settings.json \
        --docs 守卫家族实例.md 守卫编写规范.md --json

退出码：0=一致  1=发现硬漂移  2=用法/文件错误
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import ast
import datetime
import json
import os
import re
import subprocess
import sys

# —— 默认路径（与当前部署一致）——
# 2026-10-06 根治：原 DEFAULT_DOCS 硬编码 ~/记忆蓝图 为家根错基（家根无此目录）⇒ 每轮 FileNotFoundError 崩·Stop 链 exit1 实证。
HOME = os.path.expanduser("~")
_CFG_ROOT = os.environ.get("WORKBUDDY_CONFIG_DIR") or os.path.join(HOME, ".workbuddy")
DEFAULT_SETTINGS = os.path.join(_CFG_ROOT, "settings.json")

def _archive_root():
    """MC 声明驱动（条文47同族·对齐 doenglingz_guard.sh 先例）：优先 runtime_paths.get archive_root；
    失败回退 <HOME>/个人AI档案（作者态）。⛔回退串不带数字伪装有效数据。"""
    try:
        _rp = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                            os.pardir, "脚本中心", "runtime_paths.py"))
        _r = subprocess.run(["python3", _rp, "get", "archive_root"],
                            capture_output=True, text=True, timeout=15)
        _p = _r.stdout.strip()
        if _r.returncode == 0 and _p and os.path.isdir(_p):
            return _p
    except Exception:
        pass
    return os.path.expanduser("~")

DEFAULT_DOCS = [
    os.path.join(_archive_root(), "记忆蓝图", "04_系统文件设计",
                 "布洛陀脚本架构设计哲学", "02-脚本家族实例", "守卫家族实例.md"),
    os.path.join(_archive_root(), "记忆蓝图", "04_系统文件设计",
                 "布洛陀脚本架构设计哲学", "守卫编写规范.md"),
]

SCRIPT_RE = re.compile(r"([A-Za-z0-9_\-]+\.(?:py|sh))")

# —— §二 挂载声称配对常量（2026-09-10 童灵根治·假阳根因）——
# 事件词表（认领匹配顺序即此顺序）
HOOK_EVENTS = ("UserPromptSubmit", "SessionStart", "PreToolUse",
               "PermissionRequest", "PostToolUse", "Stop")
# 否定护栏：部署格写「不依赖 Hook 事件」= 主动声明非 Hook 挂载，Hook 兜底不得触发。
# 实证：CatPaw 行「**patrol 降级**（launchd/cron 调度·不依赖 Hook 事件）」旧版经兜底
# 误升为 Stop 挂载 → 2 条假阳。
_HOOK_NEG_RE = re.compile(r"(?:不|无|非|未)[^|。；\n]{0,8}?[Hh]ook|[Hh]ook[^|。；\n]{0,4}?(?:不|无|非|未)")
# 段切分符：`+` `|` `；` `;` 换行——文档在同一格内并列多脚本/多部署形态时的天然边界。
_SEG_SPLIT_RE = re.compile(r"[+|；;\n]")


# —— 跨宿主真实挂载聚合（2026-08-24 根治：原仅读 WorkBuddy settings.json→跨宿主守卫误报 phantom）——
# 真相源=各宿主运行时配置本身（与 platform_adaptation_check 同源·连看复用口径，不自造第二套）。
HOST_CONFIGS = {
    "workbuddy": os.path.join(HOME, ".workbuddy", "settings.json"),
    "workbuddyai": os.path.join(HOME, ".workbuddy-ai", "settings.json"),
    "qoder-desktop": os.path.join(HOME, ".qoder", "settings.json"),
    "qoder-cn": os.path.join(HOME, ".qoder-cn", "settings.json"),
    "zcode": os.path.join(HOME, ".zcode", "cli", "config.json"),
    "autoclaw": os.path.join(HOME, ".openclaw-autoclaw", "openclaw.json"),
    "lobsterai": os.path.join(HOME, "Library", "Application Support", "LobsterAI", "openclaw", "state", "openclaw.json"),
    "dsh": os.path.join(os.path.expanduser("~"), "开发工具", "five-layer-memory", "src", "index.js"),
    "hermes": os.path.join(HOME, ".hermes", "config.yaml"),
    "antigravity": os.path.join(HOME, ".gemini", "config", "hooks.json"),
    # v0.9 补：Trae CN 官方 hook 配置（traecn_pretool_guard 实挂位·hooks.json 实测）
    "trae-cn": os.path.join(HOME, ".trae-cn", "hooks.json"),
    # 2026-11-30 补：Qwen Work（千问办公）官方 hook 配置
    # （settings.json 官方 12 事件 command 型·本端 Stop×1 route_unknown_unknown +
    #   UserPromptSubmit×1 ups_aggregator --profile qwenwork + SessionStart×1
    #   qwenwork_session_start_inject·⛔不加则本端实挂不在跨宿主聚合扫描面 ⇒
    #   本端守卫实挂状态读不到＝反向防线「实挂但未登记」对本端结构性失效＝假绿同族）
    "qwenwork": os.path.join(HOME, ".qwenworkcn", "settings.json"),
}


def _scripts_in_text(text):
    """从任意宿主配置原文粗提所有 .py/.sh 完整基名（含扩展名·与 load_actual/scan_guard_universe 口径一致）。"""
    return set(m.group(1) for m in SCRIPT_RE.finditer(text))


def load_all_host_mounted():
    """返回在所有宿主运行时配置中真实出现过的守卫脚本基名集合（跨宿主真相源聚合）。
    用于消除 phantom 误报：某守卫在 DSH/QoderCN 等宿主实挂、但不在 WorkBuddy settings.json
    时，原逻辑误判为'声称未挂'；聚合后只要'某宿主实挂'即非 phantom。"""
    mounted = set()
    for _host, path in HOST_CONFIGS.items():
        try:
            mounted |= _scripts_in_text(open(path, encoding="utf-8").read())
        except Exception:
            continue
    return mounted


# ——————————————————————————————————————————————
# 守卫全宇宙（真相源全集·与 platform_adaptation_check 同源口径·不自造第二套）
#   ① 多仓库 git 跟踪（~/个人AI档案 + 记忆琥珀，各自版本化）
#   ② 仓库内脚本根（孤儿判定·在仓库内但未 git add → 提示补 track）
#   ③ 跨系统宿主运行时目录（WorkBuddy/AutoClaw 宿主原生 hook + DSH/Skill路由引擎）
#      —— 这些目录的守卫由各自系统版本化，不在 ~/个人AI档案 仓库内，但属"已落地"合法位置
#   ④ git pre-commit Hook（commit_sweep_guard 类·DSH 皮叔令根治扫库扯皮·不在 JSON 配置）
# ——————————————————————————————————————————————
KNOWN_REPOS = [
    os.path.join(os.path.expanduser("~"), "~/个人AI档案"),
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "记忆琥珀"),
]
REPO_SCRIPT_ROOTS = [
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "开发工具"),
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "自定义层"),
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "技能配置"),
]
EXTERNAL_GUARD_DIRS = [
    os.path.join(_CFG_ROOT, "hooks"),
    os.path.join(HOME, ".openclaw-autoclaw", "hooks"),
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "记忆琥珀", "engine"),
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "开发工具", "five-layer-memory"),
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "开发工具", "Skill路由引擎", "scripts"),
]
PRECOMMIT_REPOS = KNOWN_REPOS + [
    os.path.join(os.path.expanduser("~"), "~/个人AI档案", "开发工具", "five-layer-memory"),
]


def load_git_precommit_mounted():
    """git pre-commit Hook 实挂的守卫基名集合（commit_sweep_guard 类·DSH 皮叔令根治扫库扯皮）。

    这类守卫挂在仓库 .git/hooks/pre-commit（或 core.hooksPath 重定向目标），
    根本不出现在任何 JSON 配置——原逻辑只认 settings.json → 永远误判 phantom。
    2026-08-24 根治：纳入 git pre-commit 真相源。"""
    mounted = set()
    for repo in PRECOMMIT_REPOS:
        hook = os.path.join(repo, ".git", "hooks", "pre-commit")
        try:
            mounted |= _scripts_in_text(open(hook, encoding="utf-8").read())
        except Exception:
            pass
        # core.hooksPath 重定向（pre-commit 可能不在默认 .git/hooks/）
        try:
            hp = subprocess.run(["git", "-C", repo, "config", "--get", "core.hooksPath"],
                                capture_output=True, text=True).stdout.strip()
            if hp:
                mounted |= _scripts_in_text(open(os.path.expanduser(hp), encoding="utf-8").read())
        except Exception:
            pass
    return mounted


def load_registry_guards_mounted():
    """registry_guards.sh 目录自动发现通道（2026-08-24 补·doenglingz_guard 假阳性根治）。

    v0.9 路径真身修复（2026-11-29·通道恒空根治）：原硬编码 `~/.workbuddy/hooks/registry_guards.sh`
    已漂移——真身=`脚本中心/守卫/changelog-guard/registry_guards.sh`，由 Stop 花名册第 37 条
    以 `BULUOTUO_GUARD_DIR=<dir> bash <真身>` 挂载。真单一事实源=花名册条目命令行本身：
    解析其 BULUOTUO_GUARD_DIR（守卫目录）与真身路径；花名册缺件时回退两个历史位置。
    ⛔不再信单一硬编码位（判据路径漂移=通道静默恒空=假红复发机制）。"""
    mounted = set()
    candidates = []   # (guard_dir, reg_script) 待解析对
    # 真相源①：Stop 花名册 registry_guards.sh 条目（v0.9）
    try:
        items = json.load(open(os.path.join(HOME, "WorkBuddy", "开发", "p2_hook_aggregator",
                                            "stop_hooks_registry.json"), encoding="utf-8"))
        if isinstance(items, dict):
            items = items.get("hooks", [])
        for e in items:
            cmd = str(e.get("command", ""))
            if "registry_guards" not in cmd:
                continue
            m = re.search(r'BULUOTUO_GUARD_DIR="([^"]+)"', cmd)
            sm = re.search(r'bash\s+"?([^"\s]+registry_guards\.sh)"?', cmd)
            guard_dir = os.path.expanduser(m.group(1)) if m else None
            reg = os.path.expanduser(sm.group(1)) if sm else None
            candidates.append((guard_dir, reg))
    except Exception:
        pass
    # 真相源②：历史位置回退（花名册缺件时不静默失效）
    for reg in (os.path.join(_CFG_ROOT, "hooks", "registry_guards.sh"),
                os.path.join(_archive_root(), "脚本中心", "守卫", "changelog-guard",
                             "registry_guards.sh")):
        candidates.append((None, reg))
    for guard_dir, reg in candidates:
        if guard_dir is None:
            try:
                for line in open(reg, encoding="utf-8"):
                    m = re.search(r'GUARD_DIR="([^"]+)"', line)
                    if m:
                        guard_dir = os.path.expanduser(m.group(1))
                        if guard_dir.startswith("$HOME"):
                            guard_dir = os.path.join(os.environ.get("HOME", ""),
                                                     guard_dir[len("$HOME"):].lstrip("/"))
                        break
            except Exception:
                continue
        if guard_dir and os.path.isdir(guard_dir):
            for name in os.listdir(guard_dir):
                if name.endswith("guard.sh") and ".bak" not in name:
                    mounted.add(name)
    return mounted


def load_hermes_plugins_mounted():
    """Hermes 插件目录通道（v0.9·2026-11-29·4 件假红根治）。

    Hermes 注册形态=插件目录（~/.hermes/plugins/<name>/{__init__.py,plugin.yaml}），
    不出现在宿主 config.yaml 文本——hermes_plugin_health_guard / devtools_script_resolve_guard /
    verifier_target_fidelity_guard / delivery_boundary_sending_guard 四件实挂于此，
    原聚合收不到 → 误判"文档虚报"。扫描插件目录全部 .py/.yaml 文本提脚本基名。"""
    mounted = set()
    pdir = os.path.join(HOME, ".hermes", "plugins")
    if not os.path.isdir(pdir):
        return mounted
    for root, _dirs, files in os.walk(pdir):
        for fn in files:
            if fn.endswith((".py", ".yaml")) and ".bak" not in fn:
                try:
                    mounted |= _scripts_in_text(open(os.path.join(root, fn),
                                                     encoding="utf-8").read())
                except Exception:
                    continue
    return mounted


def load_extension_dirs_mounted():
    """端扩展插件目录通道（v0.9·2026-11-29·delivery_boundary_sending 假红根治）。

    LobsterAI/AutoClaw 注册形态=third-party-extensions|extensions 目录的 JS 插件
    （openclaw.plugin.json + index.js·delivery_boundary_sending_guard 实测在
    lobsterai-buluotuo-hooks/index.js），不在宿主 openclaw.json 文本。扫描两类扩展
    目录的 .js/.json 文本提脚本基名。"""
    mounted = set()
    ext_roots = [
        os.path.join(HOME, "Library", "Application Support", "LobsterAI",
                     "third-party-extensions"),
        os.path.join(HOME, ".openclaw-autoclaw", "extensions"),
    ]
    for root_dir in ext_roots:
        if not os.path.isdir(root_dir):
            continue
        for root, _dirs, files in os.walk(root_dir):
            for fn in files:
                if fn.endswith((".js", ".json")) and ".bak" not in fn:
                    try:
                        mounted |= _scripts_in_text(open(os.path.join(root, fn),
                                                         encoding="utf-8").read())
                    except Exception:
                        continue
    return mounted


def load_shell_wrappers_mounted():
    """包装壳内容提取通道（v0.9·2026-11-29·spec_gate 假红根治）。

    注册形态=宿主配置只引用 .sh 包装壳，壳内 import/调用 .py 内核
    （spec_gate_stophook.sh → spec_gate.py·Qoder Desktop 实测）：宿主 cfg 文本
    只有壳名，内核 .py 收不到。修复：宿主 cfg 提到且磁盘存在的 .sh 文件，
    读其内容一并提取（沿宿主 cfg 原文找壳路径·不硬编码）。"""
    mounted = set()
    for _host, path in HOST_CONFIGS.items():
        try:
            text = open(path, encoding="utf-8").read()
        except Exception:
            continue
        for m in re.finditer(r'([~\w./\-]+\.(?:sh|py))', text):
            p = os.path.expanduser(m.group(1))
            if os.path.isfile(p):
                try:
                    mounted |= _scripts_in_text(open(p, encoding="utf-8").read())
                except Exception:
                    continue
    return mounted


def load_aggregator_roster_mounted():
    """WB 聚合器花名册通道（v0.9·2026-11-29·4 假红根治）。

    WB 实际注册形态=三路：settings.json 直挂 / stop_hook_aggregator 读
    stop_hooks_registry.json 花名册代发 / registry_guards.sh 目录自动发现。
    花名册代发的守卫不出现在 settings.json 文本（仅聚合器 JSON 里），原聚合
    通道收不到 → 花名册成员被误判"文档虚报"。修复：解析花名册 JSON 的
    command 字段（单一事实源·路径不硬编码除聚合器自身安装位）＋粗提 UPS
    聚合器源码内嵌路由表。缺件/坏 JSON → 空集不炸（缺通道≠挂载为零，
    phantom 判定宁可漏判不误报——反向缺口由 --reverse 与台账另查）。"""
    mounted = set()
    roster = os.path.join(HOME, "WorkBuddy", "开发", "p2_hook_aggregator",
                          "stop_hooks_registry.json")
    try:
        items = json.load(open(roster, encoding="utf-8"))
        if isinstance(items, dict):
            items = items.get("hooks", [])
        for e in items:
            mounted |= _scripts_in_text(str(e.get("command", "")))
    except Exception:
        pass
    ups = os.path.join(_archive_root(), "脚本中心", "内容创作", "ups_aggregator.py")
    try:
        mounted |= _scripts_in_text(open(ups, encoding="utf-8").read())
    except Exception:
        pass
    return mounted


# ——————————————————————————————————————————————
# ① 解析 settings.json 实际挂载（SSOT）
# ——————————————————————————————————————————————
def load_actual(settings_path):
    """返回 {basename: set(events)} 实际挂载。
    兼容两种宿主 schema（2026-08-27 根治 zcode 哑通道·--settings TypeError bool 实证）：
      - WorkBuddy 型 {"hooks": {Stop: [组,...]}}
      - ZCode 型     {"hooks": {"enabled": bool, "events": {Stop: [组,...]}}}"""
    with open(settings_path, encoding="utf-8") as f:
        cfg = json.load(f)
    actual = {}
    hooks = cfg.get("hooks", {})
    events_map = hooks.get("events", {}) if isinstance(hooks, dict) and isinstance(hooks.get("events"), dict) else hooks
    if not isinstance(events_map, dict):
        return actual
    for event, entries in events_map.items():
        if not isinstance(entries, list):   # enabled 等标量键跳过（bool 不可迭代即由此而来）
            continue
        for grp in entries:
            # 兼容两种结构：{"hooks":[{"command":...}]} 与 直接 {"type":"command","command":...}
            items = grp.get("hooks", [grp]) if isinstance(grp, dict) else []
            for it in items:
                m = SCRIPT_RE.search(it.get("command", ""))
                if m:
                    actual.setdefault(m.group(1), set()).add(event)
    return actual


# ——————————————————————————————————————————————
# ② 解析 守卫家族实例.md §二 成员表的挂载声称
# ——————————————————————————————————————————————
def extract_section(text, start_pat, end_pat):
    m = re.search(start_pat + r".*?(?=" + end_pat + r")", text, re.S)
    return m.group(0) if m else ""


def _seg_events(seg):
    """段内**显式**事件词（词边界匹配，防 PostToolUse 吞掉 Failure 后缀）。"""
    return [e for e in HOOK_EVENTS if re.search(r"\b" + e + r"\b", seg)]


def _seg_hook_fallback(seg):
    """旧口径兜底：段内写 Hook、无显式事件词、且无否定护栏 → 按 Stop 认领（AutoClaw 先例）。

    ⛔ 只允许用于「部署格 + 该段内无脚本名」的整组认领场景。两类幽灵声称实证：
      · 2026-08-27 hermes_read_evidence_guard：成员列 `route-audit-hook` 复合词；
      · 2026-09-10 qodercn_config_guard：部署列内嵌他端路径 `hooks/crossend_guard.py`。
    两者都是「段内提到 Hook 字样」≠「本行脚本挂在该 Hook 上」，故兜底收紧到唯一安全场景。
    """
    if _seg_events(seg):
        return []
    if re.search(r"[Hh]ook", seg) and not _HOOK_NEG_RE.search(seg):
        return ["Stop"]
    return []


def load_family_claims(doc_path, actual_mounts):
    """从 §二 成员表提取 (script_basename, event) 挂载声称。

    2026-09-10 童灵根治（存量孤儿治理轮·假阳根因三类，均在真实数据上实测复现）：
      ① 否定词盲区：部署格写「不依赖 Hook 事件」→ 旧版按 `re.search("[Hh]ook")` 兜底
         认领成 Stop 挂载（CatPaw 行 → catpaw_skill_health_guard.py / route_catpaw_patrol.sh 两条假阳）。
      ② 一格多脚本外溢：成员格并列 N 个脚本时，格内任一处事件词被认领给全部 N 个
         （系统日志行：Stop 实属 systemlog_stophook_check.py，却外溢给
         systemlog_normalize_fix.py / normalize_tool.py 两条假阳）。
      ③ 跨脚本串味：部署格内嵌他脚本时，其事件被认领给成员列脚本
         （position3 行「position3_notify.py 挂 UserPromptSubmit」→ 旧版算给 position3_audit.py 假阳）。

    改法：按段（`+` `|` `；` `;` 换行）拆格配对——
      · 成员格：事件只归「同段内出现的脚本」，不再外溢到整格；
      · 部署格：段内有脚本名 → 事件归该脚本（治③）；段内无脚本名 → 按整组认领
        （保住 registry_guards / doenglingz_guard 类**真实**整组声称，不误伤）。
    ⛔ 不改成员列脚本抽取口径（SCRIPT_RE + stem 兜底）——配对粒度是本次唯一变量。
    """
    claims = []
    text = open(doc_path, encoding="utf-8").read()
    sec = extract_section(text, r"## 二、", r"\n## 三、")
    if not sec:
        return claims
    stems = {os.path.splitext(b)[0]: b for b in actual_mounts}
    seen = set()

    def _claim(script, event):
        if (script, event) not in seen:
            seen.add((script, event))
            claims.append((script, event))

    def _scripts_whole(chunk):
        """成员列整体抽取（口径同旧版：SCRIPT_RE 命中即止，否则按 stem 兜底）。"""
        found = SCRIPT_RE.findall(chunk)
        if not found:
            for tok in re.findall(r"[A-Za-z][A-Za-z0-9_\-]+", chunk):
                tok = tok.strip("*")
                if tok in stems:
                    found.append(stems[tok])
        return found

    def _scripts_seg(chunk):
        """段内抽取：只认带扩展名的脚本名（⛔不做 stem 兜底，避免段内散词误升为脚本）。"""
        return SCRIPT_RE.findall(chunk)

    for line in sec.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        # 删除线行=已退役≠挂载声称（reply_format_guard 残余虚报根治·2026-08-27）：
        # ~~…~~ 整行退役标注曾让解析器仍按"Stop Hook"字样算作声称→虚报假阳性，跳过。
        if cells[0].startswith("~~") or cells[1].startswith("~~"):
            continue
        # v0.9 列形自适应：§二 内嵌 3 列子表（|成员|描述|挂载|·devtools_single_source 行实测）
        # 与 4 列主表（|家族|成员|部署|判据|）混排。旧版恒读 cells[1]/cells[2] ⇒ 3 列行的
        # cells[1]（散文描述格）被当成员列——格内散文提到的工具名（install_script_center.py
        # 实证）被 cells[2] 的"Stop 挂载"误认领=假阳；真成员（cells[0]）反被漏出监管集。
        # 自适应：4 列行 member=cells[1]；3 列行 member=cells[0]、deploy 仍=cells[2]，
        # 散文描述格⛔不提成员（散文提及≠挂载声称）。
        if len(cells) >= 4:
            member_col, deploy_col = cells[1], cells[2]
        elif len(cells) == 3:
            member_col, deploy_col = cells[0], cells[2]
        else:
            continue
        # v0.9 退出挂载语义豁免：段内写「退出 Stop 挂载/无钩子挂载/无 Pre/Stop 挂载/未挂载/
        # 已下线」是**现状声明**而非挂载声称（qodercn_rule_visibility 行·inject_parity_audit
        # 行实证）——旧版按事件词认领=文档自己说没挂却被判虚报=解析器自相矛盾。
        _NEG_MOUNT = re.compile(
            r"退出.{0,6}挂载|无钩子挂载|无 ?Pre/Stop ?挂载|无 ?Stop ?挂载|未挂载|已下线")
        def _strip_neg_segments(col):
            return "；".join(s for s in _SEG_SPLIT_RE.split(col)
                             if not (_NEG_MOUNT.search(s)
                                     and not re.search(r"(?<!退出)(?<!非)实挂", s)))
        # DSH 平台行豁免（真相所有权）：DSH 挂载真相源=插件 STOP_GUARDS 数组，
        # 不走 WorkBuddy settings.json——不豁免则永远假阳性（2026-08-22 实证）
        if "DSH" in cells[0]:
            continue
        row_scripts = _scripts_whole(_strip_neg_segments(member_col))
        # ① 成员格：段内显式配对（治②——事件不外溢到同格其他脚本）
        #    ⛔ 成员格不做 Hook 兜底：`route-audit-hook` 类复合词会制造幽灵声称（2026-08-27 实证）
        for seg in _SEG_SPLIT_RE.split(member_col):
            if _NEG_MOUNT.search(seg) and not re.search(r"(?<!退出)(?<!非)实挂", seg):
                continue   # v0.9 否定语义段不认领事件
            evs = _seg_events(seg)
            if not evs:
                continue
            for s in _scripts_seg(seg):
                for e in evs:
                    _claim(s, e)
        # ② 部署格：段内有脚本名 → 只认显式事件并归该脚本（治③跨脚本串味）；
        #    段内无脚本名 → 显式事件或 Hook 兜底，按整组认领（保真实整组声称不误伤）
        for seg in _SEG_SPLIT_RE.split(deploy_col):
            if _NEG_MOUNT.search(seg) and not re.search(r"(?<!退出)(?<!非)实挂", seg):
                continue   # v0.9 否定语义段不认领事件
            seg_scripts = _scripts_seg(seg)
            if seg_scripts:
                evs, targets = _seg_events(seg), seg_scripts
            else:
                evs, targets = (_seg_events(seg) or _seg_hook_fallback(seg)), row_scripts
            if not evs:
                continue
            for s in targets:
                for e in evs:
                    _claim(s, e)
    return claims


# ——————————————————————————————————————————————
# ③ 解析 守卫编写规范.md §四 注册表（已知守卫全集）
# ——————————————————————————————————————————————
def load_registry(doc_path):
    """返回注册表脚本 stem 集合（用于反向检查）。"""
    names = set()
    if not os.path.exists(doc_path):
        return names
    text = open(doc_path, encoding="utf-8").read()
    sec = extract_section(text, r"## 四", r"\n## 五")
    if not sec:
        return names
    for line in sec.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells:
            continue
        # §四 有两种行形：脚本在前（| script.py | 辖区 | …）与辖区在前
        # （| 引擎·免疫自愈 | immunity_l1_draft.py v2.0.0 | 挂载 | 功能…）。
        # 旧版只读 cells[0] ⇒ 辖区在前行里的脚本**全部漏出监管集**（2026-09-18 实测：
        # immunity_l1_draft / antibody_gate / mirror-* / generate_release 等 96→? 在册项），
        # 件⑥回流门禁据此建 = 对自己该守的东西报绿（判据缺一半·假绿）。
        # 只扫前两列：第 3/4 列是功能与真相源说明，里面提到的他脚本不该被当"在册守卫"
        # （否则 ③号孤儿/幽灵 检查会拿散文里的名字报警=假红）。
        row_txt = re.sub(r"~~[^~]*~~", "", line)  # 退役删除线=不在册（先例 load_family_claims T8）
        cells_r = [c.strip() for c in row_txt.strip().strip("|").split("|")]
        for col in cells_r[:2]:
            for m in SCRIPT_RE.finditer(col):
                names.add(os.path.splitext(m.group(1))[0])
    return names


# ——————————————————————————————————————————————
# ③ 三件套校验（§3.0 登记三件套·件①入库）：注册表 ↔ 守卫全宇宙已落地
# ——————————————————————————————————————————————
def scan_guard_universe():
    """返回 (tracked, disk)：
    tracked = 多仓库 git 跟踪基名并集（~/个人AI档案 + 记忆琥珀）
    disk   = 仓库内脚本根 + 跨系统宿主运行时目录 磁盘文件并集
    2026-08-24 根治：原仅 git ls-files(~/个人AI档案) + 扫 3 仓库根 →
    仓库外宿主原生守卫(registry_guards/crossend_guard)与记忆琥珀引擎(amber-checkup)误报 ghost。
    """
    tracked = set()
    for repo in KNOWN_REPOS:
        if not os.path.isdir(repo):
            continue
        try:
            # core.quotepath=false：中文路径不转义（否则 basename 匹配全失效）
            r = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=false",
                                "ls-files"], capture_output=True, text=True)
            tracked |= {os.path.basename(line) for line in r.stdout.splitlines() if line}
        except Exception:
            continue
    disk = set()
    for root in REPO_SCRIPT_ROOTS + EXTERNAL_GUARD_DIRS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in ("node_modules", "__pycache__", ".git")]
            disk.update(filenames)
    return tracked, disk


def check_registry_resolved(registry_stems):
    """返回 (orphans, ghosts)：
    resolved = 多仓库任一 git 跟踪 或 任一已知守卫目录磁盘存在 → 合法（已落地）
    orphans  = 落在仓库内脚本根但 ~/个人AI档案 仓库未跟踪（提示 git add·硬漂移）
    ghosts   = 全宇宙守卫目录均找不到（真缺失·硬漂移）
    2026-08-24 根治：外部宿主目录(WorkBuddy/AutoClaw hooks)与记忆琥珀引擎视为已落地合法位置，
    不再误报 ghost；孤儿判定仅限仓库内脚本根，避免外部系统目录被错判。
    """
    tracked, disk = scan_guard_universe()
    orphans, ghosts = [], []
    for stem in sorted(registry_stems):
        cands = (stem + ".py", stem + ".sh", stem + ".ps1")
        if any(c in tracked for c in cands):
            continue  # 多仓库任一已跟踪 ✓
        if any(c in disk for c in cands):
            # 仓库内脚本根且未跟踪 → 孤儿；外部宿主目录已落地 → 合法跳过
            if any(os.path.exists(os.path.join(r, c)) for r in REPO_SCRIPT_ROOTS for c in cands):
                orphans.append(stem)
        else:
            ghosts.append(stem)
    return orphans, ghosts


# ——————————————————————————————————————————————
# ⑥ 件④哲学回流（2026-09-18 新增）：§四注册表在册 → 家族实例 §二 须提及
# 立起来的原因：守卫编写规范 §3.0 件④ 原文自承「暂无独立机械闸门，靠执行端纪律」——
#   2026-09-15 同型漏项两次（triwich_closeout / skill_selfcontained），2026-09-18 又两次
#   （secret_key_guard / ttl_expiry_guard：§四在册、脚本已入库、钩子实挂，家族实例零命中）。
#   同一条纪律第四次靠人追问才补上 ⇒ 该从自律升物理门禁（记忆判例「自律门禁改物理门禁」）。
# 分级（防假红风暴·G4 预存态透明）：
#   BACKFLOW_STOCK 里的 = 存量债务 → ⚪ 只显形不硬红；不在其中的新缺 = 🔴 计入 drift。
# ——————————————————————————————————————————————
BACKFLOW_STOCK = set([
    # 2026-09-18 首跑实测存量（件④历史欠账·只显形不硬红；⛔新项不得加入本名单，加了就等于把新欠账洗成存量。清账方式=在家族实例 §二 补该脚本的辖区行后从这里删除）
    "check_selfimprove_gate",
    "doenglingz_guard_dsh",
    "doenglingz_slice_watch",
    "evolution_deviation",
    "generate_release",
    "git_commit_safe",
    "hook_protocol",
    "kb_concept_lint",
    "kb_topology_scan",
    "route_evolution_suggest",
    "script_family_check",
    "self_optimization_engine",
    "symlink_guard",
    "teleagent_skill_health_guard",
    "traecode_isolation_guard",
    "traecode_title_namer",
    "triwich_seal",
    "verify_all_skills",
    "verify_resources",
    "verify_skill_version",
    "verify_skill_version_hook",
])


def handoff_claimed(todo_dir):
    """已在册交接单（未闭环）中被点名的脚本名集合——用于给孤儿做「有主/无主」分级。
    ⛔不是降级门禁：无主孤儿仍硬红；有主且未超龄的欠账转 ⚪ 显形（一条账一个主人·
    超龄由 check_handoff_pending 转红）。判据=文件名 stem 是否逐字出现在单内，纯机械。
    （2026-11-29 T1 回灌：本函数 10-06 auto-backup 蒸发·交接单 v1.3 单第 T1 项回灌）"""
    names = set()
    if not os.path.isdir(todo_dir):
        return names
    for fn in sorted(os.listdir(todo_dir)):
        if not (fn.startswith(HANDOFF_PREFIX) and fn.endswith(".md")):
            continue
        text = open(os.path.join(todo_dir, fn), encoding="utf-8", errors="replace").read()
        if HANDOFF_UNCLAIMED not in text and "已闭环" != text.strip()[:0]:
            if "待接单" not in text:
                continue
        for tok in re.findall(r"([A-Za-z_][A-Za-z0-9_]{3,})\.(?:py|sh|ps1)", text):
            names.add(tok)
    return names


def check_philosophy_backflow(registry_stems, family_text, stock=None):
    """返回 (missing, new_debts, stock_debts)：
    missing     = §四在册但家族实例全文无该脚本名词干
    new_debts   = missing - stock   → 硬红（计入 drift）
    stock_debts = missing & stock   → ⚪ 存量显形
    判据取干名（不含扩展名）·全文匹配——宁漏勿误：只抓"完全没提过"的，不抓措辞差异。
    """
    stock = BACKFLOW_STOCK if stock is None else set(stock)
    # 归一比较：家族实例习惯用连字符名（audit-staleness），注册表用下划线（audit_staleness）——
    #   不归一即造 27 条假红（2026-09-18 实测），新门禁上线即噪音=守卫被无视=失效（§八-3 宁漏勿误）
    text = (family_text or "").lower().replace("-", "_")
    missing, new_debts, stock_debts = [], [], []
    for stem in sorted(registry_stems):
        if not stem or stem.lower().replace("-", "_") in text:
            continue
        missing.append(stem)
        (stock_debts if stem in stock else new_debts).append(stem)
    return missing, new_debts, stock_debts

# ——————————————————————————————————————————————
# ④ 查悬空（2026-08-22 反哺·成长箱 PAT-033 族落地）：文档"必做/待落地"项 ↔ 实现痕迹
#   宁漏勿误：仅判定文本可机械提取的 明确绝对路径/脚本名 存在性；
#   语义性（如"已渲染/已接 hook"）不强判——宁可漏掉也不误报（守卫变噪音=被无视=失效）。
# ——————————————————————————————————————————————
PENDING_MARK = re.compile(r"必做|待落地|待决|🔴\s*待|未实现|未落地|待补|接手必做|真实空缺")
# v0.9 撤销语义豁免（2026-11-29·11 假红根治）：行内显式撤销/替代声明=现状声明非待办
#   （实证：三明治工单 L82「✅ 2026-10-08 撤销悬空承诺：seal.py 系 triwich_seal.py 规格简称」、
#   Hermes 路线图「✅ 撤销：patrol.sh 实物 awaken_patrol.sh 已落地」——文档自己销案了，
#   旧判据仍按"必做+脚本名"抓=文档说不欠了仪器还讨债=判据与台账脱钩）。
REVOKED_MARK = re.compile(
    r"撤销悬空|已撤销|撤销[：:]|已落地|已入库|已否决动|零脚本改动|属仪器判据缺口")
ABSOLUTE_PATH = re.compile(r"(?:/Users/[A-Za-z0-9_\-]+|~\b)[A-Za-z0-9_/\.\-\u4e00-\u9fff]+\.(?:json|py|sh|md|js)")


def scan_pending_todo(todo_dir, repo_root, tracked, disk):
    """返回 [{src_line, kind, name, reason}] 悬空项：文档声称"必做/必补"但无落地痕迹。
    空目录/不可读 → []（宁漏勿误·前置条件缺失不放警）。"""
    dangling = []
    if not os.path.isdir(todo_dir):
        return dangling
    for root, dirnames, filenames in os.walk(todo_dir):
        dirnames.sort()
        for fn in sorted(filenames):
            if not (fn.endswith(".md") or fn.endswith(".json")):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, todo_dir)
            if fn.startswith(HANDOFF_PREFIX):
                # 交接单=欠账的**转carry载体**，其正文必然复述被转交项的"必做"原文；
                # 若也参与悬空扫描，一条欠账会被 N 张单复制成 N 条红（守卫变噪音=被无视=失效）。
                # 交接单自身由第④b 项（check_handoff_pending·超龄未接单）守，一条账一个主人。
                # （2026-11-29 T1 回灌：本跳过段随 10-06 auto-backup 蒸发·v0.9 撤销豁免只能
                #   救回带撤销注记的少数形态，补回结构性跳过·与 ④b 一条账一个主人互为正反两面）
                continue
            try:
                text = open(p, encoding="utf-8").read()
            except Exception:
                continue
            # v0.9 文件级撤销豁免（两遍扫描）：撤销注记行提及的脚本 stem=已销案，
            #   同文档内其"必做"声明行不再计悬空（声明与销案异行的实证：
            #   Hermes 路线图声明 L653-654·撤销注记 L656；三明治工单同型）。
            revoked_stems = set()
            for _ln in text.splitlines():
                if REVOKED_MARK.search(_ln):
                    for _m in SCRIPT_RE.finditer(_ln):
                        revoked_stems.add(os.path.splitext(_m.group(1))[0])
            for lineno, line in enumerate(text.splitlines(), 1):
                if not PENDING_MARK.search(line):
                    continue
                if REVOKED_MARK.search(line):
                    continue   # v0.9 撤销语义豁免：行内销案声明=非待办
                if any(os.path.splitext(_m.group(1))[0] in revoked_stems
                       for _m in SCRIPT_RE.finditer(line)):
                    continue   # v0.9 文件级撤销豁免：同文档已销案脚本
                src = f"{rel}:{lineno}"
                for m in ABSOLUTE_PATH.finditer(line):
                    cand = m.group(0).replace("~", os.path.expanduser("~"))
                    if not os.path.exists(cand):
                        dangling.append({"src_line": src, "kind": "file", "name": cand,
                                         "reason": "待办声称必做但目标文件不存在"})
                for m in SCRIPT_RE.finditer(line):
                    stem = os.path.splitext(m.group(1))[0]
                    cands = (stem + ".py", stem + ".sh")
                    if any(c in tracked for c in cands) or any(c in disk for c in cands):
                        continue
                    dangling.append({"src_line": src, "kind": "script", "name": m.group(1),
                                     "reason": "必做项声明的脚本 未入库 且 磁盘不存在"})
    return dangling


# ——————————————————————————————————————————————
# ④c 调度声明源（2026-09-18·工单 D7② 根治·2026-11-29 T1 回灌）：**同一条悬空判据换声明源**，⛔不新建告警通道
#   病灶：原 ④ 只扫「待完成文档的必做项」。但真正每天在跑的是 **launchd 作业 + 链 STEPS**——
#   脚本被调度调用却没被任何仓跟踪（如 growth_chain.sh 的采集/预测棒），纸面上没有一行「必做」，
#   于是"新克隆必丢上游"整类静默。⛔「靠人记得的清单」不是机制（愿景①）。
#   判据与 ④ 同族：盘上存在 且 未入库 ⇒ 悬空；⛔不存在的由 ④/launchd 自身报，不在此重复计账。
# ——————————————————————————————————————————————
SCHED_PLIST_DIR = os.path.expanduser("~/Library/LaunchAgents")
SCHED_CHAIN = os.path.expanduser("[记忆共享中心]/技能配置/growth-box/scripts/growth_chain.sh")
_SCHED_TAIL = re.compile(r"\.(?:py|sh)$")
_SCHED_SKIP_PREFIX = ("/bin/", "/usr/bin/", "/usr/sbin/", "/sbin/")


def _expand_tok(tok):
    tok = tok.strip().strip('"').strip("'")
    tok = tok.replace("$HOME", os.path.expanduser("~"))
    return os.path.normpath(tok) if tok.startswith(("~", "/")) else tok


def sched_refs_from_plist(path):
    """现役 plist 的 ProgramArguments 里指向脚本的 token（含 `/bin/bash x.sh` 的第二参）。"""
    try:
        import plistlib
        with open(path, "rb") as fh:
            d = plistlib.load(fh)
    except Exception:
        return []
    args = d.get("ProgramArguments") or []
    out = []
    for a in (args if isinstance(args, list) else [args]):
        if not isinstance(a, str) or a.startswith(_SCHED_SKIP_PREFIX) or not _SCHED_TAIL.search(a):
            continue
        out.append(_expand_tok(a))
    return out


def sched_refs_from_chain(path):
    """链驱动 STEPS 数组第 2 列（每棒的被执行脚本）。"""
    try:
        text = open(path, encoding="utf-8").read()
    except Exception:
        return []
    m = re.search(r"STEPS=\((.*?)\n\)", text, re.S)
    if not m:
        return []
    out = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        for part in line.split("|"):        # STEPS 行形状：名称|脚本|参数
            part = part.strip().strip('"').strip("'")
            # ⚠️ 变量必须先展开再判存在：未展开的 "$SCRIPT_DIR/x.py" 走 isfile 必 False，
            #    静默 continue 就是**整条链的悬空检测恒绿**（2026-09-18 首跑实测踩中·已致 collector/predictor 漏检）
            part = part.replace("${SCRIPT_DIR}", "$SCRIPT_DIR").replace("$SCRIPT_DIR", os.path.dirname(path))
            if part and _SCHED_TAIL.search(part):
                out.append(_expand_tok(part))
    return out


def tracked_in_repo(repo_root):
    """**被检对象所属仓**的 git 跟踪基名集。
    ⛔DO NOT 用 scan_guard_universe() 的跨仓并集判"已入库"，也 ⛔DO NOT 比**基名**：
    ①并集含 记忆琥珀（备份仓）同名副本；②本仓 发布库/** 里还有镜像副本——两者都会把
    "该路径未被跟踪"掩蔽成"已入库"（2026-09-18 实测 collector/predictor 双双被掩蔽）。
    克隆丢的是**那个路径**，所以判据必须绑"仓内相对路径"整体。
    判据取数绑定被检对象本身——见 §3.4 判据取数律 + §3.5「代理信号冒充直接证据」。"""
    try:
        r = subprocess.run(["git", "-C", repo_root, "-c", "core.quotepath=off", "ls-files"],
                           capture_output=True, text=True, timeout=30)
    except Exception:
        return None                        # 取不到数不放警（宁漏勿误·前置条件缺失）
    if r.returncode != 0:
        return None
    return {x.strip() for x in r.stdout.splitlines() if x.strip()}   # **仓内相对路径**全串


def scan_scheduled_untracked(repo_root, tracked=None, plist_dir=None, chain_file=None):
    """被现役调度/链声明调用、盘上存在却未入库的脚本 → 悬空项（复用 ④ 的有主/无主分级）。"""
    pdir = plist_dir or SCHED_PLIST_DIR
    cfile = chain_file or SCHED_CHAIN
    if tracked is None:
        tracked = tracked_in_repo(repo_root)
        if tracked is None:
            return []
    refs = []
    if os.path.isdir(pdir):
        for fn in sorted(os.listdir(pdir)):
            if not fn.endswith(".plist"):
                # ⛔.disabled/.bak 不是现役声明——退役作业引用过的脚本不该报悬空
                continue
            for t in sched_refs_from_plist(os.path.join(pdir, fn)):
                refs.append(("launchd:" + fn, t))
    for t in sched_refs_from_chain(cfile):
        refs.append(("chain:STEPS", t))
    out, seen = [], set()
    root_abs = os.path.abspath(repo_root) + os.sep
    for src, tok in refs:
        ap = tok if os.path.isabs(tok) else os.path.abspath(os.path.expanduser(tok))
        if not ap.startswith(root_abs):
            continue                       # 仓库外资产不归本仓入库纪律（⛔不替他端记账）
        if not os.path.isfile(ap):
            continue                       # 不存在另有归属：④/launchd 自身报，不重复计账
        rel = os.path.relpath(ap, os.path.abspath(repo_root))
        base = os.path.basename(ap)
        if rel in tracked or base in seen:   # 路径级判定（基名仅用于展示与去重）
            continue
        seen.add(base)
        out.append({"src_line": src, "kind": "script", "name": base,
                    "reason": "被现役调度声明(launchd 作业/链 STEPS)调用但未入库=新克隆必丢上游"})
    return out


# ——————————————————————————————————————————————
# ④b 跨端交接单收件人对账（2026-09-18 Qoder CN·"无人消费的记录是死数据"第 2 实例）
#   病灶：交接单只有纸面流程（status / 处置列），全库实测 0 个解析者（grep "待接单" 仅命中
#   单据自身）⇒ "等别人来接单"完全依赖人记得，违反愿景①。本项即那个缺失的消费者。
#   判据只测可机械提取的两件事：frontmatter date 龄期 + 处置格「⬜ 待接单」行数；
#   语义性回填（对方写了什么处置）不强判——宁可漏也不误报（守卫变噪音=被无视=失效）。
# ——————————————————————————————————————————————
HANDOFF_PREFIX = "跨端交接单"
HANDOFF_UNCLAIMED = "⬜ 待接单"
HANDOFF_AGE_DAYS = 7


def check_handoff_pending(todo_dir, today=None):
    """返回超龄仍未被接单的跨端交接单 [{file, age_days, unclaimed, reason}]。
    缺目录 / 缺 date / 无待接行 → []（宁漏勿误·与 scan_pending_todo 同口径）。"""
    out = []
    if not os.path.isdir(todo_dir):
        return out
    today = today or datetime.date.today()
    for root, dirnames, filenames in os.walk(todo_dir):
        dirnames.sort()
        for fn in sorted(filenames):
            if not (fn.startswith(HANDOFF_PREFIX) and fn.endswith(".md")):
                continue
            p = os.path.join(root, fn)
            try:
                text = open(p, encoding="utf-8").read()
            except Exception:
                continue
            m = re.search(r"^date:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
            if not m:
                continue
            try:
                d0 = datetime.date.fromisoformat(m.group(1))
            except ValueError:
                continue
            n = sum(1 for line in text.splitlines() if HANDOFF_UNCLAIMED in line)
            if n == 0:
                continue
            age = (today - d0).days
            if age < HANDOFF_AGE_DAYS:
                continue
            out.append({"file": os.path.relpath(p, todo_dir), "age_days": age, "unclaimed": n,
                        "reason": f"交接单立单 {age} 天仍有 {n} 行「{HANDOFF_UNCLAIMED}」未被接单/回填"})
    return out


# ——————————————————————————————————————————————
# ⑤ 开发工具/ ↔ scripts_manifest 对账（半边D消费者·机械自校正·2026-08-27 加）
# ——————————————————————————————————————————————
SCRIPT_CENTER_MANIFEST = os.path.join(os.path.expanduser("[记忆共享中心]"), "开发工具", "scripts_manifest.json")
# 2026-11-29 T1 回灌轮顺手根治：上一行曾被塞入绝对路径中段 "~/个人AI档案"——
#   os.path.join 遇绝对段会重置前缀，本机凑巧算对但属硬编码病灶（换机即歪·脱敏面违规），
#   恢复旧版 HOME 相对式。
# 基础设施/构建产物目录（永不含业务脚本·剪枝用）
INFRA_EXCLUDE = {"__pycache__", "node_modules", ".git", "dist", "logs", "_drafts"}
# 全域遍历排除清单（判据⑦⑧ 共用·同源律：两个遍历共用同一份排除清单·⛔不给两判据造两个真相面）
#   记忆琥珀=备份（历史快照同号是它的职责）·归档/存档包=历史留存·真源消副本前备份=迁移留痕
_EXCL_DIRS = {"记忆琥珀", "归档", "存档包", "真源消副本前备份", "__pycache__", ".venv", "node_modules"}
# 已知第三方/子项目目录（合法不入册·与 EXTERNAL_GUARD_DIRS 同源硬编码风格）
KNOWN_SUBPROJECT_EXCLUDE = {
    "DailyHotApi", "Kami", "JsBarcode", "deepseek-harness",
    "five-layer-memory.bak_260815_1154", "video-shotcraft-absorb", "知识联邦引擎",
    "buluotuo-release-sync", "backfill-undo", "guizang-ppt-skill",
    "ian-xiaohei-illustrations", "记忆系统自动化", "未知未知研究",
    "skill-compliance-check", "skill-rehab-tests", "skill-symlink-guard",
    "skill-sync-guard", "skill-version-check", "安装包测试脚本",
    "changelog-guard", "dsh-kb-sync", "Skill路由引擎", "hooks-test",
    "l3_conclusion_guard_tests", "five-layer-memory",
}
BAK_SUFFIX = (".bak", ".bak-20260826-2112", ".bak-202608241050", ".bak-20260826-2206")


def load_manifest_scripts(manifest_path):
    """返回 (reg_rel, excluded_norm)：
    reg_rel       = scripts 数组条目的 path，归一为相对 开发工具/ 的段（如 foo/bar.py）
    excluded_norm = excluded_dir_level 的 path，归一为相对 开发工具/ 的段（如 DailyHotApi）
    用于 ⑤ 开发工具/ ↔ scripts_manifest 对账。"""
    reg_rel, excluded = set(), set()
    if not os.path.exists(manifest_path):
        return reg_rel, excluded
    d = json.load(open(manifest_path, encoding="utf-8"))
    for e in d.get("scripts", []):
        if not (isinstance(e, dict) and "path" in e):
            continue
        # 本检查仅覆盖 开发工具/ 范围（与 manifest.script_center 字段一致）；
        # 自定义层/等其他范围的条目不属本检查域·跳过（避免域外路径拼到开发工具/下误报悬空）
        p = e["path"]
        parts = p.split("/")
        if parts[:2] == [os.path.expanduser("~"), "开发工具"]:
            reg_rel.add("/".join(parts[2:]))
    for e in d.get("excluded_dir_level", []):
        if isinstance(e, dict) and "path" in e:
            excluded.add(e["path"])
    # 归一：剥 "开发工具/" 前缀
    excluded_norm = set()
    for e in excluded:
        parts = e.split("/")
        if parts[:2] == ["开发工具"]:
            excluded_norm.add("/".join(parts[2:]) if len(parts) > 2 else parts[-1])
        else:
            excluded_norm.add(e)
    return reg_rel, excluded_norm


def check_script_center(manifest_path):
    """⑤ 开发工具/ ↔ scripts_manifest 对账（半边D消费者·机械自校正）。

    返回 (orphans, dangling)：
      dangling = manifest 条目声称的脚本在磁盘不存在 → 真漂移（硬·计入 drift）
      orphans  = 开发工具/ 内真实 .py/.sh（在册范围·排除第三方/子项目/备份）但未入册
                 → 仅提示（不计入硬漂移·避免误伤合法不入册目录）

    设计哲学：scripts_manifest 的 scripts 数组 = 唯一真相条目（per-script 各平台自维护）。
    本检查让'文件系统'反向校验它——漂移即报，彻底消除'手填第二副本静默漂移'
    （原 stats 块已删·同病根·01-通用规范 line34）。"""
    reg_rel, excluded_norm = load_manifest_scripts(manifest_path)
    center = os.path.join(os.path.expanduser("[记忆共享中心]"), "开发工具")
    disk = set()
    for root, dirs, files in os.walk(center):
        rel = os.path.relpath(root, center)
        top = rel.split(os.sep)[0]
        # 剪枝：排除 manifest 声明目录 + 已知第三方/子项目 + 基础设施目录
        keep = []
        for d in dirs:
            full_rel = os.path.join(rel, d) if rel != "." else d
            if full_rel in excluded_norm or d in KNOWN_SUBPROJECT_EXCLUDE or d in INFRA_EXCLUDE:
                continue
            keep.append(d)
        dirs[:] = keep
        if rel != "." and (top in KNOWN_SUBPROJECT_EXCLUDE or top in INFRA_EXCLUDE or top in excluded_norm):
            continue
        for fn in files:
            if not (fn.endswith(".py") or fn.endswith(".sh")):
                continue
            if fn.endswith(BAK_SUFFIX):
                continue
            disk.add(os.path.join(rel, fn) if rel != "." else fn)
    # dangling：在册但磁盘无（硬漂移）
    dangling = sorted(p for p in reg_rel if not os.path.exists(os.path.join(center, p)))
    # orphans：磁盘有但未在册（仅提示）
    orphans = sorted(d for d in disk if d not in reg_rel)
    return orphans, dangling


def scan_verdict_debt(scripts):
    """条文一「待裁欠账」纯函数扫描（工单 T3·2026-10-02·Qoder CN·2026-11-29 T1 回灌）。

    verdict 缺失（无键/None/空串）或 =「待裁」→ 计入欠账。
    合法三值（运转件-入包/发布链-不入/开发辅助-不入）及历史已裁标签（'不入-已裁…'）均视为已裁·非欠账。
    ⛔不判归类是否正确（那是归属裁定），只显形「未裁」状态，防待裁欠账静默沉底。"""
    debt = []
    for e in scripts:
        if not isinstance(e, dict):
            continue
        v = e.get("verdict")
        if v is None or (isinstance(v, str) and (v.strip() == "" or v.strip() == "待裁")):
            debt.append({"name": e.get("name"), "path": e.get("path"), "verdict": v})
    return debt


def check_verdict_debt(manifest_path):
    """读 scripts_manifest.json 全量 scripts → scan_verdict_debt（覆盖全库·不限 开发工具/）。"""
    if not os.path.exists(manifest_path):
        return []
    d = json.load(open(manifest_path, encoding="utf-8"))
    return scan_verdict_debt(d.get("scripts", []))


# ——————————————————————————————————————————————
# 主流程
# ——————————————————————————————————————————————
# 自测夹具（守卫编写规范 §3.0·5 自测纪律：新匹配路径必须有负例证据）
# ——————————————————————————————————————————————
def run_selftest():
    """§二 挂载声称配对夹具（2026-09-10 童灵根治轮）。

    覆盖 3 类假阳根因 + 3 类回归护栏，共 8 例：
      假阳档：T2 否定词 / T3 一格多脚本外溢 / T4 跨脚本串味
      幽灵档：T6 成员列 route-audit-hook 复合词 / T7 部署列内嵌他端路径
      护栏档：T1 正例不误伤 / T5 整组声称保全 / T8 退役删除线跳过
    """
    import tempfile
    head = "## 二、家族成员（按辖区分组）\n\n| 辖区 | 成员 | 部署 | 说明 |\n|---|---|---|---|\n"
    tail = "\n\n## 三、落地全案\n"
    mounts = {"a_guard.py", "b_tool.py", "c_guard.py", "d_guard.py",
              "position3_notify.py", "crossend_guard.py"}
    cases = [
        ("T1 单脚本 + 部署格 Stop Hook（正例·防误伤）",
         "| 域 | **a_guard.py**（v1） | **Stop Hook**（常驻） | - |",
         {("a_guard.py", "Stop")}),
        ("T2 否定护栏「不依赖 Hook 事件」（CatPaw 假阳档）",
         "| CatPaw | **a_guard.py**（v0.1）+ **b_tool.py**（v0.1） | **patrol 降级**（launchd 调度·不依赖 Hook 事件） | - |",
         set()),
        ("T3 成员格多脚本外溢（系统日志假阳档）",
         "| 系统日志 | **a_guard.py**（引擎）+ **b_tool.py**（allowlist）+ **c_guard.py**（Stop 链末位收口） | launchd 常驻 | - |",
         {("c_guard.py", "Stop")}),
        ("T4 跨脚本串味（position3 假阳档）",
         "| 岗位3 | **a_guard.py**（launchd 每日） | **调度**（launchd）+ 触达（position3_notify.py 挂 UserPromptSubmit 第5条） | - |",
         {("position3_notify.py", "UserPromptSubmit")}),
        ("T5 整组声称保全（防误伤·registry_guards 真档形态）",
         "| 登记一致性 | **a_guard.py + b_tool.py** | **Stop Hook** | - |",
         {("a_guard.py", "Stop"), ("b_tool.py", "Stop")}),
        ("T6 成员列 route-audit-hook 不误升（2026-08-27 幽灵档）",
         "| Hermes | **c_guard.py**（route-audit-hook 实挂） | **on_session_end**（插件钩子） | - |",
         set()),
        ("T7 部署列内嵌他端路径不误升（2026-09-10 幽灵档）",
         "| Qoder | **a_guard.py**（v1.1） | 首跑即抓他端产物 `hooks/crossend_guard.py` v2.0 | - |",
         set()),
        ("T8 退役删除线行跳过（reply_format_guard 档）",
         "| ~~格式契约~~ | ~~**d_guard.py**~~ **⛔ DEPRECATED** | ~~**Stop Hook**~~ | - |",
         set()),
    ]
    ok = 0
    for title, row, expect in cases:
        fd, path = tempfile.mkstemp(suffix=".md")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(head + row + tail)
            got = set(load_family_claims(path, mounts))
        finally:
            os.unlink(path)
        good = got == expect
        ok += bool(good)
        print("  %s %s" % ("✅" if good else "❌", title))
        if not good:
            print("       期望 %s" % sorted(expect))
            print("       实得 %s" % sorted(got))
    # ⑥ 件④回流纯函数三例：新缺硬红 / 存量不误伤 / 已回流零告警
    bf = [("B1 新缺→硬红", check_philosophy_backflow({"new_guard"}, "")[1] == ["new_guard"]),
          ("B2 存量→⚪不硬红", check_philosophy_backflow({"old_guard"}, "", stock={"old_guard"})[1] == []),
          ("B3 已提及→零告警", check_philosophy_backflow({"ok_guard"}, "| x | **ok_guard.py** | Stop |")[0] == []),
          ("B4 命名变体不误伤（连字符↔下划线）", check_philosophy_backflow({"audit_staleness"}, "| x | audit-staleness / amber-checkup |")[0] == [])]
    for t, g in bf:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))
    # ④b 交接单收件人五例：正例能红 + 四条不误伤（守卫变噪音=被无视=失效）
    TODAY = datetime.date(2026, 9, 18)
    def _mkdoc(name, body):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(body)
        return d
    hp_dirs = {
        "stale": _mkdoc("跨端交接单-A.md", "---\ndate: 2026-09-10\n---\n| T1 | ⬜ 待接单 |\n| T2 | ⬜ 待接单 |\n"),
        "fresh": _mkdoc("跨端交接单-B.md", "---\ndate: 2026-09-18\n---\n| T1 | ⬜ 待接单 |\n"),
        "done": _mkdoc("跨端交接单-C.md", "---\ndate: 2026-09-01\n---\n| T1 | ✅ 已回填 |\n"),
        "nodate": _mkdoc("跨端交接单-D.md", "---\ntitle: 无日期\n---\n| T1 | ⬜ 待接单 |\n"),
        "other": _mkdoc("普通待办.md", "---\ndate: 2026-09-01\n---\n| T1 | ⬜ 待接单 |\n"),
    }
    _stale = check_handoff_pending(hp_dirs["stale"], TODAY)
    hp = [
        ("H1 超龄 8 天 + 2 行待接 → 报（正例·能红）",
         len(_stale) == 1 and _stale[0]["age_days"] == 8 and _stale[0]["unclaimed"] == 2),
        ("H2 当天立单 → 不报（防新单即红）", check_handoff_pending(hp_dirs["fresh"], TODAY) == []),
        ("H3 超龄但处置列已回填 → 不报（接单即消）", check_handoff_pending(hp_dirs["done"], TODAY) == []),
        ("H4 超龄但缺 date 字段 → 不报（宁漏勿误）", check_handoff_pending(hp_dirs["nodate"], TODAY) == []),
        ("H5 非交接单命名的 ⬜ 待接单 → 不误伤", check_handoff_pending(hp_dirs["other"], TODAY) == []),
    ]
    for t, g in hp:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))
    import shutil
    for _d in hp_dirs.values():
        shutil.rmtree(_d, ignore_errors=True)

    # —— ④c 调度声明源夹具（2026-09-18·工单 D7② 根治配套·§3.9 出厂动作·2026-11-29 回灌）——
    import tempfile, plistlib
    sc_tmp = tempfile.mkdtemp(prefix="gdc_sched_")
    repo = os.path.join(sc_tmp, "repo")
    bind = os.path.join(repo, "技能配置", "box", "scripts")
    tools = os.path.join(repo, "开发工具")
    os.makedirs(bind); os.makedirs(tools); os.makedirs(os.path.join(repo, "发布库", "mirror"))
    real = os.path.join(bind, "collector.py")
    mirrored = os.path.join(tools, "awaken_patrol.sh")
    for f in (real, mirrored):
        open(f, "w", encoding="utf-8").write("#!/usr/bin/env python3\n")
    open(os.path.join(repo, "发布库", "mirror", "collector.py"), "w", encoding="utf-8").write("# 镜像副本\n")
    chain = os.path.join(bind, "chain.sh")
    open(chain, "w", encoding="utf-8").write(
        'STEPS=(\n  "采集|$SCRIPT_DIR/collector.py|"\n)\n')
    pdir = os.path.join(sc_tmp, "LaunchAgents")
    os.makedirs(pdir)

    def _mkplist(name, args):
        with open(os.path.join(pdir, name), "wb") as fh:
            plistlib.dump({"Label": name.split(".")[0], "ProgramArguments": args}, fh)

    _mkplist("t.live.plist", ["/bin/bash", mirrored])
    _mkplist("t.disabled.plist.notplist", ["/bin/bash", real])   # 退役作业不参与
    # tracked 只含镜像副本路径（**路径级**判定不得被同名副本掩蔽）
    tr_mirror = {"发布库/mirror/collector.py"}
    tr_real = {"技能配置/box/scripts/collector.py", "开发工具/awaken_patrol.sh"}
    _named = lambda res: {d["name"] for d in res}
    sc = [
        ("SC1 现役 plist 调用未入库脚本 → 报（正例·能红）",
         "awaken_patrol.sh" in _named(scan_scheduled_untracked(repo, {"other.py"}, pdir, chain))),
        ("SC2 已入本仓（路径级 tracked）→ 不报（防误伤）",
         "collector.py" not in _named(scan_scheduled_untracked(repo, tr_real, pdir, chain))),
        ("SC3 退役作业（文件名不以 .plist 结尾）→ 不报（⛔隔离链声明源：链也引用 collector，混着测=扫描域串味）",
         _named(scan_scheduled_untracked(repo, tr_mirror, pdir,
                                        os.path.join(sc_tmp, "no_such_chain.sh"))) == {"awaken_patrol.sh"}),
        ("SC4 链 STEPS 的 $SCRIPT_DIR 必须先展开（不展开=整链恒绿）",
         "collector.py" in _named(scan_scheduled_untracked(repo, tr_mirror, pdir, chain))),
        ("SC5 同名镜像副本不得掩蔽未入库真身（路径级判定回归钉）",
         _named(scan_scheduled_untracked(repo, tr_mirror, pdir, chain)) == {"awaken_patrol.sh", "collector.py"}),
        ("SC6 仓库外资产不代记账（边界）",
         scan_scheduled_untracked(os.path.join(sc_tmp, "repo-empty"), set(), pdir, chain) == []),
    ]
    for t, g in sc:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))

    # —— 件⑪ 估算时间戳夹具（2026-09-18·QCN-20260918-001 反哺·§3.9 出厂动作=变异测试·2026-11-29 回灌）——
    ts_tmp = tempfile.mkdtemp(prefix="gdc_ts_")
    ts_base = os.path.join(ts_tmp, "记忆蓝图", "04_系统文件设计", "哲学")
    os.makedirs(ts_base)
    ts_lines = [
        "- v1.0（2026-09-18 20:5x·甲端）估算形态，该抓",         # 1 命中
        "- v1.1（2026-09-18 20:55·乙端）实取分钟，不该抓",        # 2 合规
        "配比 1:2x 的说明行（无日期前缀），不该抓",                 # 3 误伤防线
        "- （2026-09-18 17:4X）大写 X 变体，该抓",                 # 4 命中
        "两处时间写成 `2026-09-18 06:4x` 是引用坏样例，不该抓",      # 5 反引号内=引用≠自书
    ]
    open(os.path.join(ts_base, "看板.md"), "w", encoding="utf-8").write("\n".join(ts_lines) + "\n")
    open(os.path.join(ts_base, "历史备份.md.bak-20260918"), "w", encoding="utf-8")\
        .write("- v9.9（2026-09-18 09:1x）备份件，不该抓\n")
    f_all, a_all, e_all = scan_estimated_timestamps(ts_tmp)
    hit_lines = sorted(i["line"] for i in f_all)
    ts_rel = "记忆蓝图/04_系统文件设计/哲学/看板.md"
    # TS8/TS9：两条通道各自都要被测到——只测降级通道＝主通道（git）零覆盖＝又一处扫描域错位
    g_hits, g_err = _ts_grep_hits(ts_tmp)          # 非 git 目录 → 必须报"不可评估"，不得静默 0 命中
    git_tmp = tempfile.mkdtemp(prefix="gdc_tsgit_")
    subprocess.run(["git", "init", "-q", git_tmp], capture_output=True)
    gi_base = os.path.join(git_tmp, "记忆蓝图", "04_系统文件设计", "哲学")
    os.makedirs(gi_base)
    open(os.path.join(gi_base, "看板.md"), "w", encoding="utf-8").write(
        "- v2.0（2026-09-18 20:7x·域外也要管）git 通道命中\n")
    open(os.path.join(git_tmp, "包内镜像.md"), "w", encoding="utf-8").write(
        "- v9（2026-09-18 09:9x）在 发布库 之外·本例直接放根下用于对照\n")
    os.makedirs(os.path.join(git_tmp, "发布库"))
    open(os.path.join(git_tmp, "发布库", "看板.md"), "w", encoding="utf-8").write(
        "- v3（2026-09-18 08:8x）派生镜像，不该抓\n")
    subprocess.run(["git", "-C", git_tmp, "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", git_tmp, "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "-qm", "fixture"], capture_output=True)
    gf, ga, ge = scan_estimated_timestamps(git_tmp)
    ts_cases = [
        ("TS1 估算形态（20:5x / 17:4X）→ 检出且只检这两行（正例·能红）", hit_lines == [1, 4]),
        ("TS2 实取分钟 20:55 不误伤（防假红）", 2 not in hit_lines),
        ("TS3 无日期前缀的 `1:2x` 不误伤（判据须绑日期时间形态）", 3 not in hit_lines),
        ("TS4 .bak 备份不是现役声明 → 不进扫描域",
         all(i["rel"] != "记忆蓝图/04_系统文件设计/哲学/历史备份.md.bak-20260918" for i in f_all)),
        ("TS5 存量名单内（按版本 token 键）→ 显形不硬红",
         (lambda k: (scan_estimated_timestamps(ts_tmp, stock=k)[0] == []
                     and len(scan_estimated_timestamps(ts_tmp, stock=k)[1]) == 2))
         ({_ts_key(ts_rel, l) for l in (ts_lines[0], ts_lines[3])})),
        ("TS6 到期（today>TS_STOCK_DEADLINE）→ 存量自动转红",
         len(scan_estimated_timestamps(ts_tmp, stock={_ts_key(ts_rel, ts_lines[0]),
                                                     _ts_key(ts_rel, ts_lines[3])},
                                      today="2099-01-01")[0]) == 2),
        ("TS12 反引号内引用坏样例 → 词面命中不算行为命中（负例）", 5 not in hit_lines),
        ("TS12b 变异：关闭 code-span 剔除后第 5 行必须转红（证明该例外在干活）",
         (lambda before: (globals().update({"TS_EXCLUDE_CODESPAN": False}),
                          _again := sorted(i["line"] for i in scan_estimated_timestamps(ts_tmp)[0]),
                          globals().update({"TS_EXCLUDE_CODESPAN": True}),
                          before == [1, 4] and _again == [1, 4, 5])[-1])(hit_lines)),
        ("TS7 键须随版本号稳定：同一行改措辞后仍算存量（防自造假红风暴）",
         (lambda k0: k0 == _ts_key(ts_rel, "- v1.0（2026-09-18 20:5x·甲端）换了措辞仍然同一版本行"))(
             _ts_key(ts_rel, ts_lines[0]))),
        ("TS8 非 git 环境→通道异常必须显形（⛔不得静默成「零命中＝通过」）",
         bool(g_err) and bool(e_all) and len(f_all) == 2),
        ("TS9 git 快通道在岗：命中 2 条＋err 为空（主通道零覆盖＝又一处扫描域错位）",
         ge == "" and len(gf) == 2),
        ("TS10 扫描域＝行为的域：git 通道扫到 记忆蓝图 之外的文件（不再按目录切）",
         any(not i["rel"].startswith("记忆蓝图") for i in gf)),
        ("TS11 发布库/ 派生镜像不入域（防双本账双计）",
         all("发布库" not in i["rel"] for i in gf + ga)),
    ]
    for t, g in ts_cases:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))

    # —— 件⑫ 封禁守卫复活通道夹具（2026-09-22·D25 根治配套·§3.9 出厂动作=变异测试·2026-11-29 回灌）——
    bg_tmp = tempfile.mkdtemp(prefix="gdc_bg_")
    bg_root = os.path.join(bg_tmp, "发布库", "五层记忆系统", "包A")
    os.makedirs(bg_root)
    open(os.path.join(bg_root, "setup.sh"), "w", encoding="utf-8").write(
        'run_guard reply_format python3 "$S/reply_format_guard.py"\n'   # 1 接线→检
        "### 守卫2：~~l3_conclusion_guard~~ ⛔已退役\n")                # 2 退役→跳
    open(os.path.join(bg_root, "SKILL.md"), "w", encoding="utf-8").write(
        "### 守卫1：reply_format_guard（回复格式守卫）\n"                 # 3 教导→检
        "### 守卫3：l3_conclusion_guard（L3结论守卫）\n"                 # 4 教导→检
        "- v1.2.10 (2026-08-12)：补登记 reply_format_guard.py\n"        # 5 版本史→跳
        "// 否则 l3_conclusion_guard 读最后分片（中性提及）\n")           # 6 无.py→不检
    open(os.path.join(bg_root, "CHANGELOG.md"), "w", encoding="utf-8").write(
        'run_guard x python3 "$S/reply_format_guard.py"\n')             # 7 CHANGELOG→不入域
    open(os.path.join(bg_root, "old.sh.bak-20260901"), "w", encoding="utf-8").write(
        'run_guard x python3 "$S/l3_conclusion_guard.py"\n')            # 8 .bak→不入域
    bg_bp = os.path.join(bg_tmp, "记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学")
    os.makedirs(bg_bp)
    open(os.path.join(bg_bp, "配方.md"), "w", encoding="utf-8").write(
        '{ "command": "python3 ~/x/l3_conclusion_guard.py" }\n')        # 9 通道③(第二根)→检
    open(os.path.join(bg_root, "半退役.md"), "w", encoding="utf-8").write(
        "### 守卫9：l3_conclusion_guard（新装指引）\n"                    # 10 无同行标记→检
        "（本守卫 2026-08-13 已退役——退役标记不在同行，故不豁免）\n")       # 11 标注跨行→无效
    bg_fresh, bg_aged, bg_err2 = scan_banned_guard_channels(bg_tmp)
    bg_keys = {i["key"] for i in bg_fresh}
    bg_rel = "发布库/五层记忆系统/包A"
    bg_cases = [
        ("BG1 接线形态（<name>.py 被调用）→ 检出（正例·能红）",
         ("%s/setup.sh@reply_format_guard" % bg_rel) in bg_keys),
        ("BG2 教导形态（守卫N：<name>）＋接线 → 检出 5 条（含第二根域）",
         len(bg_fresh) == 5),
        ("BG3 同行退役标记（~~删除线~~+已退役）→ 跳过",
         ("%s/setup.sh@l3_conclusion_guard" % bg_rel) not in bg_keys),
        ("BG4 版本史行（`- v1.2.10 (…)` 上的 .py）→ 跳过",
         not any(i["rel"].endswith("SKILL.md") and i["line"] == 5 for i in bg_fresh)),
        ("BG5 CHANGELOG.md → 不入扫描域",
         not any(i["rel"].endswith("CHANGELOG.md") for i in bg_fresh + bg_aged)),
        ("BG6 .bak 文件 → 不入扫描域",
         not any(".bak" in i["rel"] for i in bg_fresh + bg_aged)),
        ("BG7 中性提及（无 .py 无 守卫N）→ 不误伤",
         not any(i["line"] == 6 for i in bg_fresh)),
        ("BG8 存量键 → ⚪不硬红（新犯归零·存量 5）",
         scan_banned_guard_channels(bg_tmp, stock=bg_keys)[0] == []
         and len(scan_banned_guard_channels(bg_tmp, stock=bg_keys)[1]) == 5),
        ("BG9 到期（today>BANNED_GUARD_DEADLINE）→ 存量自动转红",
         len(scan_banned_guard_channels(bg_tmp, stock=bg_keys, today="2099-01-01")[0]) == 5),
        ("BG10 多根域在岗：第二根「布洛陀脚本架构设计哲学」命中（D25 通道③）",
         "记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/配方.md@l3_conclusion_guard" in bg_keys),
        ("BG11 退役标记「必须在同行」：跨行标注不豁免（D25 专属夹具）",
         "%s/半退役.md@l3_conclusion_guard" % bg_rel in bg_keys),
    ]
    for t, g in bg_cases:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))

    # —— MUT 变异自检（§3.9 红线物理承接·2026-09-18 你定「把自测红线写进 §3.9 开头」）——
    #   不碰生产文件：用**输入侧等价变异**（把全部候选路径都当作已入库＝tracked 恒真）置假判据，
    #   断言检出必须归零。归零失败=tracked 这条判据根本没被读＝自测绿而判据死（本日 3 案同型）。
    _mut_all = {"技能配置/box/scripts/collector.py", "开发工具/awaken_patrol.sh"}  # 全部候选视作已入库
    _mut_hit = _named(scan_scheduled_untracked(repo, _mut_all, pdir, chain))
    mut_ok = (_mut_hit == set())
    print("  %s MUT:%s ④c 判据置假（全量视作已入库）→ 检出 %d 项（应为 0）"
          % ("✅" if mut_ok else "❌", "OK" if mut_ok else "FAIL", len(_mut_hit)))
    ok += bool(mut_ok)
    # 件⑪ 同款变异：把扫到的全部估算形态塞进 stock（＝判据恒假）→ 新犯必须归零
    _ts_mut = {i["key"] for i in f_all}
    ts_mut_ok = (scan_estimated_timestamps(ts_tmp, stock=_ts_mut)[0] == [] and len(_ts_mut) == 2)
    print("  %s MUT:%s 件⑪ 判据置假（全量视作存量）→ 新犯 %d 处（应为 0）·夹具命中 %d（应为 2）"
          % ("✅" if ts_mut_ok else "❌", "OK" if ts_mut_ok else "FAIL",
             len(scan_estimated_timestamps(ts_tmp, stock=_ts_mut)[0]), len(_ts_mut)))
    ok += bool(ts_mut_ok)
    # 件⑫ 同款变异：把全部检出塞进 stock（＝判据恒假）→ 新犯必须归零
    _bg_mut = {i["key"] for i in bg_fresh}
    bg_mut_ok = (scan_banned_guard_channels(bg_tmp, stock=_bg_mut)[0] == [] and len(_bg_mut) == 5)
    print("  %s MUT:%s 件⑫ 判据置假（全量视作存量）→ 新犯 %d 处（应为 0）·夹具命中 %d（应为 5）"
          % ("✅" if bg_mut_ok else "❌", "OK" if bg_mut_ok else "FAIL",
             len(scan_banned_guard_channels(bg_tmp, stock=_bg_mut)[0]), len(_bg_mut)))
    ok += bool(bg_mut_ok)
    # —— 件⑬ U+FFFD 夹具（D21·2026-09-26·§3.9 出厂动作=变异测试·2026-11-29 回灌）——
    ff_tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(ff_tmp, '技能配置'))
    open(os.path.join(ff_tmp, '技能配置', 'a.md'), 'w', encoding='utf-8').write(
        '# t\n| \ufffd\ufffd 反哺层级 | x |\n| 🧬 反哺层级 | y |\n干净行\n')
    open(os.path.join(ff_tmp, '技能配置', 'b.md'), 'w', encoding='utf-8').write('无损坏\n')
    _ff_tr = {'技能配置/a.md', '技能配置/b.md'}
    _f0, _a0, _e0 = scan_replacement_char(ff_tmp, tracked=_ff_tr, stock=set())
    _k0 = {i['key'] for i in _f0}
    _f1, _a1, _ = scan_replacement_char(ff_tmp, tracked=_ff_tr, stock=_k0)
    _f2, _a2, _ = scan_replacement_char(ff_tmp, tracked=_ff_tr, stock=_k0, today='2099-01-01')
    _f3, _a3, _e3 = scan_replacement_char(ff_tmp, tracked=set(), stock=set())
    ff_cases = [
        ("FF1 未入存量 → 新犯 1 处（键=路径@后8字）", len(_f0) == 1 and list(_k0) == ['技能配置/a.md@反哺层级|x|']),
        ("FF2 同键入存量 → 新犯 0·存量 1", _f1 == [] and len(_a1) == 1),
        ("FF3 到期（today>DEADLINE）→ 存量自动转红", len(_f2) == 1 and _a2 == []),
        ("FF4 扫描域为空 → err 显形（⛔不静默通过）", _f3 == [] and bool(_e3)),
    ]
    for t, g in ff_cases:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))
    _ff_mut = {i['key'] for i in _f0}
    ff_mut_ok = (scan_replacement_char(ff_tmp, tracked=_ff_tr, stock=_ff_mut)[0] == [] and len(_ff_mut) == 1)
    print("  %s MUT:%s 件⑬ 判据置假（全量视作存量）→ 新犯 %d 处（应为 0）·夹具命中 %d（应为 1）"
          % ("✅" if ff_mut_ok else "❌", "OK" if ff_mut_ok else "FAIL",
             len(scan_replacement_char(ff_tmp, tracked=_ff_tr, stock=_ff_mut)[0]), len(_ff_mut)))
    ok += bool(ff_mut_ok)
    shutil.rmtree(ff_tmp, ignore_errors=True)
    # 条文一待裁欠账夹具（工单 T3·纯函数双向·负例证据 §3.0·2026-11-29 回灌）
    _vd = [
        ("VD1 待裁→显形", [{"name": "a", "verdict": "待裁", "path": "p"}], 1),
        ("VD2 缺失→显形", [{"name": "b", "path": "p"}], 1),
        ("VD3 已裁+历史标签→不显形",
         [{"name": "c", "verdict": "运转件-入包", "path": "p"},
          {"name": "d", "verdict": "不入-已裁·理由见note", "path": "p"}], 0),
    ]
    for _t, _scr, _exp in _vd:
        _g = len(scan_verdict_debt(_scr)) == _exp
        ok += bool(_g)
        print("  %s %s" % ("✅" if _g else "❌", _t))
    # 件⑭ 文档结构四例：正例能红 + 合规文档零告警（守卫变噪音=被无视=失效·2026-11-29 回灌）
    st_dirs = []

    def _mk2(name, body):
        d = tempfile.mkdtemp()
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
        st_dirs.append(d)
        return p

    p_ok = _mk2("ok.md", "---\ntitle: T\ntype: spec\n"
                         "# 前值 version: v1.0（2026-01-01）\ndate: 2026-01-01\n"
                         "summary: 一行摘要\ntags: [a, b]\n---\n\n## 一、甲\n\n## 二、乙\n")
    p_dup = _mk2("dup.md", "---\ntitle: T\n---\n\n## 一、甲\n\n## 一、乙\n")
    p_fm = _mk2("fm.md", "---\ntitle: T\n#### 2.2.8 某节（2026-10-02）\n\n"
                         "date: 2026-10-02\n---\n\n正文\n")
    p_fold = _mk2("fold.md", "---\ntitle: T\nsummary: 首行\n续行内容被硬折行\n---\n\n正文\n")
    p_unc = _mk2("unc.md", "---\ntitle: T\ndate: 2026-10-02\n")
    # S6 防假阳：中文注释用全角「：」——2026-10-05 首跑实测误判形态，钉死
    p_cjk = _mk2("cjk.md", "---\ntitle: T\n# 补记（2026-10-01）：本文件条目体已改\ndate: 2026-10-02\n---\n")
    # S9 防假阳（2026-11-29 回灌轮加固①）：缩进块标量续行（折叠 summary·合法 YAML）→ 不判插穿
    p_foldblk = _mk2("foldblk.md", "---\ntitle: T\nsummary: >\n  **v1.1.53（2026-11-17 08:20·甲端·回流）：§二 补行\n\n  **v1.1.52（2026-11-13·乙端）：续条\n"
                                   "date: 2026-11-17\n---\n\n正文\n")
    # S10 防假阳（2026-11-29 回灌轮加固②）：章节内重启编号（不同 ## 父节各自 一、二、三）→ 不撞
    p_restart = _mk2("restart.md", "---\ntitle: T\n---\n\n## 甲章\n\n### 一、病根\n### 二、候选刀\n\n## 乙章\n\n### 一、病根\n### 二、受限根治\n")
    # S7/S8 归档不追诉夹具：目录名含「归档」／文件名含「归档」
    _ar_dir = tempfile.mkdtemp()
    os.makedirs(os.path.join(_ar_dir, "归档"), exist_ok=True)
    st_dirs.append(_ar_dir)
    with open(os.path.join(_ar_dir, "归档", "bad.md"), "w", encoding="utf-8") as f:
        f.write("---\ntitle: T\n---\n\n## 一、甲\n\n## 一、乙\n")
    _ar_dir2 = tempfile.mkdtemp()
    st_dirs.append(_ar_dir2)
    with open(os.path.join(_ar_dir2, "某规范_单文件版_归档20260813.md"), "w",
              encoding="utf-8") as f:
        f.write("---\ntitle: T\n---\n\n## 八、甲\n\n## 八、乙\n")
    # 2026-11-29 回灌轮加固：S7/S8 原版裸跑 _collect_struct_targets 会连带 DEFAULT_STRUCT_DIRS
    #   （真实记忆蓝图）一起进判据 ⇒ 自测依赖「仓状态干净」这个脆弱前提（5 周后真实蓝图有结构债
    #   即假红）。自测夹具必须与仓状态隔离（§3.9 纪律）——临时把默认域换成夹具目录再跑。
    _save_dsd = list(DEFAULT_STRUCT_DIRS)
    globals()["DEFAULT_STRUCT_DIRS"] = [_ar_dir, _ar_dir2]
    try:
        st = [
            ("S1 合规文档 → 零告警（防假阳性·含注释行与缩进键）", check_doc_structure([p_ok]) == []),
            ("S2 同级标题撞号 → 抓", len([x for x in check_doc_structure([p_dup])
                                    if x["kind"] == "head_dup"]) == 1),
            ("S3 frontmatter 被正文标题插穿 → 抓", len([x for x in check_doc_structure([p_fm])
                                                if x["kind"] == "fm_body"]) >= 1),
            ("S4 summary 硬折行（非 YAML 续行）→ 抓", len([x for x in check_doc_structure([p_fold])
                                                  if x["kind"] == "fm_body"]) == 1),
            ("S5 frontmatter 未闭合 → 抓", len([x for x in check_doc_structure([p_unc])
                                          if x["kind"] == "fm_unclosed"]) == 1),
            ("S6 全角冒号中文注释 → 不误伤（防假阳·首跑实证形态）",
             check_doc_structure([p_cjk]) == []),
            ("S7 归档/ 目录下 → 不追诉（防噪音·递归首跑 2 处全在 归档/）",
             check_doc_structure(_collect_struct_targets([], [_ar_dir])) == []),
            ("S8 文件名含「归档」→ 不追诉",
             check_doc_structure(_collect_struct_targets([], [_ar_dir2])) == []),
            ("S9 缩进 YAML 块续行（折叠 summary）→ 不误伤（加固①·合法形态实证）",
             check_doc_structure([p_foldblk]) == []),
            ("S10 章节内重启编号（不同父节各自一二三）→ 不撞（加固②·现行约定实证）",
             check_doc_structure([p_restart]) == []),
            ("S10b 根级真撞号仍抓（加固②不放松：「## 一、」根级两次）",
             len([x for x in check_doc_structure([p_dup])
                  if x["kind"] == "head_dup"]) == 1),
        ]
    finally:
        globals()["DEFAULT_STRUCT_DIRS"] = _save_dsd
    for t, g in st:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))
    for _d in st_dirs:
        shutil.rmtree(_d, ignore_errors=True)
    shutil.rmtree(sc_tmp, ignore_errors=True)
    shutil.rmtree(ts_tmp, ignore_errors=True)
    shutil.rmtree(git_tmp, ignore_errors=True)
    shutil.rmtree(bg_tmp, ignore_errors=True)

    # —— ⑦ 撞号判据夹具（2026-10-07 v1.1 扩面·字母后缀段号；v1.2 扩面·CHANGELOG 版本号）——
    import tempfile as _tf, shutil as _sh
    with _tf.TemporaryDirectory() as _td:
        _mb = os.path.join(_td, "记忆蓝图"); os.makedirs(_mb)
        # C 形态夹具（版本号撞号）——与 A/B 同文件共存，验三形态互不干扰
        open(os.path.join(_mb, "dup_seed_clog.md"), "w", encoding="utf-8").write(
            "- **v1.3.126（2026-10-11·Hermes·甲）**：条目甲\n"
            "- **v1.3.126（2026-10-11·Hermes·乙）**：条目乙（同裸号·真撞号·必红）\n"
            "- **v1.3.125-H（2026-10-10·Hermes·丙）**：带后缀\n"
            "- **v1.3.126-H（2026-10-11·Hermes·丁）**：带后缀（与裸号并存·L53 正解·必绿）\n"
            "- **v1.3.127-H（2026-10-11·Hermes·戊）**：同后缀重复（真撞号·必红·供 C4）\n"
            "- **v1.3.127-H（2026-10-11·Hermes·己）**：同后缀重复（真撞号·必红·供 C4）\n"
            "- **v1.3.128-Q（2026-10-11·Hermes·庚）**：另一端的独立后缀·只此一次（必绿·供 C3）\n"
            "- **v1.14.9·C6熔断器修复（P1）**：同版本多子条目甲（必绿·供 C7）\n"
            "- **v1.14.9·YAML触发词修正（命名修正）**：同版本多子条目乙（必绿·供 C7）\n"
            "- **v0.1.3 做法（收敛后的正解）**：空格+子标题甲（必绿·供 C8）\n"
            "- **v0.1.3 新增第三道（疑问词裸奔）**：空格+子标题乙（必绿·供 C8）\n"
            "- **v2.0.1（2026-10-11·Qoder CN·条目壬）**：完整条目甲（真撞号·必红·供 C9）\n"
            "- **v2.0.1（2026-10-11·WorkBuddy·条目癸）**：完整条目乙（真撞号·必红·供 C9）\n"
            # ── v1.4 扩面（2026-10-23·两段式版本号纳入 + 版本条目形态限定）──
            "- **v1.9（2026-10-13·Qoder CN·条目壬）**：两段式甲（真撞号·必红·供 C10）\n"
            "- **v1.9（2026-10-13·Qoder CN·条目癸）**：两段式乙（真撞号·必红·供 C10）\n"
            "- **v1.135（2026-10-07·Zwork·条目子）**：两段式丙（真撞号·必红·供 C10）\n"
            "- **v1.135（2026-10-07·Qoder CN·条目丑）**：两段式丁（真撞号·必红·供 C10）\n"
            "- **v1.135-Q（2026-10-07·Qoder CN·条目寅）**：带端后缀（与裸号并存·L53 正解·必绿·供 C11）\n"
            "- **v2.0 新增**：无括号非版本条目（题目条目·必绿·供 C12）\n"
            "- **v2.0 新增**：无括号非版本条目二（同号·仍必绿·供 C12）\n"
            "- **v3.7 追加说明（无日期·非版本条目）**：无日期括号（必绿·供 C13）\n"
            "- **v3.7 追加说明二（无日期·非版本条目）**：同号·仍必绿（必绿·供 C13）\n"
            "本文提及 v1.3.999 但不构成条目（非 bullet·必绿）\n")
        # C14 夹具：发布库/ 下两段式撞号（随包快照非活源·判据⑦ 专属排除）
        _pub = os.path.join(_td, "发布库", "记忆架构"); os.makedirs(_pub)
        open(os.path.join(_pub, "发布件.md"), "w", encoding="utf-8").write(
            "- **v4.0（2026-04-23）**：发布快照条目甲\n"
            "- **v4.0（2026-04-21）**：发布快照条目乙（真撞号但属发布库·必绿·供 C14）\n")
        open(os.path.join(_mb, "dup_seed.md"), "w", encoding="utf-8").write(
            "#### 3.4·扩F 甲律（正例锚）\n正文\n#### §3.4·扩F 乙律（同号病灶）\n"
            "## 条文 7 丙\n## 条文 7 丁\n## 条文 28\n## 条文 28·附 合法派生\n"
            "#### 3.5·扩F 戊（父节不同·合法）\n#### 3.4·扩 己（无字母后缀·不判）\n")
        _hits = {os.path.basename(fp): d for fp, d in check_article_duplication(_td)}
        _d = _hits.get("dup_seed.md", {})
        _c = _hits.get("dup_seed_clog.md", {})
        ad = [
            ("A1 同文件两个 3.4·扩F → 报红（本次真病灶形态）",
             "3.4·扩F" in _d and _d.get("3.4·扩F") == 2),
            ("A2 同文件两个 条文 7 → 仍报红（A形态回归护栏）",
             "条文 7" in _d),
            ("A3 3.5·扩F 与 3.4·扩F 并存 → 各自独立不互撞（防假红）",
             "3.5·扩F" not in _d),
            ("A4 条文28 + 条文28·附 派生号 → 不判撞（防假红·既有annex规则对⑦B同步生效域）",
             "条文 28" not in _d),
            # ── C 形态（2026-10-11 v1.2 扩面·Hermes 撞号案）──
            ("C1 同裸号 v1.3.126 出现两次 → 报红（本次真病灶形态）",
             _c.get("版本 v1.3.126") == 2),
            ("C2 裸号 v1.3.126 与带后缀 v1.3.126-H 并存 → 不判撞（L53「后加者让号加后缀」正解·防假红）",
             "版本 v1.3.126-H" not in _c),
            ("C3 不同端后缀 v1.3.128-Q 只出现一次 → 不判撞（后缀≠免撞金牌·但单独出现本就不该撞）",
             "版本 v1.3.128-Q" not in _c),
            ("C4 同后缀 v1.3.127-H 出现两次 → 仍报红（后缀不是免撞金牌）",
             _c.get("版本 v1.3.127-H") == 2),
            ("C5 非 bullet 行里的版本号字面量 → 不判撞（只认条目行·防假红）",
             not any(str(k).startswith("版本 v1.3.999") for k in _c)),
            ("C6 A/B/C 三形态同目录并存 → 互不干扰（A 形态结论不因 C 加入而变）",
             _d.get("3.4·扩F") == 2 and _d.get("条文 7") == 2),
            # ── v1.3 扩面（同版本多子条目豁免·2026-10-11 全域扫描实证 4 处假红后补）──
            ("C7 `v1.14.9·C6熔断器` 与 `v1.14.9·YAML修正` → 不判撞（同版本多子条目·正常记账·防假红）",
             "版本 v1.14.9" not in _c),
            ("C8 `v0.1.3 做法` 与 `v0.1.3 新增第三道` → 不判撞（空格+子标题·同族形态）",
             "版本 v0.1.3" not in _c),
            ("C9 两条各自完整的 `v2.0.1（端·条目）` → 仍报红（⛔ 豁免不收纵到放过真撞号）",
             _c.get("版本 v2.0.1") == 2),
            # ── v1.4 扩面（2026-10-23·MiniMax Code 端·两段式纳入 + 版本条目形态限定）──
            ("C10 两段式 `v1.9（日期·端）` 两次 → 报红（扩面真病灶：09 表原 4 组撞号即此形态）",
             _c.get("版本 v1.9") == 2),
            ("C10b 两段式 `v1.135（日期·端）` 两次 → 报红（06 号原撞号形态）",
             _c.get("版本 v1.135") == 2),
            ("C11 两段式带端后缀 `v1.135-Q` 与裸号并存 → 不判撞（L53「后加者让号加端后缀」正解）",
             "版本 v1.135-Q" not in _c),
            ("C12 `**v2.0 新增**`（无括号·非版本条目·eval-set 实测形态）→ 不判撞（防扩面假红）",
             "版本 v2.0" not in _c),
            ("C13 `**v3.7 追加说明（无日期）**`（括号无日期·非版本条目）→ 不判撞（版本条目形态限定）",
             "版本 v3.7" not in _c),
            ("C14 `发布库/` 下两段式撞号 → 不判（随包快照非活源·判据⑦专属排除·⛔不改共用排除表）",
             "版本 v4.0" not in _c),
        ]
        _sh.rmtree(_mb, ignore_errors=True)
    # —— ⑧ 官方源引用符号在位性夹具（2026-10-11 v1.2.253·Hermes 行号漂移案）——
    #   双向：真符号在位→绿｜假符号（编的名）→红｜他端口径词/否定语境→豁免不红
    with _tf.TemporaryDirectory() as _td8:
        _repo = os.path.join(_td8, "repo"); os.makedirs(_repo)
        _off = os.path.join(_td8, "hermes-agent", "hermes_cli"); os.makedirs(_off)
        _ag = os.path.join(_td8, "hermes-agent", "agent"); os.makedirs(_ag)
        open(os.path.join(_off, "plugins.py"), "w", encoding="utf-8").write(
            "VALID_HOOKS = {'pre_llm_call'}\n\ndef invoke_hook(hook_name):\n    return []\n")
        open(os.path.join(_ag, "turn_context.py"), "w", encoding="utf-8").write(
            "from agent.title_generator import start_title_upgrade\n")
        # 本端自有脚本（治尺夹具·假红根因形态：自家符号与官方源引用同窗）
        _loc = os.path.join(_repo, "脚本中心"); os.makedirs(_loc)
        open(os.path.join(_loc, "local_script.py"), "w", encoding="utf-8").write(
            "def local_only_symbol():\n    return 1\n\nLOCAL_ONLY_CONST = 2\n")
        open(os.path.join(_repo, "ref_seed.md"), "w", encoding="utf-8").write(
            "见 `hermes_cli/plugins.py` 的 `invoke_hook()` 派发钩子（真符号·必绿）\n"
            "`VALID_HOOKS` 是内核合法集（真符号·必绿）\n"
            "调 `turn_context.py` 的 `start_title_upgrade`（真符号·必绿）\n"
            "`hermes_cli/plugins.py` 的 `totally_fake_symbol_xyz` 不在源里（假符号·紧邻官方 .py·必红·判据有牙）\n"
            "官方源 `plugins.py` 旁有本端 `local_only_symbol` 与编造的 `another_fake_symbol_xyz`（同窗·自家符号必绿+编造必红）\n"
            "他端 `UserPromptSubmit`/`Stop` 事件对照（他端口径词·豁免不红）\n"
            "共用件要 `transcript_path`·而 Hermes 没有该字段（否定语境·豁免不红）\n")
        _save_dir, _save_core = _OFFICIAL_SRC_DIR, dict(_OFFICIAL_CORE)
        try:
            globals()["_OFFICIAL_SRC_DIR"] = os.path.join(_td8, "hermes-agent")
            globals()["_OFFICIAL_CORE"] = {"plugins.py": "hermes_cli/plugins.py", "turn_context.py": "agent/turn_context.py"}
            _od = check_official_ref_integrity(_repo)
        finally:
            globals()["_OFFICIAL_SRC_DIR"], globals()["_OFFICIAL_CORE"] = _save_dir, _save_core
        _bad = {(b, sy) for _fp, b, sy, _ln in _od}
        dd = [
            ("D1 真符号 `invoke_hook` 在位 → 不报（防假绿·判据有效性）", ("plugins.py", "invoke_hook") not in _bad),
            ("D2 假符号 `totally_fake_symbol_xyz` 编造 → 报红（真病灶形态·判据有牙）", ("plugins.py", "totally_fake_symbol_xyz") in _bad),
            ("D4 本端自有符号 `local_only_symbol`（本地 .py 有·官方源无）与官方源引用同窗 → 不报（治尺·假红根治）", ("plugins.py", "local_only_symbol") not in _bad),
            ("D5 同窗编造符号 `another_fake_symbol_xyz`（本地 .py 也无）→ 仍报红（豁免不放松·与 D4 同窗对偶）", ("plugins.py", "another_fake_symbol_xyz") in _bad),
            ("D3 他端口径词 `UserPromptSubmit`/`Stop` → 豁免不报（跨端对照词非官方符号·防假红）", ("plugins.py", "UserPromptSubmit") not in _bad and ("plugins.py", "Stop") not in _bad),
            ("D4 否定语境 `transcript_path`（没有该字段） → 豁免不报（论证缺失·符号查无是论点·防假红）", ("turn_context.py", "transcript_path") not in _bad),
        ]
        for t, g in dd:
            ok += bool(g)
            print("  %s %s" % ("✅" if g else "❌", t))
    # —— ⑨⑩ 自身语法可解析夹具（2026-11-11·看板 v1.223 YAML 断案 + registrar help 崩案）——
    #   双向断言：真病灶必红（判据有牙）｜仓库既有合法姿势必绿（防假红）｜仪器缺失必显形
    with _tf.TemporaryDirectory() as _td9:
        _fm = os.path.join(_td9, "记忆蓝图")
        _mc = os.path.join(_td9, "脚本中心")
        os.makedirs(_fm)
        os.makedirs(_mc)
        open(os.path.join(_fm, "bad_quote.md"), "w", encoding="utf-8").write(
            '---\nversion: v9.1\nsummary: "前值 "旧版" 尾巴"\n---\n正文\n')
        open(os.path.join(_fm, "good_quote.md"), "w", encoding="utf-8").write(
            '---\nversion: v9.2\nsummary: "前值 \\"旧版\\" 尾巴"\n---\n正文\n')
        open(os.path.join(_fm, "corner.md"), "w", encoding="utf-8").write(
            '---\nversion: v9.3\nsummary: "含「引号」与 57% 空白"\n---\n正文\n')
        open(os.path.join(_fm, "nofm.md"), "w", encoding="utf-8").write("# 无 frontmatter 的普通笔记\n")
        open(os.path.join(_mc, "bad_help.py"), "w", encoding="utf-8").write(
            "import argparse\np = argparse.ArgumentParser()\n"
            "p.add_argument('--x', help='一次性收敛 57% 空白')\n")
        open(os.path.join(_mc, "good_help.py"), "w", encoding="utf-8").write(
            "import argparse\np = argparse.ArgumentParser()\n"
            "p.add_argument('--x', help='一次性收敛 57%% 空白')\n"
            "p.add_argument('--y', help='默认 %(default)s 生效')\n"
            "p.add_argument('--z', help='变量拼接 ' + '50% 空白')\n")
        _fmbad, _fmuna = check_frontmatter_parse(_td9, fm_roots=("记忆蓝图",))
        _pybad = check_argparse_help(_td9, help_roots=("脚本中心",))
        _f = {rel for rel, _m in _fmbad}
        _h = {rel for rel, _m in _pybad}
        ee = [
            ("F1 summary 内未转义 ASCII 引号 → 报红（v1.223 真病灶·判据有牙）",
             os.path.join("记忆蓝图", "bad_quote.md") in _f),
            ("F2 \\\" 转义姿势 → 不报（仓库既有写法·防假红）",
             os.path.join("记忆蓝图", "good_quote.md") not in _f),
            ("F3 「」全角引号 + md 里的裸 % → 不报（md 非 help 串·两腿不互串）",
             os.path.join("记忆蓝图", "corner.md") not in _f),
            ("F4 无 frontmatter 的笔记 → 不管（⛔把普通 md 当登记件=假红）",
             os.path.join("记忆蓝图", "nofm.md") not in _f),
            ("F5 help 串含裸 % → 报红（第4腿崩案·Py3.14 add_argument 必 ValueError）",
             os.path.join("脚本中心", "bad_help.py") in _h),
            ("F6 %% 转义 / %(default)s / 非常量 help → 不报（argparse 正常用法·防假红）",
             os.path.join("脚本中心", "good_help.py") not in _h),
            ("F7 PyYAML 在位 → unavailable=False（仪器缺失时须显形·⛔不得读成已通过）", _fmuna is False),
        ]
        for t, g in ee:
            ok += bool(g)
            print("  %s %s" % ("✅" if g else "❌", t))
    for t, g in ad:
        ok += bool(g)
        print("  %s %s" % ("✅" if g else "❌", t))
    total = (len(cases) + len(bf) + len(hp) + len(ad) + len(dd) + len(ee)
             + len(sc) + len(ts_cases) + len(bg_cases) + len(ff_cases)
             + len(_vd) + len(st) + 4)   # +4 = 四条 MUT 变异自检
    print("自测 %d/%d %s" % (ok, total, "全绿" if ok == total else "有红"))
    return 0 if ok == total else 1


# —— 件⑪ 变更记录「估算时间戳」显形（2026-09-18·QCN-20260918-001 反哺·PAT-045 的机械承接·
#    2026-11-29 T1 回灌·原号 件⑦ 因现役件 ⑦=撞号判据占用而顺延）——
#   病根：PAT-045（时间必须 date 实取）早已晋升，但既有承接器 system-logger 的 `<NOW>` 阻断
#   **只覆盖「完成」字段**——正文里手写的 `2026-09-18 20:5x` 不在任何判据扫描域内。
#   设计复用 §3.9 MUT 协议：存量入 TS_STOCK 只显形，新出现即硬红，到期 TS_STOCK_DEADLINE 全量转红。
# ⚠️ 模式必须 POSIX 安全：git grep -E 不认 \d（会被当字面 'd' 或失配→**整判据静默零命中＝假绿**）。
#    夹具 TS9 实测抓到过一次（首版写 \d{2} 时 git 通道命中 0，而 Python 通道命中 2＝两通道不同源）。
EST_TS_PAT = r"20[0-9]{2}-[0-9]{2}-[0-9]{2}[ T][0-9]{1,2}:[0-9][xX]"
EST_TS_RE = re.compile(EST_TS_PAT)
# 反引号内是「引用坏样例」而非「本人写下的估算值」——词面命中≠行为命中（§3.4 绑定律·同 md_table_shape_guard
# 的 code span 剔除同源）。置 False 即退回词面判定，用于变异自证（TS12 须随之一红）。
TS_EXCLUDE_CODESPAN = True
VER_TOKEN_RE = re.compile(r"v?\d+(?:\.\d+)+")
# v0.5 扫描域改造：**扫描域=行为的域，不是某个目录**。git grep 扫「本仓被跟踪的 *.md」
# （排除 发布库/记忆琥珀/归档=派生镜像与冻结归档），通道故障→降级 os.walk 并把「未评估」显式带回，
# ⛔不当作"已检查通过"。
TS_EXCLUDE_PATHSPEC = [":!发布库", ":!记忆琥珀", ":!归档"]
TS_SCAN_SUBPATH = os.path.join("记忆蓝图", "04_系统文件设计")  # 降级通道（非 git 环境/夹具）的扫描根

# —— 存量名单外置数据件（2026-11-29 五次标定·T1 回灌轮）——
#   判据蒸发 5 周 ⇒ 旧名单失真，按交接单 T1 指令**重新实跑标定**：TS 1069 / ⑫ 92 / ⑬ 150，
#   共 1311 条数据键不入码内（判据与数据分离·真源=脚本中心/守卫/gdc_stock_20261129.json）。
#   文件缺失 → 空集 ⇒ 全部现读命中计新犯（fail-loud·宁闹勿静默）。
#   ⛔不得往数据件追加标定时点之后新出现的键＝把新欠账洗成存量（预存态口径见数据件 note 字段）。
GDC_STOCK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "守卫", "gdc_stock_20261129.json")


def _load_stock(key):
    try:
        with open(GDC_STOCK_FILE, encoding="utf-8") as fh:
            return set(json.load(fh).get(key) or [])
    except Exception:
        return set()


TS_STOCK = _load_stock("ts")
TS_STOCK_DEADLINE = "2026-12-31"


def _ts_key(rel_path, line):
    """稳定键：优先用行内版本号 token（改措辞/挪行不产生新债），无版本号才退化到行首片段。"""
    v = VER_TOKEN_RE.search(line)
    return "%s@%s" % (rel_path, v.group(0) if v else line.strip()[:24])


def _ts_grep_hits(repo_root):
    """快通道：git grep 扫被跟踪的 *.md。返回 (hits, err)；err=None 表示通道正常（含"零命中"）。
    rc 语义：0=有命中 / 1=无命中（正常） / ≥2=错误（不可评估）。"""
    cmd = ["git", "-C", repo_root, "-c", "core.quotepath=off",   # ⛔不开→中文路径变八进制转义串，键与目录判定全失真
           "grep", "-I", "-n", "-E", EST_TS_PAT, "--", "*.md"] + TS_EXCLUDE_PATHSPEC
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except Exception as e:
        return [], "git grep 异常 %s" % type(e).__name__
    if r.returncode >= 2:
        return [], "git grep rc=%d %s" % (r.returncode, (r.stderr or "").strip()[:100])
    hits = []
    for ln in (r.stdout or "").splitlines():
        parts = ln.split(":", 2)
        if len(parts) == 3 and parts[1].isdigit() and EST_TS_RE.search(parts[2]):
            hits.append((parts[0], int(parts[1]), parts[2]))
    return hits, None


def _ts_walk_hits(repo_root):
    """降级通道（非 git 环境／自测夹具）：递归 记忆蓝图/04_系统文件设计 下 *.md，⛔不扫 .bak/.disabled/隐藏目录。"""
    hits = []
    base = os.path.join(repo_root, TS_SCAN_SUBPATH)
    if not os.path.isdir(base):
        return hits
    for dp, dns, fns in os.walk(base):
        dns[:] = [d for d in dns if not d.startswith(".")]
        for fn in sorted(fns):
            if not fn.endswith(".md") or ".bak" in fn or ".disabled" in fn:
                continue
            try:
                with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as fh:
                    lines = fh.read().splitlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                if EST_TS_RE.search(line):
                    hits.append((os.path.relpath(os.path.join(dp, fn), repo_root), i, line))
    return hits


def scan_estimated_timestamps(repo_root, stock=None, today=None):
    """估算时间形态（`20YY-MM-DD HH:Mx`）对账。
    返回 (新犯, 存量, 不可评估说明)：命中按 TS_STOCK 分档，键=行内版本 token（改措辞不产生新债）。
    today > TS_STOCK_DEADLINE 时存量并入新犯＝到期自动转红。
    快通道故障→走降级通道且把 err 带回（⛔不静默当"已检查通过"·err 非空时调用方须显形）。"""
    stock = TS_STOCK if stock is None else set(stock)
    hits, err = _ts_grep_hits(repo_root)
    if err:
        hits = _ts_walk_hits(repo_root)
    fresh, aged = [], []
    for rel, lineno, line in hits:
        # 备份副本＝冻结快照，不是「现役声称」——与 .bak 同纪律（2026-09-22 补：原缺 → 回流前备份_*/ 目录
        # 内的历史估算被计为新犯＝假红，与件⑫ 的 `_BG_SKIP_DIR_PARTS` 域口径不一致）。
        if (".bak" in rel or ".disabled" in rel or "回流前备份" in rel or "-备份版" in rel):
            continue
        if TS_EXCLUDE_CODESPAN:
            line = re.sub(r"`[^`\n]*`", "§", line)   # 只剥行内码，⛔不动整行结构
        m = EST_TS_RE.search(line)
        if not m:
            continue                                   # 命中全在反引号内＝引用样例，不算本端写下的估算值
        item = {"rel": rel, "line": lineno, "text": m.group(0), "key": _ts_key(rel, line)}
        (aged if item["key"] in stock else fresh).append(item)
    if today and today > TS_STOCK_DEADLINE and aged:
        fresh, aged = fresh + aged, []
    return fresh, aged, (err or "")


# —— 件⑫ 封禁守卫「分发面复活通道」显形（2026-09-22·D25 根治·照 TS_STOCK 模式·
#    2026-11-29 T1 回灌·原号 件⑧ 因现役件 ⑧=官方源引用占用而顺延）——
#   病根：reply_format_guard（2026-08-13 你决策停用·实体已删）/ l3_conclusion_guard
#   （2026-09-05 你令·2026-09-12 全端统一下线）已封禁，但「分发面」——发布库/ 的各安装包/
#   加强包/模板/安装步骤/接线脚本——仍把它们当**活体或待装守卫**教给新用户 →
#   新用户按文档装回已被禁的守卫＝复活通道。本件让「仍活引用」不再静默。
#   边界（三不·沿用 TS_STOCK 纪律）：①不删引用（本件只显形，纠正由归属端做）
#   ②不做阻断件（报告项，不进「硬失败」判定）③不改存量期值（⛔不改写历史=伪造取证）。
#   扫描域＝发布库/（D25 的域是「分发面」→ **反转** TS 的 `:!发布库` 排除）。
#   ⛔不进 记忆蓝图/（内部架构文档·命中多为**记录封禁本身**的史实/规范行，扫它=告警疲劳）。
#   判据＝**高精度双形态**（只认「当活体/待装」的形态，不认中性提及·避 §3.4 告警疲劳）：
#     A 接线：`<name>.py|.sh` 作为可执行件出现（run_guard / script: / @( / 路径…）——被调用/被装配
#     B 教导：`守卫N：<name>` 或 `自身守卫（如 <name>）`——被清单化/被要求依赖
#   排除：同行退役标记（~~删除线~~／已退役/永久关闭/不采纳/事故…·T8 先例）、**版本史行**（`v1.2.10 (…)`）、
#        .bak/.disabled/__pycache__/CHANGELOG/备份目录（回流前备份_*/…-备份版/）。
#   存量入 BANNED_GUARD_STOCK 只显形（⚪），新出现即硬红计入 drift，BANNED_GUARD_DEADLINE 到期全量转红。
BANNED_GUARDS = ("reply_format_guard", "l3_conclusion_guard")
_BG_ALT = "|".join(BANNED_GUARDS)
# A 接线形态：可执行件名（.py/.sh）——词面命中即「被当可执行件」
BANNED_PY_RE = re.compile(r"\b(?:%s)\.(?:py|sh)\b" % _BG_ALT)
# B 教导形态：守卫编号清单 / 自身守卫依赖
BANNED_LIST_RE = re.compile(
    r"守卫\s*\d+\s*[：:][^\n]{0,12}?(?:%s)|自身守卫[^\n]{0,10}?(?:%s)" % (_BG_ALT, _BG_ALT))
BANNED_NAME_RE = re.compile(r"\b(?:%s)\b" % _BG_ALT)
# 同行退役标记（T8 先例扩面：删除线之外的「已退役/永久关闭/不采纳/事故」等显式退役声明）
BANNED_RETIRE_RE = re.compile(
    r"~~[^~]{1,120}~~|已退役|退役桩|退役|永久关闭|已删除|彻底删除|已下线|下线|已停用|停用|"
    r"不采纳|永久禁止|不允许|不计入|排除分母|已废|废弃|已封禁|封禁|摘除|拆除|移出|移除|"
    r"DEPRECATED|no longer|不再|事故|留档|迁出")
# 版本史行（`- v1.2.10 (2026-08-12)：…`）＝史实记录，非教学/接线
_BG_VERSION_HIST_RE = re.compile(r"^\s*[-*>|]?\s*v?\d+(?:\.\d+)+\s*[（(]")
# —— 扫描域＝「分发/教学面」两根（2026-09-22 定·工单 D25「全域（含发布库）」的**精化落地**）——
#   ⛔不扫 技能配置/：体量撑爆读配额（实测 os.walk 全域 → SIGKILL 137），且其为 发布库 镜像之源（副本已在①覆盖）
#   ⛔不扫 工作日志/变更日志/开发工具/自定义层/评估知识库/未知未知：史实·开发·分析面，非「教学面」——
#     全域实测 96 命中、≥85 处属此类噪音（§3.4 告警疲劳：报警淹没=守卫失效）
BANNED_SCAN_SUBPATHS = (
    "发布库",
    os.path.join("记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学"),
)
_BG_SKIP_DIR_PARTS = ("-备份版", "回流前备份", "记忆琥珀", "归档")
_BG_SKIP_NAME_PARTS = ("CHANGELOG",)
BANNED_GUARD_STOCK = _load_stock("banned")
BANNED_GUARD_DEADLINE = "2026-12-31"


def _bg_key(rel, guard):
    """稳定键＝「文件@守卫名」——一个文件教一次即一条，改措辞/挪行不产生新债。"""
    return "%s@%s" % (rel, guard)


def scan_banned_guard_channels(repo_root, stock=None, today=None):
    """扫「分发/教学面」（发布库/ ＋ 布洛陀脚本架构设计哲学/）下把封禁守卫当活体/待装的通道
    （D25 分发面复活通道·2026-09-22）。返回 (新犯, 存量, 不可评估说明)。
    存量按 BANNED_GUARD_STOCK 分档（⚪显形）；today > BANNED_GUARD_DEADLINE 时存量并入新犯＝到期自动转红。
    扫描根**全部**缺失→err 显形（⛔不静默当「已检查通过」·与件⑪ 同纪律）。"""
    stock = BANNED_GUARD_STOCK if stock is None else set(stock)
    fresh, aged = [], []
    missing = []
    for sub in BANNED_SCAN_SUBPATHS:
        base = os.path.join(repo_root, sub)
        if not os.path.isdir(base):
            missing.append(sub)
            continue
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if not d.startswith(".")
                      and d != "__pycache__"
                      and not any(s in d for s in _BG_SKIP_DIR_PARTS)]
            for fn in sorted(fns):
                if (".bak" in fn or ".disabled" in fn or fn.endswith(".pyc")
                        or fn == "guard_doc_consistency.py"  # 本件 self-test 夹具含封禁名，非分发通道
                        or any(s in fn for s in _BG_SKIP_NAME_PARTS)):
                    continue
                p = os.path.join(dp, fn)
                try:
                    with open(p, encoding="utf-8", errors="replace") as fh:
                        lines = fh.read().splitlines()
                except OSError:
                    continue
                rel = os.path.relpath(p, repo_root)
                for i, ln in enumerate(lines, 1):
                    if not (BANNED_PY_RE.search(ln) or BANNED_LIST_RE.search(ln)):
                        continue                 # 中性提及（无 .py 的注释/描述）不算通道
                    if BANNED_RETIRE_RE.search(ln) or _BG_VERSION_HIST_RE.search(ln):
                        continue                 # 显式退役 / 版本史行 → 不算活引用
                    for name in sorted(set(BANNED_NAME_RE.findall(ln))):
                        key = _bg_key(rel, name)
                        item = {"rel": rel, "line": i, "guard": name, "key": key}
                        (aged if key in stock else fresh).append(item)
    err = "扫描根全部不存在: %s" % "; ".join(missing) if len(missing) == len(BANNED_SCAN_SUBPATHS) else ""
    if today and today > BANNED_GUARD_DEADLINE and aged:
        fresh, aged = fresh + aged, []
    return fresh, aged, err


# —— 件⑬ U+FFFD 替换符存量显形（2026-09-26·Qoder CN 童灵·D21 承接·
#    2026-11-29 T1 回灌·原号 件⑨ 因现役件 ⑨=frontmatter 语法占用而顺延）——
#   病根：写通道 errors="replace" 把 emoji 吃成 U+FFFD（2 个替换符＝1 个字形），损坏后**文件仍完全合法**——
#   git 与人都看不出，读回来一切正常＝静默损坏。09-23 各端已补 utf8guard，
#   但**存量一直无人管**，故本件只做"显形＋到期转红"，
#   ⛔不改写不可证的原文（那是伪造取证）——可证部分由一次性修复脚本处理，不可证部分留 ⚪ 由各归属端认领。
#   键形态：相对路径@损坏位后 8 字（去空白）——改措辞会自然产生新键＝新犯，符合"新损坏必须红"的设计。
_FFFD = '\ufffd'   # 模块内唯一定义：U+FFFD 替换符（写通道静默损坏的可见形态）
FFFD_STOCK_DEADLINE = "2026-12-31"
FFFD_STOCK = _load_stock("fffd")


def scan_replacement_char(repo_root, tracked=None, stock=None, today=None):
    """扫本仓跟踪 *.md 里的 U+FFFD（写通道静默损坏存量·D21）。返回 (新犯, 存量, 不可评估说明)。
    扫描域为空 / tracked 取不到 → err 显形（⛔不静默当「已检查通过」·与件⑪⑫ 同纪律）。"""
    if tracked is None:
        tracked = tracked_in_repo(repo_root)
    files = sorted(p for p in tracked if p.endswith('.md'))
    if not files:
        return [], [], 'tracked *.md 为空（git 不可用或索引异常）＝件⑬未评估'
    use = FFFD_STOCK if stock is None else set(stock)
    fresh, aged = [], []
    unreadable = []
    deleted = []   # git 跟踪但工作区不存在＝未提交的删除（≠仪器读不到·归因必须分开，2026-10-01 实证 276/277 属此类）
    for rel in files:
        ap = os.path.join(repo_root, rel)
        try:
            txt = open(ap, encoding='utf-8', errors='replace').read()
        except FileNotFoundError:   # 工作区已删未 commit：显形为「未提交删除」，⛔不冒充「读取失败＝未评估」
            deleted.append(rel)
            continue
        except Exception as e:                    # ⛔不静默 continue（件⑬ 自身论点：读不到=未评估，不是没有）
            unreadable.append('%s(%s)' % (rel, type(e).__name__))
            continue
        if _FFFD not in txt:
            continue
        for ln, l in enumerate(txt.split('\n'), 1):
            if _FFFD not in l:
                continue
            for m in re.finditer(_FFFD + '+', l):
                tail = re.sub(r'\s+', '', l[m.end():])[:8]
                key = '%s@%s' % (rel, tail)
                item = {"rel": rel, "line": ln, "key": key}
                (aged if key in use else fresh).append(item)
    if today and today > FFFD_STOCK_DEADLINE:
        fresh = fresh + aged
        aged = []
    err = ('%d 个跟踪 .md 读取失败＝件⑬部分未评估: %s' % (len(unreadable), unreadable[0])) if unreadable else ''
    if deleted:   # 归因显形：这些是「工作区已删未提交」，扫描面对象本就不存在，不算未评估也不算通过
        note = ('%d 个跟踪 .md 在工作区已删未提交（未提交删除·请由删除方端提交或还原，本件不代决定）: %s'
                % (len(deleted), deleted[0]))
        err = (err + ' ｜ ' + note) if err else note
    return fresh, aged, err


# ——————————————————————————————————————————————


def check_article_duplication(repo_root):
    """⑦ 标识号唯一性（2026-10-07 条文45撞号案·多端并发立法防再同号）。

    判据（三形态·同一文件内标题多现即撞号）：
    A. `^## 条文 (N)` 数字条文号（2026-10-07 初版·条文45撞号案）。
    B. 子节号字母后缀 `^#+ §?X.Y·扩Z`（v1.1 扩面·2026-10-07 守卫编写规范
       「§3.4·扩F」两节并发立法案——原判据只认 A 形态，字母后缀段号在盲区）。
       父节号不同（3.4·扩F vs 3.5·扩F）=合法·不判撞。
    C. 🔴 CHANGELOG bullet 版本号 `^- **vX.Y.Z(-端后缀)?（` （v1.2 扩面·2026-10-11
       Hermes 撞号案）——病形同 A/B（多端共写同一本账·无原子发号），但载体是
       **变更记录 bullet 而非标题** ⇒ A/B 两形态的正则全不匹配 ⇒ **恒静默全绿**。
       实盘实证（扩判据前）：记忆蓝图下 **5 处存量撞号**全部漏判
       （脚本哲学 01 的 v1.3.130/127/115/109 四处 + 安装包哲学 CHANGELOG 的 v1.3.115 一处），
       而判据⑦当时正打印「✅ 无条文撞号」——**判据盲区 = 静默全绿**，比没判据更危险。
       ⚠️ 合法豁免：版本号**带端后缀**（`v1.3.126-H` vs `v1.3.126`）是 CHANGELOG L53
       「后加者让号·加区分后缀」纪律的**正解形态** ⇒ 视为不同号·不判撞。
       ⛔ 但**同后缀重复**（`v1.3.126-H` 出现两次）仍是撞号·照判。
    范围=repo_root 全域 .md（v1.3 扩面·2026-10-11；原为 `记忆蓝图/` 单目录 ⇒ 同族账本
       散在他处恒静默全绿·实测 218 条/35 文件中仅 117 条/11 文件在记忆蓝图内）。
       **逐文件独立判**（⛔ 不是「全域同号」）⇒ 跨副本/投影同号天然不红（不同文件）。
       排除：隐藏目录/`记忆琥珀`（备份）/`归档`+`存档包`（历史留存）/缓存类。
    """
    import glob, collections
    head = re.compile(r"^## 条文 (\d+)(.*)$")
    annex = re.compile(r"^\s*[·・\-—]?\s*附")   # 附条（条文28附 / 条文33附）=合法派生号·不算撞号
    subhead = re.compile(r"^#{2,6}\s*§?\s*(\d+(?:\.\d+)*)\s*·?\s*扩([A-Z])(?![A-Za-z])")
    # C 形态：bullet 版本号（捕获版本串·含可选端后缀）
    # ⚠️ v1.4 扩面（2026-10-23·MiniMax Code 端·09 表撞号根治轮）：
    #   原正则 `v\d+\.\d+\.\d+` **只认三段式** ⇒ 大量**两段式**账本（v1.9 / v1.135 / v1.11 /
    #   v2.70 / v1.201 …）的撞号**恒静默全绿**（判据盲区·尺没量到 ≠ 对象真缺）。
    #   实证：09-童灵上岗岗位登记表 实有 4 组撞号（v1.9/v1.14/v1.15/v1.16 各 2 次·两条内容
    #   各不相同=真撞号）却全程不被本判据捕获；同型漏判面含 06 号 v1.135、三明治 v1.11。
    #   ✅DO 扩面：两段式一并纳入（C 形态升 D 形态）。
    #   ⛔ 扩面必须配「版本条目形态」限定，否则假红淹没真告警（判据变紧必配对偶夹具）：
    #     仅当版本号后紧跟「（」**且括号内含 YYYY-MM-DD** 才算版本条目。
    #     反例实证：`eval-set.md` 的 `- **v2.0 新增**`（×5）＝题目条目非版本号·
    #     `Skill路由引擎/CHANGELOG.md` 的 `- **v0.1.3 做法（收敛后的正解）**`＝同版本多子条目。
    #     ⛔ 无日期限定则全库 10 文件误报（其中 3 个是发布库·撞号语义不同）。
    clogver = re.compile(r"^- \*\*(v\d+\.\d+(?:\.\d+)?(?:-[A-Za-z]+)?)")
    # 版本条目形态限定（v1.4 扩面新增）——括号内须含日期，否则非版本条目
    _verdate = re.compile(r"\d{4}-\d{2}-\d{2}")

    # ⚠️ 同版本多子条目豁免（v1.3 扩面实证·2026-10-11）：
    #   判据⑦ C 形态首跑逮到 4 处**假红**——`- **v1.14.9·C6熔断器…**` 与
    #   `- **v1.14.9·YAML触发词…**` 同一版本号下记**多条改动**（一个版本含多项变更
    #   是正常记账·不是撞号）。撞号病的定义是「**两个独立条目**声称同一版本号」，
    #   而这里是「**同一版本号的多个子段**」。
    #   ✅DO 判据：版本号后紧跟 `·` 或全角间隔号 + 子标题 ⇒ 视为**同条多段**·不计入撞号。
    #      （`- **v0.1.3 做法（收敛后的正解）**` 这类版本号后接空格+子标题的也属同类）
    #   ⛔ DO NOT 放宽成「同号一律不判」——那会把**真撞号**（两条各自完整的版本条目
    #      用同一号）也放过 = 判据自毁。区分点：**有无子标题后缀**。
    _subtail = re.compile(r"^(v\d+\.\d+(?:\.\d+)?(?:-[A-Za-z]+)?)\s*(?:[·・]|\s)")
    # ── 判据⑦ 专属排除域（v1.4 扩面·2026-10-23）──────────────────────────
    #   ⛔ **只对判据⑦ 生效·⛔ 不并入 `_EXCL_DIRS`**——`_EXCL_DIRS` 是判据⑦⑧ 共用的
    #   同源排除表（⛔ 不给两判据造两个真相面），并入会让判据⑧（官方源引用符号在位性）
    #   一并失去发布库覆盖 = **造新盲区**（比漏判更危险）。
    #   排除理由：`发布库/` = **随包快照非活源**（先例＝`philosophy_radar.py`
    #   `EXCLUDE_SUBSTR=("发布库",)`·经皮叔 2026-10-02 授权走默认）——发布件
    #   「已发布不追溯改写」⇒ 其中的历史撞号**不可修也不该由本判据持续报警**。
    #   实测：Qclaw 版 `v4.0` ×2（2026-04-21 / 2026-04-23）是 4 月存量真撞号，
    #   ⛔ 不在本端责任域（他端发布件）⇒ 判据不报，另由端归属交接机制承接。
    _CLOG_EXCL_TOP = {"发布库"}
    # ── 扫描域（v1.3 扩面·2026-10-11 全域）────────────────────────────────
    # 原 glob 前缀 `记忆蓝图/` ⇒ 同族账本散在他处时**恒静默全绿**（判据盲区同族病）。
    # 实测分布（扩域前）：记忆蓝图 117 条/11 文件、技能配置 48/8、发布库 42/10、
    #   自定义层 4/3、脚本中心 3/1、开发工具 3/1、工作日志 1/1 —— 共 218 条 / 35 文件。
    # ⇒ 扩到 repo_root 全域，**逐文件独立判**（判据语义=「同文件内标识号重复」，
    #   ⛔ 不是「全域同号」）⇒ 跨副本/投影同号天然不红（不同文件·已实证 18 份 CHANGELOG
    #   跨副本共同版本号 = 0·唯一共同 1 个的 v4.16 双份也在不同文件）⇒ 扩域不引入假红。
    # ⚠️ 排除项：`.git`/隐藏目录（版本库与工具缓存）/`记忆琥珀`（**备份**·历史快照同号是它的职责）/
    #   `归档`+`存档包`（历史留存·同 A/B 两形态的一贯豁免域）/`__pycache__`/`.venv`（缓存）。
    #   ⚠️ A/B 两形态（条文号/扩字母段号）随之扩域——三者同属「设计规范族标识格式」，
    #     分离扫描域 = 给同一判据造两个真相面（⛔ 双本账）。
    #   `_EXCL_DIRS` 已提为全局常量（L585·与判据⑧ 共用·同源律）。
    hits = []
    for dp, dns, fns in os.walk(repo_root):
        dns[:] = [d for d in dns if d not in _EXCL_DIRS and not d.startswith(".")]
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            fp = os.path.join(dp, fn)
            # v1.4 扩面：判据⑦ 专属排除域（`发布库/` = 随包快照非活源·见 `_CLOG_EXCL_TOP` 注释）
            #   ⛔ 只在判据⑦ 生效·⛔ 不改 `_EXCL_DIRS`（判据⑧ 仍须扫发布库·⛔不造新盲区）
            _rel_parts = os.path.relpath(fp, repo_root).split(os.sep)
            if _rel_parts[0] in _CLOG_EXCL_TOP:
                continue
            try:
                lines = open(fp, encoding="utf-8", errors="replace").read().splitlines()
            except OSError:
                continue
            nums = []
            for ln in lines:
                mm = head.match(ln)
                if mm and not annex.match(mm.group(2)):
                    nums.append("条文 " + mm.group(1))
                    continue
                ms = subhead.match(ln)
                if ms:
                    nums.append("%s·扩%s" % (ms.group(1), ms.group(2)))
                    continue
                # C 形态：CHANGELOG bullet 版本号（⚠️ 带端后缀与裸号视为不同号·见 docstring）
                mv = clogver.match(ln)
                if mv:
                    # 同版本多子条目豁免：`v1.14.9·C6熔断器` / `v1.14.9·YAML修正`
                    # = 一个版本号下记多条改动（正常记账）⇒ 不计入撞号分母。
                    # ⚠️ 判据只看「版本号后是否紧跟子标题分隔符」·⛔ 不放开到「同号一律不判」
                    #    （那会放过真撞号：两条各自完整的版本条目用同一号）。
                    if not _subtail.match(ln.lstrip("- *").strip()):
                        # v1.4 扩面（2026-10-23）：**版本条目形态限定**——括号内须含日期。
                        #   无日期 ⇒ 非版本条目（如 `**v2.0 新增**` 题目条目 / `**v0.1.3 做法（…）**`
                        #   同版本多子条目）⇒ 不计入撞号分母（防扩面引入假红）。
                        #   ⛔ 有日期但缺「（」的形态（如 `**v1.9 追加说明**`）同样不判。
                        if _verdate.search(ln):
                            nums.append("版本 " + mv.group(1))
            if not nums:
                continue
            dups = {k: v for k, v in collections.Counter(nums).items() if v > 1}
            if dups:
                hits.append((os.path.relpath(fp, repo_root), dups))
    return hits


# —— ⑧ 官方源引用完整性（2026-10-11·Hermes 端「生搬硬套/行号漂移」案·宪法铁律#6 的机械承接器）——
# 病根：宪法 T0 铁律#6 只要求「改机制前先回源」，没规定**引用形态**。手抄行号（`xxx.py:行号`）
# 零机械校验 ⇒ 官方 hermes-agent 一升级即全漂（实测 21 处引用漂 4 处·invoke_hook 漂 191 行）。
# 判据形态：文档里凡**官方核心文件**引用，查其引用的**符号名**是否在官方全局符号集内；
#   非官方文件（我们包内的 runtime_paths/path_utils/技能自带的 scan/shared 等）⇒ 静默跳过。
# ⛔ 本判据不判「行号对不对」——行号随版本必漂、判它必假红风暴；判的是「**符号名是否在位**」（跨版本稳定）。
# ⚠️ 官方源=**白名单**（basename 唯一≠官方源·首版 204 处假红根因就是误收包内同名文件）。
#    一行可引多文件 ⇒ 符号查**全局官方符号集**（union of all 白名单文件的符号）·⛔ 不按命名文件单查。
# 官方核心白名单（Hermes 端·宪法铁律#6 常引的那几个）：
_OFFICIAL_SRC_DIR = os.path.join(os.path.expanduser("~"), ".hermes", "hermes-agent")
_OFFICIAL_CORE = {
    "plugins.py": "hermes_cli/plugins.py",
    "plugins_context.py": "hermes_cli/plugins_context.py",
    "plugins_dispatch.py": "hermes_cli/plugins_dispatch.py",
    "turn_context.py": "agent/turn_context.py",
    "turn_finalizer.py": "agent/turn_finalizer.py",
    "title_generator.py": "agent/title_generator.py",
    "config_defaults.py": "hermes_cli/config_defaults.py",
    "memory_tool_store.py": "tools/memory_tool_store.py",
}
# 他端口径词豁免集：这些是**被对照的他端事件名/字段名**（UserPromptSubmit/Stop/PreToolUse…）
#   ⛔ 不是 Hermes 官方符号——文档拿它们做跨端对照表时必然反引号包裹·判据不该验它们在官方源在不在
#   （病名=判据把「叙述对象」当「官方符号」·他端事件名在 Hermes 源里查无是**应该的**）
_HETEROGENOUS_TERMS = {
    "UserPromptSubmit", "Stop", "PreToolUse", "SessionStart", "PostToolUse",
    "provides_hooks", "SessionEnd", "SubagentStop",
}
# 引用形态：`官方源文件.py`（反引号可选）·后可选 `:行号` 或 `:行号-行号`
_OFFICIAL_REF_RE = re.compile(r'`?([A-Za-z_][\w\-]*\.py)`?(?:[：:](\d+)(?:-(\d+))?)?')
# 符号名提取：**只认反引号包裹的标识符**（`符号名`）——这是文档里标「这是官方符号」的约定形态
#   ⛔ 不认紧跟()/= 的散落词——首版 2320 + 次版 116 处假红全来自把 Stop/position/title/from
#   等文档叙述词当符号验（病名=判据⑤「提取正则太宽」·收窄到反引号唯一形态才干净）
_SYMBOL_TOKEN_RE = re.compile(r'`([A-Za-z_][A-Za-z0-9_]{3,})`')
_STOPWORDS = {'py', 'md', 'the', 'and', 'for', 'doc', 'note', 'from', 'import', 'True', 'False', 'None', 'json'}
# 否定语境豁免：文档写「输入要 transcript_path·而 Hermes **没有**该字段」= 在**论证缺失**
#   ⇒ transcript_path 不在源里是**论点本身**（事实正确）·⛔ 判据不把否定式引用当符号漂移
#   （病名=判据不分「肯定引用」vs「否定引用」·否定语境里符号查无是应该的）
_NEGATION_CONTEXT_RE = re.compile(r'没有|不传|缺少|无该字段|查无|不存在|无此字段|不持有|未持有|而非|而不是')

# —— 治尺（2026-10-23·MiniMax Code 端·判据⑧ 假红根治）——
# 病根：判据⑧ 取「官方源 .py 引用」前后 ±60 字符窗口内的反引号符号逐个验在官方源，
#   但**同一行**往往还并列着**本端自有符号**（自家守卫的函数名·本就不该在官方源）
#   ⇒ 被误判「漂移」＝**假红**。实证：守卫编写规范.md:1363 内 `plugins_dispatch.py`
#   引用合法·但同句 40 字符后的本端守卫函数名被算给了官方源文件 ⇒ 报 1 处漂移；
#   本端 2026-10-23 自写交接单 §八之三 时**同型复发** ⇒ 读数 1→2 处
#   ⇒ 该型假红只要尺不改就会复发（任何人写完判据的账都会再触发一次）。
# 正解：符号若在本端自有脚本源里**真实存在** ⇒ 它不是「官方源引用」⇒ 不判漂移。
#   ⛔ 窄口径：只认 def/class/大写常量·**不放宽成「本地出现过的字眼都算」**
#   ⛔ 懒加载：仅当有符号未在官方源命中时才扫本地源（常态零成本·进程内缓存）
#   ⛔ 不改 _EXCL_DIRS（共用排除表·并入会连带失守其他判据覆盖＝造新盲区）
_LOCAL_SCRIPT_SUBDIRS = ("脚本中心", "技能配置", "数字分身", "自定义层")
_LOCAL_DEF_RE = re.compile(r'^\s*(?:def|class)\s+([A-Za-z_]\w*)', re.M)
_LOCAL_CONST_RE = re.compile(r'^([A-Z_][A-Z0-9_]{2,})\s*[:=]', re.M)
_LOCAL_SYMBOLS_CACHE = None


def _local_script_symbols(repo_root):
    """本端自有脚本符号集（def/class/大写常量·窄口径）·懒加载·进程内缓存。

    治尺（2026-10-23·判据⑧ 假红根治）：本端自有符号（自家守卫/脚本的函数名）
    出现在官方源引用的 ±60 字符窗口内 ⇒ 被误判漂移。符号若在本端自有源里真实存在
    ⇒ 它不是「官方源引用」⇒ 不判漂移（他端口径词/否定语境豁免之外的第三条豁免）。
    """
    global _LOCAL_SYMBOLS_CACHE
    if _LOCAL_SYMBOLS_CACHE is not None:
        return _LOCAL_SYMBOLS_CACHE
    syms = set()
    for sub in _LOCAL_SCRIPT_SUBDIRS:
        root = os.path.join(repo_root, sub)
        if not os.path.isdir(root):
            continue
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in _EXCL_DIRS and not d.startswith('.')]
            for fn in fns:
                if not fn.endswith('.py'):
                    continue
                try:
                    with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as f:
                        text = f.read()
                except OSError:
                    continue
                syms.update(_LOCAL_DEF_RE.findall(text))
                syms.update(_LOCAL_CONST_RE.findall(text))
    _LOCAL_SYMBOLS_CACHE = syms
    return syms


def check_official_ref_integrity(repo_root):
    """⑧ 官方源引用符号在位性。返回 [(docpath, filename, symbol, lineno)] · 符号不在位=漂移。

    白名单制：只验 6 个官方核心文件（_OFFICIAL_CORE）·非官方同名文件不验（basename 唯一≠官方源）。
    符号查全局官方符号集（union）·⛔ 不按命名文件单查（一行可引多文件）。
    第三条豁免（治尺 2026-10-23·MiniMax Code 端）：本端自有脚本符号（def/class/大写常量·
    本地源里真实存在）不判漂移——它不是「官方源引用」（判据⑧ 假红根治·窄口径·见 _local_script_symbols）。
    """
    # 建全局官方符号集（union of 白名单文件的所有 def/常量/集合元素）
    official_symbols = set()
    for base, rel in _OFFICIAL_CORE.items():
        fp = os.path.join(_OFFICIAL_SRC_DIR, rel)
        if not os.path.exists(fp):
            continue
        try:
            text = open(fp, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        for m in re.finditer(r'^\s*def ([A-Za-z_]\w*)\(', text, re.M):
            official_symbols.add(m.group(1))
        for m in re.finditer(r'^([A-Z_][A-Z0-9_]*)\s*[:=]', text, re.M):
            official_symbols.add(m.group(1))
        # kwargs 参数名（hook 派发形态 `assistant_response=...` / 函数签名内的关键字参数）
        for m in re.finditer(r'\b([a-z_]\w*)\s*=\s*\w', text):
            official_symbols.add(m.group(1))
        for m in re.finditer(r'"([A-Za-z_]\w{3,})"', text):
            official_symbols.add(m.group(1))
    drift = []
    for dp, dns, fns in os.walk(repo_root):
        dns[:] = [d for d in dns if d not in _EXCL_DIRS and not d.startswith(".")]
        for fn in fns:
            if not fn.endswith('.md'):
                continue
            fp = os.path.join(dp, fn)
            try:
                doc_lines = open(fp, encoding='utf-8', errors='replace').read().split('\n')
            except Exception:
                continue
            for i, line in enumerate(doc_lines):
                # 历史版本记录冻结：旧符号名是当时取证，⛔不回写历史；只校验现行叙述。
                if _BG_VERSION_HIST_RE.search(line):
                    continue
                # 逐 .py 引用处理：只验**紧邻该 .py** 的反引号符号（同片段）
                #   ⛔ 一行可引多文件——把整行所有反引号符号算给同行的 .py = 符号归属错（假红）
                #   例：`turn_context.py:245` 的 `start_title_upgrade` 紧邻算它的；
                #       同行 `title_source` 是 hermes_state_titles.py 的·不归 turn_context。
                for m in _OFFICIAL_REF_RE.finditer(line):
                    base = m.group(1)
                    if base not in _OFFICIAL_CORE:
                        continue  # 非官方核心文件 ⇒ 短路跳过·⛔不硬拉
                    # 紧邻窗口：.py 引用位置前后各 60 字符（覆盖 `xxx.py:行号` 的 `符号名` 形态）
                    lo = max(0, m.start() - 60)
                    hi = min(len(line), m.end() + 60)
                    window = line[lo:hi]
                    # 提取窗口内反引号符号（去停用词 + 去他端口径词）
                    toks = set()
                    for gm in _SYMBOL_TOKEN_RE.finditer(window):
                        grp = gm.group(1)
                        if grp and grp not in _STOPWORDS and grp not in _HETEROGENOUS_TERMS:
                            toks.add(grp)
                    for tok in toks:
                        # 符号在位判：查全局官方符号集（union）·⛔ 不按命名文件单查
                        if tok in official_symbols:
                            continue
                        # 治尺（2026-10-23·MiniMax Code 端·判据⑧ 假红根治）：本端自有符号豁免
                        #   （病根块见 _local_script_symbols 上方·符号若在本端自有源里真实存在
                        #     ⇒ 它不是「官方源引用」⇒ 不判漂移·⛔窄口径不放宽）
                        if tok in _local_script_symbols(repo_root):
                            continue
                        # 否定语境豁免：窗口内若含否定词（没有/不传/查无…）= 文档在论证「该符号缺失」
                        #   ⇒ 查无是论点本身·不判漂移
                        if _NEGATION_CONTEXT_RE.search(window):
                            continue
                        drift.append((os.path.relpath(fp, repo_root), base, tok, i + 1))
    return drift


# —— ⑨⑩ 同源件「自身语法可解析」腿（2026-11-11 你追问「这次不对齐之后我怎么知道」轮·两起自逮）——
# ⑨ 缘起：03-进度看板.md 的 summary 头追加把未转义 ASCII 引号塞进双引号标量 → YAML 断。
#   git bisect 实证 v1.222 OK / v1.223 FAIL，而全程无人显形——version 类消费者按行 grep
#   `^version:`，语法断了照读数 ⇒「改完的文档还是不是合法文档」这条断言原本不存在。
# ⑩ 缘起：manifest_registrar.py 的 --fill-missing help 串含裸 `%`，Py3.14 argparse 在
#   add_argument 时即 ValueError → 巡检第4腿整条崩 → verdict=RUNFAIL（sha8 自愈实际没跑）。
#   只在定时位复现（交互 shell 的 python3=3.11 不校验 help）⇒「我手动跑过是绿的」骗不过去。
# 判据只测可机械提取的一件事：能不能 parse。⛔不评价内容质量（那是 ①-⑧ 的辖区）。
ARTIFACT_EXCLUDE = ("__pycache__", ".venv", "site-packages", "node_modules",
                    "记忆琥珀", "归档", "存档包", "真源消副本前备份", "logs", ".git")
FM_ROOTS = ("记忆蓝图",)
HELP_ROOTS = ("脚本中心", "数字分身", "开发工具", "自定义层", "记忆蓝图")
_FM_BLOCK_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def _fm_check_file(fp, repo_root):
    """单件 frontmatter 解析判定（check_frontmatter_parse 与 pre-commit frontmatter_gate 共用本体·
    2026-11-29 T3 抽出：⛔禁止另写第二套 YAML 解析——同一命题两处实现＝双本账）。
    返回 (rel, err)；无 frontmatter ⇒ None（非登记件）；PyYAML 缺失 ⇒ None（调用方负责 unavailable 显形）。"""
    try:
        import yaml
    except ImportError:
        return None
    m = _FM_BLOCK_RE.match(open(fp, encoding="utf-8", errors="replace").read())
    if not m:
        return None  # 无 frontmatter ⇒ 不是登记件，本腿不管
    try:
        yaml.safe_load(m.group(1))
    except Exception as exc:
        # ⛔只 catch ValueError 会漏：PyYAML 的断行/词法错抛 ParserError/ScannerError
        #   （均非 ValueError 子类·夹具 F1 实测炸过一次）→ 漏 catch=整腿崩=静默失明
        # 消息取 problem+行号：str(exc) 末行是裸 "^"，对人不可用（v1 实踩）
        _mk = getattr(exc, "problem_mark", None)
        _msg = (getattr(exc, "problem", None) or str(exc).split("\n")[0])[:100]
        return (os.path.relpath(fp, repo_root),
                "frontmatter L%s %s" % (getattr(_mk, "line", "?"), _msg))
    return None


def check_frontmatter_parse(repo_root, fm_roots=None):
    """返回 (bad, unavailable)。bad=[相对路径, err]；unavailable=PyYAML 缺失（⛔不得读成已通过）。"""
    try:
        import yaml
    except ImportError:
        return [], True
    bad = []
    for sub in (fm_roots or FM_ROOTS):
        base = os.path.join(repo_root, sub)
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in ARTIFACT_EXCLUDE]
            for f in fn:
                if not f.endswith(".md"):
                    continue
                fp = os.path.join(dp, f)
                r = _fm_check_file(fp, repo_root)
                if r:
                    bad.append(r)
    return bad, False


def check_argparse_help(repo_root, help_roots=None):
    """自有 .py 的 argparse help 串必须能过 `help % {}`（Py3.14 _check_help 的判据）。
    预筛：崩必同时含 `help=` 与 `%`——实测 3626 个 .py 里只有 633 个需要 AST 解析（5.8s→可接受）。"""
    bad = []
    for sub in (help_roots or HELP_ROOTS):
        base = os.path.join(repo_root, sub)
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in ARTIFACT_EXCLUDE]
            for f in fn:
                if not f.endswith(".py"):
                    continue
                fp = os.path.join(dp, f)
                txt = open(fp, encoding="utf-8", errors="replace").read()
                if "help=" not in txt or "%" not in txt:
                    continue
                try:
                    tree = ast.parse(txt)
                except SyntaxError:
                    bad.append((os.path.relpath(fp, repo_root), "语法错误·无法解析"))
                    continue
                for node in ast.walk(tree):
                    if not (isinstance(node, ast.keyword) and node.arg == "help"):
                        continue
                    try:
                        v = ast.literal_eval(node.value)
                    except (ValueError, SyntaxError):
                        continue  # 非常量 help（拼接/变量）·本腿不追
                    if isinstance(v, str):
                        # 判据 = argparse._check_help 的实盘行为（3.14 探针实测：
                        #   裸 %s→TypeError、%(default)s→KeyError 均不崩；
                        #   `%` 后接非格式字符（如 "57% 空白"）→ValueError=import 即死）
                        try:
                            v % {}
                        except ValueError:
                            bad.append((os.path.relpath(fp, repo_root),
                                        "L%d help 串含裸 %%（Py3.14 argparse 必崩·改 %%%%）" % node.lineno))
                        except Exception:
                            pass  # TypeError/KeyError：3.14 实测不崩（import 照过）⇒⛔不误报成腿崩
    return bad


# —— 件⑭ 文档结构完整性（2026-10-05·2026-11-29 T1 回灌·原号 件⑩ 因现役件 ⑩=argparse help 占用而顺延）——
DEFAULT_STRUCT_DIRS = [
    os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "记忆蓝图"),
]

_STRUCT_SKIP_PARTS = ("记忆琥珀", "__pycache__", ".git", "node_modules", "归档")

_FM_KEY_RE = re.compile(r"^\s*(?:#[^#]|-\s|[A-Za-z_一-鿿][\w一-鿿.\-]*\s*:)")

_HEAD_NUM_RE = re.compile(r"^(#{2,3})\s+([^\s、]+)、")


def _collect_struct_targets(extra_paths, extra_dirs=None):
    """收集待检 md：显式传入的文档 + DEFAULT_STRUCT_DIRS（+ --struct-dirs 临时探面目录）
    下全部非 .bak 的 md。extra_dirs 只为「探明缺陷面差集」用，⛔不进默认——
    盲扩默认＝一次性把存量债拉进 Stop 链，守卫变噪音就会被无视（2026-10-05）。"""
    seen, out = set(), []
    for p in list(extra_paths or []):
        if p and os.path.isfile(p) and p.endswith(".md") and p not in seen:
            seen.add(p)
            out.append(p)
    for d in list(DEFAULT_STRUCT_DIRS) + list(extra_dirs or []):
        if not os.path.isdir(d):
            continue
        for dp, _dn, fn in os.walk(d):
            if any(part in dp for part in _STRUCT_SKIP_PARTS):
                continue
            for n in sorted(fn):
                if not n.endswith(".md") or ".bak" in n or "归档" in n:
                    continue
                p = os.path.join(dp, n)
                if p not in seen:
                    seen.add(p)
                    out.append(p)
    return out


def check_doc_structure(paths):
    """返回 [{file, line, kind, text}]，kind ∈ {fm_unclosed, fm_body, head_dup}"""
    findings = []
    for p in paths:
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                lines = f.read().split("\n")
        except Exception:
            continue
        if not lines or lines[0].strip() != "---":
            continue  # 无 frontmatter 的文件不归本件管
        close = None
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                close = i
                break
        if close is None:
            findings.append({"file": p, "line": 1, "kind": "fm_unclosed",
                             "text": "frontmatter 开启后无闭合 ---"})
            close = len(lines)
        for i in range(1, close):
            ln = lines[i]
            # 2026-11-29 回灌轮加固①：缩进行=合法 YAML 块标量续行（折叠 summary·yaml_ok 实证）不判插穿；
            #   裸非缩进非键行（正文插穿/硬折行·S3/S4）仍抓——判据与现行文档约定对齐，非迁就存量。
            if not ln.strip() or _FM_KEY_RE.match(ln) or ln[:1] in (" ", "\t"):
                continue
            findings.append({"file": p, "line": i + 1, "kind": "fm_body",
                             "text": ln[:80]})
        buckets = {}
        # 2026-11-29 回灌轮加固②：撞号桶加**父节上下文**——「章节内重启编号」（每章各自 一、二、三）
        #   是全库现行约定（06-跨端适配规范/各端 CHANGELOG 实证 6 处假红根因），父节不同=不撞；
        #   根级真撞号（01-规范「二·四十」×2·无父节掩蔽）仍抓。
        last2 = None
        for i, ln in enumerate(lines):
            m = _HEAD_NUM_RE.match(ln)
            if ln.startswith("## ") and not ln.startswith("### "):
                # 「## 」级标题（无论带不带「、」号）都是 L3 的父节锚——锚认行不认号，
                #   否则「## 甲章」类无号章节名不匹配 _HEAD_NUM_RE ⇒ 父节全 None ⇒ 重启编号假红（S10 实证）
                key = ("L2", None, m.group(2) if m else ln.strip()[:24])
                last2 = ln.strip()[:40]
            elif m:
                if len(m.group(1)) <= 2:      # 「## 」级：父=文档根
                    key = ("L2", None, m.group(2))
                else:                          # 「### / #### 」级：父=最近「## 」行
                    key = ("L3", last2, m.group(2))
            else:
                continue
            buckets.setdefault(key, []).append(i + 1)
        for (_lvl, _par, num), ls in sorted(buckets.items()):
            if len(ls) > 1:
                findings.append({"file": p, "line": ls[1], "kind": "head_dup",
                                 "text": "同级标题编号「%s」重复（行 %s）"
                                         % (num, "/".join(str(x) for x in ls))})
    return findings


def main():
    ap = argparse.ArgumentParser(description="守卫 文档声称 vs 守卫全宇宙实挂 一致性巡检")
    ap.add_argument("--settings", default=DEFAULT_SETTINGS)
    ap.add_argument("--docs", nargs="*", default=DEFAULT_DOCS)
    ap.add_argument("--reverse", action="store_true", help="额外做反向完整性检查")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    ap.add_argument("--backflow-seed", action="store_true",
                    help="打印当前缺失名单（一次性标定 BACKFLOW_STOCK 用）")
    ap.add_argument("--ts-seed", action="store_true", dest="ts_seed",
                    help="打印当前「估算时间戳」名单 key（一次性标定 TS_STOCK 用·2026-11-29 回灌）")
    ap.add_argument("--banned-seed", action="store_true", dest="banned_seed",
                    help="打印当前「封禁守卫复活通道」名单 key（一次性标定 BANNED_GUARD_STOCK 用·2026-11-29 回灌）")
    ap.add_argument("--struct-dirs", nargs="*", default=None,
                    help="件⑭ 临时探面：额外扫这些目录下的 md（只看量·不写进默认白名单）")
    ap.add_argument("--script-center", action="store_true",
                    help="额外做 开发工具/ ↔ scripts_manifest.json 对账（半边D消费者·机械自校正）")
    ap.add_argument("--self-test", action="store_true", dest="self_test",
                    help="跑配对/回流/交接单夹具（例数由运行输出，⛔不写死在文案）")
    args = ap.parse_args()

    if args.self_test:
        print("=== guard_doc_consistency.py 自测夹具（§二 配对） ===")
        return run_selftest()

    if args.backflow_seed:
        reg = load_registry(next((d for d in args.docs if os.path.basename(d) == "守卫编写规范.md"), None))
        fam = next((d for d in args.docs if os.path.basename(d) == "守卫家族实例.md"), None)
        txt = open(fam, encoding="utf-8", errors="replace").read() if fam and os.path.exists(fam) else ""
        miss, _n, _st = check_philosophy_backflow(reg, txt)
        print("BACKFLOW 缺失 %d / 注册表在册 %d" % (len(miss), len(reg)))
        for m_ in miss:
            print("  " + m_)
        return 0

    if args.ts_seed:
        fresh_, aged_, err_ = scan_estimated_timestamps(os.path.expanduser("[记忆共享中心]"))
        print("TS 新犯 %d · 存量 %d · 通道异常 %s" % (len(fresh_), len(aged_), err_ or "无"))
        for it in fresh_:
            print('    "%s",' % it["key"])
        return 0

    if args.banned_seed:
        fr_, ag_, er_ = scan_banned_guard_channels(os.path.expanduser("[记忆共享中心]"))
        print("封禁守卫复活通道 新犯 %d · 存量 %d · 通道异常 %s" % (len(fr_), len(ag_), er_ or "无"))
        for it in fr_:
            print('    "%s",' % it["key"])
        return 0

    if not os.path.exists(args.settings):
        print(f"[ERR] settings 不存在: {args.settings}", file=sys.stderr)
        return 2

    actual = load_actual(args.settings)
    # 聚合「全宇宙」实挂真相源：9 宿主配置 + git pre-commit Hook + registry_guards 目录发现
    # （2026-08-24 根治：原仅 WorkBuddy settings.json → 跨宿主/pre-commit 守卫误报 phantom）
    # （2026-08-24 补：registry_guards 自动发现通道——doenglingz_guard 类目录守卫不出现在 JSON 配置）
    # （v0.9 补：聚合器花名册通道——stop_hook_aggregator/ups_aggregator 代发守卫不在 settings.json 文本）
    # （v0.9 补：Hermes 插件目录通道——插件形态注册不在 config.yaml 文本）
    # （v0.9 补：端扩展插件目录通道——LobsterAI/AutoClaw JS 插件不在 openclaw.json 文本）
    # （v0.9 补：包装壳内容提取通道——宿主引用 .sh 壳·壳内 import .py 内核）
    mounted_all = (load_all_host_mounted() | load_git_precommit_mounted()
                   | load_registry_guards_mounted() | load_aggregator_roster_mounted()
                   | load_hermes_plugins_mounted() | load_extension_dirs_mounted()
                   | load_shell_wrappers_mounted())
    family_doc = next((d for d in args.docs if os.path.basename(d) == "守卫家族实例.md"), None)
    spec_doc = next((d for d in args.docs if os.path.basename(d) == "守卫编写规范.md"), None)

    claims = load_family_claims(family_doc, mounted_all) if family_doc else []
    registry = load_registry(spec_doc) if spec_doc else set()

    # —— 正向：文档声称挂载但全宇宙均未实挂 → 虚报（硬漂移）——
    phantom = []
    for script, event in claims:
        if script not in mounted_all:
            phantom.append((script, event))

    # —— 反向：注册表成员且实挂但 §二 未声称 → 遗漏（可选）——
    missing_doc = []
    if args.reverse:
        claimed_scripts = {s for s, _ in claims}
        for script in actual:
            stem = os.path.splitext(script)[0]
            if stem in registry and script not in claimed_scripts:
                missing_doc.append(script)

    # —— 三件套（§3.0 ①入库）：注册表脚本必须"守卫全宇宙已落地" ——
    repo_root = os.path.expanduser("[记忆共享中心]")
    orphans, ghosts = check_registry_resolved(registry)

    # —— ④ 查悬空（§3.3 反哺落地）：待完成/交接文档"必做"项 ↔ 落地痕迹 ——
    tracked, disk = scan_guard_universe()
    todo_dir = os.path.join(os.path.expanduser("[记忆共享中心]"), "自定义层", "待完成工作")
    dangling = scan_pending_todo(todo_dir, repo_root, tracked, disk)
    # ④c 同一条悬空判据换声明源：现役 launchd 作业 + 链 STEPS（工单 D7② 根治·2026-09-18·2026-11-29 回灌）
    dangling += scan_scheduled_untracked(repo_root)   # ⛔不传跨仓并集 tracked（备份仓同名副本会掩蔽·见 tracked_in_repo）

    # —— ④b 跨端交接单收件人（立单必有机械消费者·2026-09-18）——
    handoff = check_handoff_pending(todo_dir)

    # —— ⑪ 估算时间戳（`HH:Mx`）显形（QCN-20260918-001 反哺·PAT-045 机械承接·2026-11-29 回灌）——
    ts_fresh, ts_aged, ts_err = scan_estimated_timestamps(
        repo_root, today=datetime.date.today().isoformat())

    # —— ⑫ 封禁守卫「分发面复活通道」显形（D25 根治·发布库/ 域·2026-11-29 回灌）——
    bg_fresh, bg_aged, bg_err = scan_banned_guard_channels(
        repo_root, today=datetime.date.today().isoformat())

    # —— ⑬ U+FFFD 替换符（写通道静默损坏·D21·2026-11-29 回灌）——
    ff_fresh, ff_aged, ff_err = scan_replacement_char(repo_root)

    # —— ⑤ 开发工具/ ↔ scripts_manifest 对账（半边D消费者·机械自校正）——
    sc_orphans, sc_dangling = ([], []) if not args.script_center else check_script_center(SCRIPT_CENTER_MANIFEST)
    sc_verdict_debt = [] if not args.script_center else check_verdict_debt(SCRIPT_CENTER_MANIFEST)

    # —— ⑥ 件④哲学回流（§四在册 ↔ 家族实例提及·新缺=硬红·存量=⚪显形）——
    fam_text = ""
    if family_doc and os.path.exists(family_doc):
        fam_text = open(family_doc, encoding="utf-8", errors="replace").read()
    bf_missing, bf_new, bf_stock = check_philosophy_backflow(registry, fam_text)

    # —— 件⑭ 文档结构完整性（默认开启·不读文档也会被抓·2026-10-05·2026-11-29 回灌）——
    struct = check_doc_structure(_collect_struct_targets(args.docs, args.struct_dirs))

    # 有主/无主分级（handoff_claimed 回灌）：无主孤儿/悬空硬红；已在册交接单点名的 ⚪ 一条账一个主人
    claimed = handoff_claimed(todo_dir)
    orphans_unowned = [o for o in orphans if o not in claimed]
    orphans_ticketed = [o for o in orphans if o in claimed]
    dang_unowned = [d for d in dangling
                    if os.path.splitext(os.path.basename(d["name"]))[0] not in claimed]
    drift = bool(phantom) or bool(orphans_unowned) or bool(dang_unowned) or bool(sc_dangling)
    drift = drift or bool(bf_new) or bool(handoff) or bool(ts_fresh) or bool(bg_fresh) \
        or bool(ff_fresh) or bool(sc_verdict_debt) or bool(struct)

    # —— ⑦ 条文号唯一性（2026-10-07·条文45撞号案·并发立法防再同号）——
    art_dups = check_article_duplication(repo_root)
    drift = drift or bool(art_dups)

    # —— ⑧ 官方源引用符号在位性（2026-10-11·宪法铁律#6 机械承接器·行号漂移案）——
    off_drift = check_official_ref_integrity(repo_root)
    drift = drift or bool(off_drift)

    # —— ⑨⑩ 自身语法可解析（只在正向腿跑：reverse/script-center 是同一批文档的另一视角，
    #     重复跑 = 白付 7s×2 且摘要口径不变·正向腿是权威全量腿）——
    fm_bad = py_bad = []
    fm_unavail = False
    if not args.reverse and not args.script_center:
        fm_bad, fm_unavail = check_frontmatter_parse(repo_root)
        py_bad = check_argparse_help(repo_root)
        drift = drift or bool(fm_bad) or bool(py_bad) or fm_unavail

    if args.json:
        print(json.dumps({
            "actual_mounts": {k: sorted(v) for k, v in sorted(actual.items())},
            "doc_claims": [list(c) for c in claims],
            "phantom_claims": [list(p) for p in phantom],
            "missing_doc_registered_mounted": sorted(missing_doc),
            "orphan_scripts_untracked": orphans,
            "ghost_scripts_not_found": ghosts,
            "dangling_pending": dangling,
            "handoff_pending": handoff,
            "script_center_orphans": sc_orphans,
            "script_center_dangling": sc_dangling,
            "script_center_verdict_debt": sc_verdict_debt,
            "ts_estimated_new": ts_fresh,
            "ts_estimated_stock": ts_aged,
            "ts_leg_unavailable": bool(ts_err),
            "banned_guard_channels_new": bg_fresh,
            "banned_guard_channels_stock": bg_aged,
            "banned_leg_unavailable": bool(bg_err),
            "fffd_new": ff_fresh,
            "fffd_stock": ff_aged,
            "fffd_leg_unavailable": bool(ff_err),
            "doc_structure": struct,
            "backflow_missing": bf_missing,
            "backflow_new_debts": bf_new,
            "backflow_stock_debts": bf_stock,
            "article_number_collisions": [[f, d] for f, d in art_dups],
            "official_ref_symbol_drift": off_drift,
            "frontmatter_unparseable": [list(b) for b in fm_bad],
            "frontmatter_leg_unavailable": fm_unavail,
            "argparse_help_crash": [list(b) for b in py_bad],
            "drift": drift,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"实挂守卫（SSOT · settings.json）: {len(actual)} 个")
        for k in sorted(actual):
            print(f"  ✅ {k}  ←  {', '.join(sorted(actual[k]))}")
        print()
        if phantom:
            print(f"❌ 文档虚报挂载（声称已挂但实际未挂）: {len(phantom)} 个")
            for s, e in phantom:
                print(f"   - {s} @ {e}  （§二 声称，settings.json 无）")
        else:
            print("✅ 无文档虚报（§二 声称的挂载均已在 settings.json 落地）")
        if args.reverse:
            print()
            if missing_doc:
                print(f"⚠️ 实挂但 §二 未登记挂载状态（文档遗漏）: {len(missing_doc)} 个")
                for s in sorted(missing_doc):
                    print(f"   - {s}")
            else:
                print("✅ 无文档遗漏（实挂守卫均已在 §二 登记）")
        print()
        if bf_new:
            print(f"❌ 件④哲学回流缺口（§四在册但家族实例全文未提及·新账·§3.0 件④）: {len(bf_new)} 个")
            for s_ in bf_new:
                print(f"   - {s_}  （补 02-脚本家族实例/守卫家族实例.md §二 对应辖区行后消除）")
        elif bf_missing:
            print(f"⚪ 件④哲学回流：新缺 0 · 存量 {len(bf_missing)}（名单见 BACKFLOW_STOCK·只显形不硬红）")
        else:
            print("✅ 件④哲学回流：§四在册脚本在家族实例均有提及")
        print()
        if orphans:
            print(f"{'❌' if orphans_unowned else '⚪'} 孤儿脚本（仓库内脚本根存在·但未入库·§3.0 ①）: {len(orphans)} 个"
                  f"（无主 {len(orphans_unowned)}·已挂单 {len(orphans_ticketed)}）")
            for s in orphans:
                tag = "🔴 无主·计入硬漂移" if s in orphans_unowned else "⚪ 已被在册交接单点名·归归属端"
                print(f"   - {s}.py/.sh/.ps1  （{tag}·git add + commit 后消除）")
        else:
            print("✅ 注册表脚本全部已落地（仓库跟踪 + 跨宿主目录 + 记忆琥珀·§3.0 ①过）")
        if ghosts:
            print(f"⚠️ 全宇宙守卫目录均未找到（真缺失·硬漂移·仅提示）: {len(ghosts)} 个")
            for s in ghosts:
                print(f"   - {s}")
        print()
        if dangling:
            print(f"{'❌' if dang_unowned else '⚪'} 悬空承诺（待完成文档/现役调度声明「必做」项无落地痕迹·§3.3+④c）: {len(dangling)} 项"
                  f"（无主 {len(dang_unowned)}·已挂单 {len(dangling) - len(dang_unowned)}）")
            for d in dangling[:30]:
                print(f"   - {d['src_line']}  [{d['kind']}] {d['name']}  （{d['reason']}）")
            if len(dangling) > 30:
                print(f"   … 其余 {len(dangling)-30} 项")
        else:
            print("✅ 无悬空承诺（待完成/交接文档「必做」项均有落地痕迹）")
        print()
        if ts_err:
            print(f"⚠️ 件⑪未评估（快通道故障已走降级通道·⛔不当作已检查通过）：{ts_err}")
        if ts_fresh:
            print(f"❌ 件⑪估算时间戳（变更记录写了 `HH:Mx` 而非 date/stat 实取·新犯·PAT-045）: {len(ts_fresh)} 处")
            for it in ts_fresh[:20]:
                print(f"   - {it['rel']}:{it['line']}  「{it['text']}」  （值改成本次 date 或 stat mtime 实取·⛔不写估算）")
            if len(ts_fresh) > 20:
                print(f"   … 其余 {len(ts_fresh)-20} 处")
        elif ts_aged:
            print(f"⚪ 件⑪估算时间戳：新犯 0 · 存量 {len(ts_aged)}（TS_STOCK·{TS_STOCK_DEADLINE} 后自动转红·⛔不改写历史值=伪造取证）")
        else:
            print("✅ 件⑪无估算时间戳形态（变更记录时间均来自实取）")
        print()
        if bg_err:
            print(f"⚠️ 件⑫未评估（发布库 扫描根异常·⛔不当作已检查通过）：{bg_err}")
        if bg_fresh:
            print(f"❌ 件⑫封禁守卫分发面复活通道（发布库 把已禁守卫当活体/待装教给新用户·新犯·D25）: {len(bg_fresh)} 处")
            for it in bg_fresh[:20]:
                print(f"   - {it['rel']}:{it['line']}  [{it['guard']}]  （该行退役、或改为 SOUL 软约束承载后消除）")
            if len(bg_fresh) > 20:
                print(f"   … 其余 {len(bg_fresh)-20} 处")
        elif bg_aged:
            print(f"⚪ 件⑫封禁守卫复活通道：新犯 0 · 存量 {len(bg_aged)}（BANNED_GUARD_STOCK·{BANNED_GUARD_DEADLINE} 后自动转红）")
        else:
            print("✅ 件⑫发布库无封禁守卫复活通道（分发面未把已禁守卫当活体/待装）")
        print()
        if ff_err:
            print(f"⚠️ 件⑬未评估（{ff_err}·⛔不当作已检查通过）")
        if ff_fresh:
            print(f"❌ 件⑬U+FFFD 替换符（写通道把 emoji 吃成占位符·新犯·D21）: {len(ff_fresh)} 处")
            for it in ff_fresh[:20]:
                print(f"   - {it['rel']}:{it['line']}  （修复：从 git 历史同条文逐字取回；不可证则归该条目作者端，⛔不猜字节）")
            if len(ff_fresh) > 20:
                print(f"   … 其余 {len(ff_fresh)-20} 处")
        elif ff_aged:
            print(f"⚪ 件⑬U+FFFD 替换符：新犯 0 · 存量 {len(ff_aged)}（FFFD_STOCK·{FFFD_STOCK_DEADLINE} 后自动转红·⛔不改写不可证原文=伪造取证）")
        else:
            print("✅ 件⑬本仓跟踪 *.md 无 U+FFFD（写通道未再静默损坏字形）")
        print()
        if handoff:
            print(f"❌ 跨端交接单超龄未接单（≥{HANDOFF_AGE_DAYS} 天仍有「{HANDOFF_UNCLAIMED}」行·立单必有收件人）: {len(handoff)} 份")
            for h in handoff[:10]:
                print(f"   - {h['file']}  {h['reason']}  （接单方回填处置列＋更新 status 后消除；确不支持则改判 ⛔ 并写明理由）")
        else:
            print("✅ 无超龄未接单的跨端交接单")
        if args.script_center:
            print()
            if sc_dangling:
                print(f"❌ scripts_manifest 悬空条目（声称存在·但磁盘无·硬漂移）: {len(sc_dangling)} 个")
                for p in sc_dangling[:30]:
                    print(f"   - {p}")
            else:
                print("✅ scripts_manifest 无悬空条目（全部声称脚本均存在于磁盘）")
            if sc_orphans:
                print(f"⚠️ 开发工具/ 在册范围未入册脚本（提示·非硬漂移）: {len(sc_orphans)} 个")
                for p in sc_orphans[:30]:
                    print(f"   - {p}")
                if len(sc_orphans) > 30:
                    print(f"   … 其余 {len(sc_orphans)-30} 个")
            else:
                print("✅ 开发工具/ 在册范围无未入册脚本（库存与 manifest 一致）")
            if sc_verdict_debt:
                print(f"❌ 条文一待裁欠账（verdict=待裁 或缺失·在册未裁·应清·工单 T3·2026-11-29 回灌）: {len(sc_verdict_debt)} 条")
                for it in sc_verdict_debt[:30]:
                    print(f"   - {it['name']}  [{it['verdict'] or '缺失'}]  （{it['path']}）")
                if len(sc_verdict_debt) > 30:
                    print(f"   … 其余 {len(sc_verdict_debt)-30} 条")
            else:
                print("✅ 条文一待裁欠账清零（全库 verdict 均已裁或合法显形）")
        print()
        if struct:
            print(f"❌ 件⑭文档结构破损（frontmatter 被正文插穿 / 同级标题编号撞号）: {len(struct)} 处")
            for s_ in struct[:30]:
                print(f"   - {s_['file']}:{s_['line']}  {s_['kind']}  {s_.get('text', '')[:70]}")
            if len(struct) > 30:
                print(f"   … 其余 {len(struct)-30} 处")
        else:
            print("✅ 件⑭文档结构完整（frontmatter 无正文插入·同级标题编号无重复）")
        print()
        if art_dups:
            print(f"❌ 标识号撞号（同文件「## 条文 N」/「§X.Y·扩Z」/「^- **vX.Y.Z」多现·⑦·并发同号病）: {len(art_dups)} 个文件")
            for fp, d in art_dups:
                print(f"   - {fp}  {d}")
                # C 形态（CHANGELOG 版本号）单独给处置口径——⛔ 不套用条文让号那套
                _ver_dups = {k: v for k, v in d.items() if str(k).startswith("版本 ")}
                if _ver_dups:
                    print(f"     ↳ CHANGELOG 版本号撞号处置：按该文件多端共写纪律「后加者让号·加区分后缀」")
                    print(f"        （如 v1.3.126 → v1.3.126-H；H=端名首字母）。带后缀与裸号=不同号·同后缀重复仍算撞。")
                else:
                    print(f"     ↳ 条文/段号撞号处置：按让号先例归位（外部机械落点引用密度低者让号·历史文字冻结）")
        else:
            print("✅ 无标识号撞号（记忆蓝图/ 全部 .md 的条文号/扩字母段号/CHANGELOG 版本号均唯一）")
        print()
        if off_drift:
            print(f"❌ 官方源引用符号漂移（文档引用的符号名不在 live 官方源·宪法铁律#6·行号随版本必漂·符号名跨版本稳定）: {len(off_drift)} 处")
            for fp, base, sym, ln in off_drift[:40]:
                print(f"   - {fp}:{ln} → {base} 的 `{sym}` 不在源里（改符号名为 live 实际名·或该功能已下线则删引用）")
            if len(off_drift) > 40:
                print(f"   … 其余 {len(off_drift)-40} 处")
        else:
            print("✅ 官方源引用符号全部在位（文档引用的 Hermes 官方符号名与 live 源一致）")
        print()
        if fm_unavail:
            # ⛔"查不了"不等于"已通过"：仪器缺失必须显形计红（与 relay 侧 MISS/RUNFAIL 同口径）
            print("🔴 件⑨frontmatter 语法腿：本端无 PyYAML ⇒ 无法判定（⛔不得读成已通过·pip install pyyaml 后消除）")
            print("   - 🔴 PY YAML 解释器缺失·件⑨本轮未执行")
        elif fm_bad:
            print(f"❌ 件⑨frontmatter 语法断（记忆蓝图 登记件的 YAML 头无法 safe_load·升版动作塞入未转义引号所致）: {len(fm_bad)} 个")
            for rel, msg in fm_bad[:20]:
                print(f"   - ❌ {rel}  {msg}  （summary/version 内层 ASCII 引号改 \\\" 或「」后消除）")
            if len(fm_bad) > 20:
                print(f"   … 其余 {len(fm_bad)-20} 个")
        else:
            print("✅ 件⑨frontmatter 语法：记忆蓝图 全部登记件 YAML 头可 safe_load")
        if py_bad:
            print(f"❌ 件⑩argparse help 语法崩（help 串过不了 `help % {{}}`·Py3.14 add_argument 即 ValueError→整腿静默死）: {len(py_bad)} 处")
            for rel, msg in py_bad[:20]:
                print(f"   - ❌ {rel}  {msg}")
            if len(py_bad) > 20:
                print(f"   … 其余 {len(py_bad)-20} 处")
        else:
            print("✅ 件⑩argparse help 语法：自有 .py 的 help 串均可被 % 格式化（Py3.14 不崩）")
        print()
        print("结论:", "发现硬漂移，需修正文档或机制" if drift else "一致，无漂移 ✅")

    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
