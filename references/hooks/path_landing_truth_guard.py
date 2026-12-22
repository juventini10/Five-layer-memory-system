#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/守卫/path_landing_truth_guard.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
# -*- coding: utf-8 -*-
"""path_landing_truth_guard.py — 落点真值守卫（记忆根不变量·独立验证器）

## 它治什么（2026-10-04 脱敏逆向污染实证案）

发布侧净化管线（relocate/deident：把 `/Users/<用户>/个人AI档案/<子项>` 削成 `/Users/<用户>/<子项>`，
占位符再填 `~`）被**反向套用到生产正本**，造出两类非法形态：

| 形态 | 生产侧写法 | 实际解析 | 病灶 |
|:--|:--|:--|:--|
| A 丢记忆根前缀 | `expanduser("~/" + "脚本中心/logs/runtime")`（拼接形书写，⛔写整串会被本库净化"修好"） | `/Users/x/脚本中心/…` | 家根幽灵目录 |
| B 占位符填进 join | `join(expanduser("~"), expanduser("~"), "开发工具", …)` | `/Users/x/开发工具/…` | 同上（grep 抓不到） |

两者都被 `os.makedirs(..., exist_ok=True)` **静默建目录**，于是台账分批落到家根，
取证链断裂（本案：W3 判定记录 09:13 后分散在三处）。

## 为什么是"独立验证器"

⛔ 不 import 被测件（避免跟随被测代码的错误逻辑自证清白，也避免触发副作用），
而是 **AST 静态求值**：把 `expanduser/join/字符串字面量` 算成**绝对路径真值**，
再对照不变量「必须位于记忆中心根之下」。因此 B 类（跨函数嵌套、grep 形态漏网）也能抓到。

## 三条判据

① 落点真值不变量：路径常量/字面量解析后 ⛔ 不得等于 `$HOME` 直系子项（须在 archive_root 下）
② 幽灵哨兵（两档·v1.13.0 扩）：
   ②a 家根档：`$HOME/<记忆中心子目录名>` 若是**真实目录**（非软链）⇒ 幽灵，报文件数+最新 mtime
   ②b 容器档：`$HOME` ∪ `archive_root` 直系子目录 之下出现 **UNIQUE_ROOT_NAMES**（真源唯一名，
      当前=记忆琥珀）同名真实目录 ⇒ 平级幽灵。立据=2026-12-03 造于 `发布库/记忆琥珀` 的 17 天
      无人逮案（写侧相对路径 `../` 层数心算错 + `mkdir -p` 静默建目录，原判据②a 只看家根故全盲）。
      天然豁免：真源自身（archive_root 直系）、`记忆琥珀/` 子树（备份库按设计存副本）、隐藏目录、
      软链、深度≥2 的包内面（`references/记忆琥珀` 等发布件——容器集本身已限定）
   认账台账 `幽灵认账台账.json`（落守卫同目录，⛔不落缓存）：存量债（家根 `~/互联`/`~/脚本中心`）
      逐路径认账后只显形不判红；**台账外新增幽灵必红**（含同名目录原地重建）。
③ 静态残留：活体树中出现 `~/脚本中心/`、`~/开发工具/` 等丢前缀字面量 ⇒ 显形

Fail-Loud：有红即单行显形（Stop 钩子不阻断，守 Hook 三纪律）；留痕 JSONL。
Stop 报警口径（v1.13.0·`--hook`）：**新增**未认账幽灵 / **新增残留文件**（基线文件集外）⇒ 🔴 显形；
纯存量 ⇒ 静默（413 处丢前缀存量属文档引用行，每轮刷屏=狼来了，稀释真报警；全量读数走 --report/--json）。
⚪rules 面 advisory 同集合只显形一次（`_advisory_once`，含 ⚠️ 的真报警永不被降噪吞掉）——他端断链本机改不了，
每轮重复与上面 413 处是同一种狼来了病。
挂载实况（v1.13.0·2026-12-20 实测）：本端 `~/.qoder/stop_chain_manifest.json` 第 19 条挂 `--hook`
（经 `stop_aggregator.py` 实跑 0.9s，红行被聚合器归 P1）；此前六端 settings 均未挂＝「在册不跑」，
判据在位≠校验发生——本件的病灶正因无挂载而 17 天无人报。

用法：
  python3 path_landing_truth_guard.py            # 人读报告
  python3 path_landing_truth_guard.py --json     # 机读
  python3 path_landing_truth_guard.py --report   # 同步全量判定（人跑/审计/验收）
  python3 path_landing_truth_guard.py --hook     # Stop 钩子用 v1.11.0：零计算读最近判定+后台刷新
  python3 path_landing_truth_guard.py --refresh  # 计算体：增量判定+留痕（--hook 的 spawn 目标）
  python3 path_landing_truth_guard.py --self-test
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import ast
import json
import os
import re
import subprocess
import sys
import time

# ①-④ v1.9.0 增量注记见 scan_tree/_eval_path_expr/scan_raw_tilde/scan_rules_links 各段
__version__ = "1.13.0"  # 根解析按脚本中心目录名定位，嵌套/平铺同构  # v1.13.0(2026-12-20 Qoder Desktop·皮叔令「我不要再出现这个东西了」→「按符合愿景最优解解决」)：**判据②扩两档 + 存量认账台账**。病灶=2026-12-03 一条写侧命令把 `../` 层数心算错，`mkdir -p` 静默在 `发布库/` 造出与真源平级的 `记忆琥珀`，17 天无人报——原②档只看 `$HOME` 直系，对容器内平级幽灵全盲；且本机六端 settings 均未挂本件（实测 grep=0），守卫处于「在册不跑」=判据在位≠校验发生。改：②b 容器档（`$HOME`∪archive_root 直系子目录之下的 UNIQUE_ROOT_NAMES 同名真实目录必红，成本实测 0.022s·全深度 find 实测 50.7s 已排除）；台账 `幽灵认账台账.json` 落守卫同目录（⛔不落缓存），rc 语义由「有任何命中」改为「有台账外新增」（幽灵按路径、残留按**文件集**⛔只钉总数）；`--hook` 报警口径同步改为只对新东西叫，⛔413 处文档引用行每轮刷屏把真信号淹成狼来了。存量债（家根 `~/互联`/`~/脚本中心`）走显式 `--ack-ghost` 认账并留 reason，⛔自动认账=判据给自己开门。  # v1.11.0(2026-10-09 QoderCN 童灵·皮叔令「按符合愿景最优解处理」)：**形态分离**——Stop 同步链零计算（C-087 结构性瓶颈不可优化的形态层答案：60s 超时问题的生成器拆除，timeout 判据/豁免补丁族从此后继无人）。--hook=到达腿（spawn 后台刷新+读最近判定出单行 ≈0.1s），--refresh=计算体（增量判定+留痕），--report 原语义保留供人跑/审计。交付留痕协议移植 WB ups_aggregator v0.10 整合轮（判定滞后报龄·无判定静默放行⛔不谎称本轮·pid 锁互斥 600s 死锁兜底）。
# 历史 v1.10.1(2026-10-09 QoderCN 童灵·皮叔问「跨端验证可否做完」实查轮)：filecache 原子写补强——temp+os.replace 同目录 rename，⛔不再直写目标文件（并发撕裂自愈虽在，但一次撕裂=一轮无谓冷扫；版本入指纹⇒发布后各缓存自动重建一次=设计内）。跨端实查三事实：filecache 在 .gitignore(**/logs/runtime/)=无跨机同步面；本机六端 settings 均未挂本件=无多端并发面；发布包 references/scripts/ 副本落后 v1.9.0=待发布管线重导出（挂账，⛔不手抄——手抄=绕过净化派生链）。
# 历史 v1.10.0(2026-10-09 QoderCN 童灵D3·皮叔令「彻底根治·守卫不当绊脚石」)：逐文件增量缓存——冷路径(任一.py mtime 翻⇒全域 2944 文件重扫)AST 两线各走一遍+原 scan_tree 二次 parse，实测 27-38s，2026-10-09 08:04 被产品 Stop timeout=60s 击杀(真崩非假红)。修法=scan_tree/scan_raw_tilde 共用 _scan_all()，每文件判定结果按 (mtime,size) 入 filecache，域变更只重parse变更文件；判据逻辑逐字移植进 _scan_file ⛔一分不放宽(缓存的是计算不是判据·T21 双向钉死冷热一致+新注入必红)。自测走 _FC_DISABLED 纯直扫不碰真机缓存。
# 历史 v1.9.0(2026-10-07 QoderCN 野根根治轮)：①判据①新增常量间接解析(MC=expanduser("~")+join(MC,档案子项)盲区·实证13件借此脱检致刷新链静默崩4小时)②裸~判定补多行 expanduser( 换行参数识别(假阳6处 platform_adaptation_check)③丢前缀文本线豁免#注释行(历史注记非fs落点)④rules面端实体化白名单(2026-10-07你定端哲学·Qoder CN core-soul/core-user)
# 历史 v1.8.0(2026-10-05·P3/B3挂账)(2026-10-05·P3/B3挂账)：判据④扩面——认 Path.home() / "~/…" 拼接形与 home() 候选元组混入裸~（原只追模块级裸~常量赋值）
# rules 面（判据⑤·v1.7）：断链类命中常属**他端** rules 资产（本端⛔不改他端文件），
# 默认进 advisory_detail 显形不判红；--rules-strict 才计入 hits（由人确认后翻硬）。
RULES_STRICT = False

HOME = os.path.expanduser("~")


def _archive_root_from(path):
    d = os.path.dirname(os.path.realpath(path))
    while d != os.path.dirname(d):
        if os.path.basename(d) == "脚本中心":
            return os.path.dirname(d)
        d = os.path.dirname(d)
    return os.path.dirname(os.path.dirname(os.path.realpath(path)))


ARCHIVE = _archive_root_from(__file__)
# 活体树 = 被检对象；发布树（发布库/包内）不属本守卫职责
LIVE_TREES = [os.path.join(ARCHIVE, "开发工具"), os.path.join(ARCHIVE, "脚本中心")]
LEDGER = os.path.join(ARCHIVE, "脚本中心", "logs", "runtime", "path_landing_truth.jsonl")
CACHE = os.path.join(ARCHIVE, "脚本中心", "logs", "runtime", "path_landing_truth.cache.json")  # 指纹缓存：域内无变更即复用上次判定
FINGERPRINT = True
# v1.13.0 判据②b + 认账台账：真源唯一名（名字全域只允许 archive_root 直系那一份）
VAULT_NAME = "记忆琥珀"                    # 备份保险库名（真源声明=~/.qoder/AGENTS.md 备份保险库行）
UNIQUE_ROOT_NAMES = (VAULT_NAME,)          # 判据②b 哨兵名集；扩容前须先归置现有嵌套命中（见 CHANGELOG v1.13.0）
GHOST_LEDGER = os.path.join(os.path.dirname(os.path.realpath(__file__)), "幽灵认账台账.json")
# v1.10.0 逐文件增量缓存（与 verdict_cached 的全局指纹互补：全局指纹判"要不要重算"，
# filecache 判"每个文件要不要重parse"——域内一改不再全量，成本随变更量收敛·愿景②）
CACHE2 = os.path.join(ARCHIVE, "脚本中心", "logs", "runtime", "path_landing_truth.filecache.json")
_FC = {}
_FC_LOADED = [False]
_FC_DISABLED = False


def _file_cache():
    global _FC
    if _FC_DISABLED:
        return None
    if not _FC_LOADED[0]:
        _FC_LOADED[0] = True
        try:
            c = json.load(open(CACHE2, encoding="utf-8"))
            if isinstance(c, dict) and c.get("v") == __version__:
                _FC = c.get("files") or {}
            else:
                _FC = {}   # 判据改版=全体旧结果作废（版本入键·v1.6 缓存事故同族防御）
        except (OSError, ValueError):
            _FC = {}
    return _FC


def _file_cache_save():
    if _FC_DISABLED:
        return
    try:
        os.makedirs(os.path.dirname(CACHE2), exist_ok=True)
        tmp = CACHE2 + ".tmp"
        with open(tmp, "w", encoding="utf-8") as _f:
            json.dump({"v": __version__, "files": _FC}, _f)
        os.replace(tmp, CACHE2)   # v1.10.1 原子落定：读者永不见半截 JSON
    except OSError:
        pass

SKIP_DIR = {"__pycache__", ".venv", ".venv-st", "node_modules", ".git", "cache"}
# 本守卫自身的字面量就是判据形态（检测器必须写着要检测的模式）
SELF_EXEMPT = ("path_landing_truth_guard.py",)


SETTINGS_CANDIDATES = [
    os.path.join(HOME, ".qoder-cn", "settings.json"),
    os.path.join(HOME, ".workbuddy", "settings.json"),
    os.path.join(HOME, ".qoder", "settings.json"),
    os.path.join(HOME, ".zcode", "cli", "config.json"),
    os.path.join(HOME, ".hermes", "settings.json"),
]
# v1.13.0：本端 Stop 链真源已迁到聚合器清单（settings 只留一条 stop_aggregator 入口），
# 只读 settings.json ⇒ 清单里 18 条钩子脚本全不在域内＝本件自述的「判据未随对象演化」复发
STOP_MANIFESTS = [os.path.join(HOME, ".qoder", "stop_chain_manifest.json")]


def _mount_dirs_from_doc(doc, dirs):
    """从一份钩子配置抽 .py 挂载件所在目录；两种形态同认：
    settings.json `hooks={event:[{hooks:[{command}]}]}` ／ 清单 `hooks=[{command}]`。"""
    def feed(cmd):
        for m in re.finditer(r"([/~][^\s\"'`]*?\.py)", cmd or ""):
            p = os.path.expanduser(m.group(1))
            if os.path.isfile(p):
                dirs.add(os.path.dirname(os.path.realpath(p)))

    hooks = doc.get("hooks")
    if isinstance(hooks, dict):
        for groups in hooks.values():
            for grp in (groups if isinstance(groups, list) else []):
                for h in (grp.get("hooks", []) if isinstance(grp, dict) else []):
                    feed(h.get("command", "") if isinstance(h, dict) else "")
    elif isinstance(hooks, list):
        for grp in hooks:
            if isinstance(grp, dict):
                feed(grp.get("command", ""))
                for h in grp.get("hooks", []) or []:
                    feed(h.get("command", "") if isinstance(h, dict) else "")


def mount_domains():
    """判据域=实盘挂载的脚本所在目录（v1.1.0 挂载驱动·⛔不写死两目录）。
    根因：route_miss_feeder.py 实际挂在 自定义层/待完成工作/路由家族/scripts/，
    域写死 开发工具+脚本中心 时该件在家根建幽灵却检不出=守卫自身「判据未随对象演化」。"""
    dirs = set(LIVE_TREES)
    for sp in list(SETTINGS_CANDIDATES) + list(STOP_MANIFESTS):
        try:
            d = json.load(open(sp, encoding="utf-8"))
        except Exception:
            continue
        if isinstance(d, dict):
            _mount_dirs_from_doc(d, dirs)
    return sorted(dirs)

def archive_child_names():
    """记忆中心子目录名——幽灵哨兵词源：以 archive_root 实际子项为唯一真源（⛔不手抄清单）。"""
    try:
        return {n for n in os.listdir(ARCHIVE)
                if os.path.isdir(os.path.join(ARCHIVE, n)) and not n.startswith(".")}
    except OSError:
        return set()


def lost_prefix_re():
    return re.compile(r'~/(%s)/' % "|".join(sorted(archive_child_names())))


# ── AST 求值：把路径表达式算成绝对路径真值 ────────────────────────────────
def _eval_path_expr(node, consts=None):
    """返回 (绝对路径, 构造说明)；认不出返回 None（⛔不猜变量段）。
    v1.9.0：consts=模块级常量表时认 Name 查表（仅收可完整求值的简单赋值·宁漏不误）。"""
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        # `X = os.environ.get(..) or os.path.expanduser("~")` 族：静态判据取回退侧（默认落点即实盘落点）
        return _eval_path_expr(node.values[-1], consts)
    if isinstance(node, ast.Name):
        if consts and node.id in consts:
            return consts[node.id], "const<-%s>" % node.id
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        s = node.value
        if s.startswith("~") or os.path.isabs(s):
            return os.path.normpath(os.path.expanduser(s)), "literal"
        return None
    if isinstance(node, ast.Call):
        fn = node.func
        name = getattr(fn, "attr", None) or (getattr(fn, "id", None)
                                             if isinstance(fn, ast.Name) else None)
        if name == "expanduser" and len(node.args) == 1:
            inner = _eval_path_expr(node.args[0], consts)
            if inner:
                return os.path.normpath(os.path.expanduser(inner[0])), "expanduser<-%s" % inner[1]
            if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                return os.path.normpath(os.path.expanduser(node.args[0].value)), "expanduser"
            return None
        if name == "join":
            parts = []
            for a in node.args:
                v = _eval_path_expr(a, consts)
                if v is not None:
                    parts.append(v[0])
                elif isinstance(a, ast.Constant) and isinstance(a.value, str):
                    parts.append(a.value)
                else:
                    return None
            if len(parts) >= 2:
                return os.path.normpath(os.path.join(*parts)), "join"
            return None
    return None


def _module_consts(tree):
    """v1.9.0 判据①扩：模块级简单赋值常量表（NAME -> 绝对路径），定点迭代两轮收链。
    仅收「单 Name 目标 = 可完整求值表达式」；函数内局部同名变量不查（AST walk 在模块级赋值建表后
    对任意深度表达式复用该表，存在遮蔽假阳风险——但判据下游 _is_home_child 双闸(家根∩档案子项名)
    极难被遮蔽命中，宁漏不误原则下接受）。"""
    consts = {}
    for n in tree.body:
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            tg = n.targets if isinstance(n, ast.Assign) else [n.target]
            names = [x.id for x in tg if isinstance(x, ast.Name)]
            for _ in range(2):
                ev = _eval_path_expr(n.value, consts)
                if ev:
                    for nm in names:
                        consts[nm] = ev[0]
    return consts


def _is_home_child(p):
    """幽灵落点判据：解析结果的第一段（$HOME 下）与记忆中心子目录**同名** ⇒ 违规。

    为什么不只查"直系子项"：`~/脚本中心/logs/runtime` 是嵌套层，只查直系必漏
    （自测 T3 首跑即因此假阴性——判据未随对象演化=假绿，同 铁律-002 假红先例反号）。
    词源取 archive_root 实况子项，⛔ 不手抄目录名清单（换机/改名自动跟随）。
    """
    if not p:
        return False
    if p == ARCHIVE or p.startswith(ARCHIVE + os.sep):
        return False
    if not (p == HOME or p.startswith(HOME + os.sep)):
        return False
    rel = os.path.relpath(p, HOME)
    if rel.startswith(".."):
        return False
    first = rel.split(os.sep)[0]
    return first in archive_child_names()


def _candidate_exprs(node):
    if isinstance(node, ast.Assign):
        t = node.value
        if isinstance(t, (ast.Tuple, ast.List)):
            return list(t.elts)
        return [t]
    if isinstance(node, ast.keyword) and isinstance(node.value, ast.expr):
        return [node.value]
    if isinstance(node, (ast.Call, ast.Subscript)):
        return [node]
    return []


def scan_tree():
    """v1.10.0 委托 _scan_all()——判据本体在 _scan_file（自本版两线逐字移植）。"""
    return _scan_all()[0]


def _scan_file(fp, rx):
    """v1.10.0 合并单元：原 scan_tree（判据①③）+ scan_raw_tilde（判据④）对单文件的
    全部判定——一文件一读+**一次** ast.parse（原 scan_tree 内第二次 parse 已废）。
    ⛔ 判定逻辑逐字移植自 v1.9.0，只改命中归属容器（th=①③ / rh=④），不改任何判据强度。"""
    th, rh = [], []
    try:
        src = open(fp, encoding="utf-8", errors="replace").read()
    except OSError:
        return th, rh
    lines = src.split("\n")
    try:
        parsed = ast.parse(src)
    except SyntaxError:
        th.append({"file": fp, "line": 0, "form": "syntax-error(无法求值)",
                   "path_value": "", "snippet": ""})
        return th, rh
    consts = _module_consts(parsed)
    for node in ast.walk(parsed):
        for e in _candidate_exprs(node):
            got = _eval_path_expr(e, consts)
            # 判据①扩 A 型（2026-10-04·Hermes 指控本件不认空参退化，指控成立）：
            #   真特征 = 只有一个实参的 os.path.join(...)（join 单参恒等返回该参，本身无意义，
            #   此族皆由「第二参被脱敏删空」造成）；⛔ 不得用「求值==HOME」当判据（那会把
            #   `HOME = os.path.expanduser("~")` 这类合法写法全误报——首版实测假红 483 处即此错）
            if isinstance(e, ast.Call) and getattr(e.func, "attr", "") == "join" and len(e.args) == 1:
                # 根因修正：_eval_path_expr 对单参 join 直接返回 None（要求≥2段），
                # 故必须先判形态、再对**内层实参**求值，否则本分支永不触发（实测首两版即如此）
                g1 = _eval_path_expr(e.args[0], consts)
                if g1 and g1[0] == HOME:
                    ln = getattr(e, "lineno", 0) or getattr(node, "lineno", 0)
                    th.append({"file": fp, "line": ln,
                               "form": "落点退化为家目录(join 仅一参·疑参数被删空)",
                               "path_value": g1[0],
                               "snippet": (lines[ln - 1].strip() if ln else "")[:120]})
                    continue
            if got and _is_home_child(got[0]):
                ln = getattr(e, "lineno", 0) or getattr(node, "lineno", 0)
                th.append({"file": fp, "line": ln,
                           "form": "落点解析到家根(%s)" % got[1],
                           "path_value": got[0],
                           "snippet": (lines[ln - 1].strip() if ln else "")[:120]})
    _doclines = set()  # v1.6.1：docstring/示例块豁免（AST 路线本就正确，文本线补齐·N2错位防假阳 QCN清尾轮实证）
    for _n in ast.walk(parsed):
        if isinstance(_n, ast.Expr) and isinstance(_n.value, ast.Constant) and isinstance(_n.value.value, str):
            _doclines.update(range(_n.value.lineno, (_n.value.end_lineno or _n.value.lineno) + 1))
    for i, l in enumerate(lines, 1):
        m = rx.search(l)
        if m and i not in _doclines and not l.lstrip().startswith("#"):  # v1.9.0 历史注释非fs落点
            th.append({"file": fp, "line": i, "form": "丢记忆根前缀字面量",
                       "path_value": m.group(0), "snippet": l.strip()[:120]})
    # ── 判据④（原 scan_raw_tilde 线逐字移植·v1.8.0 扩面两形态保留）──
    t = parsed
    for sub in ast.walk(t):
        if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.Div):
            for lhs, rhs in ((sub.left, sub.right), (sub.right, sub.left)):
                if (_is_home_call(lhs) and isinstance(rhs, ast.Constant)
                        and isinstance(rhs.value, str) and rhs.value.startswith("~")):
                    rh.append({"file": fp, "line": sub.lineno,
                               "form": "Path.home()拼接裸~(落家根幽灵目录~/)",
                               "path_value": rhs.value,
                               "snippet": (lines[sub.lineno - 1].strip() if sub.lineno <= len(lines) else "")[:120]})
                    break
        elif isinstance(sub, (ast.Tuple, ast.List)):
            if any(any(_is_home_call(x) for x in ast.walk(e)) for e in sub.elts):
                for e in sub.elts:
                    if (isinstance(e, ast.Constant) and isinstance(e.value, str)
                            and e.value.startswith("~")):
                        rh.append({"file": fp, "line": e.lineno,
                                   "form": "Path.home()候选元组混入裸~字符串",
                                   "path_value": e.value,
                                   "snippet": (lines[e.lineno - 1].strip() if e.lineno <= len(lines) else "")[:120]})
    raw = {}
    for n in t.body:
        if not isinstance(n, (ast.Assign, ast.AnnAssign)) or n.value is None:
            continue
        tgs = n.targets if isinstance(n, ast.Assign) else [n.target]
        names = [x.id for x in tgs if isinstance(x, ast.Name)]
        for sub in ast.walk(n.value):
            if (isinstance(sub, ast.Constant) and isinstance(sub.value, str)
                    and sub.value.startswith("~/")):
                lo = sub.lineno - 1
                hi = (sub.end_lineno or sub.lineno) - 1
                if any("expanduser" in lines[k] for k in range(max(lo - 1, 0), hi + 1) if k < len(lines)):  # v1.9.0 多行调用首行
                    continue
                for nm in names:
                    raw.setdefault(nm, (sub.value, sub.lineno))
    if raw:
        used = set()
        for n in ast.walk(t):
            if not isinstance(n, ast.Call):
                continue
            nm = getattr(n.func, "attr", None) or (n.func.id if isinstance(n.func, ast.Name) else None)
            if nm in FS_OPS:
                for sub in ast.walk(n):
                    if isinstance(sub, ast.Name) and sub.id in raw:
                        used.add(sub.id)
        for name in sorted(used):
            val, ln = raw[name]
            rh.append({"file": fp, "line": ln, "form": "裸~常量进文件系统操作(静默失败)",
                       "path_value": val,
                       "snippet": (lines[ln - 1].strip() if ln <= len(lines) else "")[:120]})
    return th, rh


def _scan_all():
    """v1.10.0 增量调度：两扫描线共用一次域遍历 + 逐文件 (mtime,size) 缓存。
    缓存=计算结果不是判据——文件一动立即重parse（T21 双向钉死）；域缩小时顺手剪除
    域外旧条目（防无界增长）。自测态 _FC_DISABLED=True 走纯直扫，⛔不碰真机缓存。"""
    fc = _file_cache()
    tree_hits, raw_hits = [], []
    rx = lost_prefix_re()
    doms = [t for t in mount_domains() if os.path.isdir(t)]
    visited = set()
    for tree in doms:
        for root, dirs, files in os.walk(tree):
            dirs[:] = [d for d in dirs if d not in SKIP_DIR]
            for fn in files:
                if not fn.endswith(".py") or fn in SELF_EXEMPT:
                    continue
                fp = os.path.join(root, fn)
                visited.add(fp)
                sig = None
                if fc is not None:
                    try:
                        stt = os.stat(fp)
                        sig = (stt.st_mtime, stt.st_size)
                    except OSError:
                        sig = None
                ent = fc.get(fp) if fc is not None else None
                if ent is not None and sig is not None and tuple(ent[:2]) == sig:
                    th, rh = ent[2], ent[3]
                else:
                    th, rh = _scan_file(fp, rx)
                    if fc is not None and sig is not None:
                        fc[fp] = [sig[0], sig[1], th, rh]
                tree_hits.extend(th)
                raw_hits.extend(rh)
    if fc is not None:
        for k in list(fc):
            if k not in visited and not any(k.startswith(d + os.sep) for d in doms):
                del fc[k]
        _file_cache_save()
    uniq, seen = [], set()
    for h in tree_hits:
        k = (h["file"], h["line"], h["form"])
        if k not in seen:
            seen.add(k)
            uniq.append(h)
    return uniq, raw_hits


FS_OPS = {"open", "exists", "isfile", "isdir", "makedirs", "join", "Path",
          "listdir", "stat", "getmtime", "read_text", "write_text"}


def _is_home_call(node):
    """v1.8.0 判据④扩面辅助：认 `X.home()` 零参调用形态（Path.home()）。"""
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "home" and not node.args)


def scan_raw_tilde():
    """v1.10.0 委托 _scan_all()——判据④本体在 _scan_file（逐字移植，含 v1.8.0 扩面注释史）。

    判据④原义存档：模块级常量值是裸 `~/...` 字符串（未经 expanduser），且该常量被
    文件系统操作引用。`open("~/x")` 不展开 ~ ⇒ FileNotFoundError ⇒ 注入/检测静默失败。
    实证：注入器 SLICES_DIR 被脱敏从绝对路径改成裸 ~/ 后，L2~L5 域切片注入静默降级约 7 小时。
    v1.8.0 扩面（台账B3）：A) `Path.home() / "~…"` 拼接 B) 候选元组混型（实证 skill_version_check.py L164）。"""
    return _scan_all()[1]


def scan_skill_links():
    """判据⑤（2026-10-04 你定底线）：Skill 源唯一=[记忆共享中心]/技能配置；
    各端 skills 目录 ⛔ 不得软链到 发布库（包内=给用户的投影）。
    实证：6 端 × 10 Skill 共 60 条链进包内 ⇒ 改源不抵端，作者端跑的是投影。"""
    out = []
    pkg = os.path.join(ARCHIVE, "发布库")
    home = HOME
    import glob as _glob
    roots = set()
    for pat in (".*/skills", ".config/*/skills", "Library/Application Support/*/skills"):
        roots.update(p for p in _glob.glob(os.path.join(home, pat)) if os.path.isdir(p))
    for r in sorted(roots):
        try:
            names = sorted(os.listdir(r))
        except OSError:
            continue
        for nm in names:
            p = os.path.join(r, nm)
            if not os.path.islink(p):
                continue
            try:
                t = os.path.realpath(p)
            except OSError:
                continue
            if t.startswith(os.path.realpath(pkg) + os.sep):   # 两端都 realpath（macOS /var→/private/var 会让裸前缀假阴性）
                out.append({"file": p, "line": 0, "form": "端Skill链进包内投影(违源唯一)",
                            "path_value": t, "snippet": "%s -> %s" % (p.replace(home + os.sep, "~/"), t.replace(home + os.sep, "~/"))})
    return out


TEN = ["awaken-memory-system", "clock-loop", "daily-buddy", "good-good-study", "growth-box",
       "meta-aletheia", "shall-we-talk", "sucair", "system-logger", "triwich"]


def scan_rules_links(base_home=None, base_archive=None):
    """判据⑤·rules 面（2026-10-05 补·本卷挂账「skills 面已治·rules 面漏网」的根治腿）。

    各端 rules 常驻注入目录（~/.*/rules/*.md|.mdc）的软链必须落进档案真源。抓四种错：
      ① 断链（链在·目标不在）② 链出档案（指向端内私产=改源不抵端）
      ③ 同名跨端指向不同真源（十端共读同一文件=必同一真源）
      ④ 实体副本与「他端所链真源」同名（吃不到源更新·双源漂移）
    真源名集**由链的落点自推**（⛔不写死档案目录清单——写死=下一处新域必漏，
    与本卷判据③b 影子树同病根）。
    ⛔ 不判端专属实体（core-identity／cross-end-guard／doenglingz-core 按 AGENTS.md
       是端专属合法实体·不同名于档案真源即不入报）。
    返回 (hits, strict_only)：strict_only=断链类，属他端资产，默认显形不判红。"""
    home = base_home or HOME
    arc = os.path.realpath(base_archive or ARCHIVE)
    import glob as _glob
    roots = [p for p in _glob.glob(os.path.join(home, ".*/rules")) if os.path.isdir(p)]
    links, ents = {}, []
    for r in roots:
        for nm in sorted(os.listdir(r)):
            if not nm.endswith((".md", ".mdc")):
                continue
            p = os.path.join(r, nm)
            if os.path.islink(p):
                links[p] = nm
            else:
                ents.append((p, nm))
    hits, strict = [], []
    targets = {}
    for p, nm in links.items():
        rp = os.path.realpath(p)
        rec = {"file": p, "line": 0, "path_value": rp,
               "snippet": "%s -> %s" % (p.replace(home + os.sep, "~/"), rp.replace(home + os.sep, "~/"))}
        if not os.path.exists(rp):
            rec["form"] = "rules链断目标缺失(他端资产·默认显形)"
            strict.append(rec)
        elif not rp.startswith(arc + os.sep):
            rec["form"] = "rules链出档案真源(违源唯一)"
            hits.append(rec)
        else:
            targets.setdefault(nm, set()).add(rp)
    for nm, s in sorted(targets.items()):          # ③ 同名多真源
        if len(s) > 1:
            hits.append({"file": "rules/" + nm, "line": 0, "form": "rules同名跨端指向不同真源",
                         "path_value": " | ".join(sorted(s)), "snippet": nm + " ×" + str(len(s))})
    canon = set(targets)                            # ④ 实体副本撞真源名
    # v1.9.0 端实体化白名单（2026-10-07 你定端哲学：本端系统文件本端实体化·不做软链·
    #   源更新吸收改由本端主动回流记账。Qoder CN 两件套合法实体，不判副本病）
    MATERIALIZED_OK = {".qoder-cn/rules/core-soul.md", ".qoder-cn/rules/core-user.md", ".qoder/rules/core-soul.md", ".qoder/rules/core-user.md"}
    for p, nm in ents:
        if p.replace(home + os.sep, "~/") in MATERIALIZED_OK or p[len(home) + 1:] in MATERIALIZED_OK:
            continue
        if nm in canon:
            hits.append({"file": p, "line": 0, "form": "rules实体副本与档案真源同名(吃不到源更新)",
                         "path_value": nm, "snippet": p.replace(home + os.sep, "~/")})
    return hits, strict


