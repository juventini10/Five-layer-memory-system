#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_acceptance.py — 可机器化验收 V1-V9 的**双向断言**套件（v8.5.2 新增）

为什么存在（元因治理）：
  V1-V8 原为 SKILL.md 里的一张 prose 表，验收方式=人跑一次默认路径看 exit 0。
  「正常态绿」无法区分「闸门在岗」与「闸门空转」：v8.5.1 实测 8 条缺陷中，5 条正是
  以「全绿」形态长期存活 ——
    · V1 把"找不到"与"外部引用"合并 continue，从未判过红；
    · V7 因此常年 PASS，却在真断链面前无鉴别力；
    · dry-run 写盘且自称"未实际写入"；
    · 位置参数失效，指向沙箱仍读真档案（验收假绿）；
    · eval#39 的 exit 1 判据被表序自愈永久短路（恒真）。
  本套件把每条闸门落成双向断言：**正常态必须绿 + 坏样本必须红**。
  只证明"测过的维度"是不够的（C-040），所以坏样本必须覆盖本次每个真实缺陷形态。

用法：python3 -m pytest scripts/test_acceptance.py -q
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "*.pyc")


def _copy_skill(tmp_path: Path) -> Path:
    """复制被测件到临时目录；补一个同级 daily-buddy 空目录满足目录型依赖存在性。"""
    dst = tmp_path / "skill"
    shutil.copytree(ROOT, dst, ignore=IGNORE)
    (tmp_path / "daily-buddy").mkdir(exist_ok=True)
    return dst


def _run(skill: Path, *args, env=None, timeout=90):
    e = os.environ.copy()
    for k in ("PYTHONHOME", "PYTHONPATH"):
        e.pop(k, None)
    if env:
        e.update(env)
    return subprocess.run([sys.executable, *map(str, args)], cwd=str(skill),
                          capture_output=True, text=True, env=e, timeout=timeout)


def _md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


_SNAPSHOT_TMPL = """# 快照夹具（验收套件）

## 📝 最近变更摘要

| 日期 | 工具 | 文件 | 说明 |
|------|------|------|------|
{rows}

## 其他区域

哨兵串 SNAP-GUARD
"""


def _snapshot(rows) -> str:
    return _SNAPSHOT_TMPL.replace("{rows}", "\n".join(rows))


def _center(tmp_path: Path, days_overdue: int = 30) -> Path:
    d = (datetime.date.today() - datetime.timedelta(days=days_overdue)).isoformat()
    p = tmp_path / "center_fixture.md"
    p.write_text(
        "# 蒸馏中心夹具\n\n## 2026-01\n\n"
        "| 日期 | 类型 | 状态 | 摘要 | 下次执行日期 |\n"
        "|------|------|------|------|--------------|\n"
        f"| 2026-01-01 | 📊 系统日志蒸馏 | ✅ | 夹具行 | {d} |\n",
        encoding="utf-8",
    )
    return p


# ---------- 结构面 ----------

def test_01_structure_and_version():
    s = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    lines = s.splitlines()
    assert len(lines) <= 400, f"SKILL.md {len(lines)} 行 > 400"
    m = re.search(r'^version:\s*"([\d.]+)"', s, re.M)
    assert m, "frontmatter version 缺失"
    heads = [l for l in lines if l.startswith("## ")]
    assert len(heads) == len(set(heads)), "存在重复的 ## 节标题"


def test_02_oneclick_block_covers_all_gates():
    s = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"一条命令跑完全部.*?```bash(.*?)```", s, re.S)
    assert m, "缺少「一条命令跑完全部」块"
    body = m.group(1)
    for key in ("awaken_version_gate_check", "update_snapshot_from_diary",
                "awaken_distill_due_check", "awaken_health_dashboard",
                "test_distill_core", "check_refs_integrity",
                "skill_neutrality_check", "orchestration_gate", "test_acceptance"):
        assert key in body, f"一键验收块缺 {key}（P2-1 回归：声称跑完全部却漏项）"


# ---------- V7 引用完整性：正常绿 + 三类坏样本红 ----------

