#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
card_id_guard.py — AI学习库立场卡编号守卫（防撞号物理闸）
=========================================================
根因（2026-08-21 S810 撞号事故）：立场卡编号分配靠"分配者记得查当前最大号"，
属承诺衰减（C-005）——多端/多会话各自取号，索引滞后即撞号。
本脚本把"查号+防撞"从约定式防护改为机械化自锁（S307 模式）：

子命令：
  check   全库扫 立场卡#S*.md 文件名编号 → 重复列表；exit 0=无重复 / 1=有重复
  next    输出下一可用编号（max+1；洞号不复用——复用会让历史引用歧义复活）
  hook    Stop 钩子模式：跑 check，状态与上次相同→静默放行；
          首次发现新重复→stdout 告警（注入下轮对话）；任何异常→exit 0 放行

设计原则（仿 route_unknown_unknown / audit_search_kb 先例）：
  - 失败默认放行，绝不拦截对话（hook 模式永远 exit 0）
  - 状态文件去重告警：同一重复集不每轮刷屏（state: ~/.{宿主}/state/·宿主由 CARD_GUARD_HOST env 指定）
  - 只检测不修改：发现撞号后由人/AI按最小变更面原则归正（本次事故判据留档
    于 数字分身蒸馏·T0立项规划书.md 变更史 v1.1.1）

用法：
  python3 card_id_guard.py check        # 手动体检
  python3 card_id_guard.py next         # 入库取号（登记新立场卡前必跑）
  CARD_GUARD_HOST=workbuddy python3 card_id_guard.py hook
                                        # settings.json hooks.Stop 挂装入口（env 隔离状态文件）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=本件仅有 v0.2／v2.0 式沿革批注，无「件名＋版本」式声明，为⛔误采他物版本以 v0.0 起登；
#   本件此前无任何版本声明（实测头部/docstring 均无 v 号），⛔凭空编历史 ⇒ v0.0 为**登记起点**、不代表历史版本。
__version__ = "v0.0"  # 登记于 2026-12-06


import json
import re
import sys
from collections import Counter
from pathlib import Path

KB_DIR = Path.home() / "[记忆共享中心]" / "知识库" / "AI学习库"  # 2026-10-24 修双 Path.home() 叠加（扫到不存在的 ~/~/… 致实盘 1084 张读成 0 张→next 恒返 S001·取号撞号风险静默化）
# 状态文件按宿主端隔离（跨工具中立·v0.2）：各端各写自己的状态文件，互不干扰去重逻辑。
# 宿主由环境变量 CARD_GUARD_HOST 指定（缺省 qoder-cn 兼容原挂载）；hooks 命令里传 env。
import os as _os
import subprocess as _sp_guard  # v2.0 2026-09-03 童灵·guard_invocations埋点
_HOST = _os.environ.get("CARD_GUARD_HOST", "qoder-cn")
STATE_FILE = Path.home() / f".{_HOST}" / "state" / "card_id_guard_state.json"
CARD_RE = re.compile(r"立场卡#S(\d+)")


# B埋点(v2.0·2026-09-03·童灵·补exit码埋点): 包装入口点在退出时写日志(含exit码)
def _guard_log_exit(rc):
    try:
        _sp_guard.Popen(["python3", _os.path.expanduser("[记忆共享中心]/脚本中心/guard_invocation_logger.py"),
                          "--guard", "card_id_guard",
                          "--source", _os.environ.get("GUARD_TRIGGER_SOURCE", "hook_auto"),
                          "--exit", str(rc),
                          "--detail", "self-instrumented"],
                         stdout=_sp_guard.DEVNULL, stderr=_sp_guard.DEVNULL)
    except Exception:
        pass


def scan_ids():
    """扫描全库立场卡文件名编号 → Counter"""
    ids = Counter()
    if not KB_DIR.exists():
        return ids
    for p in KB_DIR.glob("立场卡#S*.md"):
        m = CARD_RE.search(p.name)
        if m:
            ids[int(m.group(1))] += 1
    return ids


def find_dups(ids: Counter):
    return sorted(sid for sid, n in ids.items() if n > 1)


