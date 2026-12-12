#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_registry_audit.py v1.4.1 — 守卫登记五问审计（2026-10-01·皮叔令「没登记的就去登记」）

## 你的原话
「那没有登记的就去登记啊——在那个哲学脚本、哲学文件里面，要把这些脚本的相关路径给标出来啊，
  你评估一下，标在哪里是最显眼、最能够让AI能读到。」

## 取证结论（⛔推翻了我最初的方案设想·必读）
1. **AI 每轮只读 `~/.hermes/SOUL.md`(5767字) + `memories/MEMORY.md`(2184字)**——
   全项目唯二常驻文件。登记表放哪都**不会被自动读到**。
2. `memories/MEMORY.md` 实测 **2184/2200 字符，只剩 16 字符**——
   ⛔塞不进任何脚本路径（383条≈11500字符，超上限3倍）。
3. 现存三处候选落点的可达性：
   - `开发工具/README.md`（29行）— AI **ls 目录时可见**，但需主动 ls
   - `守卫编写规范 §四注册表`（L555-695·869 行大文件深埋）— AI 除非专程读否则看不到
   - `scripts_manifest.json`（3291行）— **机器读**，AI 默认不读

⇒ **结论：明细不可能也不该进 MEMORY；正解是「MEMORY 一条指针 + 机器自动触发」。**

## 本脚本的职责（登记五问·每问都可机械判·计数口径 2026-11-13 归真：Q4 v1.3.0、Q5 v1.4.0 已入列，旧「三问」系自述漂移）
不是"再维护一份表"（那会变成第四台双本账），而是**回答五个治理问题**：
  Q1 有多少脚本没进 manifest？（含递归·⛔只扫顶层是 2026-10-01 当日实测过的错）
  Q2 有多少 manifest 条目指向已消失的文件？（dangling·v1.2.0 起判据＝**逐条解析在册 `path`**，
     ⛔不再拿 basename 与扫描面求差——旧形态因扫描面缺 `开发工具/` 把 28 条在册好件报成假红）
  Q3 新建脚本有没有进 manifest？（mtime 近 N 分钟内 ⇒ 未入册＝活跃期·按 registrar 契约豁免）
  Q5 守卫域（脚本中心/守卫/）在盘的现役守卫件，有没有 §四注册表那一行？（v1.4.0 新增·方向与件③相反）
     立案实证（2026-11-13 本会话）：该域在盘 147 件、§四在册命中 57 件、**未在册 90 件**——
     `guard_scan_domain_ssot.py` 自己就在差额里（v1.0→v1.2 三轮施工、两条新判据、9 例夹具，
     规范里一个字都没有）。皮叔问「这次对齐了，之后我怎么知道」，答案原本是「靠人记得」。
     为什么三道既有网都漏了这块（⇒ 是结构缺口，不是某次忘了）：
       · guard_doc_consistency 件③ = 注册表 → 磁盘（查幽灵/孤儿），**方向相反**，结构性看不见「没登记」
       · script_family_check L2 发现面 = 开发工具 + 技能配置/*/scripts（首轮 159 假阳性后收窄）
       · registry_precheck_guard 事前钩子域 = 开发工具｜技能配置/*/scripts｜数字分身/scripts（不含 脚本中心）
     分级（⛔不搞恒红，也⛔不搞"只显形没人看"）：存量进基线台账只 ⚠️ 显形；
     **基线之外新增的未在册件 = 🔴 判红 rc=1**（新债当场响）；差集 ⊆ 基线 ⇒ 台账剪枝（存量只降不升·可查递减）。
  Q4 §四 行内「台账路径＝」声明有没有和守卫源码常量对不上？（v1.3.0 新增·治「散文转写路径 ≠ 代码真源」）
     病案两条同族（2026-11-13 实测）：①`qoderdesktop_rules_size_guard` 行写 `logs/qoderdesktop_rules_size.jsonl`
     ——磁盘无此件，代码常量是 `~/.qoder/state/rules_size_history.jsonl`；②`registry_precheck_guard` 行写
     `开发工具/logs/registry_promise.jsonl`——磁盘与代码均为 `脚本中心/logs/registry_promise.jsonl`（②系
     2026-09-19 立行时的旧目录名，脚本中心迁移后散文未跟上＝**陈旧型虚报**，非本人笔误）。
     危害＝台账路径是**下轮复检入口**，入口写错 ⇒ 按错路径查不到 ⇒ 误判「守卫没在运行」并把正确数据当欠账处理。
     ⛔不扫全表散文：只认行内显式槽 `台账路径＝` 后面那个反引号路径——原因＝散文里大量「历史原写」「别端路径」
     引用，全扫必造假红（§3.9 假红仪器治尺·本案自己刚犯过 28 条那一案）。判不了的（源码非字面量常量）记 ⚪ 不记红。

## ⛔ 纪律
· 只读**被审对象**·⛔不改任何被审文件·⛔不自动登记（登记由 manifest_registrar.py 执行器负责·⛔不抢它的活）
· Q5 唯一写入＝本腿自己的基线台账 `脚本中心/logs/guard_registry_q5_baseline.json`（write-if-content-changed·同 registry_precheck/stamp_precheck 留痕先例·⛔不碰被件）
· ⛔ 不自动把「未入册」判成「漏登」——须先分类（一次性卡片生成器 ≠ 守卫）
· 分类口径照抄 registrar 的设计意图：`_cards_*/_gen_round*/__init__` = 一次性产物
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import sys as _sys, os as _os; _SCROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _SCROOT in _sys.path or _sys.path.insert(1, _SCROOT)  # sc-rootfix-20261014 域搬补路
import glob
import json
import os
import re
import sys
import time

