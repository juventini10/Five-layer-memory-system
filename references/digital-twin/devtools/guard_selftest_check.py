#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_selftest_check.py v0.3.7 — 守卫家族自测聚合元守卫（检测退化·报告制+差集检测）

v0.3.7（2026-11-13·Qoder Desktop「信号自运转」补链轮）：
  ①发现面补宽 `脚本中心/守卫`——守卫恰恰住这里，此前 [A] 面只到 `脚本中心/分身`。
    实跑后果双向失真：该目录下 60 件真实注册的 --self-test 夹具从未被任何排期消费者
    跑过（假死），同时被差集报成「无 self-test」（假报警·引着人去补夹具而非修发现面）。
    补宽后 自测资产 75 → 131 项，并当场逮出 2 件（autoclaw_gateway_guard 分母双写死致
    恒红、path_landing_truth_guard 203s 撞 60s 上限致假超时）。
  ②逐项超时 60 → 300s：上限的职责是兜"挂死拖垮调用方"，不该把"慢而全绿"造成假红。

v0.3.6（2026-11-03·注册表 §12.4 空头账清偿）：新增 `--only <名>` 单件收窄三分支
  （命中1=单件秒级 · 同名多副本=公共原语退全量 · 0=⚪ 放行不判红）。
  案：registry v1.2.216 记「聚合器 v0.3.0(--only)+zcode v0.3 三分支·收窄后单件 1.6s」——
  实查主文件/.bak/发布库镜像均无此件=**文档虚报、代码欠账**；ZCode postedit 全量 --strict
  121s>宿主 60s 预算的超时吞反馈案（§12.4 实录）在代码面其实从未修复。本轮补做本体，
  zcode_config_guard v1.2 同步接 --only。单件模式不打差集（存量欠账=反馈噪声）。

v0.3.5（2026-11-03·皮叔令「建议B·愿景最优解」·pytest 覆盖底座接线）：
  病灶残留：v0.3.4 显式化了 SKIP，但可用性判据仍是**聚合解释器** `import pytest` 一票表决——
  文件本地 venv 装了 pytest 也照样被连坐 SKIP（测量条件冒充使用条件同族）。
  修法：`_has_pytest_for` 按候选解释器逐个 subprocess 直探（缓存）；候选缺则试已知回退位
  `脚本中心/.venv-pytest`（pytest-only venv·gitignore 覆盖·删目录即回滚）；仍缺才走 ⏭️ 显式。
  夹具注入位保留（_discover_c has_pytest=True/False），新增 T8/T9 覆盖回退链。

v0.3.4（2026-11-03·clock-loop 重固化轮独立观察反哺·「全绿≠全跑」fail-open 收口）：
  病灶：v0.3.2 起 [C] 批的**发现**整段挂在 `_has_pytest` 上——pytest 缺失时 17 件 test_*.py
  连发现都不发生，log_line 里承诺的「见运行报告⏭️行」在 stdout 上物理不存在（⏭️0），
  --strict 照常 exit 0=「没跑」冒充「跑过没事」。实测本案：体检分母 71→54 而读数仍全绿。
  修法（发现/分流解耦，⛔不改变有 pytest 时的既有行为）：
  ①[C] 发现不再吃 pytest 门，恒扫描；
  ②分流：pytest 在→原逻辑不变（def test_→pytest，否则 __main__→直跑）；
    pytest 缺→有 `__main__` 的脚本式件回退直跑（它们本就是自带 runner 的自测件，
    v0.3.3 注释已认定「直跑本就绿」，却被 pytest 门连坐剔除）；
    真 pytest 型（def test_ 且无 __main__）→ cmd=None 占位入列，运行期显式 ⏭️ SKIP 计数；
  ③verdict 行在 skip>0 时追加「⚠️ N 项未覆盖（❌0 仅证已跑项）」，全绿话术不再无差别；
  ④--self-test 夹具五例（正例 2+新行为例 2+错配例 1·判据 `_c_route` 各自可证伪）。
  v0.2.3 strict 口径不动（环境缺≠判据坏，SKIP 不计红不计 exit 码）——只治「不可见」。

v0.2.5（2026-09-18·Qoder CN·发现窗口根治）：`discover()` 原先只读文件头 20000 字节，
  而 Python 守卫的 `--self-test` 注册几乎都在文件尾部的 `main()` 里 ⇒ 有夹具却被差集判成
  "无 self-test"（实锤：guard_doc_consistency.py 已带 17 例夹具却连续列⚠️）。现整文件读取
  （上限 400KB）。抽象：**判据的读取窗口必须覆盖证据的实际位置**——"文件存在≠证据在窗口内"，
  与 route_source_scan 的 schema 盲区同族（仪器不测 ≠ 没有缺项）。
  同时打印位版本号收归 `SELF_VERSION` 单一常量（原三处硬编码 "v0.2" 与 docstring v0.2.4 双源）。

v0.2.4（2026-08-30·实锤律+归因律）：子进程输出改**字节捕获 + errors="replace" 解码**——
  旧写法 text=True 遇 macOS awk 多字节告警吐的裸字节会抛 UnicodeDecodeError，被
  `except Exception` 整体吞成 "❌ 夹具异常"，把聚合层自身的解码故障归因给被测夹具
  （实测 changelog-guard/tests/run_tests.sh 直跑 20/20 绿，聚合层却报红 → --strict 假红）。
  异常消息同时补上异常类型名，⛔ 不带原因的"异常"不合法。

机制（2026-08-22 立·changelog_guard v1.10 三缺陷案反哺）：
  changelog_guard 去重自 v1.5.1 死亡半个月无人知——守卫有 --self-test 惯例但
  ①夹具散落（/tmp 用完即丢·changelog-guard 曾无 tests/）②无聚合器（没人定期全跑）
  ③无退化检测（守卫坏了只能靠皮叔追问）。本脚本补第三环：
  自动发现两类自测资产并聚合执行——
    A. 内置 --self-test 的守卫（.py/.sh 机械 grep 发现·零登记负担）
    B. tests/run*.sh 夹具（对齐 l3_conclusion_guard_tests/run.sh + changelog-guard/tests/run_tests.sh 先例）
  与 registry_guards.sh（~/.workbuddy/hooks/·changelog-guard 族 *.sh 的 --check 体检）互补：
  它聚合"登记一致性"，本脚本聚合"自测健康"。