def test_03_refs_integrity_clean_is_green(tmp_path):
    sk = _copy_skill(tmp_path)
    r = _run(sk, "scripts/check_refs_integrity.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS" in r.stdout


def test_04_ghost_path_ref_is_red(tmp_path):
    """带 references/ 前缀的幻影引用必须判红（V1 曾把"找不到"当外部引用跳过）。"""
    sk = _copy_skill(tmp_path)
    p = sk / "references/dual-mode.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "# 双模式执行手册（轻量 1 步 / 全量 3 步）",
        "# 双模式执行手册（轻量 1 步 / 全量 3 步）\n\n> 探针：references/ghost_acceptance.md §1",
        1), encoding="utf-8")
    r = _run(sk, "scripts/check_refs_integrity.py")
    assert r.returncode == 1, f"V1 空转回归：幻影引用未判红\n{r.stdout}"
    assert "V1 文件不可达" in r.stdout


def test_05_bare_filename_is_skipped_but_counted(tmp_path):
    """裸文件名（白名单已登记的外部规范）应跳过，但跳过数必须上屏，不能静默。"""
    sk = _copy_skill(tmp_path)
    p = sk / "references/dual-mode.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "# 双模式执行手册（轻量 1 步 / 全量 3 步）",
        "# 双模式执行手册（轻量 1 步 / 全量 3 步）\n\n> 探针：Skill标准规范.md §1.1",
        1), encoding="utf-8")
    r = _run(sk, "scripts/check_refs_integrity.py")
    assert r.returncode == 0, r.stdout
    assert "裸文件名跳过" in r.stdout, "跳过必须可观测，不得静默"


def test_05b_bare_filename_unregistered_is_red(tmp_path):
    """未登记的裸文件名必须判红（v8.5.6 端用户反馈⑭：裸名须显式白名单，⛔不许「可能是外部规范」静默跳过）。"""
    sk = _copy_skill(tmp_path)
    p = sk / "references/dual-mode.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "# 双模式执行手册（轻量 1 步 / 全量 3 步）",
        "# 双模式执行手册（轻量 1 步 / 全量 3 步）\n\n> 探针：ghost_external_spec.md §1.1",
        1), encoding="utf-8")
    r = _run(sk, "scripts/check_refs_integrity.py")
    assert r.returncode == 1, r.stdout
    assert "裸文件名未登记" in r.stdout


def test_06_missing_file_dep_is_red(tmp_path):
    sk = _copy_skill(tmp_path)
    (sk / "scripts/awaken_patrol.sh").unlink()
    r = _run(sk, "scripts/check_refs_integrity.py")
    assert r.returncode == 1, "V4 文件型依赖缺失未判红"
    assert "V4 依赖缺失" in r.stdout


def test_07_missing_dir_dep_is_red(tmp_path):
    """目录型依赖 ../daily-buddy/ 必须被校验（原实现正则只认 py/sh/ps1/template）。"""
    sk = _copy_skill(tmp_path)
    shutil.rmtree(tmp_path / "daily-buddy")
    r = _run(sk, "scripts/check_refs_integrity.py")
    assert r.returncode == 1, "V4 目录型依赖缺失未判红（P1-2 回归）"
    assert "目录" in r.stdout and "daily-buddy" in r.stdout


# ---------- P0-1 蒸馏路径可指定 ----------

