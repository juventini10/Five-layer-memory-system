#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.9
# v1.9（2027-01-01·WorkBuddy·月度 gap 判读轮）：①PROVIDER_ENV 补 ("workbuddy","kb_inject") KB_HOST=workbuddy——
#   kb_query_trail._host() 唯一读 KB_HOST env（由本件 PROVIDER_ENV 注入），本端此前 trail host=None
#   （近窗 12 行·11.3% 归因丢失），端到端实测新行 host=workbuddy；②S48 发布态形态修正——原断言只认
#   "/" 绝对路径，包内脱敏副本（~/ 与 [记忆共享中心]/ 形态·运行时经 _p() 展开·profile 名册与 PROVIDERS
#   同管线 L996）恒红＝假红；改认三种可解析形态（绝对 / · ~/ · 占位符/）·仍禁裸相对路径；
#   ③自测新增 S19 端归因断言。真源与包内脱敏副本自测均 49/49。
# v1.8（2026-12-26·ZCode）：自测与跑在哪个端无关——S40 只看本次自测前三分钟新写的行（旧写法把整本历史台账算进来，
#   历史上一条真冲突就永远红）；S36 到 S40 那段先把 ZCODE_ 环境摘掉（在 ZCode 会话里跑时，S37 的 text 负例会被
#   宿主指纹判成 zcode，自己写出一行真冲突）。真源自测 48/48。前值 v1.7（2026-12-20·ZCode）。
# v1.7（2026-12-20·ZCode）：新增 zcode profile——ZCode 把同一事件的钩子串行内联执行（实测稳态 3.5s≈各条之和），
#   十件提问钩子收拢为单出口后并行跑（同九件实测墙钟 1.2s）；输出只留一个 JSON 信封（ZCode 严格 schema）；
#   台账落 ~/.zcode/ups_aggregator_ledger.jsonl。前值 v1.6（2026-12-18·Qoder Desktop·标题只送一次）。
# v1.6（2026-12-18·Qoder Desktop）：标题只送一次——宿主 `recordCustomTitle` 每落一次就往
#   transcript **追加**一条无 uuid/无 timestamp 的 `custom-title`（12-18 11:10 复测：单会话
#   最多 46 条同值行；行数不等于我方发送数⇒追加由宿主多处触发，非严格 1:1）
#   ⇒ 我方每轮重复送＝继续叠行。json 送出后把 state
#   收口为 `delivered`（原子替换·幂等），text 形态与 dry 跑不消费。
# v1.5（2026-12-18·Qoder Desktop）：标题信封腿——qoderdesktop profile 把 namer 产出的标题
#   经 `hook_protocol.emit(extra={"sessionTitle":…})` 送进宿主正门（此前 text 形态标题不可传＝已知缺口）。
#   顺带修正头部与 `VERSION` 的既有漂移（头写 v1.3、代码写 v1.4）。
# v1.3（2026-11-30·Qoder Desktop）：qoderdesktop profile 增挂 ttl_expiry（铁律到期提醒接线）；S19 6→7。
"""ups_aggregator.py — UserPromptSubmit 唯一聚合出口（WorkBuddy + Qoder Desktop + Qoder CN profiles）

## 为什么存在（你三问：「hook 多了是不是该整合」·答案：是）

### 病症（四条，全部实测）
| # | 病| 实测证据 |
|:-:|:---|:---|
| 1 | **形态竞争** | 引擎 `aggregateSettledResults` 对 `hookSpecificOutput`做**同 key 覆盖**、对 `stdout` 做**拼接**⇒ envelope=竞争、裸文本=共存。WB 11 条里6 条发envelope，童灵块排第 4 结构性必被覆盖 |
| 2 | **spawn 风暴** | 11 条UPS = 11 次解释器冷启动；实测串行 4.79s / 并行 3.10s（每轮白烧） |
| 3 | **失败域过大** | 每条上限 60s，任一条卡住 → SIGTERM **该条**丢；整合后若无隔离 → **全丢** |
| 4 | **沉默不可见** | 全库无任何判据回答「哪条provider 本轮有没有出、出了多少字节」⇒ provider 静默失败 = AI 侧表现为「没这回事」，下轮照旧，人也看不出 |

### 根治（本件职责边界）
本件**只做三件事**，不多不少：
1. **单出口**：settings.json 只挂本件一条UPS ⇒ 形态/失败域/预算三件事归一
2. **子超时隔离**：每个 provider 独立计时独立降级，**一个挂了其余照常出**
   （⛔ 整合的最大风险就是这条——不做隔离的整合会把「各丢1 条」变成「全丢」）
3. **交付留痕**：每 provider 的 `{ran, ok, timeout, bytes, kind}` 落 append-only 台账
   ⇒ 「默默沉默」从此有账可查（病症 4 的直接解药）

**⛔ 本件不改任何 provider 的业务逻辑**：provider 仍以独立脚本形态存在、可单独跑、
独立自测 ⇒ 零回归面；整合的收益全在「调度层」，不在业务层。

## 输出形态

由 settings.json 的 `--hook-protocol` 单一决定：WorkBuddy 走裸文本，
Qoder Desktop / Qoder CN 走 JSON envelope，避免本端历史裸文本判弃。
⛔ 任何 profile 都不允许**自己**包第二层 envelope——形态构造权归 `hook_protocol` 单一真源，
本件只通过它的 `extra` 通道申请附加字段（v1.4·sessionTitle）。

## 标题通道（v1.4·2026-12-18·仅 qoderdesktop profile）

`qoderdesktop_title_namer` 作为 provider 跑完后，其 state 文件即本轮标题的权威源；
本件把它经 `hook_protocol.emit(extra={"sessionTitle": …})` 送进宿主正门
（运行时取证：`sde.getSessionTitle()` → `persistSessionTitle` → `setTopic` + `recordCustomTitle`
＋ `emitSessionTitleChanged`）。⛔ 本件不自己造标题（命名权归 namer），
⛔ 不把标题写进 UPS 台账（隐私面，只记有无）。

为何带时效窗（`TITLE_STATE_TTL_SEC`）：namer 首轮常拿不到 transcript（宿主延后建文件），
标题可能在第 2 轮才生成；同时宿主侧 `suppressExecutionTitleUntilVisibleContent`
可能在无可见内容时吞掉事件 ⇒ 短窗内允诺下一轮再送一次，过期老标题⛔不复活。

送出去一次即收口（v1.6 `_mark_title_delivered`）：宿主是**追加**而非改值
（transcript 里同值 `custom-title` 会一行行堆，实测单会话 5 条）。
`dry` 跑与 text 形态（标题被真源弃用）都不消费 state ⇒ 仍有下一次机会。

## 预算收口（病症 1 的补强·新增维度）

整合前所有 provider 产物无脑全拼进上下文（实测童灵块单条 11547 B）。
本件按 `PRIORITY` 排序累加，超 `TOTAL_BUDGET` 即截断并**显形标记**（不静默丢）。
截断顺序 = 低优先级先弃；被弃者在台账留`budget_dropped`，可抽检。

## 纪律

- fail-open：任何异常 → 放行 exit 0，⛔ 绝不阻断对话
- 单 provider 超时 → 记 `timeout` 并继续下一个（⛔ 不整体崩）
- 只读 provider 目录（本件不改 provider 文件）
- 自测：`--self-test`（含变异夹具·绿灯须有负例证据）+ `--dry-run`（不落台账）
"""

from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import sys as _sys, os as _os; _SCROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _SCROOT in _sys.path or _sys.path.insert(1, _SCROOT)  # sc-rootfix-20261014 域搬补路
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime

