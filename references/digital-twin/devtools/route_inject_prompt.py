#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
route_inject_prompt.py — UserPromptSubmit 钩子：调用 router.py 硬匹配，置信门控注入上下文。

设计定位（路由家族 step③·风险有界版）：
- 单一真源：import router.route_detail()（触发词从各 SKILL.md desc 自动提取，v3.0.0 起含语义标签散列兜底；
  v3.3.0 起返回值带**强度位**，判据只在 router.hit_detail 一处，本文件不复制）。
- 置信门控 × 强度门控（v3.3.0 起调用提示资格由"通道"决定，不再由"唯一命中"单独决定）：
  · 唯一命中 + strong（原生触发短语整词/命令前缀）→ **条件式调用提示** + SSOT 格式契约；强命中只证明触发短语在场，仍须按实际意图决定是否调用。
  · 唯一命中 + weak（仅语义标签散列=词素被子串拽进来，如 `笔记本` 里的 `笔记`）→ **非指令候选提示**、
    停发格式契约。实锤病例：PAT-142 三次假阳性（`笔记本`/任务通知数字碎片/`学习`）全是"弱证据+强指令"
    的错配（内部记录/002/003），弱通道命中却下"请调用该 Skill 执行"=引擎用猜测抢你的方向盘。
  · 多命中（>1）→ v3.0.1/v3.0.2 起改为**非指令候选提示**（且不下发任一候选的格式契约）（列出全部候选·不指定调用谁）+ 歧义告警写入
    route_state.json。原「⚠️歧义…请调用该 Skill 执行」属自相矛盾指令：自己都判不了档还下祈使句，
    等于每轮把裁定负担推给模型（2026-09-20 better-harness 复盘 finding hooks-inject-conflicting-instructions）。
  · 显式命令轮（载荷含 <command-name> 或以 / 开头）→ 唯一命中也降级为提示，⛔与你显式命令抢方向盘
    （v3.0.0 修复：原"多命中静默不注入"是连锁盲区——router 修语义兜底后"写文案"类指令
     变为多命中反被门控丢弃，scriyore 仍不触发；现改为降级注入+告警而非黑箱丢弃）。
  · 0 命中 → 不注入，交软路由（feeder）语义召回（v3.3.0 起仍落一条留痕，⛔静默丢记录）。
- 格式契约注入（最优根治闭环·2026-08-12）：**strong 唯一命中**时额外调用 extract_format_contract() 实时从
  SSOT SKILL.md 抽取「回复/输出格式」契约拼接进注入上下文，使 AI 每次拉活源、无陈旧缓存可渲染。
- 写 /tmp/route_state.json 决策留痕（观测层，供对账）：单点落笔（v3.3.0 前 _inject 与 _emit 各写一次
  ⇒ 同轮双行，route_audit 的"每轮一条"口径失真），并带 strength/words 供事后复核"为什么降级"。
  `--selfcheck` 模式打印挂载注册状态+调用实证。
- 失败默认放行（exit 0），绝不阻断对话（守卫编写规范原则1/2）；router 异常时留 error 痕，⛔静默。

挂载实证（2026-11-11 复核·绑实录）：
  · ~/.qoder/settings.json hooks.UserPromptSubmit → `env BULUOTUO_SKILLS_DIR=~/.qoder/skills python3 .../route_inject_prompt.py`
  · ~/.qoder-cn/settings.json hooks.UserPromptSubmit → snapshot_stub.py 包装同脚本（--hook-protocol=json）
  · ⚠️ 注入面的 SKILLS=已安装的 34 件（≠作者面 技能配置 全集）⇒ 回归夹具须按面显形跳过，见 router._gate_regression。
  · 其余端（WorkBuddy/AutoClaw 等）只用 router 做巡检/审计，不吃本钩子的注入面。
  · traces/ 与 /tmp/route_state.json 有实跑决策留痕；结论：钩子已挂载且在跑。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import json