def test_08_distill_positional_arg_wins(tmp_path):
    """位置参数必须生效：HOME 指向空目录时，若回落 Path.home() 只会得到 NONE。"""
    sk = _copy_skill(tmp_path)
    center = _center(tmp_path)
    fake_home = tmp_path / "fakehome"
    fake_home.mkdir()
    r = _run(sk, "scripts/awaken_distill_due_check.py", center,
             env={"HOME": str(fake_home)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "DUE|🔴严重逾期|📊 系统日志蒸馏" in r.stdout, \
        f"P0-1 回归：位置参数被忽略，回落 Path.home() 得到 {r.stdout!r}"


def test_09_dashboard_distill_env_wins(tmp_path):
    """dashboard 的 DISTILL_CENTER_PATH 必须生效（同一条缺陷的第二张脸）。"""
    sk = _copy_skill(tmp_path)
    center = _center(tmp_path)
    fake_home = tmp_path / "fakehome"
    fake_home.mkdir()
    r = _run(sk, "scripts/awaken_health_dashboard.py", "--summary",
             env={"HOME": str(fake_home), "DISTILL_CENTER_PATH": str(center)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "蒸馏🔴1" in r.stdout, f"P0-1 回归：DISTILL_CENTER_PATH 失效 → {r.stdout!r}"


# ---------- P1-3 / P1-4 快照写入契约 ----------

def test_09b_dashboard_and_detector_share_last_row(tmp_path):
    sk = _copy_skill(tmp_path)
    center = _center(tmp_path)
    future = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    with center.open("a", encoding="utf-8") as f:
        f.write(f"\n## 补记\n\n| 2026-01-02 | 📊 系统日志蒸馏（补跑） | 完成 | 新行 | {future} |\n")
    fake_home = tmp_path / "fakehome"
    fake_home.mkdir()
    env = {"HOME": str(fake_home), "DISTILL_CENTER_PATH": str(center)}
    detector = _run(sk, "scripts/awaken_distill_due_check.py", center, env=env)
    summary = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env=env)
    full = _run(sk, "scripts/awaken_health_dashboard.py", env=env)
    assert detector.returncode == 0 and detector.stdout.strip() == "NONE"
    assert summary.returncode == 0 and "蒸馏🔴0🟡0" in summary.stdout
    assert full.returncode == 0 and "蒸馏：🔴 0 / 🟡 0 / 🔵 0" in full.stdout


def test_09c_empty_center_is_not_healthy(tmp_path):
    sk = _copy_skill(tmp_path)
    center = tmp_path / "empty.md"
    center.write_text("# 空蒸馏中心\n", encoding="utf-8")
    env = {"HOME": str(tmp_path), "DISTILL_CENTER_PATH": str(center)}
    detector = _run(sk, "scripts/awaken_distill_due_check.py", center, env=env)
    summary = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env=env)
    assert detector.returncode == 0 and detector.stdout.strip() == "NONE"
    assert "NO_ROWS" in detector.stderr and str(center) in detector.stderr
    assert summary.returncode == 0 and "蒸馏不可用" in summary.stdout


def test_09d_invalid_calendar_date_is_visible(tmp_path):
    sk = _copy_skill(tmp_path)
    center = _center(tmp_path)
    text = center.read_text(encoding="utf-8")
    date = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    assert date in text
    center.write_text(text.replace(date, "2026-13-40"), encoding="utf-8")
    env = {"HOME": str(tmp_path), "DISTILL_CENTER_PATH": str(center)}
    detector = _run(sk, "scripts/awaken_distill_due_check.py", center, env=env)
    summary = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env=env)
    assert detector.returncode == 1 and "📊 系统日志蒸馏" in detector.stderr
    assert str(center) in detector.stderr and "2026-13-40" in detector.stderr
    assert summary.returncode == 0 and "蒸馏不可用" in summary.stdout


def test_09e_new_type_and_generated_todo_are_distinct(tmp_path):
    sk = _copy_skill(tmp_path)
    center = _center(tmp_path)
    future = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    old = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    with center.open("a", encoding="utf-8") as f:
        f.write(f"\n## 补记\n| 2026-01-02 | 📊 系统日志蒸馏 | 完成 | 新行 | {future} |\n")
        f.write(f"| 2026-01-02 | 自定义蒸馏 | 完成 | 新类型 | {old} |\n")
        f.write(f"<!-- DISTILLATION-TODO:START -->\n| 2026-01-03 | 📊 系统日志蒸馏 | 待办 | 自生成 | {old} |\n<!-- DISTILLATION-TODO:END -->\n")
    env = {"HOME": str(tmp_path), "DISTILL_CENTER_PATH": str(center)}
    detector = _run(sk, "scripts/awaken_distill_due_check.py", center, env=env)
    summary = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env=env)
    assert detector.returncode == 0 and "DUE|🔴严重逾期|自定义蒸馏" in detector.stdout
    assert "DUE|🔴严重逾期|📊 系统日志蒸馏" not in detector.stdout
    assert summary.returncode == 0 and "蒸馏🔴1🟡0" in summary.stdout


