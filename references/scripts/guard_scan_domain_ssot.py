#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_scan_domain_ssot.py — 守卫扫描域单一真源 + 域覆盖门禁

================================================================================
【为什么有这个件】2026-10-03·本会话「检测器自身失效」同族病第 1-4 例的根治
================================================================================

实证四例（全部同一根因：守卫各自手写扫描域，没有单一真源，漏了没人知道）：

  ① `guard_selftest_check.SCAN_ROOTS` 漏 `数字分身/{scripts,guards}`
     ⇒ 差集误报「幽灵」· 差集 79→80（补域后能看见更多真缺夹具的件）
  ② `devtools_single_source_guard` 判据④ 只扫 `live`（脚本中心）**1 个目录**
     ⇒ `数字分身/scripts` 的裸 `~/`（launchd state-bus-sync LastExitStatus=1）抓不到
  ③ 判据④ 正则只吃 `NAME = "~/…"`，**真实病灶 `os.path.join(HOME, "~/…")` 不在检测范围**
     ⇒ 长期假绿（绿 = 没人会去看 stdout）
  ④ `post_change_guard.py` L704 裸 `~/` 字符串 ⇒ 每轮在 cwd 造 `~/` 目录树（47KB）

**根因不是某一处写错，是「扫描域」这个概念散落在 8 个守卫里各写一份。**
⇒ 逐个补是打地鼠（本会话已补 2 处，仍有 6 处未知）。
⇒ 正解：**扫描域收敛到本件一个真源 + 任何守卫新增/改动扫描域必须经本件**，
         并提供 `DOMAINS` 供守卫 import（消除「各写一份」）。

--------------------------------------------------------------------------------
【本件做什么 / 不做什么】
--------------------------------------------------------------------------------
  ✅ 做：① 维护「哪些目录是守卫该管的载体」的唯一清单（DOMAINS）
          ② 对每个声明了扫描域的守卫，核它的域是否 ⊆ DOMAINS 且覆盖该管的载体
          ③ 双向夹具自测：造错必须红、合法必须绿（v1.2 起 9 例·见 self_test）
  ⛔ 不做：不改任何守卫的判据逻辑（本件只管「域」，不管「判得准不准」）
          不替守卫决定它该管哪些目录（那需要逐件判断，机械做不到 ⇒ 如实显形）

--------------------------------------------------------------------------------
【v1.1（2026-11-13·Qoder Desktop 实跑逮出并自证）】
--------------------------------------------------------------------------------
  本件是给「扫描域散落」治病的，结果它自己带着三处同族病跑了一年：
    ① 判据②④ 用「4 个目录 + 非递归 os.listdir」建分母 ⇒ `脚本中心/守卫/` 整层不可见，
       实跑「有域声明的守卫: 0 件 ✅」「0/70」。恒绿比恒红更危险：没人会去查一个绿灯。
    ② 域声明解析用「行内首个引号」正则 ⇒ 把注释里的引号串当声明，
       实跑假红「guard_selftest_check 声明了域「有自测≠有人跑」」（那是它的注释）。
    ③ 修①时第一版把分母放到全档案 walk ⇒ 分母冲到 3009、"有声明"52 件里 45 件是
       包面镜像/CI 克隆。同一缺陷在四份副本上各报一次 = 信号稀释（恒红的另一副面孔）。
  三条的同一个根因：**发现面/解析面/归属面没有被单源化，且没有反例夹具**。
  ⇒ v1.1 落法：口径（排除表+令牌）单源于 `iter_carrier_dirs`；取数范围按问题分工
    （③ 全档案找地图外，②④ 走 DOMAINS 递归看地图内）；解析改 `ast`；
    副本按 `derived_role` 分流为「只显形不判红」；夹具补 T2–T6 正反双向 + 摘牙。

--------------------------------------------------------------------------------
【v1.2（2026-11-13 同日第二轮·同一把尺子量错了命名空间）】
--------------------------------------------------------------------------------
  v1.1 修完发现面后，判据② 剩 3 处红，全部来自
  `技能配置/growth-box/scripts/stale_check.py` 的 `SCAN_DIRS = ("references",
  "scripts", "tests")`。逐条核实盘：这三个在 `[记忆共享中心]/` 下**都不存在**，
  在 `技能配置/growth-box/` 下**三个都在**——它是相对**自身 Skill 目录**的子目录清单，
  与 DOMAINS（相对 ARCHIVE 的守卫扫描域）根本不在同一个命名空间。
  ⇒ 病不在「stale_check 写错了域」，在「本件只看变量名就假定解析根」。
  ⇒ 这恰是本件头注释明令禁止的那件事（拿安装落点的尺子量守卫扫描域），反向犯了一遍。
  ⇒ v1.2 落法：按**解析根**分流（`parse_decls` → arch / local 两桶），取不到根时默认落
    严格侧；判据② 只对 arch 桶要求 ⊆ DOMAINS；local 桶只显形并进覆盖率台账
    （⛔不静默消失——静默消失=把免检做成抽屉）；夹具补 T7/T8 成对：同一个假 token
    只换解析根 ⇒ 一个必红、一个必不红，机械证明这条腿真在动。
  同日实跑又自逮第 2 例：`脚本中心/devtools_single_source_guard.py` 是指向
  `脚本中心/守卫/` 同名件的**软链** ⇒ 发现面按目录去重挡不住，同一物理件被两份路径
  各命中一次（判据② 名单出重复行、判据④ 分子分母同时虚高）。
  ⇒ 去重口径下沉到 **realpath(件)**：优先留真身，其余路径进「ⓘ 多路径命中」计数。

--------------------------------------------------------------------------------
【为什么不能复用 user_machine_fixture.RUNTIME_PATH_DIRS】
--------------------------------------------------------------------------------
  那是**安装落点**（端用户机上该有哪些目录），本件是**守卫扫描域**（本机扫描哪些）。
  ⛔ 两者混用 = 端用户机概念污染本机元层 ⇒ user_machine_fixture 已显式禁止建
  「开发工具」，理由同一。故独立成件。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import ast
import json
import os
import re
import shutil
import sys
from datetime import date

HOME = os.path.expanduser("~")
ARCHIVE = os.path.expanduser("[记忆共享中心]")
SELF = os.path.realpath(__file__)
DEVTOOLS = os.path.join(ARCHIVE, "开发工具")

