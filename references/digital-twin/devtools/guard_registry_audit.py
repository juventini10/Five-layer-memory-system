#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_registry_audit.py v1.6.0 — 守卫登记七问审计（2026-10-01·皮叔令「没登记的就去登记」）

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

## 本脚本的职责（登记七问·每问都可机械判·计数口径 2026-11-13 归真：Q4 v1.3.0、Q5 v1.4.0、Q6 v1.5.0、Q7 v1.6.0 已入列，旧「三问／五问／六问」系自述漂移）
不是"再维护一份表"（那会变成第四台双本账），而是**回答七个治理问题**：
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

  Q6 §四／家族实例 行内「版本槽＝」声明有没有和脚本自己的 VERSION 对不上？（v1.5.0 新增·治「登记面落后实盘」）
  Q7 在册条目对应的文件有没有真正**进了 git HEAD**？（v1.6.0 新增·治「在册≠在库」）
     Q1–Q6 全在「盘 ↔ 登记」两轴之间对账，**没有一问查「登记 ↔ 版本库」**。2026-12-20 实证：
     `git_commit_safe.sh` 的无 pathspec 全量 `git reset -q` 把别窗刚 add 的条目当场 unstage，
     四件「已 add·已入 manifest·Q2 逐条 isfile 全绿」却从未进 HEAD（`git show HEAD:` rc=128）。
     本腿把这条轴补上：尺＝一次性 `git ls-tree -r --name-only HEAD`（实测 23060 路径／0.17s），
     仓外与被 ignore 记 ⚪，存量走显式 `--update-q7-baseline` 认账（⛔检查器不自写）。
     病案（2026-12-20·内部记录）：根治批把 antibody_gate.py 升 v1.8.4、growth_box_check.sh 升 v2.3，
     两份治理文档各写着不同的旧值（家族实例 v1.8.0／守卫规范「活版本 v1.7」），靠你提问才显形。
     只认显式槽 `版本槽=`name.ext=vX.Y.Z``（⛔扫散文提版本＝把「v2.2 假绿案」「自 v2.3 起收窄」这类历史引用读成现值·Q4 同族假红）；
     落后/超前两向都判红，判不了记 ⚪，槽写了却解析不了记 🔴（声明了要检却静默不检＝仪器泡成摆设）。
     窄口 `--only-q6` 给消费者（script_family_check L2）编排用。

## ⛔ 纪律
· 只读**被审对象**·⛔不改任何被审文件·⛔不自动登记（登记由 manifest_registrar.py 执行器负责·⛔不抢它的活）
· Q7 唯一写入＝基线台账 `脚本中心/logs/guard_registry_q7_baseline.json`（同上纪律·只降不升）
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
import subprocess
import sys
import time

__version__ = "v1.8.0"   # v1.8.0（2026-12-21 09:1x·Qoder Desktop·你「✓2」批＝01-规范 §二·六十八 6e 同轮）：Q6 新增**落点分区**——按所在段名把 `变更记录`／`变更日志`／`沿革`／`补录` 段的版本槽归 ⚪历史（计数显形＋明细上报表，⛔不入现值对账、⛔不判红、⛔不回改历史行），非历史段（含 frontmatter summary 头）照判。病形＝判据6 立法轮把槽铺进 append-only 历史行，件下次升版即造出「无合法清洗路径的永红」（改历史＝抹历史，让尺装瞎＝闸变哑）。夹具 L52 双向钉：历史段旧值＋坏形必 ⚪ 且 hist 计数显形／成员行旧值照判红／frontmatter 槽照判（防分区扩过头把判据掏空＝哑闸）。 # v1.7.0(2026-12-20 19:4x·Qoder Desktop·你回「✓」把「登记行凡声明现值必铺版本槽」升格为 01-规范 §二·六十八 判据6)：Q6 两条残口按判据6 一并闭——① **`--q6-json` 结构面**（§二·六十一「跨件传数必须走 --json」同律：消费者 `script_family_check.py` 原先 grep 中文汇总行＋`^  🔴 (\S+)` 取件名，坏槽行首字段是「坏槽（…）」不是件名，明细打成同一面名重复且丢行号＝LRN 残留②；现两路同读 `q6_collect()`，⛔报表腿/JSON 面各算一份＝第二本账）；② **夹具 L48~L51 补判据6 的牙**（⚪约定例句占位双向：正例 `件名=vX.Y.Z` 必入例句计数不判红／负例真件形态 `probe.py=v9.9.9` 与半形 `vX.Y` ⛔被元语法吞掉／真盘反噬实证＝规范 §约定 段 L7+L1606 的例句若吞掉判红逻辑被删，该两行自己变坏槽／JSON 与汇总计数同源自证）。Q7 的 `--only-q7` 语义零改动。
# v1.6.0(2026-12-20·Qoder Desktop·皮叔令「全程授权给你·按符合愿景最优解根治」)：新增 **Q7「在册条目 ⇒ git HEAD 有体」**——Q1–Q6 只在「盘↔登记」两轴对账，「登记↔版本库」这条轴整条无人查；病灶＝`git_commit_safe.sh` 无 pathspec 全量 reset 静默 unstage 别窗暂存，实证四件已入 manifest 却从未进 HEAD，本腿首跑再逮一件存量（`脚本中心/守卫/scratch_reclaim.py`·12-09 落笔至今 11 天不在库）。尺＝单次 `git ls-tree -r HEAD`（23060 路径／0.17s，⛔逐条 cat-file 524 进程会把提交链拖成 C-087 同型超时）；仓外／被 ignore 记 ⚪（Q2 28 条假红同族防线）；`ls-tree` 取不到⇒rc=1 且明说读数不可信（⛔空集报绿）；存量认账只走显式 `--update-q7-baseline`＋复用 Q5「只降不升」台账语义（`q5_write_baseline` 加 `tag` 形参共用同口，⛔另抄一份写入器=第二本账）；`--only-q7` 窄口供编排；夹具 L41~L45（正例／负例／病案原形变异／对偶-仓外与ignore／尺失效）＋L46 真盘。  # v1.5.0(2026-12-20·Qoder Desktop·皮叔令「那你都这样说了，那就做」)：新增 Q6「登记行版本槽 ≡ 件自述版本」——内部记录 病案（同一件脚本在两册登记面里写着两个不同的旧版本号，靠提问才显形）升为可复检机械判据；槽式（⛔扫散文提版本=假红·Q4 同纪律）＋两向判红＋--only-q6 窄口＋夹具 L30~L39
# v1.4.1(2026-11-13·Qoder Desktop·自逮)：Q5 台账改「只降不升」——原实现把本轮新债当场写回基线，下轮它变「存量」不再红＝仪器自愈成绿（与自己写的「⛔不手改基线把它塞进去」直接矛盾）；同时抽 q5_leg() 窄口供 --only-q5 消费者编排，夹具 L28/L29（纯函数交集 + 落盘读回实证）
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