def test_10_dryrun_never_writes(tmp_path):
    """非降序表 + --dry-run：md5 必须一致（表序自愈曾绕过 dry-run 写盘）。"""
    sk = _copy_skill(tmp_path)
    snap = tmp_path / "snap_dry.md"
    snap.write_text(_snapshot([
        "| 10-21 | 手动 | x | 旧行 |",
        "| 10-22 | 手动 | x | 新行 |",
    ]), encoding="utf-8")
    before = _md5(snap)
    h = tmp_path / "h"
    h.mkdir()
    r = _run(sk, "scripts/update_snapshot_from_diary.py", "--dry-run",
             "--snapshot", snap, "--no-archive", env={"HOME": str(h)})
    assert r.returncode in (0, 2), r.stdout + r.stderr
    assert _md5(snap) == before, f"P1-3 回归：--dry-run 写了盘\n{r.stdout}"


def test_11_archive_guard_path_is_reachable(tmp_path):
    """--no-normalize 下非降序表必须触发归档守卫 exit 1（原判据被自愈永久短路）。"""
    sk = _copy_skill(tmp_path)
    snap = tmp_path / "snap_guard.md"
    snap.write_text(_snapshot([
        "| 10-21 | 手动 | x | 旧行 |",
        "| 10-22 | 手动 | x | 新行 |",
    ]), encoding="utf-8")
    h = tmp_path / "h2"
    h.mkdir()
    r = _run(sk, "scripts/update_snapshot_from_diary.py", "--snapshot", snap,
             "--no-backfill", "--no-normalize", "--archive-window", "1",
             env={"HOME": str(h)})
    assert r.returncode == 1, f"P1-4 回归：守卫路径不可达 exit={r.returncode}\n{r.stdout}"
    assert "非降序" in r.stdout


def test_11b_archive_inserts_inside_section(tmp_path):
    """存档「变更摘要归档」段后另有二级段（实盘：2026-11-17、12-02 两端在存档末尾追加「## 归档 · …」）：
    超窗行须落在本段最后一张表行之后、后续段字节不变、exit 0。
    v8.5.6 前：行追加到文件末尾 ⇒ 要求本段是末段 ⇒ 整轮 exit 1「出现新段落·请人工处理」，
    巡检每 6 小时重复告警同一句（实盘近 14 天 65 次）。"""
    sk = _copy_skill(tmp_path)
    snap = tmp_path / "snap_sec.md"
    snap.write_text(_snapshot(["| 2099-01-02 | 手动 | x | 窗内行 |", "| 2001-01-02 | 手动 | x | 超窗行 |"]),
                    encoding="utf-8")
    h = tmp_path / "h_sec"
    arch = h / "[记忆共享中心]" / "情境层" / "快照历史存档.md"
    arch.parent.mkdir(parents=True)
    head = ("# 情境层 · 快照历史存档\n\n## 一、历史流水\n\n- 旧流水\n\n"
            "## 二、变更摘要归档（共 2 行·自动更新至 2026-11-17）\n\n"
            "| 日期 | 工具 | 文件 | 说明 |\n|------|------|------|------|\n"
            "| 11-01 | 手动 | x | 存档行1 |\n| 11-02 | 手动 | x | 存档行2 |\n")
    tail = "\n## 归档 · 2026-11-17（某端·快照瘦身）\n\n### 最近变更摘要 原行（1 行）\n\n- 原条甲\n- 原条乙\n"
    arch.write_text(head + tail, encoding="utf-8")
    r = _run(sk, "scripts/update_snapshot_from_diary.py", "--snapshot", snap,
             "--no-backfill", "--archive-window", "14", env={"HOME": str(h)})
    assert r.returncode == 0, f"段后另有二级段时归档被挡：exit={r.returncode}\n{r.stdout}{r.stderr}"
    assert "出现新段落" not in r.stdout and "请人工处理" not in r.stdout, r.stdout
    assert "已归档 1 行" in r.stdout, r.stdout
    t = arch.read_text(encoding="utf-8")
    assert t.startswith(head.split("## 二、")[0]), "段前内容须字节不变"
    assert t.endswith(tail), "段后内容须字节不变且仍在原位"
    i_old = t.index("| 11-02 | 手动 | x | 存档行2 |")
    i_new = t.index("| 2001-01-02 | 手动 | x | 超窗行 |")
    i_tail = t.index("## 归档 · 2026-11-17")
    assert i_old < i_new < i_tail, f"行未落在本段内：{i_old} {i_new} {i_tail}"
    assert "（共 3 行·自动更新至 %s）" % datetime.date.today().isoformat() in t, "段标题行数未按段内实数重写"
    s2 = snap.read_text(encoding="utf-8")
    assert "超窗行" not in s2 and "窗内行" in s2, "快照侧超窗行未移出／窗内行被误删"