def scan_ten_link_shape():
    """判据⑤扩面（2026-10-04 皮叔令「只管我这 10 个，软链一定做好」）：
    这 10 个自有 Skill 在任何端的形态必须是指向 技能配置 的软链。
    抓三种错：实体副本（吃不到源更新）／断链／指向非源（含链进发布库）。
    ⛔ 不抓"某端少装了几个"——数量是端的选择，不是形态错。"""
    out = []
    src_root = os.path.join(ARCHIVE, "技能配置")
    import glob as _glob
    roots = set()
    for pat in (".*/skills", ".config/*/skills", "Library/Application Support/*/skills"):
        roots.update(d for d in _glob.glob(os.path.join(HOME, pat)) if os.path.isdir(d))
    for r in sorted(roots):
        for nm in TEN:
            p = os.path.join(r, nm)
            src = os.path.join(src_root, nm)
            if not os.path.lexists(p) or not os.path.isdir(src):
                continue
            if os.path.islink(p):
                tgt = os.path.realpath(p)
                if not os.path.exists(p):
                    kind = "端Skill断链(真源已改名或删除)"
                elif tgt != os.path.realpath(src):
                    kind = "端Skill未指向真源"
                else:
                    continue
                out.append({"file": p, "line": 0, "form": kind, "path_value": os.readlink(p),
                            "snippet": "%s -> %s" % (p.replace(HOME + os.sep, "~/"), os.readlink(p))})
            else:
                out.append({"file": p, "line": 0, "form": "端Skill是实体副本(吃不到源更新)",
                            "path_value": p, "snippet": "非软链·实体目录：" + p.replace(HOME + os.sep, "~/")})
    return out


