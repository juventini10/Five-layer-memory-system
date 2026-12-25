#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
followup_consumer_probe.py v1.1.0 —— 「到期有没有消费者」只读探测器（全客户端共用一条尺）

为什么需要：decision-room.md 是六端共写的，但「超期未裁」在各端是否真被某个定时器/钩子
驱动去处置，是各端自己的事。Mac 端实测 `grep -l triwich ~/Library/LaunchAgents/*.plist` 零命中
⇒ 本端无腿（2026-12-24 L2 轮取证）；他端未实测，只能请各端在自己窗口跑本脚本自证。

纪律：⛔零写入（不建目录/不写日志/不改台账），唯一副作用是 stdout；⛔不联网；
     搜索面固定枚举（⛔从 $HOME 全扫），每条命中都带原始路径与片段，可被第三者复核。
用法：python3 followup_consumer_probe.py            # 探测本机
     python3 followup_consumer_probe.py --home DIR  # 夹具/换机：把「家目录」指向别处
退出码：0=未找到消费者腿  10=找到 ≥1 条  2=探测自身出错（Fail-Loud·不冒充 0）
末行固定机器读数：`PROBE:consumer_leg=FOUND|NONE outlet_activity=... host=... py=...`
"""
# v1.1.0（2026-12-24 你告知「没有其他机器，就这一台 Mac」后自纠）：端目录面从硬编码 5 个
#   改为「已知名单 ∪ 家顶层特征件发现」——本机实测 9 个客户端目录，首版漏掉 .qoderwork/.trae/
#   .zcode/.openclaw-autoclaw 四个，漏扫的面会冒充「没有腿」；读数行新增 ends/swept 供复核。
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass

import os
import platform
import re
import subprocess
import sys
from datetime import datetime

# 销账活性基线：Mac 端实测最后一次销账日（超期账本证据，2026-12-24 取证）——
# 他端若在此日期之后仍有新销账，说明它自己维护着出队腿（本探测的实证补集）。
LAST_KNOWN_CLOSURE = "2026-11-06"
# 判据用「真调用出队动作」的正则，⛔用泛词：首版用 ("followup","resolve","超期","到期",…) 时
# 本机 17 条命中全是 Python 的 `.resolve()`、注释里的「到期」——假阳性恰好会掩盖要治的洞。
# 分两档：INVOKE=确有调用/读数形态（可判 FOUND）；MENTION=只提到台账（只显形不定案·提及≠出示）。
# plist/systemd unit 把脚本路径与子命令写在相邻两行 ⇒ 允许跨行 60 字符窗口；`(?<![.\w])` 挡掉 `.resolve()`。
INVOKE_RX = re.compile(r"triwich_seal\.py[\s\S]{0,60}?[\"'\s>](?<![.\w])(?:followup|resolve)\b"
                       r"|FOLLOWUP-LIST|followup_ledger")
MENTION_RX = re.compile(r"decision-room|超期未裁|待回访")


SELF = os.path.basename(__file__).lower()


def _scan_text(text):
    """返回 (invoke_hits, mention_hits)，每项 = (命中标记, 原行片段)——行片段留证供第三者复核。"""
    inv, men = [], []
    lines = text.splitlines()
    covered = set()
    for m in INVOKE_RX.finditer(text):
        if SELF in m.group(0).lower():
            continue
        ln = text.count("\n", 0, m.start())
        covered.update(range(max(0, ln - 2), ln + 3))
        snip = re.sub(r"\s+", " ", m.group(0))[:60]
        ctx = lines[ln].strip()[:120] if ln < len(lines) else ""
        inv.append((snip, ctx))
    for i, raw in enumerate(lines):
        if i in covered or SELF in raw.lower():
            continue
        if MENTION_RX.search(raw):
            men.append(("mention", raw.strip()[:150]))
    return inv, men


def _read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def scan_schedulers(home):
    """A) 定时腿：launchd（mac）/schtasks（win）/systemd/crontab。
    返回 (inv, men, bad)：inv=[(源,命中标记,原行)]，men=[(源,原行)]，bad=[不可探面]。"""
    inv, men, bad = [], [], []
    if sys.platform == "win32":
        try:
            r = subprocess.run(["schtasks", "/query", "/fo", "csv", "/nh"],
                               capture_output=True, text=True, timeout=25)
            for kind, ln in _scan_text(r.stdout or "")[0]:
                inv.append(("schtasks /query", kind, ln))
        except Exception as e:  # 探测不到 ≠ 不存在，如实具名
            bad.append("schtasks:%s" % type(e).__name__)
    else:
        dirs = [os.path.join(home, "Library", "LaunchAgents"),
                "/Library/LaunchAgents", "/Library/LaunchDaemons",
                os.path.join(home, ".config", "systemd", "user")]
        for d in dirs:
            if not os.path.isdir(d):
                continue
            for fn in sorted(os.listdir(d)):
                if not fn.endswith((".plist", ".service", ".timer")):
                    continue
                p = os.path.join(d, fn)
                i, m = _scan_text(_read(p))
                for kind, ln in i:
                    inv.append((p, kind, ln))
                for _k, ln in m:
                    men.append((p, ln))
        try:
            r = subprocess.run(["crontab", "-l"], capture_output=True, text=True, timeout=10)
            for kind, ln in _scan_text(r.stdout or "")[0]:
                inv.append(("crontab -l", kind, ln))
        except Exception:
            pass  # 无 crontab 命令/无授权 = 该面不适用，不算命中也不算缺
    return inv, men, bad


# 已知端契约目录名（硬编码兜底·保证即便自动发现失效也扫这些）。
KNOWN_ENDS = (".qoder", ".qoder-cn", ".qoderwork", ".workbuddy", ".trae", ".zcode",
              ".claude", ".codex", ".openclaw-autoclaw")
END_MARKERS = ("settings.json", "hooks.json", "config.json", "mcp.json", "AGENTS.md",
               "CLAUDE.md", "hooks", "skills", "rules")


def discover_ends(home):
    """端目录发现 = 已知名单 ∪ 家目录顶层（仅 os.listdir 一层·⛔递归用户数据）里的点目录特征件。
    为什么必须发现而非硬编码：首版只列 5 个名字，本机实测有 9 个客户端目录（.qoderwork/.trae/
    .zcode/.openclaw-autoclaw 全漏）——漏扫的面会冒充「没有腿」（搜错范围≠不存在）。"""
    ends = set(KNOWN_ENDS)
    try:
        for entry in os.listdir(home):
            if entry.startswith(".") and os.path.isdir(os.path.join(home, entry)):
                if any(os.path.exists(os.path.join(home, entry, m)) for m in END_MARKERS):
                    ends.add(entry)
    except OSError:
        pass
    return sorted(ends)


def scan_runtime_config(home):
    """B) 运行时钩子/配置腿：扫各端契约目录的固定文件名＋hooks/（⛔全 $HOME 递归·会撞发布库与缓存）。"""
    cands = []
    for root in discover_ends(home):
        d = os.path.join(home, root)
        if not os.path.isdir(d):
            continue
        for name in ("settings.json", "hooks.json", "config.json", "mcp.json",
                     "AGENTS.md", "CLAUDE.md", "SOUL.md", "HEARTBEAT.md"):
            cands.append(os.path.join(d, name))
        for sub in ("hooks", "commands", "automations"):
            hd = os.path.join(d, sub)
            if os.path.isdir(hd):
                for fn in sorted(os.listdir(hd)):
                    if fn.endswith((".py", ".sh", ".json", ".md")):
                        cands.append(os.path.join(hd, fn))
    inv, men = [], []
    for p in cands:
        if not os.path.isfile(p) or SELF in p.lower():
            continue
        i, m = _scan_text(_read(p))
        for kind, ln in i:
            inv.append((p, kind, ln))
        for _k, ln in m:
            men.append((p, ln))
    return inv, men


def scan_outlet_activity(home):
    """C) 实证补集：台账里有没有 LAST_KNOWN_CLOSURE 之后的新销账（有=本机确实在出队）。"""
    room = os.environ.get("TRIWICH_DECISION_ROOM") or os.path.join(
        home, "[记忆共享中心]", "技能配置", "triwich", "references", "decision-room.md")
    if not os.path.isfile(room):
        return room, "ABSENT", []
    txt = _read(room)
    # 销账日住在卡头 `状态:已回访(YYYY-MM-DD)`（真台账实测末值 2026-11-06·83 张）——
    # ⛔用 - 登记： 日期（那是立单日，会把「11-06 之后没出队」测成假阳性）
    dates = re.findall(r"^## FU-\d+ · 状态:已回访\((\d{4}-\d{2}-\d{2})\)", txt, re.M)
    newer = [d for d in dates if d > LAST_KNOWN_CLOSURE]
    if not dates:
        outlet = "NO_CLOSURE_EVER"
    else:
        outlet = ("HAS_NEW_CLOSURE" if newer else "NONE_SINCE(%s·末次%s)"
                  % (LAST_KNOWN_CLOSURE, max(dates)))
    return room, outlet, sorted(newer)[-5:]


def main(argv):
    home = os.path.expanduser("~")
    if "--home" in argv:
        i = argv.index("--home")
        if i + 1 >= len(argv):
            print("PROBE:FAIL --home 给了参数但缺值——拒绝探测（空值≠未提供）")
            return 2
        home = os.path.abspath(argv[i + 1])
        if not os.path.isdir(home):
            print("PROBE:FAIL --home 目录不存在：%s" % home)
            return 2
    try:
        s_inv, s_men, bad = scan_schedulers(home)
        c_inv, c_men = scan_runtime_config(home)
        room, outlet, sample = scan_outlet_activity(home)
    except Exception as e:  # 仪器坏了不许报「没有」
        print("PROBE:FAIL 探测异常 %s: %s——本读数不可用作『无消费者』的证据" % (type(e).__name__, e))
        return 2

    print("=== followup 消费者腿探测（只读·triwich_seal v1.6.5 配套）===")
    print("家目录=%s · 平台=%s · python=%s" % (home, platform.system(), platform.python_version()))
    print("\n[A] 定时/服务腿（launchd · schtasks · systemd · crontab）")
    for src, kind, snip in s_inv:
        print("  INVOKE %s [%s] %s" % (src, kind, snip))
    for src, snip in s_men:
        print("  mention(不定案) %s %s" % (src, snip[:110]))
    if not (s_inv or s_men):
        print("  无命中")
    print("\n[B] 运行时钩子/契约配置（扫到的端目录：%s）" % (" ".join(discover_ends(home)) or "无"))
    for src, kind, snip in c_inv:
        print("  INVOKE %s [%s] %s" % (src, kind, snip))
    for src, snip in c_men[:6]:
        print("  mention(不定案) %s %s" % (src, snip[:110]))
    if len(c_men) > 6:
        print("  mention 其余 %d 条（--full 无此项·逐条见文件）" % (len(c_men) - 6))
    if not (c_inv or c_men):
        print("  无命中")
    print("\n[C] 台账出队实证（>%s 的新销账）" % LAST_KNOWN_CLOSURE)
    print("  台账=%s → %s %s" % (room, outlet, ("新销账 " + ",".join(sample)) if sample else ""))

    legs = len(s_inv) + len(c_inv)
    men_only = len(s_men) + len(c_men)
    verdict = "FOUND" if legs else ("SUSPECT" if men_only else "NONE")
    if bad and not legs and verdict != "SUSPECT":
        verdict = "UNKNOWN"  # 该探的探不到，⛔冒充 NONE
    print("\n判读：consumer_leg=%s（真调用腿 %d：定时 %d + 钩子 %d｜仅提及 %d 条不定案%s）｜出队活性=%s"
          % (verdict, legs, len(s_inv), len(c_inv), men_only,
             "·不可探面 " + ",".join(bad) if bad else "", outlet))
    print("PROBE:consumer_leg=%s outlet_activity=%s invoke_legs=%d mentions=%d ends=%d swept=%s host=%s py=%s ts=%s"
          % (verdict, outlet.replace(" ", ""), legs, men_only, len(discover_ends(home)),
             ",".join(discover_ends(home)) or "-", platform.node(),
             platform.python_version(), datetime.now().strftime("%Y-%m-%dT%H:%M:%S")))
    return 10 if legs else (1 if verdict in ("UNKNOWN", "SUSPECT") else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