def test_11c_archive_section_missing_still_red(tmp_path):
    """存档里没有「## 二、变更摘要归档」段：仍须 exit 1 并点名。
    v8.5.7 只放开「段后有别的段」，⛔不放开「段不存在」（防行落错文件/错段）。"""
    sk = _copy_skill(tmp_path)
    snap = tmp_path / "snap_nosec.md"
    snap.write_text(_snapshot(["| 2001-01-02 | 手动 | x | 超窗行 |"]), encoding="utf-8")
    h = tmp_path / "h_nosec"
    arch = h / "[记忆共享中心]" / "情境层" / "快照历史存档.md"
    arch.parent.mkdir(parents=True)
    arch.write_text("# 存档\n\n## 一、历史流水\n\n- 旧流水\n", encoding="utf-8")
    r = _run(sk, "scripts/update_snapshot_from_diary.py", "--snapshot", snap,
             "--no-backfill", "--archive-window", "14", env={"HOME": str(h)})
    assert r.returncode == 1, f"段不存在时须 exit 1，实得 {r.returncode}\n{r.stdout}"
    assert "未见「## 二、变更摘要归档」段" in r.stdout, r.stdout
    assert "超窗行" in snap.read_text(encoding="utf-8"), "归档被挡时快照侧行不得先删（先存档后删表）"


# ---------- P2 文档面 ----------

def test_12_eval_ids_monotonic():
    t = (ROOT / "references/eval-set.md").read_text(encoding="utf-8")
    ids = [int(m.group(1)) for m in re.finditer(r"^\|\s*(\d+)\s*\|", t, re.M)]
    assert ids == sorted(ids), f"eval-set 编号乱序（P2-2 回归）：{ids}"
    assert len(ids) == len(set(ids)), "eval-set 编号重复"


def test_13_tests_version_follows_skill():
    s = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    v = re.search(r'^version:\s*"([\d.]+)"', s, re.M).group(1)
    for f in ("tests/trigger-positive.md", "tests/trigger-negative.md"):
        t = (ROOT / f).read_text(encoding="utf-8")
        assert f"v{v}" in t, f"{f} 版本未跟随 SKILL v{v}（P2-4 回归）"


def test_14_presentation_sentinels():
    """嵌套哨兵（eval#40）+ 围栏声明（eval#41）。"""
    for f in ("SKILL.md", "references/dual-mode.md", "references/patrol.md"):
        t = (ROOT / f).read_text(encoding="utf-8")
        assert "│  ├" not in t, f"{f} 出现嵌套续行符号"
    dm = (ROOT / "references/dual-mode.md").read_text(encoding="utf-8")
    pt = (ROOT / "references/patrol.md").read_text(encoding="utf-8")
    assert "代码围栏" in dm and "整体包代码围栏" in pt


def test_16_reading_protocol_keeps_complete_input_guards():
    text = (ROOT / "references/dual-mode.md").read_text(encoding="utf-8")
    protocol = text.split("## 读取与复用协议\n", 1)[1].split("## 轻量模式", 1)[0]
    for phrase in ("同一真实用户任务", "当前上下文", "SHA-256", "缺少凭据", "读取失败", "截断",
                   "自动注入和摘要不是完整 Read 凭据", "mtime 不代替指纹", "NO_ROWS", "退出码、stdout 和 stderr",
                   "需要当前状态", "跨午夜", "版本门禁", "任一无法确认就重新运行", "不新增持久缓存或校验脚本"):
        assert phrase in protocol, phrase
    assert "读取与复用协议" in (ROOT / "SKILL.md").read_text(encoding="utf-8")
    for name in ("self-healing.md", "patrol.md"):
        assert "读取与复用协议" in (ROOT / "references" / name).read_text(encoding="utf-8")