# ==============================================================================
# 单一真源：守卫该管的载体目录（相对 ARCHIVE）
# ==============================================================================
# 增补纪律（⛔ 别再随手加）：
#   一个目录进这里 = 「守卫的扫描域必须覆盖它」。
#   加之前先答：① 这个目录里真的放守卫/脚本件吗？② 它是「作者侧」还是「端用户侧」？
#   端用户侧目录（脚本中心以外的落点）**不进** —— 那是 user_machine_fixture 的账。
DOMAINS = [
    "脚本中心",                              # 插件取件面（rp("devtools") 指这里）
    "开发工具",                              # 工作区/发布真源
    "数字分身/scripts",                      # ⛔ 2026-10-03 补：state-bus 等生产件住这
    "数字分身/guards",                       # ⛔ 2026-10-03 补：registry_guards 等
    "技能配置",                              # 路由家族之外的可执行件
    "自定义层/待完成工作/路由家族/scripts",    # 路由家族
    # ⛔ 2026-10-03 本件正例实跑抓到的真盲区（判据③）：
    "成就系统/scripts",                      # check_concept_achievement / check_achievements
    "记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/templates",  # _template_guard
    "发布库/五层记忆系统/存档包/脱敏门禁",     # ⛔ 2026-10-03 修正：真实位置在此
                                          #   （原写 知识库/五层记忆系统/脱敏门禁·不存在
                                          #    ⇒ 判据① 抓到「又一份漂移的账」·本件自证有效）
    # 🔴 2026-11-13 收编（判据③ 既存红的处置·非删除判据）：`可视化呈现/scripts`
    #   载有 audit_panel_metrics.py（异质重算审计·rc≠0 即报·是真检测件）。
    #   2026-10-03 那次定性「面板工具·非守卫载体」针对的是当时的目录内容，
    #   该件 2026-10-13 才落地——红不是误报，是账没跟着盘更新。收编=判据③ 归绿，
    #   ⛔不靠排除表把它藏回去（藏=假绿·与本件病灶同型）。
    "可视化呈现/scripts",
]

# 元层守卫自身的扫描域变量名（元层守卫若声明，必须 ⊆ DOMAINS）
DOMAIN_VARS = (
    "SCAN_ROOTS", "CANDIDATE_DIRS", "SCAN_DIRS", "TARGET_DIRS",
)

# ⛔ 刻意排除：这些守卫的「域」不是「守卫载体」，是它自己业务的数据面
#   （write_race_watch 扫 成长箱/*.md = 工单数据；twin_distill_watch 扫 日记目录）
DOMAIN_EXEMPT = {
    "write_race_watch.py",                  # 域=成长箱工单数据面·非守卫载体
    "twin_distill_watch.py",                # 域=日记/立场卡数据面·非守卫载体
    "shadow_ssot_guard.py",                 # 域=单一 SSOT 文件所在目录
    "doenglingz_naming_guard.py",           # 域=各端配置目录（非本档案根）
    "verifier_target_fidelity_guard.py",    # 域含 .hermes（插件运行面·非档案内载体）
    "guard_doc_consistency.py",             # 域=文档 SSOT 所在目录·判的是文档不是件
    # 🔴 2026-11-13 补两件（发现面修好后当场自证豁免表本身是残缺的）：
    #   这两个指针可达性守卫声明的域是**记忆/文档数据面**（记忆蓝图/情境层/核心层/
    #   潜意识层/Trae记忆/最伟大的我/未知未知/02-技术研究…），不是「守卫载体目录」。
    #   原豁免表是按「4 个目录 + 非递归 listdir」建的视野——恰好看不见住在
    #   `脚本中心/守卫/` 的本端件，所以表里从来没收过它们（同 DOMAIN_EXEMPT 头注释
    #   说的「表定义了但从未被用上=装饰品」是同一病的另一例）。判据口径不变，只补登记。
    "memory_pointer_reachability_guard.py",  # 域=指针可达性数据面（全档案文档）
    "rule_pointer_reachability_guard.py",    # 域=规则指针可达性数据面（同上）
}

# 发现面唯一真源（2026-11-13 根治·v1.1）：
#   病灶：判据② 与 ④ 各用一份「4 目录 + 非递归 os.listdir」建分母，
#         判据③ 用自己的 os.walk。同一件事写三份 ⇒ ②④ 永远看不见
#         `脚本中心/守卫/` 下的件（含本件要核对的 guard_selftest_check.py 本身），
#         实跑输出「有域声明的守卫: 0 件 ✅」「0/70」= **恒绿假仪器**
#         （真源 DOMAINS 里其实已含"脚本中心"，错不在真源，在核对腿看不见）。
#   正解：发现面只写一次（walk + 排除表 + 守卫名令牌），②③④ 同用一份 carriers。
#         改判据不再需要同时改三处目录口径。
#   ⛔ 原 `SCAN_GUARD_DIRS` 常量随本次改造一并删除——留着一个没有消费者的
#     目录清单，正是下一次「各写一份」的种子。
EXCLUDE_DIRS = ("__pycache__", ".git", "site-packages", ".venv",
                "记忆琥珀", "记忆蒸馏", "node_modules", "归档")
GUARD_TOKENS = ("guard", "check", "audit", "verify", "watch")


def _prune(dirnames):
    """原地裁剪走查目录（⛔归档/备份物不是活载体·口径同历史版判据③）。"""
    dirnames[:] = [x for x in dirnames
                   if x not in EXCLUDE_DIRS
                   # 🔴 2026-10-08 补两类归档/备份物（Hermes 端实证）：
                   #   ① `_archive/` 下带日期的批次归档 ② 一次性「消副本前备份」目录
                   #   两类都是**备份/归档物·非活载体**——把已废弃守卫算成盲区 = 假红。
                   and not x.startswith("_archive")
                   and not x.startswith("真源消副本前备份")
                   and not x.startswith(".")]


def iter_carrier_dirs(base):
    """base 下所有「载有守卫件」的目录 → (目录绝对路径, [守卫文件名])。
    发现面单源：判据②③④ 共用，⛔各自再写一份目录口径。"""
    for dp, dn, fn in os.walk(base):
        _prune(dn)
        guards = [f for f in sorted(fn)
                  if f.endswith((".py", ".sh"))
                  and any(t in f for t in GUARD_TOKENS)]
        if guards:
            yield dp, guards


