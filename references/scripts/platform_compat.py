#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""platform_compat.py — 布洛陀安装包跨平台兼容性检查（Phase X-PKG 第5检查项）
================================================================
检测：.sh/.ps1 双平台配对、编码(UTF-8无BOM)、换行符(\r\n残留)、
      shebang 正确、路径分隔符（反斜杠残留）、
      单平台路径假设（检查⑩·1.6）、发布者工具泄漏（检查⑪·1.6）、
      共享中心目录名硬编码（检查⑫·1.6）、孪生件形状对账（检查⑬·条文68·2026-10-21）、
      空/近空脚本件（检查⑭·2026-10-23 v2.2.10 Win 阻断根治·件数守恒≠内容守恒）。
退出码：0=通过  1=有缺陷  2=参数错误
"""
import ast
import fnmatch
import os
import re
import sys
import json
from pathlib import Path

# Windows 控制台 UTF-8 守卫：cp1252 代码页下 print emoji/中文 会 UnicodeEncodeError
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8")
    _sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def _walk(root, pattern="*"):
    """`Path.rglob()` 的并发安全替身（D5 根治·2026-12-01·Qoder Desktop）。

    病灶：rglob 是惰性生成器——`generate_release.py --check` 的并行门禁在遍历途中清
    `__pycache__` 时，它会下降进已消失的目录抛 FileNotFoundError；单跑永不复现，
    红起来被读成"包有缺陷"，实际是检查器自己踩空（11-17 卡 D5）。

    本替身自写栈遍历：目录 scandir 失败或条目 stat 抛 OSError 一律跳过（该件此刻已不在包内），
    返回**已物化的文件列表**。与 rglob 的等价性：调用点全部先 `is_file()` 过滤或按后缀/文件名
    匹配，无目录依赖（`is_dir()` 只出现在 iterdir 站点），故"只回文件"不改变判定语义。
    判定逻辑一律留在各检查函数内——本函数只管"看得见什么"，不管"算不算缺陷"。
    """
    root = Path(root)
    out, stack = [], [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            try:
                isdir = e.is_dir(follow_symlinks=False)
            except OSError:
                continue
            if isdir:
                stack.append(Path(e.path))
            elif fnmatch.fnmatch(e.name, pattern):
                out.append(Path(e.path))
    return out


DEFAULT_PKG = Path.home() / "记忆共享中心/发布库/五层记忆系统/布洛陀-安装包"

# 需要双平台配对的脚本（.sh 必须有对应 .ps1）
PAIRED_SCRIPTS = [
    ("rollback.sh", "rollback.ps1"),
    ("references/skills/restore-my-skills.sh", "references/skills/restore-my-skills.ps1"),
    ("references/记忆琥珀/scripts/amber_backup.sh", "references/记忆琥珀/scripts/amber-backup.ps1"),
    ("references/记忆琥珀/scripts/amber_pin.sh", "references/记忆琥珀/scripts/amber-pin.ps1"),
]


def check_paired_scripts(pkg: Path) -> list:
    """检查双平台脚本配对。"""
    issues = []
    for sh, ps1 in PAIRED_SCRIPTS:
        sh_exists = (pkg / sh).exists()
        ps1_exists = (pkg / ps1).exists()
        if sh_exists and not ps1_exists:
            issues.append(f"缺 Win 版: {sh} 有但 {ps1} 缺失")
        elif ps1_exists and not sh_exists:
            issues.append(f"缺 Mac 版: {ps1} 有但 {sh} 缺失")
        elif not sh_exists and not ps1_exists:
            issues.append(f"双平台均缺: {sh} / {ps1}")
    return issues


def check_encoding_and_lineendings(pkg: Path) -> list:
    """检测编码问题：BOM、.sh 文件的 \\r\\n 换行。"""
    issues = []
    for f in _walk(pkg):
        if not f.is_file():
            continue
        if "__pycache__" in f.parts or ".git" in f.parts:
            continue
        if f.name.endswith(".bak") or f.name == ".DS_Store":
            continue

        suffix = f.suffix.lower()
        if suffix not in (".sh", ".ps1", ".py", ".md"):
            continue

        try:
            raw = f.read_bytes()
        except (PermissionError, OSError):
            continue

        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）

        # BOM 检测（.sh/.py 不应有 BOM；.ps1 带 BOM 是 PowerShell 推荐做法）
        #   多 BOM 检测（2026-10-18 Loop轮·Agent B⑪根治）：win-verify.ps1 头部双 BOM 实证
        #   ——PS 容忍但 py/工具链敏感，且"有 BOM"判据对 ≥2 连 BOM 失明=盲区，此处收口。
        if raw.startswith(b"\xef\xbb\xbf") and suffix != ".ps1":
            issues.append(f"UTF-8 BOM 残留: {rel}")
        if raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"):
            issues.append(f"多重 BOM（≥2 连）: {rel}")

        # .sh 文件不应有 \r\n（Mac/Linux 上会报错）
        if suffix == ".sh" and b"\r\n" in raw:
            issues.append(f".sh 文件含 CRLF 换行(Mac不兼容): {rel}")

    return issues


def check_shebang(pkg: Path) -> list:
    """检查脚本 shebang 行。"""
    issues = []
    for f in _walk(pkg):
        if not f.is_file():
            continue
        if "__pycache__" in f.parts or ".git" in f.parts:
            continue
        if f.name.endswith(".bak"):
            continue

        suffix = f.suffix.lower()
        if suffix not in (".sh", ".py"):
            continue

        try:
            first_line = f.read_text(encoding="utf-8").split("\n", 1)[0]
        except (UnicodeDecodeError, PermissionError):
            continue

        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）

        if suffix == ".sh":
            if not first_line.startswith("#!"):
                issues.append(f".sh 缺 shebang: {rel}")
            elif "bash" not in first_line and "sh" not in first_line:
                issues.append(f".sh shebang 异常({first_line[:30]}): {rel}")

        elif suffix == ".py":
            # Python 脚本建议有 shebang 但非强制（只在可执行时需要）
            pass  # 不强制

    return issues


def check_backslash_paths(pkg: Path) -> list:
    """检测 .md/.py 文件中的反斜杠路径（Windows 路径格式残留）。"""
    issues = []
    refs = pkg / "references"
    if not refs.exists():
        return issues

    # 只检测 .md 和 .py（最可能混入路径的）
    for f in _walk(refs):
        if not f.is_file():
            continue
        if f.suffix.lower() not in (".md", ".py"):
            continue
        if "__pycache__" in f.parts or f.name.endswith(".bak"):
            continue

        try:
            content = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, PermissionError):
            continue

        # 匹配 C:\Users\ 或 D:\xxx\ 等 Windows 绝对路径（排除教学示例和检测逻辑注释）
        for line_no, line in enumerate(content.splitlines(), 1):
            if re.search(r'[A-Z]:\\(?:Users|个人AI)', line):
                # 教学示例/文档表格/代码注释 = 合法引用，不报
                if any(kw in line for kw in ("违规", "⛔", "DO NOT", "示例", "只抓", "example")):
                    continue
                if line.strip().startswith("#"):
                    continue
                issues.append(f"Windows绝对路径残留: {f.relative_to(pkg)}:{line_no}")
                break

    return issues


# ── 检查⑩ 判据常量（提到模块级=供 --self-test 变异注入·⛔不是判据放宽）──
_LP_LINE_MARKERS = ("Windows", "macOS", "Mac", "Linux", "Unix", "平台", "⛔", "示例", "example")
_LP_HEADING_MARKERS = ("Windows", "macOS", "Mac", "Linux", "Unix", "平台")
# ⚠️2026-11-12 修仪器（建 --self-test 正例逐豁免形态必绿时当场暴露）：原写法是 raw 串里的
#   双反斜杠 r"...|\\$env:TEMP|\\u5e73台分支|\\u7b49价替换" —— regex 读作「字面反斜杠 + $env/u5e73…」，
#   于是文档承诺的三种豁免形态里 **$env:TEMP / 平台分支 / 等价替换 两支永不可能命中**，
#   只有 %TEMP% 那支真生效（今晚守卫编写规范的豁免恰好写的 %TEMP% 才没被这颗哑弹坑到）。
#   仪器比自己的文档更严＝使用者按文档声明却仍被红，下一步就是"顺手把检查调松"——病根在弹不在人。
_LP_DECL_RE = re.compile(r"Windows.*(%TEMP%|\$env:TEMP|平台分支|等价替换)")
_LP_TMP_RE = re.compile(r"/tmp/[A-Za-z0-9_\-{]")  # 具体路径才算，/tmp/* 泛指不算
# 非运行时指令的叙述形态（表格行=对照数据；下列关键词行=反例/禁令叙述），命中即不算违规。
_LP_CONTENT_SKIP_KEYS = ("违规", "⛔DO NOT", "禁止", "固化", "变更说明")
_LP_TABLE_ROW_PREFIX = "|"

# ── 检查⑩ 增判据常量（2026-12-12 WB端反馈#12 元问题根治·guards阶段）──
# 病根：`startswith(pre + "/")` 这类前缀判据把分隔符硬拼成正斜杠——Windows 下
#   realpath/relpath/relative_to 全出反斜杠 ⇒ 判据恒假 ⇒ 守卫/检查静默失效族
#   （skill_write_gate_guard L242 实证：写入门卫自装机起从未拦截）。
#   检查⑩ 原 /tmp/ 判据抓不到它（拼接分隔符≠硬编码绝对路径·静态看是普通字符串）。
# 豁免（显形原则）：
#   a) 行含 os.sep / normcase( / normpath( ——判据已是正确形或已归一；
#   b) 自测夹具函数体（self_test/selftest/test_*/fixture 命名·合成数据非运行面；
#      由 _SWP_FIXTURE_SKIP 开关·变异可证承重）；
#   c) _SWP_DECLARED 声明豁免表（逐条带理由·键=文件名+行内片段·改行须重新登记防静默漂移）。
_SWP_RE_CONCAT = re.compile(r"\+\s*[\"']/[\"']")
_SWP_RE_CALL = re.compile(r"(startswith|endswith)\s*\(")
_SWP_EXEMPT_KEYWORDS = ("os.sep", "normcase", "normpath")  # 不带括号：修后判据行的豁免以行尾注释声明归一（如「normpath（上行）」）·词级命中即可
_SWP_FIXTURE_SKIP = True
_SWP_DECLARED = (
    # (文件名, 行内片段, 理由)——片段必须唯一锚定该判据行
    ("plugin_path_rewrite.py", "t.startswith(pref + ",
     "合法例外：key_for(tail) 两侧均为 AST 字符串常量（源码字面路径解析·非 fs 路径），分隔符拼接与平台无关"),
)


def _swp_hit(line: str) -> bool:
    """行内是否存在 startswith/endswith(... + 分隔符字面) 形态（两段式：调用名 + 拼接分隔符）。"""
    m = _SWP_RE_CALL.search(line)
    if not m:
        return False
    return bool(_SWP_RE_CONCAT.search(line[m.start():]))


def _swp_scan(pkg: Path) -> list:
    """检查⑩ 增判据：.py 运行代码里的前缀判据硬拼分隔符（豁免 a/b/c 见常量注）。"""
    issues = []
    for f in _walk(pkg, "*.py"):
        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, PermissionError, OSError):
            continue
        skips = set()
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None
        if tree is not None:
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    nm = node.name.lower()
                    if ("self_test" in nm or "selftest" in nm
                            or nm.startswith("test_") or "fixture" in nm):
                        skips.update(range(node.lineno,
                                           (node.end_lineno or node.lineno) + 1))
            # docstring 行区间 = 文档面非运行面（⛔检查器不咬文档引述的旧形态字样）
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.FunctionDef,
                                     ast.AsyncFunctionDef, ast.ClassDef)):
                    body = getattr(node, "body", [])
                    if body and isinstance(body[0], ast.Expr) \
                            and isinstance(body[0].value, ast.Constant) \
                            and isinstance(body[0].value.value, str):
                        skips.update(range(body[0].lineno,
                                           (body[0].end_lineno or body[0].lineno) + 1))
        for i, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if _SWP_FIXTURE_SKIP and i in skips:
                continue
            if not _swp_hit(line):
                continue
            if any(k in line for k in _SWP_EXEMPT_KEYWORDS):
                continue
            if any(snip in line for fn, snip, _r in _SWP_DECLARED if fn == f.name):
                continue
            issues.append("前缀判据硬拼分隔符(检查⑩增判据): %s:%d" % (rel, i))
    return issues


def check_unix_path_assumption(pkg: Path) -> list:
    """检查⑩（1.6）：.md 运行时指令中硬编码 /tmp/ 具体路径且无平台声明。
    背景：awaken v7.16→v7.20 硬编码 Unix 心跳路径，Windows 无 /tmp → 全员永远误报（实际复发史）。
    豁免（任一命中即合法）：
      a) 命中行自身含平台标记（Windows/macOS/Mac/Linux/Unix/平台/⛔/示例/example）
      b) 命中行所属章节的任一级标题含平台标记（如 §10.2 macOS 故障排查）
      c) 文件内存在跨平台声明行（同行含 Windows 与 %TEMP%/$env:TEMP/平台分支/等价替换之一）
    判据自证：`--self-test`（负例必红＋6 类正例必绿＋4 处变异必红·2026-11-12 补·
      由 three_way_gate ⑤包内行为腿每次发布随跑）。
    """
    issues = []
    line_markers = _LP_LINE_MARKERS
    heading_markers = _LP_HEADING_MARKERS
    decl_re = _LP_DECL_RE
    tmp_re = _LP_TMP_RE

    for f in _walk(pkg, "*.md"):
        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        if "CHANGELOG" in f.name or "__pycache__" in f.parts:
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, PermissionError):
            continue

        has_decl = any(decl_re.search(l) for l in lines)
        heading_stack = {}  # level -> text
        for i, line in enumerate(lines):
            m = re.match(r"^(#{1,6})\s+(.*)", line)
            if m:
                lvl = len(m.group(1))
                heading_stack[lvl] = m.group(2)
                for deeper in list(heading_stack):
                    if deeper > lvl:
                        del heading_stack[deeper]
                continue
            if not tmp_re.search(line):
                continue
            # 跳过表格行与反例/禁止/固化叙述行（非用户端执行指令；检查器注释明定"运行时指令"）
            if line.strip().startswith(_LP_TABLE_ROW_PREFIX):
                continue
            if any(k in line for k in _LP_CONTENT_SKIP_KEYS):
                continue
            if any(k in line for k in line_markers):
                continue
            if any(any(k in h for k in heading_markers) for h in heading_stack.values()):
                continue
            if has_decl:
                continue
            issues.append(f"单平台路径假设(/tmp/无平台声明): {rel}:{i+1}")

    # 检查⑩ 增判据（2026-12-12）：.py 运行代码前缀判据硬拼分隔符（反馈#12 元问题）
    issues += _swp_scan(pkg)
    return issues


# ── 检查⑩ 夹具数据（--self-test 用·合成件，⛔不是真包样本）──
_LP_ST_INSTR = "运行 python3 /tmp/probe_a.py 取实时读数。"   # 无平台标记的运行时指令（负例内核）
_LP_ST_FILES = {
    # 负例：判据必须开火
    "N1_neg_plain.md": "# 取证\n\n" + _LP_ST_INSTR + "\n",
    # 正例·豁免c 文件级声明的四种承诺形态（其中三种历史上是哑弹，见 _LP_DECL_RE 上方注）
    "P_decl_pctemp.md": "# 临时目录\n\n本件在 Windows 端以 %TEMP% 等价替换。\n\n" + _LP_ST_INSTR + "\n",
    "P_decl_envtemp.md": "# 临时目录\n\n本件在 Windows 端写入 $env:TEMP 对应目录。\n\n" + _LP_ST_INSTR + "\n",
    "P_decl_branch.md": "# 临时目录\n\n本件按 Windows / macOS 平台分支取路径。\n\n" + _LP_ST_INSTR + "\n",
    "P_decl_equiv.md": "# 临时目录\n\n本件在 Windows 端做等价替换后执行。\n\n" + _LP_ST_INSTR + "\n",
    # 正例·豁免a 行内标记 / 豁免b 标题标记
    "P_line_marker.md": "# 取证\n\n在 macOS 上" + _LP_ST_INSTR + "\n",
    "P_heading_marker.md": "# 取证\n\n## Windows 路径说明\n\n" + _LP_ST_INSTR + "\n",
    # 正例·泛指路径不算 / 表格行不算 / 禁令叙述不算
    "P_generic.md": "# 清理\n\n清理 /tmp/* 下的全部历史产物。\n",
    "P_table.md": "# 对照\n\n| 心跳路径 | /tmp/probe_c.py |\n",
    "P_narrative.md": "# 禁令\n\n禁止把 /tmp/probe_d.py 当端用户运行时指令。\n",
}
_LP_ST_POSITIVES = tuple(k for k in sorted(_LP_ST_FILES) if not k.startswith("N1"))
# 变异表：(被抽掉的判据常量, 变异值, 必须转红的正例, 说明)。每条豁免都配一个"抽掉它就漏"的反证。
_LP_ST_MUTANTS = (
    ("_LP_DECL_RE", re.compile(r"Windows.*(%TEMP%|\\$env:TEMP|\\平台分支|\\等价替换)"),
     ("P_decl_envtemp.md", "P_decl_branch.md", "P_decl_equiv.md"),
     "声明正则退回双反斜杠哑弹形态（2026-11-12 修仪器前的真实形态）"),
    ("_LP_TMP_RE", re.compile(r"/tmp/"),
     ("P_generic.md",), "泛指 /tmp/* 也算具体路径=判据变严，正例被误伤"),
    ("_LP_LINE_MARKERS", (),
     ("P_line_marker.md",), "行内平台标记豁免被抽掉"),
    ("_LP_HEADING_MARKERS", (),
     ("P_heading_marker.md",), "标题平台标记豁免被抽掉"),
    ("_LP_CONTENT_SKIP_KEYS", (),
     ("P_narrative.md",), "禁令/反例叙述豁免被抽掉"),
    ("_LP_TABLE_ROW_PREFIX", "~",
     ("P_table.md",), "表格行豁免被抽掉"),
)


def _SWP_ST_FILES(qt, sl):
    """检查⑩ 增判据夹具（.py·chr 拼装防自污染：本件源码不得含连续「+ 分隔符字面」形态）。"""
    return {
        # 负例：旧形态必须开火
        "swp_N1_neg.py": "def f(ap, pre):\n    if ap == pre or ap.startswith(pre + " + qt + sl + qt + "):\n        return 1\n",
        # 正例·豁免a：os.sep 正确形
        "swp_P_sep.py": "def f(ap, pre):\n    if ap.startswith(pre + os.sep):\n        return 1\n",
        # 正例·豁免a：归一形态（normpath 关键词在判据行·镜像 memory_pointer 修后形态）
        "swp_P_norm.py": "def f(ap, pre):\n    p = os.path.normcase(os.path.normpath(ap))\n    if p.startswith(pre + " + qt + sl + qt + "):  # rel 已 normpath 归一（上行）\n        return 1\n",
        # 正例·豁免c：声明豁免（文件名与真实件同名→登记表按 basename 命中）
        "plugin_path_rewrite.py": "def key_for(tail, pref):\n    if t.startswith(pref + " + qt + sl + qt + "):\n        return 1\n",
        # 正例·豁免b：自测夹具函数体
        "swp_P_fixture.py": "def self_test():\n    assert x.startswith(y + " + qt + sl + qt + ")\n",
    }


def _SWP_ST_MUTANTS():
    """检查⑩ 增判据变异表：每条豁免/判据各配「抽掉即必翻」的反证（变异可杀·防假绿）。"""
    return (
        ("_SWP_EXEMPT_KEYWORDS", (),
         ("swp_P_norm.py",), "归一豁免被抽掉（正例误伤=判据过严可见）"),
        ("_SWP_FIXTURE_SKIP", False,
         ("swp_P_fixture.py",), "夹具跳过被抽掉（夹具被当运行面=污染可见）"),
        ("_SWP_DECLARED", (),
         ("plugin_path_rewrite.py",), "声明豁免被抽掉（合法例外未显形登记=红可见）"),
    )
    # ⛔致盲型变异（如废掉 _SWP_RE_CONCAT 正则）不进上表：它让负例翻绿而非正例转红，
    #   与本表「转红可证」语义不合——其杀灭职责由基线断言「负例必红 swp_N1_neg」承担
    #   （正则被废 ⇒ 该断言必失败 ⇒ selftest RED）。


def _selftest() -> int:
    """检查⑩ 判据自证（双向夹具·2026-11-12 补·由 three_way_gate ⑤包内行为腿每次发布随跑）。

    为什么必须是夹具而不是"跑一遍真包"：真包此刻 0 红，把判据改松的变异在真包上照样全绿——
    单向绿灯证明不了仪器在开机（缺陷②类）。故每条豁免都配一个"抽掉它就必红"的变异，
    豁免与开火互为反证；且每轮都断言负例仍红，防变异把仪器改成瞎子来凑绿。
    """
    import shutil
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="lp_selftest_"))
    fails = []
    try:
        for name, text in _LP_ST_FILES.items():
            (d / name).write_text(text, encoding="utf-8")

        def _reds():
            return {i.split(": ")[1].split(":")[0]
                    for i in check_unix_path_assumption(d)}

        def _assert(tag, cond, detail):
            print(("  ✅ " if cond else "  ❌ ") + tag + (" — " + detail if detail and not cond else ""))
            if not cond:
                fails.append(tag)

        base = _reds()
        _assert("负例必红 N1_neg_plain", "N1_neg_plain.md" in base,
                "判据不开火=仪器瞎了，本轮所有绿灯不可信")
        _assert("正例必绿 %d 类豁免形态" % len(_LP_ST_POSITIVES),
                not (set(_LP_ST_POSITIVES) & base),
                "误伤名单: %s" % sorted(set(_LP_ST_POSITIVES) & base))

        _qt, _sl = chr(34), chr(47)
        for name, text in _SWP_ST_FILES(_qt, _sl).items():
            (d / name).write_text(text, encoding="utf-8")
        base = _reds()  # swp 夹具已落盘·重算基线（⛔旧 base 不含 .py 腿结果）
        _assert("负例必红 swp_N1_neg（增判据·旧形态必抓）", "swp_N1_neg.py" in base,
                "前缀判据增判据不开火=静默失效族无人守")
        _swp_pos = ("swp_P_sep.py", "swp_P_norm.py", "plugin_path_rewrite.py", "swp_P_fixture.py")
        _assert("正例必绿 增判据 4 类豁免形态", not (set(_swp_pos) & base),
                "增判据误伤名单: %s" % sorted(set(_swp_pos) & base))

        for name, value, must_flip, why in _LP_ST_MUTANTS + _SWP_ST_MUTANTS():
            original = globals()[name]
            try:
                globals()[name] = value
                red = _reds()
                _assert("变异必红 %s" % name,
                        "N1_neg_plain.md" in red and set(must_flip) <= red,
                        "%s｜期望 %s 转红且负例仍红，实得 %s" % (why, list(must_flip), sorted(red)))
            finally:
                globals()[name] = original
    finally:
        shutil.rmtree(d, ignore_errors=True)

    if fails:
        print("SELF-TEST RED: 检查⑩ 判据自证 %d 项未过（负例必红/正例必绿/变异必红）" % len(fails))
        return 1
    print("SELF-TEST GREEN: 检查⑩ 负例1+增判据负例1 + 正例%d+增判据正例4 + 变异%d+增判据变异%d 全过"
          % (len(_LP_ST_POSITIVES), len(_LP_ST_MUTANTS), len(_SWP_ST_MUTANTS())))
    return 0


# 发布者专属工具（安装包不携带，用户端引用必须带降级声明）
_PUBLISHER_TOOLS = [
    "buluotuo-release-sync",
    "changelog-guard",
    "changelog_guard",
    "\u77e5\u8bc6\u8054\u90a6\u5f15\u64ce",  # 知识联邦引擎
    "knowledge_lint",
    "guard-heartbeat-mirror-sync",
]
# 合法降级标记（命中行同行或其后20行内出现即视为已声明降级）
_DEGRADE_MARKERS = ["N/A", "未安装", "发布者工具", "个人工具",
                    "熔断", "降级", "脚本缺失", "不携带", "不阻塞", "不可用"]
# 仅查运行时指令行（动作动词），纯叙述/表格行不查
_INSTR_TOKENS = ("\u2705DO", "python3", "bash ", "Read ", "\u8fd0\u884c", "\u6267\u884c", "Get-Content", "cat ")


def check_publisher_tool_leak(pkg: Path) -> list:
    """检查⑪（1.6）：用户端运行时指令引用发布者专属工具且无降级声明。
    背景：mirror-sync 守护判定无降级 → 安装包用户 100% 永远误报（第二次复发，首次为 changelog-guard）。
    范式：system-logger「N/A（个人工具·未安装）合法终态」。
    范围：references/skills/** + INSTALL.md + references/steps/**（用户端运行时文档）。
    豁免：命中行同行或其后20行内含降级标记（熔断器/降级块紧跟指令块之后，向后看而非向前）；表格行（`|`起始）为契约叙述非指令，不查。

    【已知局限·未来】本检查靠黑名单 _PUBLISHER_TOOLS 枚举工具名，默认放行=清单外的新工具漏报（新工具泄漏需有人手动补进清单才能被抓）。
    治本方向=路径特征法：判据换成“用户端运行指令出现 `/开发工具/` 子路径 + 无降级声明 → FAIL”——发布包不铺开发工具目录，锁物理事实而非工具名，不依赖枚举完全性。
    触发改造：第三次同类复发时，或下次重构 platform_compat 时一并上（需同步重校豁免：clock-loop 自身文档有大量合法 `/开发工具/` 引用，不豁免会自伤）。来源：2026-07-31 mirror-sync 误报复盘时的第一性原理讨论。
    """
    issues = []
    for f in _walk(pkg, "*.md"):
        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        if "CHANGELOG" in f.name or "__pycache__" in f.parts:
            continue
        if not (rel.startswith("references/skills/") or rel == "INSTALL.md" or rel.startswith("references/steps/")):
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, PermissionError):
            continue
        for i, line in enumerate(lines):
            if line.lstrip().startswith("|"):
                continue  # 表格行=契约叙述非运行指令
            if not any(t in line for t in _PUBLISHER_TOOLS):
                continue
            if not any(tok in line for tok in _INSTR_TOKENS):
                continue  # 非运行指令行（叙述/表格/来源注）不查
            window = "\n".join(lines[i:min(len(lines), i + 21)])
            if any(m in window for m in _DEGRADE_MARKERS):
                continue
            tool = next(t for t in _PUBLISHER_TOOLS if t in line)
            # 跳过"X=工具"等式列举（设计规范叙述中的已有机制对应关系，非用户端执行指令）
            if "=" in line and tool in line.split("=", 1)[1]:
                continue
            issues.append(f"发布者工具无降级声明[{tool}]: {rel}:{i+1}")
    return issues


def check_author_path_undeclared(pkg: Path) -> list:
    """检查⑪-治本（v1.7·2026-09-15）：用户运行时文档引用作者侧路径 `开发工具/` 且无降级声明。

    落地「检查⑪ docstring·已知局限·治本方向=路径特征法」——判据锁**物理事实**
    （发布包不铺 `开发工具/` 目录），不依赖 `_PUBLISHER_TOOLS` 黑名单枚举，故清单外新工具
    泄漏亦被抓；覆盖**叙述行**（不止运行指令行），补 检查⑪ 只查运行指令行的漏网。
    范围：references/skills/** + INSTALL.md + references/steps/** 的 .md（用户端运行时文档·
          同 检查⑪ 边界）+ references/templates/用户基本规则-*.md（用户当指令读的规则模板）。
    豁免：CHANGELOG / 台账(decision-room 等) / 表格行(`|`起始·契约叙述非指令) /
          命中行或其后 20 行内含降级标记（复用 检查⑪ 的 _DEGRADE_MARKERS + 作者侧专用标记）。
    来源：2026-09-15 皮叔令「彻底根治·没有尾巴」——growth-box SKILL.md 引用 antibody_guard.sh
          （未随包分发的 Stop 守卫）实锤，同族 3 处已补降级声明。
    """
    markers = _DEGRADE_MARKERS + ["未随包分发", "未随本安装包分发", "作者侧", "发布者侧", "私有引擎"]
    issues = []
    for f in _walk(pkg, "*.md"):
        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        if "CHANGELOG" in f.name or "__pycache__" in f.parts:
            continue
        in_scope = (rel.startswith("references/skills/") or rel == "INSTALL.md"
                    or rel.startswith("references/steps/")
                    or (rel.startswith("references/templates/") and f.name.startswith("用户基本规则-")))
        if not in_scope:
            continue
        if "decision-room" in f.name or "\u53f0\u8d26" in f.name:
            continue  # 机制台账=记录非指令
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, PermissionError):
            continue
        for i, line in enumerate(lines):
            if line.lstrip().startswith("|"):
                continue  # 表格行=契约叙述非指令
            if "\u5f00\u53d1\u5de5\u5177/" not in line:
                continue
            window = "\n".join(lines[i:min(len(lines), i + 21)])
            if any(m in window for m in markers):
                continue
            issues.append(f"作者侧路径引用未声明降级(\u5f00\u53d1\u5de5\u5177/): {rel}:{i+1}")
    return issues


# ── P1 反哺检查（2026-08-11）──
# Unix-only 模块：仅 POSIX 系统存在，Windows 上 import 即 ImportError 崩脚本
UNIX_ONLY_MODULES = ("fcntl", "grp", "resource", "termios", "tty", "pwd", "posix")
_UNIX_NAME_RE = re.compile(r'\b(?:' + "|".join(UNIX_ONLY_MODULES) + r')\b')


def _is_in_try_block(tree: ast.AST, target: ast.AST) -> bool:
    """判断 target 节点是否位于某个 try 语句块内（try/except/else/finally 全部子体）。"""
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            for sub in ast.walk(node):
                if sub is target:
                    return True
    return False


def _import_is_guarded(src: str, node: ast.AST, parents: dict) -> bool:
    """该导入节点是否有有效守卫（v2.2.10 根治·替代全文信号豁免）。

    守卫三形态：
      ① 祖先 Try 且任一 handler 捕 ImportError/ModuleNotFoundError/Exception/裸 except；
      ② 祖先 If 且 test 源码引用 sys.platform 或 os.name（嵌套平台条件导入）；
      ③ 同代码块内**前置兄弟语句**是平台 If（`if not sys.platform...: return`
         早退守卫后再 import——path_migration_sweep_guard.py:105 pwd 实证形态）。
    ⛔ 不认「全文任意位置出现平台信号」——100KB 脚本里一处 sys.platform 曾把
    整文件的导入检查全部豁免（search_kb.py L226 fcntl 实证·Windows import 即崩）。
    """
    def _is_platform_if(n):
        if not isinstance(n, ast.If):
            return False
        seg = ast.get_source_segment(src, n.test) or ""
        return "sys.platform" in seg or "os.name" in seg

    cur = parents.get(node)
    while cur is not None:
        if isinstance(cur, ast.Try):
            for h in cur.handlers:
                if h.type is None:  # 裸 except
                    return True
                names = []
                if isinstance(h.type, ast.Name):
                    names = [h.type.id]
                elif isinstance(h.type, ast.Tuple):
                    names = [e.id for e in h.type.elts if isinstance(e, ast.Name)]
                if any(n in ("ImportError", "ModuleNotFoundError", "Exception") for n in names):
                    return True
        if _is_platform_if(cur):
            return True
        # ③ 前置兄弟平台守卫：仅当 node 是 cur 的直接子节点时，看它之前的
        #    直接兄弟（⛔不看导入位置之后的 If——那不算守卫·防误免）
        _direct = list(ast.iter_child_nodes(cur))
        if any(s is node for s in _direct):
            for sib in _direct:
                if sib is node:
                    break
                if _is_platform_if(sib):
                    return True
        cur = parents.get(cur)
    return False


def check_unix_only_imports(pkg: Path) -> list:
    """P1（2026-08-11 反哺）：跨平台 .py 顶层 import Unix-only 模块且无守卫→Windows 崩溃。
    背景：Qoder系加强包 route_unknown_unknown.py 旧版顶层 `import fcntl`（仅 Unix），
          Windows 全新安装 [2/8] 中止。权威源已改为 try/except 守卫（见主包同文件）；
          本检查抓"仍无守卫"的副本/新包。
    判定：模块级 Import/ImportFrom 命中 UNIX_ONLY_MODULES，且文件内无 try 守卫包裹该导入、
         也无 sys.platform/os.name 条件导入信号→FAIL。
    """
    issues = []
    for f in _walk(pkg, "*.py"):
        if not f.is_file():
            continue
        if "__pycache__" in f.parts or ".git" in f.parts or f.name.endswith(".bak"):
            continue
        try:
            src = f.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue  # 文件在遍历/读取之间消失：显式跳过，不让竞态崩溃整轮检查
        except (UnicodeDecodeError, PermissionError):
            continue
        # 2026-12-06 批B 性能根治（1728 文件包实测本检查 45.65s=全量门禁最大单点）：
        #   UNIX_ONLY_MODULES 仅 7 个裸名——文本内不含任何模块名 ⇒ 必无对应 Import 节点
        #   （AST 复核判据的等价前置，⛔非放宽：命中候选仍全部过 AST + 祖先链守卫）。
        #   动态 __import__("fcntl") 形态旧判据本就不查（只认 Import/ImportFrom 节点），不受影响。
        if not _UNIX_NAME_RE.search(src):
            continue
        try:
            tree = ast.parse(src, filename=str(f))
        except SyntaxError:
            continue
        # 2026-10-23 v2.2.10 Win 阻断根治：旧判据 has_platform_signal（全文出现
        # sys.platform/os.name 即豁免整文件）被 100KB 的 search_kb.py 一票绕过——
        # 它 L510 有 sys.platform，L226 的 import fcntl 便无人看守 ⇒ Windows import 即崩。
        # 修法：豁免从「全文信号」收窄为「该导入节点的祖先链守卫」——
        #   ① 祖先 Try 且 handler 捕 ImportError/ModuleNotFoundError/Exception/裸 except；或
        #   ② 祖先 If 且 test 源码含 sys.platform/os.name（平台条件导入）。
        # ⛔ 不再认「全文任意位置出现平台信号」——那一票豁免曾被一次打穿（判据缺陷≠包缺陷）。
        parents = {}
        for _p in ast.walk(tree):
            for _c in ast.iter_child_nodes(_p):
                parents[_c] = _p
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                mods = [node.module.split(".")[0]] if node.module else []
            else:
                continue
            hit = [m for m in mods if m in UNIX_ONLY_MODULES]
            if not hit:
                continue
            if _import_is_guarded(src, node, parents):
                continue  # 该导入确有守卫，安全
            issues.append(f"Unix-only导入无守卫[{','.join(hit)}]: {f.relative_to(pkg)}:{node.lineno}")
    return issues


# 安装器脚本（跨平台部署器双端）
_INSTALLER_SCRIPTS = ("setup.sh", "setup.ps1")
# 资产名提取的合法扩展名（避免抓版本号/纯路径串等非资产）
_ASSET_EXT = (".py", ".sh", ".ps1", ".md", ".json", ".yml", ".yaml", ".txt", ".command", ".bin")


def _extract_asset_names(path: Path) -> set:
    """从安装脚本中提取被引用（cp/copy/操作）的文件名集合（取 basename）。"""
    names = set()
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except (PermissionError, OSError):
        return names
    for line in lines:
        for m in re.finditer(r'["\']([^"\']+\.[A-Za-z0-9]+)["\']', line):
            base = m.group(1).split("/")[-1]
            if base.lower().endswith(_ASSET_EXT):
                names.add(base)
    return names


def check_installer_asset_parity(pkg: Path) -> list:
    """P1（2026-08-11 反哺）：安装器双端(setup.sh/ps1)引用资产名必须对称。
    背景：Qoder系加强包 setup.sh 与 setup.ps1 引用了不同文件名→Windows 端缺资产。
    判定：pkg 下若同时存在 setup.sh 与 setup.ps1，解析两端各自引用的文件名集合做对称 diff，
         任一端引用了另一端不存在的文件名→FAIL。两端均缺失→跳过（非安装器型包，不适用）。
    """
    sh = pkg / "setup.sh"
    ps1 = pkg / "setup.ps1"
    if not sh.exists() and not ps1.exists():
        return []  # 非安装器型包，跳过
    if sh.exists() and not ps1.exists():
        return ["缺 Win 安装器: setup.sh 有但 setup.ps1 缺失"]
    if ps1.exists() and not sh.exists():
        return ["缺 Mac 安装器: setup.ps1 有但 setup.sh 缺失"]
    sh_files = _extract_asset_names(sh)
    ps1_files = _extract_asset_names(ps1)
    issues = []
    for name in sorted(sh_files - ps1_files):
        issues.append(f"Mac安装器引用但Win端缺失资产: {name}")
    for name in sorted(ps1_files - sh_files):
        issues.append(f"Win安装器引用但Mac端缺失资产: {name}")
    return issues


# ── P1 反哺检查（2026-08-11·Windows 钩子失效反馈）──
# Windows 安装包用裸 `python` + 正斜杠路径 → 裸 python 被「应用执行别名」劫持→微软商店/失败；
# 正斜杠 C:/... 经 Git Bash(MSYS) 调度被路径转换误改 → 钩子静默失效（【🕳️】段永不路由）。
# 治本：Windows 段一律用 WorkBuddy 自带 python.exe 绝对路径(glob versions/*/python.exe) + MSYS_NO_PATHCONV=1 前缀。
_BUNDLED_PY_MARKER = "binaries/python"