# Win console UTF-8 guard (auto by clock-loop 1.7.2 · 2026-10-12 并源嫁接)
import datetime
import tempfile
_PROBE_LOG = os.path.join(tempfile.gettempdir(), "wb_hook_probe.log")    # v3.3.1·2026-12-12 /tmp 归一
_ROUTE_STATE = os.path.join(tempfile.gettempdir(), "route_state.json")  # 同上·与 route_reconcile_report B_route_state 对账一致

ROUTER_DIR = os.path.expanduser("[记忆共享中心]/脚本中心")  # 2026-10-12 单点化：真源自身
sys.path.insert(0, ROUTER_DIR)
from router import route_detail  # 单一真源（带强度位·判据不在本文件复制）
from format_contract import extract_format_contract  # SSOT 格式契约抽取（注入/校验共用）


# ── 输出协议单一真源（2026-09-04 根治·Qoder CN 裸文本被产品判 "winner=none" 整轮丢弃）──
sys.path.insert(0, os.path.expanduser("[记忆共享中心]/脚本中心"))
try:
    import hook_protocol as _hp
except Exception:
    _hp = None

_PAYLOAD = {}
def main():
    # --selfcheck 模式：打印挂载注册状态 + 最近调用实证（让"机制在跑"变成可观测事实）
    if len(sys.argv) > 1 and sys.argv[1] == "--selfcheck":
        _selfcheck()
        return
    # --prompt 模式：argv 传参（hook stdin input 传递不可靠·2026-08-13 实证，与 feeder 同构）
    if len(sys.argv) > 2 and sys.argv[1] == "--prompt":
        prompt = sys.argv[2]
        _inject(prompt)
        return
    raw = ""
    try:
        raw = sys.stdin.buffer.read().decode('utf-8', errors='replace')  # 2026-10-12 并源：裸字节不炸（devtools 硬化块嫁接）
    except Exception:
        raw = ""
    # 离线诊断兼容：把原始 payload 追加写入 /tmp/wb_hook_probe.log（非致命，便于回归排查）
    # —— 折自已废弃的 route_verify_prompt.py，保留其不可约能力，单一真源、降表面积
    try:
        _evt = sys.argv[1] if len(sys.argv) > 1 else "unknown"
        _pp = json.loads(raw) if raw else {}
        globals()["_PAYLOAD"] = _pp  # 供 hook_protocol 判端指纹
        _rec = {
            "ts": datetime.datetime.now().isoformat(timespec="seconds"),
            "argv_event": _evt,
            "prompt": _pp.get("prompt"),
            "session_id": _pp.get("session_id"),
            "permission_mode": _pp.get("permission_mode"),
            "hook_event_name": _pp.get("hook_event_name"),
            # v3.3.0（2026-11-11）：全键 dump——内部记录 的 Rule 曾写「只对 origin.kind=user
            # 且非 isMeta 的消息判定」，而本钩子能读到哪些键从未被证明过。补齐键集证据，
            # 下次真机调用即落盘，⛔不再靠"脚本只读了这四个"倒推"载荷只有这四个"。
            "payload_keys": sorted(_pp.keys()),
        }
        with open(_PROBE_LOG, "a") as _f:
            _f.write(json.dumps(_rec, ensure_ascii=False) + "\n")
    except Exception:
        pass
    try:
        prompt = json.loads(raw).get("prompt", "")
    except Exception:
        prompt = ""
    _inject(prompt)