def q5_write_baseline(items, path=Q5_BASELINE, when=None, tag="Q5"):
    """write-if-content-changed（同 make_manifest 口径·⛔每轮刷 mtime 造假变更）。→ True=真落盘。
    `tag` 由 Q7 复用同口时指名（⛔为每条腿另抄一份台账写入器＝第二本账）。"""
    new = sorted(items)
    old, _ = q5_load_baseline(path)
    if old == new:
        return False
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"tool": "guard_registry_audit.py %s · %s" % (__version__, tag),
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


# ─────────────────────────────────────────────────────────────────────────────
# Q6（v1.5.0）：登记行「版本槽」声明 ≡ 件自述版本
#   病案（2026-12-20 本会话 · 内部记录）：R-20261220-04 根治批把 antibody_gate.py
#   升到 v1.8.4、growth_box_check.sh 升到 v2.3，两份登记文档却各写着自己的旧值
#   （家族实例 §二 写 v1.8.0／v2.1，守卫规范 §四 写「活版本…v1.7」）——**同一件脚本在两册里
#   两个不同的旧号**，靠你提问「是不是要记录到脚本哲学文件」才显形。三道既有网全看不见：
#     · design_family_guard = 文档家族结构/版本头对账，不比脚本版本
#     · sync_guard = 注册表条目 ↔ 盘，不比行内声明的版本号
#     · guard_doc_consistency 件③ = 在册名 ↔ 在盘名，不比版本号
#   ⇒ 结构性缺口（不是某次忘了）：登记面**从来没有一把"声明版本 vs 实物版本"的尺**。
#   ⛔不扫全表散文提版本：行内「v1.7 系旧案」「自 v2.3 起收窄」「v2.2 假绿案」全是历史引用，
#     全扫必造假红——同 Q4 那条纪律（本案自己刚被 28 条假红咬过）。只认显式槽
#     `版本槽=`name.ext=vX.Y.Z``。槽是新立的，⛔不为凑覆盖率灌假槽。
#   · 两个方向都判红：档案**落后**＝每次读档都被旧号误导（本病案）；档案**超前**＝行里声明
#     了一个件里不存在的版本＝虚报（更危险，因为它会让下轮把"没做的"当"做过的"）。
#   · 判不了 ⇒ ⚪（实体定位不到／件无自述版本），⛔把判不了当违规（回落律·同 Q4）。
#   · 槽形不合法 ⇒ 🔴：作者已声明"要被我检"，只是声明写坏了——它只影响主动入槽的行，
#     不碰散文，故零假红面；而"写坏了就静默不检"是把仪器泡成摆设。
# ─────────────────────────────────────────────────────────────────────────────
Q6_FAMILY = os.path.join(os.path.dirname(REGISTRY), "02-脚本家族实例", "守卫家族实例.md")
Q6_SURFACES = (REGISTRY, Q6_FAMILY)
VER_SLOT_RE = re.compile(r"版本槽=`([^`\n]+)`")
SLOT_PAIR_RE = re.compile(r"^([\w.\-]+\.(?:py|sh))=v?([0-9][0-9A-Za-z._\-]*)$")
# 件自述版本三形（优先序＝代码真源在前，注释兜底在后）：
#   ① `__version__ = "v1.4.1"`（Python 模块级·本件自己就是这形）
#   ② `VERSION = "1.8.4"` / `VERSION="1.3.0"`（py/sh 通用·antibody_gate.py/growth_chain.sh）
#   ③ `# Version: 2.3（…）`（纯注释头·growth_box_check.sh 只有这形）
SELF_VER_PATS = (
    re.compile(r"""(?m)^\s*__version__\s*=\s*['"]v?([0-9][0-9A-Za-z._\-]*)"""),
    re.compile(r"""(?m)^\s*VERSION\s*=\s*['"]?v?([0-9][0-9A-Za-z._\-]*)"""),
    re.compile(r"""(?m)^\s*#+\s*Version:\s*v?([0-9][0-9A-Za-z._\-]*)"""),
)
# 同名双实体（如 脚本中心/ 根下那份带 build-chain 注记的副本）⇒ ⛔让 manifest 之外再猜一个
Q6_SEARCH_DIRS = (os.path.join(SC, "守卫"),
                  os.path.join(os.path.expanduser("[记忆共享中心]"), "技能配置"),
                  SC)
Q6_SKIP_DIR = re.compile(r"^(_|\.|__pycache__|node_modules|logs?$|cache$|tmp$|dist$|build$)")


SLOT_META_RE = re.compile(r"^v?X\.Y\.Z$", re.I)   # 约定例句的元语法占位（不是对任何真件的声明）

# 6e 落点分区（2026-12-20 你「✓2」批·看板 #17 出口②）：append-only 历史账段的槽不是可刷新现值声明。
# ⛔把该清单当「放宽」开关——它只挪类别，判定强度对非历史段一字不减（夹具 L52 双向钉住）。
Q6_HIST_SECTIONS = ("变更记录", "变更日志", "沿革", "补录")
Q6_HEAD_RE = re.compile(r"^\s*#{1,6}\s+(.*)$")
Q6_FENCE_RE = re.compile(r"^\s*```")


def version_slots(text, surface, examples=None, history=None):
    """登记面文本 → (合法槽 [(surface, 件名, 声明版本, 行号)], 坏槽 [(surface, 原文, 行号)])。

    `examples`（可选·调用方传列表）收「约定例句占位槽」计数。
    病形（2026-12-20 19:15 实证）：规范 §约定 段写模板行 ``版本槽=`件名=vX.Y.Z`` 说明格式本身，
    检测器把它当**现值声明**读 ⇒ 判「坏槽」rc=1 ⇒ 文档里解释规则的例句把自己写的提交拦掉
    （=自指假红·同「尺把尺自身的示例当病灶」族）。修法＝占位形态（版本部分恰为 `X.Y.Z`）
    单列 ⚪ 不判，⛔直接从判定里静默消失（例句计数上报表，覆盖率缺口仍要看得见）。

    `history`（可选·调用方传列表）收「历史账段槽」（01-规范 §二·六十八 6e）：`变更记录`／`变更日志`／
    `沿革`／`补录` 段里的槽是**冻在只增不改账里的旧现值声明**，⛔当今天的现值判红（红洗不掉：改历史行＝抹历史），
    也⛔静默丢弃——按段名分区归 ⚪，计数＋行号＋段名一律上报。段名识别走标题栈，代码块内的 `#` 不算标题。
    优先序＝**6c 例句先于 6e 历史**：`X.Y.Z` 占位在任何段都算例句（它从没声明过任何件的现值），⛔让分区把元语法通道吞掉。
    """
    good, bad = [], []
    sec, fence = "", False
    for i, ln in enumerate(text.splitlines(), 1):
        if Q6_FENCE_RE.match(ln):
            fence = not fence
        elif not fence:
            hm = Q6_HEAD_RE.match(ln)
            if hm:
                sec = hm.group(1).strip()
        in_hist = any(k in sec for k in Q6_HIST_SECTIONS)
        for tok in VER_SLOT_RE.findall(ln):
            t = tok.strip()
            mt = SLOT_PAIR_RE.match(t)
            ver = mt.group(2) if mt else (t.split("=", 1)[-1] if "=" in t else t)
            if SLOT_META_RE.match(ver or ""):
                if examples is not None:                      # 6c 优先：例句不是现值声明，与段名无关
                    examples.append((surface, t, i))
                continue
            if in_hist:
                if history is not None:
                    history.append((surface, t, i, sec))
                continue
            m = SLOT_PAIR_RE.match(t)
            if not m:
                if SLOT_META_RE.match(t.split("=", 1)[-1] if "=" in t else t):
                    if examples is not None:
                        examples.append((surface, t, i))
                    continue
                bad.append((surface, t, i))
                continue
            if SLOT_META_RE.match(m.group(2)):
                if examples is not None:
                    examples.append((surface, t, i))
                continue
            good.append((surface, m.group(1), m.group(2), i))
    return good, bad


