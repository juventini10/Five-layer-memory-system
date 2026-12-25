#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""clutter_check.py — 包内杂物闸（v1.0 · 2026-10-25 clock-loop E 路径独立盲审 P5 根治）

TRUTH_OF: 杂物判据清单唯一真源=本文件常量（⛔不在别处复制）。
为什么存在：
  2026-10-25 独立盲审查出包内有 .DS_Store（顶层 + references/）与 scripts/__pycache__，
  且 skill_eval 的 file_clutter 判 0.4（candidate-found）——而 run.sh 十二闸**对此零覆盖**：
  杂物只在"被评估"时才被发现，平时新增无人拦=回流无保护。本闸把它变成常驻判据。
判据（只读·⛔不删任何东西——清理动作归人/归 trash，本件只显形）：
  第一查【杂物】①系统垃圾 .DS_Store/Thumbs.db ②编译缓存 __pycache__/*.pyc ③零字节 .md/.py
  第二查【审计链跟踪态】scripts/{seal,followup_ledger,scan_ledger}.log 与 steps 键文件必须仍在 git 跟踪态。
    为什么不交给 .gitignore 管：`!` 只是意图留痕，一旦这些件被 untrack，ignore 会让它们永久静默不再入库，
    且没有任何判据为此变红——换机即断封口哈希链、守卫 S4 台账对账失去数据源。
    非 git 环境（发布包/装机态）如实 SKIP，⛔不假绿也不假红。
  第三查【编译缓存守卫·v1.5】入口件（含 `if __name__ == "__main__"`）在 import 同目录兄弟件之前必须置
    `sys.dont_write_bytecode`——原因是直跑该件会现生 scripts/__pycache__/*.pyc；第一查只能事后逮到已生成的缓存，
    本查把「再写一个没守卫的入口」变成落盘即红（2026-12-25 三入口同批复发后的治一类层）。
    判据只覆盖入口件：非入口兄弟件的 pyc 由「import 它的那个入口」有没有守卫决定，抓入口即抓根。
用法：python3 scripts/clutter_check.py [--skill-root DIR] [--selftest]
退出码：0=干净 / 1=检出杂物 / 2=参数或路径错误
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import os
import shutil
import sys
import tempfile

NAME = "clutter_check.py v1.5"
JUNK_NAMES = {".DS_Store", "Thumbs.db", ".directory"}
JUNK_DIRS = {"__pycache__", ".pytest_cache"}
ZERO_EXT = (".md", ".py")


def scan(root):
    """返回 [(相对路径, 类别)]；⛔跳过 .git（版本库自有件不归本闸管）。"""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        if ".git" in dirnames:
            dirnames.remove(".git")
        for d in list(dirnames):
            if d in JUNK_DIRS:
                found.append((os.path.join(rel_dir, d) if rel_dir != "." else d, "编译缓存目录"))
        for f in filenames:
            p = os.path.join(dirpath, f)
            rel = os.path.join(rel_dir, f) if rel_dir != "." else f
            if f in JUNK_NAMES:
                found.append((rel, "系统垃圾"))
                continue
            if f.endswith(".pyc"):
                found.append((rel, "编译缓存件"))
                continue
            if f.endswith(ZERO_EXT):
                try:
                    if os.path.getsize(p) == 0:
                        found.append((rel, "零字节文件"))
                except OSError:
                    found.append((rel, "不可读(计红)"))
    return found


def check(root):
    """主查＝杂物 + 审计链跟踪态 + 编译缓存守卫，三项合一退出码（run.sh 单点调用不变，扩查不改接线）。"""
    if not os.path.isdir(root):
        print("CLUTTER:ERROR 包根不可达 %s" % root)
        return 2
    found = scan(root)
    rc = 0
    if found:
        print("CLUTTER:FAIL 包内检出 %d 项运行时/系统杂物（⛔不该随包分发·清理归 trash 不归本闸）：" % len(found))
        for rel, kind in sorted(found):
            print("   %s ← %s" % (rel, kind))
        rc = 1
    else:
        print("CLUTTER:OK 包内无系统垃圾/编译缓存/零字节件")
    t_rc, t_lines = check_tracking(root)
    for line in t_lines:
        print(line)
    g_rc, g_lines = check_pyc_guard(root)
    for line in g_lines:
        print(line)
    return 1 if (rc or t_rc or g_rc) else 0


# ── 第二查：审计链跟踪态（杂物清完不等于账本活着）──
# 病名：.gitignore 的 `!` 只是意图留痕，不是强制闸。seal.log / followup_ledger.log / scan_ledger.log
# 与 steps 键文件一旦被 untrack，ignore 规则会让它们**永久静默不再入库**（且 check-ignore 对已跟踪件短路，
# 人在的时候根本看不出问题），结果=封口哈希链与守卫 S4 台账对账脱离容灾面，没有任何一栏为此变红。
TRACK_MUST = ["scripts/seal.log", "scripts/followup_ledger.log", "scripts/scan_ledger.log"]
TRACK_GLOB = "steps/step0-determination-*.md"
# 反方向（独立复核 D-1）：甲类【可再生命】必须**不在**跟踪态。ignore 对已跟踪件短路＝脱离时无人报警，
# 出库动作也因此"做过又被塞回来"而无人知。双向都判：漏进与漏出同罪。
NOT_TRACK = (".landing_baseline", ".briefing_baseline", ".seal_fingerprint",
             ".DS_Store", ".pyc", ".pytest_cache")
# v1.3 挪出包后同族正判据：这些件本就不该出现在包内任何位置（在=落点漂移回潮）
IN_PACKAGE_FORBIDDEN = (".landing_baseline", ".briefing_baseline", ".seal_fingerprint")


def git_root_of(path):
    d = os.path.abspath(path)
    while d and d != os.path.dirname(d):
        if os.path.isdir(os.path.join(d, ".git")):
            return d
        d = os.path.dirname(d)
    return None


def _walk_all(root):
    for dirpath, dirnames, filenames in os.walk(root):
        if ".git" in dirnames:
            dirnames.remove(".git")
        for f in filenames:
            yield os.path.relpath(os.path.join(dirpath, f), root)


def check_tracking(root):
    """返回 (rc, 行列表)。非 git 环境（发布包/装机态）→ SKIP 不假绿；git 不可用 → 判红不静默。"""
    inpkg = sorted(p for p in _walk_all(root) for x in IN_PACKAGE_FORBIDDEN if x in p)
    if inpkg:
        return (1, ["FAIL 运行时态件仍在 Skill 包内（v2.16 起默认落点=~/.cache/triwich/）：%s"
                    % "、".join(inpkg[:6])])
    import subprocess
    if not git_root_of(root):
        return (0, ["⚪ 跟踪态断言 SKIP：非 git 环境（发布包/装机态无 .git）"])
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--"], cwd=root,
                             capture_output=True, text=True, timeout=60)
    except Exception as e:
        return (1, ["FAIL 跟踪态断言不可执行：%s（⛔不得当作通过）" % e])
    if out.returncode != 0:
        return (1, ["FAIL 跟踪态断言 git 失败 rc=%d %s"
                    % (out.returncode, (out.stderr or "").strip()[:80])])
    tracked = set(x for x in out.stdout.split("\0") if x)
    back = sorted({p for p in tracked for x in NOT_TRACK if x in p})
    if back:
        return (1, ["FAIL 可再生命混入跟踪态（.gitignore 对已跟踪件不生效，需 git rm --cached 出库）：%s"
                    % "、".join(back[:6])])
    files = [p for p in TRACK_MUST if os.path.isfile(os.path.join(root, p))]
    import glob as _g
    files += sorted(os.path.relpath(x, root) for x in _g.glob(os.path.join(root, TRACK_GLOB)))
    if not files:
        return (0, ["⚪ 跟踪态断言：本机无审计链件可查（新装/发布态正常）"])
    miss = [p for p in files if p not in tracked]
    if miss:
        return (1, ["FAIL 审计链件脱离跟踪态（封口链与 S4 对账将脱离容灾面·需 git add 回来）：%s"
                    % "、".join(miss[:6])])
    return (0, ["TRACK:OK 审计链件在跟踪态（台账+键文件共 %d 件）" % len(files)])


def _first_sibling_import(src, mod, loc):
    """最早一处同目录兄弟件 import 的行号，无则 None。
    ⛔ 用 a.name 判 ImportFrom——那是被 import 的符号名（FU_HEAD_RX），不是模块名（fu_status）；
    2026-12-15 首版尺就是这么静默零命中的（写读同根律的反例：尺自己错了没人查）。"""
    import ast
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return None
    hits = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            b = (n.module or "").split(".")[0]
            if b in loc and b != mod:
                hits.append(n.lineno)
        elif isinstance(n, ast.Import):
            for a in n.names:
                b = (a.name or "").split(".")[0]
                if b in loc and b != mod:
                    hits.append(n.lineno)
    return min(hits) if hits else None


def check_pyc_guard(root):
    """第三查：入口件 import 兄弟件前未置 dont_write_bytecode → 判红（只读，⛔不改任何件）。"""
    sd = os.path.join(root, "scripts")
    if not os.path.isdir(sd):
        return (0, ["⚪ 编译缓存守卫 SKIP：包内无 scripts/"])
    try:
        names = sorted(f for f in os.listdir(sd) if f.endswith(".py"))
    except OSError as e:
        return (1, ["FAIL 编译缓存守卫不可执行：%s（⛔不得当作通过）" % e])
    loc = {f[:-3] for f in names}
    bad = []
    for fn in names:
        p = os.path.join(sd, fn)
        if os.path.islink(p):
            p = os.path.realpath(p)
        try:
            src = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if '__name__' not in src or '__main__' not in src:
            continue  # 非入口件：它自己的 pyc 由 import 它的入口决定，抓入口即抓根
        at = _first_sibling_import(src, fn[:-3], loc)
        if at is None:
            continue
        lines = src.splitlines()
        g = next((i + 1 for i, l in enumerate(lines) if "dont_write_bytecode" in l), 0)
        if not g or g > at:
            bad.append("scripts/%s:%d import 兄弟件前未置 sys.dont_write_bytecode%s"
                       % (fn, at, "（守卫在 %d 行=太晚）" % g if g else ""))
    if bad:
        return (1, ["FAIL 编译缓存守卫：直跑会现生 scripts/__pycache__/*.pyc（第一查只能事后红，本条治再写一个没守卫的入口）："]
                + ["   %s" % b for b in bad])
    return (0, ["PYC-GUARD:OK 入口件兄弟 import 前均已置编译缓存守卫"])


def selftest():
    """双向自检（对齐"新锁必自带负例"——P1 同批教训：无负例的锁等于没锁）。"""
    ok = True
    with tempfile.TemporaryDirectory() as td:
        base = os.path.join(td, "pkg")
        os.makedirs(os.path.join(base, "scripts"))
        os.makedirs(os.path.join(base, "references"))
        open(os.path.join(base, "SKILL.md"), "w").write("# 干净\n")
        rc = check(base)
        print("[%s] 合规态必绿: exit=%d 期望=0" % ("PASS" if rc == 0 else "FAIL", rc))
        ok &= rc == 0

        open(os.path.join(base, ".DS_Store"), "w").write("junk")
        rc = check(base)
        print("[%s] 系统垃圾必红: exit=%d 期望=1" % ("PASS" if rc == 1 else "FAIL", rc))
        ok &= rc == 1

        os.remove(os.path.join(base, ".DS_Store"))
        os.makedirs(os.path.join(base, "scripts", "__pycache__"))
        open(os.path.join(base, "scripts", "__pycache__", "a.pyc"), "w").write("x")
        rc = check(base)
        print("[%s] 编译缓存必红: exit=%d 期望=1" % ("PASS" if rc == 1 else "FAIL", rc))
        ok &= rc == 1

        shutil.rmtree(os.path.join(base, "scripts", "__pycache__"))
        open(os.path.join(base, "references", "ghost.md"), "w").close()
        rc = check(base)
        print("[%s] 零字节件必红: exit=%d 期望=1" % ("PASS" if rc == 1 else "FAIL", rc))
        ok &= rc == 1

        os.remove(os.path.join(base, "references", "ghost.md"))
        # 第二查负例 A：无 .git 的合成目录不得误报（发布/装机态合法 SKIP）
        tr_rc, tr_lines = check_tracking(base)
        ok_a = tr_rc == 0
        print("[%s] 非 git 态不误报: rc=%d %s" % ("PASS" if ok_a else "FAIL", tr_rc, tr_lines[0][:44]))
        ok &= ok_a
        # 第二查负例 B：真 git 仓里把台账件 untrack → 必须判红（这条不给负例就是纸闸）
        import subprocess
        repo = os.path.join(td, "repo")
        os.makedirs(os.path.join(repo, "scripts"))
        open(os.path.join(repo, "scripts", "seal.log"), "w").write("x\n")
        open(os.path.join(repo, "SKILL.md"), "w").write("# t\n")
        try:
            for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                        ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "i"]):
                subprocess.run(cmd, cwd=repo, check=True, capture_output=True, timeout=60)
            ok_on = check_tracking(repo)[0] == 0
            subprocess.run(["git", "rm", "--cached", "-q", "--", "scripts/seal.log"],
                           cwd=repo, check=True, capture_output=True, timeout=60)
            r_off, l_off = check_tracking(repo)
            ok_b = ok_on and r_off == 1 and "脱离跟踪态" in l_off[0]
            print("[%s] 跟踪↔脱跟踪双向: 在跟踪判绿=%s / untrack 判红=%s" % ("PASS" if ok_b else "FAIL", ok_on, r_off))
        except Exception as e:
            ok_b = False
            print("[FAIL] 第二查负例 B 夹具不可跑：%s" % str(e)[:70])
        ok &= ok_b
        # 第二查负例 C：无审计链件但已跟踪可再生命，仍必须判红（治“提前 return 假绿”）
        repo_revive = os.path.join(td, "repo-revive")
        os.makedirs(repo_revive)
        open(os.path.join(repo_revive, ".landing_baseline"), "w").write("runtime\n")
        open(os.path.join(repo_revive, "SKILL.md"), "w").write("# t\n")
        try:
            for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                        ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "i"]):
                subprocess.run(cmd, cwd=repo_revive, check=True, capture_output=True, timeout=60)
            os.remove(os.path.join(repo_revive, ".landing_baseline"))
            r_revive, l_revive = check_tracking(repo_revive)
            ok_c = r_revive == 1 and "可再生命" in l_revive[0]
            print("[%s] 无审计链件+可再生命已跟踪仍判红: rc=%d" %
                  ("PASS" if ok_c else "FAIL", r_revive))
        except Exception as e:
            ok_c = False
            print("[FAIL] 第二查负例 C 夹具不可跑：%s" % str(e)[:70])
        ok &= ok_c
        # 第三查负例（v1.5·双向＋反误报）：入口件 import 兄弟件无守卫必红，补守卫必绿，非入口件不判红
        pkg3 = os.path.join(td, "pyc-pkg")
        os.makedirs(os.path.join(pkg3, "scripts"))
        open(os.path.join(pkg3, "SKILL.md"), "w").write("# t\n")
        open(os.path.join(pkg3, "scripts", "fu_status_x.py"), "w").write("X = 1\n")
        entry = os.path.join(pkg3, "scripts", "entry_x.py")
        body = "import sys\nfrom fu_status_x import X\nif __name__ == '__main__':\n    print(X)\n"
        open(entry, "w").write(body)
        r3, l3 = check_pyc_guard(pkg3)
        ok3a = r3 == 1 and "entry_x.py" in "".join(l3)
        print("[%s] 入口件无守卫必红: rc=%d 期望=1" % ("PASS" if ok3a else "FAIL", r3))
        ok &= ok3a
        open(entry, "w").write(body.replace("import sys\n", "import sys\nsys.dont_write_bytecode = True\n", 1))
        r3b, l3b = check_pyc_guard(pkg3)
        ok3b = r3b == 0 and "PYC-GUARD:OK" in "".join(l3b)
        print("[%s] 补守卫必绿: rc=%d 期望=0" % ("PASS" if ok3b else "FAIL", r3b))
        ok &= ok3b
        os.remove(entry)
        # 非入口兄弟件（无 __main__ 分支）同款 import，不判红——它的 pyc 由 import 它的入口决定
        open(os.path.join(pkg3, "scripts", "lib_y.py"),
             "w").write("import sys\nfrom fu_status_x import X\nprint(X)\n")
        r3c, _ = check_pyc_guard(pkg3)
        ok3c = r3c == 0
        print("[%s] 非入口件不判红（反误报）: rc=%d 期望=0" % ("PASS" if ok3c else "FAIL", r3c))
        ok &= ok3c
        rc = check(os.path.join(td, "nope"))
        print("[%s] 包根不可达必显形: exit=%d 期望=2" % ("PASS" if rc == 2 else "FAIL", rc))
        ok &= rc == 2
    print("SELFTEST:%s" % ("OK" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--selftest", action="store_true", help="夹具双向自检（run.sh 常驻调用）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    return check(os.path.abspath(a.skill_root))


if __name__ == "__main__":
    sys.exit(main())
