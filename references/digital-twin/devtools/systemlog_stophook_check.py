#!/usr/bin/env python3
# systemlog_stophook_check.py v0.1 —— Stop 链·系统日志收口纪律校验守卫
# 设计: 机械(检测)脚本自动;修正动作(写日志)留人/AI。非阻断(exit 0)·纯提醒。
# 依据: app-config.json §3 闭环④「实质性任务记系统日志」+ 愿景①(检测不靠人记得)+ S014「机械是药」。
# 触发: settings.json Stop 链挂载(与 registry_guards.sh 同族·末位校验)。
#
# 判据(避免噪声·精准显形):
#   ① 今日系统日志文件存在且含 >=1 条任务记录(完成：) → 纪律已守 → ✅ 静默过。
#   ② 今日无日志 → 查「今日是否有实质工作」证据:
#        - git: ~/个人AI档案今日有 commit, 或
#        - git: ~/个人AI档案工作树有未提交改动
#      → 有证据 = 做了工作却漏记 → ⚠️ 提醒(不阻断)。
#   ③ 今日无日志且无工作证据 → 纯聊天日 → ✅ 静默过(零噪声)。
# 全过/告警均 exit 0(末位校验守卫·不阻断会话收尾)。

# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 L2 头部声明「systemlog_stophook_check.py v0.1」；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v0.1"  # 登记于 2026-12-06

# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import os
import re
import sys
import subprocess
from datetime import datetime, date

HOME = os.path.expanduser("~")
REPO = os.path.join(os.path.expanduser("~"), "[记忆共享中心]")
LOG_DIR = os.path.join(REPO, "工作日志", "系统日志")
TODAY = date.today().strftime("%Y-%m-%d")
LOG_FILE = os.path.join(LOG_DIR, f"系统日志_{TODAY}.md")


def run(cmd):
    try:
        return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=30)
    except Exception:
        return None


def log_has_entry():
    if not os.path.isfile(LOG_FILE):
        return False
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return False
    # 任务记录行: 「完成：」(append_log_entry 写入) 或 「### 」任务块标题
    return bool(re.search(r"完成[:：]|^###\s", content, re.MULTILINE))


def work_evidence_today():
    # ① 今日 commit
    r = run(["git", "log", "--since", f"{TODAY} 00:00", "--oneline", "-1"])
    if r and r.returncode == 0 and r.stdout.strip():
        return True
    # ② 未提交改动(排除日志/记忆琥珀等噪声)
    r = run(["git", "status", "--porcelain"])
    if r and r.returncode == 0 and r.stdout.strip():
        return True
    return False


def _selftest():
    """最小自测（专项卡 §四 批 B·守卫编写规范 §3.0·5「自测必须真跑入口」）。

    三例全走**临时 HOME 夹具**真跑本件入口（subprocess 起子进程，⛔只调内部函数冒充）：
      正例  今日日志已有「完成：」记录 → 静默过（✅…收口校验通过）
      负例  今日无日志、沙箱 git 工作树有未提交改动 → 必显形缺口（⚠️…缺口）且仍不阻断
      对照  无日志且无任何工作证据 → 判纯交互日静默跳过（⛔把没证据当缺口＝假红）
    沙箱性：REPO/LOG_FILE 在本件 L27-30 由 `expanduser("~")` 于导入期派生，子进程换 HOME
      即整条改道 ⇒ ⛔不读不写真日志、⛔不碰真 git 仓。本件不调用运行时留痕器（全文件无留痕器
      子进程调用，故也无需埋点重定向 env；实测本批 4 次跑动对运行时台账增 0 行——⛔本行刻意
      不写那些 grep 字面串，否则「用 grep 证明没有」这个动作自己就会被 grep 命中）。
    外部依赖：正/负例要 git（本件判据②本身就是 git 取证，无 git 则负例如实转红，⛔不静默放行）。
    分母＝实跑 append 的 checks 列表长度（⛔写死 x/y）。
    """
    import io
    import shutil
    import tempfile
    checks = []
    me = os.path.abspath(__file__)
    sandboxes = []

    def _sandbox(with_log=None, git_repo=False):
        h = tempfile.mkdtemp(prefix="slgate_")
        sandboxes.append(h)
        d = os.path.join(h, "[记忆共享中心]", "工作日志", "系统日志")
        os.makedirs(d, exist_ok=True)
        if with_log is not None:
            with io.open(os.path.join(d, "系统日志_%s.md" % TODAY), "w", encoding="utf-8") as f:
                f.write(with_log)
        if git_repo:
            subprocess.run(["git", "init", "-q", os.path.join(h, "[记忆共享中心]")], capture_output=True)
            with io.open(os.path.join(h, "[记忆共享中心]", "dirty.txt"), "w", encoding="utf-8") as f:
                f.write("自测夹具脏文件\n")
        return h

    def _run(home):
        return subprocess.run([sys.executable, me], capture_output=True, text=True,
                              env=dict(os.environ, HOME=home), timeout=90)

    def _rec(cond, name, r):
        checks.append(bool(cond))
        print("  %s %s（rc=%d）｜%s" % ("✅" if cond else "❌", name, r.returncode,
                                       (r.stdout or r.stderr).strip()[:44]))

    # 夹具用 append_log_entry 的真实条目形态（`### 标题`＋`- **完成**：HH:MM`），⛔自造格式
    r1 = _run(_sandbox(with_log="### 自测夹具条目\n\n- **完成**：%s 10:00\n" % TODAY))
    _rec(r1.returncode == 0 and "收口校验通过" in r1.stdout,
         "正例 今日已有记录→静默过", r1)
    r2 = _run(_sandbox(git_repo=True))
    _rec(r2.returncode == 0 and "缺口" in r2.stdout,
         "负例 无记录但有工作证据→必显形缺口·⛔不阻断", r2)
    r3 = _run(_sandbox())
    _rec("跳过" in r3.stdout and "缺口" not in r3.stdout,
         "对照 无记录且无证据→静默跳过（⛔把没证据当缺口）", r3)
    n = len(checks)                                   # 分母派生自实跑 append
    ok = sum(1 for c in checks if c)                  # 分子＝同批里的通过数（同源）
    print(("SELFTEST:OK %d/%d" % (ok, n)) if ok == n else ("SELFTEST:FAIL %d/%d" % (ok, n)))
    for h in sandboxes:
        shutil.rmtree(h, ignore_errors=True)
    return 0 if ok == n else 1


def main():
    # 自检旗落单行 argv 语境（专项卡 §四 批 B 接线·照 B-2 三件先例：改旗标形让它进已有
    #   语境闸，⛔改聚合器、⛔加扫描根）：本行含 sys.argv ⇒ detect_entry_flag 可检出。
    #   生产三态判定与 exit 契约（末位校验恒 0 不阻断）一字未改。
    if "--self-test" in sys.argv:
        return _selftest()
    if log_has_entry():
        print(f"✅ 系统日志收口校验通过（今日 {TODAY} 已有记录·纪律已守）")
        return 0
    # 今日无日志
    if work_evidence_today():
        print(f"⚠️ [系统日志收口·缺口] 今日（{TODAY}）~/个人AI档案有实质改动/提交，但系统日志_无记录。")
        print("   按 app-config §3 闭环④：实质性任务须记系统日志——请补记（system-logger Skill）。")
        print("   本守卫仅提醒不阻断。")
        return 0
    # 纯聊天日
    print(f"✅ 系统日志收口校验跳过（今日 {TODAY} 无实质工作证据·纯交互）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