def live_carriers():
    """域内 = DOMAINS 真源列出的作者侧载体目录（递归展开）。判据②④ 的分母。
    ⛔ 不 walk 全档案：v1.1 第一版这么干，实跑把包面镜像/CI 工作区克隆全算成活件
    （分母冲到 3009·52 件"有声明的守卫"里约 45 件是副本）——同一缺陷在源侧和四份
    副本上重复报红 = 信号稀释，与「恒红=无信号」同害。发现面盲区另有判据③ 全档案
    走查兜住，两条腿各管各的问题，不共用一个分母。"""
    seen = set()
    for d in DOMAINS:
        root = os.path.join(ARCHIVE, d)
        if not os.path.isdir(root):
            continue
        for dp, guards in iter_carrier_dirs(root):
            key = (os.path.realpath(dp), tuple(guards))
            if key in seen:
                continue
            seen.add(key)
            yield dp, guards


DERIVED_FIX = "改源侧后走正门投影 mirror-sync（⛔手改镜像/CI 克隆件）"


def derived_role(rel):
    """派生副本识别 → (角色, 修法)；None = 作者侧活件（域内·判红的那一侧）。
    口径与 shell_cjk_guard v1.1 的「包面两副面孔」同源：同一个红，修法相反。"""
    p = "/" + rel
    if "/references/" in p:
        return ("正门投影镜像", DERIVED_FIX)
    if "/blt-win-ci-" in p:
        return ("CI 工作区克隆", DERIVED_FIX)
    if p.startswith("/发布库/") and "/存档包/" in p:
        return ("冻结存档包", "存档包=发布时点快照·不追改（差异≠漂移）")
    return None


def parse_decls(path):
    """抽出守卫声明的扫描域 → (arch_decls, local_decls)，各为 [(var, literal)]。⛔ 不猜。
    v1.1：改用 ast 取赋值语句的字符串面量——原正则按「行内首个引号串」收割，
    会把注释里的引号内容当成域声明（实跑假红：guard_selftest_check 的注释
    「"有自测≠有人跑"在本体最核心的载体上整块成立」被判成它声明了域「有自测≠有人跑」）。
    口径不变：每个列表元素取**子树内首个字符串**（os.path.join(BASE,"技能配置")→"技能配置"），
    与原判据「只比首段」一致。
    v1.2：按**解析根**分流（见下方「声明的相对性」段）——变量名命中 DOMAIN_VARS 不等于
    它声明了 ARCHIVE 域；只有真拼在 ARCHIVE/绝对根上才算，拼在 `__file__` 派生根上的是
    本地子目录清单。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, ValueError):
        return [], []
    local, arch = _root_kinds(tree)
    var_scope = _var_scope(tree, local, arch)
    arch_out, local_out = [], []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        var = next((t.id for t in node.targets
                    if isinstance(t, ast.Name) and t.id in DOMAIN_VARS), None)
        if not var:
            continue
        elts = node.value.elts if isinstance(node.value, (ast.List, ast.Tuple)) \
            else [node.value]
        for elt in elts:
            lit = _first_string_literal(elt)
            if not lit:
                continue
            root = _join_root(elt)
            kind = ("local" if root is not None and root in local else
                    "arch" if root is not None and root in arch else
                    var_scope.get(var, "arch"))
            (local_out if kind == "local" else arch_out).append((var, lit))
    return arch_out, local_out


# ── 声明的**相对性**（v1.2·2026-11-13 实跑第 4 例同族病）─────────────────────────
# 病灶：本件把「变量名命中 DOMAIN_VARS」径直当成「它声明了 ARCHIVE 相对扫描域」。
#   实跑三处红全部来自 `技能配置/growth-box/scripts/stale_check.py` 的
#   `SCAN_DIRS = ("references", "scripts", "tests")`——那是**相对它自己 Skill 目录**的
#   子目录清单（同件 `SCAN_ROOT = dirname(abspath(__file__))/..`；实盘
#   `[记忆共享中心]/{references,scripts,tests}` 三个都不存在，
#   `技能配置/growth-box/{references,scripts,tests}` 三个都在）。
#   它和 DOMAINS 不在同一个命名空间，本来就不构成「各写一份扫描域」的漂移；
#   拿 ARCHIVE 的尺子量它，正是本件头注释禁止的那件事（安装落点尺子 ≠ 扫描域尺子），
#   只是这次是我自己反向犯了一遍。
# 正解：按**解析根**分类，⛔不看变量名、⛔不看 token 长相：
#   join(<ARCHIVE/绝对根>, …) 或绝对串 ⇒ ARCHIVE 域 ⇒ 必须 ⊆ DOMAINS（判据② 原判据，未放松）
#   join(<__file__ 派生根>, …)          ⇒ 本地子目录清单 ⇒ 只显形，⛔不进分母也⛔不判红
#   两种根都取不到                       ⇒ 按 ARCHIVE 处理：默认落严格侧，⛔不落「免检」侧
#                                          （否则新腿就成了藏红的抽屉）
def _mentions_name(node, name):
    return any(isinstance(s, ast.Name) and s.id == name for s in ast.walk(node))


def _is_abs_str(s):
    return s == "~" or s.startswith("~/") or s.startswith("/")


def _root_kinds(tree):
    """变量名 → 作为路径根时的归属：local（由 __file__ 派生）/ arch（绝对或 ~ 字面量）。"""
    local, arch = set(), set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        if not names:
            continue
        if _mentions_name(node.value, "__file__"):
            local.update(names)
        elif any(_is_abs_str(c.value) for c in ast.walk(node.value)
                 if isinstance(c, ast.Constant) and isinstance(c.value, str)):
            arch.update(names)
    return local, arch


def _join_root(node):
    """`os.path.join(<ROOT>, …)` → `<ROOT>` 的名字；非 join / 首参不是名字 → None。"""
    if not isinstance(node, ast.Call):
        return None
    f = node.func
    fname = f.attr if isinstance(f, ast.Attribute) else (
        f.id if isinstance(f, ast.Name) else "")
    if fname not in ("join", "joinpath") or not node.args:
        return None
    a = node.args[0]
    return a.id if isinstance(a, ast.Name) else None


def _var_scope(tree, local, arch):
    """循环拼接取证：`for x in SCAN_DIRS: os.path.join(<ROOT>, x)` ⇒ SCAN_DIRS 归 ROOT。
    只有**全部拼接点都落同一侧**才判 local；一旦出现 ARCHIVE 侧拼接就回 arch——
    原因是防「加一个装饰性循环就能免检」。"""
    loop_var = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.iter, ast.Name) \
                and node.iter.id in DOMAIN_VARS:
            for t in ast.walk(node.target):
                if isinstance(t, ast.Name):
                    loop_var[t.id] = node.iter.id
    votes = {}
    for node in ast.walk(tree):
        root = _join_root(node)
        if root is None:
            continue
        kind = "local" if root in local else ("arch" if root in arch else None)
        if kind is None:
            continue
        for n in {s.id for s in ast.walk(node) if isinstance(s, ast.Name)}:
            v = n if n in DOMAIN_VARS else loop_var.get(n)
            if v:
                votes.setdefault(v, set()).add(kind)
    return {v: ("local" if k == {"local"} else "arch") for v, k in votes.items()}


def declared_domains(path):
    """兼容口（包面旧调用形态）：只回 ARCHIVE 域声明；本地子目录清单不算。"""
    arch_decls, _ = parse_decls(path)
    return arch_decls or None


def _first_string_literal(node):
    """子树内首个字符串面量（⛔不递归取第二个——多段 join 只比首段）。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    for child in ast.iter_child_nodes(node):
        got = _first_string_literal(child)
        if got:
            return got
    return None