def _ghost_stat(p):
    n, newest = 0, 0.0
    for sub, _, fs in os.walk(p):
        n += len(fs)
        for f in fs:
            try:
                newest = max(newest, os.path.getmtime(os.path.join(sub, f)))
            except OSError:
                pass
    return n, (time.strftime("%Y-%m-%d %H:%M", time.localtime(newest)) if newest else "-")


def ghost_containers():
    """判据②b 受检容器集 = `$HOME` ∪ `archive_root` 直系子目录（隐藏项/软链/备份库子树除外）。

    为何限定"直系一层"：全深度 find 实测 50.7s（个人AI档案+~/.qoder-cn+Library），Stop 钩子
    60s 预算直接被击杀（同 v1.10.0 冷扫被杀案同根）；而病灶形态就是"容器直系冒出同名目录"
    （发布库/记忆琥珀），包内合法面天然在 references/ 深两层→容器集本身即豁免，⛔不需白名单。"""
    out = [HOME]
    vault = os.path.join(ARCHIVE, VAULT_NAME)
    try:
        children = sorted(os.listdir(ARCHIVE))
    except OSError:
        return out
    for n in children:
        if n.startswith("."):
            continue
        p = os.path.join(ARCHIVE, n)
        if not os.path.isdir(p) or os.path.islink(p) or p == vault:
            continue
        out.append(p)
    return out


