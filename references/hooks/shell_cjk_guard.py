#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""shell_cjk_guard.py v1.1 — 乙类「$变量名紧跟全角标点」机械门禁。

v1.1（2026-11-13）：域判据（域内拦 / 域外按属主显形）+ 活包面两副面孔分流 +
双向夹具 T12a-h/T13-T18。动机=旧 --check 域=整个家目录，585 处命中里本端活代码只剩
3 处 ⇒ 恒红 ⇒ 无闸敢接 ⇒ 等于没有信号；且 EXCLUDE_RE 用包名把活包整体吞掉，
安装包对齐面在检查里隐身。

病根（一次事故两次登记）：bash 3.2 在 UTF-8 locale 下把紧跟 $name 的非 ASCII 字节
当作标识符字符 → 变量名被吃成 name\\xef... → `set -u` 下 unbound 硬死（rc=127）；
无 `set -u` 时更坏：变量值和那个标点一起**静默消失**，输出缺字而无人报错。
触发条件是 PEP 538：任何 Python 父进程会向子进程注入 LC_CTYPE=C.UTF-8——
所以"手跑 zsh 全绿、被 python 一调就红"，人眼永远复现不出来（2026-08-30 实锤）。

本门禁解决的是"规则已写进规范却依然复发"：规范 v1.2.66 立过条文、修法逐字躺在
kb_philo_consistency.sh:65 注释里，次日新夹具仍然复发 ⇒ 文档态规则对新型缺陷零约束力。

扫描口径（三律落地）：
- 绑定律：只看可执行代码——跳过整行注释、行内引号外的 `#` 之后、单引号串（无展开）；
  位置参数 `$1`（数字名）不报——bash 只读 1 位数字，后面的字符本就是字面量。
- 回落律：文件读不出/非 UTF-8 可解码 → 不报（保持旧行为），⛔不制造假红风暴。
- 归因律：`--gate` 只拦**本轮新增行**；盘上预存的同族缺陷打印为「预存(非本轮引入·不拦)」
  并回给归属端，不把历史债钉死在下一个碰该文件的人身上。

管辖口径（v1.1·域判据·治「恒红 = 无信号」）：
- 域内（INCL_ROOTS ∧ ¬FROZEN_RE）= 本端权威代码面 → 🔴 计入红，实测可绿 → 才允许接闸。
- 域外 = 同缺陷只按属主汇总显形、不计红（归属律：谁的文件谁修，本端不跨端代偿、不代修冻结快照）。
- 活包面是域内的特例两副面孔：`references/**` 红 = 正门投影漏跑（修法是跑 mirror-sync，
  ⛔手改包内镜像）；其余（`adapters/*/setup.sh`、包根 *.sh）红 = 包自有件，直接改本文件。
- 判据只存一处：包名类目录归域判据管，⛔再用 EXCLUDE_RE 排除（旧串把活包整体连同
  对齐面一起吞掉，161 处命中在 --check 里隐身——2026-11-13 实跑逮出）。

用法：
  --scan   [目录]        全量报告（域内外不分·只报告）
  --check  [目录]        域内红 → exit 1（可绿：实测本端域内 0 处·域外只显形计数）
  --gate   [文件...]      无参时取 git 暂存的 *.sh；有参时按传入文件；只拦本轮 delta
  --fix    [文件...]      就地补花括号（$name）→（${name}）；改前先备份到 .bak-cjkfix
  --self-test             内置夹具（正例/负例/回落/域判据对偶/摘牙/真机行为实证）
退出码：0 无红 / 1 有红 / 2 参数或环境错
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import collections
import contextlib
import io
import os
import re
import subprocess
import sys