def cmd_check():
    ids = scan_ids()
    dups = find_dups(ids)
    if dups:
        print(f"[card_id_guard] 撞号 {len(dups)} 组: {['S' + str(d) for d in dups]}")
        return 1
    print(f"[card_id_guard] OK: {len(ids)} 张立场卡，编号无重复")
    return 0


def cmd_next():
    ids = scan_ids()
    dups = find_dups(ids)
    if dups:
        print(f"[card_id_guard] ⛔ 存在撞号 {['S' + str(d) for d in dups]}，先归正再取号")
        return 1
    nxt = max(ids) + 1 if ids else 1
    print(f"S{nxt:03d}")
    return 0


def cmd_hook():
    """Stop 钩子：重复集变化才告警，任何异常静默放行"""
    try:
        dups = find_dups(scan_ids())
        prev = []
        if STATE_FILE.exists():
            try:
                prev = json.loads(STATE_FILE.read_text(encoding="utf-8")).get("dups", [])
            except Exception:
                prev = []
        if dups != prev:
            STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
            STATE_FILE.write_text(
                json.dumps({"dups": dups}, ensure_ascii=False), encoding="utf-8"
            )
            if dups:  # 新重复出现→告警；重复被修复（dups=[]）→静默
                print(
                    "[编号守卫] ⚠️ AI学习库立场卡撞号："
                    + " ".join(f"S{d}" for d in dups)
                    + "。跑 `python3 [记忆共享中心]/脚本中心/card_id_guard.py check` 定位，"
                    "按最小变更面原则归正（先例：规划书 v1.1.1）。"
                )
        return 0
    except Exception:
        return 0