def ghost_ledger():
    """已认账存量：{"ghosts": {abs_path: {reason,date,source}}, "residue_files": [abs_path...]}。
    台账缺失/坏档 ⇒ 返回空集 = 全部按新增判红（fail-closed，⛔拿读不到当无债）。"""
    try:
        d = json.load(open(GHOST_LEDGER, encoding="utf-8"))
        return set(d.get("ghosts") or {}), set(d.get("residue_files") or [])
    except (OSError, ValueError):
        return set(), set()


def scan_ghost_dirs():
    acked, _ = ghost_ledger()
    out = []
    for name in sorted(archive_child_names()):
        p = os.path.join(HOME, name)
        if os.path.islink(p) or not os.path.isdir(p):
            continue
        n, newest = _ghost_stat(p)
        out.append({"name": name, "path": p, "files": n, "newest": newest,
                    "leg": "②a家根", "ack": p in acked})
    # ②b 容器档：真源唯一名在"容器直系层"出现平级副本
    vault = os.path.join(ARCHIVE, VAULT_NAME)
    for c in ghost_containers():
        for name in UNIQUE_ROOT_NAMES:
            p = os.path.join(c, name)
            if p == vault or p in {g["path"] for g in out}:
                continue                        # 真源自身 / ②a 已计——⛔重复计账
            if os.path.islink(p) or not os.path.isdir(p):
                continue
            n, newest = _ghost_stat(p)
            out.append({"name": name, "path": p, "files": n, "newest": newest,
                        "leg": "②b容器直系同名", "ack": p in acked})
    return out