def _has_bundled_py(seg: str) -> bool:
    """分隔符不敏感地判断"这段是否已用自带 python.exe 绝对路径"。

    根因修复（2026-10-01·假红根治）：文档里的路径按 Windows 原生写法是
    `.workbuddy\\binaries\\python\\versions\\*\\python.exe`（反斜杠），而原判据用
    正斜杠字面量 `in body` 匹配 ⇒ 匹配不上，于是**"声明自带绝对路径的那一行本身"**
    被判成"Windows 块裸 python 调用"——门禁把合规写法报成违规，长期 1 项红。
    归一只发生在比较前（`\\`→`/`），⛔不放宽语义：仍要求 binaries/python 确实在场。
    族：PAT-059（字面锚点不容书写变体→机器静默失配）。
    """
    return _BUNDLED_PY_MARKER in seg.replace("\\", "/")
_WIN_SIGNALS = ("MSYS_NO_PATHCONV", "$env:", "Get-ChildItem", "Get-Date",
                "Test-Path", "Copy-Item", "New-Item")


def check_windows_bare_python(pkg: Path) -> list:
    """P1（2026-08-11 Windows 钩子失效反馈反哺）：安装步骤文档的 Windows 段若用裸
    `python`/`python3` 作解释器（无自带 python 绝对路径）即 FAIL。
    背景：主包 step6-hook-install.md 原 Windows 段写 `python C:/.../route_unknown_unknown.py`，
          Windows 上裸 python 被应用执行别名劫持→钩子永不触发；同模式亦见于 INSTALL.md
          data_contamination_check.py 调用。治本=改用自带 python.exe 绝对路径 + MSYS_NO_PATHCONV=1。
    判定：扫描 INSTALL.md + references/steps/*.md 的代码块；
          仅查 Windows 块(powershell 围栏 / 含 _WIN_SIGNALS 信号)；
          块内出现裸 `python`/`python3` 解释器调用且整块不含 _BUNDLED_PY_MARKER → FAIL。
    macOS/Linux 的 ```bash 块不查(裸 python3 在该环境可用、非本次缺陷)。
    """
    issues = []
    doc_files = []
    steps_dir = pkg / "references" / "steps"
    if steps_dir.is_dir():
        doc_files.extend(sorted(steps_dir.glob("*.md")))
    install_md = pkg / "INSTALL.md"
    if install_md.is_file():
        doc_files.append(install_md)

    fence_re = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
    for path in doc_files:
        try:
            raw = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, PermissionError):
            continue
        # 去除 blockquote 前缀(> )，使引用块内的围栏也能被解析
        text = re.sub(r"(?m)^>\s?", "", raw)
        rel = str(path.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        for m in fence_re.finditer(text):
            lang = m.group(1).lower()
            body = m.group(2)
            is_win = (lang == "powershell") or any(sig in body for sig in _WIN_SIGNALS)
            if not is_win:
                continue
            if _has_bundled_py(body):
                continue  # 已用自带 python 绝对路径，安全
            for ln in body.splitlines():
                s = ln.strip()
                if s.startswith("#"):
                    continue
                if re.search(r"(?i)\bpython3?\b(?=\s|$)", s) and not _has_bundled_py(s):
                    issues.append(f"Windows块裸python调用(应改自带python.exe绝对路径): {rel}")
                    break
    return issues


def check_hardcoded_center_name(pkg: Path) -> list:
    """检查⑫（1.6）：安装脚本硬编码单一"记忆共享中心"目录名为默认值，且无候选探测/环境变量兜底。
    背景：DSH 加强包 v0.1.1 默认值写死 `MEMORY_CENTER="${MEMORY_CENTER:-$HOME/记忆共享中心}"`——
        其他用户共享目录叫"共享中心"/"记忆中心"等 → 不设环境变量直接跑 = 误报"未装布洛陀"。
        Loop 首轮未发现的死角：隐私检查只管"绝对路径泄漏"，没管"默认值写死单一目录名"（适配性死角）。
    判定（确定性 grep·零 LLM 裁决）：
      命中模式 = 赋值语句把 HOME/USERPROFILE + 单一固定目录名拼成默认值（`${VAR:-$HOME/xxx}` / Join-Path）。
      豁免（任一命中即合法）：
        a) 候选目录名列表（循环/数组遍历多个候选名，如 `for cand` / `foreach ($cand` / "候选"）
        b) 自动探测逻辑（find/Test-Path 遍历/glob）
      注：`${VAR:-$HOME/xxx}` 形式的"环境变量优先+默认值写死单一目录"即问题模式本身（环境变量只是手动兜底，
          不是自动适配不同目录名），⛔不作为豁免。
    范围：包内所有 .sh/.ps1 安装/接入脚本（setup*.sh / setup*.ps1 / 顶层 *.sh / *.ps1）。
    豁免：脚本内包含"候选/探测/自动查找/目录名可自定义"任一说明性标记，视为已声明通用化意图（降级为提示不阻断）。
    """
    issues = []
    # 命中模板：`VAR="${VAR:-$HOME/xxx}"` (sh) / `$VAR = ... Join-Path $env:USERPROFILE "xxx"` (ps1)
    sh_re = re.compile(r'^[A-Z_]+="\$\{[A-Z_]+:-\$HOME/[^"}]*\}"$')
    ps1_re = re.compile(r'Join-Path\s+\$env:USERPROFILE\s+"[^"]+"')
    center_hint = ("记忆共享中心", "共享中心", "记忆中心", "布洛陀", "记忆共享")
    generic_hint = ("候选", "探测", "自动查找", "目录名可自定义", "for cand", "foreach ($cand")
    for f in _walk(pkg, "*.sh") + _walk(pkg, "*.ps1"):
        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        if "__pycache__" in f.parts or ".git" in f.parts:
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, PermissionError):
            continue
        has_candidate_loop = False
        hit_line = None
        for i, line in enumerate(lines):
            if any(t in line for t in ("for cand", "foreach ($cand", "候选")):
                has_candidate_loop = True
            if hit_line is None:
                if sh_re.match(line.strip()) and any(h in line for h in center_hint):
                    hit_line = (i + 1, line.strip())
                elif ps1_re.search(line) and any(h in line for h in center_hint):
                    hit_line = (i + 1, line.strip())
        if hit_line is None:
            continue
        if has_candidate_loop:
            continue
        if any(g in "\n".join(lines) for g in generic_hint):
            issues.append(f"⚠️ 共享中心目录名疑似硬编码默认值(有通用化说明·请人工确认): {rel}:{hit_line[0]}")
            continue
        issues.append(f"共享中心目录名硬编码为单一默认值[{hit_line[1]}]: {rel}:{hit_line[0]}")
    return issues