__version__ = "v1.4.1"   # v1.4.1(2026-11-13·Qoder Desktop·自逮)：Q5 台账改「只降不升」——原实现把本轮新债当场写回基线，下轮它变「存量」不再红＝仪器自愈成绿（与自己写的「⛔不手改基线把它塞进去」直接矛盾）；同时抽 q5_leg() 窄口供 --only-q5 消费者编排，夹具 L28/L29（纯函数交集 + 落盘读回实证）
# v1.4.0(2026-11-13·Qoder Desktop·皮叔问「这次不对齐之后我怎么知道」)：新增 Q5「守卫域在盘件 → §四在册 差集」——与件③方向相反的那一半（在盘却无行），存量入基线只显形、基线外新增判红；详见 docstring Q5   
# v1.3.0(2026-11-13·Qoder Desktop 治尺)：新增 Q4「§四 行内台账路径声明 ≡ 守卫源码字面量路径常量」——把 v1.2.311 一次性纠正的「散文虚报台账路径」升为可复检机械判据（槽式·⛔不全扫散文防假红）；详见 docstring Q4
# v1.2.0(2026-11-12·Qoder Desktop 治尺)：Q2 dangling 判据由「basename 差集」改为「逐条解析在册 path」——真盘 28 假红 → 0；详见 dangling_entries() docstring
# v1.1.0(2026-10-09·童灵根治)：MANIFEST 改经 manifest_locator 解析
# ⚠️ DEV/SC 语义 = **本机脚本扫描面**（manifest_registrar 同源口径·两处都要扫：
#    开发工具侧软链 + 脚本中心侧实体），⛔ 不当作 manifest 落点用。
DEV = os.path.expanduser("[记忆共享中心]/脚本中心")
SC = os.path.expanduser("[记忆共享中心]/脚本中心")
# 🔧 2026-10-09 根治「派生副本找不到 manifest」一族病（与 guard_index_pointer 同因）：
#    原式假定 manifest 与本脚本同目录；物理真源在 `开发工具/`（发布链 SSOT·⛔不可搬）
#    ⇒ 找不到时 `manifest_names()` 返回 ({}, None) ⇒ 读着像「在册 0 条」静默失效。
#    ✅ 改经共用定位器 manifest_locator（自身→上级→runtime_paths→作者态兜底）。
#    ⚠️ 本脚本原有 `if not os.path.isfile(MANIFEST): return {}, None` 的容错保留
#       （Fail-Loud 由 CLI 层负责），但容错不再等于「0 条」——见 main() 显形分支。
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from manifest_locator import find_manifest, ManifestNotFound
    try:
        MANIFEST = find_manifest(__file__)
    except ManifestNotFound:
        MANIFEST = os.path.join(DEV, "scripts_manifest.json")   # 交 main() 指名报错
except ImportError:
    MANIFEST = os.path.join(DEV, "scripts_manifest.json")       # 定位器缺失 ⇒ 原式兜底
REGISTRY = os.path.expanduser(
    "[记忆共享中心]/记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md")
SETTLE_MINUTES = 10   # 与 manifest_registrar 的成熟期闸门同口径

# v1.2.0：Q2 dangling 的解析根（manifest 的 `path` 有三种在册形态——
#   ①HOME 相对（[记忆共享中心]/脚本中心/…）②档案相对（脚本中心/守卫/…）③绝对路径（62 条·装机端）
#   ⇒ 解析根集合必须覆盖三者，否则在册件被误判「已消失」）
HOME = os.path.expanduser("~")
ENTRY_ROOTS = (HOME,
               os.path.expanduser("[记忆共享中心]"),
               os.path.join(os.path.expanduser("[记忆共享中心]"), "脚本中心"),
               os.path.join(os.path.expanduser("[记忆共享中心]"), "开发工具"))

# 一次性产物（registrar 契约③/④的同源分类·⛔这些不算漏登）
TEMP_PAT = re.compile(r"^(_cards_|_gen_round|_gen_subbatch|_step\d|_gen_20|__init__|_batch)")
# 守卫/检测族（这些漏登才是真问题）
GUARD_PAT = re.compile(r"(guard|check|verify|validate|scan|audit|lint|test)", re.I)


def collect():
    disk = {}
    for base in (DEV, SC):
        for f in glob.glob(os.path.join(base, "**", "*"), recursive=True):
            if os.path.isfile(f) and f.endswith((".py", ".sh")):
                disk.setdefault(os.path.basename(f), []).append(f)
    return disk


def manifest_names():
    """⚠️ scripts_manifest.json 的 `scripts` 是 **list[dict]**·⛔不是 dict。
    第一版把它当 dict 迭代⇒ 读数「在册 204/dangling 61」全错（2026-10-01 当日实测抓出）。
    正确读法：每条取 `name`/`path`；既有条目可能同名多路径（subfamily 复用）⇒ 用 multiset 语义。
    """
    if not os.path.isfile(MANIFEST):
        return {}, None, []
    d = json.load(open(MANIFEST, encoding="utf-8"))
    raw = d.get("scripts", [])
    out = {}
    if isinstance(raw, dict):            # 容错：万一结构变了要显形⛔不是静默兼容
        for k, v in raw.items():
            p = (v.get("path") if isinstance(v, dict) else k) or k
            out.setdefault(os.path.basename(str(p)), v)
        return out, d.get("generated"), [v for v in raw.values() if isinstance(v, dict)]
    for it in raw:
        if not isinstance(it, dict) or "name" not in it:
            continue
        out.setdefault(os.path.basename(str(it.get("path") or it["name"])), it)
    return out, d.get("generated"), [e for e in raw if isinstance(e, dict)]


def resolve_entry_path(path):
    """把在册条目的 `path` 逐根解析成磁盘实体；解析不到返回 None。
    绝对路径直接判存在性（装机端形态）。"""
    if os.path.isabs(path):
        return path if os.path.isfile(path) else None
    for root in ENTRY_ROOTS:
        cand = os.path.join(root, path)
        if os.path.isfile(cand):
            return cand
    return None


def dangling_entries(entries, resolver=resolve_entry_path):
    """Q2 判据（v1.2.0 根治·返回 [(name, recorded_path)]）。

    ⛔ 旧判据 = `set(manifest basename) - set(两目录扫描面 basename)`。
    病灶两条：①`DEV == SC == 脚本中心`（v1.1.0 路径迁移时两行写成同一个目录，
    注释里说的"开发工具侧"根本没进扫描面）；②按 basename 求差本身不检验记录路径——
    只要文件名不在扫描面里就算"已消失"。⇒ 实测 **28 条 dangling 全是假红**
    （逐条 `os.path.isfile(记录路径)` 全部为真，真 dangling = 0）。
    最危险的是报警文案「须 manifest_registrar --apply 退役回路处理」——
    红得指挥人去删正确的数据（假红诱导破坏性动作，比不响严重）。
    `resolver` 参数是夹具注入口：⛔不在生产判据里开分支，变异腿只换解析函数。
    """
    out = []
    for e in entries:
        p = str(e.get("path") or e.get("name") or "")
        if not p:
            continue
        if resolver(p) is None:
            out.append((str(e.get("name", "?")), p))
    return sorted(out)


# ─────────────────────────────────────────────────────────────────────────────
# Q4（v1.3.0）：§四 行内「台账路径＝」声明 ≡ 守卫源码字面量路径常量
#   设计取舍（⛔不越界）：
#   · 只认显式槽 `台账路径＝` 后的反引号路径。全表散文里有大量「本行原写 X」「别端 Y 端路径」
#     「设计内不存在」等**历史/引用**形态，全扫必造假红——本案自己就是刚被 28 条假红咬过的人。
#   · 代码侧只收**字面量拼装**（Path.home()/… ‖ expanduser("…") ‖ Path("…") ‖ os.path.join(字面量…)）。
#     `Path(__file__).parent / …` 这类运行时相对形态一律不收 ⇒ 记 ⚪「判不了」，⛔把判不了当违规（回落律）。
#   · 报警文案⛔不指挥破坏性动作：修法只有两种——改文档行 or 改代码常量，⛔不退役条目、⛔不删台账。
# ─────────────────────────────────────────────────────────────────────────────
LEDGER_SLOT_RE = re.compile(r"台账路径＝`([^`\n]+)`")
ROW_NAME_RE = re.compile(r"([\w.\-]+\.(?:py|sh))")
DATA_EXT = (".jsonl", ".json", ".log", ".csv", ".db")


