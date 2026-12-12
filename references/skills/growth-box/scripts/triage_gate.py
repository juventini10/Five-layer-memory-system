#!/usr/bin/env python3
"""分诊闸判据形态机械化（growth-box v4.19.0·防误·落点判据＝设计哲学主线4）。

把铁律-039 三问闸里**可机械判定**的两问（非跨管辖/可逆）落成脚本判据：
  落点＝成长箱账本（单环·可逆）→ ✅可自决
  落点＝规则/规范/哲学文件（双环·不可逆）→ ⏳真裁决
  未知落点 → ⏳真裁决（保守默认升级·防误）
「非红线/非价值」两问仍含判断，脚本不吞——价值层变更即使落账本也须升级（见 flow-E E0 三态）。

定位：内部脚本闸门（像 schema_check，随 Skill 走·通用）⛔外部钩子（host 依赖）。
消费方：成长箱各分支动作位（启动自检/L2预筛/流程A/E）调它取判据＋启动自检审计回读留痕。
⛔本脚本只分类不阻断（阻断抛回＝呈现格式警察·#C0024 禁）；防误靠"判据可判定+有消费者"，⛔吹物理杜绝。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import re
import sys

# 真裁决落点（双环·不可逆·规则/规范/哲学）——优先匹配
ESCALATE = [
    r"用户基本规则",
    r"记忆蓝图/03_开发规范/",
    r"记忆蓝图/04_系统文件设计/",
    r"记忆蓝图/02_设计理念/",
    r"/rules/",
    r"铁律",
]
# 可自决落点（单环·可逆·成长箱账本）
SELF_DECIDE = [
    r"成长箱/learnings/",
    r"成长箱/experience/",
    r"成长箱/drafts/",
    r"LEARNINGS\.md$",
    r"ERRORS\.md$",
    r"_errors\.md$",
    r"规范反哺日志\.md$",
]


def triage(landing: str) -> str:
    """落点路径 → 分诊判定。未知默认升级（保守）。"""
    for p in ESCALATE:
        if re.search(p, landing):
            return "⏳真裁决"
    for p in SELF_DECIDE:
        if re.search(p, landing):
            return "✅可自决"
    return "⏳真裁决"


def selftest() -> int:
    cases = [
        ("[记忆共享中心]/成长箱/learnings/LEARNINGS.md", "✅可自决"),
        ("[记忆共享中心]/成长箱/experience/规范反哺日志.md", "✅可自决"),
        ("[记忆共享中心]/成长箱/learnings/qoder_errors.md", "✅可自决"),
        ("[记忆共享中心]/成长箱/drafts/x.md", "✅可自决"),
        ("[记忆共享中心]/记忆规则/用户基本规则-铁律版.md", "⏳真裁决"),
        ("[记忆共享中心]/记忆蓝图/03_开发规范/Skill架构规范/Skill架构规范.md", "⏳真裁决"),
        ("[记忆共享中心]/记忆蓝图/04_系统文件设计/皮叔媒体哲学/美学篇.md", "⏳真裁决"),
        ("~/some/unknown/file.md", "⏳真裁决"),
    ]
    ok = 0
    for landing, expect in cases:
        got = triage(landing)
        passed = got == expect
        ok += passed
        print(f"{'PASS' if passed else 'FAIL'} {landing} -> {got} (expect {expect})")
    print(f"SELFTEST:{'OK' if ok == len(cases) else 'FAIL'} {ok}/{len(cases)}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if len(sys.argv) > 1:
        print(triage(sys.argv[1]))
    else:
        print("usage: triage_gate.py <落点路径> | --selftest", file=sys.stderr)
        sys.exit(1)