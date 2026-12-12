#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_invocation_logger.py v1.0 -- B埋点批次共享留痕器 (2026-08-23, 皮叔令)

目的: 让「自动化率」可机械测量——每次守卫调用留一行 {ts, guard, source}，
source ∈ {hook_auto, manual}。检测不靠自觉: hook 侧由调用方(pre-commit/watch)
显式写 hook_auto; 其余一切来源默认 manual(无钩子上下文=手动, 语义准确)。

写入: 脚本中心/logs/runtime/guard_invocations_YYYY-MM.jsonl (append-only 单行写,
铁律-014 合规; 月分文件防单文件无限膨胀)。
v1.1 2026-09-02: 从系统日志目录迁出，根治运行时日志污染系统日志目录。
v1.2 2026-12-06 (Stop 家族体检后续·自测埋点污染统一机制): 新增 env
  GUARD_INVOCATION_DIR —— 仅重定向**写入目录**，缺省（不设该 env）时路径表达式逐字不变，
  生产台账零风险。用途: 守卫自测进程在 self_test() 里把它指到自己的临时夹具目录，
  于是「跑自测」不再往真实台账灌 hook_auto 行（消费侧 记忆蒸馏/evolution_deviation.py
  L779-780 以 trigger_source=="hook_auto" 计愿景①分子、_total 计所有行，
  自测行会令分子分母同增＝读数偏乐观）。
  ⛔本机制不依赖 --source 取值域拒绝（旧修法把 GUARD_TRIGGER_SOURCE 置成非 VALID 值，
  靠 argparse rc=2 实现"不写"，既隐式又每次产一次 logger 失败）；改后自测埋点**正常写入
  临时台账**，logger rc=0，且真台账一行不增。

Usage:
  python3 guard_invocation_logger.py --guard NAME --source hook_auto|manual
        [--exit N] [--detail "..."]
Exit: 0 written | 2 usage | 3 io failure (fail-open: 调用方应忽略本工具失败,
埋点永不阻塞守卫主流程)。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import argparse, datetime, io, json, os, sys

# v1.2 2026-12-06: GUARD_INVOCATION_DIR 只重定向「写入目录」——不设该 env 时后半段表达式
#   与 v1.1 逐字相同，生产落点零变化（硬红线）。月分文件名逻辑保持原样（写进临时目录时
#   同样按  guard_invocations_YYYY-MM.jsonl 命名，⛔为测试另起第二套命名）。
OUT_DIR = os.environ.get("GUARD_INVOCATION_DIR") or os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "脚本中心", "logs", "runtime")  # v1.1 2026-09-02 根治：从系统日志目录迁出
VALID = {"hook_auto", "manual"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--guard", required=True)
    ap.add_argument("--source", required=True, choices=sorted(VALID))
    ap.add_argument("--exit", dest="rc", default=None)
    ap.add_argument("--detail", default="")
    a = ap.parse_args()
    rec = {"ts": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "guard": a.guard, "trigger_source": a.source}
    if a.rc is not None and a.rc != "":
        rec["exit"] = int(a.rc)
    if a.detail:
        rec["detail"] = a.detail[:200]
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        month = rec["ts"][:7]
        path = os.path.join(OUT_DIR, "guard_invocations_%s.jsonl" % month)
        with io.open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(path)
        sys.exit(0)
    except Exception as e:
        print("logger-fail(open): %s" % e, file=sys.stderr)
        sys.exit(3)

if __name__ == "__main__":
    main()