v0.2 新增（2026-08-22·皮叔质疑"session_memory_quality_guard.py 零 self-test"后补洞）：
  差集检测（注册表登记 vs 自测清单的差=无自测守卫显形）：
    - 读取守卫编写规范注册表（[记忆共享中心]/脚本中心/布洛陀脚本架构设计哲学/守卫编写规范.md）
    - 提取所有登记的守卫文件名（| xxx.py | 或 | xxx.sh |）
    - 对比 discover() 发现的有 self-test 的守卫
    - 差集 = 注册表有但 discover 没发现的 = 无 self-test 守卫 → 显形告警
  解决 v0.1 漏洞：只发现"有自测的"对"无自测守卫"静默→§3.0·5 纪律①被跳过无人知

设计原则（守卫三纪律）：
  - 失败默认放行（exit 0 报告制）；--strict 才以红非零退出（CI/巡检承载用）
  - 逐项 timeout（默认 60s·防 self-test 挂死拖垮调用方）
  - SKIP 名单（--skip 正则）：有副作用未自清理的自测先跳过并显形，不静默
  - 明细落 logs/guard_selftest_check.log（对齐家族日志惯例）

用法：
  python3 guard_selftest_check.py                # 全家族聚合（报告制+差集检测）
  python3 guard_selftest_check.py --strict       # 任一红→exit 1（供 patrol/CI）
  python3 guard_selftest_check.py --skip fswatch # 跳过匹配正则的自测
  python3 guard_selftest_check.py --list         # 只列发现清单不执行
  python3 guard_selftest_check.py --diff-only    # 只做差集检测（不执行自测）
  python3 guard_selftest_check.py --only card_id_guard.py --strict  # 单件收窄（宿主即时闸·§12.4）
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import glob
import hashlib
import os
import re
import subprocess
import sys
from datetime import datetime

BASE = os.path.expanduser("[记忆共享中心]")
DEV = os.path.join(BASE, "开发工具")
# 扫描根：开发工具（公共目录）+ 路由家族 scripts（注册表 v1.2.12 登记的自测守卫住址·2026-08-13 去内联化）
#   + 技能配置（各 Skill scripts/ 自带夹具，如 system-logger/install_watch.sh）
#   + 脱敏门禁（发布阻断门禁·v1.1.1 起带 F1-F10 夹具）
# ——原因是 2026-08-30 实测：新写的两个自测都住在旧扫描域外，注册表报"19 项全绿"
#    却一项没跑到 = 自测资产脱管（有自测≠有人跑）。根按目录结构声明，新增夹具自动入册。
SCAN_ROOTS = [
    DEV,
    # 2026-11-03 摘除：路由双真身归一后该分支已退役（§13.6 历史文件边界·⛔不追迁移）
    os.path.join(BASE, "技能配置"),
    os.path.join(BASE, "发布库", "五层记忆系统", "存档包", "脱敏门禁"),
    os.path.join(BASE, "数字分身", "数字分身脚本"),
    os.path.join(BASE, "数字分身", "scripts"),
    os.path.join(BASE, "脚本中心", "分身"),  # 2026-11-03 补发现面：tsl_tree_hook/tsl_closeout_guard 等分身域守卫的 --self-test 此前不在 [A] 发现面（登记自证律 §3.9·写了入口≠能被体检）
    # 🔴 2026-11-13 补守卫老家（Qoder Desktop 实跑逮出·双向失真第 6 例）：本发现面此前
    #   不含 `脚本中心/守卫`——而守卫恰恰住这里。实测后果两头都错：
    #     ①假死：该目录下 **60 件**真实注册了 --self-test/--selftest 的夹具，从未被任何
    #        排期消费者跑过（含 shell_cjk_guard 29 例）——"有自测≠有人跑"在本体最核心的
    #        载体上整块成立；
    #     ②假报警：差集把这 60 件连同其余共 **123 件**一起报成「无 self-test」，
    #        引着人去补夹具而不是去修发现面（分母错·同 §3.0 纪律①的病，病灶不同）。
    #   ⇒ 发现面按目录结构声明，新增夹具自动入册（本文件既有纪律·此前漏了最大的一块）。
    os.path.join(BASE, "脚本中心", "守卫"),
]
# [C] pytest 裸夹具发现域（v0.3.2·2026-10-10 Loop反哺：17件 test_*.py 夹具因本机无执行器从未被跑=结构性静默）
C_ROOTS = [
    os.path.join(BASE, "脚本中心"),
    DEV,
    os.path.join(BASE, "技能配置"),
    os.path.join(BASE, "数字分身", "数字分身脚本"),
    os.path.join(BASE, "数字分身", "scripts"),
    os.path.join(BASE, "脚本中心", "分身"),  # 2026-11-03 同上·[C] 面同步
    # 2026-11-03 摘除：路由双真身归一后该分支已退役（§13.6 历史文件边界·⛔不追迁移）
]
_C_PY_CHOICE = {}
_PYTEST_PROBE_CACHE = {}   # v0.3.5：按候选解释器逐个探 pytest（聚合解释器一票否决=旧 fail-open 余毒——文件本地 venv 有 pytest 也被连坐 SKIP）
def _venv_python(venv_dir):
    rel = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python3")
    return os.path.join(venv_dir, *rel)