def test_17_report_reuses_results_without_losing_fields():
    text = (ROOT / "references/dual-mode.md").read_text(encoding="utf-8")
    assert "### 共享报告模板（轻量/全量）" in text
    for phrase in ("CORE.md", "动态状态快照.md", "SHADOW.md", "TTL注册表.md", "健康探针", "认知象限健康",
                   "蒸馏待办", "巡检详情", "记忆健康仪表盘", "Skill版本快照", "成长箱检查"):
        assert phrase in text, phrase
    assert "复用3a.5批量轮已取得的检测结果" in text
    assert "不重读轻量执行步骤" in text
    assert "不能从检测器 `NONE` 推断无登记" in (ROOT / "references/patrol.md").read_text(encoding="utf-8")


def _light_budget_limits():
    text = (ROOT / "references/dual-mode.md").read_text(encoding="utf-8")
    section = text.split("### 步骤0-轻量：预算声明\n", 1)[1].split("### 步骤1-轻量", 1)[0]
    total = re.search(r"首次加载总上限：(\d+)轮", section)
    collection = re.search(r"采集段上限：(\d+)轮", section)
    assert total and collection, "首次加载与采集段必须分别声明上限"
    return int(total.group(1)), int(collection.group(1))


def _light_budget_receipt_matches(loops, collection_loops, reported_total, reported_collection):
    total_limit, collection_limit = _light_budget_limits()
    total_ids, collection_ids = set(loops), set(collection_loops)
    return (bool(total_ids) and bool(collection_ids) and collection_ids <= total_ids
            and reported_total == len(total_ids) <= total_limit
            and reported_collection == len(collection_ids) <= collection_limit)


def test_18_light_budget_counts_required_loading():
    assert _light_budget_limits() == (5, 3)
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    text = (ROOT / "references/dual-mode.md").read_text(encoding="utf-8")
    section = text.split("### 步骤0-轻量：预算声明\n", 1)[1].split("### 步骤1-轻量", 1)[0]
    assert "轻量首次加载总往返≤5轮（含Skill和必需规程加载）" in skill
    assert "采集段≤3轮" in skill
    phases = re.findall(r"^\| (Skill加载|规程加载|采集①|采集②|采集③) \| (\d+) \|", section, re.M)
    assert phases == [("Skill加载", "1"), ("规程加载", "2"), ("采集①", "3"), ("采集②", "4"), ("采集③", "5")]
    for phrase in ("Skill和必需规程加载不得剔除", "完整有效加载", "重试", "不重置计数",
                   "下一轮将超限时先中止", "旧三轮总预算未通过", "不重写旧验收", "不是性能提升"):
        assert phrase in section, phrase
    assert "轻量 ≤3 轮工具往返" not in skill
    assert '目标≤3轮工具往返' not in (ROOT / "references/patrol.md").read_text(encoding="utf-8")


def test_19_light_budget_accepts_five_total_and_three_collection():
    loops = ["skill", "docs", "before", "Read", "after"]
    collection = loops[2:]
    assert _light_budget_receipt_matches(loops, collection, 5, 3)
    assert _light_budget_receipt_matches(loops + ["Read"], collection, 5, 3)
    assert _light_budget_receipt_matches(collection, collection, 3, 3)


def test_20_light_budget_rejects_omitted_loading_and_overruns():
    loops = ["skill", "docs", "before", "Read", "after"]
    collection = loops[2:]
    assert not _light_budget_receipt_matches(loops, collection, 3, 3)
    assert not _light_budget_receipt_matches(loops + ["retry"], collection, 6, 3)
    assert not _light_budget_receipt_matches(loops, collection + ["docs"], 5, 4)
    assert not _light_budget_receipt_matches(loops, collection + ["missing"], 5, 4)