def registry_rows(text):
    """§四 表行 → [(脚本名, 行原文)]。首格含 .py/.sh 才算成员行（⛔把示例/说明行算进来）。"""
    out = []
    for ln in text.splitlines():
        if not ln.startswith("|"):
            continue
        parts = re.split(r"(?<!\\)\|", ln)
        if len(parts) < 3:
            continue
        m = ROW_NAME_RE.search(parts[1])
        if not m:
            continue
        out.append((m.group(1), ln))
    return out


def _lit_path(node):
    """AST 字面量路径求值：非纯字面量拼装 ⇒ None（上层据此记 ⚪）。⛔不 exec/eval 被检代码。"""
    import ast
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left, right = _lit_path(node.left), _lit_path(node.right)
        if isinstance(left, str) and isinstance(right, str):
            return left.rstrip("/") + "/" + right.lstrip("/")
        return None
    if isinstance(node, ast.Call):
        f, a = node.func, node.args
        if (isinstance(f, ast.Attribute) and f.attr == "home"
                and isinstance(f.value, ast.Name) and f.value.id == "Path"):
            return HOME
        if len(a) == 1 and isinstance(a[0], ast.Constant) and isinstance(a[0].value, str):
            if isinstance(f, ast.Name) and f.id == "Path":
                return os.path.expanduser(a[0].value)
            if isinstance(f, ast.Attribute) and f.attr == "expanduser":
                return os.path.expanduser(a[0].value)
        if isinstance(f, ast.Attribute) and f.attr == "join":
            segs = [_lit_path(x) for x in a]
            if all(isinstance(s, str) for s in segs) and segs:
                return os.path.join(*segs)
        return None
    return None


def code_path_constants(src_text):
    """守卫源码模块级赋值里的**数据文件形态**字面量路径（realpath 后）。"""
    import ast
    try:
        tree = ast.parse(src_text)
    except SyntaxError:
        return set()
    out = set()
    for st in tree.body:
        if not isinstance(st, ast.Assign):
            continue
        v = _lit_path(st.value)
        if isinstance(v, str) and v.endswith(DATA_EXT):
            out.add(os.path.realpath(os.path.expanduser(v)))
    return out


def _source_of_default(name):
    """在册条目 ⇒ 解析源码路径（复用 Q2 的 resolve_entry_path·⛔不另起一套寻径）。"""
    man, _gen, entries = manifest_names()
    e = man.get(name)
    if not e:
        return None
    return resolve_entry_path(str(e.get("path") or e.get("name") or ""))


def ledger_slot_audit(rows, source_of=_source_of_default,
                      consts_of=code_path_constants, reader=None):
    """Q4 判据本体。返回 (reds, skips)。

    reds=[(脚本名, 行内声明路径, 源码常量 basename 集)]  ← 声明与代码对不上＝虚报/陈旧
    skips=[(脚本名, 行内声明路径, 原因)]                ← 判不了：源找不到 / 源码非字面量常量
    `source_of`/`consts_of` 是**夹具注入口**，生产判据不分叉（同 Q2 resolver 先例）。
    """
    reader = reader or (lambda p: open(p, encoding="utf-8", errors="replace").read())
    reds, skips = [], []
    for name, row in rows:
        for slot in LEDGER_SLOT_RE.findall(row):
            token = slot.strip().rstrip("，,。;；")
            src = source_of(name)
            if not src:
                skips.append((name, token, "源码定位不到（未在册或 path 解析不到）"))
                continue
            consts = consts_of(reader(src))
            if not consts:
                skips.append((name, token, "源码无字面量数据路径常量（__file__ 相对等形态不判）"))
                continue
            if os.path.realpath(os.path.expanduser(token)) not in consts:
                reds.append((name, token, sorted(os.path.basename(c) for c in consts)))
    return reds, skips


# ─────────────────────────────────────────────────────────────────────────────
# Q5（v1.4.0）：守卫域在盘现役件 → §四注册表在册 差集
#   方向与 guard_doc_consistency 件③ 相反：件③ 查「注册表说有·磁盘没有」（幽灵），
#   Q5 查「磁盘有·注册表没行」（漏登）。两半合起来才叫对账——⛔只有一半就是
#   §3.5「假绿·判据缺一半」：本域 90 件从未入册而三道网全程绿灯，实案见 docstring。
#   · ⛔不另开豁免表：存量债由基线台账承载（唯一住所），再建一张 EXEMPT = 第四本账。
#   · ⛔不吃散文：在册集只取 §四 段内表行的前两格 + 先删 `~~退役~~`（同 load_registry
#     2026-09-18「辖区在前行全部漏出监管集」案定的口径）。
#   · 首跑（无基线）⇒ 建线不判红：⛔把「历史上一直没登记」报成「本轮新增」= 假红。
# ─────────────────────────────────────────────────────────────────────────────
GUARD_DOMAIN = os.path.join(SC, "守卫")
Q5_BASELINE = os.path.join(SC, "logs", "guard_registry_q5_baseline.json")
# 备份/夹具/一次性产物不是现役守卫 ⇒ 无注册义务（⛔不排除=拿历史快照要债·恒红=无信号）
Q5_BACKUP_PAT = re.compile(r"(\.bak|-bak[-.]|\.backup|\.orig|~$|\.tmp\.|逆向脱敏前|域修正前)")
Q5_FIXTURE_PAT = re.compile(r"^(test_|conftest_)")
Q5_PRUNE_DIR = re.compile(r"^(_|__pycache__|\.venv|node_modules|tests?$|fixtures?$)")


def registry_section(text):
    """取「## 四」到「## 五」之间的注册表原文。⛔全表扫＝把 §八 家族总览/变更历史散文当在册。"""
    m = re.search(r"##\s*四[、\s].*?(?=\n##\s*五)", text, re.S)
    return m.group(0) if m else ""