PYTEST_VENV_FALLBACK = _venv_python(os.path.join(BASE, "脚本中心", ".venv-pytest"))  # v0.3.5 已知回退位（2026-11-03 皮叔令「建议B·愿景最优解」·gitignore **/.venv*/ 覆盖·删目录即回滚）
_C_SEEN_HASH = set()   # 2026-11-03：同内容多副本去重（54 条 CI 镜像收敛为 1）
_C_DUP_N = [0]
MISMATCH_REGISTRY = []   # 名字像测试但既无 def test_ 也无 __main__：登记错配（⛔不计❌·单独显形）
C_SKIP_SEG = ("/.venv", "/node_modules", "/_vendored/", "/site-packages", "/extensions/", "/记忆琥珀/", "/_archive/", "/归档/", "/tests/")
LOG = os.path.join(BASE, "脚本中心", "logs", "guard_selftest_check.log")  # 2026-11-03 路径同源回扫补漏：原 join(DEV,"logs") 变量拼接形态逃过字面串终扫；本件 makedirs 曾于 11:37 把已删旧目录重建（=铁律-005⑧ 现场复现）
TIMEOUT_DEFAULT = 300   # 2026-11-13 由 60 上调：发现面补宽 `脚本中心/守卫` 后首次实跑，
                        # path_landing_truth_guard --self-test 24/24 全过却耗 203s → 被 60s
                        # 上限判 ❌超时。上限只兜"挂死拖垮调用方"，不该把"慢而全绿"制造成
                        # 假红（假红仪器的代价是所有人从此不信红灯）。
SELF_VERSION = "v0.3.7"  # 打印位唯一真源（与 docstring 首行同源·⛔不在 print 里另写死）

# v0.3.6（2026-11-03·注册表§12.4 三分支落地补做）：--only <名> 单件收窄——
#   registry v1.2.216 声称「聚合器 v0.3.0(--only)+zcode v0.3 三分支」已落地，实查主文件/.bak/发布库镜像
#   均无此件=文档虚报、代码欠账（ZCode postedit 全量 121s>60s 预算超时吞反馈的案犯）。本轮补做本体。
# v0.3.5（同日·pytest 可用性逐件探测+.venv-pytest 回退位·聚合解释器一票否决废除·夹具+2 例）
# v0.3.4（同日·「没跑」冒充「跑过」fail-open 收口：[C] 发现脱离 pytest 门+缺执行器显式⏭️+verdict 注记+--self-test 夹具）
# v0.3.3（同日S8：[C]tests段off-by-one修正+第三方pip依赖域剔除·deepseek/pyJianYingDraft 8件出网）
# v0.3.2（同日①批：数字分身域入网+[C]pytest裸夹具批跑）
# v0.3.1（同日R3补刀：--selftest拼写族/R-B业务参数门/差集CJK/版本同源）
# v0.3.0（2026-10-10·clock-loop 自检接线对账 Loop 反哺·两病同治）：
#   ①结构性盲区：旧 SELFTEST_RE 只认 self[-_]test，对 --selfcheck 族全盲（实锤：候选140件中
#     45% 自检入口吃不到，position3/heartbeat/inject 族均在盲区）。现扩族 self[-_]test|selfcheck；
#     --check-only 不纳入自动执行（语义可能是产品模式非自检·P10待人工复核，宁漏不假跑）。
#   ②假发现：旧判据整文件正则把注释/函数名里的 self-test 字样当真入口（实锤：末run 3 件
#     unrecognized arguments 假红）。现收紧：旗须出现在参数解析语境行（add_argument/==/in/case/argv），
#     纯注释行剔除；执行命令按件选旗。
# 痕迹粗筛（差集检测兼容用；真入选以 detect_entry_flag 为准）
SELFTEST_RE = re.compile(r'self[-_]?test|selfcheck', re.IGNORECASE)
_SELF_FLAG_LINE = re.compile(
    # v0.3.1 R-B：add_argument 须是开关形态（带action/nargs，或120字符内无default=）——
    # 业务参数型 --selfcheck（shadow_append案：default="—"的内容字段）不再算自检入口
    r'(?:add_argument\(\s*["\']--?(?:self[-_]?test|selfcheck)["\'](?![^)]{0,120}default=)[^)]{0,120}(?:action|nargs)'
    r'|add_argument\(\s*["\']--?(?:self[-_]?test|selfcheck)["\']\s*\)'
    r'|["\']--?(?:self[-_]?test|selfcheck)["\']\s+in\s'
    r'|(?:==|!=)\s*["\']--(?:self[-_]?test|selfcheck)'
    r'|["\']--?(?:self[-_]?test|selfcheck)["\']\s*(?:==|in\b)'
    r'|\bin\s*\([^)]{0,80}--(?:self[-_]?test|selfcheck)'
    r'|argv[^\n]{0,50}--?(?:self[-_]?test|selfcheck)'
    r'|--(?:self[-_]?test|selfcheck)[^)\s]*\)'
    r'|case[^\n]{0,40}--?(?:self[-_]?test|selfcheck))', re.IGNORECASE)


def detect_entry_flag(text):
    """返回该文件真实注册的自检旗（'--self-test'/'--selfcheck'/None）；纯注释行不算。

    2026-11-03 收紧（bp_factory 假发现实证）：原只排注释行，仍把 `run([py,"x.py","--selfcheck"])`
    这类**调用点实参**当自身入口 → 送聚合器后必报 unrecognized arguments。现要求旗出现在
    argparse 注册或 argv 分支语境里（add_argument / sys.argv / argv[ / in argv）。"""
    best = None
    for ln in text.splitlines():
        if ln.lstrip().startswith("#"):
            continue
        if not re.search(r"add_argument|sys\.argv|argv\[|in argv", ln):
            continue   # 2026-11-03：非注册/判分支语境 = 调用点实参，不算自身入口
        if _SELF_FLAG_LINE.search(ln):
            low = ln.lower()
            m = re.search(r"--(?:self[-_]?test|selfcheck)", low)
            if m and "test" in m.group(0):
                return m.group(0)          # --self-test / --selftest / --self_test 原样回传
            if m:
                best = best or m.group(0)  # --selfcheck
    return best