# ---------- v8.5.11 热区体积预算闸（B3r 根治案：基线写在文档里，第一次有人量它）----------

def _home_with_snapshot(tmp_path, name, size_hint):
    """造一个假 HOME，快照体积可控（重复填充 `## 块` 直到越过 size_hint 字节）。"""
    home = tmp_path / name
    snap = home / "[记忆共享中心]" / "情境层" / "动态状态快照.md"
    snap.parent.mkdir(parents=True)
    body = _snapshot(["| 12-20 | 手动 | x | 窗内行 |"])
    pad = 0
    while len(body.encode("utf-8")) < size_hint:
        pad += 1
        body += f"\n## 填充块{pad:03d}\n\n{'内容' * 60}\n"
    snap.write_text(body, encoding="utf-8")
    return home, snap


def _patch_hotzone_limit(skill: Path, text: str):
    doc = skill / "references" / "dual-mode.md"
    t = doc.read_text(encoding="utf-8")
    doc.write_text(re.sub(r"热区 ≤\d+(?:\.\d+)?[KkMm][Bb]", text, t, count=1), encoding="utf-8")


def test_21_hotzone_baseline_is_parsed_not_hardcoded(tmp_path):
    """核心防误：基线真源 = dual-mode.md 的「热区 ≤NKB」行。
    改副本里的文档 → 读数必须跟着改；证明脚本没写死 25600（写死=文档改基线后尺子仍量旧线=守卫假活）。"""
    sk = _copy_skill(tmp_path)
    home, _ = _home_with_snapshot(tmp_path, "h_sz", 3000)
    env = {"HOME": str(home)}
    for label, needle in (("热区 ≤1KB", "基线1024B🔴"), ("热区 ≤40KB", "基线40960B🟢")):
        _patch_hotzone_limit(sk, label)
        r = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        assert needle in r.stdout, f"基线未跟随文档（{label}）→ {r.stdout!r}"


def test_22_hotzone_over_budget_shows_attribution(tmp_path):
    """超线态：🔴 + 实测字节 + 超限量 + 最大块归因（只报总数=人不知道该砍哪）。"""
    sk = _copy_skill(tmp_path)
    _patch_hotzone_limit(sk, "热区 ≤2KB")
    home, snap = _home_with_snapshot(tmp_path, "h_over", 3000)
    full = _run(sk, "scripts/awaken_health_dashboard.py", env={"HOME": str(home)})
    assert full.returncode == 0, full.stdout + full.stderr
    actual = len(snap.read_bytes())
    assert f"热区体积 {actual}B 基线 2048B（超 {actual - 2048}B） 🔴" in full.stdout, full.stdout
    assert "填充块001" in full.stdout, f"未做块级归因：{full.stdout}"
    s = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env={"HOME": str(home)})
    assert f"快照体积{actual}B·基线2048B🔴" in s.stdout, s.stdout


def test_23_hotzone_near_budget_is_not_green(tmp_path):
    """负例（假绿防线）：达到基线 90% 但未超 → 🟡，⛔不判🟢放行。"""
    sk = _copy_skill(tmp_path)
    _patch_hotzone_limit(sk, "热区 ≤4KB")
    home, snap = _home_with_snapshot(tmp_path, "h_near", 3800)
    actual = len(snap.read_bytes())
    assert 0.9 * 4096 <= actual < 4096, f"夹具未落在黄色带：{actual}/4096"
    r = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env={"HOME": str(home)})
    seg = re.search(r"快照体积[^·]*·基线\d+B.", r.stdout)
    assert seg and f"{actual}B" in seg.group(0) and "🟡" in seg.group(0), \
        f"近基线未显黄色（假绿风险）：{r.stdout!r}"