def _selfcheck():
    """挂载自检：打印 hooks 注册状态 + 最近调用实证（可观测，非注释猜测）"""
    import glob
    print("=== route_inject_prompt.py 挂载自检 ===")
    # 1. 注册状态
    registered = False
    try:
        d = json.load(open(os.path.join(os.environ.get("DOENGLINGZ_CONFIG_DIR") or os.environ.get("WORKBUDDY_CONFIG_DIR") or os.path.expanduser("~/.workbuddy"), "settings.json")))
        for evt, entries in d.get("hooks", {}).items():
            for e in entries:
                for h in e.get("hooks", []):
                    if "route_inject_prompt" in h.get("command", ""):
                        registered = True
                        print(f"  [注册] hooks.{evt} -> {h['command']}")
    except Exception as e:
        print(f"  [注册] 读取 settings.json 失败: {e}")
    if not registered:
        print("  [注册] ⚠️ 未在 hooks 中找到本脚本注册")
    # 2. 调用实证
    traces = sorted(glob.glob(os.path.join(os.environ.get("DOENGLINGZ_CONFIG_DIR") or os.environ.get("WORKBUDDY_CONFIG_DIR") or os.path.expanduser("~/.workbuddy"), "traces") + "/*/trace_*.json"),
                    key=os.path.getmtime, reverse=True)[:3]
    print(f"  [调用实证] traces/ 最近 {len(traces)} 条记录存在" if traces else "  [调用实证] ⚠️ 无 traces 调用记录")
    for t in traces:
        print(f"    - {os.path.basename(t)} ({datetime.datetime.fromtimestamp(os.path.getmtime(t)).isoformat(timespec='seconds')})")
    # 3. route_state 决策留痕
    try:
        with open(_ROUTE_STATE) as f:
            lines = f.readlines()
        print(f"  [决策留痕] {_ROUTE_STATE} 共 {len(lines)} 条记录")
    except Exception:
        print("  [决策留痕] ⚠️ 无 route_state.json（脚本从未成功写入）")
    print("=== 自检结束 ===")
    sys.exit(0)


def _inject(prompt):
    """注入主体（stdin 与 --prompt 共用）：置信门控 × 强度门控 → stdout 注入上下文。

    v3.3.0（PAT-142 根治·真源=router.hit_detail 的通道位）：调用提示的资格由**命中通道**决定，
      不再由"唯一命中"单独决定——强通道（自家触发短语整词/命令前缀）才下条件式调用提示，
      弱通道（语义标签散列=词素被子串拽进来，如 `笔记本` 里的 `笔记`）一律降级候选提示（非指令）。
      原因＝三次实锤假阳性（`笔记本`/任务通知数字碎片/`学习`）全是"弱证据 + 强指令"的错配，
      而引擎把弱证据当唯一命中下了祈使句（内部记录/002/003）。
      ⛔在此另写一套强度判据——判据只在 router.hit_detail 一处。
    """
    if not prompt:
        return
    try:
        hits = route_detail(prompt)
    except Exception as _e:
        # 失败默认放行（守卫规范原则1/2）·⛔静默：router 崩了这一轮为什么没注入须可查
        _trace({"ts": datetime.datetime.now().isoformat(timespec="seconds"),
                "prompt": prompt, "error": repr(_e)})
        return

    matched = [d["skill"] for d in hits]
    decision = {
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "prompt": prompt,
        "matched": matched,
        # 留痕带判定依据（观测层·供对账）：强度与词面不入决策=事后无法复核"为什么降级"
        "strength": dict((d["skill"], d["strength"]) for d in hits),
        "words": dict((d["skill"], d["words"]) for d in hits),
    }

    # 置信门控注入
    if len(hits) == 1:
        d = hits[0]
        skill = d["skill"]
        explicit = ("<command-name>" in prompt) or prompt.lstrip().startswith("/")
        if explicit:
            ctx = (
                "【路由引擎·候选提示（非指令）】本轮是显式命令轮，硬匹配候选 `%s` "
                "**仅作提示**——显式命令优先，不按本条改道（本条非指令）。" % skill
            )
            _emit(ctx, decision)   # v3.0.3：定档让位于显式命令，格式契约随之停发（独立复核补漏：原写法仍在此分支拼"以此为准"=半指令）
            return
        if d["strength"] == "weak":
            # v3.3.0：唯一命中但证据只是词素散列 ⇒ 与多命中/显式命令轮同形处理（非指令·停发格式契约）
            decision["downgrade"] = "weak-channel"
            ctx = (
                "【路由引擎·候选提示（非指令）】此消息只在**语义标签散列（降级兜底）通道**命中技能 "
                "`%s`，命中词面 `%s` 是从触发短语拆出的词素、不是你写明的整词——弱证据不下祈使指令，"
                "本条**仅作提示**：确是该 Skill 的活就按实际意图调用，不是就直接忽略"
                "（⛔不要因本条绕开显式命令；日志仍不手动 Edit）。" % (skill, "、".join(d["words"]))
            )
            _emit(ctx, decision)
            return
        ctx = (
            "【路由引擎强匹配】此消息命中技能 `%s`。若当前意图正是该 Skill 的职责，"
            "请调用并走完整流程；若只是提及、查看或讨论，不调用。" % skill
        )
        # SSOT 格式契约实时注入（最优根治闭环）：拉活源、不依赖历史缓存
        try:
            contract = extract_format_contract(skill)
        except Exception:
            contract = ""
        if contract:
            ctx += (
                "\n\n【SSOT 格式契约·实时拉取】以下为 `%s` 技能 SKILL.md 中“回复/输出格式”"
                "相关段落的实时抽取（每次拉活源、不依赖历史缓存），渲染该 Skill 回复时"
                "以此为准：\n%s" % (skill, contract)
            )
        _emit(ctx, decision)
    elif len(hits) > 1:
        # v3.0.1：引擎自己都判不了档时⛔不下祈使指令——原写法「⚠️多命中歧义…请调用该 Skill
        # 执行」把裁定负担整包推给模型（每轮需自行仲裁，且指令与用户显式命令抢方向盘）。
        # 改为显式非指令：候选列全，裁定归实际意图/显式命令。
        # v3.3.0：⛔再取 matched[0] 当"首选"下发格式契约（v3.0.2 那个恒假的 contract 分支已删——
        #   口头说不指定、手上按首选注入格式=半指令，且死代码会误导后来人"这里本该拼契约"）。
        ctx = (
            "【路由引擎·候选提示（非指令）】此消息命中多个技能：%s。引擎无法机械定档，"
            "**不指定调用哪一个**——以你的显式命令与实际意图为准自行裁定；若都不适用，忽略本条即可"
            "（本条非指令，⛔不要因它绕开显式命令；日志仍不手动 Edit）。"
            % "/".join("%s(%s)" % (d["skill"], d["strength"]) for d in hits)
        )
        # 歧义告警写入决策留痕（供 route_audit 追）
        decision["ambiguity_warn"] = matched
        _emit(ctx, decision)
    else:
        # 0 命中：不注入，交软路由（feeder）语义召回——但留痕必须落（原实现在此静默丢记录）
        _trace(decision)
    sys.exit(0)