def fingerprint():
    """域内 .py 最大 mtime + 幽灵目录集合 的廉价指纹（纯 stat，不 AST 求值）。
    写盘必改 mtime ⇒ 任何源码变更都会翻转指纹；无变更 ⇒ 复用缓存判定，
    把每轮 Stop 的 31s AST 全扫降到 stat 级（成本随愿景②收敛）。"""
    mx = 0.0
    doms = mount_domains()
    for tree in doms:
        for root, dirs, files in os.walk(tree):
            dirs[:] = [d for d in dirs if d not in SKIP_DIR]
            for fn in files:
                if fn.endswith(".py"):
                    try:
                        mx = max(mx, os.stat(os.path.join(root, fn)).st_mtime)
                    except OSError:
                        pass
    import hashlib
    # 版本入指纹（2026-10-05 实测：v1.6→v1.7 加了 rules 面，旧缓存无新键 ⇒ 消费侧 KeyError，
    #  而指纹只看 mtime+幽灵名集，判据改版它认不出来）
    # v1.13.0：认账台账 mtime 入指纹——只认账不改码时旧缓存必须失效（否则新幽灵沿用旧判定=假绿）
    # v1.13.0：域集合入指纹——挂载源扩面（如新增 stop_chain_manifest）时，若新域内 .py 全比
    #  既有最大 mtime 旧，旧口径指纹不变 ⇒ 沿用"域还没扫"的缓存判定＝假绿（判据未随对象演化复发）
    try:
        lg = os.path.getmtime(GHOST_LEDGER)
    except OSError:
        lg = 0.0
    dom_hash = hashlib.sha256("|".join(sorted(doms)).encode()).hexdigest()[:12]
    key = "v%s|%.6f|%.6f|%s|%s" % (__version__, mx, lg, dom_hash,
                                ",".join("%s%s" % (g["name"], "" if g.get("ack") else "#")
                                         for g in sorted(scan_ghost_dirs(),
                                                         key=lambda x: x["path"])))
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def verdict_cached():
    """有指纹缓存则复用，避免每轮全量 AST 扫描（缓存仅存判定摘要，不改判据强度）。"""
    fp = fingerprint()
    try:
        c = json.load(open(CACHE, encoding="utf-8"))
        if c.get("fp") == fp and isinstance(c.get("verdict"), dict):
            v = dict(c["verdict"])
            v["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
            v["cached"] = True
            return v
    except (OSError, ValueError):
        pass
    v = verdict()
    v["cached"] = False
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        slim = {k: v[k] for k in v if k not in ("cached", "ts")}   # 排除法（白名单=新键必漏·同族病）
        json.dump({"fp": fp, "verdict": slim}, open(CACHE, "w", encoding="utf-8"))
    except OSError:
        pass
    return v


def verdict():
    rules_hits, rules_soft = scan_rules_links()
    hits = (scan_tree() + scan_raw_tilde() + scan_skill_links() + scan_ten_link_shape()
            + rules_hits + (rules_soft if RULES_STRICT else []))
    ghosts = scan_ghost_dirs()
    _acked, base_files = ghost_ledger()
    ghost_new = [g for g in ghosts if not g.get("ack")]
    # 残留按**文件集**分新增/存量（⛔只钉总数：总数不变但换了件=盲区；行号会随编辑漂移故不进 key）
    new_files = sorted({h["file"] for h in hits} - base_files)
    return {"version": __version__, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "archive_root": ARCHIVE, "residue_hits": len(hits),
            "residue_files": len({h["file"] for h in hits}), "residue_new_files": len(new_files),
            "residue_new_list": new_files,
            "ghost_dirs": len(ghosts), "ghost_new": len(ghost_new), "ghost_new_detail": ghost_new,
            "ledger_present": os.path.isfile(GHOST_LEDGER), "ghost_ledger": GHOST_LEDGER,
            "rules_surface": {"hits": len(rules_hits), "advisory_breaks": len(rules_soft),
                              "strict": bool(RULES_STRICT)},
            "detail": hits, "ghost_detail": ghosts,
            "advisory_detail": [] if RULES_STRICT else rules_soft,
            "rc": 1 if (ghost_new or new_files) else 0}


def _spawn_refresh():
    """v1.11.0 后台计算体派发 + 互斥锁（多会话并行不叠加重复全量扫描）。
    锁语义：存在=有活在场→跳过；>600s=死锁（持有者被击杀）→可重派；
    --refresh 收尾自清。⛔不是"片段+合并+锁"（铁律-014②禁的是写路径合并）——
    这里缓存文件唯一写者=计算体本身，锁只做计算去重，不碰数据合并。"""
    lock = CACHE2 + ".lock"
    try:
        if os.path.exists(lock):
            if time.time() - os.path.getmtime(lock) < 600:
                return
            try:
                os.remove(lock)
            except OSError:
                pass
        with open(lock, "w") as _f:
            _f.write(str(os.getpid()))
        subprocess.Popen([sys.executable, os.path.realpath(__file__), "--refresh"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def _advisory_once(line):
    """Stop 语境降噪（v1.13.0）：纯 ⚪[rules面·显形不判红] 行且集合与上次已显形一致 ⇒ 静默。
    理由：advisory 是他端 rules 软链状态，本机改不了也不代定红；每轮重复刷屏与「413 处存量
    残留每轮报」是同一种狼来了病（见头注报警口径）。含 ⚠️（真报警/台账缺失）的行一律放行。
    ⛔ 不动 hook_line 的纯函数性——落盘只在本函数（由 --hook 分支调用），自测可直接验三态。"""
    if not line or "⚠️" in line:
        return line
    import hashlib
    stamp = hashlib.sha256(line.encode()).hexdigest()[:16]
    sp = globals()["CACHE"] + ".advisory"
    try:
        if open(sp, encoding="utf-8").read().strip() == stamp:
            return ""
    except OSError:
        pass
    try:
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        with open(sp, "w", encoding="utf-8") as f:
            f.write(stamp)
    except OSError:
        pass
    return line


def hook_line():
    """v1.11.0 纯函数：由最近一次判定缓存生成 Stop 单行（可测无副作用）。
    三态：rc≠0→⚠️行+滞后龄；rc=0 且有 advisory→⚪行；无缓存/异常→''（静默·
    后台正在首算，下回合可见——ups_aggregator 交付留痕协议：沉默可查不谎称）。"""
    try:
        c = json.load(open(CACHE, encoding="utf-8"))
        v = c.get("verdict")
    except (OSError, ValueError):
        return ""
    if not isinstance(v, dict):
        return ""
    try:
        age_min = int((time.time() - os.path.getmtime(CACHE)) / 60)
    except OSError:
        age_min = -1
    out = []
    if v.get("advisory_detail"):
        home_pfx = HOME + os.sep
        out.append("⚪[rules面·显形不判红] %d 条断链（⛔不代他端定红·翻硬请 --rules-strict）：%s"
                   % (len(v["advisory_detail"]),
                      ", ".join(h["file"].replace(home_pfx, "~/") for h in v["advisory_detail"][:3])))
    if v.get("rc"):
        gn = v.get("ghost_new_detail")
        if gn is None:      # 旧判定/夹具判定无该键 ⇒ 从 ghost_detail 现推，⛔把"读不到"当"没有新增"
            gn = [d for d in (v.get("ghost_detail") or []) if not d.get("ack")]
        line = "⚠️[落点真值守卫 v%s] 🔴新增未认账幽灵%d个" % (v.get("version", "?"), len(gn))
        if gn:
            home_pfx = HOME + os.sep
            # .get 兜底：旧缓存判定/夹具判定可能只有 name（⛔键缺失不该把报警腿炸掉）
            line += "｜%s" % " ".join(
                "%s(%s文件·%s·%s)" % (str(g.get("path") or g.get("name") or "?").replace(home_pfx, "~/"),
                                      g.get("files", "?"), g.get("newest", "-"), g.get("leg", ""))
                for g in gn[:4])
        if v.get("residue_new_files"):
            line += "｜新增残留文件%d件（首件 %s）" % (
                v["residue_new_files"],
                os.path.basename((v.get("residue_new_list") or [""])[0]))
        line += "｜存量 残留%s处/%s件·认账幽灵%s个｜判定滞后 %d 分钟（后台刷新中·非本轮全量）" % (
            v.get("residue_hits", 0), v.get("residue_files", 0),
            v.get("ghost_dirs", 0) - len(gn), age_min)
        out.append(line)
    elif not v.get("ledger_present", True):
        out.append("⚠️[落点真值守卫 v%s] 认账台账缺失（%s）⇒ 幽灵一律按新增计，先 --show 核对再 --ack"
                   % (v.get("version", "?"), GHOST_LEDGER.replace(HOME + os.sep, "~/")))
    return "\n".join(out)


def self_test():
    """双向验证：正例必绿 + 三类负例必红 + 变异体（短路不变量后 T3 应消失=判据真在做事）。"""
    import shutil
    import tempfile
    base = os.path.realpath(tempfile.mkdtemp(prefix="pltg-"))
    global HOME, ARCHIVE, LIVE_TREES, SETTINGS_CANDIDATES, STOP_MANIFESTS, GHOST_LEDGER
    backup = (HOME, ARCHIVE, LIVE_TREES, SETTINGS_CANDIDATES, STOP_MANIFESTS, GHOST_LEDGER)
    fake_home = os.path.join(base, "home")
    fake_arc = os.path.join(fake_home, "[记忆共享中心]")
    center = os.path.join(fake_arc, "脚本中心")
    os.makedirs(os.path.join(center, "logs", "runtime"), exist_ok=True)
    # ⚠️ 必须连环境变量 HOME 一起重定向：os.path.expanduser("~") 走的是进程 HOME，
    #    只改模块变量会让夹具自己骗自己（T3 首跑假阴性即此因·自测验的是真求值链）
    _old_env_home = os.environ.get("HOME")
    os.environ["HOME"] = fake_home
    HOME, ARCHIVE, LIVE_TREES = fake_home, fake_arc, [center]
    SETTINGS_CANDIDATES = []
    STOP_MANIFESTS = []   # v1.13.0：⛔不清空则 mount_domains 把真机清单目录拉进沙箱＝自测扫实盘（超时+污染判据域）
    globals()["_FC_DISABLED"] = True   # v1.10.0：自测走纯直扫，⛔不碰真机 filecache
    ok = 0
    FIXT = "[记忆共享中心]/脚本中心/_absent_x"   # v1.10.0夹具腐烂修复：裸字面量（原被 expanduser 提前展开=判据④夹具永不可能红·T6假阴）
    results = []
    try:
        def write(rel, text):
            p = os.path.join(center, rel)
            os.makedirs(os.path.dirname(p) or center, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)

        write("good/a.py", 'LEDGER = os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "脚本中心", "logs", "runtime", "x.jsonl")\n')  # v1.10.0正例改正形（原内容与T2负例逐字相同=永红）
        n1 = len([h for h in scan_tree() if h["file"].endswith("good/a.py")])
        results.append(("T1 正例·合法落点零命中", n1 == 0, "命中%d" % n1))

        # 🔴 病灶字面量必须**运行时拼装**（2026-12-20 实测夹具腐烂）：净化/脱敏管线会把源码里的
        # `~/脚本中心/` 就地补成 `[记忆共享中心]/脚本中心/`（合法形态），T2/T3/T21 三条负例从此恒绿
        # ——HEAD 版自测 27/31（命中0），而该件从未被任何端挂载、聚合体检又因 203s 超时被击杀，
        # 所以"牙掉了"三年没人看见。拼接形让管线正则匹配不到，夹具随源码自愈。
        _lost = "~/" + "脚本中心/logs/runtime/x.jsonl"
        _ghost_b = "~/" + "脚本中心"
        write("bad_a.py", 'LEDGER = os.path.expanduser("' + _lost + '")\n')
        n2 = len([h for h in scan_tree() if h["file"].endswith("bad_a.py")])
        results.append(("T2 负例·丢前缀字面量必红", n2 >= 1, "命中%d" % n2))

        write("bad_b.py", 'OUT_DIR = os.path.join(os.path.expanduser("~"), '
                          'os.path.expanduser("' + _ghost_b + '"), "logs", "runtime")\n')
        n3 = len([h for h in scan_tree() if h["file"].endswith("bad_b.py")
                  and h["form"].startswith("落点解析到家根")])
        results.append(("T3 负例·双expanduser到家根必红", n3 >= 1, "命中%d" % n3))

        os.makedirs(os.path.join(fake_home, "脚本中心", "logs"), exist_ok=True)
        with open(os.path.join(fake_home, "脚本中心", "logs", "x.log"), "w") as f:
            f.write("1")
        g = scan_ghost_dirs()
        results.append(("T4 负例·家根幽灵目录必红", any(d["name"] == "脚本中心" for d in g),
                        "检出%d" % len(g)))

        # ── v1.13.0 判据②b 容器直系同名幽灵（发布库/记忆琥珀 案形态）──
        globals()["GHOST_LEDGER"] = os.path.join(base, "幽灵认账台账.json")   # ⛔不读真宿主台账
        pub = os.path.join(fake_arc, "发布库")
        ghost = os.path.join(pub, "记忆琥珀")
        os.makedirs(os.path.join(ghost, "隔离夹具"), exist_ok=True)
        open(os.path.join(ghost, "隔离夹具", "x.txt"), "w").write("1")
        # 合法面同批建：包内 references 深两层 + 备份库内部同名
        os.makedirs(os.path.join(pub, "五层记忆系统", "pkg", "references", "记忆琥珀"), exist_ok=True)
        os.makedirs(os.path.join(fake_arc, "记忆琥珀", "记忆琥珀"), exist_ok=True)
        g2 = scan_ghost_dirs()
        hit = [d for d in g2 if d["path"] == ghost]
        results.append(("T27 负例·容器直系同名幽灵必红(②b)", len(hit) == 1 and hit[0]["leg"].startswith("②b"),
                        "命中%s" % ([d["leg"] for d in hit],)))
        deep = os.path.join(pub, "五层记忆系统", "pkg", "references", "记忆琥珀")
        invault = os.path.join(fake_arc, "记忆琥珀", "记忆琥珀")
        results.append(("T28 正例·包内references/备份库内部同名不误报",
                        all(d["path"] not in (deep, invault) for d in g2),
                        "检出%s" % len(g2)))
        canonical = os.path.join(fake_arc, "记忆琥珀")
        results.append(("T29 正例·真源自身不计幽灵",
                        canonical not in {d["path"] for d in g2}, "幽灵集=%s" % len(g2)))
        with open(globals()["GHOST_LEDGER"], "w", encoding="utf-8") as f:
            json.dump({"ghosts": {os.path.realpath(ghost): {"reason": "夹具认账"}}}, f)
        g3 = scan_ghost_dirs()
        v3 = {"ghost_new_detail": [d for d in g3 if not d.get("ack")], "ghost_dirs": len(g3)}
        results.append(("T30 认账腿·台账内幽灵降为显形不判红",
                        all(d["path"] != os.path.realpath(ghost) for d in v3["ghost_new_detail"])
                        and any(d["path"] == ghost for d in g3),
                        "新增%d/总%d" % (len(v3["ghost_new_detail"]), v3["ghost_dirs"])))
        try:
            os.remove(globals()["GHOST_LEDGER"])
        except OSError:
            pass
        _oc = globals()["ghost_containers"]
        globals()["ghost_containers"] = lambda: [fake_home]          # 变异：摘掉容器档
        g4 = scan_ghost_dirs()
        globals()["ghost_containers"] = _oc
        results.append(("T31 变异体·短路②b后容器幽灵应消失(T27非恒红)",
                        all(d["path"] != ghost for d in g4), "短路后命中%d" % len(
                            [d for d in g4 if d["path"] == ghost])))

        _orig = globals()["_is_home_child"]
        globals()["_is_home_child"] = lambda p: False
        n5 = len([h for h in scan_tree() if h["file"].endswith("bad_b.py")
                  and h["form"].startswith("落点解析到家根")])
        globals()["_is_home_child"] = _orig
        results.append(("T5 变异体·短路不变量后T3判据应消失", n5 == 0, "短路后命中%d" % n5))

        # T6 负例：裸 ~/ 常量进 open ⇒ 判据④必红
        write("bad_raw.py", "SLICES = \"" + FIXT + "\"\ndef load():\n    return open(SLICES).read()\n")
        r6 = [h for h in scan_raw_tilde() if h["file"].endswith("bad_raw.py")]
        results.append(("T6 负例·裸~常量进fs操作必红", len(r6) >= 1, "命中" + str(len(r6))))
        # T7 正例：同串经 expanduser ⇒ 不误报
        write("good_raw.py", "SLICES = os.path.expanduser(\"" + FIXT + "\")\ndef load():\n    return open(SLICES).read()\n")
        r7 = [h for h in scan_raw_tilde() if h["file"].endswith("good_raw.py")]
        results.append(("T7 正例·expanduser包裹不误报", len(r7) == 0, "命中" + str(len(r7))))
        # T8 变异：短路判据④后 T6 必须消失（证明判据真在做事，非恒红）
        _o = globals()["scan_raw_tilde"]
        globals()["scan_raw_tilde"] = lambda: []
        r8 = [h for h in scan_raw_tilde() if h["file"].endswith("bad_raw.py")]
        globals()["scan_raw_tilde"] = _o
        results.append(("T8 变异体·短路判据④后T6应消失", len(r8) == 0, "短路后命中" + str(len(r8))))
        # T17-T20 判据④ v1.8 扩面双向自测：注入必红 + 撤除必绿（交接卡§三·1 验收前置）
        write("bad_concat.py", "from pathlib import Path\nP = Path.home() / \"[记忆共享中心]/工作日志/x.md\"\ndef load():\n    return P.read_text()\n")
        r17 = [h for h in scan_raw_tilde() if h["file"].endswith("bad_concat.py")]
        results.append(("T17 负例·Path.home()拼接裸~必红", len(r17) >= 1, "命中" + str(len(r17))))
        write("good_concat.py", "from pathlib import Path\nP = Path.home() / \"[记忆共享中心]/工作日志/x.md\"\ndef load():\n    return P.read_text()\n")
        r18 = [h for h in scan_raw_tilde() if h["file"].endswith("good_concat.py")]
        results.append(("T18 正例·home()合法拼接不误伤", len(r18) == 0, "命中" + str(len(r18))))
        write("bad_tuple.py", "from pathlib import Path\nCANDS = (Path.home() / \"记忆共享中心\", \"~/个人AI档案\")\ndef pick():\n    return [c for c in CANDS if c.is_dir()]\n")
        r19 = [h for h in scan_raw_tilde() if h["file"].endswith("bad_tuple.py")]
        results.append(("T19 负例·home()候选元组混入裸~必红", len(r19) >= 1, "命中" + str(len(r19))))
        for _f in ("bad_concat.py", "bad_tuple.py"):
            os.remove(os.path.join(center, _f))
        r20 = [h for h in scan_raw_tilde() if h["file"].endswith(("bad_concat.py", "bad_tuple.py"))]
        results.append(("T20 双向·撤除注入文件后命中必消失", len(r20) == 0, "残余" + str(len(r20))))
        # T9 负例：端 Skill 软链进 发布库 ⇒ 判据⑤必红（夹具自造一条假链）
        pkgf = os.path.join(fake_arc, "发布库", "五层记忆系统", "包", "references", "skills", "fakeskill")
        os.makedirs(pkgf, exist_ok=True)
        destroot = os.path.join(fake_home, ".fakeend", "skills")   # 须落在 ~/.*/skills 模式内
        os.makedirs(destroot, exist_ok=True)
        os.symlink(pkgf, os.path.join(destroot, "fakeskill"))
        _md2 = globals()["mount_domains"]
        globals()["mount_domains"] = lambda: [os.path.dirname(destroot)]
        r9 = scan_skill_links()
        globals()["mount_domains"] = _md2
        results.append(("T9 负例·端Skill链进包内必红", any("fakeskill" in h["file"] for h in r9), "命中" + str(len(r9))))
        # T10 负例：10 个自有 Skill 中某端出现实体副本 ⇒ 判据⑤扩面必红
        t10 = os.path.join(fake_home, ".fakeend2", "skills", "triwich")
        os.makedirs(t10, exist_ok=True)
        open(os.path.join(t10, "SKILL.md"), "w").write("# fake")
        _sr = os.path.join(fake_arc, "技能配置", "triwich")
        os.makedirs(_sr, exist_ok=True)
        open(os.path.join(_sr, "SKILL.md"), "w").write("# src")
        r10 = [h for h in scan_ten_link_shape() if h["file"] == t10]
        results.append(("T10 负例·自有Skill实体副本必红", len(r10) >= 1, "命中" + str(len(r10))))
        # T11 出厂自检·A 型空参退化必红（求值器自证；2026-10-04 Hermes 指控本件判据①不认 A 型，实测成立）
        a11 = os.path.join(center, "probe_typeA.py")   # 探针须在 LIVE_TREES 内，否则 scan_tree 走不到（首版放 base ⇒ 假阴性）
        open(a11, "w", encoding="utf-8").write("REPO = os.path.join(os.path.expanduser(\"~\"), )\nopen(REPO + \"/x.log\", \"a\")\n")
        n11 = len([h for h in scan_tree() if h["file"] == a11])  # 走真判据链路，不手工调函数
        results.append(("T11 出厂自检·A型空参退化必红", n11 >= 1, "命中" + str(n11)))

        # T12-T16 判据⑤ rules 面（v1.7 新增·每种错形各一条负例 + 一条防误伤正例）
        def rules_fixture():
            rh = os.path.join(base, "rh%d" % len(results))
            ra = os.path.join(rh, "[记忆共享中心]")
            os.makedirs(os.path.join(ra, "记忆规则"), exist_ok=True)
            open(os.path.join(ra, "记忆规则", "shared.md"), "w", encoding="utf-8").write("# src")
            os.makedirs(os.path.join(rh, ".endA", "rules"), exist_ok=True)
            os.makedirs(os.path.join(rh, ".endB", "rules"), exist_ok=True)
            return rh, ra

        rh, ra = rules_fixture()          # T12 链出档案
        open(os.path.join(rh, "outside.md"), "w").write("# 私产")
        os.symlink(os.path.join(rh, "outside.md"), os.path.join(rh, ".endA", "rules", "o.md"))
        r12 = scan_rules_links(rh, ra)
        results.append(("T12 负例·rules链出档案必红",
                        any(h["form"].startswith("rules链出档案") for h in r12[0]), str(len(r12[0]))))

        rh, ra = rules_fixture()          # T13 同名跨端指向不同真源（两份都必须在档案内）
        open(os.path.join(ra, "记忆规则", "shared_alt.md"), "w", encoding="utf-8").write("# 另一份真源")
        os.symlink(os.path.join(ra, "记忆规则", "shared.md"), os.path.join(rh, ".endA", "rules", "x.md"))
        os.symlink(os.path.join(ra, "记忆规则", "shared_alt.md"), os.path.join(rh, ".endB", "rules", "x.md"))
        r13 = scan_rules_links(rh, ra)
        results.append(("T13 负例·同名跨端不同真源必红",
                        any(h["form"].startswith("rules同名跨端") for h in r13[0]), str(len(r13[0]))))

        rh, ra = rules_fixture()          # T14 实体副本撞真源名
        os.symlink(os.path.join(ra, "记忆规则", "shared.md"), os.path.join(rh, ".endA", "rules", "shared.md"))
        os.makedirs(os.path.join(rh, ".endB", "rules"), exist_ok=True)
        open(os.path.join(rh, ".endB", "rules", "shared.md"), "w").write("# 副本")
        r14 = scan_rules_links(rh, ra)
        results.append(("T14 负例·rules实体副本撞真源名必红",
                        any(h["form"].startswith("rules实体副本") for h in r14[0]), str(len(r14[0]))))

        rh, ra = rules_fixture()          # T15 断链=advisory（不判红）
        os.symlink(os.path.join(ra, "记忆规则", "gone.md"), os.path.join(rh, ".endA", "rules", "gone.md"))
        h15, s15 = scan_rules_links(rh, ra)
        results.append(("T15 负例·rules断链进advisory且不入hits（他端资产不代定红）",
                        len(s15) == 1 and len(h15) == 0, "hits%d/adv%d" % (len(h15), len(s15))))

        rh, ra = rules_fixture()          # T16 正例·全软链同真源 ⇒ 零命中（防误伤）
        for e in (".endA", ".endB"):
            os.symlink(os.path.join(ra, "记忆规则", "shared.md"),
                       os.path.join(rh, e, "rules", "shared.md"))
        h16, s16 = scan_rules_links(rh, ra)
        results.append(("T16 正例·合规 rules 面不误伤", h16 == [] and s16 == [],
                        "hits%d/adv%d" % (len(h16), len(s16))))
        # T21 v1.10.0 逐文件增量缓存·双向钉死：热扫=冷扫（缓存不假阳）+ 新注入必红
        #（缓存不吞变更=不把假绿藏进陈旧结果）。夹具 CACHE2 重定向，⛔不碰真机缓存。
        write("good_fc.py", 'LEDGER = os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "脚本中心", "logs", "runtime", "ok.jsonl")\n')
        globals()["_FC"], globals()["_FC_LOADED"] = {}, [True]
        _keep_dis21, _keep_c221 = globals()["_FC_DISABLED"], globals()["CACHE2"]
        globals()["_FC_DISABLED"], globals()["CACHE2"] = False, os.path.join(base, "fc21.json")
        try:
            _cold = [h for h in scan_tree() if h["file"].startswith(center)]
            _hot = [h for h in scan_tree() if h["file"].startswith(center)]
            _r21a = _cold == _hot
            write("bad_fc.py", 'LEDGER = os.path.expanduser("' + _lost + '")\n')
            _r21b = len([h for h in scan_tree() if h["file"].endswith("bad_fc.py")]) >= 1
        finally:
            globals()["_FC_DISABLED"], globals()["CACHE2"] = _keep_dis21, _keep_c221
            globals()["_FC"], globals()["_FC_LOADED"] = {}, [False]
        results.append(("T21 双向·冷热一致+新注入必红(增量缓存不吞变更)", _r21a and _r21b,
                        "一致=%s 注入红=%s" % (_r21a, _r21b)))
        # T22-T24 v1.11.0 hook_line 三态（纯函数直测·CACHE 夹具重定向·⛔不 spawn 真进程）
        _keep_cache = globals()["CACHE"]
        _cf = os.path.join(base, "vc.json")
        globals()["CACHE"] = _cf
        try:
            json.dump({"fp": "x", "verdict": {"version": "9.9.9", "rc": 1, "residue_hits": 3,
                       "ghost_dirs": 1, "ghost_detail": [{"name": "脚本中心"}],
                       "detail": [{"file": "/x/bad.py", "line": 9}], "advisory_detail": []}},
                      open(_cf, "w", encoding="utf-8"))
            _l22 = hook_line()
            results.append(("T22 hook_line·红判定出⚠️单行含滞后标注（不谎称本轮全量）",
                            "⚠️" in _l22 and "残留3处" in _l22 and "判定滞后" in _l22, _l22[:60]))
            json.dump({"fp": "x", "verdict": {"rc": 0, "advisory_detail": [{"file": "~/.x/rules/a.md"}]}},
                      open(_cf, "w", encoding="utf-8"))
            _l23 = hook_line()
            results.append(("T23 hook_line·绿判定+advisory 出⚪行", _l23.startswith("⚪") and "⚠️" not in _l23, _l23[:40]))
            os.remove(_cf)
            results.append(("T24 负例·无判定缓存→空串静默（首算在后台·⛔不现算不谎报）", hook_line() == "", "len=%d" % len(hook_line())))
        finally:
            globals()["CACHE"] = _keep_cache
        _nested_root = _archive_root_from(os.path.join(center, "守卫", "path_landing_truth_guard.py"))
        _flat_root = _archive_root_from(os.path.join(center, "path_landing_truth_guard.py"))
        results.append(("T25 根解析·嵌套与平铺布局都返回记忆中心",
                        _nested_root == fake_arc and _flat_root == fake_arc,
                        "nested=%s flat=%s" % (_nested_root, _flat_root)))
        results.append(("T26 自测隔离·只扫夹具不读真实宿主设置/清单",
                        mount_domains() == [center], str(mount_domains())))
        # T32（v1.13.0）：Stop 链清单形态 hooks=[{command}] 必须进判据域
        # 病根：本端 Stop 真源已从 settings.json 迁到 stop_chain_manifest.json，只认 settings 的
        #       hooks={event:[...]} 形态 ⇒ 清单挂载件全不在域内＝本件自述的「判据未随对象演化」
        mf_dir = os.path.join(fake_arc, "内容创作")
        os.makedirs(mf_dir, exist_ok=True)
        mf_script = os.path.join(mf_dir, "stop_aggregator.py")
        with open(mf_script, "w") as f:
            f.write("# fixture\n")
        mf_path = os.path.join(base, "manifest.json")
        with open(mf_path, "w", encoding="utf-8") as f:
            json.dump({"hooks": [{"command": "python3 %s --hook" % mf_script}]}, f)
        STOP_MANIFESTS = [mf_path]
        t32 = mount_domains()
        results.append(("T32 清单形态hooks=[{command}]的挂载件进判据域",
                        t32 == sorted([center, mf_dir]), str(t32)))
        STOP_MANIFESTS = []
        # T34（v1.13.0）：Stop 降噪——advisory 存量行只显形一次；含 ⚠️ 的真报警永不被降噪吞掉
        _cache_keep = globals()["CACHE"]
        globals()["CACHE"] = os.path.join(base, "t34", "cache.json")   # ⛔不写真机 stamp
        try:
            adv = "⚪[rules面·显形不判红] 2 条断链：a, b"
            a1 = _advisory_once(adv)
            a2 = _advisory_once(adv)
            a3 = _advisory_once(adv + ", c")
            red = "⚠️[落点真值守卫 v9] 🔴新增未认账幽灵1个｜x"
            a4 = _advisory_once(red)
            a5 = _advisory_once(red)
            results.append(("T34 Stop降噪·advisory同集只显形一次且⚠️行不受影响",
                            a1 == adv and a2 == "" and a3 != "" and a4 == red and a5 == red,
                            "1st=%s 2nd=%r 3rd=%s 红=%s 红2=%s" % (a1 == adv, a2, a3 != "", a4 == red, a5 == red)))
        finally:
            globals()["CACHE"] = _cache_keep
        # T33（v1.13.0）：域扩面必翻转指纹——负例＝新域内 .py 的 mtime 全比既有最大 mtime 旧
        # （旧口径 key 只含 version+最大mtime+幽灵名集，此情形指纹不变 ⇒ 沿用"新域没扫"的缓存=假绿）
        old_dir = os.path.join(fake_arc, "老域")
        os.makedirs(old_dir, exist_ok=True)
        old_script = os.path.join(old_dir, "old_hook.py")
        with open(old_script, "w") as f:
            f.write("# fixture\n")
        ancient = time.time() - 3600 * 24 * 365
        os.utime(old_script, (ancient, ancient))
        os.utime(old_dir, (ancient, ancient))
        mf2 = os.path.join(base, "manifest2.json")
        with open(mf2, "w", encoding="utf-8") as f:
            json.dump({"hooks": [{"command": "python3 %s" % old_script}]}, f)
        _fp_before = fingerprint()
        STOP_MANIFESTS = [mf2]
        _fp_after = fingerprint()
        STOP_MANIFESTS = []
        results.append(("T33 域扩面翻转指纹（新域内全是老 mtime 也不能沿用缓存）",
                        _fp_before != _fp_after, "%s -> %s" % (_fp_before, _fp_after)))
        for name, passed, info in results:
            print("%s %s (%s)" % ("✅" if passed else "❌", name, info))
            ok += 1 if passed else 0
    finally:
        HOME, ARCHIVE, LIVE_TREES, SETTINGS_CANDIDATES, STOP_MANIFESTS, GHOST_LEDGER = backup
        globals()["_FC_DISABLED"] = False
        if _old_env_home is not None:
            os.environ["HOME"] = _old_env_home
        else:
            os.environ.pop("HOME", None)
        shutil.rmtree(base, ignore_errors=True)
    total = len(results)      # 分母取自实收夹具（原写死 total=11·加例即假红·2026-10-05 实测）
    print("自测 %d/%d" % (ok, total))
    return 0 if ok == total else 1


def _log(v):
    """留痕：任何模式（含 --report）都必须落一行——上一版 --report 提前 return 导致
    正凭证缺失，验收讫时只能靠宿主日志反推（2026-10-04 实测误判一次）。"""
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": v["ts"], "residue": v["residue_hits"],
                                "ghost": v["ghost_dirs"], "rc": v["rc"],
                                "cached": v.get("cached", False)}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def write_ledger(argv):
    """认账写入腿（v1.13.0）：把**存量债**登记为已认账，使 Stop 钩只对新冒出的东西叫。
    ⛔自动认账=判据自己给自己开门（fail-open）——必须显式调用且留 reason/date/source 字据。
    原子写：temp + os.replace 同目录 rename（承 v1.10.1 撕裂教训）。"""
    def _arg(flag):
        return argv[argv.index(flag) + 1] if flag in argv and len(argv) > argv.index(flag) + 1 else ""
    try:
        d = json.load(open(GHOST_LEDGER, encoding="utf-8"))
        if not isinstance(d, dict):
            raise ValueError
    except (OSError, ValueError):
        d = {"_doc": "落点真值守卫·存量认账台账（幽灵按路径/残留按文件）。⛔不落缓存——"
                     "清缓存即丢认账=假红。判据本体见 path_landing_truth_guard.py 判据②/③。",
             "ghosts": {}, "residue_files": []}
    now = time.strftime("%Y-%m-%d %H:%M")
    src = _arg("--src") or "Qoder Desktop"
    reason = _arg("--reason") or "（未填理由）"
    added = []
    for tok in argv:
        if tok.startswith("--ack-ghost="):
            p = os.path.realpath(os.path.expanduser(tok.split("=", 1)[1]))
            d.setdefault("ghosts", {})[p] = {"reason": reason, "date": now, "source": src}
            added.append(p)
    if "--ack-ghost" in argv:
        p = os.path.realpath(os.path.expanduser(_arg("--ack-ghost")))
        d.setdefault("ghosts", {})[p] = {"reason": reason, "date": now, "source": src}
        added.append(p)
    if "--seed-residue-baseline" in argv:
        v = verdict()
        d["residue_files"] = sorted({h["file"] for h in v["detail"]})
        d["residue_seeded"] = {"count_files": len(d["residue_files"]),
                               "hits": v["residue_hits"], "date": now, "source": src,
                               "reason": reason}
        added.append("residue_files×%d" % len(d["residue_files"]))
    if not added:
        print("用法：--ack-ghost <绝对路径> --reason \"...\" [--src 端名] | --seed-residue-baseline --reason \"...\"")
        return 1
    tmp = GHOST_LEDGER + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, GHOST_LEDGER)
    print("✅ 认账已落 %s ｜ 本次登记：%s ｜ 台账现有 幽灵%d 残留文件%d"
          % (GHOST_LEDGER.replace(HOME + os.sep, "~/"), " ".join(added),
             len(d.get("ghosts") or {}), len(d.get("residue_files") or [])))
    return 0


def main(argv):
    global RULES_STRICT
    RULES_STRICT = "--rules-strict" in argv
    if "--self-test" in argv:
        return self_test()
    if "--hook" in argv:            # v1.11.0 Stop 到达腿：零计算
        _spawn_refresh()
        line = _advisory_once(hook_line())   # v1.13.0：advisory 存量未变不再每轮刷
        if line:
            print(line)
        return 0
    if "--refresh" in argv:         # 计算体（--hook 的 spawn 目标·也可独立跑）
        v = verdict_cached()
        _log(v)
        try:
            os.remove(CACHE2 + ".lock")
        except OSError:
            pass
        return 0
    if "--show-ledger" in argv:      # v1.13.0 认账台账只读腿（⛔不进全量扫描·账本人人可查）
        try:
            print(open(GHOST_LEDGER, encoding="utf-8").read())
        except OSError:
            print("台账缺失：%s（存量认账走 --ack-ghost / --seed-residue-baseline）" % GHOST_LEDGER)
        return 0
    if "--ack-ghost" in argv or "--seed-residue-baseline" in argv:
        return write_ledger(argv)
    v = verdict_cached()
    if "--json" in argv:
        print(json.dumps(v, ensure_ascii=False))
    elif "--report" in argv:
        _log(v)
        if v.get("advisory_detail"):
            print("⚪[rules面·显形不判红] %d 条断链（⛔不代他端定红·翻硬请 --rules-strict）：%s"
                  % (len(v.get("advisory_detail", [])),
                     ", ".join(h["file"].replace(HOME + os.sep, "~/") for h in v.get("advisory_detail", [])[:3])))
        if v["rc"] == 0:
            print("🟢[落点真值守卫 v%s] 新增幽灵0 / 新增残留文件0 ｜存量 残留%d处/%d件·基线外%d件·幽灵%d个(认账%d)"
                  % (v["version"], v["residue_hits"], v.get("residue_files", 0),
                     v.get("residue_new_files", 0), v["ghost_dirs"],
                     v["ghost_dirs"] - v.get("ghost_new", 0)))
            return 0
        gn = v.get("ghost_new_detail") or []
        line = "🔴[落点真值守卫 v%s] 新增未认账幽灵%d个 / 新增残留文件%d件" % (
            v["version"], len(gn), v.get("residue_new_files", 0))
        if gn:
            line += "｜幽灵 %s" % " ".join(str(g.get("path") or g.get("name")).replace(HOME + os.sep, "~/") for g in gn[:4])
        if v.get("residue_new_list"):
            line += "｜首件 %s" % v["residue_new_list"][0].replace(HOME + os.sep, "~/")
        print(line)
        # v1.13.0 修：原 `--report` 无条件 return 0 —— 报红却返绿，验收方按 rc 判定即假绿
        # （头注自称"供人跑/审计/验收"，验收恰恰读 rc；2026-12-20 活体负例首跑当场自暴）
        return v["rc"]
    else:
        print("记忆根=%s  幽灵=%d(新增%d)  残留=%d处/%d件(基线外%d)"
              % (ARCHIVE, v["ghost_dirs"], v.get("ghost_new", 0), v["residue_hits"],
                 v.get("residue_files", 0), v.get("residue_new_files", 0)))
        for g in v["ghost_detail"]:
            print("  [%s幽灵] %s  文件%s个 最新=%s  %s"
                  % ("认账" if g.get("ack") else "🔴新增",
                     str(g.get("path") or g.get("name")).replace(HOME + os.sep, "~/"),
                     g.get("files", "?"), g.get("newest", "-"), g.get("leg", "")))
        for h in v["detail"][:40]:
            print("  %-70s L%-5s %s" % (h["file"].replace(ARCHIVE + os.sep, ""),
                                        h["line"], h["form"]))
        if v["residue_hits"] > 40:
            print("  …余%d处（--json 取全量）" % (v["residue_hits"] - 40))
    _log(v)
    return v["rc"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