def self_test():
    """--self-test 用例集（2026-08-22 打样·§3.0·5 纪律①·高危层分诊第一名）。

    全程临时目录 patch KB_DIR——不碰真库；CARD_GUARD_HOST=selftest 隔离状态文件。
    T6 为 2026-12-06 补的 E2E 入口腿（§3.0·5「⛔只调内部函数=守卫死了也全绿」）：
      T1–T5 直调 scan_ids/find_dups/cmd_hook 内部函数，测不到 argv 分派·告警 stdout·
      状态文件落点这三条腿——入口分派一旦被改坏（如 "hook" 键名漂移），T1–T5 照常全绿。
      本用例按链上真实形态起子进程（env CARD_GUARD_HOST=… python3 本件 hook），
      HOME 重定向到临时库与临时 .e2e/state/，⛔不碰真 AI学习库、⛔不碰真状态文件。
    """
    import tempfile
    _os.environ["CARD_GUARD_HOST"] = "selftest"
    # 自测埋点隔离（2026-12-06 统一机制·承 guard_invocation_logger v1.2）：
    #   本件 __main__ 的 finally 调 _guard_log_exit()（L46-55），把一次调用按
    #   GUARD_TRIGGER_SOURCE（缺省 hook_auto）写进真实台账 脚本中心/logs/runtime/guard_invocations_YYYY-MM.jsonl；
    #   消费侧 记忆蒸馏/evolution_deviation.py L779-780 以 trigger_source=="hook_auto" 计愿景①分子、
    #   _total 计所有行 ⇒ 自测每跑一次分子分母同增＝读数偏乐观（实测：未隔离时单跑一次 --self-test
    #   台账 5544→5545，ts=2026-12-06T02:11:10）。
    #   ⚠️ 纠正(2026-12-06)：[旧修法] B-1 曾顶置 GUARD_TRIGGER_SOURCE="selftest"，靠 logger 的
    #   --source choices 取值域拒绝（argparse rc=2 不写行）实现止污 → [修正] 改为台账重定向：
    #   止污不再依赖"别人不改 VALID"，且不再每次产一次 logger 失败。旧变量三处已一并撤除。
    #   缺省（不设此 env）时 logger 落点逐字不变 ⇒ 生产台账零风险；子进程 env 由 _os.environ 派生
    #   ⇒ 此处顶置即覆盖 T6/T7 及今后任何再起的子进程。
    _os.environ["GUARD_INVOCATION_DIR"] = _os.path.join(tempfile.gettempdir(), "guard_invocations_selftest")
    import importlib.util
    spec = importlib.util.spec_from_file_location("cig_selftest", __file__)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ok = 0
    total = 0  # 分母由实跑派生（§3.0·5 配套纪律·⛔写死数字）
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # T1 空库：无撞号
        m.KB_DIR = tmp / "不存在"
        assert m.find_dups(m.scan_ids()) == [], "T1"
        ok += 1; total += 1; print("✅ T1 空库无撞号")
        # T2 撞号：S1×2 + S2 → dups=[1]
        m.KB_DIR = tmp
        (tmp / "立场卡#S1.md").write_text("a", encoding="utf-8")
        (tmp / "立场卡#S1副本.md").write_text("a", encoding="utf-8")
        (tmp / "立场卡#S2.md").write_text("a", encoding="utf-8")
        assert m.find_dups(m.scan_ids()) == [1], "T2"
        ok += 1; total += 1; print("✅ T2 撞号检出 dups=[1]")
        # T3 无撞：S1..S3 各一
        (tmp / "立场卡#S1副本.md").unlink()
        (tmp / "立场卡#S3.md").write_text("a", encoding="utf-8")
        assert m.find_dups(m.scan_ids()) == [], "T3"
        ok += 1; total += 1; print("✅ T3 无撞号静默")
        # T4 取号：max(S1,S2,S3)+1=4·洞号不复用
        ids = m.scan_ids()
        assert max(ids) + 1 == 4, "T4"
        ok += 1; total += 1; print("✅ T4 next=4（max+1·洞号不复用语义由实现保证）")
        # T5 hook 失败放行：库目录异常 → exit 0
        m.KB_DIR = tmp / "不存在"
        assert m.cmd_hook() == 0, "T5"
        ok += 1; total += 1; print("✅ T5 hook 异常放行 exit 0")
        # T6 E2E 真跑入口（链上形态 env CARD_GUARD_HOST=qoder python3 本件 hook）：
        #    临时 HOME 下的假库造撞号 S900×2，断言 rc / 告警 stdout / 状态文件落盘三件。
        e2e_home = tmp / "e2e_home"
        e2e_kb = e2e_home / "[记忆共享中心]" / "AI学习库"
        e2e_kb.mkdir(parents=True)
        (e2e_kb / "立场卡#S900.md").write_text("a", encoding="utf-8")
        (e2e_kb / "立场卡#S900副本.md").write_text("a", encoding="utf-8")
        e2e_state = e2e_home / ".e2e" / "state" / "card_id_guard_state.json"
        p_e2e = _sp_guard.run(
            [sys.executable, _os.path.abspath(__file__), "hook"], input="{}",
            capture_output=True, text=True, timeout=60,
            env=dict(_os.environ, CARD_GUARD_HOST="e2e", HOME=str(e2e_home)))
        e2e_dups = None
        if e2e_state.is_file():
            try:
                e2e_dups = json.loads(e2e_state.read_text(encoding="utf-8")).get("dups")
            except Exception:
                e2e_dups = None
        t6 = (p_e2e.returncode == 0 and "[编号守卫]" in p_e2e.stdout and "S900" in p_e2e.stdout
              and e2e_dups == [900])
        ok += 1 if t6 else 0; total += 1
        print(("✅ " if t6 else "❌ ") + "T6 E2E 真跑入口 hook：rc=%s 告警在场=%s 状态=%s" % (
            p_e2e.returncode, "[编号守卫]" in p_e2e.stdout, e2e_dups))
        # T7 MUT 突变验牙（§3.9 出厂红线·2026-12-06 批 A）：从活体源码现取入口分派那行，
        #     改坏后写成临时突变副本（⛔不改本文件·⛔不存陈旧副本），用同一条 E2E 形态跑它，
        #     断言「必须红」——不红＝T6 的断言没在检任何东西。锚点未命中同样判红（⛔静默跳过=假绿）。
        #     锚点用拼接构造：整串写在自测源码里会被自己数到（实测 count=2 致本腿红），
        #     拆分后文件里只剩真身那一处。
        _src = open(_os.path.abspath(__file__), encoding="utf-8").read()
        _anchor = '    if sub == "h' + 'ook":'
        _broken = '    if sub == "h' + 'ook_MUTANT":'
        t7, m7 = False, "锚点未命中(count=%d)" % _src.count(_anchor)
        if _src.count(_anchor) == 1:
            _mpath = str(tmp / "mutant_entry.py")
            Path(_mpath).write_text(_src.replace(_anchor, _broken), encoding="utf-8")
            _mhome = tmp / "e2e_home_mut"
            _mkb = _mhome / "[记忆共享中心]" / "AI学习库"
            _mkb.mkdir(parents=True)
            (_mkb / "立场卡#S901.md").write_text("a", encoding="utf-8")
            (_mkb / "立场卡#S901副本.md").write_text("a", encoding="utf-8")
            _mstate = _mhome / ".e2emut" / "state" / "card_id_guard_state.json"
            p_mut = _sp_guard.run([sys.executable, _mpath, "hook"], input="{}",
                                  capture_output=True, text=True, timeout=60,
                                  env=dict(_os.environ, CARD_GUARD_HOST="e2emut", HOME=str(_mhome)))
            t7 = not (p_mut.returncode == 0 and "[编号守卫]" in p_mut.stdout and _mstate.is_file())
            m7 = "突变体 rc=%s 告警在场=%s 状态落盘=%s → %s" % (
                p_mut.returncode, "[编号守卫]" in p_mut.stdout, _mstate.is_file(),
                "红（有牙）" if t7 else "绿（无牙·断言空转）")
        ok += 1 if t7 else 0; total += 1
        print(("✅ " if t7 else "❌ ") + "T7 MUT 突变验牙：入口分派改坏后 E2E 必红 :: " + m7)
        print("MUT:OK" if t7 else "MUT:FAIL")
    print(f"自测结果: {ok}/{total} 通过")
    return 0 if ok == total else 1