def normalize(d):
    """归一：ARCHIVE 绝对 → 相对；os.path.join(X, "a", "b") 的多段拼接由调用方给全。"""
    d = d.replace(ARCHIVE, "").lstrip("/")
    if d.startswith("个人AI档案/"):
        d = d[len("个人AI档案/"):]
    return d.rstrip("/")


def rel_to_archive(p):
    try:
        # v1.2（2026-12-12 WB端反馈#12 第四项·Windows 夹具定谳·见 self-test T10/T11/MUT4）：
        # 端侧口径「rel 由 / 拆分·两侧同形·判据成立」只在 POSIX 成立——本函数走
        # os.path.relpath(realpath(p), ARCHIVE)，Windows 下产出反斜杠 rel，判据③ 的
        # `rel.split("/")[0]` / `rel.startswith(d + "/")` 对反斜杠 rel 全体失效
        # ⇒ 被 DOMAINS 覆盖的目录被误报「地图外盲区」（假红·非静默）。故出口归一 POSIX 斜杠。
        # normpath 折叠 + replace 统一斜杠；POSIX 行为不变（normpath 对已归一相对路径幂等）。
        return os.path.normpath(os.path.relpath(os.path.realpath(p), ARCHIVE)).replace("\\", "/")
    except ValueError:
        return p