def check_script_center_reachability(pkg: Path) -> list:
    """检查⑪-白名单（v1.8·2026-09-21）：承诺的「脚本中心」路径必须在包内真实存在。

    病根（立场卡 S879「结构性瓶颈须换路径·补优化是给不可优化对象白做工」）：
      检查⑪（黑名单枚举工具名）与 检查⑪-治本（找 `开发工具/` 字样）**共用同一个被
      relocate 改写过的观测面**——relocate 一级映射把作者侧「开发工具/」下的脚本族根参数化为
      `[记忆共享中心]/脚本中心/X`，`开发工具/` 字样随之消失 → 治本那条**结构性失明**；
      黑名单那条靠枚举，清单外新工具必漏。两条各自都对，合起来留缝。

    治本＝**判据换面**：不问「文本里出现了什么工具名」，只问「这条路径端用户机器上存不存在」。
      真源＝包内 `references/scripts/` + `references/hooks/`——install_scripts.py 定义
      「脚本中心 ← references/scripts 全量 + references/hooks」，故白名单即**包内物理构成**，
      不依赖任何外部枚举，新增脚本族自动被覆盖（黑名单「清单外新工具漏报」的已知局限由此消解）。

    ✅DO 覆盖**所有行含表格行**——命令表（逐行给命令）是用户真会照跑的最高危形态；
       不沿用 检查⑪/⑪-治本 的「表格行跳过」边界（那两处为叙述豁免设计，此处语义相反）。
    豁免：命中行或其后 20 行内含降级标记（复用 检查⑪ 的 _DEGRADE_MARKERS + 作者侧专用标记）。

    实证（2026-09-21 首跑）：同一次扫描，黑名单判据报 1 处，本判据报 13 组不可达引用
      （同一设施散在 5 文件）——「枚举完备性假设」即此前漏报之源。
    """
    markers = _DEGRADE_MARKERS + ["未随包分发", "未随本安装包分发", "作者侧", "发布者侧", "私有引擎"]
    script_center = pkg / "references" / "scripts"
    hooks_dir = pkg / "references" / "hooks"
    rx = re.compile(r"脚本中心/([A-Za-z0-9_\-\u4e00-\u9fff][A-Za-z0-9_\-./\u4e00-\u9fff]*)")
    issues = []
    for f in _walk(pkg, "*.md"):
        rel = str(f.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        if "CHANGELOG" in f.name or "__pycache__" in f.parts:
            continue
        in_scope = (rel.startswith("references/skills/") or rel == "INSTALL.md"
                    or rel.startswith("references/steps/")
                    or (rel.startswith("references/templates/") and f.name.startswith("用户基本规则-")))
        if not in_scope:
            continue
        if "decision-room" in f.name or "台账" in f.name:
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, PermissionError):
            continue
        for i, line in enumerate(lines):
            for hit in rx.finditer(line):
                x = hit.group(1).rstrip(".").strip()
                if not x:
                    continue
                # 装后布局别名（2026-10-01 补·假红根治）：install_scripts.py:231-240 会把
                #   `references/知识联邦引擎-min/` → 装成 `脚本中心/知识联邦引擎/`（子目录改名映射）。
                #   原判据 premise 只知「脚本中心 ← references/scripts 全量 + hooks」，不知道这条映射，
                #   于是把装后**确实存在**的路径判成"端用户不可达"——长期 4 项红 = 警报疲劳，
                #   真断点（如 fcntl/裸 python）反而混在里面没人看。
                #   加映射而非放宽：仍要求包内有对应源文件，只是承认改名这一条真实装配事实。
                _alias_hit = False
                for _pre, _alt in (("知识联邦引擎/", "知识联邦引擎-min/"),):
                    if x.startswith(_pre):
                        _p = pkg / "references" / _alt / x[len(_pre):]
                        if _p.exists():
                            _alias_hit = True
                        break
                if (script_center / x).exists() or (hooks_dir / x).exists() or _alias_hit:
                    continue  # 白名单命中 = 端用户可达
                window = "\n".join(lines[i:min(len(lines), i + 21)])
                if any(mk in window for mk in markers):
                    continue
                issues.append("承诺路径端用户不可达(脚本中心/%s 不在包内): %s:%d" % (x, rel, i + 1))
    return issues