def main():
    sub = sys.argv[1] if len(sys.argv) > 1 else "check"
    if sub == "check":
        sys.exit(cmd_check())
    if sub == "next":
        sys.exit(cmd_next())
    if sub == "hook":
        sys.exit(cmd_hook())
    # 自检旗改单行 argv 语境（2026-12-06 B-2 接线·§3.0·5）：原写法 `if sub == "--self-test":`
    #   本行不含 sys.argv/argv[/add_argument，被 guard_selftest_check.detect_entry_flag L268
    #   的语境闸判为「调用点实参」→ 返回 None → 本件自测长期不在 [A] 发现面（有牙没人看）。
    #   sys.argv[1:2] == ["--self-test"] 与 sub == "--self-test" 逐字等价（sub 即 argv[1]），
    #   ⛔行为零变更，只让旗标行自身具备可检语境。
    if sys.argv[1:2] == ["--self-test"]:
        sys.exit(self_test())
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    _rc = 0
    # 两条路径分离判据（2026-12-06 B-2）：Stop 钩子口（argv[1]=hook/check/next）沿用下方
    #   「检红 rc 归 0」平台契约⛔一字不动；--self-test 是人工/聚合器口，红必须回真 rc，
    #   否则 guard_selftest_check 按 rc 判绿＝把自测失败吞成 0（本件原为 10 件里唯一不满足
    #   「自测 rc 三态可证伪」的那件）。
    _SELFTEST_RUN = sys.argv[1:2] == ["--self-test"]
    try:
        main()
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else 0
        # 步2(2026-10-07 v? 报警噪声根治卡·你令彻底做完):检红rc归0——平台契约下 exit≠0专留真崩,
        #   检红可见性=输出红行+台账(_guard_log_exit/.out/patrol log);⛔不减一行红输出。
        if _rc == 1 and not _SELFTEST_RUN:
            _rc = 0

    except Exception:
        _rc = 0  # 失败放行（Hook 纪律）
        if _SELFTEST_RUN:
            # 自测自身抛异常（如 T1–T5 的裸 assert 失败）原也被上面一行吞成 rc=0＝假绿；
            #   仅自测口改为非零并显形，钩子口零变更。
            print("⛔ card_id_guard 自测异常退出（非判红·是真崩）")
            _rc = 1
    finally:
        _guard_log_exit(_rc)
    sys.exit(_rc)