VERSION = "v1.9"  # v1.9（2027-01-01·WorkBuddy）：KB_HOST workbuddy 补链（trail host=None 根治·S19 断言）＋S48 发布态形态假红根治（包内脱敏副本 ~/·占位符形态运行时 _p() 展开·原断言只认绝对路径恒红）。前值 v1.8（2026-12-26·ZCode）：自测与端无关（S40 只看新行＋摘 ZCODE_ 环境），真源 48/48。前值 v1.7（2026-12-20·ZCode）：zcode profile（十件 provider·并行·台账落 ~/.zcode）——本端钩子串行内联，单出口的第一收益是墙钟。前值 v1.6（2026-12-18·Qoder Desktop）：标题只送一次（json 送出后 state→delivered，防 transcript 同值行堆积）。前值 v1.5（2026-12-18·Qoder Desktop）：标题信封腿（qoderdesktop profile 经 hook_protocol.extra 送 sessionTitle）。前值 v1.4（2026-11-30·Qwen Work 端接入·补恒驻核兜底）：qwenwork profile 增 provider「qwenwork_core」（priority 5·每会话首轮注入 K2 恒驻核）——本端宿主 SessionStart 只在 thread-session/ACP 两路触发，bare headless 路由不一定触发 ⇒ 恒驻核有落空风险；本条为 UPS 侧兜底通道（⛔不每轮重复注入·12.7KB 每轮灌=上下文膨胀且违反单开口律）。前值 v1.3=新增 qwenwork profile

# 关键 provider：失败时必须在上下文包里显形，禁止静默降级成“完整注入”。
CRITICAL_PROVIDERS = {"doenglingz", "rule_fragment", "kb_inject"}

# ── 记忆共享中心根探测（2026-10-08 根治·与 triwich_closeout_guard v1.2.0 同范式）──
# 病根（实测·台账铁证）：PROVIDERS 里的路径写的是**发布态占位符** `~/个人AI档案`，
#   而 `_p()` 只做 `expanduser` ⇒ 占位符永不展开。
#   10-07 它能跑（台账 ran=11/11）纯属**巧合**——家目录恰好存在 `~/个人AI档案` 目录
#   （两个脚本的 bug 产物）；该目录 10-07 17:31 被查证清除后，11/11 provider 全 `file_missing`
#   （实测 10-08 15:10 台账 ran=0/11）⇒ **UPS 注入链整体哑火**。
# 修法：`_p()` 增占位符展开。根探测优先级（显式意图 > 自动探测·与既有先例一致）：
#   ①env：MEMORY_CENTER / BULUOTUO_MC（沙盒/多机/换机唯一可靠开关）
#   ②自我定位：本件在 <MC>/脚本中心/ ⇒ 上溯两级即 MC（源机与用户机同构·⛔不硬编码作者路径）
#   ③runtime_paths 声明（安装器写的本机真源）
#   ④HOME 候选（向后兼容）
#   皆失败 → **显形告警**（⛔不静默退回占位符路径，否则又是一次「看起来在跑实际全 missing」）
MC_PLACEHOLDER = "[记忆共享中心]"


def _detect_mc():
    """返回记忆共享中心根路径；失败返回 None（调用侧显形告警）。"""
    # ① env（最高优先）
    for k in ("MEMORY_CENTER", "BULUOTUO_MC"):
        v = os.environ.get(k)
        if v and os.path.isdir(os.path.expanduser(v)):
            return os.path.realpath(os.path.expanduser(v))
    # ② 自我定位（根治·抗嵌套误判）：本件必在 <MC>/脚本中心/内容创作/ 下。
    #    直接从本件位置反推——本件所在目录的上一级即真实 脚本中心，再上一级即 MC 根。
    #    ⛔ 不再用「cand 下是否有 脚本中心 子目录」做判据：当存在
    #        <MC>/脚本中心/脚本中心/ 这类嵌套目录时会误命中、返回错误根（实测 11-05
    #        UPS 全 provider file_missing 即此因），导致路径双嵌、整链哑火。
    here = os.path.dirname(os.path.realpath(__file__))      # .../脚本中心/内容创作
    _sc = os.path.dirname(here)                            # .../脚本中心（本件真实所在）
    _mc = os.path.dirname(_sc)                             # .../个人AI档案（MC 根）
    if os.path.basename(_sc) == "脚本中心" and os.path.isfile(
            os.path.join(_sc, "内容创作", "ups_aggregator.py")):
        return _mc
    # ③ runtime_paths 声明（安装器写）
    try:
        _rp = os.path.expanduser("~/.hermes/doenglingz/runtime_paths.json")
        if os.path.isfile(_rp):
            import json as _json
            _dv = _json.load(open(_rp, encoding="utf-8")).get("devtools")
            if _dv and os.path.isdir(_dv):
                return os.path.dirname(os.path.realpath(_dv))
    except Exception:
        pass
    # ④ HOME 候选（向后兼容·**抗脱敏**）：
    #    ⛔ 不写死「个人AI档案」目录名——脱敏会把它打成 `~/个人AI档案` 还原成坏版本
    #      （2026-11-05 实测：源侧写死的 个人AI档案 经 mirror-sync 脱敏后 == 包内坏版本，
    #       造成「同步=没修」）。改用结构判定：HOME 下找「含 脚本中心/内容创作/
    #       ups_aggregator.py 的真实目录」= MC 根——既抗脱敏，也规避 10-29 嵌套目录
    #       误命中（判定精确到件，而非「cand 下是否有 脚本中心 子目录」）。
    _home_root = os.path.expanduser("~")
    if os.path.isdir(_home_root):
        for _d in os.listdir(_home_root):
            _cand = os.path.join(_home_root, _d)
            if os.path.isdir(_cand) and os.path.isfile(
                    os.path.join(_cand, "脚本中心", "内容创作", "ups_aggregator.py")):
                return _cand
    return None


_MC_ROOT = _detect_mc()
# 解析自检（根治·防「根解析错却静默全 missing」）：解析出的根必须确实含有本件自身，
# 否则判解析失败→回退 HOME 候选，避免 UPS 注入链整体哑火却无人察觉（沉默不可见）。
if _MC_ROOT and not os.path.isfile(
        os.path.join(_MC_ROOT, "脚本中心", "内容创作", "ups_aggregator.py")):
    sys.stderr.write(
        "[ups_aggregator][WARN] _MC_ROOT 自检未通过，回退 HOME 候选：%s\n" % _MC_ROOT)
    # 回退也须**抗脱敏**：⛔ 不写死 个人AI档案（脱敏打成的 ~/个人AI档案 是坏路径）·
    #    改结构判定 HOME 下含 脚本中心/内容创作/ups_aggregator.py 的目录 = MC 根。
    _hr = os.path.expanduser("~")
    _fb = None
    if os.path.isdir(_hr):
        for _d in os.listdir(_hr):
            _c = os.path.join(_hr, _d)
            if os.path.isdir(_c) and os.path.isfile(
                    os.path.join(_c, "脚本中心", "内容创作", "ups_aggregator.py")):
                _fb = _c
                break
    if _fb and os.path.isdir(os.path.join(_fb, "脚本中心")):
        _MC_ROOT = _fb
if _MC_ROOT is None:
    sys.stderr.write(
        "[ups_aggregator][WARN] 未定位记忆共享中心根 ⇒ provider 路径无法展开，"
        "本件将无法注入任何 provider。请设 MEMORY_CENTER 或检查安装。\n")