def _pick_python(test_path, src_text):
    """2026-11-03 新增（根治"用错解释器判红"）：为测试件选解释器。
    序：①向上找 .venv*/venv 并按平台选 python3/python.exe ②源文提到 sentence_transformers/torch 时用引擎 venv
    ③回退当前解释器。选择结果写进日志，⛔不静默换解释器。"""
    d = os.path.dirname(os.path.abspath(test_path))
    for _ in range(8):
        if not (d + os.sep).startswith(BASE + os.sep):
            break   # 2026-11-03 修（实跑自暴）：无边界向上会越过仓根找到 ~/.venv-html-to-docx
                    #   等**无关项目环境**，把两个本该绿的件判红（AttributeError / No module pytest）
        try:
            for name in sorted(os.listdir(d)):
                # v0.3.6 自坑根治（本轮 --strict 实跑实锤）：.venv-pytest 是**执行器位**不是项目环境——
                # 若被上行扫描认领，脚本中心/** 全部 test 件的解释器会被切到无 PyYAML 的执行器 venv，
                # 用环境差异制造假红（实测连坐 install_scripts mini-YAML 分支缺陷显形）。
                if os.path.join(d, name) == os.path.dirname(os.path.dirname(PYTEST_VENV_FALLBACK)):
                    continue
                if name.startswith(".venv") or name == "venv":
                    py = _venv_python(os.path.join(d, name))
                    if os.path.isfile(py):
                        return py, "venv:" + os.path.join(os.path.basename(d), name)
        except Exception:
            pass
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    if any(k in src_text for k in ("sentence_transformers", "torch", "onnxruntime")):
        eng = _venv_python(os.path.join(BASE, "脚本中心", "知识联邦引擎", ".venv-st"))
        if os.path.isfile(eng):
            return eng, "engine-venv"
    return sys.executable or "python3", "system"

def _has_pytest_for(py):
    """v0.3.5：候选解释器的 pytest 可用性直探（缓存·subprocess import 判 rc，⛔不信聚合解释器）。"""
    if py not in _PYTEST_PROBE_CACHE:
        try:
            _PYTEST_PROBE_CACHE[py] = subprocess.run(
                [py, "-c", "import pytest"], capture_output=True, timeout=15).returncode == 0
        except Exception:
            _PYTEST_PROBE_CACHE[py] = False
    return _PYTEST_PROBE_CACHE[py]

def _resolve_pytest_interpreter(py, why):
    """返回 (实际执行解释器, 选择理由, pytest可用)。候选缺 pytest→试已知回退位 .venv-pytest；
    仍缺→如实报不可用（该件走 _c_route 无 pytest 分支，⛔不静默降格）。"""
    if _has_pytest_for(py):
        return py, why, True
    if os.path.isfile(PYTEST_VENV_FALLBACK) and _has_pytest_for(PYTEST_VENV_FALLBACK):
        return PYTEST_VENV_FALLBACK, why + "+pytest-venv", True
    return py, why, False

def _only_select(items, pat):
    """--only 单件收窄（v0.3.6·§12.4 三分支判据本体·TRUTH_OF 在此）：
    返回 (mode, subset)：
      empty    → 命中 0 =被编件无在册自测约定 → 调用方 ⚪ 放行（⛔不判红）
      primitive→ 命中≥2 且同名多副本 = 公共原语 → 退全量回归（§12.4 ②口径）
      single   → 否则取命中子集（秒级反馈）"""
    hits = []
    for it in items:
        b = os.path.basename(it[1])
        if b == pat or b.startswith(pat.rsplit(".", 1)[0]) or pat in it[1]:
            hits.append(it)
    if not hits:
        return "empty", []
    names = {os.path.basename(p) for _t, p, _c in hits}
    if len(hits) >= 2 and len(names) == 1:
        return "primitive", items
    return "single", hits

def _c_route(src_text, has_pytest):
    """[C] 分流判据（v0.3.4·TRUTH_OF：分流唯一在此，discover 与 --self-test 共用）：
    有 pytest：def test_→pytest；否则 __main__→直跑；两者皆无→mismatch。
    无 pytest：__main__→直跑（自带 runner 的脚本式自测件，⛔不陪 pytest 缺席一起失踪）；
              否则 def test_→skip_pytest（真 pytest 型缺执行器→cmd=None 显式 ⏭️）；
              两者皆无→mismatch。"""
    _is_pytest = bool(re.search(r"^\s*def test_", src_text, re.M))
    _has_main = "__main__" in src_text
    if has_pytest:
        if _is_pytest:
            return "pytest"
        if _has_main:
            return "direct"
        return "mismatch"
    if _has_main:
        return "direct"
    if _is_pytest:
        return "skip_pytest"
    return "mismatch"


def _c_pick(test_path, src_text, has_pytest):
    """（解释器, 选择理由, 分流）联合决定（v0.3.6 二次自坑根治）：
    pytest 回退位**只给真需要 pytest 的件用**——旧接线在分流前统一换解释器，
    把直跑型件也切到 .venv-pytest（无 PyYAML），用执行器环境差异制造假红（实锤：
    test_system_file_targets 直跑绿、聚合红）。has_pytest=None 生产态探测+按需回退；
    True/False 为夹具显式注入位（False=全域无 pytest 且不启用回退，判据可分离）。"""
    _py, _why = _pick_python(test_path, src_text)
    _av = _has_pytest_for(_py) if has_pytest is None else has_pytest
    _route = _c_route(src_text, _av)
    if _route == "skip_pytest" and has_pytest is None:
        _py2, _why2, _ok = _resolve_pytest_interpreter(_py, _why)
        if _ok:
            return _py2, _why2, "pytest"
    return _py, _why, _route