def q6_locate(name):
    """登记名 → 实体路径（先 manifest 在册 path，再有限枚举 Q6_SEARCH_DIRS）。→ (path|None, why|None)"""
    p = _source_of_default(name)
    if p and os.path.isfile(p):
        return p, None
    hits = []
    for base in Q6_SEARCH_DIRS:
        if not os.path.isdir(base):
            continue
        found = []
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if not Q6_SKIP_DIR.match(d)]
            for f in files:
                if f == name:
                    full = os.path.join(root, f)
                    if not Q5_BACKUP_PAT.search(full):
                        found.append(full)
        if found:                      # 目录优先序定档：守卫域 > 技能配置 > 脚本中心根
            hits = found
            break
    if not hits:
        return None, "实体定位不到（manifest 未在册，枚举面亦无命中）"
    if len(hits) > 1:
        return None, "同名多实体无法唯一定位（候选 %d 个：%s）" % (
            len(hits), " ".join(sorted(os.path.relpath(h, HOME) for h in hits)[:3]))
    return hits[0], None


def q6_file_version(path, reader=None):
    """实体自述版本。三形皆无 ⇒ (None, 原因)——⛔没有自述版本就判红（那是件的写法，不是登记错）。"""
    reader = reader or (lambda p: open(p, encoding="utf-8", errors="replace").read())
    try:
        src = reader(path)
    except OSError as e:
        return None, "读不到实体（%s）" % e
    for pat in SELF_VER_PATS:
        m = pat.search(src)
        if m:
            return m.group(1), None
    return None, "件内无自述版本（__version__ / VERSION= / # Version: 三形皆无）"


def q6_compare(declared, actual):
    """→ (相等?, 方向)。方向 ∈ 落后/超前/不可序。⛔不用字符串比大小——"1.9" > "1.10" 会指错方向。"""
    d, a = declared.strip().lstrip("vV"), actual.strip().lstrip("vV")
    if d == a:
        return True, ""
    num = re.compile(r"^\d+(\.\d+)*$")
    if num.match(d) and num.match(a):
        pd = [int(x) for x in d.split(".")]
        pa = [int(x) for x in a.split(".")]
        n = max(len(pd), len(pa))
        pd += [0] * (n - len(pd))
        pa += [0] * (n - len(pa))
        if pd == pa:
            return True, ""          # 2.3 ≡ 2.3.0（尾零补位是同一版，不是超前）
        return False, ("落后" if pd < pa else "超前")
    return False, "不可序（非纯数字分段，只判不等）"


def version_slot_audit(slots, locate=q6_locate, ver_of=q6_file_version):
    """Q6 判据本体。slots=[(surface, name, declared, lineno)] → (reds, skips, oks)。

    `locate`/`ver_of` 是夹具注入口（同 Q2 resolver／Q4 source_of 先例），生产判据⛔不分叉。
    """
    reds, skips, oks = [], [], []
    for surf, name, declared, ln in slots:
        path, why = locate(name)
        if not path:
            skips.append((name, declared, os.path.basename(surf), ln, why))
            continue
        actual, why2 = ver_of(path)
        if not actual:
            skips.append((name, declared, os.path.basename(surf), ln, why2))
            continue
        same, direction = q6_compare(declared, actual)
        row = (name, declared, actual, os.path.basename(surf), ln, direction)
        (oks if same else reds).append(row)
    return reds, skips, oks