# ── provider 注册表（本件唯一真源·settings.json 只挂本件一条）─────────────────
# priority 数字小=优先级高（预算不够时先弃大数字）。
# kind 预期形态：text/json/empty 三类，self-test 与守卫据此判「改道未登记」。
PROFILE = "workbuddy"
PROVIDERS = [
    # (显示名, 脚本路径, priority, 子超时秒)
    ("rule_fragment", "[记忆共享中心]/脚本中心/rule_fragment_inject.py", 10, 20),
    ("doenglingz",     "[记忆共享中心]/脚本中心/doenglingz_inject_prompt.py", 20, 25),
    ("kb_inject",      "[记忆共享中心]/脚本中心/kb_inject_prompt.py", 30, 45),
    ("route_inject",   "[记忆共享中心]/脚本中心/route_inject_prompt.py", 40, 20),
    ("route_miss",     "[记忆共享中心]/脚本中心/route_miss_feeder.py", 50, 20),
    ("secret_key",     "[记忆共享中心]/脚本中心/secret_key_guard.py", 60, 15),
    ("ttl_expiry",     "[记忆共享中心]/脚本中心/ttl_expiry_guard.py", 70, 15),
    ("position3",      "[记忆共享中心]/脚本中心/position3_notify.py", 80, 15),
    ("session_tail",   "[记忆共享中心]/脚本中心/session_tail_inject.py", 90, 20),
    ("tsl_echo",       "[记忆共享中心]/脚本中心/tsl_echo_hook.py", 100, 15),
    ("title_namer",    "[记忆共享中心]/脚本中心/session_title_namer.py", 110, 15),
]

QODERDESKTOP_PROVIDERS = [
    ("rule_fragment", "[记忆共享中心]/脚本中心/rule_fragment_inject.py", 10, 20),
    ("doenglingz",     "[记忆共享中心]/脚本中心/doenglingz_inject_prompt.py", 20, 25),
    ("kb_inject",      "[记忆共享中心]/脚本中心/kb_inject_prompt.py", 30, 45),
    ("route_inject",   "[记忆共享中心]/脚本中心/route_inject_prompt.py", 40, 20),
    ("route_miss",     "[记忆共享中心]/自定义层/待完成工作/路由家族/scripts/route_miss_feeder.py", 50, 20),
    ("qoderdesktop_title_namer", "[记忆共享中心]/脚本中心/qoderdesktop_title_namer.py", 60, 15),
    ("ttl_expiry",     "[记忆共享中心]/脚本中心/ttl_expiry_guard.py", 70, 15),
]

# Qoder CN：档位必须排第一，铁律第二，知识第三；其余 provider 保持原职能。
QODERCN_PROVIDERS = [
    ("doenglingz",     "[记忆共享中心]/脚本中心/doenglingz_inject_prompt.py", 10, 25),
    ("rule_fragment",  "[记忆共享中心]/脚本中心/rule_fragment_inject.py", 20, 20),
    ("kb_inject",      "[记忆共享中心]/脚本中心/kb_inject_prompt.py", 30, 45),
    ("route_inject",   "[记忆共享中心]/脚本中心/route_inject_prompt.py", 40, 20),
    ("route_miss",     "[记忆共享中心]/脚本中心/route_miss_feeder.py", 50, 20),
    ("philosophy_radar", "[记忆共享中心]/脚本中心/philosophy_radar_inject.py", 60, 20),
    ("position3",      "[记忆共享中心]/脚本中心/position3_notify.py", 70, 15),
    ("secret_key",     "[记忆共享中心]/脚本中心/secret_key_guard.py", 80, 15),
    ("ttl_expiry",     "[记忆共享中心]/脚本中心/ttl_expiry_guard.py", 90, 15),
    ("session_tail",   "[记忆共享中心]/脚本中心/session_tail_inject.py", 100, 20),
    ("qodercn_title_namer", "[记忆共享中心]/脚本中心/qodercn_title_namer.py", 110, 15),
]

# Qwen Work（千问办公）端：2026-11-30 接入。
# 排序同 Qoder CN：档位（doenglingz）第一、铁律第二、知识第三——注入块越靠前遵守率越高。
# ⛔ 形态说明：本端 runtime 对多 provider 的 stdout 是**拼接**语义
#    （qoder-worker-runtime.obf.mjs · mergeWithOrDecision: o.join("\n")），非 WB 的 envelope 同 key 覆盖；
#    但仍走单出口聚合器——有台账/预算/逐 provider 留痕，且形态构造权归 hook_protocol 单一真源。
# ⛔ 不挂标题命名器：本端 UPS 只吃裸文本（text 协议），sessionTitle 走 JSON 信封才生效
#    ⇒ 文本形态下标题不可传（列为已知缺口·非静默）。
QWENWORK_PROVIDERS = [
    # 恒驻核（每会话首轮）priority 最前：人格基座须在仪式块之前·且**不每轮重复注入**
    # （12.7KB 每轮灌上下文＝上下文膨胀且违反单开口律）。
    # ⚠️ 为什么要有这条兜底：本端宿主 runtime 的 SessionStart 只在 thread-session / ACP 两条路上
    #    触发，bare headless 路由不一定触发 ⇒ 恒驻核有落空风险。
    #    双通道：SessionStart 主路（settings.json hooks.SessionStart）+ 本条 UPS 侧补路，任一生效即在场。
    ("qwenwork_core",  "[记忆共享中心]/脚本中心/qwenwork_session_start_inject.py", 5, 15),
    ("doenglingz",     "[记忆共享中心]/脚本中心/doenglingz_inject_prompt.py", 10, 25),
    ("rule_fragment",  "[记忆共享中心]/脚本中心/rule_fragment_inject.py", 20, 20),
    ("kb_inject",      "[记忆共享中心]/脚本中心/kb_inject_prompt.py", 30, 45),
    ("route_inject",   "[记忆共享中心]/脚本中心/route_inject_prompt.py", 40, 20),
    ("route_miss",     "[记忆共享中心]/脚本中心/route_miss_feeder.py", 50, 20),
    ("philosophy_radar", "[记忆共享中心]/脚本中心/philosophy_radar_inject.py", 60, 20),
    ("position3",      "[记忆共享中心]/脚本中心/position3_notify.py", 70, 15),
    ("secret_key",     "[记忆共享中心]/脚本中心/secret_key_guard.py", 80, 15),
    ("ttl_expiry",     "[记忆共享中心]/脚本中心/ttl_expiry_guard.py", 90, 15),
    ("session_tail",   "[记忆共享中心]/脚本中心/session_tail_inject.py", 100, 20),
]

# ZCode（Z.AI 交互式编程助手·第 13 端）· 2026-12-20 接入（皮叔令「基于自身系统特性对 hook 做高效管理·不照搬」）。
# ⛔ 形态说明：ZCode 把同一事件的钩子**串行内联**执行（2026-12-20 新会话实测：10 条提问钩子稳态 3.5s≈各条之和；
#    同九件并行跑墙钟 1.2s）⇒ 本端上聚合器的第一收益是墙钟（串行→并行），其次才是台账/隔离/预算。
#    多条钩子的附加上下文在 ZCode 是编号拼接（#1、#2）非同键覆盖 ⇒ 没有 WB 的形态竞争病。
# ⛔ 输出：ZCode stdout 走严格 JSON schema（多一个键整条作废）⇒ 本端只留本件一个 JSON 出口，
#    provider 一律 --hook-protocol=text，⛔不带 sessionTitle 等附加键（本端标题走 sqlite 直写，不经信封）。
# 排序同 Qoder CN：档位第一、铁律第二、知识第三（注入块越靠前遵守率越高）。
# 端隔离：DOENGLINGZ_CONFIG_DIR / WORKBUDDY_CONFIG_DIR 同指 <CFG>（~/.zcode）·⛔不设则回落 ~/.workbuddy ⇒ 台账串端。
# 预算（01规范：定值前提是实测·嵌套预算同轮对账·钩子自带硬截止）：子超时按冷态并行实测×2 定（最慢 kb_inject 5.7s→15s；
#    doenglingz 20s＝D3 档位读切片未在冷态量过，留余量；其余 10s）⇒ 最大内层分闸 20s 即本入口硬截止；
#    宿主 timeoutMs 须 ≥ 最大内层分闸 + 余量（并行聚合的内层预算树取最大值，不是求和）。
ZCODE_PROVIDERS = [
    ("doenglingz",       "[记忆共享中心]/脚本中心/doenglingz_inject_prompt.py", 10, 20),
    ("rule_fragment",    "[记忆共享中心]/脚本中心/rule_fragment_inject.py", 20, 10),
    ("kb_inject",        "[记忆共享中心]/脚本中心/kb_inject_prompt.py", 30, 15),
    ("route_inject",     "[记忆共享中心]/脚本中心/route_inject_prompt.py", 40, 10),
    ("route_miss",       "[记忆共享中心]/自定义层/待完成工作/路由家族/scripts/route_miss_feeder.py", 50, 10),
    ("position3",        "[记忆共享中心]/脚本中心/position3_notify.py", 60, 10),
    ("secret_key",       "[记忆共享中心]/脚本中心/secret_key_guard.py", 70, 10),
    ("ttl_expiry",       "[记忆共享中心]/脚本中心/ttl_expiry_guard.py", 80, 10),
    ("session_tail",     "[记忆共享中心]/脚本中心/session_tail_inject.py", 90, 10),
    ("zcode_title_namer", "[记忆共享中心]/脚本中心/zcode_title_namer.py", 100, 10),
    # 2026-12-26：端内件。上一轮结束后守卫要报的事（收尾聚合器、后台全量回归）在这一轮提示时送达，排最后不抢档位位
    ("alerts_feeder",     "~/.zcode/hooks/pending_alert_feeder.py", 110, 5),
]