def check_skill_index_surface(pkg: Path) -> list:
    """SKILL 索引行 ≡ 包内文件（2026-10-25·作者侧 QA 不随包的机制位）。

    病根（2026-10-25 实捕）：作者侧 QA 入口（run.sh / orchestration_check.sh）已从包面移除，
    但各 Skill 的 SKILL.md 附件索引是**手写**的，仍列着这些入口 → 端用户看到不可用路径。
    一次性人工清理会衰减；本检查把「索引承诺 ≡ 包内文件」变成每次发版的对账。

    判据：
      ① 只看 `references/skills/*/SKILL.md` 的表格行（索引/入口表）；
      ② 反引号内或首列的 `scripts/*.{sh,py,ps1}` 或根 `run.sh` 视为「承诺路径」；
      ③ 目标文件必须在同 Skill 包内存在；
      ④ 缺失时，该行或后 3 行内含「作者侧/不随包/未随包分发/不随发布包」→ 显式豁免；
      ⑤ 其余缺失 = FAIL（下一次同类漂移当场红）。

    负例探针：临时 Skill 写入 `| scripts/不存在.sh |`，本函数必须返回 1 项。
    """
    import re as _re
    skills_dir = pkg / "references" / "skills"
    if not skills_dir.is_dir():
        return []
    pat = _re.compile(r"^(?:scripts/[A-Za-z0-9_./\u4e00-\u9fa5\-]+\.(?:sh|py|ps1)|run\.sh)$")
    markers = ("作者侧", "不随包", "未随包分发", "不随发布包")
    issues = []
    for sk_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        sk_md = sk_dir / "SKILL.md"
        if not sk_md.is_file():
            continue
        try:
            lines = sk_md.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, PermissionError):
            continue
        for i, line in enumerate(lines):
            if not line.strip().startswith("|"):
                continue
            toks = _re.findall(r"`([^`]+)`", line)
            cells = line.split("|")
            first = cells[1].strip() if len(cells) > 1 else ""
            if pat.match(first):
                toks.append(first)
            for tok in toks:
                tok = tok.strip()
                if not pat.match(tok):
                    continue
                if (sk_dir / tok).is_file():
                    continue
                window = "\n".join(lines[i:i + 4])
                if any(m in window for m in markers):
                    continue
                issues.append("%s: 索引承诺 %s 不在包内（作者侧件请标「作者侧·不随包」）" % (sk_dir.name, tok))
    return sorted(set(issues))