def test_24_hotzone_unparsable_or_missing_never_fakes_green(tmp_path):
    """两种失效态须显形且 exit 0（报告型守卫·#S1019）：
    文档无基线行 → 「基线未解析⚪」；快照读不到 → 「快照体积不可读」。⛔拿 0/默认值冒充达标。"""
    sk = _copy_skill(tmp_path)
    doc = sk / "references" / "dual-mode.md"
    doc.write_text(re.sub(r"热区 ≤\d+(?:\.\d+)?[KkMm][Bb]", "热区体积另议",
                          doc.read_text(encoding="utf-8")), encoding="utf-8")
    home, _ = _home_with_snapshot(tmp_path, "h_nolimit", 3000)
    r = _run(sk, "scripts/awaken_health_dashboard.py", "--summary", env={"HOME": str(home)})
    assert r.returncode == 0 and "基线未解析⚪" in r.stdout, r.stdout

    (tmp_path / "h_nosnap" / "[记忆共享中心]" / "情境层").mkdir(parents=True)
    r2 = _run(sk, "scripts/awaken_health_dashboard.py", "--summary",
              env={"HOME": str(tmp_path / "h_nosnap")})
    assert r2.returncode == 0 and "快照体积不可读" in r2.stdout, r2.stdout


def test_25_change_summary_window_single_source(tmp_path):
    """v8.5.11：变更摘要窗口 14→7，回填/归档仍同值同源（拆开=每轮补了又迁的 churn）。
    负例：手工传 backfill>archive 必须显形警告；默认组合不得出现该警告（防警告噪音）。"""
    sk = _copy_skill(tmp_path)
    h = tmp_path / "h_win"
    h.mkdir()
    help_ = _run(sk, "scripts/update_snapshot_from_diary.py", "--help")
    assert "默认7" in help_.stdout, "DEFAULT_WINDOW 不再是 7，或帮助文本未跟随常量"
    assert help_.stdout.count("默认7") >= 2, "回填/归档某一侧默认值未与 DEFAULT_WINDOW 同源"

    snap = tmp_path / "win.md"
    snap.write_text(_snapshot(["| 12-18 | 手动 | x | a |", "| 12-19 | 手动 | x | b |"]),
                    encoding="utf-8")
    bad = _run(sk, "scripts/update_snapshot_from_diary.py", "--dry-run", "--snapshot", snap,
               "--backfill-window", "14", "--archive-window", "7", env={"HOME": str(h)})
    assert bad.returncode in (0, 2), bad.stdout + bad.stderr
    assert "回填窗口 14天 > 归档窗口 7天" in bad.stdout and "churn" in bad.stdout, bad.stdout
    ok = _run(sk, "scripts/update_snapshot_from_diary.py", "--dry-run", "--snapshot", snap,
              env={"HOME": str(h)})
    assert "churn" not in ok.stdout, f"默认组合误报 churn：{ok.stdout}"


def test_15_distill_core_suite_still_green():
    """原有 5 例不得被本次改动破坏（回归门）。"""
    r = _run(ROOT, "scripts/test_distill_core.py")
    # test_distill_core.py 自带 unittest/pytest 两种入口，直接执行时以 exit code 判定
    assert r.returncode == 0, r.stdout + r.stderr

if __name__ == "__main__":
    # 直跑垫片（2026-11-03 合并轮·C 案）：保证无 pytest 环境可跑——只兜 tmp_path 一个 fixture，
    # 有 pytest 的机器仍应以 `python3 -m pytest -q` 为主入口（fixture 语义更完整）。
    import inspect
    import tempfile
    import traceback
    _failed = []
    for _name, _fn in sorted(globals().items()):
        if not (_name.startswith("test_") and callable(_fn) and getattr(_fn, "__module__", "") == __name__):
            continue
        _kwargs, _td = {}, None
        if "tmp_path" in inspect.signature(_fn).parameters:
            _td = tempfile.TemporaryDirectory(prefix=_name + "_")
            _kwargs["tmp_path"] = Path(_td.name)
        try:
            _fn(**_kwargs)
            print("PASS", _name)
        except Exception:
            _failed.append(_name)
            print("FAIL", _name)
            traceback.print_exc()
        finally:
            if _td:
                _td.cleanup()
    print(f"直跑判定：{'✅ 全过' if not _failed else '❌ ' + ', '.join(_failed)}（共 {len([1 for n, f in globals().items() if n.startswith('test_') and callable(f) and getattr(f, '__module__', '') == __name__])} 例）")
    sys.exit(1 if _failed else 0)