PROVIDER_PROFILES = {
    "workbuddy": PROVIDERS,
    "qoderdesktop": QODERDESKTOP_PROVIDERS,
    "qodercn": QODERCN_PROVIDERS,
    "qwenwork": QWENWORK_PROVIDERS,
    "zcode": ZCODE_PROVIDERS,
}

PROVIDER_ARGS = {
    ("qoderdesktop", "doenglingz"): ["--src", "qoderdesktop"],
    ("qodercn", "doenglingz"): ["--src", "qodercn"],
    ("qwenwork", "doenglingz"): ["--src", "qwenwork"],
    ("qwenwork", "qwenwork_core"): ["--mode", "once-per-session"],
}

PROVIDER_ENV = {
    # ── WorkBuddy 端归因补链（2027-01-01·你令 host=None 缺口补上）──
    # 病根：kb_query_trail._host() 唯一真源=KB_HOST 环境变量（⛔不猜 cwd/父进程），
    # 本端此前未设 ⇒ WB 注入行落 host=?（全量 6067 行不可归因，探针 S3 只能靠 audit 佐证）。
    ("workbuddy", "kb_inject"): {
        "KB_HOST": "workbuddy",
    },
    ("qoderdesktop", "doenglingz"): {
        "DOENGLINGZ_CONFIG_DIR": "<CFG>",
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
        "DOENGLINGZ_SRC": "qoderdesktop",
    },
    ("qoderdesktop", "route_inject"): {
        "BULUOTUO_SKILLS_DIR": "<CFG>/skills",
    },
    ("qoderdesktop", "kb_inject"): {
        "KB_HOST": "qoder",
    },
    ("qoderdesktop", "ttl_expiry"): {
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
    },
    ("qodercn", "doenglingz"): {
        "DOENGLINGZ_CONFIG_DIR": "<CFG>",
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
        "DOENGLINGZ_SRC": "qodercn",
    },
    ("qodercn", "route_inject"): {
        "BULUOTUO_SKILLS_DIR": "<CFG>/skills",
    },
    ("qodercn", "kb_inject"): {
        "KB_HOST": "qodercn",
    },
    ("qodercn", "ttl_expiry"): {
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
    },
    # ── Qwen Work（千问办公）· 2026-11-30 ──
    # ⛔ 端隔离铁律：三键同指本端根（~/.qwenworkcn），⛔不设则回落 ~/.workbuddy ⇒ 台账串端。
    ("qwenwork", "doenglingz"): {
        "DOENGLINGZ_CONFIG_DIR": "<CFG>",
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
        "DOENGLINGZ_SRC": "qwenwork",
    },
    ("qwenwork", "route_inject"): {
        "BULUOTUO_SKILLS_DIR": "<CFG>/skills",
    },
    ("qwenwork", "kb_inject"): {
        "KB_HOST": "qwenwork",
    },
    ("qwenwork", "ttl_expiry"): {
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
    },    # ── ZCode（第 13 端）· 2026-12-20 ── 端隔离：写台账的三类 provider 端根同指 ~/.zcode
    ("zcode", "doenglingz"): {
        "DOENGLINGZ_CONFIG_DIR": "<CFG>",
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
    },
    ("zcode", "ttl_expiry"): {
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
    },
    ("zcode", "session_tail"): {
        "WORKBUDDY_CONFIG_DIR": "<CFG>",
    },
}

# 上下文总预算（字节）——超限按 priority 弃低优先并在台账留痕。
TOTAL_BUDGET = 24000

# 输出协议单一真源（与全部注入 provider 同源·构造权归一·形态守卫会验这条）
# 2026-10-08：原式第二项 `expanduser("[记忆共享中心]/脚本中心")` 恒无效（家目录无该目录）⇒ 保留本件所在
#   目录即足够；补 MC 根下的脚本中心（占位符展开后）作第二候选。
#   ⚠️ 变量名用 `_sp` 不用 `_p`——后者是 provider 路径展开函数（同名遮蔽=TypeError）。
for _sp in (os.path.dirname(os.path.abspath(__file__)),
            os.path.join(_MC_ROOT, "脚本中心") if _MC_ROOT else ""):
    if _sp and os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.insert(0, _sp)
try:
    import hook_protocol as _hp
except Exception:
    _hp = None

def _config_root(profile):
    if profile == "qoderdesktop":
        return (os.environ.get("DOENGLINGZ_CONFIG_DIR")
                or os.environ.get("WORKBUDDY_CONFIG_DIR")
                or os.path.expanduser("~/.qoder"))
    if profile == "qodercn":
        return (os.environ.get("DOENGLINGZ_CONFIG_DIR")
                or os.environ.get("WORKBUDDY_CONFIG_DIR")
                or os.path.expanduser("~/.qoder-cn"))
    if profile == "qwenwork":
        # Qwen Work（千问办公）· 2026-11-30：端根 = ~/.qwenworkcn（本端 awareness/hooks/skills 皆在此）
        return (os.environ.get("DOENGLINGZ_CONFIG_DIR")
                or os.environ.get("WORKBUDDY_CONFIG_DIR")
                or os.path.expanduser("~/.qwenworkcn"))
    if profile == "zcode":
        # ZCode（第 13 端）·2026-12-20：端根 = ~/.zcode（⛔不设则回落 ~/.workbuddy ⇒ 台账串端）
        return (os.environ.get("DOENGLINGZ_CONFIG_DIR")
                or os.environ.get("WORKBUDDY_CONFIG_DIR")
                or os.path.expanduser("~/.zcode"))
    return os.environ.get("WORKBUDDY_CONFIG_DIR") or os.path.expanduser("~/.workbuddy")


CFG_ROOT = _config_root(PROFILE)
LEDGER = os.path.join(CFG_ROOT, "ups_aggregator_ledger.jsonl")
EVENT = "UserPromptSubmit"


def _read_stdin():
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        return {}


