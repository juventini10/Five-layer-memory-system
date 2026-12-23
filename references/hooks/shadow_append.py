#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/记忆蒸馏/shadow_append.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
# -*- coding: utf-8 -*-
"""shadow_append.py v1.1.0 — SHADOW.md 合法写入口（解锁→段内插入→回锁·append-only 语义保护）

根因（与 changelog_append v1.0.0 同源）：SHADOW.md 曾被 0444 无主锁锁定，且全系统
没有任何脚本负责解锁写入它——AI 手工 Write/Edit 必 permission denied，导致潜意识层
写入管线自 2026-09-03 后断裂。本脚本补上"解锁→插入→回锁"机制，与 changelog_append
同构，使 SHADOW 写入成机制、不靠 AI 记得 chmod（机制代意志·对应 shadow-protocol 机械睡眠闸）。

第一性原理：要保护的是【历史不可篡改】，不是【文件不可触碰】。
三层防线分工：git 管改历史 / shadow_append 管写入语义（常态 444·校验→解锁→插入→回锁）。

用法：
  python3 shadow_append.py --date 2026-09-11 --icon 🔴 --title "..." --quadrant 未知已知 \
      --type 作息违背 --fact "..." --attribution "..." --selfcheck "✅" \
      --related "..." --count "..." [--cross "..."] [--positive "..."] [--note "..."] \
      [--source WorkBuddy] [--dry-run]
退出码：0 成功 | 2 输入校验拒绝（未触碰文件） | 3 IO/回锁失败（大声报错+手动恢复指引）
设计约束：纯 stdlib 零依赖（铁律-014 写入工具安全；坏不得堵死最后的人工通道）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import datetime
import os
import stat
import sys

DEFAULT_TARGET = os.path.expanduser("[记忆共享中心]/潜意识层/SHADOW.md")
ANCHOR_PREFIX = "## 📋 日报联动"
ANCHOR_SECTION_TITLE = "## 📋 日报联动⚠️记录"
LOCK_MODE = 0o444
UNLOCK_MODE = 0o644


def fail(code, msg):
    print("[shadow_append]{}".format(msg), file=sys.stderr)
    sys.exit(code)


def build_block_lines(a, preserve_blocks=False):
    import re
    lines = []

    def is_block(value):
        return ("\n" in value or "\r" in value or value.startswith(("    ", "\t"))
                or bool(re.match(r"^\s*(?:>|`{3,}|~{3,}|(?:[-+*]|\d+[.)])\s+>)", value)))

    def add(label, value, strip=True):
        prefix = "- **{}**：".format(label)
        if preserve_blocks and is_block(value):
            lines.extend([prefix, "", *value.splitlines(), ""])
        else:
            lines.append(prefix + (value.strip() if strip else value))

    if preserve_blocks and any(is_block(v) for v in (a.date, a.icon, a.title, a.source)):
        lines.append("### 日报联动记录")
        for label, value in (("日期", a.date), ("图标", a.icon), ("标题", a.title), ("来源端", a.source)):
            add(label, value)
    else:
        lines.append("### {} {} {} [{}]".format(a.date, a.icon, a.title.strip(), a.source))
    for label, value in (("认知象限", a.quadrant), ("偏差类型", a.type), ("事实", a.fact),
                         ("归因", a.attribution), ("自查确认", a.selfcheck)):
        add(label, value, strip=label not in ("认知象限", "偏差类型"))
    if a.cross and a.cross.strip():
        add("交叉验证", a.cross)
    add("关联模式", a.related)
    add("连续计数", a.count)
    if a.positive and a.positive.strip():
        add("积极信号", a.positive)
    if a.note and a.note.strip():
        add("注意", a.note)
    return lines


def _load_memory_instruction_check():
    import importlib.util
    import json
    from pathlib import Path
    here = Path(__file__).resolve().parent
    roots = [here, *list(here.parents)[:6], Path(DEFAULT_TARGET).parent.parent]
    for key in ("BULUOTUO_PATH_ARCHIVE_ROOT", "BULUOTUO_PATH_DEVTOOLS"):
        if os.environ.get(key):
            roots.append(Path(os.path.expanduser(os.environ[key])))
    declarations = [p / "runtime_paths.json" for p in roots]
    if os.environ.get("BULUOTUO_RUNTIME_PATHS"):
        declarations.insert(0, Path(os.path.expanduser(os.environ["BULUOTUO_RUNTIME_PATHS"])))
    if os.environ.get("DOENGLINGZ_CONFIG_DIR"):
        cfg = Path(os.path.expanduser(os.environ["DOENGLINGZ_CONFIG_DIR"]))
        declarations[:0] = [cfg / "doenglingz/runtime_paths.json", cfg / "runtime_paths.json"]
    for declaration in declarations:
        try:
            data = json.loads(declaration.read_text(encoding="utf-8"))
            roots.extend(Path(os.path.expanduser(data[k])) for k in ("archive_root", "devtools") if data.get(k))
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    for root in roots:
        for relative in ("", "守卫", "scripts", "devtools", "脚本中心/守卫", "脚本中心", "数字分身/devtools", "references/scripts", "references/digital-twin/devtools"):
            candidate = root / relative / "memory_instruction_check.py"
            if candidate.is_file():
                spec = importlib.util.spec_from_file_location("memory_instruction_check", candidate)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                return module
    raise ImportError("memory_instruction_check.py 缺失，拒绝目标机器写入")


def _check_memory_input(a):
    names = ("memory.md", "shadow.md", "动态状态快照.md", "00_动态状态快照.md")
    if not any(str(p).replace("\\", "/").rsplit("/", 1)[-1].casefold() in names
               for p in (a.target, os.path.realpath(os.path.expanduser(a.target)))):
        return False
    try:
        checker = _load_memory_instruction_check()
        if not checker.is_target(a.target):
            return False
        errors = []
        for field, value in vars(a).items():
            # v1.x 根治（2026-12-23·WB端 v2.2.42 升级反馈 #2·群友 v2.2.41 反馈 #7 未收口）：
            #   API 直调时可选参数常为 None，而 check_text(None) 实测抛
            #   `TypeError: 新增文本必须为字符串` ⇒ 门卫自己变成崩溃点（CLI 默认空串才没暴露）。
            #   None 与空串同义（无输入可检），跳过而非抛。
            if value is None:
                continue
            if field not in ("target", "dry_run"):
                findings = checker.check_text(value)
                if findings:
                    errors.append(field + ": " + checker.format_findings(findings))
    except Exception as exc:
        fail(2, "[拒写] source=machine 检查失败: {}".format(exc))
    if errors:
        fail(2, "[拒写] source=machine " + "; ".join(errors))
    return True


def main():
    ap = argparse.ArgumentParser(description="SHADOW.md 合法写入口（解锁→段内插入→回锁）")
    ap.add_argument("--date", required=True, help="条目日期 YYYY-MM-DD（机械闸触发夜）")
    ap.add_argument("--icon", default="🔴", help="图标 🔴/⚠️/✅")
    ap.add_argument("--title", required=True, help="偏差简述")
    ap.add_argument("--quadrant", default="未知已知", help="认知象限（默认未知已知）")
    ap.add_argument("--type", required=True, help="偏差类型枚举")
    ap.add_argument("--fact", required=True, help="事实（客观数据）")
    ap.add_argument("--attribution", required=True, help="归因")
    ap.add_argument("--selfcheck", default="—", help="自查确认")
    ap.add_argument("--cross", default="", help="交叉验证（可选）")
    ap.add_argument("--related", default="—", help="关联模式")
    ap.add_argument("--count", default="—", help="连续计数")
    ap.add_argument("--positive", default="", help="积极信号（可选）")
    ap.add_argument("--note", default="", help="注意（可选）")
    ap.add_argument("--source", default="WorkBuddy", help="来源端")
    ap.add_argument("--target", default=DEFAULT_TARGET, help="SHADOW.md 路径")
    ap.add_argument("--dry-run", action="store_true", help="只校验+打印，不写盘")
    a = ap.parse_args()

    # ① 输入校验（不合格 exit 2·此时文件一个字节都没动）
    if not (a.date and a.title.strip() and a.type.strip()
            and a.fact.strip() and a.attribution.strip()):
        fail(2, "[拒写] date/title/type/fact/attribution 均不能为空")
    preserve_blocks = _check_memory_input(a)
    block_lines = build_block_lines(a, preserve_blocks=preserve_blocks)
    block_text = "\n".join(block_lines) + "\n"
    if a.dry_run:
        print("[dry-run] 拟插入块:\n" + block_text)
        print("DRYRUN ok (未写盘)")
        return

    target = a.target
    if not os.path.exists(target):
        fail(3, "[拒写] 目标不存在: {}\n"
                "修法：安装器 bootstrap_runtime_state 会在缺件时建 SHADOW 空骨架；"
                "存量机请重跑 install_scripts.py <记忆中心>，或手工建文件后重试。".format(target))

    # ② 读取 + 定位锚点段首行
    try:
        with open(target, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        fail(3, "[错误] 读取失败: {}".format(e))
    src_lines = content.split("\n")
    insert_idx = None
    for i, ln in enumerate(src_lines):
        if ln.startswith(ANCHOR_PREFIX):
            insert_idx = i + 1  # 锚点段首行之后插入（保持倒序·最新在上）
            break
    anchor_created = False
    if insert_idx is None:
        # 缺锚点自愈（V2.2.38·端机 G-01 根治）：装机态 SHADOW.md 由 step7 从答题数据生成、
        # 不走包内模板，锚点段不保证存在。拒写会让 daily-buddy 机械睡眠闸静默停摆，
        # 且只在调用当下报错、不调用看不见。append-only 语义不变：只在文末追加锚点段，
        # ⛔不改既有任一字节（历史不可篡改仍是第一性约束）。
        src_lines = src_lines + ["", ANCHOR_SECTION_TITLE, ""]
        insert_idx = len(src_lines) - 1
        anchor_created = True

    new_lines = src_lines[:insert_idx] + block_lines + src_lines[insert_idx:]
    new_content = "\n".join(new_lines)
    if new_content == content:
        fail(2, "[拒写] 插入后内容无变化（锚点定位异常）")

    # 备份（铁律-005④·改前先备份·用 cp 不 mv）
    backup = target + ".bak." + datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    try:
        with open(backup, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        fail(3, "[错误] 备份失败: {}（原文件未动）".format(e))

    # ③ 解锁→写→回锁（try/finally 兜底·回锁失败=最严重模式·必须大声喊）
    try:
        cur = stat.S_IMODE(os.stat(target).st_mode)
        if cur & 0o222 == 0:            # 只读态才解锁（已是可写则不动）
            os.chmod(target, UNLOCK_MODE)
        try:
            with open(target, "w", encoding="utf-8") as f:
                f.write(new_content)
        finally:
            try:
                os.chmod(target, LOCK_MODE)
            except Exception as e:
                fail(3, "[严重] 回锁失败: {} —— 文件正在裸奔！立即执行 chmod 444 '{}'".format(e, target))
    except Exception as e:
        fail(3, "[错误] 写入失败: {}\n手动恢复: 从备份 {} 还原".format(e, backup))

    # ④ 校验回锁 + 内容落地（防整体写回事故·读回验锚点与首行）
    end_mode = stat.S_IMODE(os.stat(target).st_mode)
    if end_mode != LOCK_MODE:
        fail(3, "[严重] 结束模式 {:o} != 444 —— 未回锁！".format(end_mode))
    with open(target, "r", encoding="utf-8") as f:
        final = f.read()
    first_line = block_lines[0]
    if first_line not in final or ANCHOR_PREFIX not in final:
        fail(3, "[严重] 内容校验失败——插入可能丢失。从备份 {} 还原".format(backup))
    print("INSERTED 1 entry -> {}".format(target))
    if anchor_created:
        print("ANCHOR-CREATED '{}'（原文件无此段·已文末追加·既有条目零改动）".format(ANCHOR_SECTION_TITLE))
    print("TIME {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    print("HEAD {}".format(first_line))
    print("LOCK 444 ok")
    print("BACKUP {}".format(backup))


if __name__ == "__main__":
    main()