DATA = Path(__file__).resolve().parent / "platform_compat_data"  # L3 棘轮基线唯一写点（人工 CLI 调用）


def check_script_pairing_derived(pkg: Path) -> list:
    """跨平台脚本配对·派生式（L1·2026-10-10 刚叔端上补充单 + 皮叔令「Win/mac 都要能用」）。

    病根：旧 `check_paired_scripts` 的判据是一份**手写 PAIRS 清单**（只列 rollback 等几对），
    清单外的 .sh 结构性失明——实测包内 135 件 .sh / 15 件 .ps1，严格无对应 50+ 件而检查报绿。
    手写清单型判据的失效方式是静默的（同 manifest_coverage_check 的整目录前缀豁免假绿，同族第二例）。

    新判据（扫描派生·不依赖人记得登记）：每个 .sh 必须有同名或连字符变体（a_b.sh ↔ a-b.ps1）
    的 .ps1；否则须在 `references/platform-exemptions.json` 登记，且 reason 与 basis
    （机械依据，如件内实测引用 launchd/plist/osascript/fswatch）两字段非空——
    ⛔空壳豁免（只有文件名没理由）＝把假绿从清单搬进豁免册，同罪；⛔整目录前缀豁免。
    """
    ex_path = pkg / "references" / "platform-exemptions.json"
    if not ex_path.exists():
        return ["豁免册缺失：%s（先跑 --gen-exemptions 生成候选，再逐条填 scope/reason/basis）"
                % ex_path.name]
    try:
        data = json.loads(ex_path.read_text(encoding="utf-8"))
    except Exception as e:
        return ["豁免册解析失败（不静默吞）：%s" % e]
    ex = {r.get("file"): r for r in data.get("exemptions", []) if r.get("file")}
    ps_stems = {p.stem for p in _walk(pkg, "*.ps1") if "__pycache__" not in str(p)}
    # 批次9 §4-3 判据演化（63 条 TEST 实证·2026-10-11）：原 blob 含"件自身同名副本"
    # 与"注释提及"，导致任何非 mac_only 豁免必被 cross-check 假红（件名天然印在件内用法行）
    # ⇒ 结构性悖论：真缺口判据把"不适用"逼成"必须补.ps1"。演化后 cross-check 只看
    # **执行形引用**（bash/sh/路径调用），且排除同名副本自串；新增合法 scope：
    #   posix_shell_carried = POSIX shell 由 Windows 承载链执行（Git Bash/钩子承载，basis 须点名承载者）

    # 观察窗=运行路径引用面（2026-10-11 批次6 精化·C-205「先查仪器」）：
    # 只有「可执行/配置面」（.py/.sh/.ps1/.yaml/.yml/.json）里的引用才代表某端会执行它；
    # .md 文档提及不算——INSTALL/steps 里的 bash 行在 Windows 侧由 pwsh 等价段承担，
    # 把文档提及当运行路径会把尺子撑宽成"人人都像缺口"（实测 71→63，8 件仅文档面）。
    corpus = []          # (件, 文本) 对·执行形引用逐个排自串
    for pat in ("*.py", "*.sh", "*.ps1", "*.yaml", "*.yml", "*.json"):
        for f in _walk(pkg, pat):
            if "__pycache__" in str(f) or f.name == "platform-exemptions.json":
                continue
            try:
                corpus.append((f, f.read_text(encoding="utf-8", errors="ignore")))
            except Exception:
                pass
    issues = []
    for p in sorted(_walk(pkg, "*.sh")):
        if "__pycache__" in str(p):
            continue
        rel = str(p.relative_to(pkg)).replace("\\", "/")  # v?·2026-12-12 跨端归一（Windows relative_to 反斜杠→POSIX 斜杠·与字面量判据同形）
        if p.stem in ps_stems or p.stem.replace("_", "-") in ps_stems:
            continue
        rec = ex.get(rel.replace(os.sep, "/"))  # 批次9纠偏P1: Win下rel是反斜杠, 豁免册键恒正斜杠→归一才能命中(Mac os.sep=/无副作用·回归安全)
        # 执行形引用（排除同名副本自串·判据见上批次9注）
        # 2026-12-06 批B 性能根治（311s=全量门禁最大热点）：旧实现对每个 .sh 在**全包文本**上跑
        #   正则 ⇒ O(sh 数 × 包文本量)≈3GB 扫描。等价前置：先按文件名字面子串筛候选件
        #   （C 级 str in），候选件再做正则复核——正则命中必含文件名字面，判据零放宽。
        import re as _re9
        _exec_rx = _re9.compile(r"(bash\s+\S*/" + _re9.escape(p.name) + r"|sh\s+\S*/" + _re9.escape(p.name)
                                + r"|(?<![.\w/-])\./" + _re9.escape(p.name) + r")")
        _cand = [(f, tt) for f, tt in corpus if f.name != p.name and p.name in tt]
        exec_refs = [f for f, tt in _cand if _exec_rx.search(tt)]
        onpath_strict = len(exec_refs) > 0
        onpath_loose = bool(_cand)
        if not rec:
            issues.append("无 .ps1 对应且未登记豁免：%s%s" % (rel, "（在可执行引用面上=真缺口）" if onpath_loose else "（仅文档提及）"))
        elif not (rec.get("reason") or "").strip() or not (rec.get("basis") or "").strip():
            issues.append("豁免登记为空壳（reason/basis 缺一）：%s" % rel)
        elif rec.get("scope") not in ("mac_only", "win_only", "not_on_windows_path", "posix_shell_carried"):
            issues.append("豁免 scope 非法（%s）：%s" % (rec.get("scope"), rel))
        elif rec.get("scope") == "not_on_windows_path" and onpath_strict:
            issues.append("豁免声明 not_on_windows_path 但可执行面仍有执行形引用：%s" % rel)
        elif rec.get("scope") == "posix_shell_carried" and not onpath_strict:
            issues.append("豁免声明 posix_shell_carried 但找不到承载调用（bash/sh/./形），依据存疑：%s" % rel)
    return issues


def check_stdin_encoding(pkg: Path) -> list:
    """stdin 编码对等（L2·刚叔补充单 #1）。

    病根：Windows 宿主按 UTF-8 传 prompt JSON，件里只 reconfigure 了 stdout/stderr，
    `sys.stdin.read()` 走系统 ANSI（GBK）→ 中文标题乱码并写脏会话库。既有编码检查只看
    文件字节（UTF-8 无 BOM/CRLF），看不见**运行时解码面**——判据观察窗与缺陷居住面错配（条文59）。
    判据：凡读 stdin 的件必须有 stdin 侧 UTF-8 处理（reconfigure 或 buffer），缺即 FAIL。
    """
    issues = []
    for p in sorted(_walk(pkg, "*.py")):
        if "__pycache__" in str(p):
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if ("sys.stdin.read(" not in t) and ("sys.stdin.readline(" not in t):
            continue
        if ("sys.stdin.reconfigure" in t) or ("sys.stdin.buffer" in t):
            continue
        issues.append("（Win 侧走 GBK 必乱码）：%s" % p.relative_to(pkg))
    return issues