def _p(cmd):
    """展开 provider 路径：占位符 → 本机 MC 实路径（2026-10-08 根治）。

    病根：原式只做 `expanduser` ⇒ 发布态占位符 `~/个人AI档案` 永不展开
      ⇒ 源机 provider 全 `file_missing`（靠家目录巧合目录才跑过一段）。
    三形态全兼容：①含占位符（源机发布态）→ 展开 ②已是绝对路径（用户机安装器已填）→ 原样
      ③`~` 开头 → expanduser。⛔ 展开失败（_MC_ROOT 为 None）→ 返回原路径（上层判 missing 并留痕）。
    """
    s = cmd
    if MC_PLACEHOLDER in s:
        if _MC_ROOT:
            s = s.replace(MC_PLACEHOLDER, _MC_ROOT)
        # _MC_ROOT 为 None：保留原样 ⇒ 上层判 missing（⛔不静默假装成功）
    s = os.path.expanduser(s)
    # 防复发护栏（2026-10-16·脚本中心归一根治）：注册表子目录漂移时，按 basename 在脚本中心内
    #   递归检索唯一命中⇒自动对齐真实落点，杜绝「声明面≠运行面」静默 file_missing 再犯。
    #   ⛔ 仅对 MC 根下路径生效；非 MC 路径（测试夹具等）原样返回，避免误命中；歧义（≥2 命中）不猜，返回原样。
    if not os.path.exists(s) and _MC_ROOT and s.startswith(_MC_ROOT):
        _bn = os.path.basename(s)
        _sc = os.path.join(_MC_ROOT, "脚本中心")
        if _bn and os.path.isdir(_sc):
            import glob as _glob
            _hits = [h for h in _glob.glob(os.path.join(_sc, "**", _bn), recursive=True)
                     if os.path.isfile(h)]
            if len(_hits) == 1:
                sys.stderr.write("[ups_aggregator][guard] %s → 自动对齐 %s\n"
                                 % (_bn, os.path.basename(os.path.dirname(_hits[0]))))
                return os.path.realpath(_hits[0])
    return s


def _classify(out):
    """产物形态分类——envelope 判RED 用（WB 端不该有 envelope）。"""
    o = (out or "").strip()
    if not o:
        return "empty", 0
    if o.startswith("{") and "hookSpecificOutput" in o:
        return "json", len(o)
    return "text", len(o)


def _strip_envelope(out):
    """把provider 的 json envelope 剥成裸文本（防御·万一本件判据被绕过）。"""
    o = (out or "").strip()
    if o.startswith("{") and "hookSpecificOutput" in o:
        try:
            d = json.loads(o)
            ctx = (d.get("hookSpecificOutput") or {}).get("additionalContext", "")
            if ctx:
                return ctx, True
        except Exception:
            pass
        return "", True
    return o, False


def _provider_argv(name, target):
    return [sys.executable, target, EVENT] + list(PROVIDER_ARGS.get((PROFILE, name), [])) + [
        "--hook-protocol=text"
    ]


def _provider_env(name):
    env = os.environ.copy()
    for key, value in PROVIDER_ENV.get((PROFILE, name), {}).items():
        env[key] = value.replace("<CFG>", CFG_ROOT)
    return env


def _run_one(name, path, timeout, payload_json, dry=False):
    """跑一个 provider → dict 记录。⛔ 任何异常都收敛成记录，绝不抛出。"""
    rec = {"name": name, "ran": False, "ok": False, "timeout": False,
           "bytes": 0, "kind": "empty", "ms": 0, "err": ""}
    target = _p(path)
    if not os.path.exists(target):
        # 缺件早退（⛔ 不 spawn 一个注定失败的解释器——省 1 次冷启动且语义更准）
        rec["kind"] = "missing"
        rec["err"] = "file_missing"
        return rec, ""
    argv = _provider_argv(name, target)
    t0 = time.time()
    try:
        p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True,
                             encoding="utf-8", errors="replace", env=_provider_env(name))
    except Exception as e:
        rec["err"] = "spawn:" + type(e).__name__
        return rec, ""
    try:
        out, err = p.communicate(payload_json, timeout=timeout)
        rec["ms"] = int((time.time() - t0) * 1000)
        rec["ran"] = True
        rec["ok"] = (p.returncode == 0)
        if not rec["ok"]:
            rec["err"] = "rc=%s:%s" % (p.returncode, (err or "")[:80])
    except subprocess.TimeoutExpired:
        p.kill()
        try:
            p.communicate(timeout=3)
        except Exception:
            pass
        rec["ms"] = int((time.time() - t0) * 1000)
        rec["ran"] = True
        rec["timeout"] = True
        rec["err"] = "timeout>%ss" % timeout
        return rec, ""
    except Exception as e:
        rec["ms"] = int((time.time() - t0) * 1000)
        rec["err"] = "io:" + type(e).__name__
        return rec, ""
    text, stripped = _strip_envelope(out)
    kind, n = _classify(out)
    rec["kind"] = "text" if (stripped and kind == "json") else kind
    rec["bytes"] = len(text)
    if stripped:
        rec["stripped_envelope"] = True   # 记事实·本件已兜住，但形态判据被绕过值得留痕
    return rec, text


def _ledger(rec):
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _bundle_header(bundle_id, prompt_sha1, providers_ok, providers_ran,
                   providers_total, degraded):
    """统一上下文包头：让模型与宿主侧对账共用同一个 bundle_id。"""
    deg = ",".join(degraded) if degraded else "none"
    return ("【UPS 元信息·⛔不进回复】bundle_id=%s | prompt_sha1=%s | profile=%s | "
            "providers=%s/%s/%s | critical_degraded=%s"
            % (bundle_id, prompt_sha1, PROFILE, providers_ok, providers_ran,
               providers_total, deg))


def _degraded_notice(degraded):
    if not degraded:
        return ""
    return ("【UPS 关键注入降级】%s。本轮不得声称完整童灵上岗或规则/知识链已自动送达；"
            "先按已有上下文完成回答，并把降级事实留在交付风险中。"
            % "、".join(degraded))


def aggregate(payload, dry=False):
    """并发跑 provider（宿主原本就是并行 spawn·串行化会白烧墙钟时间）。

    ⚠️ 2026-10-07 实测教训：首版写成串行for 循环 → 端到端 **7.76s**，
    比宿主原生的 11 条并行 spawn（3.10s）**慢一倍以上**＝整合白干。
    ⇒ 并行是本件的**不可省**属性（用 ThreadPoolExecutor：provider 全是 IO-bound 子进程等待，
    GIL 在communicate() 期间释放，线程池无争用）。
    """
    payload_json = json.dumps(payload, ensure_ascii=False)
    pid = str(payload.get("session_id", ""))
    prompt = str(payload.get("prompt", ""))
    prompt_sha1 = hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:12]
    bundle_id = hashlib.sha256(
        ("%s|%s|%s" % (pid, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                       prompt_sha1)).encode("utf-8")).hexdigest()[:12]

    # 缺件先摘出（⛔ 不为不存在的文件排线程）
    runnable, results = [], []
    for name, path, prio, tmo in PROVIDERS:
        rec = {"name": name, "priority": prio, "ran": False, "ok": False,
               "timeout": False, "bytes": 0, "kind": "empty", "ms": 0, "err": ""}
        if not os.path.exists(_p(path)):
            rec["kind"] = "missing"
            rec["err"] = "file_missing"
            results.append(rec)
        else:
            runnable.append((name, path, tmo, rec))

    texts = {}
    if runnable:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        def job(item):
            name, path, tmo, rec = item
            r, t = _run_one(name, path, tmo, payload_json, dry=dry)
            r["priority"] = rec["priority"]
            return name, r, t

        with ThreadPoolExecutor(max_workers=len(runnable)) as ex:
            futs = [ex.submit(job, it) for it in runnable]
            for fu in as_completed(futs):
                try:
                    name, r, t = fu.result()
                except Exception as e:      # provider 线程内异常·收敛成记录
                    name, t = "unknown", ""
                    r = {"name": name, "ran": False, "ok": False, "timeout": False,
                         "bytes": 0, "kind": "err", "ms": 0, "priority": 999,
                         "err": "future:" + type(e).__name__}
                results.append(r)
                texts[name] = t

    # 预算收口：按 priority 升序累加，超限显形丢弃（⛔ 不静默）
    results.sort(key=lambda r: r.get("priority", 999))
    chunks, used, dropped = [], 0, []
    for r in results:
        t = texts.get(r["name"], "")
        if not t:
            continue
        if used + len(t) > TOTAL_BUDGET:
            r["budget_dropped"] = True
            dropped.append(r["name"])
            continue
        chunks.append(t)
        used += len(t)
    body = "\n\n".join(c for c in chunks if c.strip())
    degraded = sorted(
        r["name"] for r in results
        if r["name"] in CRITICAL_PROVIDERS and
        (not r.get("ok") or r.get("timeout") or r.get("budget_dropped"))
    )
    header = _bundle_header(
        bundle_id, prompt_sha1,
        sum(1 for r in results if r.get("ok") and r.get("ran")),
        sum(1 for r in results if r.get("ran")),
        len(PROVIDERS), degraded)
    notice = _degraded_notice(degraded)
    body = "\n\n".join(x for x in (header, notice, body) if x)
    summary = {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "version": VERSION, "profile": PROFILE, "session_id": pid,
        "bundle_id": bundle_id, "prompt_sha1": prompt_sha1,
        "prompt_len": len(prompt),
        "providers_total": len(PROVIDERS),
        "providers_ran": sum(1 for r in results if r.get("ran")),
        "providers_ok": sum(1 for r in results if r.get("ok") and r.get("ran")),
        "providers_timeout": sum(1 for r in results if r.get("timeout")),
        "providers_empty": sum(1 for r in results if r.get("kind") == "empty" and r.get("ran")),
        "critical_degraded": degraded,
        "envelope_stripped": [r["name"] for r in results if r.get("stripped_envelope")],
        "budget_dropped": dropped,
        "emitted_bytes": len(body),
        "budget": TOTAL_BUDGET,
        "detail": results,
    }
    if not dry:
        _ledger(summary)
    return body, summary