def audit():
    problems = []
    info = []
    derived = []

    # 发现面两份，各管一个问题（v1.1）：
    #   all_carriers  = 全档案走查 ⇒ 判据③「地图外还有没有人」（盲区）
    #   live_carriers = DOMAINS 递归 ⇒ 判据②④「地图内声明对不对 / 覆盖率分母」
    # 口径（排除表+令牌）唯一，只是取数范围按问题分工——⛔不是把同一句话写三遍。
    all_carriers = list(iter_carrier_dirs(ARCHIVE))
    carriers = list(live_carriers())

    # ── 判据①：真源里的目录必须真实存在（防空挂）───────────────────────────────
    for d in DOMAINS:
        p = os.path.join(ARCHIVE, d)
        if not os.path.isdir(p):
            problems.append("真源目录不存在：%s（DOMAINS 里有、盘上没有 ⇒ 又一份漂移的账）" % d)

    # ── 判据②＋④：一趟走完（v1.1·分母单源）──────────────────────────────────
    #   ②：声明的域必须 ⊆ DOMAINS；④：分母本身（多少守卫有声明/多少没有）。
    #   两判据同源同趟 ⇒ "有声明"在两处不可能各算一套（本件的病灶就是分母散落）。
    #   派生副本（正门镜像/CI 克隆/冻结存档包）只显形不判红——域内红一次就够，
    #   副本各自报红 = 四本账（归属律·同 shell_cjk_guard v1.1 包面两副面孔）。
    # 物理件去重（v1.2 第 2 例·本会话实跑自逮）：`脚本中心/devtools_single_source_guard.py`
    #   是指向 `脚本中心/守卫/` 同名件的软链 ⇒ 目录级去重挡不住，同一物理件被两份路径
    #   各算一次（判据② 名单出现重复行、判据④ 分子分母同时虚高）。
    #   正解：按 `realpath(件)` 去重，优先留真身，其余路径只显形计数——⛔不静默丢弃。
    picked, dup_paths = {}, []
    for dp, guards in carriers:
        for f in guards:
            fp = os.path.join(dp, f)
            rp = os.path.realpath(fp)
            if rp == SELF:
                continue
            if rp not in picked:
                picked[rp] = fp
                continue
            prev = picked[rp]
            dup_paths.append(rel_to_archive(fp))
            if fp == rp and prev != rp:      # 后见到的是真身 ⇒ 换过来，旧的降级为重复路径
                dup_paths.append(rel_to_archive(prev))
                picked[rp] = fp
    live_records = []
    for p in sorted(picked.values()):
        rel = rel_to_archive(p)
        role = derived_role(rel)
        # 域声明只在 python 语法面（.sh 不可能声明 DOMAIN_VARS）
        arch_decl, local_decl = parse_decls(p) if rel.endswith(".py") else ([], [])
        live_records.append((rel, len(arch_decl), len(local_decl), bool(role)))
        if not arch_decl and not local_decl:
            continue
        # ⛔ 豁免：域 ≠ 守卫载体 的守卫（业务数据面·见 DOMAIN_EXEMPT）
        #   ⚠️ 2026-10-03 实测实证：判据② 曾把这两件误报为「散落域」——
        #     `verifier_target_fidelity_guard` 的域含 `.hermes`（插件运行面）
        #     `shadow_ssot_guard` 的域是 `~/个人AI档案`（单一 SSOT 所在目录）
        #   ⇒ 豁免表原先只定义了**从未被用上**=装饰品，现接上。
        #     若将来某守卫名不再在表内而它真的是守卫载体，判据③ 仍会兜住。
        base_name = os.path.basename(p)
        if base_name in DOMAIN_EXEMPT or rel.split("/")[-1] in DOMAIN_EXEMPT:
            info.append((rel, len(arch_decl), "（豁免·域为业务数据面）", "exempt", bool(role)))
            continue
        if arch_decl:
            info.append((rel, len(arch_decl),
                         "" if not role else "（%s·只显形）" % role[0], "arch",
                         bool(role)))
        if local_decl:
            # v1.2：本地子目录清单——它不与 DOMAINS 同命名空间，⛔不判红；
            #   但必须显形并进覆盖率台账，⛔不静默消失（静默=本病灶的另一副面孔）。
            info.append((rel, len(local_decl),
                         "（本地子目录清单·相对件自身目录·不与 DOMAINS 对账）", "local",
                         bool(role)))
        for var, d in arch_decl:
            nd = normalize(d)
            # 多段拼接（"数字分身","scripts"）→ 只有首段可比
            if nd and nd.split("/")[0] not in {x.split("/")[0] for x in DOMAINS}:
                line = ("%s 的 %s 声明了域「%s」，不在 DOMAINS 真源内"
                        " ⇒ 扫描域散落第 N 处（本会话同族病）" % (rel, var, nd))
                if role:
                    derived.append("%s → %s" % (line, role[1]))
                else:
                    problems.append(line)

    # ── 判据③：载有**真守卫件**的目录是否都在 DOMAINS 里 ────────────────────
    #   ⚠️ 判据口径两次收紧（2026-10-03·本件自建过程实证）：
    #     v1「≥3 个可执行件就算载守卫」⇒ **判据过宽**：正例实跑抓到 6 个"盲区"，
    #        逐个定性后 **5 个不是守卫载体**（可视化呈现/scripts=面板工具·
    #        Trae记忆=记忆脚本·知识联邦引擎/scripts=引擎·QClaw记忆=migrate/distill）
    #        ⇒ 真含守卫件的只有 2 处（成就系统/scripts 2 个·templates 1 个）。
    #     v2「文件名含 guard/check/audit/verify/watch 才是守卫」⇒ **语义判据**。
    #   ⇒ 只认**语义守卫件**；工具/引擎目录不算盲区（它们另有归属）。
    # ⚠️ `发布库` **不在排除表**：它下面的 `存档包/脱敏门禁/desensitize-guard.sh`
    #   是真守卫件（判据① 已证实）——2026-10-03 一度把 发布库 整目录排除，
    #   那会让真守卫从判据③ 眼前消失（与「域收窄导致假绿」同型）。
    #   v1.1：走查/排除/令牌口径上提为 iter_carrier_dirs()；取数范围=全档案
    #   （本判据问的正是「地图外有没有人」，⛔不能只在地图内找）。
    dom_heads = {x.split("/")[0] for x in DOMAINS}
    for dp, guards in all_carriers:
        rel = rel_to_archive(dp)
        if rel in DOMAINS or rel.split("/")[0] in dom_heads:
            continue
        # 已被真源某条覆盖（含多段路径）？
        if any(rel == d or rel.startswith(d + "/") or d.startswith(rel + "/")  # rel 已 normpath+斜杠归一（rel_to_archive 出口）·两侧同形
               for d in DOMAINS):
            continue
        problems.append(
            "目录「%s」载有 %d 个守卫件（%s）但不在 DOMAINS 真源内 ⇒ 元层看不见它"
            "（要么加进真源·要么它不该有守卫件·现在两者都没说）"
            % (rel, len(guards), "、".join(guards[:3])))

    # ── 判据④：**守卫域声明的覆盖率**（2026-10-04·皮叔问「8个只扫5个·另3个为什么没做」触发）
    #   ⛔ **事实纠正**：我 2026-10-03 说的「8 个守卫只扫了 5 个」是**误导性表述**——
    #     当时只查了「声明了 DOMAIN_VARS 的」那一小撮，得 5。
    #     全盘实况：**156 件守卫**（文件名含 guard/check/audit/verify/watch），
    #     其中只有 5 件声明了扫描域 ⇒ 「另 3 个」的问法本身建立在一个错误分母上。
    #   ⇒ 本判据给出的不是「漏了几个」，而是**分母本身**：
    #     多少守卫有显式域声明 / 多少没有。没有声明的守卫，它的覆盖范围**无从核对**
    #     （它可能只读一个文件，也可能 walk 整个档案根）——这是真实的不可见面。
    #   ⇒ 处置：显形为主（⚠️），不判红。判红 = 逼所有守卫加声明 = 过度施工。
    #     但**分母要可见**——「156 个守卫里 5 个有声明」这个事实必须能被说出来。
    #   v1.1：分母换成 live_records（DOMAINS 递归·与判据② 同趟同分母）。
    #     原口径只数 4 个目录的第一层，实跑得「0/70」——分子分母同时被非递归
    #     listdir 掐死（`脚本中心/守卫/` 整层不可见），于是这条本该「显形不可见面」
    #     的判据本身成了不可见的假绿件。
    #   ⚠️ 中间态自逮：v1.1 第一版把分母放到全档案 walk，实跑「52/3009」——
    #     分母里 45/52 是包面镜像与 CI 克隆。3009 不是「作者在维护的守卫数」，
    #     拿它当分母＝把不可见面稀释成噪声。故分母=域内活件，副本另记一笔。
    all_guards = sum(1 for r in live_records if not r[3])
    with_decl = sum(1 for r in live_records if r[1] and not r[3])
    local_only = sum(1 for r in live_records if r[2] and not r[1] and not r[3])
    mirror_n = sum(1 for r in live_records if r[3])
    info.append(("__COVERAGE__", all_guards, "守卫总数"))
    info.append(("__COVERAGE__", with_decl, "有 ARCHIVE 域声明"))
    info.append(("__LOCALONLY__", local_only,
                 "只声明本地子目录清单（有范围可查·但不与 DOMAINS 同命名空间）"))
    info.append(("__MIRROR__", mirror_n, "派生副本件数（不计入分母）"))
    info.append(("__DUP__", len(dup_paths),
                 "同一物理件多路径命中（软链/域重叠·已按真身去重）"))
    if with_decl < all_guards:
        info.append(("__COVERAGE_WARN__",
                     all_guards - with_decl,
                     "守卫无 ARCHIVE 域声明 ⇒ 覆盖范围无从核对（不可见面·非漏检）"))

    return problems, info, derived