def check_placeholder_shape_hygiene(pkg: Path) -> list:
    """占位符路径形态卫生（L3·刚叔补充单 #3＝A2 的真根因）。

    双形态两强度（⛔一刀切会把存量变新阻塞）：
    ①双拼畸形（`~/` + 盘符，如 ~/C:/Users/...）→ 零容忍 FAIL：expanduser 对已含盘符路径
      原样拼接的必然产物，出现即坏。
    ②模板 `~/个人AI档案` 前缀行 → 棘轮 baseline：登记基线数，新增即红，⛔要求一次清零。
      baseline 下调只能人工跑 CLI（检查器自身不写，防"自己给自己发绿"）。

    判据绑定结构位置（2026-10-10 自纠）：首版全文扫把**注释里的病历描述**
    （`# 变 ~/C:/Users/... ⇒ expanduser 静默失效`）当成畸形，5 处全是假红＝门禁词自伤
    （条文18⑥ 同族）。故只在代码行的字符串字面量上判，跳过注释行与含反引号的示例。
    """
    issues = []
    dbl = re.compile(r"~/[A-Za-z]:[/\\]")
    ph = "~/个人AI档案"
    n_ph = 0
    for p in sorted(_walk(pkg)):
        if not p.is_file() or "__pycache__" in str(p):
            continue
        if p.suffix not in (".py", ".sh", ".ps1", ".plist", ".json", ".yaml", ".yml", ".md"):
            continue
        try:
            t = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        n_ph += t.count("~/" + ph)
        if p.suffix in (".md", ".json", ".yaml", ".yml"):
            continue
        for i, line in enumerate(t.splitlines(), 1):
            s = line.strip()
            if s.startswith("#") or "`" in line:
                continue
            if ("'" in line or '"' in line) and dbl.search(line):
                issues.append("双拼畸形（字符串字面量内 ~/ + 盘符）→ 端用户必然错根：%s:%s"
                              % (p.relative_to(pkg), i))
    bl = DATA / "placeholder_tilde_baseline.json"
    if not bl.exists():
        # L3根治(2026-10-11 愿景最优解)：②模板前缀棘轮是「作者自管存量回弹」的开发期守卫，
        #   需基线参照；发布态(包内/CI/新用户机)无 platform_compat_data 属设计如此，非产品缺陷。
        #   ⛔不因此判红（否则任何非作者环境都假红=把dev流程硬编码成产品门禁·分类错误）。
        #   用户面保护不受损：①双拼畸形(伤 expanduser 的真缺陷)零容忍已在上方无条件生效。
        #   作者侧登记后(bl.exists)走 else 严格棘轮，本机自校一点不松。
        print("  ℹ️ L3②模板前缀棘轮：基线未随包(发布态正常)→跳过；①双拼畸形零容忍已生效")
    else:
        base = json.loads(bl.read_text(encoding="utf-8")).get("count")
        if base is None:
            issues.append("baseline 无 count 字段（空壳登记）：%s" % bl.name)
        elif n_ph > base:
            issues.append("占位符 ~/ 前缀形态新增：现 %d > 基线 %s（模板行⛔带 ~/ 前缀）" % (n_ph, base))
        else:
            print("  ℹ️ 占位符 ~/ 前缀存量 %d ≤ 基线 %s（待逐个定性收敛）" % (n_ph, base))
    return issues


def gen_exemptions(pkg: Path) -> int:
    """豁免册候选生成（扫描派生·理由/依据留空由人填；空壳会被 L1 判红）。"""
    ps = {p.stem for p in _walk(pkg, "*.ps1") if "__pycache__" not in str(p)}
    cands = [{"file": str(p.relative_to(pkg)), "scope": "", "reason": "", "basis": ""}
             for p in sorted(_walk(pkg, "*.sh"))
             if "__pycache__" not in str(p) and p.stem not in ps and p.stem.replace("_", "-") not in ps]
    out = pkg / "references" / "platform-exemptions.json"
    out.write_text(json.dumps(
        {"_readme": "L1 派生配对豁免册·scope=mac_only|win_only·reason/basis 必填(空壳=判红)·候选由扫描生成",
         "exemptions": cands}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("✅ 豁免册候选 %d 条 → %s" % (len(cands), out.relative_to(pkg)))
    return len(cands)


def update_placeholder_baseline(pkg: Path) -> int:
    """棘轮基线唯一写点（人工 CLI 调用·检查器自身绝不写自己的基线）。"""
    ph = "~/个人AI档案"
    n = 0
    for p in _walk(pkg):
        if p.is_file() and "__pycache__" not in str(p) and p.suffix in (
                ".py", ".sh", ".ps1", ".plist", ".md", ".json", ".yaml", ".yml"):
            n += p.read_text(encoding="utf-8", errors="ignore").count("~/" + ph)
    DATA.mkdir(parents=True, exist_ok=True)
    bl = DATA / "placeholder_tilde_baseline.json"
    bl.write_text(json.dumps({"count": n, "as_of": __import__("datetime").date.today().isoformat(),
                             "note": "L3 棘轮基线·刚叔补充单#3·下调须人工"}, ensure_ascii=False, indent=1),
                  encoding="utf-8")
    print("✅ 基线已登记：%d → %s" % (n, bl))
    return n



def _venv_expr_has_platform_signal(node: ast.AST) -> bool:
    """表达式自身是否直接读取 os.name / sys.platform（不扫全文、不认字符串提示）。"""
    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
            if (sub.value.id, sub.attr) in (("os", "name"), ("sys", "platform")):
                return True
    return False


def _venv_is_function_body_child(child: ast.AST, scope: ast.AST) -> bool:
    """child 是否在函数/lambda 执行体中，而非默认值/装饰器等外层求值表达式。"""
    if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return any(child is stmt for stmt in scope.body)
    if isinstance(scope, ast.Lambda):
        return child is scope.body
    return False


def _venv_in_platform_branch(node: ast.AST, parents: dict, derived_names: set) -> bool:
    """node 是否位于 os.name/sys.platform（含其派生变量）分支的 body/else 中。"""
    child = node
    cur = parents.get(child)
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) \
                and _venv_is_function_body_child(child, cur):
            return False  # 函数体延迟执行，定义处的外层平台分支不能豁免函数体
        if isinstance(cur, (ast.If, ast.IfExp)):
            platform_test = (_venv_expr_has_platform_signal(cur.test)
                             or any(isinstance(n, ast.Name) and n.id in derived_names
                                    for n in ast.walk(cur.test)))
            if isinstance(cur, ast.If):
                in_branch = (any(child is stmt for stmt in cur.body)
                             or any(child is stmt for stmt in cur.orelse))
            else:
                in_branch = child is cur.body or child is cur.orelse
            if platform_test and in_branch:
                return True
        child = cur
        cur = parents.get(cur)
    return False


def _venv_guarded_by_prior_platform_return(node: ast.AST, parents: dict,
                                           derived_names: set) -> bool:
    """同一语句块中，前置平台条件分支是否以 return/raise 终止控制流。

    常见合法形态：if os.name == "nt": return Scripts/python.exe；随后 return bin/python。
    后续语句只在平台条件为假时可达，不能因它不在 else 分支里就误报。
    """
    cur = node
    while cur in parents:
        parent = parents[cur]
        stop_at_function = (isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
                            and _venv_is_function_body_child(cur, parent))
        for field in ("body", "orelse"):
            seq = getattr(parent, field, None)
            if not isinstance(seq, list) or cur not in seq:
                continue
            idx = seq.index(cur)
            for prev in reversed(seq[:idx]):
                if not isinstance(prev, ast.If):
                    continue
                platform_test = (_venv_expr_has_platform_signal(prev.test)
                                 or any(isinstance(n, ast.Name) and n.id in derived_names
                                        for n in ast.walk(prev.test)))
                terminates = (len(prev.body) == 1
                              and isinstance(prev.body[0], (ast.Return, ast.Raise)))
                if platform_test and terminates:
                    return True
        if stop_at_function:
            return False  # 当前函数体内未找到守卫，不跨函数边界借用外层早返回
        cur = parent
    return False


def _venv_parent_function_scope(scope: ast.AST, parents: dict):
    """返回外层函数/lambda 作用域；类命名空间不构成方法的闭包。"""
    cur = parents.get(scope)
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return cur
        cur = parents.get(cur)
    return None


def _venv_platform_derived_names(tree: ast.AST, parents: dict, scope=None) -> set:
    """收集单个词法作用域内由平台条件/平台分支赋值的变量名。

    模块/外层函数派生名可被内层函数读取；兄弟函数的局部派生名不得泄漏。
    """
    if scope is None:
        scope = tree

    def _belongs(node: ast.AST) -> bool:
        cur = parents.get(node)
        while cur is not None and cur is not scope:
            if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                return False
            cur = parents.get(cur)
        return cur is scope

    scope_names = set()
    if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        args = scope.args
        scope_names.update(a.arg for a in (
            list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs)
            + ([args.vararg] if args.vararg else [])
            + ([args.kwarg] if args.kwarg else [])))

    assignments = []
    for node in ast.walk(scope):
        if not _belongs(node):
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            scope_names.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node is not scope:
            scope_names.add(node.name)
        elif isinstance(node, ast.Import):
            scope_names.update(a.asname or a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            scope_names.update(a.asname or a.name for a in node.names)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            scope_names.add(node.name)

        if isinstance(node, ast.Assign):
            assignments.append((node, node.value, node.targets))
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            assignments.append((node, node.value, [node.target]))

    inherited = set()
    if scope is not tree:
        parent_scope = _venv_parent_function_scope(scope, parents)
        inherited = _venv_platform_derived_names(tree, parents, parent_scope or tree)
    derived = inherited - scope_names

    changed = True
    while changed:
        changed = False
        for node, value, targets in assignments:
            names = {n.id for target in targets for n in ast.walk(target)
                     if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
            if not names:
                continue
            value_derived = (_venv_expr_has_platform_signal(value)
                             or any(isinstance(n, ast.Name) and n.id in derived
                                    for n in ast.walk(value)))
            if value_derived or _venv_in_platform_branch(node, parents, derived):
                new = names - derived
                if new:
                    derived.update(new)
                    changed = True
    return derived


def _venv_join_is_platform_derived(node: ast.Call, parents: dict, derived_names: set) -> bool:
    """仅豁免当前 join：身处平台分支，或路径实参直接/间接使用平台派生变量。"""
    if (_venv_in_platform_branch(node, parents, derived_names)
            or _venv_guarded_by_prior_platform_return(node, parents, derived_names)):
        return True
    return any(_venv_expr_has_platform_signal(arg)
               or any(isinstance(n, ast.Name) and n.id in derived_names
                      for n in ast.walk(arg))
               for arg in node.args)


def _venv_scope_for_node(node: ast.AST, parents: dict):
    """返回节点执行时所属的最近函数/lambda 作用域；模块级节点返回 None。"""
    child = node
    cur = parents.get(child)
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) \
                and _venv_is_function_body_child(child, cur):
            return cur
        child = cur
        cur = parents.get(cur)
    return None


def _venv_is_fixture_path(path: Path, pkg: Path) -> bool:
    """仅排除显式 fixtures/tests 目录；不按文件名跳过生产件。"""
    return any(part.lower() in _VENV_FIXTURE_DIRS
               for part in path.relative_to(pkg).parts[:-1])


# L4 双向夹具：负例证明“别处有平台信号”不再一票豁免；正例覆盖分支与派生变量。
# 仅按显式目录排除夹具；文件名含 test/check 的生产件仍必须扫描。
_VENV_FIXTURE_DIRS = {"fixtures", "tests"}
_VENV_ST_FILES = {
    "N1_plain.py": """import os

def pick(root):
    return os.path.join(root, "bin", "python")
""",
    "N2_unrelated_signals.py": """import os
import sys
IS_WIN = os.name == "nt"
PLAT = sys.platform
HINT = "Scripts/python.exe"

def pick(root):
    return os.path.join(root, "bin", "python")
""",
    "N3_nonreturning_platform_branch.py": """import os

def pick(root):
    if os.name == "nt":
        bindir = "Scripts"
    return os.path.join(root, "bin", "python")
""",
    "N4_unused_derived.py": """import os

def pick(root):
    rel = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    return os.path.join(root, "bin", "python")
""",
    "N5_cross_function_scope.py": """import os

def win_pick(root):
    if os.name == "nt":
        pyexe = os.path.join("Scripts", "python.exe")
    else:
        pyexe = os.path.join("bin", "python")
    return os.path.join(root, pyexe)

def bad_pick(root):
    pyexe = ".venv"
    return os.path.join(root, pyexe, "bin", "python")
""",
    "N6_python3.py": """import os

def pick(root):
    return os.path.join(root, "bin", "python3")
""",
    "N7_pip3.py": """import os

def pick(root):
    return os.path.join(root, "bin", "pip3")
""",
    "guard_selftest_check.py": """import os

def pick(root):
    return os.path.join(root, "bin", "python")
""",
    "N9_test_named_production.py": """import os

def pick(root):
    return os.path.join(root, "bin", "python")
""",
    "N10_nested_function_boundary.py": """import os

def outer(root):
    if os.name == "nt":
        def inner():
            return os.path.join(root, "bin", "python")
        return inner
    return None
""",
    "P1_platform_branch.py": """import os

def pick(root):
    if os.name == "nt":
        return os.path.join(root, "Scripts", "python.exe")
    else:
        return os.path.join(root, "bin", "python")
""",
    "P2_derived_variables.py": """import os

def pick(root):
    if os.name == "nt":
        bindir, pyexe = "Scripts", "python.exe"
    else:
        bindir, pyexe = "bin", "python"
    return os.path.join(root, bindir, pyexe)
""",
    "P3_alias_branch.py": """import os
import sys
PLAT = sys.platform

def pick(root):
    if PLAT == "win32":
        return os.path.join(root, "Scripts", "python.exe")
    else:
        return os.path.join(root, "bin", "python")
""",
    "P4_inline_branch.py": """import os

def pick(root):
    return (os.path.join(root, "Scripts", "python.exe") if os.name == "nt"
            else os.path.join(root, "bin", "python"))
""",
    "P5_early_return.py": """import os

def pick(root):
    if os.name == "nt":
        return os.path.join(root, "Scripts", "python.exe")
    return os.path.join(root, "bin", "python")
""",
    "P6_early_return_python3.py": """import os

def pick(root):
    if os.name == "nt":
        return os.path.join(root, "Scripts", "python.exe")
    return os.path.join(root, "bin", "python3")
""",
}
_VENV_ST_FIXTURE_FILES = {
    "fixtures/N1_ignored.py": """import os

def pick(root):
    return os.path.join(root, "bin", "python")
""",
    "tests/N2_ignored.py": """import os

def pick(root):
    return os.path.join(root, "bin", "python3")
""",
}
_VENV_ST_NEGATIVES = tuple(k for k in sorted(_VENV_ST_FILES)
                          if k.startswith("N") or k == "guard_selftest_check.py")
_VENV_ST_POSITIVES = tuple(k for k in sorted(_VENV_ST_FILES) if k.startswith("P"))
_VENV_ST_MUTANTS = (
    ("_venv_in_platform_branch", lambda *args, **kwargs: False,
     ("P1_platform_branch.py", "P3_alias_branch.py", "P4_inline_branch.py"),
     "局部平台分支判定被移除"),
    ("_venv_platform_derived_names", lambda tree, parents, scope=None: set(),
     ("P3_alias_branch.py",), "平台派生变量跟踪被移除"),
    ("_venv_guarded_by_prior_platform_return", lambda *args, **kwargs: False,
     ("P5_early_return.py", "P6_early_return_python3.py"), "早返回平台守卫识别被移除"),
)


def _selftest_venv_platform_form() -> int:
    """L4 自证：负例必红、正例必绿、抽掉局部判据后正例必转红。"""
    import shutil
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="venv_platform_selftest_"))
    fails = []
    try:
        for name, text in list(_VENV_ST_FILES.items()) + list(_VENV_ST_FIXTURE_FILES.items()):
            target = d / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

        def _reds():
            return {issue.split(": ", 1)[1].rsplit(":", 1)[0]
                    for issue in check_venv_platform_form(d)}

        def _assert(tag, cond, detail):
            print(("  [PASS] " if cond else "  [FAIL] ") + tag
                  + (" — " + detail if detail and not cond else ""))
            if not cond:
                fails.append(tag)

        base = _reds()
        _assert("负例必红 %d 类" % len(_VENV_ST_NEGATIVES),
                set(_VENV_ST_NEGATIVES) <= base,
                "漏报名单: %s" % sorted(set(_VENV_ST_NEGATIVES) - base))
        _assert("正例必绿 %d 类" % len(_VENV_ST_POSITIVES),
                not (set(_VENV_ST_POSITIVES) & base),
                "误伤名单: %s" % sorted(set(_VENV_ST_POSITIVES) & base))
        _assert("显式fixtures/tests夹具排除 %d 类" % len(_VENV_ST_FIXTURE_FILES),
                not (set(_VENV_ST_FIXTURE_FILES) & base),
                "夹具误报名单: %s" % sorted(set(_VENV_ST_FIXTURE_FILES) & base))

        original_read_text = Path.read_text
        def _racing_read_text(self, *args, **kwargs):
            if self.name == "N1_plain.py":
                raise FileNotFoundError("simulated vanish")
            return original_read_text(self, *args, **kwargs)
        Path.read_text = _racing_read_text
        try:
            race_issues = check_venv_platform_form(d)
        finally:
            Path.read_text = original_read_text
        _assert("文件消失竞态显形不崩",
                any("L4扫描竞态" in x for x in race_issues),
                "实得 %s" % race_issues[:3])

        for name, value, must_flip, why in _VENV_ST_MUTANTS:
            original = globals()[name]
            try:
                globals()[name] = value
                red = _reds()
                _assert("变异必红 %s" % name,
                        set(_VENV_ST_NEGATIVES) <= red and set(must_flip) <= red,
                        "%s｜期望 %s 转红且负例仍红，实得 %s"
                        % (why, list(must_flip), sorted(red)))
            finally:
                globals()[name] = original
    finally:
        shutil.rmtree(d, ignore_errors=True)

    if fails:
        print("SELF-TEST RED: L4 venv平台派生 %d 项未过" % len(fails))
        return 1
    print("SELF-TEST GREEN: L4 负例%d + 正例%d + 变异%d 全过"
          % (len(_VENV_ST_NEGATIVES), len(_VENV_ST_POSITIVES), len(_VENV_ST_MUTANTS)))
    return 0