def _discover_c(items, c_roots, has_pytest, seen):
    """[C] 裸夹具发现+分流（v0.3.4：恒扫描——「没跑」与「跑过没事」分码；
    v0.3.5：has_pytest=None 生产态逐件探测解释器 pytest 可用性（含 .venv-pytest 回退），
    True/False 为夹具显式注入位）。"""
    for cr in c_roots:
        if not os.path.isdir(cr):
            continue
        for dirpath, dirnames, filenames in os.walk(cr):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("__pycache__", "node_modules", "logs", "cache")]
            # v0.3.3：tests 段判定修正——dirpath 恰以 /tests 结尾时旧写法漏剔（off-by-one·
            # 本行缺陷由 [C] 首跑逮住：deepseek-harness sdk/tests 第三方件入网=仪器自犯其病·登记自证律实证）
            _dp = dirpath + "/"
            if any(seg in _dp for seg in ("/.venv", "/node_modules", "/_vendored/", "/site-packages", "/extensions/", "/记忆琥珀/", "/_archive/", "/归档/", "/tests/", "/deepseek-harness/", "/video-shotcraft", "/jianying-export/", "/blt-win-ci-")):
                # 2026-11-03：blt-win-ci-* 入豁免——CI 演练区的副本是**脱敏派生面**（含 [日记仓库] 等
                #   占位路径），物理不可执行，测它只会永红；活体同名件仍在册（覆盖不丢）。
                continue
            for f in filenames:
                if re.match(r"^(test_.+|.+_test|.+_selftest)\.py$", f):
                    _fp = os.path.join(dirpath, f)
                    # 2026-11-03 根治（体检红账 70 条定性结论）：[C] 面原按文件名一律送 pytest，
                    #   而实测 17 个 test_*.py 里 def test_ 全为 0——它们是自带 __main__ 的
                    #   **脚本式自测件**（直跑本就绿），被 pytest 判"no tests ran/SystemExit"
                    #   ⇒ 长期假红。现按形态分流：pytest 型→pytest；脚本型→直跑；两者皆非→登记错配。
                    try:
                        _src = open(_fp, encoding="utf-8", errors="replace").read()
                    except Exception:
                        _src = ""
                    _h = hashlib.sha256(_src.encode("utf-8", "replace")).hexdigest()
                    if _h in seen:
                        _C_DUP_N[0] += 1
                        continue
                    seen.add(_h)
                    _py, _pywhy, _route = _c_pick(_fp, _src, has_pytest)
                    _C_PY_CHOICE[_fp] = _pywhy
                    if _route == "pytest":
                        items.append(("C", _fp, [_py, "-m", "pytest", "-q", "-p", "no:cacheprovider", _fp]))
                    elif _route == "direct":
                        items.append(("C", _fp, [_py, os.path.basename(_fp)]))
                    elif _route == "skip_pytest":
                        # 真 pytest 型且本机无 pytest=环境缺≠判据坏：入列 cmd=None，
                        # 运行期显式 ⏭️ 计数+明细（v0.3.2 log_line 空头承诺「见运行报告⏭️行」的兑现位）
                        items.append(("C", _fp, None))
                    else:
                        MISMATCH_REGISTRY.append(_fp)


def discover():
    """返回 [(类型, 路径, 执行命令)]：A=内置 self-test 守卫；B=tests/run*.sh 夹具。
    ⛔ 排除自身（docstring 提及 self-test 会自指误发现·2026-08-22 首跑实证）。"""
    self_real = os.path.realpath(__file__)
    items = []
    # A. 内置 self-test 守卫（各扫描根两层深度：根 + 子目录 scripts/）
    candidates = []
    for root in SCAN_ROOTS:
        for pat in ("*.py", "*.sh", "*/*.py", "*/*.sh", "*/*/*.py", "*/*/*.sh"):
            candidates.extend(glob.glob(os.path.join(root, pat)))
    for p in sorted(set(candidates)):
        rp = os.path.realpath(p)
        if rp == self_real:
            continue
        if "/tests/" in p or "/__pycache__/" in p or ".bak" in p or "/logs/" in p:
            continue
        try:
            with open(p, encoding="utf-8", errors="ignore") as f:
                # 整文件读取：Python 守卫的 --self-test 注册在 main()（文件尾部），
                # 原先只读头 20000 字节 ⇒ 有夹具却被判"无自测"（实锤 guard_doc_consistency.py 17 例）。
                text = f.read(400000)
        except Exception:
            continue
        if not SELFTEST_RE.search(text):
            continue
        flag = detect_entry_flag(text)
        if not flag:
            continue  # 入口语境收紧：注释/函数名字样不再算发现（v0.3.0 假发现根治）
        if p.endswith(".py"):
            items.append(("A", p, ["python3", p, flag]))
        else:
            items.append(("A", p, ["bash", p, flag]))
    # B. tests 夹具（run*.sh）
    for p in sorted(glob.glob(os.path.join(DEV, "**", "tests", "run*.sh"), recursive=True)):
        items.append(("B", p, ["bash", p]))
    # B'. 家族先例：l3 夹具目录无 tests/ 子层（本体即夹具目录）
    l3 = os.path.join(DEV, "l3_conclusion_guard_tests", "run.sh")
    if os.path.isfile(l3):
        items.append(("B", l3, ["bash", l3]))
    # C. pytest 裸夹具（v0.3.2 入网·v0.3.4 发现脱离 pytest 门·v0.3.5 可用性逐件探测，聚合解释器不再一票否决）
    _discover_c(items, C_ROOTS, None, _C_SEEN_HASH)
    _skipn = sum(1 for _t, _p, _c in items if _c is None)
    if _skipn:
        log_line(f"[C] {_skipn} 件真 pytest 型候选解释器均无 pytest=运行期显式 ⏭️（直跑型不受影响·v0.3.5 口径）")
    # 去重
    seen, out = set(), []
    for t, p, cmd in items:
        rp = os.path.realpath(p)
        if rp in seen:
            continue
        seen.add(rp)
        out.append((t, p, cmd))
    return out


def log_line(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} {msg}\n")
    except Exception:
        pass


def extract_registry_guards():
    """
    从守卫编写规范注册表提取所有登记的守卫文件名（v0.2 差集检测）
    
    Returns:
        set of 守卫文件名（如 {'session_memory_quality_guard.py', 'dsh_session_anomaly_guard.py', ...}）
    """
    registry_path = os.path.join(
        BASE, "记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学", "守卫编写规范.md"
    )
    guards = set()
    try:
        with open(registry_path, encoding="utf-8") as f:
            for line in f:
                # 匹配注册表行：| xxx.py | 或 | xxx.sh |
                # 注册表格式：| 守卫文件名 | 辖区 | ...
                m = re.match(r'^\|\s*([a-zA-Z0-9_\u4e00-\u9fff-]+\.(?:py|sh))\s*\|', line)
                if m:
                    guards.add(m.group(1))
    except Exception as e:
        log_line(f"[WARN] 读取注册表失败: {e}")
    return guards