def read_registry():
    try:
        return open(REGISTRY, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


# ─────────────────────────────────────────────────────────────────────────────
# Q7（v1.6.0）：在册条目 ⇒ git HEAD 有体（治「在册≠在库」）
#   病案（2026-12-20 实证）：`git_commit_safe.sh` 每次调用跑**无 pathspec 的全量 `git reset -q`**，
#   把别的窗口刚 `git add` 尚未提交的条目当场 unstage。它不报错，只**静默吃掉提交意图**——
#   record_identity.py / record_dialect_drift_guard.py / 记录身份存量债务.md / 记录方言豁免.md
#   四件「已 add·已入 manifest·Q2 逐条 isfile 全绿」却从未进 HEAD（`git show HEAD:<路径>` rc=128）。
#   首跑即再逮一件同类：`脚本中心/守卫/scratch_reclaim.py`（2026-12-09 落笔·在 manifest·在 §四·
#   未被 ignore·不在 HEAD）＝这台仪器此前对整条轴**全盲**的实锤。
#   既有六问查的都是「盘 ↔ 登记」，没有一问查「登记 ↔ 版本库」——判据在位≠判据覆盖该轴
#   （与「在册不跑」同族：有判据没人跑，或有网格没人查那一轴）。
#   设计取舍：
#   · 尺＝一次性 `git ls-tree -r --name-only HEAD` 取路径集（实测 23060 路径／0.17s），
#     ⛔逐条 `git cat-file -e`（524 条＝524 进程·挂进提交链必成新的 C-087 超时瓶颈）。
#   · 只判解析后**落在档案仓内**的条目；仓外（`~/.qoder`、装机绝对路径）记 ⚪ 不判红——
#     ⛔把仓外当违规＝一上线几百条假红（Q2 28 条假红同族教训）。
#   · 命中「不在 HEAD」后再问一次 `git check-ignore`：被 ignore ⇒ ⚪「设计内不入库」，
#     ⛔把「有意不提交」报成病灶（记忆琥珀/被 ignore 的派生面即此类）。
#   · `ls-tree` 取不到（rc≠0／非 git 仓）⇒ 本腿 rc=1 并显式声明读数不可信，
#     ⛔拿空集报绿＝仪器自愈成绿（Q5 v1.4.1 同族病）。
#   · 存量入基线只走显式 `--update-q7-baseline`，且收敛规则复用 Q5 的「只降不升」
#     （⛔检查器自写本轮新债·⛔另起一套台账语义）。
# ─────────────────────────────────────────────────────────────────────────────
Q7_BASELINE = os.path.join(SC, "logs", "guard_registry_q7_baseline.json")
VAULT = os.path.expanduser("[记忆共享中心]")


def head_tree_default(repo=None):
    """→ HEAD 树内路径集（档案仓相对）；取不到返回 None（⛔不得当成空集）。"""
    try:
        p = subprocess.run(["git", "-C", repo or VAULT, "ls-tree", "-r", "--name-only", "HEAD"],
                           capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    return set(x for x in p.stdout.split("\n") if x) if p.returncode == 0 else None


def staged_paths_default(repo=None):
    """本次提交正要带上的路径（暂存集）。→ set；取不到返回 None。

    为什么必需：本腿挂在提交链（pre-commit）上时，HEAD 里**当然还没有**本次新增的件——
    不减暂存集就会把「正要提交的登记件」判成「在册≠在库」＝假红拦合法提交。
    减掉之后判据仍然咬得住今天的病：那四件是被全量 reset **当场 unstage** 的，
    既不在 HEAD 也不在暂存集 ⇒ 必红。
    """
    try:
        p = subprocess.run(["git", "-C", repo or VAULT, "diff", "--cached", "--name-only"],
                           capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    return set(x for x in p.stdout.split("\n") if x) if p.returncode == 0 else None


def q7_uncommitted(entries, head, staged=frozenset(), ignored_of=None, repo=VAULT,
                   resolver=resolve_entry_path):
    """Q7 判据本体 → (reds, pending, skips)。纯函数：`head`／`staged`／`ignored_of`／`resolver`
    均为夹具注入口，生产判据不分叉（同 Q2 `resolver` 先例）。

    reds    = [(name, relpath, recorded_path)]   在册·落仓内·HEAD 无体·**也不在暂存集**·未被 ignore
    pending = [(name, relpath)]                  已暂存待提交（本次提交即消解·⚪不判红）
    skips   = [(name, relpath_or_path, why)]     仓外／盘上无体（归 Q2）／被 ignore（设计内）
    """
    reds, pending, skips = [], [], []
    prefix = repo.rstrip("/") + "/"
    for e in entries:
        if not isinstance(e, dict):
            continue
        name = str(e.get("name") or "?")
        p = str(e.get("path") or e.get("name") or "")
        if not p:
            continue
        got = resolver(p)
        if got is None:
            skips.append((name, p, "盘上解析不到（该轴归 Q2 dangling）"))
            continue
        ap = os.path.abspath(got)
        if not ap.startswith(prefix):
            skips.append((name, ap, "档案仓外·非本仓管辖"))
            continue
        rel = ap[len(prefix):]
        if rel in head:
            continue
        if rel in staged:
            pending.append((name, rel))
            continue
        if ignored_of and ignored_of(rel):
            skips.append((name, rel, "被 .gitignore 排除（设计内不入库）"))
            continue
        reds.append((name, rel, p))
    return sorted(reds), sorted(pending), sorted(skips)


def q7_ignored(rel, repo=None):
    """git check-ignore 单次判定（只对红候选跑·量小）。"""
    try:
        return subprocess.run(["git", "-C", repo or VAULT, "check-ignore", "-q", "--", rel],
                              capture_output=True, timeout=20).returncode == 0
    except Exception:
        return False


def q7_leg(entries=None, head=None, staged=None, strict=None):
    """Q7 报表腿 → rc（0=基线外零新增 / 1=有基线外新增 或 任一尺取不到）。

    `--only-q7` 窄口给消费者（提交链／派单卡）编排用：新信号没有排期消费者＝孤儿模式，
    且聚合器要能定位是哪一问红，⛔把 Q1/Q2/Q3/Q5/Q6 的红混进同一格。
    """
    if strict is None:
        strict = "--strict" in sys.argv
    print("\n【Q7 在册条目 ⇒ git HEAD 有体（在册≠在库）】")
    if entries is None:
        _man, _gen, entries = manifest_names()
    head = head_tree_default() if head is None else head
    if head is None:
        print("  ⛔`git ls-tree HEAD` 取不到（非 git 仓／git 不可解析）⇒ Q7 不判，"
              "读数⛔不当「0 红」用（Fail-Loud）")
        return 1
    staged = staged_paths_default() if staged is None else staged
    if staged is None:
        print("  ⛔`git diff --cached` 取不到 ⇒ 无法区分「本次提交正要带上」与「提交意图已丢」，"
              "本腿不判（拿空暂存集报红＝拦掉所有新增登记件的合法提交）")
        return 1
    reds, pending, skips = q7_uncommitted(entries, head, staged, ignored_of=q7_ignored)
    base, berr = q5_load_baseline(Q7_BASELINE)
    if berr:
        print("  ⛔%s ⇒ Q7 不判（拿不到基线就报绿＝仪器自愈成绿）" % berr)
        return 1
    stock, new_rel, cleared = q5_diff([r[1] for r in reds], base)
    new = [r for r in reds if r[1] in set(new_rel)]
    stock_only = [r for r in reds if r[1] in set(stock)]
    print("  在册 %d · HEAD 树 %d · 暂存 %d · 🔴基线外新增 %d · ⚪存量已认账 %d · ⚪本次提交带上 %d · ⚪不判 %d%s"
          % (len(entries), len(head), len(staged), len(new), len(stock_only), len(pending),
             len(skips), "" if base is not None else " · ⚠️尚无基线（首跑即判红·⛔不给永久宽免）"))
    for name, rel, pth in new:
        print("  🔴 %s  盘上有体·登记在册·不在 HEAD 也不在暂存集  ← %s" % (rel, name))
    if strict and stock_only:
        for _n, rel, _p in stock_only:
            print("  ⚪ 存量已认账 %s" % rel)
    for name, rel in pending[:5]:
        print("  ⚪ %s  已暂存待提交（本次提交即消解）" % rel)
    for name, path, why in skips[:8]:
        print("  ⚪ %s  ← %s" % (name, why))
    if len(skips) > 8:
        print("     （不判共 %d 条，仅列前 8·⛔逐条刷屏淹信号）" % len(skips))
    if new:
        print("  ⚠️ 修法＝补提交（`git_commit_safe.sh -m ... -- <路径>` 走正门，⛔`-a`/`add -A`）。"
              "\n     成因候选：①提交被无 pathspec 全量 reset 当场 unstage（2026-12-20 已根治）"
              "②只跑 `git add` 没走提交腿 ③旁路提交失败未察觉。"
              "\n     确属有意不入库＝显式 `--update-q7-baseline` 认账并留原因，⛔检查器不自写。"
              "\n     ⛔为了让本腿绿而把条目从 manifest 删掉＝拿删数据掩盖丢数据（假绿换皮）。")
        return 1
    print("  ✅ 在册条目全部「在库」或「本次提交带上」%s"
          % ("（--strict 下 ⚪不判同样判红）" if strict and skips else ""))
    return 1 if (strict and skips) else 0


def q7_update_baseline():
    """显式把当前「基线外新增」认账进存量台账（人拍板后才跑·⛔检查器不自调用）。"""
    head = head_tree_default()
    if head is None:
        print("⛔ 尺取不到，拒绝写基线（空集会把全部条目认成存量）")
        return 1
    _m, _g, ents = manifest_names()
    reds, _pd, _sk = q7_uncommitted(ents, head, staged_paths_default() or set(),
                                    ignored_of=q7_ignored)
    names = [r[1] for r in reds]
    base, berr = q5_load_baseline(Q7_BASELINE)
    if berr:
        print("⛔ %s" % berr)
        return 1
    merged = sorted(set(base or []) | set(names))
    wrote = q5_write_baseline(merged, Q7_BASELINE, tag="Q7")
    print("Q7 存量台账：%s（认账 %d 条·基线原 %s 条）"
          % ("已落盘" if wrote else "无变化", len(names), len(base or [])))
    for n in names:
        print("  · %s" % n)
    return 0


def q6_collect(texts=None, locate=None, ver_of=None):
    """Q6 取证本体 → dict。报表腿 `q6_leg()` 与结构面 `q6_json()` 同读此函数——
    ⛔两条输出各算一份计数＝第二本账（01-规范 §二·六十一 跨件传数律的件内镜像）。

    `texts=None` 走真盘两个登记面；夹具可传 texts + locate/ver_of 桩，生产判据⛔不分叉。
    """
    locate = locate or q6_locate
    ver_of = ver_of or q6_file_version
    pairs, unreadable = [], []
    given = dict(texts) if texts is not None else None
    for surf in (Q6_SURFACES if given is None else [s for s, _ in texts]):
        if given is None:
            try:
                txt = open(surf, encoding="utf-8", errors="replace").read()
            except OSError as e:
                unreadable.append("%s（%s）" % (surf, e.strerror or type(e).__name__))
                continue
        else:
            txt = given[surf]
        pairs.append((surf, txt))
    slots, bad, meta, hist = [], [], [], []
    for surf, txt in pairs:
        g, b = version_slots(txt, surf, examples=meta, history=hist)
        slots += g
        bad += b
    reg_text = read_registry()
    sec = registry_section(reg_text) if reg_text else ""
    rows4 = registry_rows(sec)
    reds, skips, oks = version_slot_audit(slots, locate=locate, ver_of=ver_of)
    return {"version": __version__.lstrip("vV"),
            "no_face": not pairs, "unreadable": unreadable,
            "surfaces": [os.path.basename(s) for s, _ in pairs],
            "slots": len(slots), "covers": len(set(n for _, n, _, _ in slots)),
            "ok": len(oks), "red": len(reds), "skip": len(skips),
            "bad": len(bad), "meta": len(meta), "hist": len(hist),
            "rows4": len(rows4), "slotted4": sum(1 for _n, r in rows4 if VER_SLOT_RE.search(r)),
            "strict": "--strict" in sys.argv,
            "reds": [{"name": n, "declared": d, "actual": a, "surface": s, "line": ln,
                      "direction": dr} for n, d, a, s, ln, dr in reds],
            "bads": [{"surface": os.path.basename(s), "line": ln, "token": t} for s, t, ln in bad],
            "skips": [{"name": n, "declared": d, "surface": s, "line": ln, "why": w}
                      for n, d, s, ln, w in skips],
            "metas": [{"surface": os.path.basename(s), "line": ln, "token": t} for s, t, ln in meta],
            "hist_detail": [{"surface": os.path.basename(s), "line": ln, "token": t, "section": sec}
                            for s, t, ln, sec in hist]}


def q6_verdict(d, strict=None):
    """dict → (rc, 档)。档 ∈ no_face / red / empty / ok——消费者按档分级，⛔自己重算判据。"""
    if strict is None:
        strict = d.get("strict", False)
    if d["no_face"]:
        return 1, "no_face"
    if d["red"] or d["bad"]:
        return 1, "red"
    if not d["slots"]:
        return 0, "empty"
    if strict and d["skip"]:
        return 1, "red"
    return 0, "ok"


def q6_json(texts=None):
    """跨件传数结构面（01-规范 §二·六十一）：消费者只 parse JSON，⛔grep 中文汇总行取数。"""
    d = q6_collect(texts)
    rc, state = q6_verdict(d)
    d["rc"] = rc
    d["state"] = state
    print(json.dumps(d, ensure_ascii=False, sort_keys=True))
    return rc


def q6_leg(texts=None, strict=None):
    """Q6 报表腿 → rc（0=带槽全等 / 1=有不符或坏槽）。--only-q6 窄口供消费者编排。"""
    if strict is None:
        strict = "--strict" in sys.argv
    print("\n【Q6 登记行「版本槽」声明 ≡ 件自述版本】")
    d = q6_collect(list(texts) if texts is not None else None)
    for u in d["unreadable"]:
        print("  ⛔登记面不可读 %s ⇒ Q6 不判该面，读数⛔不当「0 红」用（Fail-Loud）" % u)
    if d["no_face"]:
        print("  ⛔两个登记面都读不到 ⇒ Q6 不判（拿空槽集报绿＝仪器自愈成绿·Q5 v1.4.1 同族病）")
        return 1
    print("  面 %d（%s）· 槽 %d · 覆盖件 %d · ✅全等 %d · 🔴不符 %d · ⚪判不了 %d · ⛔坏槽 %d · ⚪约定例句占位 %d · ⚪历史段槽 %d"
          % (len(d["surfaces"]), " + ".join(d["surfaces"]), d["slots"], d["covers"],
             d["ok"], d["red"], d["skip"], d["bad"], d["meta"], d["hist"]))
    print("  在册基数：§四 成员行 %d · 其中带版本槽 %d（覆盖率如实显形·⛔不为凑数灌槽）"
          % (d["rows4"], d["slotted4"]))
    for r in d["reds"]:
        print("  🔴 %s  行声明 v%s ← %s L%s   件自述 v%s   ⇒ 档案%s"
              % (r["name"], r["declared"], r["surface"], r["line"], r["actual"], r["direction"]))
    for b in d["bads"]:
        print("  🔴 坏槽（声明了但解析不了＝静默不检）%s L%s  槽内容=%r  应为 版本槽=`件名=vX.Y.Z`"
              % (b["surface"], b["line"], b["token"]))
    for s in d["skips"]:
        print("  ⚪ %s  声明 v%s ← %s L%s  ← %s"
              % (s["name"], s["declared"], s["surface"], s["line"], s["why"]))
    for h in d["hist_detail"]:
        print("  ⚪历史 槽=%s ← %s L%s（段=%s·6e 历史账禁铺槽：⛔不入对账、⛔不回改历史行，新行改走散文）"
              % (h["token"], h["surface"], h["line"], h["section"]))
    rc, state = q6_verdict(d, strict)
    if state == "red":
        print("  ⚠️ 修法＝把登记行改到与件一致（件是真源）。⛔反过来给件升个假号凑绿＝第二本账。")
    elif state == "empty":
        print("  ⚠️ 带槽行 0 ⇒ 本腿当前无体检对象（槽约定新立，按 §四 逐步铺；⛔此绿≠登记面都对）")
    else:
        print("  ✅ 带槽声明与件自述版本全等%s" % ("（--strict 下 ⚪判不了同样判红）" if strict and d["skip"] else ""))
    return rc



def main():
    print("🗂 守卫登记七问审计 %s" % __version__)
    print("起因：皮叔令「没登记的就去登记」+「标在哪最显眼·AI 能读到」")
    print("=" * 78)
    q5_rc = 0   # Q5 新债（或 --strict 下的存量）⇒ 收口 rc=1
    q6_rc = 0   # Q6 版本槽不符／坏槽 ⇒ 收口 rc=1
    q7_rc = 0   # Q7 基线外「在册≠在库」⇒ 收口 rc=1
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

    # ── Q6（v1.5.0）：登记行版本槽 ≡ 件自述版本（判据与报表在 q6_leg·--only-q6 复用同口）──
    q6_rc = q6_leg()

    # ── Q7（v1.6.0）：在册条目 ⇒ git HEAD 有体（判据与报表在 q7_leg·--only-q7 复用同口）──
    q7_rc = q7_leg(entries)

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
    return q5_rc or q6_rc or q7_rc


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

        # ══ Q6（v1.5.0）登记行版本槽 ≡ 件自述版本 ══
        # 夹具沙箱义务：全部走注入的 locate/ver_of，⛔不碰真登记面、⛔不落文件进治理树。
        fake = {"antibody_gate.py": "1.8.4", "growth_box_check.sh": "2.1",
                "no_ver_guard.py": None, "ghost_guard.py": None}
        def _stub_locator():
            def _f(n):
                if n == "ghost_guard.py":
                    return None, "实体定位不到（夹具）"
                if n == "twin_guard.py":
                    return None, "同名多实体无法唯一定位（候选 2 个）"
                return "/x/" + n, None
            return _f

        def _stub_ver(path):
            n = os.path.basename(path)
            if n == "no_ver_guard.py":
                return None, "件内无自述版本（夹具）"
            return fake.get(n), "无自述版本（夹具）" if fake.get(n) is None else None

        # ── L30 正例·声明与件全等 ⇒ 不红 ──
        s30, b30 = version_slots("| 免疫子域 | 版本槽=`antibody_gate.py=v1.8.4` | x |", "f.md")
        r30, k30, o30 = version_slot_audit(s30, locate=_stub_locator(), ver_of=_stub_ver)
        leg("L30 Q6 正例·槽声明≡件自述必绿",
            (len(s30), len(b30), len(r30), len(o30)) == (1, 0, 0, 1),
            "slots=%d bad=%d reds=%d oks=%d" % (len(s30), len(b30), len(r30), len(o30)))

        # ── L31 变异·真实历史坏形（12-20 病案：档案写 v1.8.0，件已 1.8.4）⇒ 必红且方向=落后 ──
        s31, _ = version_slots("| 免疫子域 | **antibody_gate.py v1.8.0** …版本槽=`antibody_gate.py=v1.8.0` |", "家族实例.md")
        r31, k31, o31 = version_slot_audit(s31, locate=_stub_locator(), ver_of=_stub_ver)
        leg("L31 Q6 变异·病案原形（档案落后 v1.8.0 vs 件 1.8.4）必红",
            len(r31) == 1 and r31[0][5] == "落后" and not o31,
            "reds=%s" % (r31[:1],))

        # ── L32 对偶·档案超前（行里 v2.3，件自述 2.1）⇒ 必红且方向=超前（虚报形态）──
        s32, _ = version_slots("| 成长箱 | 版本槽=`growth_box_check.sh=v2.3` |", "守卫编写规范.md")
        r32, _k32, _o32 = version_slot_audit(s32, locate=_stub_locator(), ver_of=_stub_ver)
        leg("L32 Q6 对偶·档案超前（声明 v2.3 vs 件 2.1）必红且判为超前",
            len(r32) == 1 and r32[0][5] == "超前", "reds=%s" % (r32[:1],))

        # ── L33 无槽 ⇒ 不判红（⛔把「还没铺槽」当违规＝一上线全红，同 Q5 首跑建线口径）──
        r33, k33, o33 = version_slot_audit([], locate=_stub_locator(), ver_of=_stub_ver)
        leg("L33 Q6 无槽行不判红（覆盖率缺口只显形）",
            (r33, k33, o33) == ([], [], []), "reds=%d skips=%d" % (len(r33), len(k33)))

        # ── L34 ⚪·实体定位不到 ⇒ 记判不了，⛔记违规 ──
        s34, _ = version_slots("| x | 版本槽=`ghost_guard.py=v9.9` |", "f.md")
        r34, k34, o34 = version_slot_audit(s34, locate=_stub_locator(), ver_of=_stub_ver)
        leg("L34 Q6 实体找不到⇒⚪不判红（回落律）",
            not r34 and len(k34) == 1, "skips=%s" % (k34[:1],))

        # ── L35 ⚪·件内无自述版本 ⇒ 判不了（件的写法不是登记错）──
        s35, _ = version_slots("| x | 版本槽=`no_ver_guard.py=v1.0` |", "f.md")
        r35, k35, _o35 = version_slot_audit(s35, locate=_stub_locator(), ver_of=_stub_ver)
        leg("L35 Q6 件无自述版本⇒⚪不判红", not r35 and len(k35) == 1, "skips=%s" % (k35[:1],))

        # ── L36 🔴·坏槽（声明了却解析不了）⇒ 必红：静默不检比不铺槽更危险 ──
        _s36, b36 = version_slots("| x | 版本槽=`antibody_gate v1.8.4` | 版本槽=`x.md=1.0` |", "f.md")
        leg("L36 Q6 坏槽必红（含漏 .py 后缀／漏 = 两形）",
            len(b36) == 2 and not _s36, "bad=%s" % [t for _, t, _ in b36])

        # ── L37 对偶·历史引用形态⛔被读成现值（散文里 v2.2/v1.7 无槽⇒零槽）──
        s37, b37 = version_slots(
            "| 执行端 | v2.2 假绿案…自 v2.3 起收窄；活版本=（v1.7，开发工具死副本） | 说明 |", "f.md")
        leg("L37 Q6 散文历史引用不占槽（28 条假红同族防线）",
            (len(s37), len(b37)) == (0, 0), "slots=%d bad=%d" % (len(s37), len(b37)))

        # ── L38 版本提取三形 + 优先序（同件内 __version__ 赢过 VERSION=）──
        v38a, _ = q6_file_version("/x/a.py", reader=lambda p: '__version__ = "v1.4.1"\nVERSION = "9.9"\n')
        v38b, _ = q6_file_version("/x/b.py", reader=lambda p: 'VERSION = "1.8.4"   # v1.8.4（…）\n')
        v38c, _ = q6_file_version("/x/c.sh", reader=lambda p: '#!/bin/bash\n# Version: 2.3（v2.3·2026-12-20）\n')
        v38d, _w38 = q6_file_version("/x/d.sh", reader=lambda p: "# 只有功能说明\n")
        leg("L38 Q6 自述版本三形提取＋优先序＋无版本如实 None",
            (v38a, v38b, v38c, v38d) == ("1.4.1", "1.8.4", "2.3", None),
            "got=%s/%s/%s/%s" % (v38a, v38b, v38c, v38d))

        # ── L39 比序：⛔字符串比较（"1.9">"1.10" 会指反方向）；2.3≡2.3.0 补零相等 ──
        c39 = [q6_compare("1.9", "1.10")[1], q6_compare("1.10", "1.9")[1],
               q6_compare("2.3", "2.3.0")[0], q6_compare("v2.3", "2.3")[0],
               q6_compare("v1.8.4-rc1", "1.8.4")[1]]
        leg("L39 Q6 数字分段比序（1.9<1.10／2.3≡2.3.0／v 前缀归一／不可序如实）",
            c39 == ["落后", "超前", True, True, "不可序（非纯数字分段，只判不等）"],
            "got=%s" % (c39,))

        # ── L40 真盘·两个登记面都读得到且当前无不符（⛔空槽集冒充绿：槽数必>0）──
        live = []
        for surf in Q6_SURFACES:
            try:
                live.append((surf, open(surf, encoding="utf-8", errors="replace").read()))
            except OSError as e:
                leg("L40 Q6 真盘·登记面可读且带槽>0 全等", False, "⛔不可读 %s（⛔不判绿）" % e)
                live = None
                break
        if live is not None:
            sl40, bd40 = [], []
            for surf, txt in live:
                g, b = version_slots(txt, surf)
                sl40 += g
                bd40 += b
            r40, k40, o40 = version_slot_audit(sl40)
            leg("L40 Q6 真盘·登记面带槽>0 且声明≡实物",
                len(sl40) > 0 and not r40 and not bd40,
                "槽 %d · ✅ %d · 🔴 %d · ⚪ %d（明细见 --only-q6）"
                % (len(sl40), len(o40), len(r40), len(k40)))
        # ═════ Q7 夹具（v1.6.0·在册条目 ⇒ git HEAD 有体）═════
        rep = os.path.join(base, "档案仓")
        os.makedirs(rep)
        ent7 = [{"name": "probe_a_guard.py", "path": "脚本中心/守卫/probe_a_guard.py"},
                {"name": "probe_b_guard.py", "path": "脚本中心/守卫/probe_b_guard.py"}]
        res7 = lambda p: os.path.join(rep, "脚本中心/守卫/", os.path.basename(p))  # noqa: E731

        # ── L41 正例·两件都在 HEAD ⇒ 必绿 ──
        r41, p41, k41 = q7_uncommitted(ent7, {"脚本中心/守卫/probe_a_guard.py",
                                              "脚本中心/守卫/probe_b_guard.py"},
                                       set(), repo=rep, resolver=res7)
        leg("L41 Q7 正例·在册且都在 HEAD 必绿", not r41 and not p41, "reds=%s" % (r41[:1],))

        # ── L42 负例·盘上有·登记在册·HEAD 无体 ⇒ 必红且钉住 relpath ──
        r42, p42, k42 = q7_uncommitted(ent7, {"脚本中心/守卫/probe_a_guard.py"},
                                       set(), repo=rep, resolver=res7)
        leg("L42 Q7 负例·HEAD 缺体必红（命中的是 relpath 判据位·⛔只钉总数）",
            [x[1] for x in r42] == ["脚本中心/守卫/probe_b_guard.py"] and not p42,
            "reds=%s" % [x[1] for x in r42])

        # ── L43 对偶·同一件改为「已暂存待提交」⇒ 不判红（pre-commit 假红防线）──
        r43, p43, k43 = q7_uncommitted(ent7, {"脚本中心/守卫/probe_a_guard.py"},
                                       {"脚本中心/守卫/probe_b_guard.py"}, repo=rep, resolver=res7)
        leg("L43 Q7 对偶·本次提交正要带上⇒⚪pending 不拦合法提交",
            not r43 and [x[1] for x in p43] == ["脚本中心/守卫/probe_b_guard.py"],
            "pending=%s" % [x[1] for x in p43])

        # ── L44 变异·2026-12-20 病案原形（全量 reset 把已 add 的件当场 unstage）⇒ 必红 ──
        case44 = [{"name": "record_identity.py", "path": "脚本中心/守卫/record_identity.py"}]
        r44, _p44, _k44 = q7_uncommitted(
            case44, {"脚本中心/守卫/other.py"}, set(), repo=rep,
            resolver=lambda p: os.path.join(rep, p))     # noqa: E731
        leg("L44 Q7 变异·病案原形（已入册＋在盘＋不在 HEAD＋已被 unstage）必红",
            [x[1] for x in r44] == ["脚本中心/守卫/record_identity.py"], "reds=%s" % (r44,))

        # ── L45 边界·被 ignore／仓外／盘上无体 ⇒ 一律 ⚪，⛔判红（Q2 28 条假红同族防线）──
        r45, _p45, k45 = q7_uncommitted(
            ent7, set(), set(), ignored_of=lambda _r: True, repo=rep, resolver=res7)
        k45b, _p45b, k45c = q7_uncommitted(
            ent7, set(), set(), repo=os.path.join(base, "别的根"), resolver=res7)
        k45d, _p45d, k45e = q7_uncommitted(
            ent7, set(), set(), repo=rep, resolver=lambda p: None)
        leg("L45 Q7 边界·ignore／仓外／盘上无体三形均 ⚪ 不判红",
            not r45 and len(k45) == 2 and not k45b and len(k45c) == 2
            and not k45d and len(k45e) == 2,
            "ignore=%d 仓外=%d 无体=%d" % (len(k45), len(k45c), len(k45e)))

        # ── L46 尺失效·非 git 仓取不到 HEAD ⇒ None（⛔空集报绿）──
        leg("L46 Q7 尺失效·非 git 仓⇒head_tree_default=None 且 q7_leg rc=1",
            head_tree_default(os.path.join(base, "notarepo")) is None
            and head_tree_default("/nonexistent-zz") is None,
            "None 语义保住（空集＝全部不入库的假红／全部在库的假绿都出得来）")

        # ── L47 真盘·在册 524 条对 HEAD 全量对账（同时充当仓库状态警铃）──
        head_live = head_tree_default()
        staged_live = staged_paths_default()
        _m47, _g47, ents47 = manifest_names()
        r47, p47b, k47 = q7_uncommitted(ents47, head_live or set(), staged_live or set(),
                                        ignored_of=q7_ignored)
        leg("L47 Q7 真盘·HEAD 树>20000 且基线外在册≠在库=0（12-20 首跑逮到 scratch_reclaim 已补入库）",
            (head_live or set()) and len(head_live) > 20000 and not r47,
            "HEAD=%s · 在册 %d · 🔴 %s · ⚪暂存 %d · ⚪不判 %d"
            % (len(head_live or []), len(ents47), [x[1] for x in r47][:3], len(p47b), len(k47)))

        # ══ Q6 元语法占位 + 结构面（v1.7.0·§二·六十八 判据6 立法配套·残留①闭环）══
        # ── L48 正例·约定例句占位两分支 ⇒ ⚪计数，⛔不入现值对账也⛔不判坏槽 ──
        #   分支①＝散文名（`件名=vX.Y.Z`，SLOT_PAIR 不匹配）＝规范 L7/L1607 现盘实际写法
        #   分支②＝件名形态但版本位是占位（`probe.py=vX.Y.Z`，同样走 SLOT_PAIR 失配→元语法）
        #   ⚠️ 如实：version_slots 内「SLOT_PAIR 命中后再判元语法」那一支在当前 SLOT_PAIR 语义
        #     （版本位首字符必为数字）下**不可达**，属防御性死支——⛔写夹具假装覆盖它。
        ex48 = []
        g48, b48 = version_slots("| 约定 | 格式＝版本槽=`件名=vX.Y.Z` | 例 | 版本槽=`probe.py=vX.Y.Z` |",
                                 "守卫编写规范.md", examples=ex48)
        leg("L48 Q6 元语法例句（散文名／件名占位两分支）⇒ ⚪计数且⛔不判坏槽",
            (len(g48), len(b48), len(ex48)) == (0, 0, 2),
            "good=%d bad=%s meta=%d" % (len(g48), [t for _, t, _ in b48], len(ex48)))

        # ── L49 负例·carve-out 只吞占位，⛔顺手吞掉真件形态／半形（吞过头＝判据被掏空）──
        ex49 = []
        g49, b49 = version_slots(
            "| x | 版本槽=`antibody_gate.py=v9.9.9` | y | 版本槽=`probe.py=vX.Y` | z | 版本槽=`probe.py=v1.2.3` |",
            "f.md", examples=ex49)
        leg("L49 Q6 元语法防过吞（真件旧值必入对账／半形 vX.Y 必判坏槽／数字三段必入对账）",
            (len(g49), len(b49), len(ex49)) == (2, 1, 0)
            and [s[1] for s in g49] == ["antibody_gate.py", "probe.py"]
            and b49 and b49[0][1] == "probe.py=vX.Y",
            "good=%s bad=%s meta=%d" % ([s[1] for s in g49], [t for _, t, _ in b49], len(ex49)))

        # ── L50 真盘反噬·规范 §约定 段自己的例句必须走 ⚪ 通道（19:15 自指假红原形有牙）──
        try:
            txt50 = open(REGISTRY, encoding="utf-8", errors="replace").read()
        except OSError as e:
            leg("L50 Q6 真盘·§约定 段例句判 ⚪ 不判坏槽（自指假红病案原形）", False,
                "⛔读不到被审面 %s：%s（⛔不判绿）" % (REGISTRY, e))
        else:
            ex50 = []
            _g50, b50 = version_slots(txt50, REGISTRY, examples=ex50)
            leg("L50 Q6 真盘·§约定 段例句判 ⚪ 不判坏槽（自指假红病案原形）",
                len(ex50) >= 1 and not b50,
                "例句 %d 条（L%s）· 坏槽 %s（元语法识别被删⇒这些行立刻变红，夹具即有牙）"
                % (len(ex50), [i for _, _, i in ex50][:4], [t for _, t, _ in b50][:3]))

        # ── L51 结构面同源·--q6-json 计数≡同一 collector（⛔报表腿/JSON 各算一份＝第二本账）──
        d51 = q6_collect([("f.md",
                           "| 免疫子域 | 版本槽=`antibody_gate.py=v1.8.0` | 版本槽=`件名=vX.Y.Z` | 版本槽=`x.py 1.0` |")],
                         locate=_stub_locator(), ver_of=_stub_ver)
        rc51, st51 = q6_verdict(d51, strict=False)
        bk51 = json.loads(json.dumps(d51, ensure_ascii=False))
        leg("L51 Q6 --q6-json 三档计数同源（落后红／坏槽红／例句⚪）",
            (d51["slots"], d51["red"], d51["bad"], d51["meta"], st51, rc51) == (1, 1, 1, 1, "red", 1)
            and bk51["reds"][0]["actual"] == "1.8.4" and bk51["reds"][0]["direction"] == "落后"
            and bk51["bads"][0]["line"] > 0 and bk51["metas"][0]["token"] == "件名=vX.Y.Z",
            "slots=%s red=%s bad=%s meta=%s state=%s rc=%s"
            % (d51["slots"], d51["red"], d51["bad"], d51["meta"], st51, rc51))

        # ── L52 6e 落点分区·双向钉（v1.8.0·看板 #17 出口②落地）──
        txt52 = ('---\nsummary: "前值链 版本槽=`growth_box_check.sh=v9.9.9`"\n---\n\n'
                 '| 免疫子域 | 版本槽=`antibody_gate.py=v1.8.0` |\n\n'
                 "## 六、变更记录\n- **v9**：历史行 版本槽=`antibody_gate.py=v1.7.0` 与 版本槽=`x.py 坏形` "
                 "与格式例句 版本槽=`件名=vX.Y.Z`\n")
        h52 = []
        e52 = []
        g52, b52 = version_slots(txt52, "f.md", examples=e52, history=h52)
        d52 = q6_collect([("f.md", txt52)], locate=_stub_locator(), ver_of=_stub_ver)
        rc52, st52 = q6_verdict(d52, strict=False)
        leg("L52 Q6 历史段槽归 ⚪（负例：历史段旧值＋坏形必 ⚪ 且 hist 计数显形；正例：成员行旧值照判红＋frontmatter 槽照判）",
            len(h52) == 2 and [x[3] for x in h52] == ["六、变更记录", "六、变更记录"]
            and len(e52) == 1 and e52[0][2] == 8
            and [x[1] for x in g52] == ["growth_box_check.sh", "antibody_gate.py"]
            and not b52
            and (d52["hist"], d52["bad"], d52["red"], st52, rc52) == (2, 0, 2, "red", 1)
            and [x["token"] for x in d52["hist_detail"]] == ["antibody_gate.py=v1.7.0", "x.py 坏形"],
            "judged=%s hist=%d bad=%d red=%d state=%s（历史段一条不判，非历史段两条照判＝分区不放宽）"
            % ([x[1] for x in g52], d52["hist"], d52["bad"], d52["red"], st52))
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print("🧪 guard_registry_audit Q2+Q4+Q5+Q6+Q7 夹具")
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
        print("🗂 守卫登记七问审计 %s · 仅 Q5" % __version__)
        sys.exit(q5_leg(read_registry()))
    if "--update-q7-baseline" in sys.argv:
        # 显式认账口（人拍板后跑）：⛔检查器永不自调用——自动认账＝判据给自己开门
        print("🗂 守卫登记七问审计 %s · Q7 存量认账" % __version__)
        sys.exit(q7_update_baseline())
    if "--only-q7" in sys.argv:
        # 消费者专用窄口（提交链/派单卡编排）：只跑「在册≠在库」这一格，
        # ⛔不混 Q1/Q2/Q3/Q5/Q6 的红——聚合器要能定位是哪一问红。
        print("🗂 守卫登记七问审计 %s · 仅 Q7" % __version__)
        sys.exit(q7_leg())
    if "--only-q6" in sys.argv:
        # 消费者专用窄口（script_family_check L2）：只跑「登记行版本槽 ≡ 件自述版本」，
        # ⛔不混 Q1/Q2/Q3/Q5 的红进同一格——聚合器要能定位是哪一问红。
        print("🗂 守卫登记七问审计 %s · 仅 Q6" % __version__)
        sys.exit(q6_leg())
    if "--q6-json" in sys.argv:
        # v1.7.0 结构面（01-规范 §二·六十一）：script_family_check L2 走此口取数，
        # ⛔让跨件消费者 grep 中文汇总行（措辞一改消费者静默取空当 0＝假绿）。
        sys.exit(q6_json())
    sys.exit(main())