def _selftest_unix_only_import_race() -> int:
    """P1 自证：读取竞态遇文件消失时显式跳过，其余文件仍正常检查。"""
    import shutil
    import tempfile
    from unittest.mock import patch

    d = Path(tempfile.mkdtemp(prefix="unix_import_race_selftest_"))
    try:
        (d / "vanishing.py").write_text("import fcntl\n", encoding="utf-8")
        (d / "still_bad.py").write_text("import fcntl\n", encoding="utf-8")
        original = Path.read_text

        def _racing_read(path, *args, **kwargs):
            if path.name == "vanishing.py":
                raise FileNotFoundError(str(path))
            return original(path, *args, **kwargs)

        try:
            with patch.object(Path, "read_text", _racing_read):
                issues = check_unix_only_imports(d)
            ok = (any("still_bad.py" in issue for issue in issues)
                  and not any("vanishing.py" in issue for issue in issues))
            detail = "实得 %s" % issues
        except Exception as exc:
            ok = False
            detail = "%s: %s" % (type(exc).__name__, exc)
    finally:
        shutil.rmtree(d, ignore_errors=True)

    print(("  [PASS] " if ok else "  [FAIL] ")
          + "文件消失竞态显式跳过且其余缺陷仍检出"
          + (" — " + detail if not ok else ""))
    return 0 if ok else 1