def fixture_covered_guards(items):
    """B 类夹具所覆盖的守卫文件名（v0.2.2·§3.0·5 二选一语义闭环：夹具也算已自测）。

    v0.2.1 缺陷：discovered 只收夹具脚本 basename（run_tests.sh），不映射到它覆盖的守卫
    （changelog_guard.sh），导致有夹具的守卫被误报"无 self-test 违反"。
    推导规则：夹具目录及其父目录内的 .py/.sh 守卫，文件名（kebab↔snake 归一后）
    与目录名互相包含即视为该夹具覆盖——changelog-guard/tests/ → changelog_guard.sh ✓，
    l3_conclusion_guard_tests/ → ~~l3_conclusion_guard.py~~ ✓（该守卫 2026-09-12 已全端下线·上例仅示匹配规则），同目录无关脚本不收。
    """
    covered = set()
    for t, p, cmd in items:
        if t != "B":
            continue
        d = os.path.dirname(os.path.realpath(p))
        for root in (d, os.path.dirname(d)):
            try:
                names = os.listdir(root)
            except OSError:
                continue
            dir_norm = re.sub(r"[\W_]", "", os.path.basename(root)).lower()
            if not dir_norm:
                continue
            for n in names:
                if not (n.endswith(".py") or n.endswith(".sh")):
                    continue
                if n.startswith("run") or ".bak" in n:
                    continue
                stem_norm = re.sub(r"[\W_]", "", n.rsplit(".", 1)[0]).lower()
                if not stem_norm:
                    continue
                if stem_norm in dir_norm or dir_norm in stem_norm:
                    covered.add(n)
    return covered