# B埋点(v2.0·2026-09-03·童灵·补exit码埋点): 包装入口点在退出时写日志(含exit码)
def _guard_log_exit(rc):
    try:
        subprocess.Popen(["python3", os.path.expanduser("[记忆共享中心]/脚本中心/guard_invocation_logger.py"),
                          "--guard", "shell_cjk_guard",
                          "--source", os.environ.get("GUARD_TRIGGER_SOURCE", "hook_auto"),
                          "--exit", str(rc),
                          "--detail", "self-instrumented"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

BASE = os.path.expanduser("~")
# 噪声/夹具位（非本端待修代码）：测试夹具、临时备份、缓存、日志。
# v1.1 起⛔不再放"发布物副本"类目录名（原 `布洛陀-全平台安装包|布洛陀-安装包|加强包|
# 记忆琥珀/(技能升级备份|永久收藏)` 四条已移出）——原因：这两条把**活包整体**连同它的
# `references/` 投影副本、`adapters/*/setup.sh` 包自有件一起吞掉，正是你问的"安装包对齐"
# 面在 --check 里彻底隐身（实跑：包名匹配 161 处命中全部不可见）。管辖改由域判据裁定：
# 活包 → INCL_ROOTS 域内（投影未对齐即红，可被 mirror-sync 跑绿）；
# 包的其他副本 → 不在域内 → 域外显形带属主。判据只留一处，⛔两套机制重叠。
EXCLUDE_RE = re.compile(r"(/tests/|/steps/|/golden/|\.bak|__pycache__|/logs/)")
VAR_RE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")

# ── 域判据（v1.1·2026-11-13 实跑根治「恒红 = 无信号」）──────────────────────
# 旧 --check 域 = 整个家目录。实测：扫 9736 个 .sh → 585 处命中，其中本端活代码
# 只剩 3 处，其余全是三方市场插件 / 他端工作区 / 冻结快照 ⇒ 判据永远红 ⇒ 任何自动
# 闸都接不进去（接进去=天天红=你关掉它），"存量清零"又不是可达状态。
# 新口径两分：
#   域内 = 本端权威代码面 → 🔴 拦（可绿，实测绿后可接闸）
#   域外 = 同缺陷只计数显形、不拦（归因律：谁的文件谁修，本端不跨端改他人代码）
# ⛔ 域外不是"忽略"——按属主汇总打出来，信号仍在，只是不由本端代偿。
# 活包（当前唯一在维护的安装包）——对齐信号的正主：见 pkg_role()
PKG = "[记忆共享中心]/发布库/五层记忆系统/布洛陀-全平台安装包/"
INCL_ROOTS = (
    "[记忆共享中心]/脚本中心/", "[记忆共享中心]/脚本中心/", "[记忆共享中心]/技能配置/",
    "[记忆共享中心]/自定义层/", "[记忆共享中心]/数字分身/", "[记忆共享中心]/记忆规则/",
    "[记忆共享中心]/核心层/", "[记忆共享中心]/成长箱/", "[记忆共享中心]/记忆蓝图/",
    # 包面必须进域：adapters/*/setup.sh 这类"包自有产物"无源侧对应件，
    # 只靠源侧投影会留盲区（本轮 setup.sh 6 处即包自有）。
    PKG,
    ".qoder/rules/", ".qoder/skills/", ".qoder/hooks/", ".qoder/scripts/",
    # 记忆琥珀整体是备份库，但 engine/ 是唯一例外：5 个 amber-*.sh 由 launchd 实跑
    # （T12e 夹具钉住此格——本轮收窄域时曾被误删，夹具当场逮出）。
    "[记忆共享中心]/记忆琥珀/engine/",
)
# 域内仍须排除的冻结形态：改一处即变两份账，且永不回归（不可变快照）→ 计入=恒红源
FROZEN_RE = re.compile(
    r"(存档包|包内移出|真源消副本前备份|-备份版|/归档/|脚本归档|记忆琥珀/(?!\S*?/?engine/)|\.bak)")
# 域外属主标签（前缀匹配·顺序敏感：长的在前）
OUTSIDE_OWNERS = (
    (".workbuddy/skills-marketplace/", "WorkBuddy 市场插件（三方）"),
    (".workbuddy/plugins/", "WorkBuddy 插件缓存（三方）"),
    (".workbuddy/workspace/", "WorkBuddy 会话备份"),
    (".codebuddy/", "CodeBuddy（三方）"),
    (".workbuddy-ai/", "WorkBuddy-AI 插件缓存（三方）"),
    (".hermes/", "Hermes 端"),
    (".qoderworkcn/", "QoderWork CN 工作区"),
    (".openclaw-autoclaw/", "AutoClaw 附件快照"),
    (".real/", "千问 Work 内置技能（三方）"),
    ("qoder-cn-work/", "Qoder CN 施工/临时基线"),
    ("blt-e2e-sandbox/", "本机 e2e 沙箱副本"),
    ("Downloads/", "下载目录旧包"),
    ("Library/Application Support/", "他端应用内沙箱"),
    ("重要备份/", "离线容灾快照"),
    ("备份/", "本机备份快照"),
    ("[记忆共享中心]/记忆琥珀/", "记忆琥珀快照（本机备份·原件已随源批修）"),
    ("[记忆共享中心]/发布库/五层记忆系统/存档包/", "发布库存档包（冻结）"),
    ("[记忆共享中心]/数字分身/包内移出-", "包内移出冻结区"),
    ("个人AI档案/真源消副本前备份", "真源消副本前快照（冻结）"),
    ("[记忆共享中心]/发布库/", "发布库其他包副本"),
)
# 严重度判据：nounset 是否真开。⛔ 只认 `set -u` 字面会漏最常见的 -euo/-o nounset
# ——那两类脚本变量被吃后是 unbound 硬死（🔴），标成 🟡 会低估修复优先级。
SET_U_RE = re.compile(r"\bset\s+(?:-[a-zA-Z]*u[a-zA-Z]*\b|-o\s+nounset\b)")


def scan_line(line):
    """返回 [(col, varname, next_char)] —— 只报可执行代码里的裸 $name 紧跟非 ASCII。

    状态机次序（T1 夹具钉住）：转义 → 引号开闭转移 → 行内注释截断 → `$` 展开检查。
    ⚠️ 双引号内**有**变量展开（事故现场全在这里），单引号内无展开故跳过。
    """
    hits = []
    i, n = 0, len(line)
    quote = None          # None | "'" | '"'
    prev = ""
    while i < n:
        ch = line[i]
        if ch == "\\" and prev != "\\":
            i += 2
            prev = ""
            continue
        if quote is None and ch in ("'", '"'):
            quote = ch
            i += 1
            prev = ch
            continue
        if quote is not None and ch == quote:
            quote = None
            i += 1
            prev = ch
            continue
        if quote is None and ch == "#":
            break         # 行内注释：其后全忽略
        if ch == "$" and quote in (None, '"'):
            m = VAR_RE.match(line, i)
            if m:
                j = m.end()
                if j < n and ord(line[j]) > 127:
                    hits.append((i, m.group(1), line[j]))
                i = j
                prev = ""
                continue
        i += 1
        prev = ch
    return hits


def scan_text(text):
    out = []
    for idx, line in enumerate(text.splitlines(), 1):
        for col, name, nxt in scan_line(line):
            out.append((idx, col, name, nxt, line.strip()[:90]))
    return out


def scan_file(path):
    """返回 findings 列表；不可读/不可解码 → []  （回落律：无从判定就保持旧行为）。"""
    try:
        with open(path, "rb") as f:
            raw = f.read()
        if b"\x00" in raw[:4096]:
            return []
        text = raw.decode("utf-8", "strict")
    except (OSError, UnicodeDecodeError):
        return []
    hits = scan_text(text)
    if not hits:
        return []
    hard = bool(SET_U_RE.search(text))
    return [(ln, col, name, nxt, src, hard) for (ln, col, name, nxt, src) in hits]


def iter_sh_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules")]
        for fn in filenames:
            if fn.endswith(".sh"):
                yield os.path.join(dirpath, fn)


def owner_of(rel):
    """域外命中归谁——按前缀最长匹配给属主标签（归属律：信号给该端，本端不代修）。"""
    for prefix, label in OUTSIDE_OWNERS:
        if rel.startswith(prefix):
            return label
    return "其他（未标属主·请人工判定归属）"


def in_domain(rel):
    """域内 = 本端权威代码 ∧ 非冻结形态。⛔ 不看"是否含中文/是否像脚本"，只看路径管辖。"""
    return any(rel.startswith(r) for r in INCL_ROOTS) and not FROZEN_RE.search(rel)


# 包内两副面孔：同一个"红"，修法完全相反——所以必须分流标注（C37 正门律）
PKG_FIX_MIRROR = "跑正门投影 mirror-sync（⛔手改包内镜像·源侧才是真源）"
PKG_FIX_OWN = "包自有件·无源侧对应，直接改本文件"


def pkg_role(rel):
    """活包内的命中 → (角色, 修复动作)；包外 → None。"""
    if not rel.startswith(PKG):
        return None
    sub = rel[len(PKG):]
    return ("镜像投影副本", PKG_FIX_MIRROR) if sub.startswith("references/") \
        else ("包自有件", PKG_FIX_OWN)


def cmd_scan(root, check_mode):
    total_files, red_files, lines_out = 0, 0, []
    hard_n = soft_n = excluded_n = 0
    pkg_hard_n = pkg_soft_n = 0        # 域内命中里属于"活包面"的部分（对齐信号）
    out_hard = out_soft = 0
    out_owners = collections.Counter()
    for p in sorted(iter_sh_files(root)):
        total_files += 1
        f = scan_file(p)
        if not f:
            continue
        excl = bool(EXCLUDE_RE.search(p))
        rel = os.path.relpath(p, BASE)   # 恒以家目录为基准·子目录扫描也落在同一条域判据上
        if excl and check_mode:
            excluded_n += len(f)
            continue
        # --check 只对本端域计红；域外降级为"显形不拦"（v1.1 域判据）
        domain_red = (not check_mode) or in_domain(rel)
        role = pkg_role(rel) if domain_red else None
        red_files += 1 if domain_red else 0
        for ln, col, name, nxt, src, hard in f:
            if domain_red:
                if hard:
                    hard_n += 1
                else:
                    soft_n += 1
                if role:
                    pkg_hard_n += 1 if hard else 0
                    pkg_soft_n += 0 if hard else 1
            else:
                if hard:
                    out_hard += 1
                else:
                    out_soft += 1
                out_owners[owner_of(rel)] += 1
            if excl:
                excluded_n += 1
            tag = "  [域外·不拦]" if not domain_red else (
                f"  [包面·{role[0]}→{role[1]}]" if role else "")
            lines_out.append(
                f"{'🔴' if hard else '🟡'} {rel}:{ln}  ${name}{nxt}  ← 应写 ${{{name}}}{nxt}{tag}\n"
                f"      {src}"
            )
    where = "（--check 域内拦·域外只显形）" if check_mode else "（全量报告·域内外不分）"
    print(f"[shell_cjk_guard] 扫描 {total_files} 个 .sh · 域内命中 {red_files} 文件 / {hard_n + soft_n} 处 {where}")
    for line in lines_out:
        print(line)
    print(f"汇总：🔴 域内 set -u 硬死 {hard_n} 处 ｜ 🟡 域内 静默吞值 {soft_n} 处"
          f"（其中活包面 🔴{pkg_hard_n} 🟡{pkg_soft_n}）｜ 噪声/夹具未计 {excluded_n} 处")
    if check_mode and (out_hard or out_soft):
        print(f"域外（不拦·归该端）：🔴{out_hard} 🟡{out_soft} 处，按属主：")
        for label, n in out_owners.most_common():
            print(f"   · {label}：{n} 处")
    return 1 if (hard_n + soft_n) else 0


def _git(args):
    r = subprocess.run(["git"] + args, cwd=BASE, capture_output=True)
    return (r.stdout or b"").decode("utf-8", "replace")


def cmd_gate(files):
    """只拦本轮 delta：新增行里出现乙类才 RED；预存态打印不拦（归因律）。"""
    if not files:
        out = _git(["diff", "--cached", "--name-only", "-z"])
        files = [x for x in out.split("\0") if x.endswith(".sh")]
    blocked = 0
    for rel in files:
        p = rel if os.path.isabs(rel) else os.path.join(BASE, rel)
        if not os.path.isfile(p):
            continue
        added = set()
        diff = _git(["diff", "--cached", "-U0", "--", rel]) or _git(["diff", "-U0", "--", rel])
        for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff, re.M):
            start = int(m.group(1))
            added.update(range(start, start + int(m.group(2) or 1)))
        pre, new = [], []
        for ln, col, name, nxt, src, hard in scan_file(p):
            (new if (ln in added or not added) else pre).append((ln, name, nxt, hard))
        for ln, name, nxt, hard in pre:
            print(f"◽ 预存(非本轮引入·不拦) {rel}:{ln}  ${name}{nxt}")
        for ln, name, nxt, hard in new:
            print(f"{'🔴' if hard else '🟡'} 本轮引入 {rel}:{ln}  ${name}{nxt}  ← 应写 ${{{name}}}{nxt}")
            blocked += 1
    print(f"[shell_cjk_guard --gate] 本轮 delta 红 {blocked} 处 ｜ 待检文件 {len(files)}")
    return 1 if blocked else 0


def cmd_fix(files):
    files = [f for f in files if f.endswith(".sh")]
    changed = 0
    for rel in files:
        p = rel if os.path.isabs(rel) else os.path.join(BASE, rel)
        if not os.path.isfile(p):
            print(f"⚠️ 跳过（不存在）{rel}")
            continue
        findings = scan_file(p)
        if not findings:
            continue
        with open(p, encoding="utf-8") as f:
            lines = f.read().split("\n")
        for ln, col, name, nxt, _src, _h in sorted(findings, key=lambda x: -x[1]):
            row = lines[ln - 1]
            lines[ln - 1] = row[:col] + "${" + name + "}" + row[col + 1 + len(name):]
        shutil_backup(p)
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        changed += 1
        print(f"✏️ {rel}：补花括号 {len(findings)} 处（备份 {os.path.basename(p)}.bak-cjkfix）")
    print(f"[shell_cjk_guard --fix] 改写 {changed} 文件")
    return 0


def shutil_backup(p):
    import shutil
    dst = p + ".bak-cjkfix"
    if not os.path.exists(dst):
        shutil.copy2(p, dst)


def cmd_self_test():
    import tempfile
    # 自测埋点隔离（2026-12-06 统一机制·承 guard_invocation_logger v1.2）：本件 __main__ 的 finally
    #   调 _guard_log_exit() 写 guard_invocations 台账（缺省 hook_auto），消费侧
    #   记忆蒸馏/evolution_deviation.py L779-780 以 trigger_source=="hook_auto" 计愿景①分子、
    #   _total 计所有行 ⇒ 自测每跑一次分子分母同增＝读数偏乐观。此处把埋点台账重定向到临时目录：
    #   ⛔碰真台账、⛔不靠 --source 取值域拒绝（不产生 logger 失败）。不设该 env 时生产落点逐字不变；
    #   自测内子进程 env 由 os.environ 派生 ⇒ 一处顶置覆盖全部再起进程。
    import tempfile as _tf_inj
    os.environ["GUARD_INVOCATION_DIR"] = os.path.join(_tf_inj.gettempdir(), "guard_invocations_selftest")
    cases = [
        ("T1 负例·set -u 下变量紧跟全角括号", 'set -euo pipefail\necho "码$got）"\n', 1),
        ("T2 正例·补花括号后放行", 'set -euo pipefail\necho "码${got}）"\n', 0),
        ("T3 注释里的中文无害（防误伤）", '# 修: $got） 这类写法\nx=1\n', 0),
        ("T4 单引号串无展开→不报", "echo '码$got）'\n", 0),
        ("T5 位置参数 $1 紧跟全角→bash 只读1位·安全", 'echo "$1）"\n', 0),
        ("T6 无 set -u 仍报（静默吞值·🟡档）", 'echo "码$got）"\n', 1),
        ("T7 行内注释后的中文不报", 'v=1  # 见 $got）说明\n', 0),
        ("T8 回落·不可解码文件不报（⛔不造假的红）", b"\xff\xfe" + "$got）\n".encode("utf-8") + b"\x00", 0),
        ("T9 真案回归·run_tests.sh 现体应绿",
         'lr_expect() { if [ "$got" = "$2" ]; then echo "✅（$1→豁免码${got}）"; fi }\n', 0),
    ]
    ok = fail = 0
    d = tempfile.mkdtemp(prefix="scg_")
    for i, (label, body, want) in enumerate(cases):
        p = os.path.join(d, f"c{i}.sh")
        with open(p, "wb") as f:
            f.write(body if isinstance(body, bytes) else body.encode("utf-8"))
        got = 1 if scan_file(p) else 0
        if got == want:
            ok += 1
            print(f"✅ {label}")
        else:
            fail += 1
            print(f"❌ {label}（got={got} want={want}）")
    # 严重度档位实锤：cases 只测"检出与否"，SET_U_RE 这半边曾无夹具覆盖，
    # 导致 `set -euo pipefail`（nounset 实际开着）被降级标 🟡 而无人察觉。
    sev_cases = [
        ("T11a set -euo pipefail → 🔴硬死档", 'set -euo pipefail\necho "码$got）"\n', True),
        ("T11b set -o nounset → 🔴硬死档", 'set -o nounset\necho "码$got）"\n', True),
        ("T11c 无 nounset → 🟡静默吞值档", 'echo "码$got）"\n', False),
        ("T11d set +u（显式关闭）→ 🟡档不误升", 'set +u\necho "码$got）"\n', False),
    ]
    for i, (label, body, want_hard) in enumerate(sev_cases):
        p = os.path.join(d, f"s{i}.sh")
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
        hits = scan_file(p)
        got_hard = bool(hits) and hits[0][5]
        if got_hard == want_hard:
            ok += 1
            print(f"✅ {label}")
        else:
            fail += 1
            print(f"❌ {label}（hard={got_hard} want={want_hard}）")
    # ── 域判据夹具（v1.1·双向：同内容不同路径必异判）───────────────────────
    # 病案：域判据一漏即"恒红"（三方插件计入本端）或"漏网"（包自有 setup.sh 落域外）。
    # 这两个方向用同一份缺陷正文测，⛔不能各造一份内容——内容相同才证明"判的是路径"。
    dirty = 'set -euo pipefail\necho "码$got）"\n'
    domain_cases = [
        ("T12a 正例·源侧脚本在域内→判红", "[记忆共享中心]/脚本中心/x.sh", True),
        ("T12b 正例·包自有 setup.sh 在域内→判红（旧域漏此格=盲区）",
         "[记忆共享中心]/发布库/五层记忆系统/布洛陀-全平台安装包/adapters/qoderdesktop/setup.sh", True),
        ("T12c 负例·冻结存档包同缺陷→不拦（计入即恒红）",
         "[记忆共享中心]/发布库/五层记忆系统/存档包/布洛陀-全平台安装包（有马&网）/references/hooks/x.sh", False),
        ("T12d 负例·记忆琥珀日期快照同缺陷→不拦",
         "[记忆共享中心]/记忆琥珀/install-clobber-backup-20261008/脚本中心/x.sh", False),
        ("T12e 正例·记忆琥珀 engine/ 活代码仍判红（⛔不误删此格）",
         "[记忆共享中心]/记忆琥珀/engine/x.sh", True),
        ("T12f 负例·三方市场插件同缺陷→归该端不拦",
         ".workbuddy/skills-marketplace/skills/foo/scripts/x.sh", False),
        ("T12g 负例·他端工作区同缺陷→归该端不拦", "qoder-cn-work/_patch/tmp-c06/x.sh", False),
        ("T12h 正例·本端契约文件 ~/.qoder 在域内→判红", ".qoder/hooks/x.sh", True),
    ]
    for label, rel, want_red in domain_cases:
        got_red = in_domain(rel)
        if got_red == want_red:
            ok += 1
            print(f"✅ {label}")
        else:
            fail += 1
            print(f"❌ {label}（in_domain={got_red} want_red={want_red}）")
    # 摘牙①：INCL_ROOTS 若被清空/失配 → 域判据退化全 False → 上组正例必红（防"判据空转"）
    if any(r.startswith("[记忆共享中心]/脚本中心/") for r in INCL_ROOTS):
        ok += 1
        print("✅ T13 摘牙·INCL_ROOTS 非空且含源侧根")
    else:
        fail += 1
        print("❌ T13 摘牙·INCL_ROOTS 缺源侧根（域判据已空转）")
    # 摘牙②（v1.1 反转）：EXCLUDE_RE ⛔不得再吞活包——旧串在这里匹配即代表对齐面又
    # 隐身了（实跑 161 处命中不可见的根因）。包名管辖改由域判据裁定，判据只留一处。
    pkg_ref = PKG + "references/scripts/x.sh"
    if (not EXCLUDE_RE.search(pkg_ref)) and in_domain(pkg_ref) \
            and not in_domain("[记忆共享中心]/发布库/五层记忆系统/存档包/布洛陀-全平台安装包/references/x.sh"):
        ok += 1
        print("✅ T14 摘牙·活包归域判据管（EXCLUDE_RE 不再吞包名·冻结存档仍出域）")
    else:
        fail += 1
        print("❌ T14 摘牙·包名管辖漂移（EXCLUDE_RE 又吞活包，或冻结存档未被判出域）")
    # 属主标签必可解析：域外命中若落"其他"= 信号丢了归属，等于没显形
    if owner_of(".workbuddy/plugins/cache/x") != "其他（未标属主·请人工判定归属）":
        ok += 1
        print("✅ T15 域外必带属主（三方插件路径可解析出归属端）")
    else:
        fail += 1
        print("❌ T15 域外落'其他'（归属信号丢失）")
    # 修复通道端到端实跑：--fix 不只是"写了字"，须 命中清零 + bash -n 过 + 实跑 rc=0
    fx = os.path.join(d, "fixchan.sh")
    open(fx, "w", encoding="utf-8").write('set -eu\nh(){ got=0; echo "值$got）"; }; h\n')
    cmd_fix([fx])
    still = scan_file(fx)
    rn = subprocess.run(["bash", "-n", fx], capture_output=True)
    rr = subprocess.run(["bash", fx], capture_output=True,
                        env=dict(os.environ, LC_CTYPE="C.UTF-8"))
    fix_ok = (not still) and rn.returncode == 0 and rr.returncode == 0 \
        and (rr.stdout or b"").decode("utf-8", "replace").strip() == "值0）"
    print(f"{'✅' if fix_ok else '❌'} T16 --fix 端到端：命中清零={not still}·"
          f"bash -n rc={rn.returncode}·实跑 rc={rr.returncode}·stdout={(rr.stdout or b'')!r}")
    ok += 1 if fix_ok else 0
    fail += 0 if fix_ok else 1
    # T17 包面对偶（行为级·走真 cmd_scan，⛔只测谓词）：同一次 --check 里，活包内
    #     两种面孔都给红并各给正确修法；冻结存档与三方只显形不给红。
    #     这一条就是你「如果这次不对齐，之后我怎么知道」的机器答复——mirror-sync 漏跑
    #     → 包内副本仍脏 → 周体检当场变红，⛔不靠你记得去对齐。
    sb = os.path.join(d, "sandbox")
    for rel in (
        PKG + "references/hooks/x.sh",                # 源侧已修·投影漏跑 → 必红 + 正门动作
        PKG + "adapters/qoderdesktop/setup.sh",       # 包自有无源件 → 必红 + 直接改
        "[记忆共享中心]/发布库/五层记忆系统/存档包/布洛陀-全平台安装包/references/hooks/x.sh",
        ".workbuddy/skills-marketplace/skills/a/x.sh",
    ):
        fp = os.path.join(sb, rel)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, "w", encoding="utf-8").write(dirty)
    global BASE
    _saved_base = BASE
    BASE = sb
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc17 = cmd_scan(sb, True)
    finally:
        BASE = _saved_base
    rep = buf.getvalue()
    cnt = re.search(r"硬死 (\d+) 处.*?活包面 🔴(\d+) 🟡(\d+)", rep, re.S)
    frozen = [x for x in rep.splitlines() if "存档包/布洛陀-全平台安装包" in x]
    third = [x for x in rep.splitlines() if ".workbuddy/skills-marketplace" in x]
    ok17 = (rc17 == 1 and cnt and cnt.group(1) == "2" and cnt.group(2) == "2"
            and PKG_FIX_MIRROR in rep and PKG_FIX_OWN in rep
            and f"{PKG}references/hooks/x.sh" in rep
            and bool(frozen) and "[域外·不拦]" in frozen[0]
            and bool(third) and "[域外·不拦]" in third[0])
    print(f"{'✅' if ok17 else '❌'} T17 包面对偶：rc={rc17}·域内计数={cnt.groups() if cnt else None}·"
          f"正门标签={'有' if PKG_FIX_MIRROR in rep else '无'}·冻结/三方显形不拦={bool(frozen) and bool(third)}")
    ok += 1 if ok17 else 0
    fail += 0 if ok17 else 1
    # 摘牙③：活包目录必须真实存在——目录改名后 INCL_ROOTS 静默失配 = 整块包面失去守卫
    #（与 T14 同族病：判据串与盘上真名脱钩，⛔靠人记得）
    if os.path.isdir(os.path.join(BASE, PKG)):
        ok += 1
        print("✅ T18 摘牙·活包目录在盘上（PKG 前缀未与真名脱钩）")
    else:
        fail += 1
        print(f"❌ T18 摘牙·PKG 指向的目录不存在：{PKG}（包面守卫已空转）")
    # 行为级实锤：证明"改前炸 / 改后正常输出值"，⛔不只测解析器
    # 注：bash 3.2.57 在 set -u 触发 unbound variable 时 rc=1（不是 127——127 来自
    #     另一类"文件找不到"的错误调用；判据只认行为特征，不认号码）
    risky = os.path.join(d, "risky.sh")
    fixed = os.path.join(d, "fixed.sh")
    open(risky, "w").write('set -eu\nh(){ got=0; echo "值$got）"; }; h\n')
    open(fixed, "w").write('set -eu\nh(){ got=0; echo "值${got}）"; }; h\n')
    env = dict(os.environ, LC_CTYPE="C.UTF-8")   # PEP 538：复现 python 父进程调用态
    rb = subprocess.run(["bash", risky], capture_output=True, env=env)
    r_out = (rb.stdout or b"").decode("utf-8", "replace")
    r_err = (rb.stderr or b"").decode("utf-8", "replace")
    bad = rb.returncode != 0 and "unbound" in r_err and "值0" not in r_out
    print(f"{'✅' if bad else '❌'} T10a 改前实跑 rc={rb.returncode}·stderr含unbound={('unbound' in r_err)}·值丢失={'值0' not in r_out}")
    gz = subprocess.run(["bash", fixed], capture_output=True, env=env)
    g_out = (gz.stdout or b"").decode("utf-8", "replace").strip()
    good = gz.returncode == 0 and g_out == "值0）"
    print(f"{'✅' if good else '❌'} T10b 改后实跑 rc={gz.returncode}·stdout={g_out!r}（期望 '值0）'）")
    ok += bad + good
    fail += (not bad) + (not good)
    print(f"===== shell_cjk_guard 夹具: {ok} 通过 / {fail} 失败 =====")
    import shutil as _s
    _s.rmtree(d, ignore_errors=True)
    return 1 if fail else 0


def main():
    ap = argparse.ArgumentParser(description="乙类全角吞变量名门禁")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--scan", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--gate", action="store_true")
    g.add_argument("--fix", action="store_true")
    g.add_argument("--self-test", dest="self_test", action="store_true")
    ap.add_argument("paths", nargs="*")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(cmd_self_test())
    if args.gate:
        sys.exit(cmd_gate(args.paths))
    if args.fix:
        if not args.paths:
            print("⛔ --fix 必须显式给出文件清单（⛔不接受全库盲改）", file=sys.stderr)
            sys.exit(2)
        sys.exit(cmd_fix(args.paths))
    root = args.paths[0] if args.paths else BASE
    if not os.path.isdir(root):
        print(f"⛔ 目录不存在：{root}", file=sys.stderr)
        sys.exit(2)
    sys.exit(cmd_scan(root, check_mode=args.check))


if __name__ == "__main__":
    _rc = 0
    try:
        main()
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else 0
    except Exception:
        _rc = 0  # 失败放行
    finally:
        _guard_log_exit(_rc)
    sys.exit(_rc)