def _trace(decision):
    """决策留痕唯一落点（v3.3.0 去重：原实现在 _inject 与 _emit 各写一次，
    同一轮两条记录 ⇒ route_audit 的"每轮一条"口径失真·实测 /tmp/route_state.json 14:12 双行）。"""
    try:
        with open(_ROUTE_STATE, "a") as f:
            f.write(json.dumps(decision, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _hp_emit(ctx, decision):
    """输出协议委托 hook_protocol 单一真源（⛔本脚本不再自选形态）。

    实测依据（2026-09-04）：Qoder CN 端裸文本 stdout 被产品判
    `winner=none (no parsed output)` 整轮丢弃 → 须 JSON envelope；
    ZCode 须 JSON（2026-08-27 实测）；WorkBuddy 吃裸文本 → 判据集中在真源。
    """
    if _hp is not None:
        mode = _hp.emit(ctx, payload=_PAYLOAD, argv=sys.argv[1:],
                        event="UserPromptSubmit", script=os.path.basename(__file__))
        decision["emit"] = "%s-via-hook_protocol" % mode
        return mode
    decision["emit"] = "text-fallback-no-module"  # 真源缺失=降级，留痕不静默
    sys.stdout.write(ctx)
    return "text"


def _emit(ctx: str, decision: dict) -> None:
    """输出适配：形态由 hook_protocol 判定（json / text），本脚本只负责组装文本。"""
    _hp_emit(ctx, decision)
    _trace(decision)          # v3.3.0：留痕单点（原 _inject 前置写 + 此处写 = 同轮双行）


if __name__ == "__main__":
    main()