def q5_domain_files(root=GUARD_DOMAIN, prune=None, sem=GUARD_PAT):
    """守卫域现役守卫件 → {basename}。
    剪枝：TEMP_PAT 一次性产物 / Q5_BACKUP_PAT 备份快照 / Q5_FIXTURE_PAT pytest 夹具 /
    Q5_PRUNE_DIR 目录；且必须命中 GUARD_PAT（守卫·检测族），非守卫族助手件⛔不判漏登。
    ⛔目录不存在不静默返回空集（os.walk 对空目录不报错，静默=「0 未在册」假绿的入口）⇒ 抛 OSError。
    `prune`/`sem` 是**夹具注入口**（同 ledger_slot_audit 的 source_of/consts_of 先例），
    生产判据不分叉；变异检验时传 prune=() 看剪枝腿是否有牙。
    """
    prune = (TEMP_PAT, Q5_BACKUP_PAT, Q5_FIXTURE_PAT) if prune is None else prune
    if not os.path.isdir(root):
        raise OSError("守卫域目录不存在：%s" % root)
    out = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not Q5_PRUNE_DIR.search(d)]
        for f in filenames:
            if not f.endswith((".py", ".sh")):
                continue
            if any(rx.search(f) for rx in prune):
                continue
            if sem is not None and not sem.search(f):
                continue
            out.add(f)
    return out


def q5_registry_stems(text):
    """§四 在册 stem 集。行内**前两格**都取（脚本在前/辖区在前两种行形）·先删退役删除线。"""
    out = set()
    for ln in registry_section(text).splitlines():
        if not ln.startswith("|"):
            continue
        ln = re.sub(r"~~[^~]*~~", "", ln)
        parts = re.split(r"(?<!\\)\|", ln)
        for cell in parts[1:3]:
            for m in ROW_NAME_RE.finditer(cell):   # 本文件在册名正则（⛔引 guard_doc 的 SCRIPT_RE=跨件名）
                out.add(os.path.splitext(m.group(1))[0])
    return out


def q5_unregistered(disk, stems):
    """在盘未入册 = {件名：去扩展后 stem ∉ 在册集}。
    ⛔比 stem 不比全名：注册表常写 `xxx.py v1.2`，两侧不同形永远对不上（同「写侧认截断／读侧认全长」族）。"""
    return sorted(f for f in disk if os.path.splitext(f)[0] not in stems)


def q5_diff(unregistered, baseline):
    """→ (stock, new_debt, cleared)。纯函数·不写盘（判据与副作用分离⇒夹具可直接复跑）。"""
    b, u = set(baseline or []), set(unregistered)
    return sorted(u & b), sorted(u - b), sorted(b - u)


def q5_next_baseline(unregistered, baseline):
    """台账收敛规则＝只降不升：next = 未在册 ∩ 基线。
    ⛔把本轮新债写回基线（=吸纳）＝仪器自愈成绿：今天的红到明天变"存量"不再判。
    新债只有两条合法出口：补 §四 行（从 disk 侧消失）/ 确非现役守卫（从剪枝规则消失）；
    第三条"人工确认承担"须你明确拍板后由人改基线，本腿⛔不自愈。"""
    return sorted(set(unregistered) & set(baseline or []))


def q5_load_baseline(path=Q5_BASELINE):
    """→ (items|None, err)。None=尚无基线（首跑建线）。
    ⛔把「读不到」当「空集」：空集 ⇒ 全部未在册件被判「新债」= 假红（本案 Q2 28 条同族）。"""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return sorted(d.get("items") or []), None
    except FileNotFoundError:
        return None, None
    except OSError as e:
        return None, "台账不可读：%s（%s）" % (path, e)
    except ValueError as e:
        return None, "台账 JSON 损坏：%s（%s）" % (path, e)


def q5_write_baseline(items, path=Q5_BASELINE, when=None):
    """write-if-content-changed（同 make_manifest 口径·⛔每轮刷 mtime 造假变更）。→ True=真落盘。"""
    new = sorted(items)
    old, _ = q5_load_baseline(path)
    if old == new:
        return False
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"tool": "guard_registry_audit.py %s · Q5" % __version__,
                   "generated": when or time.strftime("%Y-%m-%d %H:%M"),
                   "count": len(new), "items": new}, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return True


def q5_leg(reg_text, strict=None):
    """Q5 报表腿（v1.4.1 抽函数）：守卫域在盘现役件 → §四在册 差集。→ rc（0=无新债 / 1=有新债）。

    为什么单独成口：`--only-q5` 给消费者（script_family_check L2 在册腿）编排用——
    新信号没有排期消费者 = 孤儿模式（同 shell_cjk_guard 案：有判据有退出码，却没人跑）。
    ⛔消费者不得复制判据自己算（双本账）；只跑本口读 rc + 汇总行。
    """
    if strict is None:
        strict = "--strict" in sys.argv
    rc = 0
    print("\n【Q5 守卫域在盘现役件 → §四注册表在册 差集】")
    try:
        disk5 = q5_domain_files()
    except OSError as e:
        disk5 = None
        print("  ⛔%s ⇒ Q5 不判，读数⛔不当「0 未在册」用（Fail-Loud）" % e)
    if disk5 is not None:
        if not reg_text:
            print("  ⛔§四注册表不可读 ⇒ Q5 不判（拿空在册集算差集＝全员判红·Q2 28 条假红同族）")
        else:
            stems5 = q5_registry_stems(reg_text)
            unreg5 = q5_unregistered(disk5, stems5)
            base5, err5 = q5_load_baseline()
            hit5 = len(disk5) - len(unreg5)
            if err5:
                print("  ⛔%s ⇒ Q5 不判存量/新债差集（⛔降级成「全当新债」吓人）" % err5)
            elif base5 is None:
                q5_write_baseline(unreg5)
                print("  ⚠️ 首次建线：在盘 %d · 在册命中 %d · 未在册 %d 件已全部记入基线" % (len(disk5), hit5, len(unreg5)))
                print("     基线=%s" % Q5_BASELINE)
                print("     ⇒ 此后「基线之外新出现的未在册件」当场判红；存量按编号序逐步收敛（台账只降不升）")
            else:
                stock5, debt5, cleared5 = q5_diff(unreg5, base5)
                wrote = q5_write_baseline(q5_next_baseline(unreg5, base5))
                print("  在盘 %d · 在册命中 %d · 未在册 %d（存量 %d + 🔴新债 %d）· 基线剪枝 %d · 台账%s"
                      % (len(disk5), hit5, len(unreg5), len(stock5), len(debt5), len(cleared5),
                         "已更新" if wrote else "内容未变"))
                for n in debt5:
                    print("  🔴 基线外新债：%s ⇒ ①补 §四注册表行（正解）"
                          "②确非现役守卫则按 q5_* 剪枝规则改名/移走 ③人工承担须你拍板后由人写基线"
                          "（本腿⛔不自愈：新债当场收编＝今天的红变明天的存量）" % n)
                if debt5:
                    rc = 1
                elif stock5:
                    print("  ⚠️ 存量 %d 件只显形不判红（一上线就全红＝把仪器泡成噪声·Goodhart）·明细见 %s"
                          % (len(stock5), Q5_BASELINE))
                    if strict:
                        print("  🔴 --strict：存量一并判红（存量清零后本旗可常挂）")
                        rc = 1
    return rc