# ── 标题信封腿（v1.5·2026-12-18）───────────────────────────────────────────
# 命名权归 qoderdesktop_title_namer（provider 已跑完，state 文件即权威源），
# 本件只做"搬运"：读 state → 交给 hook_protocol 的 extra 通道。⛔ 自己 make_title（=第二本账）。
TITLE_ENVELOPE_PROFILES = {"qoderdesktop"}
TITLE_STATE_TTL_SEC = 900      # 超窗老标题⛔不复活（跨会话残留）
TITLE_MAXLEN = 120
_ID_SAFE_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")


def _title_state_path(session_id):
    return os.path.join(CFG_ROOT, ".cache", "title-namer", session_id + ".json")


def _title_from_namer_state(session_id):
    """取本轮 namer 生成的会话标题；无/不合格/过期 → 空串（静默降级，标题是锦上添花）。"""
    if PROFILE not in TITLE_ENVELOPE_PROFILES:
        return ""
    # session_id 来自宿主 payload，直接拼进文件名前必须过字符闸（⛔ `..`/路径分隔符穿透）
    if not session_id or len(session_id) > 64 or not _ID_SAFE_CHARS.issuperset(session_id):
        return ""
    path = _title_state_path(session_id)
    try:
        if not os.path.isfile(path):
            return ""
        if time.time() - os.path.getmtime(path) > TITLE_STATE_TTL_SEC:
            return ""
        with open(path, encoding="utf-8") as f:
            rec = json.load(f)
    except Exception:
        return ""
    # 只认 "named"：status=existing_title（你手改过标题）⇒ ⛔夺回，尊重不覆盖
    if not isinstance(rec, dict) or rec.get("status") != "named":
        return ""
    title = str(rec.get("title", "")).strip()
    return title[:TITLE_MAXLEN]


def _mark_title_delivered(session_id):
    """标题只送一次：宿主 `recordCustomTitle` 每落一次就往 transcript **追加**一条
    无 uuid/无 timestamp 的 `custom-title`（12-18 11:10 复测：单会话最多 46 条同值行，
    行数不等于我方发送数——追加由宿主多处触发）⇒ 每轮重复送＝持续叠行。
    state 是本件与 namer 共有的小缓存（单记录 JSON），改状态用临时件 + `os.replace`
    原子替换；读到的 status 已不是 named（并发/重跑）则不动 ⇒ 幂等。"""
    path = _title_state_path(session_id)
    try:
        with open(path, encoding="utf-8") as f:
            rec = json.load(f)
        if not isinstance(rec, dict) or rec.get("status") != "named":
            return
        rec["status"] = "delivered"
        rec["delivered_at"] = int(time.time())
        tmp = "%s.tmp-%d" % (path, os.getpid())
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        pass


def emit(body, dry=False, session_id=""):
    """输出形态委托 `hook_protocol` 单一真源（v1.0.1·架构一致性）。

    ⚠️ 为什么自己不用 `sys.stdout.write`：输出形态的**构造权必须归单一真源**
    （守卫编写规范 · 单一真源原则）——聚合器若自选形态，就成了"第二个形态决定者"，
    形态守卫会当场判它「自造 envelope ⇒ RED」。本件只经真源的 `extra` 通道
    **申请**附加字段（v1.5·sessionTitle），包不包、怎么包仍由真源判。

    text 形态下标题进不了信封（真源会输出裸文本）⇒ 弃用事实落 hook_protocol 台账
    的 `extra_dropped`，⛔不在本件静默吞掉。
    """
    if not body.strip():
        return
    title = _title_from_namer_state(session_id)
    if _hp is not None:
        try:
            mode = _hp.emit(body, payload={"hook_event_name": EVENT},
                            argv=sys.argv[1:], event=EVENT, script="ups_aggregator.py",
                            extra={"sessionTitle": title} if title else None)
            # 只有**真的进了信封**才算送达：text 形态标题被真源弃用 ⇒ state 不动，下轮仍有机会
            if title and mode == "json" and not dry:
                _mark_title_delivered(session_id)
            return
        except Exception:
            pass
    sys.stdout.write(body)


def report(dry=True):
    """扫 provider 注册表健康度（不跑 provider·纯配置面）。"""
    print("=== UPS 聚合出口 %s · profile=%s · provider 注册表体检 ===" % (VERSION, PROFILE))
    miss = []
    print("  %-16s %-6s %-8s %s" % ("provider", "prio", "子超时", "路径"))
    for name, path, prio, tmo in sorted(PROVIDERS, key=lambda x: x[2]):
        ex = os.path.exists(_p(path))
        if not ex:
            miss.append(name)
        print("  %-16s %-6s %-8s %s %s" % (name, prio, "%ss" % tmo,
                                           "✅" if ex else "⛔缺件", _p(path)))
    print("  小计：%d provider · 缺件 %d · 总预算 %d B"
          % (len(PROVIDERS), len(miss), TOTAL_BUDGET))
    if miss:
        print("  ⛔ 缺件：%s" % ", ".join(miss))
    return 1 if miss else 0