def self_test():
    """v0.3.4 自检夹具（负例证据验收·§原则3）：正例 2＋新行为例 2＋错配例 1＋端到端 3＋变异分辨 1。
    判据源=_c_route/_discover_c 本体（⛔夹具不复写逻辑）。"""
    import shutil
    import tempfile
    fails = []
    def check(cid, cond, note):
        print(("  ✅ " if cond else "  ❌ ") + cid + " " + note)
        if not cond:
            fails.append(cid)
    # T1/T2 对照正例（pytest 在=既有行为原样）
    check("T1", _c_route("def test_a():\n    pass\n", True) == "pytest", "有pytest+def test_→pytest（对照·行为不变）")
    check("T2", _c_route('if __name__ == "__main__":\n    pass\n', True) == "direct", "有pytest+仅__main__→直跑（对照·行为不变）")
    # T3/T4 v0.3.4 新行为（旧版这两形态=整段脱面，⏭️0 假绿）
    check("T3", _c_route('if __name__ == "__main__":\n    pass\n', False) == "direct", "无pytest+仅__main__→直跑（不再陪 pytest 失踪）")
    check("T4", _c_route("def test_a():\n    pass\n", False) == "skip_pytest", "无pytest+真pytest型→显式SKIP（非静默）")
    check("T5", _c_route("x = 1\n", False) == "mismatch", "两者皆无→错配登记")
    # T6 端到端：tmp 树三件，无 pytest 分流
    tmpd = tempfile.mkdtemp(prefix="gst_selftest_")
    _saved_seen, _saved_mm, _saved_dup = set(_C_SEEN_HASH), len(MISMATCH_REGISTRY), _C_DUP_N[0]
    try:
        io_direct = os.path.join(tmpd, "test_directgst.py")
        io_pytest = os.path.join(tmpd, "test_pytestgst.py")
        io_odd = os.path.join(tmpd, "test_oddgst.py")
        for fn, body in ((io_direct, 'if __name__ == "__main__":\n    print("ok")\n'),
                         (io_pytest, "def test_a():\n    assert True\n"),
                         (io_odd, "HELPER = 1\n")):
            with open(fn, "w", encoding="utf-8") as f:
                f.write(body)
        _out = []
        _discover_c(_out, [tmpd], False, set())
        byname = {os.path.basename(p): cmd for _t, p, cmd in _out}
        check("T6a", byname.get("test_directgst.py") and "pytest" not in byname["test_directgst.py"], "端到端：直跑型=直跑cmd（非pytest）")
        check("T6b", "test_pytestgst.py" in byname and byname["test_pytestgst.py"] is None, "端到端：真pytest型=cmd None→运行期⏭️")
        check("T6c", io_odd in MISMATCH_REGISTRY[_saved_mm:], "端到端：错配型入 MISMATCH_REGISTRY")
    finally:
        _C_SEEN_HASH.clear(); _C_SEEN_HASH.update(_saved_seen)
        del MISMATCH_REGISTRY[_saved_mm:]
        _C_DUP_N[0] = _saved_dup
        shutil.rmtree(tmpd, ignore_errors=True)
    # T7 变异分辨（自证夹具不糊弄）：把 v0.3.4 的无 pytest 分支回退成 v0.3.3（一律送 pytest=有 __main__ 也判 skip）
    def _route_v033(src_text):
        return "pytest" if re.search(r"^\s*def test_", src_text, re.M) else ("pytest" if "__main__" in src_text else "mismatch")
    _old_missing = [_route_v033(s) for s in ('if __name__ == "__main__":\n pass\n', "def test_a():\n pass\n")]
    _new_missing = [_c_route(s, False) for s in ('if __name__ == "__main__":\n pass\n', "def test_a():\n pass\n")]
    check("T7", _old_missing != _new_missing and _new_missing[0] == "direct" and _new_missing[1] == "skip_pytest",
          "变异对照：v0.3.3 分流面必与 v0.3.4 不同（分辨条件在场·夹具非恒真）")
    # T8-T10 v0.3.5 回退链（probe 缓存注入·⛔不真起子进程保确定性）
    _saved_cache = dict(_PYTEST_PROBE_CACHE)
    try:
        _PYTEST_PROBE_CACHE.clear()
        _PYTEST_PROBE_CACHE["fake/withpytest"] = True
        _py, _why, _av = _resolve_pytest_interpreter("fake/withpytest", "system")
        check("T8", _av and _py == "fake/withpytest", "候选解释器自带 pytest→不回退")
        _PYTEST_PROBE_CACHE["fake/without"] = False
        _PYTEST_PROBE_CACHE[PYTEST_VENV_FALLBACK] = True
        _py, _why, _av = _resolve_pytest_interpreter("fake/without", "system")
        check("T9", _av and _py == PYTEST_VENV_FALLBACK and "+pytest-venv" in _why, "候选缺→.venv-pytest 回退命中")
        _PYTEST_PROBE_CACHE[PYTEST_VENV_FALLBACK] = False
        _py, _why, _av = _resolve_pytest_interpreter("fake/without", "system")
        check("T10", (not _av) and _py == "fake/without", "回退位也缺→如实报不可用（⛔不静默降格/不冒充核过）")
    finally:
        _PYTEST_PROBE_CACHE.clear(); _PYTEST_PROBE_CACHE.update(_saved_cache)
    # T11-T13 v0.3.6 --only 三分支（纯函数合成清单·⛔不依赖真盘）
    _fake = [("A", "/x/scripts/evidence_guard.py", ["c"]),
             ("A", "/y/scripts/orchestration_gate.py", ["c"]),
             ("A", "/p/hooks/anchor_reach_check.py", ["c"]),
             ("A", "/q/hooks/anchor_reach_check.py", ["c"])]
    _m, _s = _only_select(_fake, "evidence_guard.py")
    check("T11", _m == "single" and len(_s) == 1, "--only 单命中→single 子集（秒级反馈）")
    _m2, _s2 = _only_select(_fake, "anchor_reach_check.py")
    check("T12", _m2 == "primitive" and len(_s2) == len(_fake), "--only 同名多副本→primitive 退全量")
    _m3, _s3 = _only_select(_fake, "zzz_no_such.py")
    check("T13", _m3 == "empty" and _s3 == [], "--only 0 命中→empty（调用方 ⚪ 放行·⛔不判红）")
    # T14 v0.3.6 执行器位不认项目环境（自坑负例：脚本中心/.venv-pytest 曾被上行扫描认领，
    # 把 脚本中心/** 全体 test 件解释器切到无 PyYAML 的执行器 venv=环境差异造假红）
    _pyT14, _whyT14 = _pick_python(os.path.join(BASE, "脚本中心", "守卫", "any_test_x.py"), "")
    check("T14", PYTEST_VENV_FALLBACK != _pyT14 and ".venv-pytest" not in _whyT14,
          "_pick_python 跳过执行器位 .venv-pytest（候选=" + _whyT14 + "）")
    # T15-T16 v0.3.6 二次自坑负例：直跑型不得被 pytest 回退位换解释器（聚合红/直跑绿案复现防御）
    _saved_cache2 = dict(_PYTEST_PROBE_CACHE)
    try:
        _PYTEST_PROBE_CACHE.clear()
        _PYTEST_PROBE_CACHE[sys.executable] = False
        _PYTEST_PROBE_CACHE[PYTEST_VENV_FALLBACK] = True
        _tmpf = "/tmp/gst_fixture_anchor/test_x.py"
        _pyd, _whyd, _rd = _c_pick(_tmpf, 'if __name__ == "__main__":\n    pass\n', None)
        check("T15", _rd == "direct" and _pyd == sys.executable, "直跑型保持原解释器（⛔不陪回退位连坐换环境）")
        _pyq, _whyq, _rq = _c_pick(_tmpf, "def test_a():\n    pass\n", None)
        check("T16", _rq == "pytest" and _pyq == PYTEST_VENV_FALLBACK, "真 pytest 型→回退位生效")
    finally:
        _PYTEST_PROBE_CACHE.clear(); _PYTEST_PROBE_CACHE.update(_saved_cache2)
    print("判定：" + ("✅ self-test 全过（18 例）" if not fails else f"❌ self-test 失败 {len(fails)} 例: {', '.join(fails)}"))
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description="守卫家族自测聚合元守卫（v0.2·差集检测）")
    ap.add_argument("--strict", action="store_true", help="任一红→exit 1（默认报告制 exit 0）")
    ap.add_argument("--skip", default="", help="跳过路径匹配此正则的自测（显形计数·不静默）")
    ap.add_argument("--list", action="store_true", help="只列发现清单不执行")
    ap.add_argument("--timeout", type=int, default=TIMEOUT_DEFAULT, help="单项超时秒数")
    ap.add_argument("--diff-only", action="store_true", help="只做差集检测（不执行自测）")
    ap.add_argument("--self-test", dest="self_test", action="store_true", help="自检夹具 18 例（分流/端到端/变异对照/pytest 回退链/--only 三分支/执行器位与连坐负例）")
    ap.add_argument("--only", default="", help="单件收窄（§12.4 三分支：命中1=单件·同名多副本=退全量·0=⚪放行·供宿主即时闸用）")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    items = discover()

    # v0.3.6：--only 三分支（即时闸秒级反馈·ZCode postedit 承载）
    only_mode = False
    if args.only:
        _mode, _subset = _only_select(items, args.only)
        if _mode == "empty":
            print(f"[guard_selftest_check {SELF_VERSION}] ⚪ 单件未命中（--only {args.only}：在册自测 0 项=无自测约定·§12.4 分支③·不判红）")
            log_line(f"[OK] --only {args.only} 未命中=⚪放行")
            return 0
        if _mode == "primitive":
            print(f"[guard_selftest_check {SELF_VERSION}] 🧩 公共原语（--only {args.only} 同名多副本）→ 退全量回归（§12.4 分支②）")
        else:
            print(f"[guard_selftest_check {SELF_VERSION}] 🔍 单件模式 --only {args.only}（命中 {len(_subset)} 项·即时反馈）")
        items = _subset
        only_mode = True

    # v0.2 差集检测：注册表登记 vs 自测清单的差=无自测守卫显形
    # v0.2.2 修正：--self-test 与 tests/ 夹具二选一（§3.0·5 原文）——夹具覆盖的守卫不算违反
    registry_guards = extract_registry_guards()
    discovered_guards = {os.path.basename(p) for t, p, cmd in items}
    no_selftest = registry_guards - discovered_guards - fixture_covered_guards(items)
    
    if args.diff_only:
        if no_selftest:
            print(f"[guard_selftest_check {SELF_VERSION}] 差集检测：{len(no_selftest)} 个守卫无 self-test")
            for g in sorted(no_selftest):
                print(f"  ⚠️ {g}")
        else:
            print(f"[guard_selftest_check {SELF_VERSION}] 差集检测：全部守卫均有 self-test ✅")
        return 1 if no_selftest else 0
    
    if args.list:
        for t, p, cmd in items:
            _cmd = ' '.join(cmd[1:]) if cmd else "(需 pytest·本机无执行器=运行期⏭️)"
            print(f"[{t}] {os.path.relpath(p, DEV)}  →  {_cmd}")
        print(f"共发现 {len(items)} 项自测资产")
        if _C_PY_CHOICE:
            _cnt = {}
            for _v in _C_PY_CHOICE.values():
                _cnt[_v.split(":")[0]] = _cnt.get(_v.split(":")[0], 0) + 1
            print("🧰 [C] 解释器选择：" + " · ".join(f"{k}={v}" for k, v in sorted(_cnt.items())))
        if _C_DUP_N[0]:
            print(f"📎 [C] 同内容多副本已去重 {_C_DUP_N[0]} 项（同一文件在包/CI 区多份镜像·计 1 不重复计红）")
        if MISMATCH_REGISTRY:
            print(f"📎 登记错配 {len(MISMATCH_REGISTRY)} 项（名字像测试但无 def test_ 且无 __main__·⛔不计入 ❌·需改名或补测试）：")
            for _m in MISMATCH_REGISTRY[:10]:
                print("    -", os.path.relpath(_m, BASE))
        if no_selftest:
            print(f"\n⚠️ 差集检测：{len(no_selftest)} 个守卫无 self-test（注册表有但自测清单无）")
            for g in sorted(no_selftest):
                print(f"  ⚠️ {g}")
        return 0

    skip_re = re.compile(args.skip) if args.skip else None
    ok = bad = skip = 0
    details = []
    for t, p, cmd in items:
        rel = os.path.relpath(p, DEV)
        if cmd is None:
            # v0.3.4：真 pytest 型且本机无 pytest=环境缺≠判据坏——显式 ⏭️，⛔不静默脱面
            skip += 1
            details.append(f"⏭️ [{t}] {rel} SKIP(真 pytest 型·本机无 pytest=未执行，非通过)")
            continue
        if skip_re and skip_re.search(rel):
            skip += 1
            details.append(f"SKIP [{t}] {rel}")
            continue
        try:
            # v0.2.4（实锤律+归因律）：字节流捕获 + errors="replace"，⛔ 不用 text=True。
            # 病根：macOS awk 多字节告警往 stderr 吐裸字节，text=True 严格解码抛
            # UnicodeDecodeError → 被下面 except 吞成 "❌ 异常" = 把聚合层自己的解码故障
            # 记在夹具头上（夹具实跑 20/20 绿）。假红比没门禁更糟。
            r = subprocess.run(cmd, capture_output=True, timeout=args.timeout, cwd=os.path.dirname(p))
            out = (r.stdout or b"").decode("utf-8", "replace")
            errb = (r.stderr or b"").decode("utf-8", "replace")
            rc, tail = r.returncode, out.strip().splitlines()[-1:]
            tail = tail[0][:80] if tail else ""
            if rc == 77:
                # 2026-11-03 新增（根治"环境不具备被判红"）：约定 rc=77=SKIP（如需要本地服务/专用依赖），
                #   与"断言失败"分开计——环境缺 ≠ 判据坏（C259 能力边界写进读数·⛔不冒充核过）。
                skip += 1
                details.append(f"⏭️ [{t}] {rel} SKIP(rc=77·环境不具备) :: {tail}")
            elif rc == 0:
                ok += 1
                details.append(f"✅ [{t}] {rel} :: {tail}")
            else:
                bad += 1
                err = (errb or out).strip().splitlines()
                errtail = err[-1][:120] if err else ""
                details.append(f"❌ [{t}] {rel} rc={rc} :: {errtail}")
        except subprocess.TimeoutExpired:
            bad += 1
            details.append(f"❌ [{t}] {rel} 超时(>{args.timeout}s)")
        except Exception as e:
            bad += 1
            details.append(f"❌ [{t}] {rel} 异常: {type(e).__name__}: {str(e)[:120]}")

    total = ok + bad
    if bad:
        verdict = f"{bad} 项红"
    elif skip:
        # v0.3.4：全绿话术带覆盖注记——「❌0」只证明跑过的项，⛔不证明发现面全部跑过
        verdict = f"全绿（⚠️ {skip} 项未跑·{skip} 项 SKIP≠已核·读数勿读成全覆盖）"
    else:
        verdict = "全绿"
    print(f"[guard_selftest_check {SELF_VERSION}] 自测资产 {len(items)} 项：✅{ok} ❌{bad} ⏭️{skip} —— {verdict}")
    for d in details:
        print("  " + d)
    
    # v0.2 差集检测结果（v0.3.6：单件模式不打差集——121 项存量欠账刷屏=秒级反馈的噪声反例·§12.4 相关性；
    #   日志仍全量留痕，差集独立通道 --diff-only 不受影响）
    if no_selftest and not only_mode:
        print(f"\n⚠️ 差集检测：{len(no_selftest)} 个守卫无 self-test（§3.0·5 纪律①违反）")
        for g in sorted(no_selftest):
            print(f"  ⚠️ {g}")
    
    log_line(f"[{'OK' if bad == 0 else 'BAD'}] 自测聚合 {len(items)} 项：✅{ok} ❌{bad} ⏭️{skip}")
    log_line("  " + " | ".join(details))
    if no_selftest:
        log_line(f"[WARN] 差集检测：{len(no_selftest)} 个守卫无 self-test: {', '.join(sorted(no_selftest))}")
    
    # v0.2 严格模式：差集非空也视为失败
    # v0.2.3 修正（ZCode·postedit 闸反哺）：strict 只看**执行红**（bad）——差集是历史欠账
    # （49 个存量无自测），计入 strict=欠账清零前 --strict 恒红=所有依赖方（zcode_config_guard
    # postedit 闸等）永久误报=闸不可用（狼来了）。差集显形已有独立通道（--diff-only 退出码）。
    return (1 if bad else 0) if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