def read_registry():
    try:
        return open(REGISTRY, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def main():
    print("🗂 守卫登记五问审计 %s" % __version__)
    print("起因：皮叔令「没登记的就去登记」+「标在哪最显眼·AI 能读到」")
    print("=" * 78)
    q5_rc = 0   # Q5 新债（或 --strict 下的存量）⇒ 收口 rc=1
    disk = collect()
    man, gen, entries = manifest_names()
    print("\n【Q1/Q2 基数】")
    print("  磁盘脚本（递归 两目录去重）: %d" % len(disk))
    print("  manifest 在册              : %d  条目 %d（generated=%s）" % (len(man), len(entries), gen))
    un = sorted(set(disk) - set(man))
    dang = dangling_entries(entries)
    print("  Q1 未入册: %d    Q2 dangling（登记了·记录路径解析不到实体）: %d" % (len(un), len(dang)))

    # ── 分类（⛔ 不把"未入册"直接判成"漏登"·⛔ 也不把"守卫族"直接判成"我的守卫"）──
    # ⚠️ 2026-10-01 实测踩坑修正：第一版只按 GUARD_PAT 分档 ⇒ 41 条"待登记守卫"里
    #   绝大多数**根本不是本体的守卫**——`test_*.py`/`checks.py`(Kami 第三方 SDK)、
    #   `deepseek-harness/scripts/*`(别端资产)、`知识联邦引擎/scripts/*`(引擎子脚本)。
    #   ⛔ 把"文件名像守卫"当"本体漏登的守卫"＝又一次载体/作用域双重错位。
    # ⇒ 收紧为：路径必须落在**本体治理范围**内（顶层 + 脚本中心 + 少数已登记过的子目录）
    #   才算"本体的守卫"；第三方/别端/引擎子脚本一律不判漏登。
    OWNED_PREFIX = (
        DEV + "/", SC + "/",
    )
    OWNED_SUBPAT = re.compile(
        r"/(changelog-guard|数字分身|成长箱|技能配置)/.*/(check|verify|guard|scan)_")

    def owned(path):
        if path.startswith(OWNED_PREFIX):
            # 顶层与脚本中心/ 一律 owned；子目录只在已知本体域内才 owned
            if path in (os.path.join(DEV, os.path.basename(path)),
                        os.path.join(SC, os.path.basename(path))):
                return True
            if re.match(r"^%s/[^/]+$" % re.escape(DEV), path) or \
               re.match(r"^%s/[^/]+$" % re.escape(SC), path):
                return True
            return bool(OWNED_SUBPAT.search(path))
        return False

    now = time.time()
    tmp, grd, fresh, oth, notmine = [], [], [], [], []
    for n in un:
        paths = disk[n]
        newest = max(os.path.getmtime(p) for p in paths)
        mine = [p for p in paths if owned(p)]
        if TEMP_PAT.match(n):
            tmp.append(n)
        elif not mine:
            notmine.append(n)       # ⛔ 第三方/别端/引擎子脚本·不是本体漏登
        elif (now - newest) < SETTLE_MINUTES * 60:
            fresh.append(n)          # 成熟期闸门内·按 registrar 契约豁免
        elif GUARD_PAT.search(n):
            grd.append(n)
        else:
            oth.append(n)

    print("\n【Q1 分类·照抄 registrar 契约口径】")
    print("  · 一次性产物（_cards_*/_gen_round*/__init__）: %d  ⛔不算漏登" % len(tmp))
    print("  · 成熟期内（mtime < %dmin·registrar 契约④豁免）: %d  ⛔不算漏登"
          % (SETTLE_MINUTES, len(fresh)))
    if fresh:
        print("      " + ", ".join(fresh[:5]))
    print("  · 第三方/别端/引擎子脚本 ⛔不是本体守卫: %d  （Kami SDK/deepseek-harness/知识联邦引擎 等）"
          % len(notmine))
    print("  · 守卫/检测族 ← 真·待登记: %d" % len(grd))
    for n in grd:
        print("      · %s  ← %s" % (n, os.path.relpath(disk[n][0], os.path.expanduser("~/"))))
    print("  · 其他（需人工判定是否该入册）: %d" % len(oth))

    print("\n【Q2 dangling（在册条目·记录路径解析不到实体）】")
    if dang:
        for n, p in dang:
            print("  · %s  ← 登记路径 %s" % (n, p))
        print("  ⚠️ dangling 非零 ⇒ 逐条核对：文件真被删/改名 ⇒ manifest_registrar.py --retire 显式撤销"
              "；文件还在只是 path 写错 ⇒ 改 path 不撤条目（⛔看到本行就整批 --apply 退役＝拿假红删对的数据）")
    else:
        print("  （无·在册 %d 条记录路径逐条 isfile 命中）" % len(entries))

    # ── Q4（v1.3.0）：行内台账路径声明 ≡ 源码常量 ──
    print("\n【Q4 §四 行内「台账路径＝」声明对账】")
    try:
        reg_text = open(REGISTRY, encoding="utf-8", errors="replace").read()
    except OSError as e:
        reg_text = ""
        print("  ⛔注册表读不到（%s）⇒ Q4 不判，读数不当「0 红」用（Fail-Loud）" % e)
    if reg_text:
        rows = registry_rows(reg_text)
        slotted = [(n, r) for n, r in rows if LEDGER_SLOT_RE.search(r)]
        reds4, skips4 = ledger_slot_audit(slotted)
        print("  §四 成员行 %d · 带台账槽 %d · 🔴不符 %d · ⚪判不了 %d"
              % (len(rows), len(slotted), len(reds4), len(skips4)))
        for n, tok, consts in reds4:
            print("  🔴 %s  行内=%s  源码常量=%s" % (n, tok, consts))
        for n, tok, why in skips4:
            print("  ⚪ %s  行内=%s  ← %s" % (n, tok, why))
        if reds4:
            print("  ⚠️ 修法二选一：①文档行按代码常量改准（代码是真源）②代码确要搬家则同步改行并复跑本腿。"
                  "\n     ⛔不退役条目、⛔不删台账——本案是「复检入口写错」，不是「件不存在」")
        elif slotted:
            print("  ✅ 带槽行全部与源码常量一致")
        if not slotted:
            print("  ⚠️ 带槽行 0 ⇒ 本腿当前无体检对象（约定新立·按 §四 头注逐步铺槽·⛔不为此灌假槽）")

    # ── Q5（v1.4.0）：守卫域在盘 → §四在册 差集（判据与报表在 q5_leg·--only-q5 复用同口）──
    q5_rc = q5_leg(reg_text)

    # ── Q3 ──
    print("\n【Q3 新建脚本登记状态】成熟期闸门 = %d 分钟" % SETTLE_MINUTES)
    newfiles = []
    for n, paths in disk.items():
        newest = max(os.path.getmtime(p) for p in paths)
        if (now - newest) < SETTLE_MINUTES * 60:
            newfiles.append((n, n in man))
    if not newfiles:
        print("  （近 %d 分钟无新建脚本）" % SETTLE_MINUTES)
    for n, ok in newfiles:
        print("  %s %s  ← 成熟期内·豁免登记" % ("✅已入册" if ok else "⏳成熟期内", n))

    print("\n【落点评估·AI 可达性实测】")
    for label, path, note in [
        ("memories/MEMORY.md（唯一常驻·2184/2200字）",
         os.path.expanduser("~/.hermes/memories/MEMORY.md"), "⛔只剩 16 字符·塞不进路径"),
        ("SOUL.md（唯一常驻·5767 字）",
         os.path.expanduser("~/.hermes/SOUL.md"), "⛔人格规则·不放清单"),
        ("开发工具/README.md（29 行）",
         os.path.join(DEV, "README.md"), "🟡 AI ls 目录时可见·需主动 ls"),
        ("守卫编写规范 §四注册表（L555-695）",
         REGISTRY, "🟡 判据真源·但深埋 869 行大文件"),
        ("scripts_manifest.json（3291 行）",
         MANIFEST, "⚪ 机器真源·AI 默认不读"),
    ]:
        ok = "✅在" if os.path.isfile(path) else "⛔无"
        size = os.path.getsize(path) if os.path.isfile(path) else 0
        print("  %-46s %s %6d B  %s" % (label, ok, size, note))

    print("\n【本脚本⛔不做的事】")
    print("  · ⛔不自动登记——登记执行器是 manifest_registrar.py（--apply），⛔不抢它的活")
    print("  · ⛔不维护第四份清单——那是制造新的双本账")
    print("  · ⛔不改 MEMORY/SOUL——那是常驻人格层，须单独决定")
    # ── v1.1.0 新增：manifest 不可读 ⇒ Fail-Loud（⛔不装「在册 0 条」）──
    # 病灶：manifest_names() 找不到时返回 ({}, None) ⇒ 全套三问照常跑完，
    #   输出「在册 0/dangling 0」看着像「全部已登记」= 静默失效最危险形态。
    if not os.path.isfile(MANIFEST):
        print("\n❌ manifest 不可读：%s" % MANIFEST, file=sys.stderr)
        print("   ⇒ 三问读数全部不可信（⛔不当成『在册 0 条』）", file=sys.stderr)
        print("   修：跑 python3 manifest_locator.py 看候选解析结果", file=sys.stderr)
        return 2
    return q5_rc


def selftest():
    """Q2 判据双向夹具（《守卫编写规范》§3.9·正例必绿 + 负例必红 + 变异必红 + 对偶）。
    ⛔不落任何真实文件到治理树——临时件只进 ~/.cache，跑完删除。
    """
    import shutil
    import tempfile
    results = []

    def leg(name, ok, note):
        results.append((name, ok, note))

    base = tempfile.mkdtemp(prefix="gra_fixture_", dir=os.path.join(HOME, ".cache"))
    try:
        # ── L1 正例·真盘：在册条目逐条解析 ⇒ dangling 必须为 0 ──
        _, _, real = manifest_names()
        d1 = dangling_entries(real)
        leg("L1 正例·真盘在册件必绿", d1 == [],
            "dangling=%d%s" % (len(d1), (" · " + str(d1[:2]) if d1 else "")))

        # ── L2 负例·登记了但文件真不在 ⇒ 必红 ──
        gone = [{"name": "ghost_guard.py",
                 "path": "[记忆共享中心]/脚本中心/ghost_guard_zzz.py"}]
        d2 = dangling_entries(gone)
        leg("L2 负例·真消失必红", len(d2) == 1 and d2[0][0] == "ghost_guard.py",
            "命中 %d 条" % len(d2))

        # ── L3 回归·本次病案：文件真实存在但在旧扫描面之外 ⇒ ⛔不判 dangling ──
        hit = os.path.join(base, "far_sub_guard.py")
        open(hit, "w").write("# fixture\n")
        rel = os.path.relpath(hit, HOME)                    # HOME 相对·.cache 下·旧扫描面必不含
        d3 = dangling_entries([{"name": "far_sub_guard.py", "path": rel}])
        leg("L3 回归·扫描面外真实件必绿", d3 == [], "命中 %d 条（应 0）" % len(d3))

        # ── L4 对偶·旧判据（basename − 两目录扫描面）对 L3 同一条必红 ──
        # 作用：证明 L3 不是空腿——旧形态确实会把在册好件报成"已消失"，
        #       去掉这条对偶，L3 换成恒假判据也一样"绿"，夹具就白写。
        old_face = set()
        for f in glob.glob(os.path.join(DEV, "**", "*"), recursive=True):
            if os.path.isfile(f) and f.endswith((".py", ".sh")):
                old_face.add(os.path.basename(f))
        old_hit = sorted({"far_sub_guard.py"} - old_face)
        leg("L4 对偶·旧判据对同一条必红", old_hit == ["far_sub_guard.py"],
            "旧差集 %r" % (old_hit,))

        # ── L5 变异检验·放松侧：把存在性判定改成恒真 ⇒ 负例腿 L2 必须转红（证 L2 有牙）──
        mut_true = dangling_entries(gone, resolver=lambda p: "/dev/null")
        leg("L5 变异·恒真使负例消失（L2 因此转红＝变异被逮住）", mut_true == [],
            "恒真 resolver 下命中 %d 条（=0 才说明 L2 的红确实来自存在性判定）" % len(mut_true))

        # ── L6 变异检验·收紧侧：把存在性判定改成恒假 ⇒ 正例腿 L1 必须转红（证 L1 有牙）──
        mut_false = dangling_entries(real[:20], resolver=lambda p: None)
        leg("L6 变异·恒假使真盘转红（L1 因此转红＝变异被逮住）", len(mut_false) == 20,
            "恒假 resolver 下命中 %d/20 条（≠20 说明存在性判定没被真正调用）" % len(mut_false))

        # ── L7 未变异对照·同批在册件跑两次读数一致（幂等·无状态）──
        leg("L7 未变异对照·判据幂等", dangling_entries(real) == d1,
            "两次读数 %s" % ("一致" if dangling_entries(real) == d1 else "不一致"))

        # ═════ Q4 夹具（v1.3.0·行内台账路径声明 ≡ 源码字面量常量）═════
        def mkrow(name, path):
            return (name, "| %s | 夹具辖区 | Stop Hook | 采样台账路径＝`%s`，其余叙述 |" % (name, path))

        src_ok = os.path.join(base, "fixture_guard.py")
        open(src_ok, "w", encoding="utf-8").write(
            'from pathlib import Path\n'
            'STATE_DEFAULT = Path.home() / ".fixture" / "state" / "ledger.jsonl"\n')
        src_dyn = os.path.join(base, "fixture_dyn_guard.py")
        open(src_dyn, "w", encoding="utf-8").write(
            'from pathlib import Path\n'
            'STATE_DEFAULT = Path(__file__).parent / "state" / "ledger.jsonl"\n')
        src_moved = os.path.join(base, "fixture_moved_guard.py")
        open(src_moved, "w", encoding="utf-8").write(
            'from pathlib import Path\n'
            'STATE_DEFAULT = Path.home() / ".fixture" / "logs" / "fixture_guard.jsonl"\n')
        FIX = {"fixture_guard.py": src_ok, "fixture_dyn_guard.py": src_dyn,
               "fixture_moved_guard.py": src_moved}

        # ── L8 正例必绿：行内声明 ≡ 代码常量 ⇒ 0 红 0 ⚪ ──
        r8, s8 = ledger_slot_audit([mkrow("fixture_guard.py", "~/.fixture/state/ledger.jsonl")],
                                   source_of=FIX.get)
        leg("L8 Q4 正例·声明≡代码常量必绿", r8 == [] and s8 == [],
            "reds=%d skips=%d" % (len(r8), len(s8)))

        # ── L9 负例必红：同一份源码，行内转写成别的路径（＝本轮真实病案形态）──
        r9, _s9 = ledger_slot_audit([mkrow("fixture_guard.py", "~/.fixture/logs/fixture_guard.jsonl")],
                                    source_of=FIX.get)
        leg("L9 Q4 负例·转写路径与代码不符必红",
            len(r9) == 1 and r9[0][0] == "fixture_guard.py", "reds=%d" % len(r9))

        # ── L10 对偶腿：同一个「红过的路径字符串」在代码侧确实声明时必绿 ──
        # 作用：证明 L9 的红来自**文档↔代码比对**，不是来自「磁盘上有没有这个文件」——
        #       少了这条，把判据换成 `os.path.isfile(token)` 也一样「绿 L8 红 L9」，夹具白写。
        r10, _ = ledger_slot_audit([mkrow("fixture_moved_guard.py",
                                          "~/.fixture/logs/fixture_guard.jsonl")], source_of=FIX.get)
        leg("L10 Q4 对偶·同一路径代码侧存在时必绿（L9 红来自比对非存在性）", r10 == [],
            "reds=%d" % len(r10))

        # ── L11 回落律：源码非字面量常量（__file__ 相对）⇒ 记 ⚪ 不记 🔴 ──
        r11, s11 = ledger_slot_audit([mkrow("fixture_dyn_guard.py", "~/whatever/ledger.jsonl")],
                                     source_of=FIX.get)
        leg("L11 Q4 回落·判不了记 ⚪ 不当违规", r11 == [] and len(s11) == 1,
            "reds=%d skips=%d" % (len(r11), len(s11)))

        # ── L12 变异·放松侧：常量集恒含被测 token ⇒ L9 负例必须消失（证 L9 有牙）──
        tok = os.path.realpath(os.path.expanduser("~/.fixture/logs/x.jsonl"))
        r12, _ = ledger_slot_audit([mkrow("fixture_guard.py", "~/.fixture/logs/x.jsonl")],
                                   source_of=FIX.get, consts_of=lambda _s: {tok})
        leg("L12 Q4 变异·恒真匹配使负例消失", r12 == [], "reds=%d" % len(r12))

        # ── L13 变异·收紧侧：常量集恒为无关路径 ⇒ L8 正例必须转红（证比对真被调用）──
        r13, _ = ledger_slot_audit([mkrow("fixture_guard.py", "~/.fixture/state/ledger.jsonl")],
                                   source_of=FIX.get, consts_of=lambda _s: {"/bogus/other.jsonl"})
        leg("L13 Q4 变异·恒假匹配使正例转红", len(r13) == 1, "reds=%d" % len(r13))

        # ── L14 真盘回归腿：本轮两案（rules_size 虚报 / registry_precheck 陈旧）修复后必 0 红 ──
        reg_text = open(REGISTRY, encoding="utf-8", errors="replace").read()
        rows_live = [x for x in registry_rows(reg_text) if LEDGER_SLOT_RE.search(x[1])]
        r14, s14 = ledger_slot_audit(rows_live)
        leg("L14 Q4 真盘·带槽行≥2 且 0 红（两案回归锚）",
            r14 == [] and len(rows_live) >= 2,
            "带槽 %d · reds %d · skips %d%s"
            % (len(rows_live), len(r14), len(s14),
               " · " + str(r14[:2]) if r14 else ""))

        # ── L15 未变异对照·真盘判据幂等 ──
        leg("L15 Q4 未变异对照·真盘两次读数一致", ledger_slot_audit(rows_live) == (r14, s14),
            "幂等")

        # ═════ Q5 夹具（v1.4.0·守卫域在盘 → §四在册 差集）═════
        dom = os.path.join(base, "守卫域")
        os.makedirs(dom)
        for fn in ("probe_live_guard.py", "probe_bak_guard-bak-20260101.py",
                   "test_probe_guard.py", "_cards_probe_gen.py",
                   "probe_helper_rollback.py", "probe_sh_check.sh"):
            open(os.path.join(dom, fn), "w", encoding="utf-8").write("# fixture\n")
        d5 = q5_domain_files(dom)
        REG_TXT = ("## 四、守卫注册表\n| 守卫 | 辖区 |\n|---|---|\n"
                   "| probe_live_guard.py | 夹具 |\n"
                   "| 辖区在前行 | probe_other_guard.py v9.9 |\n"
                   "## 五、机器校验说明\n| probe_outside_guard.py | ⛔不该被算进在册 |\n")
        stems17 = q5_registry_stems(REG_TXT)

        # ── L16 剪枝+语义·只留现役守卫件（备份快照/pytest 夹具/一次性产物/助手件⛔不入差集）──
        leg("L16 Q5 剪枝+语义·只留现役守卫件", d5 == {"probe_live_guard.py", "probe_sh_check.sh"},
            "实得 %s" % sorted(d5))

        # ── L17 负例·在盘有件而 §四 无行 ⇒ 必入未在册差集 ──
        u17 = q5_unregistered(d5, stems17)
        leg("L17 Q5 负例·未入册必进差集", u17 == ["probe_sh_check.sh"], "差集 %r" % (u17,))

        # ── L18 对偶·补上 §四 行⇒差集空（L17 的红来自"不在册"，非"文件名形态/存在性"）──
        leg("L18 Q5 对偶·补行即归零", q5_unregistered(d5, stems17 | {"probe_sh_check"}) == [],
            "补行后 %r" % (q5_unregistered(d5, stems17 | {"probe_sh_check"}),))

        # ── L19 在册集切片·§五 及之后的表行⛔计入在册（防拿别表/散文当注册表=假绿）──
        leg("L19 Q5 §四切片·他表行不算在册",
            "probe_outside_guard" not in stems17 and "probe_other_guard" in stems17,
            "在册集 %s" % sorted(stems17))

        # ── L20 退役删除线~~x.py~~ ⇒ 不算在册（件仍在盘则仍判未入册·同 load_registry 口径）──
        s20 = "## 四、守卫注册表\n| ~~probe_live_guard.py~~ | 夹具（已退役） |\n## 五、x\n"
        leg("L20 Q5 退役删除线不算在册",
            q5_unregistered({"probe_live_guard.py"}, q5_registry_stems(s20)) == ["probe_live_guard.py"],
            "实得 %r" % (q5_unregistered({"probe_live_guard.py"}, q5_registry_stems(s20)),))

        # ── L21 分级三分支·基线内=存量／基线外=新债／基线内已消失=剪枝 ──
        st21, nd21, cl21 = q5_diff(["a_guard.py", "b_guard.py"], ["a_guard.py", "z_guard.py"])
        leg("L21 Q5 三分支·存量/新债/剪枝各归各",
            (st21, nd21, cl21) == (["a_guard.py"], ["b_guard.py"], ["z_guard.py"]),
            "stock=%s debt=%s cleared=%s" % (st21, nd21, cl21))

        # ── L22 台账 write-if-content-changed·同内容不重写（⛔每轮刷 mtime 造假变更）──
        tl = os.path.join(base, "q5_baseline.json")
        w22a = q5_write_baseline(["a_guard.py"], path=tl, when="2026-01-01 00:00")
        mt22 = os.path.getmtime(tl)
        w22b = q5_write_baseline(["a_guard.py"], path=tl)
        got22, err22 = q5_load_baseline(tl)
        leg("L22 Q5 台账幂等·同内容不重写且可读回",
            (w22a, w22b) == (True, False) and got22 == ["a_guard.py"] and not err22
            and os.path.getmtime(tl) == mt22,
            "w1=%s w2=%s got=%s err=%s" % (w22a, w22b, got22, err22))

        # ── L23 台账损坏 ⇒ 报错，⛔不当空集（空集⇒全部未在册件被判新债=假红·Q2 28 条同族）──
        bad_tl = os.path.join(base, "bad_q5.json")
        open(bad_tl, "w", encoding="utf-8").write("{ not json")
        got23, err23 = q5_load_baseline(bad_tl)
        leg("L23 Q5 台账损坏必报错不当空集", got23 is None and bool(err23), "err=%s" % err23)
        got23b, err23b = q5_load_baseline(os.path.join(base, "尚无此台账.json"))
        leg("L23b Q5 首跑无台账⇒(None, 无错)（上层据此建线不判红）",
            got23b is None and err23b is None, "got=%r err=%r" % (got23b, err23b))

        # ── L24 变异·摘剪枝牙 ⇒ 备份/夹具/一次性件涌入（证 L16 的窄来自剪枝本身）──
        m24 = q5_domain_files(dom, prune=())
        leg("L24 Q5 变异·prune 摘牙后备份/夹具件涌入",
            len(m24) > len(d5) and any(x.startswith(("test_", "_cards_")) or "-bak-" in x for x in m24),
            "摘牙后 %s" % sorted(m24))

        # ── L25 变异·摘语义牙 ⇒ 助手件也被要求登记（证 L16 的另一半来自 GUARD_PAT）──
        m25 = q5_domain_files(dom, sem=None)
        leg("L25 Q5 变异·sem 摘牙后助手件涌入",
            "probe_helper_rollback.py" in m25 and "probe_helper_rollback.py" not in d5,
            "摘牙后 %d 件" % len(m25))

        # ── L26 真盘·扫描面非空且在册命中非空（⛔空扫描面冒充「0 未在册」绿）──
        try:
            reg_live = open(REGISTRY, encoding="utf-8", errors="replace").read()
            d26 = q5_domain_files()
            u26 = q5_unregistered(d26, q5_registry_stems(reg_live))
            leg("L26 Q5 真盘·在盘>0 且在册命中>0",
                len(d26) > 0 and (len(d26) - len(u26)) > 0,
                "在盘 %d·未入册 %d" % (len(d26), len(u26)))
        except OSError as e:
            leg("L26 Q5 真盘·在盘>0 且在册命中>0", False, "⚠️ 真盘不可读：%s（⛔不判绿）" % e)

        # ── L27 未测≠通过·目录缺失必抛（⛔os.walk 静默返回空集=假绿入口）──
        try:
            q5_domain_files(os.path.join(base, "该域不存在"))
            leg("L27 Q5 目录缺失必抛（⛔静默空集）", False, "没抛＝空扫描面会被读成「0 未在册」")
        except OSError:
            leg("L27 Q5 目录缺失必抛（⛔静默空集）", True, "OSError 如期")
        # ── L28 台账只降不升：新债⛔不被当场收编（收编＝今天的红变明天的存量＝仪器自愈成绿）──
        nxt28 = q5_next_baseline(["a_guard.py", "new_debt_guard.py"],
                                 ["a_guard.py", "z_guard.py"])
        leg("L28 Q5 台账只降不升·新债不吸纳/消失项剪枝",
            nxt28 == ["a_guard.py"],
            "next=%s（new_debt⛔入线·z_guard已消失⇒剪）" % nxt28)

        # ── L29 落盘闭环：写→读回，台账真不含新债（⛔只在纯函数层断言，副作用未证）──
        tl29 = os.path.join(base, "q5_baseline_l29.json")
        q5_write_baseline(["a_guard.py", "z_guard.py"], path=tl29)
        q5_write_baseline(q5_next_baseline(["a_guard.py", "new_debt_guard.py"],
                                           ["a_guard.py", "z_guard.py"]), path=tl29)
        back29, _ = q5_load_baseline(tl29)
        leg("L29 Q5 台账落盘后读回＝交集（新债真没进去）",
            back29 == ["a_guard.py"], "读回=%s" % back29)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print("🧪 guard_registry_audit Q2+Q4+Q5 夹具")
    bad = 0
    for name, ok, note in results:
        print("  %s %s — %s" % ("✅" if ok else "❌", name, note))
        bad += 0 if ok else 1
    print("SELFTEST %s (%d/%d)" % ("PASS" if bad == 0 else "FAIL",
                                    len(results) - bad, len(results)))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--only-q5" in sys.argv:
        # 消费者专用窄口（script_family_check L2）：⛔不跑全量——Q1/Q2/Q3 各有自己的红，
        # 混进聚合器 L2 会让「在册差集」这一格被无关红污染，判据就无法定位。
        print("🗂 守卫登记五问审计 %s · 仅 Q5" % __version__)
        sys.exit(q5_leg(read_registry()))
    sys.exit(main())