def self_test():
    """双向夹具（v1.2·8 例）：判据③ 抓盲区 + 判据② 抓散落域 + 正例不误伤 + 副本分流（T6）
    + 声明相对性（T7/T8 成对·一个必红一个必不红）+ 物理件去重（T9）。
    ⛔ 正例绿证明不了判据在跑——所以每条判据都配「故意造错必须红」的反例。"""
    if "--self-test" not in sys.argv:
        return None
    ok = fail = 0

    def verdict(label, passed, detail):
        nonlocal ok, fail
        if passed:
            ok += 1
            print("  ✅ %s" % label)
        else:
            fail += 1
            print("  ❌ %s（%s）" % (label, detail))

    # ⚠️ T1 夹具建在**档案根下**（2026-10-03 二次夹具实证）：
    #   第一版建在 `开发工具/` 下 ⇒ 被 `rel.split("/")[0] in dom_heads` 命中而跳过
    #   ⇒ 正例绿、盲区照样漏——**夹具必须放在与真实盲区同构的位置**。
    #   真实盲区形态（正例实跑抓到 6 个）：`可视化呈现/scripts` / `成就系统/scripts` 这类
    #   「顶层目录不在真源 + 它自己还有 scripts 子目录」。
    tmp = os.path.join(ARCHIVE, "_probe_盲区夹具", "scripts")
    # T2/T3/T5/T6 夹具建在 `脚本中心/守卫/` 的**下一层**（v1.1·2026-11-13 根治配套）：
    #   这是「摘牙测试」——发现面一旦退回非递归 listdir，嵌套件不可见 ⇒ 判据②
    #   抓不到 ⇒ T2 必红。同时 T3（合法域不报）防 T2 退化成恒红。
    nest = os.path.join(ARCHIVE, "脚本中心", "守卫", "_probe_域声明夹具")
    probe = os.path.join(nest, "probe_domain_guard.py")
    # T6 夹具与 T2 用**同一个假域**，只差路径里那一段 `/references/`：
    #   T2 红、T6 只显形 ⇒ 机械证明 derived_role 真在分流（⛔不是恒红也不是恒绿）。
    mirror_nest = os.path.join(ARCHIVE, "脚本中心", "守卫", "_probe_镜像夹具", "references")
    mirror_probe = os.path.join(mirror_nest, "probe_domain_guard.py")
    FAKE = "夹具假域_不在真源"
    try:
        os.makedirs(tmp, exist_ok=True)
        os.makedirs(nest, exist_ok=True)
        os.makedirs(mirror_nest, exist_ok=True)
        for i in range(3):
            with open(os.path.join(tmp, "probe_guard_%d.py" % i), "w") as fh:
                fh.write("# probe\n")

        # ── T1 判据③ 反例：不在真源的盲区目录必须被抓 ──
        probs, _, _ = audit()
        hit = [p for p in probs if "_probe_盲区夹具" in p]
        verdict("T1 判据③ 反例·盲区夹具必须判红", bool(hit), "没抓到 ⇒ 判据③ 形同虚设")

        # ── T2 判据② 反例（含发现面非递归回归检测）：嵌套件声明假域必须被抓 ──
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write('SCAN_ROOTS = [\n    "%s",\n]\n' % FAKE)
        probs, _, _ = audit()
        hit2 = [p for p in probs if "_probe_域声明夹具" in p]
        verdict("T2 判据② 反例·嵌套件散落域必须判红", bool(hit2),
                "没抓到 ⇒ 发现面看不见嵌套层（非递归回归）或判据② 空转")

        # ── T3 判据② 正例：同一位置声明合法域 ⇒ ⛔不报（防 T2 恒红化）──
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write('SCAN_ROOTS = [\n    "技能配置",\n]\n')
        probs, rows, _ = audit()
        hit3 = [p for p in probs if "_probe_域声明夹具" in p]
        seen = [r[0] for r in rows if "_probe_域声明夹具" in str(r[0])]
        verdict("T3 判据② 正例·合法域不误伤且被认出",
                (not hit3) and bool(seen),
                "报错=%s / 在案=%s" % (hit3[:1], seen))

        # ── T4 分母非恒真：嵌套层真件必须进入判据② 视线 ──
        #   病根实证：改造前本件实跑「有域声明的守卫: 0 件 ✅」——真源里明明有
        #   声明了 SCAN_ROOTS 的守卫，0 件只可能是核对腿看不见，不是它们没写。
        nested_decl = [r for r in rows if str(r[0]).count("/") >= 2
                       and "_probe_" not in str(r[0])]
        verdict("T4 发现面·声明域守卫含嵌套层件（非 0 件）",
                bool(nested_decl), "有域声明的守卫全在 0 层 ⇒ 分母又瞎了")

        # ── T5 解析器反例：注释里的引号串⛔不算域声明（假红回归闸）──
        #   实案：v1.1 前用「行内首个引号」正则收割，本仓 guard_selftest_check.py 的
        #   注释「"有自测≠有人跑"在本体最核心的载体上…」被当成它声明了
        #   域「有自测≠有人跑」⇒ 判据② 报假红。改 ast 后必须不再报。
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write('SCAN_ROOTS = [\n    # "%s"\n    "技能配置",\n]\n' % FAKE)
        probs, rows5, _ = audit()
        hit5 = [p for p in probs if FAKE in p and "_probe_" in p]
        in5 = any("_probe_域声明夹具" in str(r[0]) for r in rows5)
        verdict("T5 解析器反例·注释假域不判红且真声明仍在案",
                (not hit5) and in5, "假红=%s / 在案=%s" % (hit5[:1], in5))

        # ── T6 派生副本分流：同假域·仅路径差 `/references/` ⇒ 只显形不判红 ──
        #   与 T2 成对（⛔不是恒红也不是恒绿）：分流判据必须真的在动。
        with open(mirror_probe, "w", encoding="utf-8") as fh:
            fh.write('SCAN_ROOTS = [\n    "%s",\n]\n' % FAKE)
        probs, _, drv = audit()
        red6 = [p for p in probs if "_probe_镜像夹具" in p]
        vis6 = [d for d in drv if "_probe_镜像夹具" in d]
        verdict("T6 副本分流·镜像假域只显形（且域内同假域仍判红）",
                (not red6) and bool(vis6) and bool(hit2),
                "误红=%s / 显形=%s" % (red6[:1], vis6[:1]))

        # ── T7 相对性判据·严格侧：拼在 ARCHIVE 根上的假域必须判红 ──
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write('import os\nARCHIVE = os.path.expanduser("[记忆共享中心]")\n'
                     'SCAN_ROOTS = [os.path.join(ARCHIVE, "%s")]\n' % FAKE)
        probs, _, _ = audit()
        hit7 = [p for p in probs if FAKE in p and "_probe_域声明夹具" in p]
        verdict("T7 相对性·ARCHIVE 根假域必须判红", bool(hit7),
                "没抓到 ⇒ 新腿把 arch 侧也免检了（= 藏红的抽屉·比恒红更危险）")

        # ── T8 与 T7 成对：同一个假 token，只换解析根 ⇒ ⛔不判红、但必须显形在案 ──
        #   实案：stale_check.py 的 `SCAN_DIRS = ("references","scripts","tests")`
        #   拼在 `dirname(abspath(__file__))/..` 上 = 相对自身 Skill 目录的子目录清单，
        #   与 DOMAINS 不同命名空间（判据② 原来按 ARCHIVE 尺子量它 ⇒ 三处假红）。
        #   T7/T8 只差一个解析根 ⇒ 机械证明「相对性」这条判据真在动（同 T2/T6 成对法）。
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write('import os\nROOT = os.path.dirname(os.path.abspath(__file__))\n'
                     'SCAN_DIRS = ["%s"]\nfor d in SCAN_DIRS:\n'
                     '    p = os.path.join(ROOT, d)\n' % FAKE)
        probs, rows8, _ = audit()
        red8 = [p for p in probs if FAKE in p and "_probe_域声明夹具" in p]
        loc8 = [r for r in rows8 if "_probe_域声明夹具" in str(r[0])
                and len(r) > 3 and r[3] == "local"]
        verdict("T8 相对性·__file__ 根清单只显形且仍在案",
                (not red8) and bool(loc8),
                "误红=%s / 显形=%s" % (red8[:1], [r[0] for r in loc8][:1]))

        # ── T9 物理件去重：真身 + 指向它的软链 ⇒ 同一个红只许报一次，重复路径须显形 ──
        #   实案：`脚本中心/devtools_single_source_guard.py` 是 `脚本中心/守卫/` 同名件的
        #   软链，目录级去重挡不住 ⇒ 判据② 名单出重复行、判据④ 分子分母同时虚高。
        #   反双向：不判（重复淹没信号）和 过头判（把两份不同件并成一件）都会被打出。
        link = os.path.join(nest, "probe_link_guard.py")
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write('SCAN_ROOTS = [\n    "%s",\n]\n' % FAKE)
        try:
            os.symlink(probe, link)
            linked = True
        except OSError as e:
            # ⛔ 不写「跳过即算过」——那是把假绿写进夹具（本件自己治的病）。
            linked = False
            print("  ⚠️ 软链创建失败：%s ⇒ T9 判失败，需人工核该平台" % e)
        probs, rows9, _ = audit()
        red9 = [p for p in probs if FAKE in p and "_probe_域声明夹具" in p]
        dup9 = [r for r in rows9 if r[0] == "__DUP__"]
        verdict("T9 物理件去重·软链同件只报一次红且重复路径显形",
                linked and len(red9) == 1 and bool(dup9) and dup9[0][1] >= 1,
                "软链=%s 红=%d 重复显形=%s"
                % (linked, len(red9), dup9[0][1] if dup9 else "无该行"))
    finally:
        # ⚛ 清到档案根的父目录（只 rmtree(tmp) 会留 `_probe_盲区夹具/` 空壳·
        #   下次 self-test 会撞上自己上次留的壳 ⇒ 夹具失真）
        shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
        shutil.rmtree(nest, ignore_errors=True)
        shutil.rmtree(os.path.dirname(os.path.dirname(mirror_probe)), ignore_errors=True)

    # ── v1.2 Windows 模拟夹具（WB端反馈#12 第四项·A5 定谳）──
    # 定谳：端侧「不是 bug」的口径只在 POSIX 成立。Windows 下 rel_to_archive 产出反斜杠 rel，
    # 判据③ 对被 DOMAINS 覆盖的目录误报盲区（T11 实证）⇒ 真 bug（假红族·非静默失效）。
    # 模拟边界：os.path→ntpath 纯字符串语义；真实 Windows fs 行为未模拟（本机 POSIX·如实标注）。
    _arch_backup = ARCHIVE
    _old_path = os.path
    try:
        os.path = __import__("ntpath")
        globals()["ARCHIVE"] = "C:\\Users\\u\\MC"
        _rel = rel_to_archive("C:\\Users\\u\\MC\\数字分身\\scripts")
        verdict("T10 [Win模拟] rel_to_archive 反斜杠路径 → POSIX 斜杠 rel（修复后行为）",
                _rel == "数字分身/scripts", "实得 %r" % _rel)
    finally:
        os.path = _old_path
        globals()["ARCHIVE"] = _arch_backup
    _rel_back = "数字分身\\scripts"  # 修复前 Windows rel_to_archive 的产出形态
    _heads = {x.split("/")[0] for x in DOMAINS}
    _mis = (not (_rel_back in DOMAINS or _rel_back.split("/")[0] in _heads)) and not any(
        _rel_back == d or _rel_back.startswith(d + "/") or d.startswith(_rel_back + "/")
        for d in DOMAINS)
    verdict("T11 [Win模拟] 反斜杠 rel 令判据③把被覆盖目录误报为盲区（病灶定谳·非口径豁免）",
            _mis is True, "实得 %s" % _mis)
    # MUT4：rel_to_archive 退回旧实现（无归一）⇒ T10 同形状必须翻红（变异可杀·修复承重）
    _orig_rta = globals()["rel_to_archive"]

    def _legacy_rta(p):
        try:
            return os.path.relpath(os.path.realpath(p), ARCHIVE)
        except ValueError:
            return p
    globals()["rel_to_archive"] = _legacy_rta
    _old_path = os.path
    try:
        os.path = __import__("ntpath")
        globals()["ARCHIVE"] = "C:\\Users\\u\\MC"
        _rel_mut = rel_to_archive("C:\\Users\\u\\MC\\数字分身\\scripts")
        verdict("MUT4 [Win模拟] rel_to_archive 退回旧形态 → 反斜杠 rel 复现（修复承重）",
                _rel_mut == "数字分身\\scripts", "实得 %r" % _rel_mut)
    finally:
        os.path = _old_path
        globals()["rel_to_archive"] = _orig_rta
        globals()["ARCHIVE"] = _arch_backup

    print("[self-test] 判定: %s（%d 通过 / %d 失败）"
          % ("✅ PASS" if not fail else "⛔ FAIL", ok, fail))
    return 0 if not fail else 1