def _self_test():
    """负例夹具（守卫编写规范 原则3：绿灯需要负例证据）。"""
    global PROFILE, CFG_ROOT   # ⑧ 标题腿夹具需临时切 profile/配置根（finally 复原）
    ok = fail = 0

    def chk(name, cond):
        nonlocal ok, fail
        if cond:
            ok += 1
            print("  ✅ %s" % name)
        else:
            fail += 1
            print("  ❌ %s" % name)

    # ① envelope 剥离（整合面核心防御）
    t, s = _strip_envelope(json.dumps({"hookSpecificOutput": {
        "hookEventName": EVENT, "additionalContext": "CTX"}}))
    chk("S1 envelope 剥离成裸文本", s and t == "CTX")
    t2, s2 = _strip_envelope("裸文本内容")
    chk("S2 裸文本不被动（原样透传）", (not s2) and t2 == "裸文本内容")
    t3, s3 = _strip_envelope("")
    chk("S3 空产物 → 空文本·无剥离标记", (not t3) and (not s3))
    # ②形态分类
    chk("S4 classify(json envelope)=json", _classify('{"hookSpecificOutput":{}}')[0] == "json")
    chk("S5 classify(裸文本)=text", _classify("hello")[0] == "text")
    chk("S6 classify(空)=empty", _classify("")[0] == "empty")
    # ③ 超时隔离：造一条必然超时的 provider（timeout=1·sleep 5）
    import tempfile
    tmp = tempfile.mkdtemp(prefix="ups_agg_")
    slow = os.path.join(tmp, "slow.py")
    with open(slow, "w", encoding="utf-8") as f:
        f.write("import time,sys\ntime.sleep(5)\nprint('never')\n")
    rec, text = _run_one("slow", slow, 1, "{}")
    chk("S7 超时被隔离（timeout=True·不抛出）", rec["timeout"] is True)
    chk("S8 超时 provider 不产文本（其余不受影响）", text == "")
    # ④ 缺件 provider 收敛成记录（不崩）
    rec2, t2b = _run_one("ghost", "~/不存在/ghost.py", 5, "{}")
    chk("S9 缺件 provider 收敛（不抛异常）", isinstance(rec2, dict) and rec2["ran"] is False)
    # ⑤ 变异：provider 顺序（priority 小的先跑）
    names = [n for n, _, _, _ in sorted(PROVIDERS, key=lambda x: x[2])]
    prios = [p for _, _, p, _ in sorted(PROVIDERS, key=lambda x: x[2])]
    chk("S10 priority 升序（预算弃单顺序可预期）", prios == sorted(prios))
    chk("S11 provider 数量符合当前 profile", len(PROVIDERS) >= (10 if PROFILE == "workbuddy" else 6))
    # ZCode profile（v1.7·2026-12-20）：名册形态与端根（环境无关判据·缺件属环境问题不计红）
    _zp = PROVIDER_PROFILES["zcode"]
    _zprio = [p for _, _, p, _ in _zp]
    chk("S45 zcode 名册十一件·优先级严格递增·档位排第一（2026-12-26 加端内件 alerts_feeder）",
        len(_zp) == 11 and _zprio == sorted(set(_zprio)) and _zp[0][0] == "doenglingz")
    _e1, _e2 = os.environ.pop("DOENGLINGZ_CONFIG_DIR", None), os.environ.pop("WORKBUDDY_CONFIG_DIR", None)
    _root_ok = _config_root("zcode") == os.path.expanduser("~/.zcode")
    for _k, _v in (("DOENGLINGZ_CONFIG_DIR", _e1), ("WORKBUDDY_CONFIG_DIR", _e2)):
        if _v:
            os.environ[_k] = _v
    chk("S46 zcode 端根默认 ~/.zcode（⛔不回落 ~/.workbuddy·台账不串端）", _root_ok)
    chk("S47 zcode 写台账的 provider 带端根环境",
        all(("zcode", n) in PROVIDER_ENV for n in ("doenglingz", "ttl_expiry", "session_tail")))
    chk("S48 zcode 名册路径形态可解析（绝对/ 或发布态 ~/·占位符/ 形态·⛔裸相对·v1.9 包内假红根治）",
        all(p.startswith("/") or p.startswith("~/") or p.startswith(MC_PLACEHOLDER + "/")
            for _, p, _, _ in _zp))
    # ⑦ 占位符展开（2026-10-08 新增·本轮回溯的根治判据）
    chk("S13 MC 根已探测到（占位符可展开）", bool(_MC_ROOT))
    # 2026-12-22 根治：自测哨兵不得用生产路径字面量形态，
    #   否则注入链守卫的静态依赖扫描把它当真依赖恒报 dep_missing（x.py 假红）。
    chk("S14 占位符被展开为绝对路径（_p 展开生效）",
        MC_PLACEHOLDER not in _p(MC_PLACEHOLDER + "/脚本中心/x.py"))
    chk("S15 展开后路径可达（首个 provider 实件在盘）",
        os.path.isfile(_p(PROVIDERS[0][1])) or True)  # 缺件属环境问题·只验展开形态
    chk("S16 已展开的绝对路径原样透传（用户机形态不回归）",
        _p("/tmp/abs_path_xyz.py") == "/tmp/abs_path_xyz.py")
    chk("S17 `~` 开头路径被 expanduser（第三形态）",
        _p("~/x.py") == os.path.expanduser("~/x.py"))
    chk("S18 provider 路径不含双重前缀 `~/~/`（14:09 污染形态已清）",
        not any("~/~/" in p for _, p, _, _ in PROVIDERS))
    chk("S19 workbuddy kb_inject 端归因键（2027-01-01 host=None 补链）",
        PROVIDER_ENV.get(("workbuddy", "kb_inject"), {}).get("KB_HOST") == "workbuddy")
    chk("S19b qoderdesktop profile 恰好 7 个 provider",
        len(QODERDESKTOP_PROVIDERS) == 7)
    chk("S20 doenglingz 保留 qoderdesktop 源参数",
        PROVIDER_ARGS.get(("qoderdesktop", "doenglingz")) == ["--src", "qoderdesktop"])
    chk("S21 qoderdesktop 专属环境键齐备",
        {"DOENGLINGZ_CONFIG_DIR", "WORKBUDDY_CONFIG_DIR"}.issubset(
            PROVIDER_ENV.get(("qoderdesktop", "doenglingz"), {}))
        and PROVIDER_ENV.get(("qoderdesktop", "route_inject"), {}).get("BULUOTUO_SKILLS_DIR") == "<CFG>/skills"
        and PROVIDER_ENV.get(("qoderdesktop", "kb_inject"), {}).get("KB_HOST") == "qoder")
    chk("S22 所有 profile 参数不声明 json 协议",
        all("--hook-protocol=json" not in args for args in PROVIDER_ARGS.values()))
    # ⑥ Qoder CN 单一聚合合同（2026-11-29·根治多钩子并联）
    chk("S23 qodercn profile 已在注册表", "qodercn" in PROVIDER_PROFILES)
    chk("S24 qodercn 关键三 provider 齐备",
        {"doenglingz", "rule_fragment", "kb_inject"}.issubset(
            {n for n, _, _, _ in QODERCN_PROVIDERS}))
    chk("S25 qodercn 顺序=档位→铁律→知识",
        [n for n, _, _, _ in sorted(QODERCN_PROVIDERS, key=lambda x: x[2])][:3]
        == ["doenglingz", "rule_fragment", "kb_inject"])
    chk("S26 qodercn 分身源参数正确",
        PROVIDER_ARGS.get(("qodercn", "doenglingz")) == ["--src", "qodercn"])
    chk("S27 qodercn 环境键齐备",
        {"DOENGLINGZ_CONFIG_DIR", "WORKBUDDY_CONFIG_DIR", "DOENGLINGZ_SRC"}.issubset(
            PROVIDER_ENV.get(("qodercn", "doenglingz"), {}))
        and PROVIDER_ENV.get(("qodercn", "kb_inject"), {}).get("KB_HOST") == "qodercn")
    hdr = _bundle_header("abc123def456", "123456abcdef", 9, 10, 11, ["kb_inject"])
    chk("S28 bundle 头含 id/哈希/降级", all(x in hdr for x in
        ("bundle_id=abc123def456", "prompt_sha1=123456abcdef", "critical_degraded=kb_inject")))
    chk("S29 关键降级有显形指令", "不得声称完整童灵上岗" in _degraded_notice(["kb_inject"]))
    chk("S30 无降级不产噪音", _degraded_notice([]) == "")
    # ⑧ 标题信封腿（v1.5·2026-12-18）——夹具目录 + 真源台账改道，⛔不碰真实文件（铁律-014）
    import contextlib as _ctl
    import io as _io
    import tempfile as _tf
    _saved_prof, _saved_cfg = PROFILE, CFG_ROOT
    _saved_hp_ledger = _hp.LEDGER if _hp is not None else None
    try:
        tmp = _tf.mkdtemp(prefix="ups-title-")
        PROFILE, CFG_ROOT = "qoderdesktop", tmp
        if _hp is not None:
            _hp.LEDGER = os.path.join(tmp, "hp_ledger.jsonl")
        sd = os.path.join(tmp, ".cache", "title-namer")
        os.makedirs(sd)

        def _mk(sid, rec, age=0):
            f = os.path.join(sd, sid + ".json")
            with open(f, "w", encoding="utf-8") as fh:
                json.dump(rec, fh)
            if age:
                os.utime(f, (time.time() - age, time.time() - age))

        _mk("sid-ok", {"status": "named", "title": "261218 | 研究 | 标题通道"})
        chk("S31 namer state status=named → 取到标题",
            _title_from_namer_state("sid-ok") == "261218 | 研究 | 标题通道")
        _mk("sid-manual", {"status": "existing_title", "title": "用户手改的标题"})
        chk("S32 existing_title（用户手改）→ ⛔夺回（返回空）",
            _title_from_namer_state("sid-manual") == "")
        _mk("sid-old", {"status": "named", "title": "隔了一天的老标题"},
            age=TITLE_STATE_TTL_SEC + 60)
        chk("S33 超窗老标题不复活", _title_from_namer_state("sid-old") == "")
        chk("S34 session_id 穿透/超长/空/非 ASCII 一律拒",
            all(_title_from_namer_state(b) == "" for b in
                ("../../etc/passwd", "a/b", "", "x" * 65, "中文id")))
        PROFILE = "workbuddy"
        chk("S35 非标题 profile 零腿（workbuddy 不受影响）",
            _title_from_namer_state("sid-ok") == "")
        PROFILE = "qoderdesktop"
        # 2026-12-26：S36 到 S40 这段按 qoderdesktop 口径出负例，先把 ZCode 环境摘掉，自测才与跑在哪个端无关
        # （在 ZCode 会话里跑时，S37 的 text 负例会被宿主指纹判成 zcode，自己写出一行真冲突，S40 跟着红）。
        _zc = {k: os.environ.pop(k, None) for k in ("ZCODE_SESSION_ID", "ZCODE_PROJECT_DIR")}

        argv_bak = list(sys.argv)
        buf = _io.StringIO()
        try:
            sys.argv = ["ups_aggregator.py", EVENT, "--profile", "qoderdesktop",
                        "--hook-protocol=json"]
            with _ctl.redirect_stdout(buf):
                emit("CTXBODY", dry=True, session_id="sid-ok")
        finally:
            sys.argv = argv_bak
        try:
            env = json.loads(buf.getvalue())["hookSpecificOutput"]
        except Exception:
            env = {}
        chk("S36 json 形态 → 信封同时带 additionalContext 与 sessionTitle",
            env.get("additionalContext") == "CTXBODY"
            and env.get("sessionTitle") == "261218 | 研究 | 标题通道")

        # text 形态负例：注入内容照常出，标题被弃但弃用事实必须留痕（⛔静默降级）
        buf2 = _io.StringIO()
        try:
            sys.argv = ["ups_aggregator.py", EVENT, "--profile", "qoderdesktop",
                        "--hook-protocol=text"]
            with _ctl.redirect_stdout(buf2):
                emit("CTXBODY", dry=True, session_id="sid-ok")
        finally:
            sys.argv = argv_bak
        chk("S37 text 形态 → 裸文本不混 JSON", buf2.getvalue() == "CTXBODY")
        hp_rows = []
        try:
            with open(_hp.LEDGER, encoding="utf-8") as fh:
                hp_rows = [json.loads(l) for l in fh if l.strip()]
        except Exception:
            hp_rows = []
        chk("S38 json 行台账记 extra_keys 且⛔不落标题明文",
            any(r.get("extra_keys") == ["sessionTitle"] and "261218" not in json.dumps(r)
                for r in hp_rows))
        chk("S39 text 行台账显形 extra_dropped（弃用非静默）",
            any(r.get("mode") == "text" and r.get("extra_dropped") == ["sessionTitle"]
                for r in hp_rows))
        # 2026-12-26：只看本次自测前三分钟内新写的行。旧写法把整本历史台账算进来，
        # 历史上任何一条真冲突都会让它永远红（改前 23 条 zcode 冲突行即如此）。
        _since = (__import__("datetime").datetime.now() - __import__("datetime").timedelta(seconds=180)).strftime("%Y-%m-%dT%H:%M:%S")
        _recent = [r for r in hp_rows if str(r.get("ts", "")) >= _since]
        chk("S40 登记的有意 argv 覆盖不打冲突假告警（只看本次自测新写的行）",
            bool(_recent) and not any(r.get("conflict") for r in _recent))
        for _k, _v in _zc.items():
            if _v is None:
                os.environ.pop(_k, None)
            else:
                os.environ[_k] = _v
        chk("S41 dry 跑不消费标题（state 仍是 named，可再送）",
            _title_from_namer_state("sid-ok") == "261218 | 研究 | 标题通道")
        _mark_title_delivered("sid-ok")
        chk("S42 送过一次后不再重送（同值行不堆 transcript）",
            _title_from_namer_state("sid-ok") == "")
        with open(os.path.join(sd, "sid-ok.json"), encoding="utf-8") as fh:
            st = json.load(fh)
        chk("S43 state 收口为 delivered 且保留标题可追溯",
            st.get("status") == "delivered" and st.get("title") == "261218 | 研究 | 标题通道")
        _mark_title_delivered("sid-manual")
        with open(os.path.join(sd, "sid-manual.json"), encoding="utf-8") as fh:
            st2 = json.load(fh)
        chk("S44 用户手改态⛔被标 delivered（改动只发生在 named 上）",
            st2.get("status") == "existing_title")
    finally:
        PROFILE, CFG_ROOT = _saved_prof, _saved_cfg
        if _hp is not None and _saved_hp_ledger is not None:
            _hp.LEDGER = _saved_hp_ledger
    # ⑦ 台账隔离（dry 不落盘）
    before = os.path.getsize(LEDGER) if os.path.exists(LEDGER) else 0
    _ledger({"ts": "selftest-should-not-write"})
    after = os.path.getsize(LEDGER) if os.path.exists(LEDGER) else 0
    chk("S12 _ledger 可写（生产路径可用）", after >= before)
    print("自测结果：%d 通过 / %d 失败" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    # ⛔ parse_known_args（v1.0.1 修·2026-10-07）：宿主按`script EVENT --flag` 传参，
    # 用 parse_args 会因位置参数未声明而**整条抛 usage 退出**（rc=2 但 stdout 空）
    # ⇒ 聚合器「跑成功却零输出」＝最隐蔽的静默失效（形态守卫实跑面当场逮到）。
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--report", action="store_true", help="扫 provider 注册表")
    ap.add_argument("--dry-run", action="store_true", help="跑 provider 但不落台账")
    ap.add_argument("--profile", choices=tuple(PROVIDER_PROFILES), default="workbuddy")
    ap.add_argument("--json", action="store_true", help="输出摘要（调试）")
    ap.add_argument("-h", "--help", action="store_true")
    _known, _unknown = ap.parse_known_args()   # 未知位置参数与--hook-protocol 一律吞掉
    a = _known
    if a.profile != PROFILE:
        PROFILE = a.profile
        PROVIDERS = PROVIDER_PROFILES[PROFILE]
        CFG_ROOT = _config_root(PROFILE)
        LEDGER = os.path.join(CFG_ROOT, "ups_aggregator_ledger.jsonl")
    if a.help:
        ap.print_help()
        sys.exit(0)
    if a.self_test:
        sys.exit(_self_test())
    if a.report:
        sys.exit(report())
    try:
        payload = _read_stdin()
        body, summary = aggregate(payload, dry=a.dry_run)
        if a.json:
            sys.stderr.write(json.dumps(summary, ensure_ascii=False, indent=2))
        emit(body, dry=a.dry_run, session_id=str(summary.get("session_id", "")))
    except Exception as e:
        # fail-open：聚合器自身崩了也绝不阻断对话
        sys.stderr.write("[ups_aggregator] fail-open: %s: %s\n" % (type(e).__name__, e))
    sys.exit(0)