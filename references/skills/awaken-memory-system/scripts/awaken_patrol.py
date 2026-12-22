#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# REG: skip Skill运行执行体（awaken-memory-system 管辖·patrol.md §3 规格件），非守卫/registry 资产，版本纪律走本 Skill CHANGELOG
"""awaken_patrol.py — 记忆健康自动巡检执行体（平台中立·mac/Win 共享同一份）

规格锚点：references/patrol.md §3 · 8.4.0 Win 对等件根治（任务卡 2026-10-21-唤醒巡检Win对等件根治）
先例判据：slice-watch「执行体同一份平台中性 python·单一真源⛔ps1/sh 逻辑副本」——
  awaken_patrol.sh 已降为薄壳转发本文件，两载体（launchd / Task Scheduler）都只调本 py。
职责（与 .sh 原逻辑逐段对应·四段留痕格式不变·dashboard 解析零改动兼容）：
  ①快照滞后检查 → update_snapshot_from_diary.py（exit 0/2/其他 语义原样保留·patrol.md §1）
  ②蒸馏待办三级检测 → awaken_distill_due_check.py（patrol.md §2）
  ③触达：mac=osascript 弹窗；Win/其他=pending 告警文件+日志留痕，会话内由唤醒轻量转述（§4）
  ④[完成] 收尾行
纪律：⛔不写他者文件（自有日志/pending 属职责内）·失败显形（假绿防线）·可观测·可收回（卸载体即停）
调用：载体负责环境清洗（launchd 模板 / install-task.ps1 均剥 PYTHONHOME/PYTHONPATH）；
     本脚本对自身 subprocess 同样清洗（双保险·与 .sh env -u 同口径）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import datetime
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
LOG_DIR = Path.home() / "buluotuo_bin" / "log"
LOG_FILE = LOG_DIR / "awaken_patrol.log"
PENDING_FILE = LOG_DIR / "awaken_patrol_alerts.pending"


def _clean_env():
    env = os.environ.copy()
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    return env


def _run(script, args=()):
    """跑同目录脚本 → CompletedProcess(stdout 捕获)；自身 env 清洗，stdout 不污染日志。"""
    return subprocess.run([sys.executable, str(SCRIPT_DIR / script), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=_clean_env())


class Patrol:
    def __init__(self, dry=False):
        self.dry = dry
        if not dry:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
        # 一轮一个时间戳（与 .sh 的 NOW 语义一致：四段留痕同轮同刻·dashboard 按日期窗口聚合）
        self.stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.alerts = []      # 触达层告警原文（不含 DUE| 技术前缀）
        self.snap_state = "skip"

    def log(self, text):
        if self.dry:
            print(f"{self.stamp} {text}")
            return
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{self.stamp} {text}\n")

    # ── ① 快照滞后检查（复用现成脚本·⛔不复制逻辑·SSOT 在 patrol.md §1）──
    def check_snapshot(self):
        snap = SCRIPT_DIR / "update_snapshot_from_diary.py"
        if not snap.is_file():
            self.snap_state = "missing"
            self.log(f"[快照] 脚本缺失: {snap}")
            self.alerts.append("【快照缺口】update_snapshot_from_diary.py 缺失")
            return
        try:
            snap_args = ("--dry-run",) if self.dry else ()
            r = _run("update_snapshot_from_diary.py", snap_args)
        except OSError as exc:
            self.snap_state = "fail"
            self.log(f"[快照] 更新失败（无法启动: {exc}）→ 数据可能滞后")
            self.alerts.append("【快照缺口】快照更新脚本无法启动，数据可能滞后")
            return
        rc = r.returncode
        if rc == 0:
            self.snap_state = "updated"
            self.log("[快照] 已更新（exit 0）")
        elif rc == 2:
            self.snap_state = "uptodate"
            self.log("[快照] 无需更新（exit 2）")
        else:
            self.snap_state = "fail"
            self.log(f"[快照] 更新失败（exit {rc}）→ 数据可能滞后")
            self.alerts.append(f"【快照缺口】快照更新失败(exit {rc})，数据可能滞后")
        # .sh 里快照脚本输出直接 >>LOG_FILE；py 版捕获后原样转写（stdout 空则跳过）
        if r.stdout.strip():
            for line in r.stdout.splitlines():
                self.log(f"[快照·输出] {line}")

    # ── ② 蒸馏待办三级阈值检测（patrol.md §2 逻辑脚本化）──
    def check_distill(self):
        args = ()
        center = os.environ.get("DISTILL_CENTER_PATH", "").strip()
        if center:
            args = (center,)
        try:
            r = _run("awaken_distill_due_check.py", args)
        except OSError:
            self.log("[蒸馏] 检测失败（脚本无法启动）")
            self.alerts.append("【巡检异常】蒸馏待办检测失败")
            return
        if r.returncode != 0:
            self.log("[蒸馏] 检测失败（脚本非零退出）")
            self.alerts.append("【巡检异常】蒸馏待办检测失败")
            return
        if "NO_ROWS" in (r.stderr or ""):  # v2.2.42根治:schema漂移时stderr显形,巡检禁静默
            self.log("[蒸馏] 中心解析出0条账行(NO_ROWS)·须人工查表头/列序")
            self.alerts.append("【巡检异常】蒸馏中心空账行(NO_ROWS)")
        out = r.stdout.strip()
        if out == "NONE":
            self.log("[蒸馏] 无待办（静默）")
            return
        for line in out.splitlines():
            if not line.strip():
                continue
            self.log(f"[蒸馏] {line}")
            # 触达阈值：仅 🟡/🔴 弹窗；🔵 即将到期仅入日志（无事不打扰·防打扰校准）
            if "🔴" in line or "🟡" in line:
                msg = line[4:] if line.startswith("DUE|") else line
                self.alerts.append(msg)

    # ── ③ 触达层：有逾期/缺口才出声·无事不打扰（Fogg 补 P·只提醒不写入）──
    # mac=osascript 弹窗（B-1 原设计）；Win/其他=pending 文件留痕，由唤醒轻量会话内转述
    # （S4U 非交互会话弹不出 toast 是 2026-10-21 任务卡设计决策 a·形态 b 待用户拍板可升级）
    # D-3：弹窗/留痕顶部带仪表盘单行摘要（脚本缺失/失败降级=不含摘要不阻塞）
    def _retire_pending(self):
        """巡检成功轮退场旧告警：pending 存在则归档（⛔不删·可追溯）。

        2026-10-23 根治（V2.2.9 Win 反馈 P1-3）：原实现只在有告警时写 pending、
        无告警轮直接 return ⇒ 一次失败留下的告警永久存在，下次「小美」仍按旧告警
        报假红，端用户无法判断是历史还是当前。成功轮归档 + 归档名带时间戳=新鲜度可判。
        """
        if self.dry or not PENDING_FILE.exists():
            return
        try:
            arc_dir = LOG_DIR / "archive"
            arc_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            PENDING_FILE.replace(arc_dir / ("awaken_patrol_alerts_%s.pending" % ts))
            self.log("[触达] 旧告警已归档（archive/awaken_patrol_alerts_%s.pending）" % ts)
        except OSError as exc:
            self.log("[触达] 旧告警归档失败: %s" % exc)

    def touch(self):
        if self.dry:
            joined = "、".join(self.alerts) if self.alerts else "无告警"
            print(f"[dry-run] 触达层跳过（不弹窗/不写 pending）：{joined}")
            return
        if not self.alerts:
            self.log("[触达] 无事不打扰（静默）")
            self._retire_pending()
            return
        joined = " ".join(self.alerts)
        dash = ""
        dash_script = SCRIPT_DIR / "awaken_health_dashboard.py"
        if dash_script.is_file():
            try:
                r = _run("awaken_health_dashboard.py", ("--summary",))
                if r.returncode == 0 and r.stdout.strip():
                    dash = r.stdout.strip()
            except OSError:
                pass
        body = "\n\n".join(x for x in (dash, "\n".join(self.alerts)) if x)
        msg = f"{body}\n\n输入『小美』看详情"
        if sys.platform == "darwin":
            esc = msg.replace("\\", "\\\\").replace('"', '\\"')
            script = f'display notification "{esc}" with title "布洛陀·记忆巡检"'
            try:
                r = subprocess.run(["osascript", "-e", script],
                                   capture_output=True, text=True, env=_clean_env())
                if r.returncode == 0:
                    self.log(f"[触达] 已弹通知（{joined}）·含小美入口")
                else:
                    self.log(f"[触达] 弹窗失败（{joined}）·osascript exit {r.returncode}")
            except OSError as exc:
                self.log(f"[触达] 弹窗失败（{joined}）·osascript 不可启动: {exc}")
        else:
            try:
                _ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                PENDING_FILE.write_text("生成时间: %s\n\n%s\n" % (_ts, msg), encoding="utf-8", newline="\n")
                self.log(f"[触达] 告警已记录（{joined}）·pending·待会话内转述")
            except OSError as exc:
                # 失败显形：连留痕都写不进=巡检异常级告警，进日志显眼
                self.log(f"[触达] 告警落盘失败（{joined}）·pending 写入异常: {exc}")

    def finish(self):
        self.log(f"[完成] 巡检结束（快照={self.snap_state}）")
        # stdout 收口标记（2026-10-28·launchd 痕迹双轨）：自有日志人类可读，stdout 给
        # 机器判据（verify 4.8 非零体积/完成标记腿）——旧版 stdout 恒空=装成也假红。
        print(f"[完成] 巡检结束（快照={self.snap_state}）", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="awaken_patrol.py",
        description="记忆健康自动巡检执行体（规格真源 references/patrol.md §3）",
    )
    ap.add_argument("--dry-run", action="store_true",
                    help="只检查不落盘：快照走 --dry-run、不写巡检日志、不弹窗、不动 pending")
    ap.add_argument("--version", action="version", version="awaken_patrol 1.1.0")
    args = ap.parse_args(argv)
    p = Patrol(dry=args.dry_run)
    p.check_snapshot()
    p.check_distill()
    p.touch()
    p.finish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
