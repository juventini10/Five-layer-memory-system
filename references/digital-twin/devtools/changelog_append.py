#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/守卫/changelog_append.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
# -*- coding: utf-8 -*-
"""changelog_append.py v1.8 — 变更日志唯一合法写入口（append-only 账本协议）

根因（2026-08-23 DSH 三明智 L2 判定）：变更日志.md 曾被 444 幽灵权限锁定——
守卫家族全量 grep 无任何 chmod 机制 = 无主锁状态（ctime 已被现场解锁覆盖·归因永久不可考，
这恰好证明：无所有者的锁 = 不可调试的状态）。危害链条：合法追加被拒 → 各端 AI 各自解锁
（姿势漂移）或干脆不记（学习闭环断血）。

第一性原理：要保护的是【历史不可篡改】，不是【文件不可触碰】。

三层防线分工（各管一种坏事·互不越权）：
  git              → 管【改历史】（diff/log 永久可查·事后审计兜底）
  changelog_guard  → 管【漏记录】（--check 内容层检测·既有机制不动）
  本脚本           → 管【写入语义】（账本常态 444 · 校验→按需解锁→追加→try/finally 回锁）

用法：
  python3 changelog_append.py --tool "DeepSeek Harness" --file "开发工具/xxx.py" \
      --version "vA→vB" --desc "一句话说明"
退出码：0 成功 | 2 输入校验拒绝（未触碰账本） | 3 IO/回锁失败（大声报错+手动恢复指引）
设计约束：纯 stdlib 零依赖（铁律-014 写入工具安全·append-only；坏不得堵死最后的人工通道）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import datetime
import os
import re
import stat
import sys

# v1.0.1 根治（2026-10-07）：默认值曾硬编 ~/变更日志.md——该路径不存在，任何 cwd 裸调均 exit=3。
# 现改为「脚本自身位置派生 → 家目录锚兜底」：真源面（脚本中心/开发工具）派生命中，装机面兜底命中。
_SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
# 2026-10-20（Q4/#5·Win 反馈）：候选面曾只有「脚本旁」+「~/个人AI档案」两处——
#   非默认记忆中心（用户自命名/异盘/中文用户名）两处全落空 ⇒ exit=3 写不进。
#   修法=沿脚本位置上溯最多 4 级 + 显式 MC 环境变量 + 家目录默认，按序取第一个存在件；
#   仍然全空时沿用"脚本旁"（保持旧报错语义可诊断），⛔不静默新建账本。
def _walk_up_dirs(start, levels=4):
    cur = start
    out = []
    for _ in range(levels):
        cur = os.path.dirname(cur)
        if not cur or cur == os.path.dirname(cur):
            break
        out.append(cur)
    return out
# 账本根候选（顺序保持：脚本旁优先→env→上溯→作者兜底）
_ROOTS = [os.path.normpath(os.path.join(_SCRIPT_DIR, os.pardir))]
# 显式 MC 环境变量优先于目录上溯（2026-10-20 审查吸收：上溯可能先命中父目录里别人的账本）
_mc_env = os.environ.get("MEMORY_CENTER") or os.environ.get("MC_PATH")
if _mc_env:
    _ROOTS.append(os.path.expanduser(_mc_env))
for _d in _walk_up_dirs(_SCRIPT_DIR, 4):
    _ROOTS.append(_d)
_ROOTS.append(os.path.expanduser("[记忆共享中心]"))
# 每个根补两种布局：<root>/变更日志.md 与 <root>/记忆规则/变更日志.md
#   （2.2.8 上游反馈Bug2：安装包规则层账本落 <MC>/记忆规则/，旧候选只认根→fail(3)；作者本机账本在MC根故未暴露）
_CANDIDATES = []
for _r in _ROOTS:
    _CANDIDATES.append(os.path.join(_r, "变更日志.md"))
    _CANDIDATES.append(os.path.join(_r, "记忆规则", "变更日志.md"))
# 候选全空=不猜落点（write 段对不存在目标会 fail(3) 大声报错）
DEFAULT_TARGET = next((p for p in _CANDIDATES if os.path.exists(p)), "")
LOCK_MODE = 0o444
UNLOCK_MODE = 0o644


def fail(code, msg):
    print("[changelog_append]{}".format(msg), file=sys.stderr)
    sys.exit(code)


class Reject(Exception):
    """输入不合格——main() 转 exit 2（此时账本一个字节都没动）。"""


# v1.7(2026-11-13·Qoder Desktop 端童灵·本轮自踩实证)：成员切分须同时认**空格包 ASCII `+`**。
# 原式只认全角「＋」／无空格的 `A+B`／空格包全角逗号，而实际写入惯例是 `A.md + B.md`（键盘默认形态），
# 于是 `--file` 被当单成员 → 落一条 guard 无法按位绑定的合记行（读取侧 `changelog_guard.sh:414`
# 合记分支只认单一 `A→B` 区间，斜杠列版本绑定失败）→ 逐件假红。
# 本轮实证：中央账 09:45 行「守卫编写规范.md + 02-脚本家族实例/守卫家族实例.md + 03-进度看板.md
# | v1.2.311 / v1.1.51 / v1.230」让 `守卫家族实例.md` 被判「日志最后版本 v1.1.48」。
# 姿势：改写入侧不改造具（`changelog_guard.sh` 的 `+` 判定已把这类行标为多文件，问题只在写入口
# 没展开；⛔放宽读取侧绑定＝拆 v1.10 防跨键互灌的契约）。路径含 " + " 的极端输入会被切成多成员，
# 随即撞上「版本数≠成员数」exit 2 大声拒绝＝fail-closed，不静默造错账。
MEMBER_SPLIT_RE = r"＋|(?<=\S)\+(?=\S)|(?<=\s)\+(?=\s)|(?<=\S)，(?=\S)"


def _ver_tokens(s):
    if not s or s == "—":
        return []
    out = []
    for sg in [x.strip() for x in re.split(r"[／/,，]", s) if x.strip()]:
        ms = re.findall(r"(?:v|新建[→#-])?[0-9]+(?:\.[0-9]+){1,2}", sg)
        if not ms:
            continue
        tok = ms[-1]                                       # A→B 取末位=当前版
        tok = re.sub(r"^新建[→#-]", "", tok)
        out.append(tok if tok.startswith("v") else "v" + tok)
    return out


def esc_cells(s):
    """v1.8(2026-11-18) 列数保护：单元格内裸 ASCII 竖线会把 5 列行撑成 6 列，
    pre-commit md_table_shape_guard 当场判红（实证：desc 里「v1.2|2026-08-07」）。
    归口＝全角｜（本件既有惯例：版本分隔用／｜，见 --version 用法与 S9 夹具）。
    返回 (转义后文本, 转义处数)。"""
    out = s.replace("|", "｜")
    return out, s.count("|")


def build_rows(today, tool, file_, version, desc):
    """按成员逐行展开并绑定版本归属；单成员走原形态，零行为变化。"""
    today, tool = esc_cells(today)[0], esc_cells(tool)[0]
    members = [m.strip().lstrip("{[").rstrip("}]").strip()
               for m in re.split(MEMBER_SPLIT_RE, esc_cells(file_)[0]) if m.strip()]
    version = esc_cells(version)[0]
    desc = esc_cells(desc)[0]
    toks = _ver_tokens(version)
    if len(members) > 1 and version != "—" and not toks:
        # 静默填「—」= 版本被吃掉而账本照记「已记」——正是本件要根治的形态，⛔不允许。
        raise Reject("[拒写] --file 有 {} 个成员，但 --version「{}」解析不出任何版本 token"
                     "——无法绑定归属，请拆成多次调用".format(len(members), version))
    if len(members) > 1 and len(toks) not in (0, 1, len(members)):
        raise Reject("[拒写] --file 有 {} 个成员，但 --version 给出 {} 个版本 token {}"
                     "——无法按位绑定归属。请拆成多次调用，或使版本数=成员数"
                     .format(len(members), len(toks), toks))
    if len(members) > 1:
        return ["| {} | {} | {} | {} | {} |".format(
            today, tool,
            "{}({})".format(m, toks[0] if len(toks) == 1 else toks[i]) if toks else m,
            toks[0] if len(toks) == 1 else (toks[i] if toks else "—"),
            desc) for i, m in enumerate(members)]
    return ["| {} | {} | {} | {} | {} |".format(today, tool, file_, version, desc)]


def selftest():
    """v1.7 双向夹具：正例必展开／负例必拒／变异腿必退回单行／端到端真写盘。

    夹具只在本函数内改 MEMBER_SPLIT_RE（变异腿），生产 build_rows() 无测试分支。
    """
    import subprocess
    import tempfile
    today = "2026-11-13"
    results = []

    def chk(name, cond, detail=""):
        results.append((name, bool(cond), detail))

    old_re = MEMBER_SPLIT_RE
    try:
        # S1 本轮病灶形态：空格包 ASCII `+` 必按成员展开并按位绑版
        r = build_rows(today, "Qoder Desktop", "记忆蓝图/A.md + 记忆蓝图/B.md",
                       "v1.2.311／v1.1.51", "D")
        chk("S1 空格包+ 必展开并按位绑版",
            len(r) == 2 and "| 记忆蓝图/A.md(v1.2.311) | v1.2.311 |" in r[0]
            and "| 记忆蓝图/B.md(v1.1.51) | v1.1.51 |" in r[1], str(r))
        # S2 v1.6 全角「＋」形态照旧（⛔本次改动不得回退既有能力）
        r2 = build_rows(today, "T", "A.md＋B.md", "v1.0→v1.1／v2.0→v2.1", "D")
        chk("S2 全角＋形态照旧",
            len(r2) == 2 and "(v1.1)" in r2[0] and "(v2.1)" in r2[1], str(r2))
        # S3 单成员零行为变化：原样一行，不套注记
        r3 = build_rows(today, "T", "脚本中心/x.py", "v1.0→v1.1", "D")
        chk("S3 单成员零行为变化",
            len(r3) == 1 and r3[0] == "| 2026-11-13 | T | 脚本中心/x.py | v1.0→v1.1 | D |", r3[0])
        # S4 负例：成员数≠版本数必拒（不可按位绑定＝不静默造账）
        for nm, f, v in (("S4 版本数<成员数必拒", "A.md + B.md + C.md", "v1.0／v2.0"),
                         ("S5 多成员无版本 token 必拒", "A.md + B.md", "无版本号")):
            try:
                build_rows(today, "T", f, v, "D")
                chk(nm, False, "未拒写")
            except Reject as e:
                chk(nm, "拒写" in str(e), str(e))
        # S6 单一版本广播（三层同版联动=同一事件·设计内）
        r6 = build_rows(today, "T", "A.md + B.md", "v1.0→v1.1", "D")
        chk("S6 单版本广播两行同版",
            len(r6) == 2 and "(v1.1)" in r6[0] and "(v1.1)" in r6[1], str(r6))
        # S7 变异腿（堵空转夹具）：切分式置回旧式后 S1 输入必退回单行＝红来自比较而非缺件
        globals()["MEMBER_SPLIT_RE"] = r"＋|(?<=\S)\+(?=\S)|(?<=\S)，(?=\S)"
        r7 = build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D")
        chk("S7 变异：旧切分式必退回单行（不展开）", len(r7) == 1 and "A.md + B.md" in r7[0], str(r7))
        globals()["MEMBER_SPLIT_RE"] = old_re
        r7b = build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D")
        chk("S7b 未变异对照（恢复后必仍展开）", len(r7b) == 2, str(r7b))
        # S8 幂等：同输入两次逐字节相等
        chk("S8 幂等", build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D") ==
            build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D"))
        # S10 v1.8 列数保护：说明含裸 ASCII 竖线不得撑列（实证 2026-11-18 pre-commit J2 判红）
        r10 = build_rows(today, "T", "A.md", "v1.0→v1.1", "body 原写 v1.2|2026-08-07（未同步）")[0]
        chk("S10 转义正例：6 竖线＋全角｜落地",
            r10.count("|") == 6 and "v1.2｜2026-08-07" in r10, r10[:160])
        r10b = build_rows(today, "T", "A.md", "v1.0→v1.1", "P1|Q|R")[0]
        chk("S10b 多处竖线仍单行 5 列", r10b.count("|") == 6 and r10b.count("｜") == 2, r10b[:160])
        # S9 端到端真写盘（隔离 --target）：两行落账 + 回锁 444 + 负例不动字节
        d = tempfile.mkdtemp(prefix="cla_selftest.")
        led = os.path.join(d, "变更日志.md")
        with open(led, "w", encoding="utf-8") as f:
            f.write("# 变更日志\n\n| 日期 | 工具 | 文件 | 版本 | 说明 |\n|---|---|---|---|---|\n")
        os.chmod(led, LOCK_MODE)
        argv = [sys.executable, os.path.realpath(__file__), "--tool", "T",
                "--file", "记忆蓝图/A.md + 记忆蓝图/B.md", "--version", "v9.0／v9.1",
                "--desc", "selftest", "--target", led]
        p = subprocess.run(argv, capture_output=True, text=True)
        body = open(led, encoding="utf-8").read().rstrip("\n").split("\n")
        mode = stat.S_IMODE(os.stat(led).st_mode)
        chk("S9 端到端：rc0＋落 2 行＋逐成员注记＋回锁444",
            p.returncode == 0 and len(body) == 6 and body[-2].split("|")[3].strip().endswith("(v9.0)")
            and body[-1].split("|")[3].strip().endswith("(v9.1)") and mode == LOCK_MODE,
            "rc={} lines={} mode={:o}".format(p.returncode, len(body), mode))
        size_before = os.path.getsize(led)
        p2 = subprocess.run(argv[:2] + ["--tool", "T", "--file", "A.md + B.md + C.md",
                                        "--version", "v1.0／v2.0", "--desc", "x",
                                        "--target", led], capture_output=True, text=True)
        chk("S9b 负例端到端：exit2 且账本零字节变化",
            p2.returncode == 2 and os.path.getsize(led) == size_before,
            "rc={} size={}->{}".format(p2.returncode, size_before, os.path.getsize(led)))
        os.chmod(led, UNLOCK_MODE)
    finally:
        globals()["MEMBER_SPLIT_RE"] = old_re
    bad = [x for x in results if not x[1]]
    for nm, ok, detail in results:
        print("{} {}{}".format("✅" if ok else "❌", nm, "" if ok else " ｜" + detail[:160]))
    print("SELFTEST {} ({}/{})".format("PASS" if not bad else "FAIL",
                                       len(results) - len(bad), len(results)))
    return 1 if bad else 0


def main():
    if "--selftest" in sys.argv:      # 夹具入口·不参与写入判据
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description="变更日志唯一合法写入口（append-only 协议）")
    ap.add_argument("--tool", required=True, help="执行端工具名（规范名·如 DeepSeek Harness）")
    ap.add_argument("--file", required=True, help="本次变更涉及的主文件/范围（表内第3列）")
    ap.add_argument("--version", default="—", help="版本变化（表内第4列·无则填 —）")
    ap.add_argument("--desc", required=False, help="一句话说明（表内第5列）")
    ap.add_argument("--desc-file", default=None,
                  help="从文件读取说明（含 emoji／长文本优先用它·绕开 argv 传输层丢字符）")
    ap.add_argument("--target", default=DEFAULT_TARGET, help="账本路径（默认中央变更日志·可用于隔离压测）")
    a = ap.parse_args()

    # ① 输入校验（不合格 exit 2·此时账本一个字节都没动）
    today = datetime.date.today().isoformat()
    if bool(a.desc) == bool(a.desc_file):
        fail(2, "[拒写] --desc 与 --desc-file 必须二选一")
    _raw_desc = a.desc
    if a.desc_file:
        _p = os.path.expanduser(a.desc_file)
        if not os.path.exists(_p):
            fail(2, "[拒写] --desc-file 不存在: {}".format(_p))
        with open(_p, encoding="utf-8") as _f:
            _raw_desc = _f.read()
    tool, file_, desc = a.tool.strip(), a.file.strip(), " ".join(str(_raw_desc).split())
    version = (a.version or "—").strip() or "—"
    # v1.5.4 U+FFFD 写前闸（2026-10-12 成长箱 Loop 亲造实证）：命令行 argv 经传输层会把 astral emoji
    # 打成两个 U+FFFD 落进账本＝静默 mojibake；同一病已让 反哺日志 R-20261012-03 的 📅 隐身、
    # 整条条目躲过全部闸门校验（schema_check v2.2.2 首跑才逮住）。拒写不照收——坏字节进不了 444 账本；
    # 正路是长文本走 --desc-file（读文件不走 argv）。
    for _nm, _v in (("tool", tool), ("file", file_), ("version", version), ("desc", desc)):
        if "\ufffd" in _v:
            fail(2, "[拒写] {} 字段含 U+FFFD 替换符（传输层 mojibake）——含 emoji 的说明请改走 "
                    "--desc-file <路径>，或去掉 emoji 重跑".format(_nm))

    if not tool or not file_ or not desc:
        fail(2, "[拒写] --tool/--file/--desc 均不能为空")

    # v1.6(2026-11-06·童灵根治「跨键版本互灌」)：多文件合记行的版本归属依赖 guard 提取器的
    # 行级多文件判定，而该判定只认 ASCII `+` / `{}` / 逗号——写入惯例却是全角「＋」，
    # 于是 guard 把这类行当**单文件行**扫 $5，把同一个版本灌给行内每个成员。
    # 实证（本轮自造）：`摘要版＋shadow_sleep_gate.py | v8.55→v8.56／gate v1.0→v1.2`
    # 让 shadow_sleep_gate.py 在中央账的真身 v1.2 被 v8.56 覆盖。
    # 姿势：⛔不盲改 72KB 共享匹配器（380 行历史一次性翻成报警=代价不对称·#C256），
    # 改在源头——多成员时逐成员成行，版本按位绑定并写进 guard 的**文件列注记通道**
    # `path(vX.Y.Z)`（该通道天然按 key 绑定，本就是设计给多文件行用的合法形态）。
    # 单成员行走原路径，零行为变化。v1.7 起切分形态与展开逻辑提为 build_rows()（夹具可直调）。
    try:
        rows = build_rows(today, tool, file_, version, desc)
    except Reject as e:
        fail(2, str(e))
    row = "\n".join(rows)
    for _r in rows:
        if not _r.startswith("| {} | ".format(today)) or not _r.endswith(" |"):
            fail(2, "[拒写] 行格式异常：{}".format(_r))
        # v1.8 列数硬闸：5 列表＝6 个竖线。esc_cells 已使裸竖线不可能落账，此处兜住
        # 未来新增字段绕过转义的情况（⛔让坏行写到盘上再被 pre-commit 逮）。
        if _r.count("|") != 6:
            fail(2, "[拒写] 表格列数异常（应 6 竖线＝5 列，实得 {}）：{}"
                    .format(_r.count("|"), _r[:120]))
    _piped = sum(esc_cells(x)[1] for x in (desc, a.file, version))
    if _piped:
        print("⚙️ [列数保护] 说明/文件/版本内 {} 处裸 ASCII 竖线已转全角｜"
              "（防表格撑列·原文语义不变）".format(_piped), file=sys.stderr)

    # ② 受控追加（按需解锁 → O_APPEND → finally 回锁）
    target = a.target
    if not os.path.exists(target):
        fail(3, "[拒写] 账本不存在: {}".format(target))
    try:
        cur = stat.S_IMODE(os.stat(target).st_mode)
        if cur & 0o222 == 0:            # 只读态才解锁（已是可写则不动）
            os.chmod(target, UNLOCK_MODE)
        needs_nl = False
        try:
            with open(target, "rb") as fb:
                fb.seek(-1, os.SEEK_END)
                needs_nl = fb.read(1) != b"\n"
        except OSError:
            pass                        # 空文件
        with open(target, "a", encoding="utf-8") as f:
            f.write(("\n" if needs_nl else "") + row + "\n")
    except Exception as e:
        fail(3, "[错误] 追加失败: {}\n手动恢复指引: chmod 644 '{}' 后人工补行:\n{}".format(e, target, row))

    # ③ 回锁断言（裸奔 = 最严重的失败模式·必须大声喊出来）
    try:
        if stat.S_IMODE(os.stat(target).st_mode) != LOCK_MODE:
            os.chmod(target, LOCK_MODE)
    except Exception as e:
        fail(3, "[严重] 回锁失败: {} —— 账本正在裸奔！立即执行: chmod 444 '{}'".format(e, target))
    end_mode = stat.S_IMODE(os.stat(target).st_mode)
    print("APPENDED {} bytes -> {}".format(len(row.encode("utf-8")), target))
    print("TIME {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    for _r in rows:
        print("ROW {}".format(_r))          # v1.6: 多成员逐行回显——原单条 ROW 打印让第 2..N 行
                                            # 不带前缀，AI relay 时看不见自己刚写了哪几个文件
    if end_mode != LOCK_MODE:
        fail(3, "[严重] 结束模式 {:o} != 444 —— 账本未回锁！".format(end_mode))
    print("LOCK 444 ok")


if __name__ == "__main__":
    main()