def main():
    if "--self-test" in sys.argv:
        return self_test() or 0

    problems, info, derived = audit()
    print("── 判据① 真源目录存在性 ──")
    ok = [d for d in DOMAINS if os.path.isdir(os.path.join(ARCHIVE, d))]
    bad = [d for d in DOMAINS if d not in ok]
    print("  %d/%d 目录在盘" % (len(ok), len(DOMAINS)))
    for d in bad:
        print("  ❌ 不存在: %s" % d)
    if not bad:
        print("  ✅ 全部存在")

    print("\n── 判据② 守卫扫描域 ⊆ 真源 ──")
    # ⛔ 过滤哨兵行（`__COVERAGE__` / `__COVERAGE_WARN__` / `__LOCALONLY__` 是判据④ 的数据）
    decl_rows = [r for r in info if not str(r[0]).startswith("__")]
    # 口径与判据④ 的分子同源（⛔两处各数一套=本件自己的双本账）：
    #   arch_rows = 域内活件里有 ARCHIVE 域声明的（含豁免件）·副本另列
    arch_rows = [r for r in decl_rows if r[3] in ("arch", "exempt") and not r[4]]
    arch_mirror = sum(1 for r in decl_rows if r[3] in ("arch", "exempt") and r[4])
    # 本地桶含副本（v1.2 自逮：第一版把副本滤掉了 ⇒ 32 行里少 1 行无处可查，
    #   正是本件最恨的「静默消失」。改成并列显示，主体数仍只算活件。）
    local_rows = [r for r in decl_rows if r[3] == "local"]
    local_live = [r for r in local_rows if not r[4]]
    print("  有 ARCHIVE 域声明的守卫: %d 件（域内活件为判据主体·副本只显形）" % len(arch_rows))
    limit = 12 if "--list" not in sys.argv else len(arch_rows)
    for row in arch_rows[:limit]:
        rel, n = row[0], row[1]
        note = row[2] if len(row) > 2 else ""
        print("    %-44s %d 个域 %s" % (rel[:42], n, note))
    if len(arch_rows) > limit:
        print("    …另 %d 件未列（件数即信号·要完整名单加 --list）"
              % (len(arch_rows) - limit))
    p2 = [p for p in problems if "不在 DOMAINS 真源内" in p and "载有" not in p]
    print("  %s" % ("✅ 域内无散落" if not p2 else "❌ 域内 %d 处散落" % len(p2)))
    for p in p2:
        print("    ❌ %s" % p)
    if arch_mirror:
        # 件数从 v1.1 的 33 掉到本数 ≠ 丢件：其余是镜像/CI 克隆里的同名件（归属律）。
        print("  ⓘ 另有 %d 件派生副本也带 ARCHIVE 域声明（镜像/CI 克隆·同一件多份·不计入主体）"
              % arch_mirror)
    if local_rows:
        # v1.2：相对性显形——它不与 DOMAINS 同命名空间，所以不判红；列出来是防「免检抽屉」。
        print("  ⓘ 本地子目录清单 %d 件（拼在 `__file__` 派生根上·不与 DOMAINS 对账·只显形"
              "%s）" % (len(local_live),
                        "·副本另 %d 件" % (len(local_rows) - len(local_live))
                        if len(local_rows) > len(local_live) else ""))
        for row in local_rows[:5]:
            print("    · %-40s %d 项" % (row[0][:38], row[1]))
        if len(local_rows) > 5:
            print("    · …另 %d 件" % (len(local_rows) - 5))
    if derived:
        print("  ⓘ 派生副本 %d 处散落（只显形·不判红·修法=改源侧再投影）" % len(derived))
        for d in derived[:5]:
            print("    · %s" % d[:150])
        if len(derived) > 5:
            print("    · …另 %d 处" % (len(derived) - 5))

    print("\n── 判据③ 载有守卫的目录全覆盖 ──")
    p3 = [p for p in problems if "载有" in p]
    print("  %s" % ("✅ 无盲区" if not p3 else "❌ %d 个盲区" % len(p3)))
    for p in p3:
        print("    ❌ %s" % p)

    print("\n── 判据④ 守卫域声明覆盖率 ──")
    tot = dec = miss = mirror_n = local_only = dup_n = 0
    for row in info:
        if row[0] == "__COVERAGE__":
            if row[2] == "守卫总数":
                tot = row[1]
            else:
                dec = row[1]
        elif row[0] == "__COVERAGE_WARN__":
            miss = row[1]
        elif row[0] == "__LOCALONLY__":
            local_only = row[1]
        elif row[0] == "__MIRROR__":
            mirror_n = row[1]
        elif row[0] == "__DUP__":
            dup_n = row[1]
    print("  域内 %d/%d 守卫有 ARCHIVE 域声明（%.1f%%）" % (dec, tot, (dec / tot * 100) if tot else 0))
    print("  分母口径=DOMAINS 真源递归（作者侧活件·⛔不含副本·副本另计 %d 件）" % mirror_n)
    if dup_n:
        print("  ⓘ %d 处同一物理件被多路径命中（软链/域重叠）⇒ 已按真身去重后计数" % dup_n)
    if local_only:
        print("  ⓘ 另有 %d 件只声明本地子目录清单（相对件自身目录·有范围可查，"
              "但不进上面的分子——不与 DOMAINS 同命名空间）" % local_only)
    if miss:
        print("  ⚠️ %d 件守卫无 ARCHIVE 域声明 ⇒ 覆盖范围**无从核对**" % miss)
        print("     （不是「漏检」——是没说清它扫哪；处置=显形·不判红）")

    if problems:
        print("\n结论：%d 项待处理" % len(problems))
        return 1
    print("\n结论：✅ 扫描域收敛完毕（真源 %d 目录·无散落·无盲区）" % len(DOMAINS))
    return 0


if __name__ == "__main__":
    sys.exit(main())