def check_venv_platform_form(pkg: Path) -> list:
    """L4：venv/解释器相对路径写死 POSIX 形态即 FAIL。

    覆盖 bin/{python,python3,pip,pip3}。豁免只看当前 os.path.join：身处
    os.name/sys.platform 派生分支、路径实参使用同作用域平台派生变量，或被同块
    前置平台条件 return/raise 守卫。兄弟函数的派生名不得互相豁免；仅显式
    fixtures/tests 目录排除，文件名含 test/check 的生产件仍扫描。
    """
    issues = []
    for f in _walk(pkg, "*.py"):
        if not f.is_file() or "__pycache__" in f.parts or ".git" in f.parts or f.name.endswith(".bak"):
            continue
        if _venv_is_fixture_path(f, pkg):
            continue
        try:
            src = f.read_text(encoding="utf-8")
        except FileNotFoundError:
            issues.append("L4扫描竞态: %s 读取时消失" % f.relative_to(pkg))
            continue
        except OSError as exc:
            issues.append("L4扫描竞态: %s 读取失败（%s）" % (f.relative_to(pkg), exc))
            continue
        except (UnicodeDecodeError, PermissionError):
            continue
        # 2026-12-06 批B 性能根治（57s→秒级·等价前置）：判据只关心 join("bin",…,"python/pip")
        #   形态——文本不同时含 "join" 与 "bin" 的文件必无该调用（单双引号形态均含这两段子串），
        #   ⛔非放宽：候选件仍全套 AST + 平台派生豁免判定。
        if not ("join" in src and "bin" in src):
            continue
        try:
            tree = ast.parse(src, filename=str(f))
        except SyntaxError:
            continue
        parents = {}
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                parents[child] = parent
        derived_cache = {}

        def _derived_for(node):
            scope = _venv_scope_for_node(node, parents)
            if scope not in derived_cache:
                derived_cache[scope] = _venv_platform_derived_names(tree, parents, scope)
            return derived_cache[scope]

        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "join"):
                continue
            _consts = [a.value for a in node.args
                       if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            if "bin" in _consts and any(name in _consts for name in ("python", "python3", "pip", "pip3")):
                if _venv_join_is_platform_derived(node, parents, _derived_for(node)):
                    continue
                issues.append(f"venv形态写死bin/(缺平台分支): {f.relative_to(pkg)}:{node.lineno}")
    return issues


def check_launchd_arg_form(pkg: Path) -> list:
    """检查⑮（2026-10-28·awaken-patrol exit127 死腿两月案·条文7 mac 变体）：
    *.plist(.template) 的 ProgramArguments 禁「带空格命令整串塞单 string」——
    launchd 直 exec 不解析引号，整串被当单个可执行文件名 ⇒ 每次触发必死、零症状。
    判据（确定性 XML 正则零 LLM）：数组元素以 / 开头且含空格且非 shell 串位（前元素非 -c/-lc）⇒ FAIL；
    元素字面 = -lc 或 -c 且后续元素含空格且无 ;/|/$ 多命令信号 ⇒ FAIL（单命令整串形态；多命令串在 bash -c 内合法·slice-watch 案；⛔launchd 直 exec 位无 bash 包裹时同形态必死）。
    """
    issues = []
    for f in _walk(pkg, "*.plist") + _walk(pkg, "*.plist.template"):
        if not f.is_file() or ".git" in f.parts:
            continue
        try:
            txt = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for arr in re.findall(r"<key>ProgramArguments</key>\s*<array>(.*?)</array>", txt, re.S):
            strs = re.findall(r"<string>(.*?)</string>", arr, re.S)
            for i, s in enumerate(strs):
                s = s.strip()
                _prev = strs[i - 1].strip() if i > 0 else ""
                if s.startswith("/") and " " in s and _prev not in ("-c", "-lc"):
                    issues.append(f"launchd整串形态(单arg含空格=exit127死腿): {f.relative_to(pkg)}: {s[:70]}")
                if s in ("-lc", "-c") and i + 1 < len(strs) and (" " in strs[i + 1] and not strs[i + 1].strip().startswith(("-", "/"))) and "|" not in strs[i + 1] and ";" not in strs[i + 1] and "$" not in strs[i + 1]:
                    # 纯可执行+空格路径的 -c 单命令串（多命令/管道/变量归合法包裹）只报最典型形态
                    issues.append(f"launchd -c/-lc 整串形态: {f.relative_to(pkg)}: {strs[i+1].strip()[:70]}")
    return issues


_PS1_NOISE_ANCHOR = re.compile(r"-notmatch[^\n]*(log|tmp|ds_store)", re.I)


def check_twin_semantic_parity(pkg: Path) -> list:
    """检查⑯（2026-10-28·琥珀备份风暴案·条文68语义层延伸）：成对守护件 *.sh↔*.ps1（同目录同词根），
    .ps1 含噪音排除/机制锚信号（notmatch .log 族）而 .sh 无对应信号（grep -vE / 白名单派生）⇒ FAIL。
    病根：Win amber-watch.ps1 已验收的「白名单监听+噪音排除」语义，mac wrapper 未吸收→风暴存活两月。
    保守防假红：仅对能机械配对的守护件族生效；新对加登记不改判据。
    """
    issues = []
    noise_sh = re.compile(r"grep -vE|WHITELIST|whitelist|白名单", re.I)
    for ps1 in _walk(pkg, "*.ps1"):
        if not ps1.is_file() or ".git" in ps1.parts:
            continue
        shp = Path(str(ps1).rsplit(".", 1)[0] + ".sh")
        if not shp.is_file():
            continue
        try:
            ptxt = ps1.read_text(encoding="utf-8", errors="replace")
            stxt = shp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if _PS1_NOISE_ANCHOR.search(ptxt) and not noise_sh.search(stxt):
            issues.append(f"双端语义同构缺失(.ps1有噪音排除锚·.sh无对应机制信号): {ps1.relative_to(pkg).name}↔{shp.name}")
    return issues


def check_twin_section_parity(pkg: Path) -> list:
    """检查⑬（2026-10-21·verify双端同构缺腿反哺·安装包哲学条文68孪生同构律）：
    .sh↔.ps1 孪生文件「文件在位但检查段内容单侧演化」的盲区补腿。
    病根实证：verify.sh 有 §3.0 双口径/§4.6 骨架非空/§4.7 三表闭环三段（10-03~10-15 逐段长出），
    verify.ps1 零覆盖——文件级配对（L1派生式）与资产对称（P1）全绿，段级失明全绿。
    判据=同树 verify_pair_checks.twin_check（⛔此处不手搓第二份判据·单一真源），
    数据面=包内 references/twin-sections.json（脚本哲学§二·四十「类型=数据」：新孪生对=加一条登记）。
    仪器未跑（件缺/台账缺/解析失败）一律显形为 issue——⛔把仪器故障当判据绿。
    """
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import verify_pair_checks as vpc
    except ImportError:
        return ["检查⑬仪器未跑: 同树 verify_pair_checks.py 缺失（仪器故障≠判据通过）"]
    return vpc.twin_check(pkg)


# 脚本类文件最小实体尺寸（字节）——低于此值判「近空/残桩」（检查⑭）
_MIN_SCRIPT_BYTES = 512
# 合法小文件白名单（逐条有据·⛔不静默跳过·新增须附理由）
_EMPTY_OK = {"__init__.py"}
# 合法小件豁免（按包内相对路径·逐条有据·显形不静默·2026-10-23 首跑真包实证三件）
_SMALL_OK_PATHS = {
    "安装兜底.bat": "Win安装兜底启动器·ASCII-only设计·功能性小件",
    "references/成就系统/achievement_notify.sh": "macOS成就通知·osascript单行功能性小件",
    "references/成就系统/scripts/check_achievements.sh": "成就检测包装器·exec python功能性小件",
}
# 最近一次运行的豁免显形记录（main 打印·⛔不静默跳过）
_LAST_EXEMPT = []
# 守护件功能锚：*-install-task.ps1 必须含其一（证明是真脚本不是空壳）
_GUARDIAN_ANCHORS = ("schtasks", "Register-ScheduledTask", "New-ScheduledTaskTrigger")


def check_empty_or_stub_scripts(pkg: Path) -> list:
    """检查⑭（2026-10-23 v2.2.10 Win 阻断根治）：发布面脚本件空/近空检测。

    背景：v2.2.10 发布 zip 内 distill-scheduler-install-task.ps1 只剩 3 字节
    纯 BOM——文件在、guardians.json 声明它、INSTALL.md 引导注册它，五腿判据全绿；
    而空 ps1 被 PS 当合法脚本执行、退出码 0 ⇒ 蒸馏调度守护静默不跑。
    **件数守恒 ≠ 内容守恒**——本检查补「内容非空」这条腿。

    判定：
      · *.ps1/*.sh/*.bat 任一 < 512B ⇒ FAIL（白名单除外·逐条有据）
      · *.py 近空 FAIL，__init__.py 等合法空件白名单放行
      · *-install-task.ps1 全族除尺寸外必须含功能锚（schtasks/Register-ScheduledTask…）
    """
    issues = []
    for f in _walk(pkg):
        if not f.is_file():
            continue
        if "__pycache__" in f.parts or ".git" in f.parts or f.name.endswith(".bak"):
            continue
        suffix = f.suffix.lower()
        if suffix not in (".py", ".ps1", ".sh", ".bat"):
            continue
        if f.name in _EMPTY_OK:
            continue
        try:
            size = f.stat().st_size
        except OSError:
            continue
        rel = f.relative_to(pkg)
        if rel.as_posix() in _SMALL_OK_PATHS:
            _LAST_EXEMPT.append(f"小件豁免[{size}B]: {rel.as_posix()} — {_SMALL_OK_PATHS[rel.as_posix()]}")
            continue
        if size < _MIN_SCRIPT_BYTES:
            issues.append(f"近空脚本件[{size}B<{_MIN_SCRIPT_BYTES}B]: {rel}")
            continue
        if f.name.endswith("-install-task.ps1"):
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if not any(a in text for a in _GUARDIAN_ANCHORS):
                issues.append(f"守护件无功能锚(schtasks/Register-ScheduledTask): {rel}")
    return issues


def main():
    import time as _time
    _t_start = _time.time()
    if "--self-test" in sys.argv:
        rc = _selftest()
        rc_venv = _selftest_venv_platform_form()
        rc_race = _selftest_unix_only_import_race()
        sys.exit(1 if (rc or rc_venv or rc_race) else 0)
    only_author = "--only-author-path" in sys.argv
    _p0 = [x for x in sys.argv[1:] if not x.startswith("--")]
    _pkg0 = Path(_p0[0]).resolve() if _p0 else DEFAULT_PKG
    if "--gen-exemptions" in sys.argv:
        gen_exemptions(_pkg0); sys.exit(0)
    if "--update-placeholder-baseline" in sys.argv:
        update_placeholder_baseline(_pkg0); sys.exit(0)
    _pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    pkg = Path(_pos[0]).resolve() if _pos else DEFAULT_PKG
    if not pkg.exists():
        print(f"ℹ️  包路径不存在，跳过跨平台检查：{pkg}")
        sys.exit(0)

    print(f"🔍 跨平台兼容性检查 · {pkg.name}")
    print()

    # 2026-12-06 安装前置门禁瘦身（v2.2.37·端机反馈批A 出包实测）：
    #   全量 21 项在 1700+ 文件包上 8-10 分钟，而安装前置只需两项判据
    #   （install_scripts._surface_gate_preflight docstring 的设计意图：
    #    检查⑭空/近空件 + P1导入守卫）。全量检查仍归发布链（generate/守卫）跑；
    #   本模式只跑这两项，⛔不改任何判据实现、⛔不降判据强度。
    if "--preflight-only" in sys.argv:
        _pre = [
            ("Unix-only导入守卫(P1)", check_unix_only_imports(pkg)),
            ("空/近空脚本件(检查⑭)", check_empty_or_stub_scripts(pkg)),
        ]
        _bad = 0
        for _name, _issues in _pre:
            if _issues:
                _bad += len(_issues)
                print(f"  ❌ {_name}: {len(_issues)}项")
                for _iss in _issues[:10]:
                    print(f"     {_iss}")
            else:
                print(f"  ✅ {_name}: 通过")
        if _bad:
            print(f"❌ 安装前置内容门禁未通过：{_bad} 项缺陷")
            sys.exit(1)
        print("✅ 安装前置内容门禁通过（preflight-only·2 项）⏱ %.1fs" % (_time.time() - _t_start))
        sys.exit(0)

    all_issues = []
    checks = [
        ("双平台脚本配对", check_paired_scripts(pkg)),
        ("编码/换行符", check_encoding_and_lineendings(pkg)),
        ("Shebang检测", check_shebang(pkg)),
        ("Windows路径残留", check_backslash_paths(pkg)),
        ("单平台路径假设(检查⑩)", check_unix_path_assumption(pkg)),
        ("发布者工具泄漏(检查⑪·advisory·枚举不完备)", check_publisher_tool_leak(pkg), True),
        ("作者侧路径引用未声明(检查⑪-治本)", check_author_path_undeclared(pkg)),
        ("Unix-only导入守卫(P1)", check_unix_only_imports(pkg)),
        ("空/近空脚本件(检查⑭·v2.2.10根治)", check_empty_or_stub_scripts(pkg)),
        ("安装器双端资产对称(P1)", check_installer_asset_parity(pkg)),
        ("Windows裸python调用(P1)", check_windows_bare_python(pkg)),
        ("共享中心目录名硬编码(检查⑫)", check_hardcoded_center_name(pkg)),
        ("承诺路径可达性(检查⑪-白名单)", check_script_center_reachability(pkg)),
        ("SKILL 索引≡包内文件(作者侧QA不随包)", check_skill_index_surface(pkg)),
        ("跨平台脚本配对·派生式(L1)", check_script_pairing_derived(pkg)),
        ("stdin编码对等(L2)", check_stdin_encoding(pkg)),
        ("占位符路径形态卫生(L3)", check_placeholder_shape_hygiene(pkg)),
        ("venv解释器形态平台派生(L4·Win反馈A族反哺)", check_venv_platform_form(pkg)),
        ("launchd载体执行形态(检查⑮·条文7 mac变体·exit127案)", check_launchd_arg_form(pkg)),
        ("双端语义同构(检查⑯·条文68延伸·amber风暴案)", check_twin_semantic_parity(pkg)),
        ("孪生件形状对账(检查⑬·条文68)", check_twin_section_parity(pkg)),
    ]

    if only_author:
        checks = [c for c in checks if "作者侧路径" in c[0]]

    for entry in checks:
        name, issues = entry[0], entry[1]
        advisory = len(entry) > 2 and entry[2]
        if issues:
            print(f"  {'⚠️' if advisory else '❌'} {name}: {len(issues)}项" + ("（advisory·不阻断·仅显形）" if advisory else ""))
            for iss in issues[:10]:
                print(f"     {iss}")
            if len(issues) > 10:
                print(f"     ...及另外{len(issues)-10}项")
            if not advisory:
                all_issues.extend(issues)
        else:
            print(f"  ✅ {name}: 通过")

    if _LAST_EXEMPT:
        print()
        print("  ℹ️ 小件豁免显形（逐条有据·⛔非静默跳过）：")
        for _e in _LAST_EXEMPT:
            print(f"     {_e}")
    print()
    _elapsed = _time.time() - _t_start
    if all_issues:
        print(f"❌ 跨平台检查未通过：{len(all_issues)} 项缺陷 ⏱ {_elapsed:.1f}s")
        sys.exit(1)
    else:
        print("✅ 跨平台兼容性检查通过：0 缺陷 ⏱ %.1fs（基线读数·供耗时剖面监控·§十三）" % _elapsed)
        sys.exit(0)


if __name__ == "__main__":
    main()
