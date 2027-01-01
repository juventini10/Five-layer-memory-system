#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""platform_adaptation_check.py v0.10.4 — 布洛陀脚本体系·平台接入率漂移校验（检测+自愈混合架构）
v0.10.4（2026-12-26·ZCode）：Stop 19 条直挂收敛为 `stop_hook_aggregator.py --profile zcode` 一条；`--src zcode` 的
  Stop 承载面从该聚合器 ZCODE_PROVIDERS 名册反推（脚本 basename·⛔不硬编码），避免共享分母里 7 件 Stop 被判假红。
v0.10.3（2026-12-20·ZCode 第 13 端）：UserPromptSubmit 10 条直挂收敛为 `ups_aggregator.py --profile zcode` 一条；
  `--src zcode` 的承载面从聚合器 ZCODE_PROVIDERS 名册反推（同 qodercn/qwenwork 先例·⛔不硬编码），避免聚合拓扑假红。
v0.10.2（2026-11-30·Qwen Work 第 22 端·C0013「登记四件齐做」第 4 件「回流」）：
新增 `--src qwenwork` 机械腿——读 `~/.qwenworkcn/settings.json` 实盘 ＋ `ups_aggregator.py`
QWENWORK_PROVIDERS 名册反推承载面（⛔不硬编码·防成第二本账）⇒ 真盘 5/13 无漂移；
矩阵第 18 列「Qwen Work 🐙」同步建齐（表尾加列·21 行列数对齐 19 格）。
v0.10.1（2026-11-29·Qoder CN）：Stop 收敛为 `stop_hook_aggregator.py` 后，接入率检查补读
  `~/.qoder-cn/stop_hooks_registry.json` 花名册，按真实 provider 承载计分子，避免聚合拓扑假红。
v0.10.0（2026-11-29·Qoder CN）：UserPromptSubmit 收敛为 `ups_aggregator.py --profile qodercn`；
  接入率检查从 `QODERCN_PROVIDERS` 注册块派生共享 Hook 承载，避免把单一聚合拓扑误判成掉挂。
v0.9.9（2026-11-28·Qoder Desktop）：UserPromptSubmit 六路直挂已收拢为 `ups_aggregator.py --profile qoderdesktop`；
  接入率检查从聚合器 `QODERDESKTOP_PROVIDERS` 注册块派生五类共享 Hook 承载，避免把聚合拓扑误判成掉挂。
v0.9.8（2026-11-28·Qoder Desktop）：adapter/installer ID `qoderdesktop` 与本检查器历史 ID `qoder-desktop`
  在 CLI 入口归一，两者同读 `~/.qoder`；修复 `verify.sh --platform qoderdesktop` 直接透传导致的 argparse 拒绝。
  既有 adapter 目录、capability.platform、配置根和运行台账不变，⛔不做全局重命名。
v0.9.7（2026-11-17·Qoder Desktop·铁律注入静默失效根治轮）：四件同轮——
  ①HOOKS 补第 13 项 rule_fragment_inject.py：此前矩阵 §二·七 第 209 行有独立登记行、7 端已落地，
    却不在计数集内 ⇒ 任何端漏挂它本器结构性看不见（「12/12 无漂移」与「一个都没挂」读数相同）。
    转正依据蓝图卡 #BC0116 双门槛（≥2 端验证 + 宪法级注入链路），⛔不是为凑分母提前转正。
  ②全端写死分母改派生（zwork/minimaxcode/traecn 三处 `denominator = 12` 字面量 + zwork 两条消息串）：
    病形实测——转正后 minimaxcode 读数变「13/12」（分子>分母＝机器字段自己说谎），与①同族病只发生在自己腿上。
  ③WB Stop 聚合承载补认：旧实现按顶层命令子串匹配 ⇒ 聚合器承载的 7 件 Stop 全 ❌ ⇒ 既存 5/12 假红
    （C-206「登记表与实盘脱钩」同族）；改读 stop_hooks_registry.json，registry 不可读则 [WARN] 不 credit（⛔不假绿）。
    效果实证：workbuddy 由 [DRIFT] 5/12 → 实测 13/13（残余仅文档列待该端自跑 --fix）。
  ④分母口径规则/头部说明归正为「一律由 HOOKS 派生·⛔任何端写死数字」。
  验证：--src 全 12 端实跑 rc=0·无分子>分母读数·qoder-desktop 13/13 [OK]。
v0.9.6（2026-11-05·SSOT柱子拆解任务卡·模块1）：fix_ssot_rate 并发根治——原裸 read-modify-write
  无锁，两进程同跑 --fix 会丢更新/写半行（用例 40 轮实测 14 轮翻车）。修法：跨平台排它锁
  （fcntl+msvcrt 降级·有界重试 5s 超时即 fail-open 守 Hook 三纪律·对齐 search_kb .rebuild.lock）
  + tempfile/os.replace 原子写（chmod 保原权限·读者不见半行）；对外名 fix_ssot_rate 不变·调用方零改。
  （同时把自记标题行从滞后的 v0.9.4 归正到当前 v0.9.6，v0.9.5 已存在但当时未同步标题行）
v0.9.5（2026-10-25·Zwork·第 19 端）：新增 --src zwork 机械校验腿（皮叔令「要机械」——
  把 10-01 起挂账的「platform_adaptation_check zwork 键」收口）。本端=平台托管型软约束端，
  无 hook 注册面（capability.yaml 端声明 hooks_event/hook_stdout_inject/settings_json=false）
  ⇒ 12-Hook 分子=0 是「装不上」的平台边界如实读数，机械核验对象改为童灵包真接入承载：
  安装回执 verdict/missing + 组件 5 件在盘 + K2 标记对 4 + 执行准则节 + SOUL 锚 +
  切片新鲜度(src_hash) + W2 心跳 + 观测层 active + 无 hook 面(平台边界·出现即红)。
  对账 SSOT §二·七 Zwork 列（col 14）：接入率 0/12 + 端承载 +8（panel_snapshot v0.9.14 extra 同源）。

v0.9.4（2026-10-25·MiniMax Code·第 21 端）：新增 --src minimaxcode 机械校验腿。
  病形：SSOT §二·七 本端 12 项矩阵列 + 接入率**早已登记**（2026-10-23），但①校验覆盖段
  🟢机械校验名单无 minimaxcode ⇒ panel_snapshot 恒判「❔未登记」＝假红（同 Trae CN v1.8.15 族）；
  ②校验器无 --src minimaxcode ⇒ 本端接入率无机械腿，只能自核 ⇒ 「机械校验」标记无从谈起。
  修法：本端唯一真实挂载面（Plugin 包 hooks.json·本端无用户级 settings.json）直读 ⇒ 🟢 才诚实。
  ⛔ 母本 ~/.workbuddy/settings.json 不算本端挂载面（那是 WorkBuddy 运行时·本端 Plugin 不读它）
     ⇒ 原「rule_three_layer_guard ✅已挂（母本 Stop 链）」系假绿，本腿按 Plugin 实盘判。
v0.9.3（2026-10-25·ZCode）：title_namer 族别名特判第五例补齐——QCN 适配器名 `qodercn_title_namer.py`（矩阵行 L209 ✅ 09-20 实挂 record-only）同病：无特判→校验器 ❌→SSOT 登记同错 11/12→「无漂移」=三面一致地错；--src qoder-cn 补认（AutoClaw/LobsterAI/Trae Work 的 ❌ 系矩阵行明记真缺·不特判）。
v0.9.2（2026-10-25·ZCode）：title_namer 族别名特判第四例（前例 WBAI v1.3.179/QD v0.9.1）——ZCode 适配器名 `zcode_title_namer.py`（~/.zcode/cli/config.json UserPromptSubmit 实挂）不含 HOOKS 字面名「session_title_namer 族」→match_hooks 恒 ❌→面板 11/12 缺 1 假缺；--src zcode 分支按 HOOKS 注记补认，口径同 wbai/qoderdesktop。
v0.9（2026-10-12·CSK卡内部台账/15 A4'/A4''落地）：check_hermes 新增层1.5=审计账本主判据+import式同源诊断(不复刻候选·降级=纯审计账本)+对偶完整性自证+不可观子空间声明。

v0.7.1（2026-08-26·回滚 SSOT 动态解析·恢复硬编码清单）：
  - 回滚 v0.8 的 SSOT 表格动态解析（复杂表格格式导致解析错误）
  - 恢复 v0.7.1 的硬编码 HOOKS 清单（简洁可靠）
  - reply_format_guard.py 已从清单移除（2026-08-26 皮叔令"完全删除"）
  - 各平台实际接入情况由 check_* 函数直接读取配置文件/运行时文件检测
v0.9.1（2026-10-23·Qoder Desktop）：title_namer 族别名特判——适配器名 `qoderdesktop_title_namer.py` 不含 `session_title_namer` 字面串，按 HOOKS 注记补认，防「别名不匹配」被误判成「未接入」。
v0.7.1（2026-08-22）：check_dsh 分母口径对齐哲学文件——DSH_EXCLUDED 增 reply_format_guard.py
（皮叔 2026-08-13 决策·⛔合法停用排除分母·pre-step 预防式已覆盖·见 SSOT v1.3.14）·分母 12→11·
根治校验器口径≠文档产生的"分子巧合相等误报无漂移"（对齐 v1.3.14 DSH 11/11）。

挂为各平台 Hook（Stop/on_session_end）：每次会话结束校验实际挂载的 Hook 清单
vs §二·七 文档记录的接入率，报告 drift（文档≠事实）。

v0.6（2026-08-21）：新增 --fix 模式（C''方案·事件驱动drift修复）：
  - 低风险操作（自动执行）：实测接入率与SSOT文档不一致时，自动同步文档接入率行
  - 高风险操作（仅报告）：settings.json 缺失 Hook 时生成补挂建议，不自动修改配置
  - Hook 纪律：无论哪种情况，exit 0 放行，确保流程不中断

支持平台：
  --src workbuddy      读 ~/.workbuddy/settings.json（共享 Hook 清单·分母随 HOOKS 派生·SSOT §二·七 真相源）
  --src hermes         读 ~/.hermes/config.yaml plugins.enabled（跨工具中立·Hermes 以插件形态接入）
  --src qoder-desktop  读 ~/.qoder/settings.json hooks（Qoder Desktop·SessionStart/UserPromptSubmit/Stop）
  --src qoderdesktop   同 qoder-desktop 的安装包/适配器 ID 别名（入口归一，不改配置根）
  --src qoder-cn       读 ~/.qoder-cn/settings.json hooks（Qoder CN·crossend 适用）
  --src dsh            读 DSH 插件 src/index.js 实盘（STOP_GUARDS 数组 Stop 类 + pre-step 3 通道·
                       2026-08-22 v0.7 幽灵挂载根治：文档声称挂载↔插件实盘机械对账·DSH 走插件不走 settings.json）
  --src zcode          读 ~/.zcode/cli/config.json hooks.events 实盘（ZCode·2026-08-22 第13端接入·
                       配置文件形态 hooks.events.<Event> 与 CC 形态 hooks.<Event> 并存适配）
  --src autoclaw       读 ~/.openclaw-autoclaw/openclaw.json + route_autoclaw_patrol.sh 实盘
                       （AutoClaw·2026-08-22 第7端机械校验：patrol 守卫清单(11)+配置核心项+
                       注入插件实盘·分母 13 含 crossend——2026-07-28 AutoClaw workspace 指回 ~ 事故肇事方）

设计原则（失败默认放行，绝不破坏对话·守 Hook 三纪律）：
  - 解析异常 / 配置读不到 / 正则未命中 → 直接 exit 0
  - 无漂移 → 静默（仅写日志），不打断节奏
  - 有漂移 → stdout 告警一行 + 写日志（仍 exit 0，不拦截）
  - 任何未捕获异常 → exit 0

跨工具中立（脚本哲学 §二·五）：本脚本是公共设施，各工具 hook 只调用不拥有；
Hermes 端由 route-audit-hook（on_session_end）调用，WorkBuddy 由 Stop 钩子调用，
Qoder Desktop 由各工具自治调用（自治核对·单一写入权归你）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import re
import json
import argparse

# B埋点(v2.0·2026-09-03·童灵·补exit码埋点): 从"脚本开头Popen后台写日志(无exit码)"
# 改为"包装入口点在退出时写日志(含exit码)"——原设计在脚本开头写日志，无法知道最终exit码;
# v2.0用try/finally包装main()，捕获sys.exit的code，在所有退出点统一写日志(含exit码)。
# 手动侧自埋点·fail-open不阻塞。
def _guard_log_exit(rc):
    try:
        import subprocess as _sp
        _sp.Popen(["python3", os.path.expanduser("[记忆共享中心]/脚本中心/guard_invocation_logger.py"),
                   "--guard", "platform_adaptation_check",
                   "--source", os.environ.get("GUARD_TRIGGER_SOURCE", "hook_auto"),
                   "--exit", str(rc),
                   "--detail", "self-instrumented"],
                  stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    except Exception:
        pass
from datetime import datetime
# yaml 延迟导入（hermes 专用·2026-08-22 v0.7 修）：顶层导入在无 yaml 环境直接
# ModuleNotFoundError exit 1——违反"失败默认放行"设计原则（本机 python3 实测崩）

SETTINGS = os.path.expanduser("~/.workbuddy/settings.json")
WBAI_SETTINGS = os.path.expanduser("~/.workbuddy-ai/settings.json")
QODER_SETTINGS = os.path.expanduser("~/.qoder/settings.json")
QODERCN_SETTINGS = os.path.expanduser("~/.qoder-cn/settings.json")
HERMES_CONFIG = os.path.expanduser("~/.hermes/config.yaml")
ZCODE_CONFIG = os.path.expanduser("~/.zcode/cli/config.json")
AUTOCLAW_CONFIG = os.path.expanduser("~/.openclaw-autoclaw/openclaw.json")
AUTOCLAW_PATROL = os.path.expanduser(
    "[记忆共享中心]/脚本中心/route_autoclaw_patrol.sh"
)
# 2026-10-09 童灵根治：原指 脚本中心/route_autoclaw_patrol.sh（根目录扁平镜像，
#   10-06 15:13 清理后缺失·同步器只投影开发工具顶层不投影子目录故不会重建）→ 实体真源在子目录。
AUTOCLAW_INJECT_PLUGIN = os.path.expanduser(
    "~/.openclaw-autoclaw/extensions/buluotuo-route-inject/index.js"
)
LOBSTERAI_CONFIG = os.path.expanduser(
    "~/Library/Application Support/LobsterAI/openclaw/state/openclaw.json"
)  # LobsterAI 运行时配置（macOS 应用标准路径·非 ~/.lobsterai——2026-08-22 实测可读）
LOBSTERAI_PATROL = os.path.expanduser(
    "[记忆共享中心]/脚本中心/route_lobsterai_patrol.sh"
)
# 2026-10-09 童灵根治：根目录扁平镜像 10-06 清理后缺失 → 对齐 Skill路由引擎/scripts 实体。
LOBSTERAI_HOOKS_DIR = os.path.expanduser(
    "~/Library/Application Support/LobsterAI/openclaw/state/hooks"
)
TRAEWORK_PATROL = os.path.expanduser(
    "[记忆共享中心]/脚本中心/route_traework_patrol.sh"
)  # Trae Work 运行时接入源（2026-10-09 童灵根治：根目录扁平镜像 10-06 清理后缺失→对齐子目录实体；无 CC 式 hooks 平台边界·守卫全挂 patrol 拉模式·实盘可读）
DOUBAOWORK_PATROL = os.path.expanduser(
    "[记忆共享中心]/脚本中心/route_doubaowork_patrol.sh"
)  # 豆包办公运行时接入源（2026-10-09 童灵根治：根目录扁平镜像 10-06 清理后缺失→对齐子目录实体；无 hooks+无 session_memory 平台边界·patrol 拉模式·实盘可读）
DOUBAOWORK_HEARTBEAT = os.path.expanduser(
    "[记忆共享中心]/自定义层/待完成工作/路由家族/.patrol/last_run_doubaowork.ts"
)  # 豆包办公巡逻心跳（2026-10-09 童灵根治：原指 脚本中心/.patrol/ 与 patrol 实写位置不符→对齐 patrol line26/37 实写路径；执行证据·新鲜度≤60min）
DSH_PLUGIN = os.path.expanduser(os.environ.get(
    "BLT_DSH_PLUGIN",
    "~/开发/buluotuo-dsh/plugin/index.js"  # ratchet:allow-sibling
))  # DSH 插件真源（2026-11-19 根治：原指 开发工具/five-layer-memory/src/index.js＝CLI 旧世系源码，
    # 而 Desktop 端实际装载的是 ~/开发/buluotuo-dsh（Plugin Manager 安装的 buluotuo-dsh 包）——
    # 读数已漂移到不参与 Desktop 运行的旧副本；改指活体，仪器与实盘同面。
    # 2026-12-18 K8c：装载位可被 BLT_DSH_PLUGIN 覆盖（端用户机 DSH 装在别处）；
    # 作者布局字面仅作兼容探测——缺失即走 G4 的 [N/A] 不计缺分支，⛔不误判缺件。
SSOT = os.path.expanduser(
    # 2026-10-09 Trae CN 修：原指 脚本中心/布洛陀脚本架构设计哲学/04-跨端接入指南.md——
    # 该脚本中心镜像目录已缺失（读取恒失败→documented_rate 恒 None→对账静默跳过=假绿根因）。
    # 改指 canonical 真源（与 panel_snapshot.py 同款·与 04 frontmatter"SSOT 路径已同步指向本文件"声明一致）。
    "[记忆共享中心]/记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/04-跨端接入指南.md"
)
LOG = os.path.expanduser(
    "[记忆共享中心]/脚本中心/logs/platform_adaptation_check.log"
)
# 2026-10-25 MiniMax Code（第 21 端）机械校验腿：本端唯一真实挂载面。
# ⛔ 本端无用户级 settings.json（母本式「改 settings.json 追一条」路径不存在）⇒ 真相源=Plugin 包 hooks.json。
MINIMAX_PLUGIN_HOOKS = os.path.expanduser(
    "~/.minimax/plugins/bulutuo-guards/hooks/hooks.json"
)
# 本端 13 项共享分母清单（与其他端同口径：跨端同源共享件 12 + title_namer 族本端适配器 1）。
# 2026-11-17 Qoder Desktop 转正轮：补 rule_fragment_inject.py——本端 Plugin hooks.json 实测
#   已真挂（mac+win 两条命令条目），但旧清单不含它 ⇒ 本端分母静默少计 1 项（同族盲区）。
# ⛔ 排除三项不入分母：reply_format_guard（合法停用）/ l3_conclusion_guard（全端永久关闭）/
#   session_memory_quality_guard（N/A·Trae Work 专属·本端无 session_memory 数据结构）。
# title_namer 族本端适配器名 = minimaxcode_title_namer.py（对齐 zcode_title_namer / traecode_title_namer 先例）。
MINIMAX_ITEMS = (
    "crossend_guard.py", "route_inject_prompt.py", "route_miss_feeder.py",
    "kb_inject_prompt.py", "route_unknown_unknown.py", "audit_search_kb.py",
    "route_audit.py", "route_guard_audit.py", "feedback_detect.py",
    "rule_three_layer_guard.py", "card_id_guard.py", "rule_fragment_inject.py",
    "minimaxcode_title_namer.py",
)

# 2026-11-26 Antigravity 机械校验腿：官方 ~/.gemini/config/hooks.json（6事件 camelCase protojson）
# 经统一适配器 antigravity_hook_adapter.py 承载 13 项共享分母（含 antigravity_title_namer）。
ANTIGRAVITY_HOOKS_JSON = os.path.expanduser("~/.gemini/config/hooks.json")
ANTIGRAVITY_ADAPTER = os.path.expanduser(
    "[记忆共享中心]/脚本中心/antigravity_hook_adapter.py"
)
ANTIGRAVITY_ITEMS = (
    "crossend_guard.py", "route_inject_prompt.py", "route_miss_feeder.py",
    "kb_inject_prompt.py", "route_unknown_unknown.py", "audit_search_kb.py",
    "route_audit.py", "route_guard_audit.py", "feedback_detect.py",
    "rule_three_layer_guard.py", "card_id_guard.py", "rule_fragment_inject.py",
    "antigravity_title_namer.py",
)

# 2026-11-30 Qwen Work（千问办公）机械校验腿：~/.qwenworkcn/settings.json
# 本端为「UPS 聚合器单入口 + Stop 直挂 + SessionStart 端专属」三钩子形态：
#   UserPromptSubmit×1 → ups_aggregator.py --profile qwenwork --hook-protocol=text
#       （内部并发跑 11 组 provider·承载 4 件共享分母项）
#   Stop×1            → route_unknown_unknown.py（直挂）
#   SessionStart×1    → qwenwork_session_start_inject.py（端专属·非共享分母项）
# ⚠️ 承载件判定⛔不硬编码：从 ups_aggregator.py 的 QWENWORK_PROVIDERS 名册反推
#    （对齐 qoder_ups_carried 先例·防名册变更后成本端第二本账）。
# ⚠️ 关键差异（本端 runtime 源码实测·非外推）：本端多钩子 stdout 是**拼接**语义
#    （o.join("\n")）·与 WorkBuddy 的 envelope 同 key 覆盖语义不同 ⇒ 本端多钩子可共存。
QWENWORK_SETTINGS = os.path.expanduser("~/.qwenworkcn/settings.json")
QWENWORK_ITEMS = (
    # 共享分母 13 项·本端 items 口径与 HOOKS 对齐（⛔端适配器名特判见 qoder_ups_carried）
    "crossend_guard.py", "route_inject_prompt.py", "route_miss_feeder.py",
    "kb_inject_prompt.py", "route_unknown_unknown.py", "audit_search_kb.py",
    "route_audit.py", "route_guard_audit.py", "feedback_detect.py",
    "rule_three_layer_guard.py", "card_id_guard.py", "rule_fragment_inject.py",
    "session_title_namer 族",
)

# 13-Hook 清单（SSOT §二·七 真相源·分母统一为 13·含 crossend_guard·2026-08-26 你拍板 12
#   → 2026-09-12 起 11：l3_conclusion_guard 全端永久关闭移出清单，仿 reply_format_guard 全局移除先例
#   → 2026-10-09 起 12：session_title_namer 族转正
#   → 2026-11-17 起 13：rule_fragment_inject.py 转正（Qoder Desktop 铁律注入静默失效根治轮·
#     此前系矩阵第 209 行有独立登记行、7 端已落地并验证，却不在 HOOKS 计数集内
#     ⇒ 任何端漏挂它，本对账器结构性看不见=「12/12 无漂移」与「一个都没挂」读数相同。
#     转正依据 #BC0116 双门槛：①≥2 端落地并验证（实 7 端：WB 聚合承载/WBAI/QD/QCN/ZCode/TraeCN/MiniMax）
#     ②属宪法级必需链路（规则注入·与 route_inject/kb_inject 同族）））
# crossend_guard 定位：跨工具中立守卫（多工具共居家目录均需·非 Qoder 专属）
# 分母口径规则：分母一律由 HOOKS（含 crossend·现 13）派生，⛔任何端写死数字
#   ·🔴待支持计入分母·N/A排除分母（历史口径注：2026-08-26 拍板统一 12 → 09-12 起 11 → 10-09 起 12 → 11-17 起 13）
#   ⚠️各 check_* docstring 里的「分母=N」系该端立项当时的口径记录（含 2026-11-17 前的旧值），
#      权威读数只看代码 len()——2026-11-17 Qoder Desktop 治尺轮把全部写死分母改为派生，未逐端重写他人说明。
HOOKS = [
    ("crossend_guard.py", "SessionStart", True, "跨工具中立·多工具共居家目录均需·2026-08-26 你拍板统一分母"),
    ("route_inject_prompt.py", "UserPromptSubmit", True, ""),
    ("route_miss_feeder.py", "UserPromptSubmit", True, ""),
    ("kb_inject_prompt.py", "UserPromptSubmit", True, ""),
    ("route_unknown_unknown.py", "Stop", True, ""),
    ("audit_search_kb.py", "Stop", True, ""),
    ("route_audit.py", "Stop", True, ""),
    ("route_guard_audit.py", "Stop", True, ""),
    # reply_format_guard.py 已 ⛔合法停用（2026-08-26 皮叔令"完全删除"·替代方案=core-soul.md 常驻注入）
    # l3_conclusion_guard.py 已 ⛔永久关闭（2026-09-05 你令·2026-09-12 全端下线：Stop 正则误判污染回复=伪确定性类别错误，
    #   判据见 守卫编写规范 §3.4·扩「呈现格式禁拦律」）→ 移出分母，对齐 reply_format_guard 全局移除先例
    # ⚠️ 以上两行为历史注记非判据本体——禁设面机器真源=同目录 retired-hooks.json（§二·廿一
    #    法则1·check_retired() 每跑必核查）；新增退役：先写台账一行+04表一行，再回来删注释。
    ("feedback_detect.py", "Stop", True, ""),
    ("rule_three_layer_guard.py", "Stop", True, ""),
    ("card_id_guard.py", "Stop", True, "AI学习库立场卡编号防撞·hook 模式 exit 0 放行"),
    ("session_title_namer 族", "SessionStart/UserPromptSubmit/pre-step", True,
     "2026-10-09 自实验区转正（门槛①7端落地+你令）·各端适配器名:session_title_namer(WB)/dsh_title_namer(DSH)/traecode_title_namer(TraeCN)/qodercn_title_namer(QCN)/qoderdesktop_title_namer(QD)/zcode_title_namer(ZCode)/wbai_title_namer(WBAI)/buluotuo-session-title-hook(Hermes插件)·已落地端的分子计法由各端 check 函数按其适配器名特判（未特判端分子暂少计1·回写期口径）"),
    ("rule_fragment_inject.py", "UserPromptSubmit", True,
     "2026-11-17 转正（铁律段预注入硬墙·Solution A 2026-09-01 建）·WB/Qoder Desktop 端经 ups_aggregator "
     "provider `rule_fragment` 承载（台账留痕 ran/ok 实证·非顶层直挂）·MiniMax 端 Plugin 直挂·"
     "各端 🔴待支持（无 UserPromptSubmit 事件面）计入分母不排除"),
]

# 平台级合法停用（⛔排除分母·端特例版·对齐 reply_format 全局移除先例）：
# zcode：l3_conclusion_guard 2026-09-05 你令永久关闭（Stop 正则误判污染回复·伪确定性=反模式6/7
#   ——zcode_config_guard.py BASELINE 注释同源）——非"未接入"，是拍板停用→不计 zcode 分母
SRC_EXCLUDED = {
    # zcode 的 l3 端级排除已上收为全局（l3 于 2026-09-12 移出 HOOKS）→ 死配置清除
}


def log_line(msg):
    # 2026-10-27（G路径体检·Win 真机 T15/T16/V15 根因）：源机/CI 上 [记忆共享中心] 占位符未展开，
    #   原地落盘会在包内造出 [记忆共享中心]/脚本中心/logs/*.log ⇒ 卫生门禁自指污染（verify 报红）。
    #   判据=占位符未展开即不写日志；用户机经安装器替换成真实 MC 路径后才落盘。
    # 2026-12-02 修判据写反（v2.2.36）：旧码只拦作者机绝对路径，占位符态反而照写 ⇒
    #   CI 每次跑都在包内造 platform_adaptation_check.log（V15/T2/T10/T15 四连红）。
    if ("[记忆共享中心]" in LOG) or ("~/个人AI档案" in LOG) or ("~/个人AI档案" in LOG):
        return
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} {msg}\n")
    except Exception:
        pass


def report_source_missing(src, what, path):
    """被检对象读取失败 = 守卫成功发现静默失效（非守卫自身故障）→ print 显形 + rc=2 真报警。

    2026-10-09 童灵根治假绿：旧逻辑 open 失败即 log_line+return 0，在最该报警的条件
    （镜像被清理/路径缺失）下沉默，背叛守卫"把静默失效变成主动检测"的使命。
    rc=2 经 patrol 的 run_guard_standalone 捕获只记录不传播、patrol 末仍 exit 0
    → 不阻断生产，只在巡逻 .out/log 留下 CRITICAL（对齐 skill_health_guard exit=2）。
    """
    msg = f"[BROKEN] {src} {what} 读取失败（镜像缺失/被清理？）：{path}"
    print(msg)
    log_line(msg)
    return 2


def load_settings():
    try:
        with open(SETTINGS) as f:
            return json.load(f)
    except Exception:
        return None


def classify_entries(settings):
    """按「产品会不会执行」把挂载条目分成三类，不再混为一谈。

    返回 (strict, unverified, dead)，均为 [(event, command), ...]：
      strict     —— 包裹形态且条目 type=="command"：唯一被证明会执行的形态。
      unverified —— 有 hooks 包裹但条目缺 type（或 type 非 command）：该形态在各端是否执行未实测。
      dead       —— 扁平形态（事件数组条目直接带 command·无 hooks 包裹）：
                    Qoder CN 实测「不报错·不执行·无痕迹」（9 条死形态复活前后回执对比）。
    2026-08-30 根治：旧实现只查命令子串，把 dead 计入"已挂载"→面板全绿而产品半数没跑。
    """
    strict, unverified, dead = [], [], []
    hooks_root = settings.get("hooks", {})
    # ZCode 配置文件形态：hooks.events.<Event>（分组在 events 下）；CC 形态直挂 hooks.<Event>。
    # 兼容取两者并集——无 events 键的平台（workbuddy/qoder）行为不变。
    for evt in ("SessionStart", "UserPromptSubmit", "Stop"):
        evt_entries = list(hooks_root.get(evt, [])) + list(
            hooks_root.get("events", {}).get(evt, [])
        )
        for h in evt_entries:
            if "hooks" in h:
                for x in h["hooks"]:
                    cmd = x.get("command", "")
                    if x.get("type") == "command":
                        strict.append((evt, cmd))
                    else:
                        unverified.append((evt, cmd))
            elif "command" in h:
                dead.append((evt, h["command"]))
    return strict, unverified, dead


def match_hooks(cmds):
    return {name for name, _, _, _ in HOOKS if any(name in c for _, c in cmds)}


def actual_mounted(settings):
    """返回 (mounted, dead_names, unverified_names)。

    mounted = strict ∪ unverified（计入分子——unverified 无"它是死的"证据，⛔不假红）。
    dead_names / unverified_names 只保留"该脚本仅由这一非标准形态支撑"的项——
    即真正的静默风险点，供调用方单独报警，⛔不静默计入也不静默丢弃。
    """
    strict, unverified, dead = classify_entries(settings)
    counted = match_hooks(strict) | match_hooks(unverified)
    dead_only = match_hooks(dead) - counted
    unverified_only = match_hooks(unverified) - match_hooks(strict)
    return counted, dead_only, unverified_only


def qoder_ups_carried(command, profile="qoderdesktop"):
    """从 Qoder 系 UPS 聚合器注册块派生共享 Hook 承载集合（只读，不 import 执行）。"""
    m = re.search(r"([^\s'\";|&]*ups_aggregator\.py)", command or "")
    if not m:
        return set()
    path = os.path.expanduser(m.group(1))
    if not os.path.isfile(path):
        return set()
    if profile == "qodercn":
        block_name = "QODERCN_PROVIDERS"
    elif profile == "qwenwork":
        block_name = "QWENWORK_PROVIDERS"
    elif profile == "zcode":
        block_name = "ZCODE_PROVIDERS"   # 2026-12-20·ZCode 第 13 端·UPS 单出口聚合
    else:
        block_name = "QODERDESKTOP_PROVIDERS"
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
        block = re.search(r"%s\s*=\s*\[(.*?)\n\]" % block_name, text, re.S)
        if not block:
            return set()
        providers = set(re.findall(r"\(\s*[\"']([^\"']+)[\"']\s*,", block.group(1)))
    except Exception:
        return set()
    mapping = {
        "rule_fragment": "rule_fragment_inject.py",
        "kb_inject": "kb_inject_prompt.py",
        "route_inject": "route_inject_prompt.py",
        "route_miss": "route_miss_feeder.py",
        "qoderdesktop_title_namer": "session_title_namer 族",
        "qodercn_title_namer": "session_title_namer 族",
        # 2026-11-30 Qwen Work 端（第 22 端）：适配器名 qwenwork_title_namer.py 不含
        #   "session_title_namer" 字面串 ⇒ 字面匹配恒 ❌ ⇒ 面板/核验器假缺（第六例别名特判·
        #   同 wbai/qoderdesktop/zcode/qodercn/traecode/minimaxcode 先例）。
        "qwenwork_title_namer": "session_title_namer 族",
        "zcode_title_namer": "session_title_namer 族",   # 2026-12-20·ZCode（同族第七例别名特判）
    }
    # 2026-11-30 Qwen Work 端（第 22 端·C0013「登记四件齐做」第 4 件「回流」）：
    # ⛔本端 title 命名器未挂（text 协议下 sessionTitle 须 JSON 信封才生效）⇒
    #   映射表⛔不含 title_namer provider——名册里即便有也不承认（不假绿·如实读数）。
    return {hook for provider, hook in mapping.items() if provider in providers}


def zcode_stop_carried(command):
    """ZCode Stop 聚合承载（2026-12-26·v0.10.4）：从 stop_hook_aggregator.py 的 ZCODE_PROVIDERS 名册反推
    被承载脚本的 basename 集合（只读，不 import 执行）。聚合器断链/名册读不到 → 空集（不 credit·⛔不假绿）。"""
    m = re.search(r"([^\s'\";|&]*stop_hook_aggregator\.py)", command or "")
    if not m:
        return set()
    path = os.path.expanduser(m.group(1))
    if not os.path.isfile(path):
        return set()
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
        block = re.search(r"ZCODE_PROVIDERS\s*=\s*\[(.*?)\n\]", text, re.S)
        if not block:
            return set()
        return {os.path.basename(p) for p in re.findall(r"""["']([^"']+\.py)["']""", block.group(1))}
    except Exception:
        return set()


def qwenwork_actual_mounted():
    """读 Qwen Work 实盘：`~/.qwenworkcn/settings.json`（官方 12 事件 command 型 Hook）。

    真相源=配置文件本身（对齐 traecn/zcode/workbuddy 读配置先例）。本端三钩子形态：
      UserPromptSubmit → ups_aggregator.py --profile qwenwork（承载 4 件共享分母项）
      Stop             → route_unknown_unknown.py（直挂）
      SessionStart     → qwenwork_session_start_inject.py（端专属·非共享分母项）
    承载件⛔不硬编码：从聚合器命令反推 ups_aggregator.py 路径，读 QWENWORK_PROVIDERS 名册
    逐 provider 承认（见 qoder_ups_carried(profile="qwenwork")）。读不到 → None（不假绿）。
    """
    try:
        cfg = json.load(open(QWENWORK_SETTINGS, encoding="utf-8"))
    except Exception:
        return None
    strict, unverified, dead = classify_entries(cfg)
    mounted = match_hooks(strict) | match_hooks(unverified)
    # 2026-11-30 title_namer 族别名特判（第六例·同 wbai/qoderdesktop/zcode/qodercn/
    #   traecode/minimaxcode 先例）：本端适配器名 = qwenwork_title_namer.py·不含
    #   "session_title_namer" 字面串 ⇒ 字面匹配恒 ❌ ⇒ 假缺。
    #   本端 title_namer 是 **UPS 直挂**（不在 ups_aggregator provider 名册里——
    #   它写 transcript custom-title·不注入上下文）⇒ 按 settings 顶层命令认。
    if any("qwenwork_title_namer" in c for _, c in strict) or \
       any("qwenwork_title_namer" in c for _, c in unverified):
        mounted.add("session_title_namer 族")
    _ups_cmd = next((c for _, c in (strict + unverified)
                     if "ups_aggregator.py" in c and "--profile qwenwork" in c), "")
    if _ups_cmd:
        carried = qoder_ups_carried(_ups_cmd, profile="qwenwork")
        if carried:
            mounted |= carried
        else:
            _w = ("[WARN] qwenwork UPS 聚合承载证据源不可读或名册为空——"
                  "不 credit 承载件（⛔不假绿）·4 件分母项按未接入计")
            print(_w); log_line(_w)
    else:
        _w = ("[WARN] qwenwork settings.json 未检出 --profile qwenwork 的 UPS 聚合器命令——"
              "承载件无法取证（⛔不假绿）")
        print(_w); log_line(_w)
    return mounted


def check_qwenwork(fix=False):
    """Qwen Work 端 drift 校验（2026-11-30 第 22 端·C0013「登记四件齐做」第 4 件「回流」机械腿）。

    分母=13（共享分母口径·与 HOOKS 清单对齐）：
      承载面（UPS 聚合器 provider 名册派生）4 件：
        route_inject_prompt / route_miss_feeder / kb_inject_prompt / rule_fragment_inject
      直挂 Stop 1 件：route_unknown_unknown
      未接 8 件：crossend_guard / audit_search_kb / route_audit / route_guard_audit /
        feedback_detect / rule_three_layer_guard / card_id_guard / session_title_namer 族
    对账 SSOT §二·七 Qwen Work 列（col 18·表尾·2026-11-30 加列）。
    rc 恒 0（报告制·漂移只打印+日志·--fix 才动文档）。
    """
    mounted = qwenwork_actual_mounted()
    if mounted is None:
        return report_source_missing("qwenwork", "~/.qwenworkcn/settings.json",
                                     QWENWORK_SETTINGS)
    items = QWENWORK_ITEMS
    denominator = len(items)
    yes = sum(1 for n in items if n in mounted)
    rate = f"{yes}/{denominator}"
    col = 18  # Qwen Work 列 = 第 18 个平台列（表尾·2026-11-30 加列）
    doc = documented_rate(col)
    _df = documented_fraction(col)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = (f"[DRIFT-DEN] qwenwork 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}"
               "（分子一致·分子门禁盲区）")
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("qwenwork", yes, denominator, col)
    detail = " | ".join(f"{n}:{'✅' if n in mounted else '❌'}" for n in items)
    if doc is None:
        # 假绿防护：文档列解析不出 ≠ 无漂移——显形不静默（守卫规范 §3.5·通用分支同族）
        msg = f"[WARN] qwenwork 文档列(col{col})解析为空·无法对账——按实盘记录 {rate}（{detail}）"
        print(msg); log_line(msg)
        return 0
    if doc != str(yes):
        msg = (f"[DRIFT] qwenwork 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
               f"SSOT §二·七 Qwen Work 列与实盘脱节（{detail}）")
        print(msg); log_line(msg)
        if fix:
            fix_ssot_rate("qwenwork", yes, denominator, col)
            missing = [n for n in items if n not in mounted]
            if missing:
                print(f"[SUGGEST] qwenwork 清单内未挂：{', '.join(missing)}"
                      " —— 确认是停用(改文档注记)还是漏挂(补 settings.json/聚合器 provider)")
                log_line(f"[SUGGEST] qwenwork 未挂 {missing}")
    else:
        _ok = f"[OK] qwenwork 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def documented_rate(col=3, ssot_path=None):
    """从 SSOT §二·七 接入率行提取指定平台列（col=1 起·与表头列序一致）。

    col 1=Qoder Desktop, 2=Qoder CN, 3=WorkBuddy, 4=AutoClaw, 5=DSH,
    6=LobsterAI, 7=Trae Work, 8=Hermes（9=ZCode）—— 与表头列序一致。
    2026-08-22 修（你点名"登记三件套做完仍报漂移"根因）：旧实现只匹配 **N/M** 星号包裹值，
    但 SSOT 接入率行仅少数列带星号（AutoClaw/DSH/Trae Work 加粗）→ 列错位/越界。
    改按表头「Hook 脚本」行解析平台名各列索引，再取接入率行对应单元格——与 panel_snapshot 同款
    单元格分割（以表格列序为真相源·不依赖星号格式·永不漂移）。
    """
    try:
        txt = open(ssot_path or SSOT, encoding="utf-8").read()
    except Exception:
        return None
    lines = txt.splitlines()
    # ① 表头行（含 "Hook 脚本"）→ 平台名列序（col 从 1 起=第 1 个平台列）
    header = None
    for i, line in enumerate(lines):
        if "Hook 脚本" in line and line.strip().startswith("|"):
            header = i
            break
    if header is None:
        return None
    # ② 接入率行（表头之后的含 "接入率" 的表格行）
    rate_cells = None
    for line in lines[header + 1:]:
        # 2026-10-09 Trae CN 修（严格行定位）：只认首单元格=「接入率」的行——
        # 旧条件 "接入率 in line" 会被表内自核签名行（含"接入率重估"字样）抢匹配 → 取错行→返回 None→假绿。
        cells0 = line.strip().lstrip("|").strip()
        if line.strip().startswith("|") and cells0.startswith("接入率"):
            rate_cells = [c.strip() for c in line.strip().strip("|").split("|")]
            break
    if rate_cells is None:
        return None
    # ③ 对齐：表头首列="Hook 脚本"，接入率行首列="接入率"——平台数据从索引1起，两端一致
    # rate_cells[col] = 目标平台列（第 col 个平台索引即 col，因索引0是行名）
    if col < len(rate_cells):
        raw = rate_cells[col]
        m = re.search(r"(\d+)/\d+", raw)
        return m.group(1) if m else None
    return None


def hermes_expected_from_ssot():
    """解析 §二·七 接入状态表 Hermes 列，返回 {hook脚本名: 状态}。

    真相源=§二·七（脚本只解析不内联）。Hermes 列是每行末列（管道分隔最后一格）。
    状态取该行 Hermes 列首字符：✅=已挂 / ❌=未挂 / ⚠️=部分。
    注意：表里括号为全角（（Stop）），正则须匹配全角。
    """
    try:
        txt = open(SSOT, encoding="utf-8").read()
    except Exception:
        return None
    hook_names = [h[0] for h in HOOKS]
    result = {}
    hermes_col = None  # 2026-11-05 根治列漂移：原取末列（MiniMax 加入后错读他端格）→ 按表头 Hermes 列位读
    for line in txt.splitlines():
        if hermes_col is None and line.startswith("|") and "Hermes" in line and "Hook" in line:
            hdr = [h.strip() for h in line.split("|")]
            if "Hermes" in hdr:
                hermes_col = hdr.index("Hermes")
            continue
        m = re.match(r"\|\s*([\w]+\.py)\s*（", line)  # 全角括号（
        if not m or m.group(1) not in hook_names:
            continue
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 3 or hermes_col is None or hermes_col >= len(cells):
            continue
        hermes_cell = cells[hermes_col]
        if "端适配承载" in hermes_cell:  # Hermes crossend=适配承载(=已接·⛔ 前缀防误判未接)
            hermes_cell = "✅(端适配承载) " + hermes_cell
        result[m.group(1)] = hermes_cell
    # title_namer 行名无 .py（"session_title_namer 族（..."）→正则漏→别名补
    for line in txt.splitlines():
        if line.startswith("|") and "session_title_namer" in line and "session_title_namer 族" not in result:
            _c = [c.strip() for c in line.split("|")]
            if hermes_col is not None and hermes_col < len(_c) and _c[hermes_col].startswith("✅"):
                result["session_title_namer 族"] = _c[hermes_col]
    if not result:
        log_line("[platform_adaptation_check:hermes] §二·七 Hermes 列解析为空→疑似SSOT结构变更·需人工核对(非静默放行)")
    return result if result else None


def hermes_actual_plugins():
    """读 ~/.hermes/config.yaml 的 plugins.enabled（机械提取事实挂载）。"""
    try:
        import yaml  # 延迟导入：仅 hermes 链路需要，无 yaml 环境不影响其他端
        with open(HERMES_CONFIG) as f:
            cfg = yaml.safe_load(f)
        enabled = cfg.get("plugins", {}).get("enabled", []) or []
        return set(enabled)
    except Exception:
        return None


def check_hermes():
    """Hermes 端 drift 校验（跨工具中立·守 Hook 三纪律）。

    校验逻辑分两层（避免脆弱的 hook→plugin 1:1 映射，守真相所有权）：
      1. 核心标志自检：§二·七 明确记 Hermes 核心接入=route-audit-hook（on_session_end
         承载 route_audit/route_guard_audit/route_unknown_unknown 三能力）。检查该插件
         是否在 config.yaml plugins.enabled——这是机械可验证的事实。
      2. 定性对账：把 §二·七 Hermes 列所有 ✅ 的 Hook 清单输出到日志，
         供 growth-box/月报消费（填值权归脚本，AI 只回显）。
    不内联"哪些 hook 由哪个插件承载"——那是会变的实现细节，真相源在 §二·七。
    """
    actual = hermes_actual_plugins()
    if actual is None:
        log_line("[platform_adaptation_check:hermes] config.yaml 读取失败→exit0放行")
        return 0

    # 层1：核心标志自检
    core = "route-audit-hook"
    drift = []
    if core not in actual:
        drift.append(f"核心接入插件{core}未在 plugins.enabled（Hermes 审计链路断）")

    # 层1.5：审计账本反向实证(主判据)+import式可达性诊断（A4'/A4'' 2026-10-12 CSK卡内部台账/15落地）
    # ⛔不硬编码复刻候选序列（漂移面·违S842平台无关）——import插件真源调 _find_script，插件改候选探针自动跟
    import json as _json
    _audit_log = os.path.expanduser("[记忆共享中心]/脚本中心/logs/route_audit.jsonl")
    _hermes_lines = []
    try:
        with open(_audit_log, encoding="utf-8") as _f:
            for _ln in _f:
                try:
                    _d = _json.loads(_ln)
                except Exception:
                    continue
                if _d.get("src") == "hermes":
                    _hermes_lines.append(_d)
    except FileNotFoundError:
        pass
    if _hermes_lines:
        log_line(f"[层1.5·审计账本] src=hermes {len(_hermes_lines)}行·末行ts={str(_hermes_lines[-1].get('ts','?'))[:19]}")
    else:
        log_line("[层1.5·审计账本] src=hermes 0行（Hermes会话未跑属正常；已跑而0行→落不可观子空间①，不可从本判据区分）")
    _reach = None
    try:
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("route_audit_hook_probe", os.path.expanduser("~/.hermes/plugins/route-audit-hook/__init__.py"))
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        # 探针名单须 == 插件 _AUDIT_SCRIPTS 职责（2026-11-05 根治：原误探 deident_plugins.py——
        # deident 系发布期脱敏工具，非会话审计职责，SSOT 从未登记；插件头「由 deident 生成」
        # 仅为脱敏补丁标记非运行时依赖，误读致假 DRIFT；同时补探 route_reconcile_report.py
        # （_AUDIT_SCRIPTS 第三成员，原名单漏探=静默盲区）。
        _reach = {n: bool(_mod._find_script(n)) for n in ("route_audit.py", "route_guard_audit.py", "route_reconcile_report.py")}
        _adapter = getattr(_mod, "_KB_ADAPTER", None)
        _reach["adapter"] = bool(_adapter and (os.path.isfile(_adapter) or os.path.isdir(_adapter)))
    except Exception as _e:
        _reach = None  # 降级=纯审计账本判据（内部台账降级分支）
    if _reach is not None:
        _miss = [k for k, v in _reach.items() if not v]
        if _miss:
            drift.append(f"插件同源诊断不可达: {_miss}（层1.5·A4'）")
        else:
            log_line("[层1.5·import] 三脚本(route_audit/route_guard_audit/route_reconcile_report)+adapter 经插件 _find_script 全可达（真源同源·零候选复刻）")
    # 对偶完整性自证（A4''②·修复面⊆观测面）
    if _reach is not None:
        log_line("[对偶] 修复面:插件候选→审计账本+import观测 / rp.custom_route→import观测 / adapter迁顶层→import观测(adapter位) ✓ 同构")
    # 不可观子空间显式声明（A4''①·诚实边界落盘）
    log_line("[不可观] ①插件触发面(on_session_end未 firing→审计账本0行与静默失效不可分) ②audit内部降级 ③runtime_paths其他键漂移")

    # 层2：定性对账（§二·七 ✅ 清单→日志，供下游消费）
    expected = hermes_expected_from_ssot()
    documented_ok = []
    if expected:
        for hook, cell in expected.items():
            if cell.startswith("✅"):
                documented_ok.append(hook)
    log_line(
        f"[对账] Hermes 实测挂载={sorted(actual)} | §二·七文档✅Hook={documented_ok}"
    )

    if drift:
        msg = f"[DRIFT] Hermes: {' | '.join(drift)}"
        print(msg)
        log_line(msg)
    else:
        log_line(f"[OK] Hermes 核心接入完好 {sorted(actual)}（✅Hook={len(documented_ok)}项·详见对账）")
    return 0


def dsh_actual_mounted():
    """读 DSH 插件 index.js 实盘：STOP_GUARDS 数组（Stop 类）+ pre-step 4 通道。

    真相源=插件源码本身（DSH 走插件不走 settings.json·§3.0 件②机械化）。
    STOP_GUARDS 行级解析（遇独立 ] 行终止——args 内联 ] 会提前截断·panel_snapshot v0.6 同款先例）。
    pre-step 通道按调用模式机械判定（变量名出现在 spawn/spawnGetStdout 调用）。
    ⚠️ 2026-09-10 增 dsh_title_namer（第 4 通道·对话标题统一命名·皮叔拍板跨工具同步）——
       该通道不在 13-Hook 清单内，不进接入率分母（新机制首期登记·口径变更待你拍板）；
       此处登记仅让实盘机械可读（幽灵挂载根治精神：文档↔实盘双向可验）。
    返回 set(13-Hook 清单口径挂载名 + pre-step 观测通道) 或 None（读不到）。
    """
    try:
        with open(DSH_PLUGIN, encoding="utf-8") as f:
            src = f.read()
    except Exception:
        return None
    mounted = set()
    seg_lines = []
    for line in src.split("STOP_GUARDS", 1)[1].splitlines():
        if line.strip().startswith("]") and "script:" not in line:
            break
        seg_lines.append(line)
    seg = "\n".join(seg_lines)
    for name, _, _, _ in HOOKS:
        if name in seg:
            mounted.add(name)
    pre_step_calls = {
        "route_miss_feeder.py": ("spawn('python3', [missFeeder", 'spawn("python3", [missFeeder'),
        "route_inject_prompt.py": ("spawnGetStdout(injectPrompt",),
        "kb_inject_prompt.py": ("spawnGetStdout(kbInject",),
        # 2026-09-10 新增·第 4 通道（对话标题统一命名·跨平台共享机制·首批 WB/DSH 接入）
        "dsh_title_namer.py": ("spawn('python3', [titleNamer", 'spawn("python3", [titleNamer'),
        # 2026-11-19：铁律段预注入第 13 项接入（DSH 端补缺）
        "rule_fragment_inject.py": ("spawnGetStdout(ruleFragment",),
    }
    for hook, patterns in pre_step_calls.items():
        if any(p in src for p in patterns):
            mounted.add(hook)
    # 2026-11-19 DSH 特判（对齐 v0.9.1/v0.9.2/v0.9.3 他端先例）：本端适配器名 dsh_title_namer.py
    # 不含 HOOKS 字面名「session_title_namer 族」→ 恒 ❌ 假红（尺没量到≠对象真缺）；按 HOOKS 注记补认。
    if "dsh_title_namer.py" in mounted:
        mounted.add("session_title_namer 族")
    return mounted


def check_dsh(fix=False):
    """DSH 端 drift 校验（v0.7·幽灵挂载根治：文档声称↔插件实盘机械对账）。

    分母=len(applicable)（13-Hook 清单 − crossend N/A；reply_format_guard 2026-08-26 已整体移出清单，
    不再作为减法项·原写「分母=11」系清单收敛前旧值——2026-11-17 派生校订，代码不写死数字）。
    依据 SSOT §二·七 分母口径注记 ①排除分母：crossend（N/A·DSH 无 Qoder 式跨端场景）
    + reply_format_guard（皮叔 2026-08-13 决策·pre-step 预防式 SOUL 契约注入已覆盖其职责·
    事后反馈注入打乱回复节奏·2026-08-16 从 STOP_GUARDS 移除·⛔合法停用排除分母·见 v1.3.14）。
    dsh_session_anomaly_guard 系 DSH 专属附加守卫，不在 13-Hook 分母内（+1 口径归进度看板管）。
    """
    mounted = dsh_actual_mounted()
    if mounted is None:
        # G4 根治（2026-12-17）：DSH_PLUGIN 是作者侧 devtool 装载位，端用户机本就不存在；
        #   旧逻辑把「文件不存在」也报 [BROKEN] ⇒ 面板假缺。两态分开：不存在＝未装载（N/A 显形·
        #   不计缺），存在却读不出＝真缺（沿用原报警牙·镜像被清理场景仍红）。
        if not os.path.exists(DSH_PLUGIN):
            _na = "[N/A] dsh 插件未装载（作者侧 devtool 装载位在本机不存在）＝不计缺：%s" % DSH_PLUGIN
            print(_na); log_line(_na)
            return 0
        return report_source_missing("dsh", "插件 index.js", DSH_PLUGIN)
    # DSH 专属合法停用排除（对齐哲学文件分母口径 ①排除分母：⛔合法停用+N/A·各平台自查自己列）
    DSH_EXCLUDED = {"crossend_guard.py", "reply_format_guard.py"}
    applicable = [h for h in HOOKS if h[0] not in DSH_EXCLUDED]
    denominator = len(applicable)
    yes = sum(1 for n, _, _, _ in applicable if n in mounted)
    rate = f"{yes}/{denominator}"
    doc = documented_rate(5)  # DSH 列 = col 5
    _df = documented_fraction(5)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] dsh 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("dsh", yes, denominator, 5)
    detail = " | ".join(
        f"{n}:{'✅' if n in mounted else '❌'}" for n, _, _, _ in applicable
    )
    if doc is not None and doc != str(yes):
        msg = (
            f"[DRIFT] dsh 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"SSOT §二·七 DSH 列与插件实盘脱节（幽灵挂载检查·{detail}）"
        )
        print(msg)
        log_line(msg)
        if fix:
            fix_ssot_rate("dsh", yes, denominator, 5)
            missing = [n for n, _, _, _ in applicable if n not in mounted]
            if missing:
                print(f"[SUGGEST] dsh 清单内未挂：{', '.join(missing)} —— 确认是停用(改文档注记)还是漏挂(补 STOP_GUARDS)")
                log_line(f"[SUGGEST] dsh 未挂 {missing}")
    else:
        _ok = f"[OK] dsh 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def autoclaw_actual_mounted():
    """读 AutoClaw 实盘：route_autoclaw_patrol.sh（patrol 守卫清单·唯一接入点）
    + openclaw.json（hooks/plugins enabled）+ buluotuo-route-inject 插件（kb_inject v0.3）。

    真相源=运行时文件本身（对齐 dsh_actual_mounted 读源码先例·幽灵挂载根治）。
    patrol 脚本 grep run_guard 行机械判定（⛔不内联清单——脚本增删守卫此处自动跟随）。
    返回 set(13-Hook 清单口径挂载名) 或 None（读不到）。
    """
    mounted = set()
    try:
        patrol_src = open(AUTOCLAW_PATROL, encoding="utf-8").read()
    except Exception:
        return None
    # patrol 守卫（run_guard <name> 调用行→映射 13-Hook 清单名）
    patrol_map = {
        "route_audit": "route_audit.py",
        "l3_conclusion": "l3_conclusion_guard.py",
        "reply_format": "reply_format_guard.py",
        "guard_audit": "route_guard_audit.py",
        "unknown_unknown": "route_unknown_unknown.py",
        "audit_search_kb": "audit_search_kb.py",
        "feedback_detect": "feedback_detect.py",
        "rule_three_layer": "rule_three_layer_guard.py",
        "card_id": "card_id_guard.py",
        "crossend": "crossend_guard.py",
    }
    for alias, hook in patrol_map.items():
        if re.search(rf"\brun_guard\s+{alias}\b", patrol_src):
            mounted.add(hook)
    # 配置核心项（openclaw.json hooks/plugins enabled）
    try:
        cfg = json.loads(open(AUTOCLAW_CONFIG, encoding="utf-8").read())
    except Exception:
        cfg = None
    if cfg is not None:
        try:
            if (
                cfg.get("plugins", {})
                .get("entries", {})
                .get("buluotuo-route-inject", {})
                .get("enabled")
            ):
                mounted.add("route_inject_prompt.py")
        except Exception:
            pass
        try:
            if (
                cfg.get("hooks", {})
                .get("internal", {})
                .get("entries", {})
                .get("buluotuo-miss-feeder", {})
                .get("enabled")
            ):
                mounted.add("route_miss_feeder.py")
        except Exception:
            pass
    # kb_inject：插件 v0.3 内 KB_INJECT 转发（同一 before_prompt_build 管道）
    try:
        plugin_src = open(AUTOCLAW_INJECT_PLUGIN, encoding="utf-8").read()
        if "kb_inject_prompt.py" in plugin_src:
            mounted.add("kb_inject_prompt.py")
    except Exception:
        pass
    return mounted


def check_autoclaw(fix=False):
    """AutoClaw 端 drift 校验（2026-08-22 第 7 端机械校验·幽灵挂载根治）。

    分母=13（crossend 适用——2026-07-28 AutoClaw openclaw.json 将 workspace 指回家目录根
    事故肇事方·patrol 降级承载无 SessionStart 事件）。专属守卫 autoclaw_gateway_guard 系
    AutoClaw 附加守卫，不在 13-Hook 分母内（+1 口径归进度看板管）。
    """
    mounted = autoclaw_actual_mounted()
    if mounted is None:
        return report_source_missing("autoclaw", "patrol/配置", AUTOCLAW_PATROL)
    denominator = len(HOOKS)  # 13：crossend 适用（历史事故肇事方）
    yes = sum(1 for n, _, _, _ in HOOKS if n in mounted)
    rate = f"{yes}/{denominator}"
    doc = documented_rate(4)  # AutoClaw 列 = col 4
    _df = documented_fraction(4)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] autoclaw 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("autoclaw", yes, denominator, 4)
    detail = " | ".join(
        f"{n}:{'✅' if n in mounted else '❌'}" for n, _, _, _ in HOOKS
    )
    if doc is not None and doc != str(yes):
        msg = (
            f"[DRIFT] autoclaw 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"SSOT §二·七 AutoClaw 列与实盘脱节（幽灵挂载检查·{detail}）"
        )
        print(msg)
        log_line(msg)
        if fix:
            fix_ssot_rate("autoclaw", yes, denominator, 4)
            missing = [n for n, _, _, _ in HOOKS if n not in mounted]
            if missing:
                print(f"[SUGGEST] autoclaw 清单内未挂：{', '.join(missing)} —— 确认是停用(改文档注记)还是漏挂(补 patrol/插件)")
                log_line(f"[SUGGEST] autoclaw 未挂 {missing}")
    else:
        _ok = f"[OK] autoclaw 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def lobsterai_actual_mounted():
    """读 LobsterAI 实盘：route_lobsterai_patrol.sh（patrol 守卫清单·唯一接入点）
    + openclaw.json plugins.allow（route-inject/kb-inject 专属插件）+ state/hooks 目录（实时 hook）。

    真相源=运行时文件本身（对齐 dsh/autoclaw 读源码先例·幽灵挂载根治）。
    LobsterAI 走 macOS 应用标准配置路径（~/Library/Application Support/LobsterAI/），
    非 ~/.lobsterai——2026-08-22 实测完全可读，推翻了"运行时不可见"旧判定（SSOT 因此改口）。
    patrol 脚本 grep run_guard/run_guard_standalone 行机械判定（⛔不内联清单）。
    返回 set(13-Hook 清单口径挂载名) 或 None（读不到 patrol）。
    """
    # ① patrol 守卫清单（循环内 run_guard + 循环外 run_guard_standalone——LobsterAI 两种都有）
    try:
        patrol_src = open(LOBSTERAI_PATROL, encoding="utf-8").read()
    except Exception:
        return None
    mounted = set()
    patrol_map = {
        "route_audit": "route_audit.py",
        "l3_conclusion": "l3_conclusion_guard.py",
        "reply_format": "reply_format_guard.py",
        "guard_audit": "route_guard_audit.py",
        "unknown_unknown": "route_unknown_unknown.py",
        "audit_search_kb": "audit_search_kb.py",
        "feedback_detect": "feedback_detect.py",
        "rule_three_layer": "rule_three_layer_guard.py",
        "card_id": "card_id_guard.py",
    }
    for alias, hook in patrol_map.items():
        # 循环内是 run_guard，循环外是 run_guard_standalone——两者都算实挂；
        # 守卫名后常带 _guard 后缀（如 rule_three_layer_guard）→ 别名后可选 (?:_guard)?
        # （若只用 \b 在 "_" 处不构成词边界 → run_guard_standalone 行永不命中·2026-08-22 实测抓漏）
        if re.search(rf"\brun_guard(?:_standalone)?\s+{alias}(?:_guard)?\b", patrol_src):
            mounted.add(hook)
    # ② openclaw.json plugins.allow（专属注入插件是否放行）
    try:
        cfg = json.loads(open(LOBSTERAI_CONFIG, encoding="utf-8").read())
    except Exception:
        cfg = None
    if cfg is not None:
        allowed = cfg.get("plugins", {}).get("allow", []) or []
        if "lobsterai-route-inject" in allowed:
            mounted.add("route_inject_prompt.py")
        if "lobsterai-kb-inject" in allowed:
            mounted.add("kb_inject_prompt.py")
    # ③ state/hooks 目录（实时 hook：miss-feeder 是唯一对应 13-Hook 清单一条的）
    try:
        if os.path.isdir(os.path.join(LOBSTERAI_HOOKS_DIR, "lobsterai-miss-feeder")):
            mounted.add("route_miss_feeder.py")
    except Exception:
        pass
    return mounted


def check_lobsterai(fix=False):
    """LobsterAI 端 drift 校验（2026-08-22 第 8 端机械校验·幽灵挂载根治）。

    分母=12（13-Hook 清单 - crossend N/A——LobsterAI 无 SessionStart 事件·同 WorkBuddy/zcode/dsh）。
    lobsterai_session_anomaly_guard 系 LobsterAI 专属附加守卫，不在 13-Hook 分母内（+1 口径归看板管）。
    """
    mounted = lobsterai_actual_mounted()
    if mounted is None:
        return report_source_missing("lobsterai", "patrol", LOBSTERAI_PATROL)
    applicable = [h for h in HOOKS if h[0] != "crossend_guard.py"]
    denominator = len(applicable)
    yes = sum(1 for n, _, _, _ in applicable if n in mounted)
    rate = f"{yes}/{denominator}"
    doc = documented_rate(6)  # LobsterAI 列 = col 6
    _df = documented_fraction(6)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] lobsterai 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("lobsterai", yes, denominator, 6)
    detail = " | ".join(
        f"{n}:{'✅' if n in mounted else '❌'}" for n, _, _, _ in applicable
    )
    if doc is not None and doc != str(yes):
        msg = (
            f"[DRIFT] lobsterai 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"SSOT §二·七 LobsterAI 列与实盘脱节（幽灵挂载检查·{detail}）"
        )
        print(msg)
        log_line(msg)
        if fix:
            fix_ssot_rate("lobsterai", yes, denominator, 6)
            missing = [n for n, _, _, _ in applicable if n not in mounted]
            if missing:
                print(f"[SUGGEST] lobsterai 清单内未挂：{', '.join(missing)} —— 确认是停用(改文档注记)还是漏挂(补 patrol/插件)")
                log_line(f"[SUGGEST] lobsterai 未挂 {missing}")
    else:
        _ok = f"[OK] lobsterai 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def traework_actual_mounted():
    """读 Trae Work 实盘：route_traework_patrol.sh（patrol 守卫清单·唯一接入点）。

    Trae Work 无 CC 式 hooks（无 SessionStart/UserPromptSubmit 事件·平台边界），
    守卫全部以 patrol 拉模式挂载（系统 crontab 30min 承载）→ 真相源=patrol 脚本本身
    （对齐 dsh/autoclaw/lobsterai 读源码先例·2026-08-22 第 9 端机械校验·根治"自签例外"）。
    patrol 脚本 grep run_guard/run_guard_standalone 行机械判定（⛔不内联清单）。
    返回 set(13-Hook 清单口径挂载名·不含专属) 或 None（读不到 patrol）。
    """
    try:
        patrol_src = open(TRAEWORK_PATROL, encoding="utf-8").read()
    except Exception:
        return None
    mounted = set()
    patrol_map = {
        "route_audit": "route_audit.py",
        "guard_audit": "route_guard_audit.py",
        "audit_search_kb": "audit_search_kb.py",
        "rule_three_layer": "rule_three_layer_guard.py",
        "card_id": "card_id_guard.py",
    }
    for alias, hook in patrol_map.items():
        # 循环内 run_guard 转录类 + 循环外 run_guard_standalone 降级类都算实挂
        if re.search(rf"\brun_guard(?:_standalone)?\s+{alias}(?:_guard)?\b", patrol_src):
            mounted.add(hook)
    return mounted


def check_traework(fix=False):
    """Trae Work 端 drift 校验（2026-08-22 第 9 端机械校验·根治"自签例外"）。

    诚实分母=11（HOOKS 现 11 项·l3_conclusion/reply_format 已移出清单·2026-10-09 随清单收敛；
      旧口径 13-Hook - crossend=12 已过时，推翻 v1.3.18 自造 6/6）：
      crossend N/A（无跨端场景·设计不适用）→ 唯一排除分母
      3 入站改写（route_inject/miss_feeder/kb_inject·无 UserPromptSubmit 事件/插件点）+ 4 无转录
      （l3/reply/unknown_unknown/feedback·摘要级审计）→ 🔴待支持·计入分母（功能装不上·非排除）
      实接共享 = 5 降级守卫（patrol 实挂·route_audit/guard_audit/audit_search_kb/rule_three/card_id）
      → 接入率 5/11 (45%)；专属 session_memory_quality_guard 另计 +1 不进共享比值。
      对账 SSOT §二·七 Trae Work 列（col 7·5/11）。
    """
    mounted = traework_actual_mounted()
    if mounted is None:
        return report_source_missing("traework", "route_traework_patrol.sh", TRAEWORK_PATROL)
    try:
        patrol_src = open(TRAEWORK_PATROL, encoding="utf-8").read()
    except Exception:
        patrol_src = ""
    # 专属守卫 session_memory_quality_guard（Trae Work 专属·计入该接分母）
    has_exclusive = re.search(
        r"\brun_guard(?:_standalone)?\s+session_memory_quality_guard\b", patrol_src
    )
    applicable = [h for h in HOOKS if h[0] in
                  {"route_audit.py", "route_guard_audit.py", "audit_search_kb.py",
                   "rule_three_layer_guard.py", "card_id_guard.py"}]
    denominator = len([h for h in HOOKS if h[2]])  # 分母随 HOOKS 派生（⛔写死·2026-11-17 转正后自动扩）·🔴待支持计入不排除
    yes = sum(1 for n, _, _, _ in applicable if n in mounted)  # 实接共享=5·专属另计不含比值
    rate = f"{yes}/{denominator}"
    doc = documented_rate(7)  # Trae Work 列 = col 7·5/11
    _df = documented_fraction(7)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] traework 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("traework", yes, denominator, 7)
    detail = " | ".join(
        f"{n}:{'✅' if n in mounted else '❌'}" for n, _, _, _ in applicable
    )
    detail += " | 🔴待支持(计入分母):route_inject/miss_feeder/kb_inject/l3/reply/unknown_unknown/feedback/rule_fragment"
    detail += f" | 专属 session_memory_quality_guard.py:{'✅' if has_exclusive else '❌'}(另计)"
    if doc is not None and doc != str(yes):
        msg = (
            f"[DRIFT] traework 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"SSOT §二·七 Trae Work 列与实盘脱节（幽灵挂载检查·{detail}）"
        )
        print(msg)
        log_line(msg)
        if fix:
            fix_ssot_rate("traework", yes, denominator, 7)
            missing = [n for n, _, _, _ in applicable if n not in mounted]
            if not has_exclusive:
                missing.append("session_memory_quality_guard.py(专属)")
            if missing:
                print(f"[SUGGEST] traework 清单内未挂：{', '.join(missing)} —— 确认是停用(改文档注记)还是漏挂(补 patrol)")
                log_line(f"[SUGGEST] traework 未挂 {missing}")
    else:
        _ok = f"[OK] traework 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def doubaowork_actual_mounted():
    """读豆包办公实盘：route_doubaowork_patrol.sh（patrol 守卫清单·唯一接入点）。

    豆包办公无 CC 式 hooks（无 SessionStart/UserPromptSubmit/Stop 事件·平台边界），
    无 session_memory jsonl（会话数据在平台内部·不在文件系统）→
    需要 transcript 的 6 个守卫无法机械执行，仅 2 个文件级守卫可 patrol 拉模式挂载。
    真相源=patrol 脚本本身（对齐 traework 读源码先例·2026-08-25 第10端机械校验·执行证据校验路径）。
    patrol 脚本 grep run_guard_standalone 行机械判定（⛔不内联清单）。
    返回 set(13-Hook 清单口径挂载名) 或 None（读不到 patrol）。
    """
    try:
        patrol_src = open(DOUBAOWORK_PATROL, encoding="utf-8").read()
    except Exception:
        return None
    mounted = set()
    patrol_map = {
        "rule_three_layer": "rule_three_layer_guard.py",
        "card_id": "card_id_guard.py",
    }
    for alias, hook in patrol_map.items():
        if re.search(rf"\brun_guard_standalone\s+{alias}(?:_guard)?\b", patrol_src):
            mounted.add(hook)
    return mounted


def check_doubaowork(fix=False):
    """豆包办公端 drift 校验（2026-08-25 第10端机械校验·执行证据校验路径·第一性原理修正）。

    诚实分母=13（HOOKS 现 13 项·rule_fragment_inject 2026-11-17 转正第 13 项；l3_conclusion/reply_format 归软约束·不计分子）：
      crossend N/A（Qoder 系专属·设计不适用）→ 唯一排除分母
      5 件 🔴待支持·计入分母（功能装不上·非排除）：route_inject/miss_feeder/kb_inject/rule_fragment_inject
      （无 UserPromptSubmit 事件）+ feedback_detect（无完整转录）
      6 个需要 transcript 的守卫（route_audit/audit_search_kb/route_guard_audit/unknown_unknown/
      reply_format/l3_conclusion）→ 🟡软约束（Skill 内校验 AI 自觉·非机械执行·不计入分子）
      实接机械执行 = 2 个文件级守卫（patrol 实挂·rule_three_layer/card_id）
      → 接入率 2/13 (15%)。
      对账 SSOT §二·七 豆包办公列（col 10·2/13）。

    执行证据校验路径（创新·不读配置文件）：
      不读 settings.json（豆包办公无配置文件在文件系统），读巡逻脚本执行产物+心跳新鲜度（≤60min）。
      配置了≠执行了，执行了=真的执行了——执行证据比配置声明更可靠（第一性原理）。
    """
    mounted = doubaowork_actual_mounted()
    if mounted is None:
        return report_source_missing("doubaowork", "route_doubaowork_patrol.sh", DOUBAOWORK_PATROL)
    # 心跳新鲜度检查（执行证据·≤60min=巡逻在运行）
    heartbeat_fresh = False
    try:
        with open(DOUBAOWORK_HEARTBEAT, encoding="utf-8") as f:
            ts_str = f.read().strip()
        ts = datetime.fromisoformat(ts_str)
        age = (datetime.now() - ts).total_seconds()
        heartbeat_fresh = age <= 3600  # ≤60min
    except Exception:
        heartbeat_fresh = False
    applicable = [h for h in HOOKS if h[0] in
                  {"rule_three_layer_guard.py", "card_id_guard.py"}]
    denominator = len([h for h in HOOKS if h[2]])  # 分母随 HOOKS 派生（⛔写死）·🔴待支持计入·6转录类🟡软约束不计分子
    yes = sum(1 for n, _, _, _ in applicable if n in mounted)  # 实接机械执行=2
    rate = f"{yes}/{denominator}"
    doc = documented_rate(10)  # 豆包办公列 = 表头第11列(索引10)·2/11（documented_rate 按表头列序解析·不依赖星号格式）
    _df = documented_fraction(10)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] doubaowork 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("doubaowork", yes, denominator, 10)
    detail = " | ".join(
        f"{n}:{'✅' if n in mounted else '❌'}" for n, _, _, _ in applicable
    )
    detail += " | 🟡软约束(AI自觉·不计分子):route_audit/audit_search_kb/route_guard_audit/unknown_unknown/reply_format/l3_conclusion"
    detail += " | 🔴待支持(计入分母):route_inject/miss_feeder/kb_inject/feedback_detect/rule_fragment"
    detail += f" | 心跳:{'✅新鲜≤60min' if heartbeat_fresh else '❌过期/缺失(巡逻未运行)'}"
    if doc is not None and doc != str(yes):
        msg = (
            f"[DRIFT] doubaowork 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"SSOT §二·七 豆包办公列与实盘脱节（执行证据校验·{detail}）"
        )
        print(msg)
        log_line(msg)
        if fix:
            fix_ssot_rate("doubaowork", yes, denominator, 10)
            missing = [n for n, _, _, _ in applicable if n not in mounted]
            if missing:
                print(f"[SUGGEST] doubaowork 清单内未挂：{', '.join(missing)} —— 确认是停用(改文档注记)还是漏挂(补 patrol)")
                log_line(f"[SUGGEST] doubaowork 未挂 {missing}")
    else:
        _ok = f"[OK] doubaowork 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def traecn_actual_mounted():
    """读 Trae CN 实盘：`~/.trae-cn/hooks.json`（官方全局 Hook 配置·2026-10-09 第 20 端接入）。

    真相源=配置文件本身（对齐 zcode/workbuddy 读配置先例·hooks.json 为官方唯一挂载面，
    项目级 .trae/hooks.json 本机无）。commands 全文串包含即判挂载（含 adapter --run 的
    共脚本路径参数）。返回 04 §Hook 清单口径挂载名集合；读不到 → None。
    """
    try:
        cfg = json.load(open(os.path.expanduser("~/.trae-cn/hooks.json"), encoding="utf-8"))
    except Exception:
        return None
    corpus = []
    for groups in cfg.get("hooks", {}).values():
        for g in groups:
            for h in g.get("hooks", []):
                corpus.append(h.get("command", ""))
    blob = "\n".join(corpus)
    mounted = set()
    for name in ("route_inject_prompt.py", "route_miss_feeder.py", "kb_inject_prompt.py",
                 "route_unknown_unknown.py", "audit_search_kb.py", "route_audit.py",
                 "route_guard_audit.py", "feedback_detect.py", "rule_three_layer_guard.py",
                 "card_id_guard.py", "rule_fragment_inject.py",
                 "traecode_title_namer.py"):
        if name in blob:
            mounted.add(name)
    return mounted


def check_traecn(fix=False):
    """Trae CN 端 drift 校验（2026-10-09 第 20 端机械校验腿·皮叔令「动手」）。

    分母=12（2026-10-09 title_namer 转正 +1：traecode_title_namer UPS 实挂·自实验区迁入正式矩阵；
    前值 11 = 04 矩阵行 − reply_format/l3_conclusion 排除 − session_memory N/A
    − crossend N/A[合并单端·.trae-cn 无他端共居·2026-10-09 by Trae CN 签名排除]）：
      直挂 text 通道：route_inject / route_miss_feeder / kb_inject / rule_fragment
      直挂 Stop：route_unknown_unknown / card_id
      adapter --run 喂食（traecn_transcript_adapter）：route_audit / route_guard_audit /
        audit_search_kb / feedback_detect / rule_three_layer_guard
    对账 SSOT §二·七 Trae CN 列（col 15·12/12·2026-10-09 title_namer 转正后 by Trae CN）。
    rc 恒 0（报告制·漂移只打印+日志，--fix 才动文档）。
    """
    mounted = traecn_actual_mounted()
    if mounted is None:
        return report_source_missing("traecn", "~/.trae-cn/hooks.json",
                                     os.path.expanduser("~/.trae-cn/hooks.json"))
    items = ("route_inject_prompt.py", "route_miss_feeder.py", "kb_inject_prompt.py",
             "route_unknown_unknown.py", "audit_search_kb.py", "route_audit.py",
             "route_guard_audit.py", "feedback_detect.py", "rule_three_layer_guard.py",
             "card_id_guard.py", "rule_fragment_inject.py", "traecode_title_namer.py")
    # 分母派生自 items 本体（2026-11-17 与 zwork/minimaxcode 同批根治）：写死值在
    #   分母转正时静默不跟 ⇒ 分子>分母的自相矛盾读数。⚠️本 items 仍是 HOOKS 的第二本账
    #   （crossend N/A 排除＋端适配器名 traecode_title_namer 特判），合流属待立项，本轮只修尺不自扩面。
    denominator = len(items)
    yes = sum(1 for n in items if n in mounted)
    rate = f"{yes}/{denominator}"
    doc = documented_rate(15)  # Trae CN 列 = 第 15 个平台列（表尾·2026-10-09 插列）
    _df = documented_fraction(15)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] traecn 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("traecn", yes, denominator, 15)
    detail = " | ".join(f"{n}:{'✅' if n in mounted else '❌'}" for n in items)
    if doc is None:
        # 假绿防护：文档列解析不出 ≠ 无漂移——显形不静默（守卫规范 §3.5）
        msg = f"[WARN] traecn 文档列(col15)解析为空·无法对账——按实盘记录 {rate}（{detail}）"
        print(msg)
        log_line(msg)
        return 0
    if doc != str(yes):
        msg = (
            f"[DRIFT] traecn 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"SSOT §二·七 Trae CN 列与实盘脱节（幽灵挂载检查·{detail}）"
        )
        print(msg)
        log_line(msg)
        if fix:
            fix_ssot_rate("traecn", yes, denominator, 15)
            missing = [n for n in items if n not in mounted]
            if missing:
                print(f"[SUGGEST] traecn 清单内未挂：{', '.join(missing)} —— 确认是停用(改文档注记)还是漏挂(补 hooks.json)")
                log_line(f"[SUGGEST] traecn 未挂 {missing}")
    else:
        _ok = f"[OK] traecn 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


def minimaxcode_actual_mounted():
    """读 MiniMax Code 实盘：Plugin 包 hooks.json（~/.minimax/plugins/bulutuo-guards/hooks/hooks.json）。

    真相源=配置文件本身（对齐 traecn/zcode/workbuddy 读配置先例·本端唯一挂载面）。
    command 全文串含名即判挂载（含 adapter --run 的共脚本路径参数）。
    读不到 → None（显形不静默·守卫规范 §3.5）。
    """
    try:
        cfg = json.load(open(MINIMAX_PLUGIN_HOOKS, encoding="utf-8"))
    except Exception:
        return None
    corpus = []
    for groups in cfg.get("hooks", {}).values():
        for g in groups:
            for h in g.get("hooks", []):
                corpus.append(h.get("command", ""))
    blob = "\n".join(corpus)
    return {n for n in MINIMAX_ITEMS if n in blob}


def check_minimaxcode(fix=False):
    """MiniMax Code 端 drift 校验（第 21 端机械校验腿·2026-10-25·皮叔令「全面更新·该登记登记」）。

    分母=len(MINIMAX_ITEMS)（与其他端同口径·派生自清单本体，2026-11-17 rule_fragment_inject 转正后随其扩到 13）：
      UPS 直挂：route_inject_prompt / route_miss_feeder / kb_inject_prompt / rule_fragment_inject
      Stop 直挂：route_unknown_unknown / audit_search_kb / route_audit / route_guard_audit /
                 feedback_detect / rule_three_layer_guard / card_id_guard
      SessionStart：crossend_guard
      title_namer 族端适配器：minimaxcode_title_namer（UPS）
      ⛔ 排除三项：reply_format_guard 合法停用 / l3_conclusion_guard 全端永久关闭 /
        session_memory_quality_guard N/A（Trae Work 专属·本端无该数据结构）
    对账 SSOT §二·七 MiniMax Code 列（col 17）。
    ⛔ 判定面只有本端 Plugin hooks.json——母本 ~/.workbuddy/settings.json 是 WorkBuddy 运行时，
      本端 Plugin 不读它 ⇒ 不算本端挂载（治「靠母本挂载记本端已挂」的假绿）。
    rc 恒 0（报告制·漂移只打印+日志，--fix 才动文档）。
    """
    mounted = minimaxcode_actual_mounted()
    if mounted is None:
        return report_source_missing(
            "minimaxcode", "~/.minimax/plugins/bulutuo-guards/hooks/hooks.json",
            MINIMAX_PLUGIN_HOOKS)
    items = MINIMAX_ITEMS
    # 分母派生自 items 本体（2026-11-17 根治·与 zwork 同批）：原写死 12 ⇒ MINIMAX_ITEMS
    #   随转正扩到 13 后本端读数变成「13/12」（分子>分母＝机器字段自己说谎），同族病。
    denominator = len(items)
    yes = sum(1 for n in items if n in mounted)
    rate = f"{yes}/{denominator}"
    doc = documented_rate(17)  # MiniMax Code 列 = 第 17 个平台列（表尾·2026-10-23 加列）
    _df = documented_fraction(17)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = (f"[DRIFT-DEN] minimaxcode 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}"
               "（分子一致·分子门禁盲区·K007 分母触发腿）")
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("minimaxcode", yes, denominator, 17)
    detail = " | ".join(f"{n}:{'✅' if n in mounted else '❌'}" for n in items)
    if doc is None:
        msg = f"[WARN] minimaxcode 文档列(col17)解析为空·无法对账——按实盘记录 {rate}（{detail}）"
        print(msg); log_line(msg)
        return 0
    if doc != str(yes):
        msg = (f"[DRIFT] minimaxcode 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
               f"SSOT §二·七 MiniMax Code 列与实盘脱节（幽灵挂载检查·{detail}）")
        print(msg); log_line(msg)
        if fix:
            fix_ssot_rate("minimaxcode", yes, denominator, 17)
            missing = [n for n in items if n not in mounted]
            if missing:
                print(f"[SUGGEST] minimaxcode 清单内未挂：{', '.join(missing)}"
                      " —— 确认是停用(改文档注记)还是漏挂(补 Plugin hooks.json)")
                log_line(f"[SUGGEST] minimaxcode 未挂 {missing}")
    else:
        _ok = f"[OK] minimaxcode 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0


_AGY_AUTHOR_PARTS = {
    "crossend_guard.py": ("守卫",),
    "route_inject_prompt.py": ("Skill路由引擎", "scripts"),
    "route_miss_feeder.py": ("路由",),
    "kb_inject_prompt.py": (),
    "rule_fragment_inject.py": ("记忆蒸馏",),
    "antigravity_title_namer.py": ("adapters",),
    "route_unknown_unknown.py": ("Skill路由引擎", "scripts"),
    "audit_search_kb.py": (),
    "route_audit.py": ("Skill路由引擎", "scripts"),
    "route_guard_audit.py": ("路由",),
    "feedback_detect.py": ("记忆蒸馏",),
    "rule_three_layer_guard.py": ("守卫",),
    "card_id_guard.py": ("守卫",),
}


def _antigravity_cfg_root():
    raw = (os.environ.get("DOENGLINGZ_CONFIG_DIR")
           or os.environ.get("ANTIGRAVITY_CONFIG_DIR")
           or os.environ.get("ANTIGRAVITY_HOME"))
    return os.path.abspath(os.path.expanduser(raw)) if raw else os.path.expanduser("~/.gemini")


def _antigravity_mc_info(agy_cfg_dir=None, mc_root=None):
    """返回 (mc_root, script_center)。mc 与 script_center 必须同源配对，⛔跨来源拼接串台（issue#14 T3 实证）。"""
    _cfg_root = _antigravity_cfg_root()
    _agy_cfg = agy_cfg_dir or os.path.join(_cfg_root, "config")
    _explicit_mc = (mc_root or os.environ.get("BULUOTUO_MEMORY_CENTER", "").strip())
    if _explicit_mc:
        _mc = os.path.abspath(os.path.expanduser(_explicit_mc))
        return _mc, os.path.join(_mc, "脚本中心")
    _rp_cands = []
    if os.environ.get("BULUOTUO_RUNTIME_PATHS"):
        _rp_cands.append(os.path.expanduser(os.environ["BULUOTUO_RUNTIME_PATHS"]))
    _rp_cands += [
        os.path.join(_cfg_root, "doenglingz", "runtime_paths.json"),
        os.path.join(_agy_cfg, "doenglingz", "runtime_paths.json"),
        os.path.expanduser("~/.gemini/doenglingz/runtime_paths.json"),
        os.path.expanduser("~/.gemini/config/doenglingz/runtime_paths.json"),
    ]
    for _p in _rp_cands:
        try:
            with open(_p, encoding="utf-8") as _fh:
                _d = json.load(_fh)
            if not isinstance(_d, dict):
                continue
            _ar = _d.get("archive_root", "")
            if isinstance(_ar, str) and _ar.strip():
                _mc = os.path.abspath(os.path.expanduser(_ar.strip()))
                _sc_raw = _d.get("script_center", "")
                _sc = (os.path.abspath(os.path.expanduser(_sc_raw.strip()))
                       if isinstance(_sc_raw, str) and _sc_raw.strip()
                       else os.path.join(_mc, "脚本中心"))
                return _mc, _sc
        except Exception:
            continue
    return "", ""

def _antigravity_find_adapter(evt_cmds, agy_cfg_dir, adapter_path=None, mc_root="", sc_root=""):
    """优先取 hooks.json 命令串里实挂的适配器路径，再回落各部署位候选。"""
    if adapter_path and os.path.isfile(adapter_path):
        return os.path.abspath(adapter_path)
    _cands = []
    for _cs in evt_cmds.values():
        for _c in _cs:
            for _m in re.finditer(
                    r'"([^"]*antigravity_hook_adapter\.py)"|\'([^\']*antigravity_hook_adapter\.py)\'|([^\s"\']*antigravity_hook_adapter\.py)',
                    _c):
                _p = next((g for g in _m.groups() if g), "")
                if _p:
                    _cands.append(os.path.abspath(os.path.expanduser(_p)))
    _cands.extend([
        os.path.join(agy_cfg_dir, "hooks", "antigravity_hook_adapter.py"),
        os.path.join(sc_root, "adapters", "antigravity_hook_adapter.py") if sc_root else "",
        os.path.join(mc_root, "脚本中心", "adapters", "antigravity_hook_adapter.py") if mc_root else "",
        os.path.join(mc_root, "脚本中心", "antigravity_hook_adapter.py") if mc_root else "",
        os.path.expanduser(ANTIGRAVITY_ADAPTER),
    ])
    _seen = set()
    for _c in _cands:
        if _c and "[" not in _c and _c not in _seen:
            _seen.add(_c)
            if os.path.isfile(_c):
                return _c
    return ""


def _antigravity_script_exists(filename, adapter_file, agy_cfg_dir, mc_root, sc_root):
    """与 antigravity_hook_adapter.py 的 _resolve_script() 同款候选面（兼容作者嵌套与装机平铺）。"""
    _self_dir = os.path.dirname(adapter_file)
    _parts = _AGY_AUTHOR_PARTS.get(filename, ())
    _sc_roots = []
    for _s in (sc_root, os.path.join(mc_root, "脚本中心") if mc_root else "",
               os.path.dirname(_self_dir) if os.path.basename(_self_dir) == "adapters" else ""):
        if _s and _s not in _sc_roots:
            _sc_roots.append(_s)
    _cands = []
    for _sr in _sc_roots:
        if _parts:
            _cands.append(os.path.join(_sr, *_parts, filename))
    if mc_root:
        if _parts:
            _cands.append(os.path.join(mc_root, "脚本中心", *_parts, filename))
        _cands.extend([
            os.path.join(mc_root, "脚本中心", filename),
            os.path.join(mc_root, "数字分身", "devtools", filename),
        ])
    for _sr in _sc_roots:
        _cands.append(os.path.join(_sr, filename))
    _cands.extend([
        os.path.join(_self_dir, filename),
        os.path.join(agy_cfg_dir, "hooks", filename),
        os.path.join(os.path.dirname(_self_dir), filename),
    ])
    return any(p and "[" not in p and os.path.isfile(p) for p in _cands)


def antigravity_actual_mounted(hooks_json=None, adapter_path=None, mc_root=None, agy_cfg_dir=None):
    """读 Antigravity 实盘：hooks.json 实挂入口 + 适配器实际派发项 + 目标脚本真实可达性（issue#14 修假 0/13）。"""
    _agy_cfg = agy_cfg_dir or os.path.join(_antigravity_cfg_root(), "config")
    hj = hooks_json or os.path.join(_agy_cfg, "hooks.json")
    try:
        with open(hj, encoding="utf-8") as _fh:
            cfg = json.load(_fh)
    except Exception:
        return None
    evt_cmds = {"SessionStart": [], "PreInvocation": [], "Stop": []}
    for _grp_name, grp in cfg.items():
        if not isinstance(grp, dict):
            continue
        for evt in evt_cmds:
            for h in grp.get(evt, []) or []:
                if isinstance(h, dict) and h.get("type") == "command":
                    evt_cmds[evt].append(h.get("command", ""))
    if isinstance(cfg.get("hooks"), dict):
        for evt in evt_cmds:
            for g in cfg["hooks"].get(evt, []) or []:
                if isinstance(g, dict):
                    for h in g.get("hooks", []) or []:
                        if isinstance(h, dict) and h.get("type") == "command":
                            evt_cmds[evt].append(h.get("command", ""))

    all_blob = "\n".join(c for cs in evt_cmds.values() for c in cs)
    mounted = {n for n in ANTIGRAVITY_ITEMS if n in all_blob}

    _mc, _sc = _antigravity_mc_info(_agy_cfg, mc_root)
    ad_file = _antigravity_find_adapter(evt_cmds, _agy_cfg, adapter_path, _mc, _sc)
    if ad_file:
        try:
            with open(ad_file, encoding="utf-8") as _fh:
                adapter_src = _fh.read()
        except Exception:
            adapter_src = ""
        ss_blob = "\n".join(evt_cmds["SessionStart"])
        pre_blob = "\n".join(evt_cmds["PreInvocation"])
        stop_blob = "\n".join(evt_cmds["Stop"])
        if "antigravity_hook_adapter.py" in ss_blob and "--session-start" in ss_blob:
            if "crossend_guard.py" in adapter_src and _antigravity_script_exists(
                    "crossend_guard.py", ad_file, _agy_cfg, _mc, _sc):
                mounted.add("crossend_guard.py")
        if "antigravity_hook_adapter.py" in pre_blob and "--pre-invocation" in pre_blob:
            for item in ("route_inject_prompt.py", "route_miss_feeder.py", "kb_inject_prompt.py",
                         "rule_fragment_inject.py", "antigravity_title_namer.py"):
                if item in adapter_src and _antigravity_script_exists(item, ad_file, _agy_cfg, _mc, _sc):
                    mounted.add(item)
        if "antigravity_hook_adapter.py" in stop_blob and "--stop" in stop_blob:
            for item in ("route_unknown_unknown.py", "audit_search_kb.py", "route_audit.py",
                         "route_guard_audit.py", "feedback_detect.py", "rule_three_layer_guard.py",
                         "card_id_guard.py"):
                if item in adapter_src and _antigravity_script_exists(item, ad_file, _agy_cfg, _mc, _sc):
                    mounted.add(item)
    return mounted


def check_antigravity(fix=False, hooks_json=None, adapter_path=None, mc_root=None, agy_cfg_dir=None, ssot_path=None):
    """Antigravity 端 drift 校验（~/.gemini/config/hooks.json + antigravity_hook_adapter.py）。"""
    _agy_cfg = agy_cfg_dir or os.path.join(_antigravity_cfg_root(), "config")
    hj = hooks_json or os.path.join(_agy_cfg, "hooks.json")
    mounted = antigravity_actual_mounted(
        hooks_json=hooks_json, adapter_path=adapter_path, mc_root=mc_root, agy_cfg_dir=agy_cfg_dir)
    if mounted is None:
        return report_source_missing("antigravity", hj, hj)
    items = ANTIGRAVITY_ITEMS
    denominator = len(items)
    yes = sum(1 for n in items if n in mounted)
    rate = f"{yes}/{denominator}"
    col = 17  # Antigravity 列 = 第 17 个平台列（表尾·2026-11-26 加列）
    if ssot_path:
        _ssot = ssot_path
    elif "[" not in SSOT:
        _ssot = SSOT
    else:
        _mc_r, _ = _antigravity_mc_info(agy_cfg_dir, mc_root)
        _ssot = os.path.join(_mc_r, "记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学",
                             "04-跨端接入指南.md") if _mc_r else SSOT
    doc = documented_rate(col, ssot_path=_ssot)
    _df = documented_fraction(col, ssot_path=_ssot)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = (f"[DRIFT-DEN] antigravity 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}"
               "（分子一致·分子门禁盲区）")
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("antigravity", yes, denominator, col)
    detail = " | ".join(f"{n}:{'✅' if n in mounted else '❌'}" for n in items)
    if doc is None:
        if not os.path.isfile(_ssot):
            msg = (f"[OK] antigravity 实盘接入率 {rate}（对账基准 04-跨端接入指南.md 未随包分发/不在本机，"
                   f"跳过文档列比对·{detail}）")
        else:
            msg = f"[WARN] antigravity 文档列(col{col})解析为空·无法对账——按实盘记录 {rate}（{detail}）"
        print(msg); log_line(msg)
        return 0
    if doc != str(yes):
        msg = (f"[DRIFT] antigravity 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
               f"SSOT §二·七 Antigravity 列与实盘脱节（{detail}）")
        print(msg); log_line(msg)
        if fix:
            fix_ssot_rate("antigravity", yes, denominator, col)
            missing = [n for n in items if n not in mounted]
            if missing:
                print(f"[SUGGEST] antigravity 清单内未挂：{', '.join(missing)}"
                      " —— 确认是停用(改文档注记)还是漏挂(补 hooks.json/adapter)")
                log_line(f"[SUGGEST] antigravity 未挂 {missing}")
    else:
        _ok = f"[OK] antigravity 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)
    return 0



ZWORK_RECEIPT = os.path.expanduser(
    "~/Library/Application Support/AutoClaw-official/doenglingz/installed_manifest.json")
ZWORK_AGENTS_MD = os.path.expanduser("[记忆共享中心]/AutoClaw/AGENTS.md")
ZWORK_SOUL_MD = os.path.expanduser("[记忆共享中心]/AutoClaw/SOUL.md")
ZWORK_SPEC = os.path.expanduser("[记忆共享中心]/数字分身/童灵·人格规格书.md")
ZWORK_SLICES_MANIFEST = os.path.expanduser(
    "[记忆共享中心]/数字分身/K2切片蒸馏/slices/manifest.json")
ZWORK_W2_HEARTBEAT = os.path.expanduser(
    "[记忆共享中心]/数字分身/scripts/last_run_doenglingz_slice_watch.ts")
ZWORK_ROUTE_ENDPOINTS = os.path.expanduser(
    "[记忆共享中心]/自定义层/待完成工作/路由家族/route_endpoints.json")
ZWORK_CONFIG_ROOT = os.path.expanduser("~/Library/Application Support/AutoClaw-official")


def check_zwork(fix=False):
    """Zwork 端 drift 校验（第 19 端机械校验腿·2026-10-25·皮叔令「要机械」）。

    本端=平台托管型软约束端（capability.yaml 端声明 hooks_event/hook_stdout_inject/
    settings_json=false·10-25 配置根 find 复核无任何 hooks/settings 面）⇒ Hook
    分子=0 是「装不上」的平台边界如实读数（分母随 HOOKS 派生·现 13·🔴待支持计入分母·
    对齐 SSOT 口径），⛔不是缺口。
    机械核验对象=童灵包 v2.1.3 真接入承载（10-12 起在端·回执 install_receipt.py 产出
    ⛔禁手写）：8 件承载逐项机械判（回执 verdict/missing + 组件在盘 + K2 标记对 +
    准则节 + SOUL 锚 + 切片 src_hash + W2 心跳 + 观测层）+ 无 hook 面（出现即红=
    漂移方向只许偏红）。
    对账 SSOT §二·七 Zwork 列（col 14）：接入率 0/13（分母派生·2026-11-17 起，立项时 0/12）+ 端承载 +8
    （panel_snapshot v0.9.14 extra 同源·口径=installed capabilities+components+twin_core）。
    rc 恒 0（报告制·漂移只打印+日志，--fix 才动文档）。
    """
    import hashlib
    checks = []   # (承载件名, ok, detail)

    # 1) 安装回执（机器产出·禁手写）
    try:
        man = json.load(open(ZWORK_RECEIPT, encoding="utf-8"))
        ok = (man.get("verdict") == "ok"
              and man.get("counts", {}).get("required_missing") == 0
              and man.get("counts", {}).get("components_missing") == 0)
        checks.append(("安装回执", ok,
                       "v%s verdict=%s required_missing=%s" % (
                           man.get("package_version"), man.get("verdict"),
                           man.get("counts", {}).get("required_missing"))))
    except Exception as e:
        checks.append(("安装回执", False, "读取失败:%s" % e))
        man = {}

    # 2-6) 组件 5 件在盘（挂载态≠执行态·路径可达性是一等判据·v1.3.150）
    comps = [c for c in (man.get("components") or {}).values()
             if isinstance(c, dict) and c.get("status") == "installed" and c.get("path")]
    for c in comps:
        p = c["path"]
        checks.append(("组件在盘:" + os.path.basename(p.rstrip("/")), os.path.exists(p), p))

    # 7) K2 恒驻核标记对（awareness 承载·查①判据）
    n = 0
    try:
        content = open(ZWORK_AGENTS_MD, encoding="utf-8", errors="ignore").read()
        for marker in ("K2 core_slice 开始", "K2 core_slice 结束",
                       "L6 反向约束 开始", "L6 反向约束 结束"):
            if marker in content:
                n += 1
        gd = content.count("buluotuo:execution-guidelines-v1")
    except Exception:
        gd = -1
    checks.append(("K2标记对(awareness)", n == 4, "%d/4" % n))
    # 8) 执行准则节（custom_directive 承载）
    checks.append(("执行准则节(custom_directive)", gd >= 2, "锚点%d" % gd))
    # 9) SOUL 锚（端实体）
    try:
        soul = open(ZWORK_SOUL_MD, encoding="utf-8", errors="ignore").read()
        sok = "把沉淀当资产" in soul
    except Exception:
        sok = False
    checks.append(("SOUL锚(端实体)", sok, "在位" if sok else "缺失"))
    # 10) 切片新鲜度（twin_core·查②判据）
    try:
        now = hashlib.sha256(open(ZWORK_SPEC, "rb").read()).hexdigest()[:12]
        man_h = json.load(open(ZWORK_SLICES_MANIFEST, encoding="utf-8")).get("src_hash")
        fresh = now == man_h
        checks.append(("切片新鲜度(twin_core)", fresh,
                       "FRESH" if fresh else "STALE now=%s manifest=%s" % (now, man_h)))
    except Exception as e:
        checks.append(("切片新鲜度(twin_core)", False, "读取失败:%s" % e))
    # 11) W2 心跳（自愈同步·<25h 容忍）
    try:
        age_h = (__import__("time").time() - os.path.getmtime(ZWORK_W2_HEARTBEAT)) / 3600
        checks.append(("W2心跳", age_h < 25, "%.1fh前" % age_h))
    except Exception as e:
        checks.append(("W2心跳", False, "读取失败:%s" % e))
    # 12) 观测层 active
    try:
        row = json.load(open(ZWORK_ROUTE_ENDPOINTS, encoding="utf-8")).get("Zwork") or {}
        checks.append(("观测层(route_endpoints)", row.get("status") == "active",
                       "status=%s" % row.get("status")))
    except Exception as e:
        checks.append(("观测层(route_endpoints)", False, "读取失败:%s" % e))
    # 13) 无 hook 注册面=平台边界（机械确认 Hook 分子 0 的成因·出现 hook 面则偏红人工复核）
    hook_face = [p for p in (
        os.path.join(ZWORK_CONFIG_ROOT, "settings.json"),
        os.path.join(ZWORK_CONFIG_ROOT, "hooks.json")) if os.path.exists(p)]
    checks.append(("无hook面(平台边界)", not hook_face,
                   "无注册面✅" if not hook_face else "出现%s→需人工复核" % hook_face))

    # 端承载计数 = 与 panel_snapshot v0.9.14 extra 完全同口径（一读数两源律·同一机械源）：
    # installed capabilities（实体判据通过才计）+ installed components（在盘才计）+ twin_core（FRESH 才计）
    # 回执/SOUL锚/W2心跳/观测层/无hook面 = 护栏判据·⛔计入承载（否则两本账：判据项 12 ≠ 承载件 8）
    cap_installed = [c for c in (man.get("capabilities") or [])
                     if isinstance(c, dict) and c.get("status") == "installed"]
    _chk = {name: ok for name, ok, _ in checks}
    _cap_map = {"awareness": "K2标记对(awareness)",
                "custom_directive": "执行准则节(custom_directive)"}
    cap_ok = sum(1 for c in cap_installed if _chk.get(_cap_map.get(c.get("key"), ""), False))
    comps_ok = sum(1 for c in comps if os.path.exists(c.get("path", "")))
    twin_ok = 1 if _chk.get("切片新鲜度(twin_core)", False) else 0
    承载_ok = cap_ok + comps_ok + twin_ok
    detail = " | ".join("%s:%s(%s)" % (name, "✅" if ok else "❌", d)
                        for name, ok, d in checks)

    # SSOT 对账（col 14 = Zwork 列）
    yes = 0            # Hook 分子：无 hook 注册面 ⇒ 0（平台边界·非缺口·分母随 HOOKS 派生）
    # 2026-11-17 Qoder Desktop 治尺：原写死 12 ⇒ HOOKS 转正扩项时本端分母静默不跟（=本次根治的
    #   「漏项对仪器结构性看不见」同族病·只是发生在自己腿上）。改由 HOOKS 派生，⛔人肉填。
    denominator = len([h for h in HOOKS if h[2]])
    doc = documented_rate(14)
    _df = documented_fraction(14)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = ("[DRIFT-DEN] zwork 纯分母变更：文档 %s vs 计算 %d/%d（分子一致·分子门禁盲区）"
               % (_df, yes, denominator))
        print(_dm); log_line(_dm)
        if fix:
            fix_ssot_rate("zwork", yes, denominator, 14)
    try:
        cell = open(SSOT, encoding="utf-8").read()
        zcell = ""
        for line in cell.splitlines():
            if line.strip().startswith("|") and line.strip().lstrip("|").strip().startswith("接入率"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if 14 < len(cells):
                    zcell = cells[14]
                break
        extra_in_doc = re.search(r"\+(\d+)", zcell)
        extra_doc = int(extra_in_doc.group(1)) if extra_in_doc else None
    except Exception:
        extra_doc = None
    if extra_doc is not None and extra_doc != 承载_ok:
        _dm = ("[DRIFT-EXTRA] zwork 端承载：文档 +%d vs 机械核验 %d —— SSOT 与实盘脱节"
               % (extra_doc, 承载_ok))
        print(_dm); log_line(_dm)
    if doc is None:
        msg = ("[WARN] zwork 文档列(col14)解析为空·无法对账——按实盘记录 端承载 %d/8·"
               "%d-Hook 0/%d 平台边界（%s）" % (承载_ok, denominator, denominator, detail))
        print(msg); log_line(msg)
        return 0
    if doc != str(yes):
        msg = ("[DRIFT] zwork 实测 %d-Hook %d/%d(平台边界) ≠ 文档记录 %s/%d —— "
               "SSOT §二·七 Zwork 列与实盘脱节（%s）" % (denominator, yes, denominator, doc, denominator, detail))
        print(msg); log_line(msg)
        if fix:
            fix_ssot_rate("zwork", yes, denominator, 14)
    else:
        _ok = ("[OK] zwork 接入率 %d/%d 无漂移（平台边界·装不上非缺口）·"
               "端承载机械核验 %d/8（%s）" % (yes, denominator, 承载_ok, detail))
        print(_ok); log_line(_ok)
    return 0


def documented_fraction(col, ssot_path=None):
    """纯分母变更腿（2026-10-09·皮叔令「立项·按K007做完」·K007 v1.1 声明值对账固定项反哺缺口）。
    返回接入率行第 col 列的 "N/M" 全分数；解析失败 → None（显形不静默·守卫规范 §3.5）。
    缺口根因：documented_rate 只取分子 → 分母单变（如 title_namer 转正 +1）时分子门禁全盲、
    --fix 不触发、文档分母滞留旧值（登记表与实盘脱钩=C-206 同族病）。"""
    try:
        txt = open(ssot_path or SSOT, encoding="utf-8").read()
    except Exception:
        return None
    for line in txt.splitlines():
        if not line.strip().startswith("|"):
            continue
        if not line.strip().lstrip("|").strip().startswith("接入率"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col < len(cells):
            m = re.search(r"(\d+)/(\d+)", cells[col])
            if m:
                return m.group(0)
        return None
    return None



# SSOT 写锁（跨平台·2026-11-05 SSOT柱子拆解·模块1：fix_ssot_rate 原为裸 read-modify-write，
#   并发 --fix 会丢更新/写半行；对齐 search_kb.py v2.2.10 flock+msvcrt 降级形态）
try:
    import fcntl
    def _ssot_flock_ex(_fh): fcntl.flock(_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    def _ssot_flock_un(_fh): fcntl.flock(_fh, fcntl.LOCK_UN)
    _SSOT_HAS_LOCK = True
except ImportError:
    try:
        import msvcrt
        def _ssot_flock_ex(_fh): msvcrt.locking(_fh, msvcrt.LK_NBLCK, 1)
        def _ssot_flock_un(_fh): pass
        _SSOT_HAS_LOCK = True
    except ImportError:
        _SSOT_HAS_LOCK = False
        def _ssot_flock_ex(_fh): pass
        def _ssot_flock_un(_fh): pass


def _ssot_acquire(timeout=5.0):
    """取 SSOT 排它写锁·有界重试·fail-open：成功返锁文件对象，超时返 None。"""
    try:
        lf = open(SSOT + ".fix.lock", "a")
    except Exception:
        return None
    if not _SSOT_HAS_LOCK:
        return lf  # 无锁能力环境：不加锁仍走原子写（至少保证无半行）
    import time as _t
    _dl = _t.time() + timeout
    while True:
        try:
            _ssot_flock_ex(lf.fileno())
            return lf
        except OSError:
            if _t.time() >= _dl:
                try:
                    lf.close()
                except Exception:
                    pass
                return None
            _t.sleep(0.05)


def _ssot_release(lf):
    if lf is None:
        return
    try:
        _ssot_flock_un(lf.fileno())
    except Exception:
        pass
    try:
        lf.close()
    except Exception:
        pass


def fix_ssot_rate(args_src, yes, denominator, col):
    """--fix 自动同步 SSOT 接入率行的对外入口（加锁包装·2026-11-05）。
    read-modify-write 全程持排它锁；取锁超时→fail-open 跳过（守 Hook 三纪律·不阻断对话收尾）。"""
    # 2026-11-30 Qwen Work 端实测根治（承 2026-11-29 13e0c6313 的回归）：
    #   该 commit 把本护栏判据从 "[记忆共享中心]"（=**真·占位符**）改成
    #   "~/个人AI档案"（=**作者态真源的绝对路径**）⇒ 意图是「消除硬编码作者路径」
    #   （可移植），但**方法错了**：作者态真源本就长这样 ⇒ 护栏在作者机**恒真**
    #   ⇒ 全端 `--fix` 机械回写通道自 2026-11-29 起**全死**（实证：11-17 的 qoder-desktop
    #   12/12→13/13 机械回写发生在该 commit 之前；本轮 --fix 静默 return False）。
    #   正解＝判据取「路径含**未展开的方括号占位符**」这一形态（与具体端名/绝对路径无关）：
    #     装机前 `[记忆共享中心]/…` 命中 ⇒ 拦（不静默产生包内脏文件·原意保留）
    #     作者态 `/Users/<用户名>/[记忆共享中心]/记忆蓝图/…` 不命中 ⇒ 放行（机械回写恢复）
    #   ⛔ 同时保留「路径存在且可写」的兜底（真·读不到就不写）。
    if "[" in SSOT and "]" in SSOT:  # 未展开的方括号占位符（装机前形态）
        return False
    if not os.path.isfile(SSOT):
        return False
    _lf = _ssot_acquire()
    if _lf is None:
        log_line("[platform_adaptation_check:fix] 取 SSOT 写锁超时/不可得→fail-open 跳过（不硬写）")
        return False
    try:
        return _fix_ssot_rate_inner(args_src, yes, denominator, col)
    finally:
        _ssot_release(_lf)


def _fix_ssot_rate_inner(args_src, yes, denominator, col):
    """--fix 模式：自动同步 SSOT §二·七 接入率行（低风险·可逆·机械替换）。

    同时更新分子和分母（如 13/13 → 12/12），确保分母随 Hook 清单变化。
    高风险场景（settings.json 缺 Hook）仅报告建议，不自动改配置。
    
    列定位方式：与 documented_rate 一致，按表格单元格分割（| 分隔），
    第 col 个平台列 = 目标列（col 从 1 起，索引 0 是行名）。
    """
    try:
        txt = open(SSOT, encoding="utf-8").read()
    except Exception:
        log_line(f"[platform_adaptation_check:fix] SSOT 读取失败→跳过自动修复")
        return False

    lines = txt.splitlines()
    fixed = False
    for i, line in enumerate(lines):
        # 2026-10-09 Trae CN 修（严格行定位·与 documented_rate 同款）：首单元格=「接入率」才认，
        # 防自核签名行（含"接入率重估"）抢匹配致 --fix 空转假绿。
        if not line.strip().startswith("|"):
            continue
        if not line.strip().lstrip("|").strip().startswith("接入率"):
            continue
        # 按表格单元格分割（与 documented_rate 一致）
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col < len(cells):
            raw = cells[col]
            # 匹配 N/M 模式（不依赖 ** 包裹）
            m = re.search(r"(\d+)/(\d+)", raw)
            if m:
                old_num = m.group(1)
                old_den = m.group(2)
                # 同时更新分子和分母
                if old_num != str(yes) or old_den != str(denominator):
                    new_rate = f"{yes}/{denominator}"
                    # 替换原单元格中的 N/M
                    new_cell = raw[:m.start()] + new_rate + raw[m.end():]
                    # pct 腿（同轮·K007 分母腿配套）：首个百分比重算（只动引导段第一个 · 防注释区误伤）
                    mp = re.search(r"[（(]\s*\d{1,3}\s*[%％]\s*[）)]", new_cell)
                    if mp and mp.start() < m.start() + 40:
                        npct = round(int(yes) * 100 / int(denominator))
                        new_cell = new_cell[:mp.start()] + f"({npct}%)" + new_cell[mp.end():]
                    cells[col] = new_cell
                    # 重新组装行
                    new_line = "| " + " | ".join(cells) + " |"
                    lines[i] = new_line
                    fixed = True
                    log_line(f"[FIX] {args_src} SSOT 接入率自动同步：{old_num}/{old_den}→{new_rate}")
        break

    if fixed:
        try:
            import tempfile as _tf
            _dir = os.path.dirname(SSOT) or "."
            _mode = 0o644
            try:
                _mode = os.stat(SSOT).st_mode & 0o777
            except Exception:
                pass
            fd, tmp = _tf.mkstemp(dir=_dir, prefix=".ssotfix_", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
                try:
                    os.chmod(tmp, _mode)  # 保持原文件权限（mkstemp 默认 0600·不降权限）
                except Exception:
                    pass
                os.replace(tmp, SSOT)  # POSIX/Win 皆原子替换·读者不见半行
            except Exception:
                try:
                    os.remove(tmp)
                except Exception:
                    pass
                raise
            print(f"[FIXED] {args_src} SSOT §二·七 接入率已自动同步为 {yes}/{denominator}")
            return True
        except Exception:
            log_line(f"[platform_adaptation_check:fix] SSOT 写入失败→跳过")
    return False



def absorb_scan(src_key):
    """FU-79腿（2026-10-02·Qoder CN·皮叔拍板）：本端缺项 × 别端已落地 × 本端形态线索。
    只读显形，⛔不参与分子/判据/exit 码——四动作协议动作 2·3 的机械承接件（v1.3.94 声明的『腿』）。
    数据源=同一张 SSOT 对比表（同源律：与 documented_rate 同表同列序）。"""
    try:
        txt = open(SSOT, encoding="utf-8").read()
    except Exception:
        print("[ABSORB] SSOT 不可读→如实报告读取失败（不谎称零缺口）")
        return 0
    lines = txt.splitlines()
    header_i = None
    for i, l in enumerate(lines):
        if "Hook 脚本" in l and "Qoder Desktop" in l and l.strip().startswith("|"):
            header_i = i
            break
    if header_i is None:
        print("[ABSORB] 表头缺失（形状损坏·非零缺口）")
        return 0
    cols = [c.strip().strip("*").strip() for c in lines[header_i].strip().strip("|").split("|")]
    disp = {"qoder-cn": "Qoder CN", "qoder-desktop": "Qoder Desktop", "hermes": "Hermes",
            "workbuddy": "WorkBuddy", "zcode": "ZCode", "dsh": "DSH", "autoclaw": "AutoClaw",
            "lobsterai": "LobsterAI", "traework": "Trae Work", "doubaowork": "豆包办公",
            "teleagent": "TeleAgent", "catpaw": "CatPaw", "workbuddyai": "WorkBuddy AI",
            "zwork": "Zwork", "traecn": "Trae CN"}.get(src_key, src_key)
    tgt_col = None
    for j, c in enumerate(cols):
        if j > 0 and disp.lower() in c.lower():
            tgt_col = j
            break
    if tgt_col is None:
        print(f"[ABSORB] 列「{disp}」不在表头（表形状变更·判据未随对象演化防线）")
        return 0
    gaps = []
    for l in lines[header_i + 1:]:
        if not l.strip().startswith("|"):
            continue
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cells) <= tgt_col or "接入率" in cells[0]:
            continue
        row = cells[0]
        hook = next((h for h in HOOKS if h[0] in row), None)
        if hook is None:
            continue
        mine = cells[tgt_col]
        if mine.startswith("✅") or "**✅" in mine[:6] or "⛔" in mine or "N/A" in mine or "排除分母" in mine:
            continue
        done_by = [cols[j] for j in range(1, len(cells)) if j != tgt_col and (cells[j].startswith("✅") or cells[j].startswith("**✅"))]
        hints = mine[:60]
        gaps.append((hook[0], hook[1], "、".join(done_by)[:80] or "（无端落地）", hints))
    print(f"[ABSORB] {disp} 缺项 × 别端已落地 × 本端形态线索（只读·不计分子·{len(gaps)} 项）")
    for g in gaps:
        print(f"  - {g[0]}（{g[1]}）｜已落地：{g[2]}｜本端格实录：{g[3]}")
    if not gaps:
        print("  （0 项——若表损坏请以 --src 模式交叉佐证）")
    return 0


def _absorb_selftest():
    """出厂夹具（§3.0·5）：正例抓缺口/不误伤/归属正确 + 变异承重自证（T4）。"""
    # 自测埋点隔离（2026-12-06 统一机制·承 guard_invocation_logger v1.2）：本件 __main__ 的 finally
    #   调 _guard_log_exit() 写 guard_invocations 台账（缺省 hook_auto），消费侧
    #   记忆蒸馏/evolution_deviation.py L779-780 以 trigger_source=="hook_auto" 计愿景①分子、
    #   _total 计所有行 ⇒ 自测每跑一次分子分母同增＝读数偏乐观。此处把埋点台账重定向到临时目录：
    #   ⛔碰真台账、⛔不靠 --source 取值域拒绝（不产生 logger 失败）。不设该 env 时生产落点逐字不变；
    #   自测内子进程 env 由 os.environ 派生 ⇒ 一处顶置覆盖全部再起进程。
    import tempfile as _tf_inj
    os.environ["GUARD_INVOCATION_DIR"] = os.path.join(_tf_inj.gettempdir(), "guard_invocations_selftest")
    import tempfile, io, contextlib
    ok = fail = 0
    fixture = """| Hook 脚本 | Qoder Desktop | Alpha | Beta | Gamma |
|------|------|------|------|
| crossend_guard.py（SessionStart） | ✅ 已挂 | ✅ 已挂 | 🔴 待支持（无事件） | ⛔ N/A 排除分母 |
| kb_inject_prompt.py（UserPromptSubmit） | ✅ | ✅ | ⏳ 待适配 | ✅ |
| card_id_guard.py（Stop） | ✅ | ✅ | ✅ | ✅ |
| 接入率（分母=11） | 11/11 | 2/11 | 1/10 |
"""
    global SSOT
    keep = SSOT
    try:
        fd, p = tempfile.mkstemp(suffix=".md"); os.close(fd)
        SSOT = p; open(p, "w").write(fixture)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            absorb_scan("beta")
        out = buf.getvalue()
        tests = [
            ("T1 抓缺口（crossend 🔴 + kb_inject ⏳ 显形）", "crossend_guard.py" in out and "kb_inject_prompt.py" in out),
            ("T2 不误伤（✅行不报）", "card_id_guard" not in out),
            ("T3 别端落地归属（Alpha 列）", "Alpha" in out),
        ]
        for name, cond in tests:
            print(("✅ " if cond else "❌ ") + name); ok += cond; fail += (not cond)
        os.remove(p)
        fd, p2 = tempfile.mkstemp(suffix=".md"); os.close(fd)
        SSOT = p2; open(p2, "w").write(fixture.replace("✅ 已挂 | 🔴 待支持（无事件） | ⛔", "✅ 已挂 | ✅ 已挂 | ⛔"))
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            absorb_scan("beta")
        mut_ok = ("crossend_guard.py" not in buf2.getvalue()) and ("kb_inject_prompt.py" in buf2.getvalue())
        print(("✅ " if mut_ok else "❌ ") + "T4 变异承重（置假可红）")
        ok += mut_ok; fail += (not mut_ok)
        os.remove(p2)
    finally:
        SSOT = keep
    print(f"_absorb_selftest: {ok} passed / {fail} failed")
    return 0 if fail == 0 else 1



# ── 禁设台账核查（2026-10-10·Qoder CN D3 轮·§二·廿一 法则1 机制化）──────────
# 病根：禁止面（退役/永久关闭的守卫与钩子）此前只活在两处散文里——04 表行 +
# HOOKS 列表注释——散文不是判据：checker 不消费它，禁设复活无人机械可见（§二·廿一
# 「禁止类知识必须落盘成台账，源码只读台账」立的法由本函数自证）。
def _resolve_retired_ledger():
    """同级优先，向上最多 3 层查包根随包台账（修子目录副本自测缺伴生件假崩·行为对作者源同级优先不变）。"""
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.join(here, "retired-hooks.json")
    if os.path.isfile(cand):
        return cand
    d = here
    for _ in range(3):
        d = os.path.dirname(d)
        cand = os.path.join(d, "retired-hooks.json")
        if os.path.isfile(cand):
            return cand
    return os.path.join(here, "retired-hooks.json")


RETIRED_LEDGER = _resolve_retired_ledger()


def _antigravity_selftest():
    """issue#14 出厂夹具：装机平铺全识别 / 缺 SSOT 不 WARN / 真缺件仍 DRIFT 点名 / 作者嵌套兼容。"""
    import tempfile, shutil, io, contextlib
    os.environ["GUARD_INVOCATION_DIR"] = os.path.join(tempfile.gettempdir(), "guard_invocations_selftest")
    tmp = tempfile.mkdtemp(prefix="agy_selftest.")
    _keep_rp = os.environ.get("BULUOTUO_RUNTIME_PATHS")
    os.environ["BULUOTUO_RUNTIME_PATHS"] = os.path.join(tmp, "no-runtime-paths.json")
    global LOG
    _keep_log = LOG
    LOG = os.path.join(tmp, "selftest.log")
    results = []

    def chk(name, cond, detail=""):
        results.append((name, bool(cond), detail))

    def _mk_hooks(agy_cfg, adapter_file):
        os.makedirs(os.path.join(agy_cfg, "hooks"), exist_ok=True)
        with open(adapter_file, "w", encoding="utf-8") as f:
            f.write("# stub adapter\n" + " ".join(ANTIGRAVITY_ITEMS) + "\n")
        hj = os.path.join(agy_cfg, "hooks.json")
        cfg = {
            "agy-session-start": {"SessionStart": [{"type": "command", "command": 'python3 "%s" --session-start' % adapter_file}]},
            "agy-pre-invocation": {"PreInvocation": [{"type": "command", "command": 'python3 "%s" --pre-invocation' % adapter_file}]},
            "agy-stop": {"Stop": [{"type": "command", "command": 'python3 "%s" --stop' % adapter_file}]},
        }
        with open(hj, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False)
        return hj

    try:
        # 场景 A：装机态平铺（含带空格路径与引号命令串）
        base_a = os.path.join(tmp, "dir with space")
        mc_a = os.path.join(base_a, "mc")
        agy_a = os.path.join(base_a, "gemini", "config")
        sc_a = os.path.join(mc_a, "脚本中心")
        os.makedirs(sc_a)
        hj_a = _mk_hooks(agy_a, os.path.join(agy_a, "hooks", "antigravity_hook_adapter.py"))
        _flat_targets = [n for n in ANTIGRAVITY_ITEMS if n not in ("crossend_guard.py", "antigravity_title_namer.py")]
        for _n in _flat_targets:
            open(os.path.join(sc_a, _n), "w").write("# x")
        for _n in ("crossend_guard.py", "antigravity_title_namer.py"):
            open(os.path.join(agy_a, "hooks", _n), "w").write("# x")

        m1 = antigravity_actual_mounted(hooks_json=hj_a, mc_root=mc_a, agy_cfg_dir=agy_a)
        chk("AGY-T1 装机平铺全识别 13/13", m1 is not None and sum(1 for n in ANTIGRAVITY_ITEMS if n in m1) == 13,
            "missing=%s" % [n for n in ANTIGRAVITY_ITEMS if m1 and n not in m1])

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc2 = check_antigravity(hooks_json=hj_a, mc_root=mc_a, agy_cfg_dir=agy_a,
                                    ssot_path=os.path.join(mc_a, "no-ssot.md"))
        o2 = buf.getvalue()
        chk("AGY-T2 缺随包外 SSOT⇒rc=0 报实盘 13/13 且无 [WARN]/[DRIFT]",
            rc2 == 0 and "13/13" in o2 and "未随包分发" in o2 and "[WARN]" not in o2 and "[DRIFT]" not in o2,
            "rc=%s out=%s" % (rc2, o2))

        # 负例：真缺 2 件 ⇒ 检测器必须识别缺失并在有 SSOT 时报 [DRIFT] 点名（防把判据改瞎）
        for _n in ("feedback_detect.py", "card_id_guard.py"):
            os.remove(os.path.join(sc_a, _n))
        m3 = antigravity_actual_mounted(hooks_json=hj_a, mc_root=mc_a, agy_cfg_dir=agy_a)
        hdr = "| Hook 脚本 | " + " | ".join("P%d" % i for i in range(1, 18)) + " |"
        sep = "|---|" + "---|" * 17
        row = "| 接入率 | " + " | ".join(["0/13"] * 16 + ["13/13"]) + " |"
        ssot_a = os.path.join(mc_a, "ssot.md")
        open(ssot_a, "w", encoding="utf-8").write(hdr + "\n" + sep + "\n" + row + "\n")
        buf3 = io.StringIO()
        with contextlib.redirect_stdout(buf3):
            rc3 = check_antigravity(hooks_json=hj_a, mc_root=mc_a, agy_cfg_dir=agy_a, ssot_path=ssot_a)
        o3 = buf3.getvalue()
        chk("AGY-T3 真缺 2 件负例⇒实测 11/13 且 [DRIFT] 点名缺件（⛔改瞎）",
            m3 is not None and "feedback_detect.py" not in m3 and "card_id_guard.py" not in m3
            and "[DRIFT]" in o3 and "11/13" in o3 and "feedback_detect.py:❌" in o3 and "card_id_guard.py:❌" in o3,
            "out=%s" % o3)

        # 场景 B：作者嵌套布局（脚本中心/<子目录>/ + adapters/）
        mc_b = os.path.join(tmp, "mc_author")
        agy_b = os.path.join(tmp, "gemini_author", "config")
        sc_b = os.path.join(mc_b, "脚本中心")
        os.makedirs(os.path.join(sc_b, "adapters"), exist_ok=True)
        hj_b = _mk_hooks(agy_b, os.path.join(sc_b, "adapters", "antigravity_hook_adapter.py"))
        for _n, _parts in _AGY_AUTHOR_PARTS.items():
            _d = os.path.join(sc_b, *_parts) if _parts else sc_b
            os.makedirs(_d, exist_ok=True)
            open(os.path.join(_d, _n), "w").write("# x")
        m4 = antigravity_actual_mounted(hooks_json=hj_b, mc_root=mc_b, agy_cfg_dir=agy_b)
        chk("AGY-T4 作者嵌套布局全识别 13/13", m4 is not None and sum(1 for n in ANTIGRAVITY_ITEMS if n in m4) == 13,
            "missing=%s" % [n for n in ANTIGRAVITY_ITEMS if m4 and n not in m4])

        m5 = antigravity_actual_mounted(hooks_json=os.path.join(tmp, "absent-hooks.json"))
        chk("AGY-T5 hooks.json 不存在⇒返回 None（走 report_source_missing 显形）", m5 is None, repr(m5))
    finally:
        LOG = _keep_log
        if _keep_rp is None:
            os.environ.pop("BULUOTUO_RUNTIME_PATHS", None)
        else:
            os.environ["BULUOTUO_RUNTIME_PATHS"] = _keep_rp
        shutil.rmtree(tmp, ignore_errors=True)

    bad = [x for x in results if not x[1]]
    for nm, ok, detail in results:
        print("{} {}{}".format("✅" if ok else "❌", nm, "" if ok else " ｜" + detail[:200]))
    print("_antigravity_selftest: {} passed / {} failed".format(len(results) - len(bad), len(bad)))
    return 1 if bad else 0



def _load_retired_ledger(ledger_path=None, home=None):
    """返回 (ledger|None, err_kind, err_msg)。缺账语义分态：作者态=🔴（法则失效）·
    装机态=⚠️ 静默跳（台账不随包属既定设计·⛔不拿作者法绑架端机）。"""
    ledger_path = ledger_path or RETIRED_LEDGER
    home = home or os.path.expanduser("~")
    try:
        with open(ledger_path, encoding="utf-8") as f:
            return json.load(f), None, ""
    except FileNotFoundError:
        author_side = os.path.isdir(os.path.expanduser("[记忆共享中心]"))
        if author_side:
            return None, "red", ("🔴 禁设台账缺失——§二·廿一 法则1 失效面（源码读不到台账=禁设核查"
                                 "静默变零，比无台账更毒：消费者以为有闸）：%s" % ledger_path)
        return None, "skip", "⚠️ 禁设台账 absent（装机态合法·作者态必在）·本项静默跳"
    except Exception as e:
        return None, "red", "🔴 禁设台账不可解析：%s" % e


def check_retired(ledger_path=None, home=None, doc_path=None, verbose=True):
    """五态核查：①台账在且可解析 ②条目四字段齐 ③entity_deleted=零复活
    ④exit0_stub=只活在白名单路径+行数≤max+无must_not_contain ⑤台账name⊆04文档表。
    返回异常数（0=全绿）。夹具缝=三入参可注入（--retired-selftest 消费）。"""
    import glob as _glob
    home = home or os.path.expanduser("~")
    ledger, kind, msg = _load_retired_ledger(ledger_path, home)
    if kind == "skip":
        if verbose:
            print("  " + msg)
        return 0
    if kind == "red":
        if verbose:
            print("  " + msg)
        return 1
    doc = doc_path or os.path.join(
        home, "[记忆共享中心]/记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/04-跨端接入指南.md")
    doctxt = ""
    try:
        doctxt = open(doc, encoding="utf-8").read()
    except Exception:
        pass
    noise = ("记忆琥珀", "存档包", "/归档", ".bak", "sessions", "workspace",
             ".openclaw-attachments", "__pycache__", "backup",
             # 2026-10-20：以下不是运行面（发布库=包快照·评估库=报告·日志=流水），
             # 全树扫它们既慢又会产生"包内副本=复活"的语义假红
             "发布库", "评估知识库", "工作日志", "记忆蒸馏")

    # 2026-10-20 性能根治（Stop 钩子实测 52-70s > 60s 超时线）：
    # 旧实现=每个退役名 × 11 个根各跑一次 recursive glob（实测 1.87M 次 stat·98s/轮）。
    # 修法=每个根只 os.walk 一次建 basename 索引（剪 noise 目录），按名查表；
    # 语义不变（同 noise 过滤·同匹配名），⛔不改变命中的定义。
    _idx_cache = {}

    def _index_dir(root):
        if root in _idx_cache:
            return _idx_cache[root]
        idx = {}
        if not os.path.isdir(root):
            _idx_cache[root] = idx
            return idx
        # 重依赖/缓存目录一律不可能是"钩子复活"的落点（.hermes 28.7万件/.workbuddy 17.6万件
        # 绝大部分住在这里）；剪掉它们把每轮 Stop 的索引成本压到可用范围，判据面不变。
        _prune = {"node_modules", ".venv", "venv", ".git", "cache", "logs", "dist",
                  "build", "__pycache__", ".cache", "site-packages", "tools"}
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns
                      if d not in _prune and not any(n.strip("/") in d for n in noise)]
            for fn in fns:
                fp = os.path.join(dp, fn)
                if any(n in fp for n in noise):
                    continue
                idx.setdefault(fn, []).append(fp)
        _idx_cache[root] = idx
        return idx

    def _hits(patterns):
        out = []
        for pat in patterns:
            if "/**/" in pat:
                root, name = pat.split("/**/", 1)
                out.extend(_index_dir(root).get(name, []))
            else:
                for fp in _glob.glob(pat, recursive=True):
                    if any(n in fp for n in noise):
                        continue
                    out.append(fp)
        return out

    problems = 0
    for item in ledger.get("retired_hooks", []):
        name = item.get("name", "?")
        miss = [k for k in ("name", "decision", "form", "ref") if not item.get(k)]
        if miss:
            problems += 1
            if verbose:
                print("  🔴 [%s] 台账字段缺失：%s" % (name, miss))
            continue
        form = item["form"]
        if form == "entity_deleted":
            hits = _hits([os.path.join(home, d, "**", name) for d in
                         (".qoder-cn", ".workbuddy", ".qoder", ".trae-cn", ".zcode",
                          ".openclaw-autoclaw", ".hermes", ".dsh", ".claude", ".codex")]
                        + [os.path.join(os.path.expanduser("[记忆共享中心]"), _d, "**", name)
                           for _d in ("脚本中心", "技能配置", "数字分身")])
            if hits:
                problems += 1
                if verbose:
                    print("  🔴 [%s] entity_deleted 复活于：%s"
                          % (name, [h.replace(home, "~") for h in hits[:4]]))
        elif form == "exit0_stub":
            allow = [os.path.realpath(os.path.expanduser(p)) for p in item.get("allowed_paths", [])]
            files = _hits([os.path.join(os.path.expanduser("[记忆共享中心]"), _d, "**", name)
                           for _d in ("脚本中心", "技能配置", "数字分身")]
                          + [os.path.join(home, d, "**", name) for d in
                             (".qoder-cn", ".workbuddy", ".qoder", ".trae-cn", ".zcode",
                              ".openclaw-autoclaw", ".hermes", ".dsh")])
            for fp in files:
                if any(os.path.realpath(fp).startswith(a) for a in allow):
                    if os.path.exists(fp):
                        txt = open(fp, encoding="utf-8", errors="ignore").read()
                        if (len(txt.splitlines()) > item.get("max_stub_lines", 30)
                                or any(t in txt for t in item.get("must_not_contain", []))):
                            problems += 1
                            if verbose:
                                print("  🔴 [%s] 桩形态破形（超行数或含阻断token）：%s"
                                      % (name, fp.replace(home, "~")))
                    continue
                problems += 1
                if verbose:
                    print("  🔴 [%s] 桩出现在非白名单位：%s" % (name, fp.replace(home, "~")))
        if doctxt and name not in doctxt:
            problems += 1
            if verbose:
                print("  🟡 [%s] 两本账漂移：台账条目未同现于 04 文档表（%s）" % (name, os.path.basename(doc)))
    if verbose:
        print(("  ✅ 禁设台账核查通过（%d 条）" % len(ledger.get("retired_hooks", [])))
              if problems == 0 else "  🔴 禁设台账 %d 项异常" % problems)
    return problems


def _retired_selftest():
    """出厂夹具（§3.9 判据完备性：每个红灯分支都要有能置假的用例·R5 变异自证）。"""
    # 自测埋点隔离（2026-12-06 统一机制·承 guard_invocation_logger v1.2）：本件 __main__ 的 finally
    #   调 _guard_log_exit() 写 guard_invocations 台账（缺省 hook_auto），消费侧
    #   记忆蒸馏/evolution_deviation.py L779-780 以 trigger_source=="hook_auto" 计愿景①分子、
    #   _total 计所有行 ⇒ 自测每跑一次分子分母同增＝读数偏乐观。此处把埋点台账重定向到临时目录：
    #   ⛔碰真台账、⛔不靠 --source 取值域拒绝（不产生 logger 失败）。不设该 env 时生产落点逐字不变；
    #   自测内子进程 env 由 os.environ 派生 ⇒ 一处顶置覆盖全部再起进程。
    import tempfile as _tf_inj
    os.environ["GUARD_INVOCATION_DIR"] = os.path.join(_tf_inj.gettempdir(), "guard_invocations_selftest")
    import tempfile
    import shutil as _sh
    ok = 0
    total = 5
    tmp = tempfile.mkdtemp(prefix="retired-selftest-")
    try:
        home = os.path.join(tmp, "home")
        arch = os.path.expanduser("[记忆共享中心]")
        ledger = json.load(open(RETIRED_LEDGER, encoding="utf-8"))
        lg = os.path.join(tmp, "retired-hooks.json")
        json.dump(ledger, open(lg, "w", encoding="utf-8"))
        doc = os.path.join(tmp, "04doc.md")
        open(doc, "w", encoding="utf-8").write(
            "\n".join(r["name"] for r in ledger["retired_hooks"]))
        def t(name, cond):
            nonlocal ok
            print(("  ✅ " if cond else "  🔴 ") + name)
            if cond:
                ok += 1
        # R1 正例：干净态=0
        t("R1 正例·无复活→0 异常", check_retired(lg, home, doc, verbose=False) == 0)
        # R2 复活：entity_deleted 件出现在端 hooks 位
        d = os.path.join(home, ".qoder-cn", "hooks")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "reply_format_guard.py"), "w").write("sys.exit(2)")
        t("R2 负例·reply_format 复活必红", check_retired(lg, home, doc, verbose=False) >= 1)
        os.remove(os.path.join(d, "reply_format_guard.py"))
        # R3 桩破形：白内位塞 >max 行/含 exit2
        s = os.path.join(arch, "技能配置/triwich/scripts")
        os.makedirs(s, exist_ok=True)
        open(os.path.join(s, "l3_conclusion_guard.py"), "w").write(
            ("x = 1" + chr(10)) * 40 + "sys.exit(2)")
        t("R3 负例·桩含 sys.exit(2)/超行必红", check_retired(lg, home, doc, verbose=False) >= 1)
        os.remove(os.path.join(s, "l3_conclusion_guard.py"))
        # R4 两本账漂移：04 文档表缺条目名
        open(doc, "w", encoding="utf-8").write("空表")
        t("R4 负例·台账name缺席04表必显形", check_retired(lg, home, doc, verbose=False) >= 1)
        open(doc, "w", encoding="utf-8").write(
            "\n".join(r["name"] for r in ledger["retired_hooks"]))
        # R5 变异自证：作者态缺账=🔴（不是静默绿）
        t("R5 变异·作者态台账缺失=红非静默", check_retired(os.path.join(tmp, "nope.json"), home, doc, verbose=False) >= 1)
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    print("=== 禁设台账自测 %d/%d ===" % (ok, total))
    return ok == total


SRC_ALIASES = {"qoderdesktop": "qoder-desktop"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="workbuddy",
                    choices=["workbuddy", "hermes", "qoder-desktop", "qoderdesktop", "qoder-cn", "dsh", "zcode", "autoclaw", "lobsterai", "traework", "doubaowork", "workbuddyai", "traecn", "minimaxcode", "zwork", "antigravity", "qwenwork"],
                    help="平台源：workbuddy=读 ~/.workbuddy/settings.json；hermes=读 config.yaml plugins.enabled；qoder-desktop=读 ~/.qoder/settings.json；qoder-cn=读 ~/.qoder-cn/settings.json；dsh=读插件 index.js 实盘（STOP_GUARDS+pre-step）；zcode=读 ~/.zcode/cli/config.json hooks.events 实盘；autoclaw=读 openclaw.json+patrol 实盘（2026-08-22 第7端）；lobsterai=读 openclaw.json plugins.allow+patrol+state/hooks 实盘（2026-08-22 第8端）；traework=读 route_traework_patrol.sh 实盘（2026-08-22 第9端·Trae Work 无 hooks 平台边界·守卫全挂 patrol 拉模式）；doubaowork=读 route_doubaowork_patrol.sh 实盘+心跳（2026-08-25 第10端·豆包办公无 hooks+无 session_memory·仅2文件级守卫可机械执行·执行证据校验路径不读配置文件）；workbuddyai=读 ~/.workbuddy-ai/settings.json（2026-09-11 第18端·WorkBuddy AI 国际版·与国内版同 schema 同代码双发行版）；traecn=读 ~/.trae-cn/hooks.json 实盘（2026-10-09 第20端·Trae CN 合并版·6事件命令式 Hook·分母11·crossend N/A·Stop 正文类经 traecn_transcript_adapter --run 承载）；zwork=读童灵包安装回执+端实体机械核验（2026-10-25 第19端·平台托管型软约束端·无 hook 注册面=0/12 平台边界·承载 8 件逐项机械判）")
    ap.add_argument("--fix", action="store_true",
                    help="自动修复模式：实测接入率与SSOT文档不一致时自动同步文档（低风险）；settings.json 缺 Hook 仅报告建议（高风险）")
    ap.add_argument("--absorb", metavar="SRC", help="FU-79腿：本端缺项×别端已落地 只读显形（不计分子·不改文件）")
    ap.add_argument("--absorb-selftest", action="store_true", help="absorb_scan 出厂夹具+变异承重自证")
    ap.add_argument("--retired", action="store_true",
                    help="禁设台账独立核查（2026-10-10 §二·廿一 机制化·rc≠0=复活/破形/漂移）")
    ap.add_argument("--retired-selftest", action="store_true",
                    help="check_retired 出厂夹具+变异自证（R1-R5·含『缺账必红』承重）")
    ap.add_argument("--self-test", action="store_true", dest="self_test_all",
                    help="统一自测口：一次跑完 absorb＋retired＋antigravity 三组出厂夹具（接 guard_selftest_check 发现面）")
    ap.add_argument("--antigravity-selftest", action="store_true", dest="antigravity_selftest",
                    help="Antigravity 实盘核验出厂夹具（issue#14）")
    args = ap.parse_args()
    args.src = SRC_ALIASES.get(args.src, args.src)

    if args.absorb_selftest:
        return _absorb_selftest()
    if args.absorb:
        return absorb_scan(args.absorb)
    if args.retired_selftest:
        return 0 if _retired_selftest() else 1
    if args.antigravity_selftest:
        return _antigravity_selftest()
    if args.self_test_all:
        # 统一自测口（2026-12-06 B-2 同族接线）：聚合器 discover 每文件只执行一个旗，
        #   故本旗跑全部出厂夹具，rc 任一组红即非 0。原单组旗保留（生产/文档零变化）。
        r1 = _absorb_selftest()
        r2 = 0 if _retired_selftest() else 1
        r3 = _antigravity_selftest()
        return 0 if (r1 == 0 and r2 == 0 and r3 == 0) else 1
    if args.retired:
        return 1 if check_retired() else 0
    _rp = check_retired()
    if _rp:
        print("🔴 [禁设台账] %d 项异常（见上·⛔退役守卫重挂=踩 §3.4·扩/退役裁决·处置先查本台账）" % _rp)
    if args.src == "hermes":
        return check_hermes()
    if args.src == "dsh":
        return check_dsh(fix=args.fix)
    if args.src == "autoclaw":
        return check_autoclaw(fix=args.fix)
    if args.src == "lobsterai":
        return check_lobsterai(fix=args.fix)
    if args.src == "traework":
        return check_traework(fix=args.fix)
    if args.src == "doubaowork":
        return check_doubaowork(fix=args.fix)
    if args.src == "traecn":
        return check_traecn(fix=args.fix)
    if args.src == "minimaxcode":
        return check_minimaxcode(fix=args.fix)
    if args.src == "zwork":
        return check_zwork(fix=args.fix)
    if args.src == "antigravity":
        return check_antigravity(fix=args.fix)
    if args.src == "qwenwork":
        return check_qwenwork(fix=args.fix)

    # 平台参数：配置文件 / SSOT 列 / 分母是否含 crossend（Qoder Desktop/CN 专属适用）
    if args.src == "qoder-desktop":
        cfg_path, col, denom_all = QODER_SETTINGS, 1, True
    elif args.src == "qoder-cn":
        cfg_path, col, denom_all = QODERCN_SETTINGS, 2, True
    elif args.src == "zcode":
        # ZCode（第13端·2026-08-22）：crossend N/A（Qoder 系专属）→ 分母=适用项；
        # ZCode 列=表末第 9 列（documented_rate 按接入率行第 col 个 **N/M 解析）
        cfg_path, col, denom_all = ZCODE_CONFIG, 9, False
    elif args.src == "workbuddyai":
        # WorkBuddy AI 国际版（第 18 端·2026-09-11）：读 ~/.workbuddy-ai/settings.json
        # 列=表末第 13 列；crossend 无 SessionStart 事件 → 计入分母（与国内版同口径）
        cfg_path, col, denom_all = WBAI_SETTINGS, 13, False
    else:
        cfg_path, col, denom_all = SETTINGS, 3, False

    try:
        with open(cfg_path) as f:
            settings = json.load(f)
    except Exception:
        return report_source_missing(args.src, "配置文件", cfg_path)

    mounted, dead_only, unverified_only = actual_mounted(settings)
    # 2026-10-09 童灵根治 WB 端聚合器误报：WB 端 UserPromptSubmit 已收敛为单出口
    # ups_aggregator.py（内部并发跑 11 组 provider），route_inject_prompt / route_miss_feeder /
    # kb_inject_prompt / session_title_namer 四件作为 provider 被聚合器实跑
    # （非 settings.json 顶层独立挂载）。旧提取按顶层命令子串匹配 → 四件全 ❌ → 虚假 8/12 漂移。
    # 修法：聚合器确已实挂（命令串含 ups_aggregator.py）则按适配器名承认可其承载的四件，
    # 避免把「聚合承载」误判成「未接入」（C-206 登记表与实盘脱钩同族病）。
    if args.src == "workbuddy":
        ups_carried = {"route_inject_prompt.py", "route_miss_feeder.py",
                       "kb_inject_prompt.py", "session_title_namer 族",
                       # 2026-11-17 Qoder Desktop 补：rule_fragment 系 ups_aggregator PROVIDERS
                       # 第 152 行成员（台账 2026-11-15 18:04 实证 ran=true/ok=true/2777B）——
                       # 转正入分母后若不补认，WB 顶层零命中即被判"未接入"=同款聚合承载假缺。
                       "rule_fragment_inject.py"}
        _s, _u, _d = classify_entries(settings)
        ups_mounted = any("ups_aggregator.py" in c for _, c in _s) or \
                      any("ups_aggregator.py" in c for _, c in _u)
        if ups_mounted:
            mounted |= ups_carried
        # 2026-11-17 Qoder Desktop 根治 WB Stop 侧同族假红（既存 5/12 DRIFT 真因）：
        # WB Stop 已收敛为单出口 stop_hook_aggregator.py（顶层仅 1 条），其承载面写在同目录
        # stop_hooks_registry.json（33 项）——顶层子串匹配判据读不到 ⇒ 7 件共享 Stop 全 ❌。
        # ⛔不硬编码承载集合（防名册变更后再成第二本账）：从 settings 里的聚合器命令反推
        # registry 路径，逐件以名册为承载证据；名册读不到则不 credit 且显形（不假绿优先）。
        _agg_cmd = next((c for _, c in (_s + _u + _d) if "stop_hook_aggregator.py" in c), "")
        if _agg_cmd:
            _reg = os.path.join(os.path.dirname(os.path.abspath(
                _agg_cmd.split("python3 ")[-1].split()[0])), "stop_hooks_registry.json")
            stop_carried = set()
            try:
                _items = json.load(open(_reg, encoding="utf-8"))
                _items = _items if isinstance(_items, list) else \
                    _items.get("hooks", _items.get("items", []))
                stop_carried = {i.get("name", "") if isinstance(i, dict) else str(i)
                                for i in _items}
            except Exception as _e:
                _w = (f"[WARN] workbuddy Stop 聚合承载证据源不可读（{_reg}: {_e}）"
                      f"——不 credit 承载件（⛔不假绿），7 件 Stop 按未接入计")
                print(_w); log_line(_w)
            if stop_carried:
                mounted |= {n for n, _, _, _ in HOOKS
                            if any(n.replace(".py", "") in s for s in stop_carried)}
    # 2026-10-23 童灵根治 国际版 title_namer 假缺 1：国际版适配器名=wbai_title_namer.py，
    # 不含字面串 "session_title_namer"→match_hooks 恒 ❌（实证：本会话标题即由该钩子写入
    # workbuddy.db sessions.custom_title）。按 HOOKS 清单第 140 行注记"各端适配器名特判"补认，
    # 口径同 workbuddy 端 ups_carried——把「别名不匹配」误判成「未接入」= C-206 同族病。
    if args.src == "workbuddyai":
        _s2, _u2, _d2 = classify_entries(settings)
        if any("wbai_title_namer" in c for _, c in _s2) or \
           any("wbai_title_namer" in c for _, c in _u2):
            mounted.add("session_title_namer 族")
    # 2026-10-23 Qoder Desktop title_namer 适配器（qoderdesktop_title_namer.py）：
    # 与 wbai 同族——适配器别名不含 "session_title_namer" 字面串，按 HOOKS 注记特判补认。
    if args.src == "qoder-desktop":
        _s3, _u3, _d3 = classify_entries(settings)
        _ups_cmd = next((c for _, c in (_s3 + _u3)
                         if "ups_aggregator.py" in c and "--profile qoderdesktop" in c), "")
        if _ups_cmd:
            mounted |= qoder_ups_carried(_ups_cmd)
        if any("qoderdesktop_title_namer" in c for _, c in _s3) or \
           any("qoderdesktop_title_namer" in c for _, c in _u3):
            mounted.add("session_title_namer 族")
    # 2026-10-25 ZCode title_namer 适配器（zcode_title_namer.py·v0.9.2 同族第四例）：
    # 与 wbai/qoderdesktop 同病——适配器别名不含 "session_title_namer" 字面串，match_hooks 恒 ❌
    # →面板 11/12 缺 1 假缺（实证：zcode_title_namer.py 实挂 config.json UserPromptSubmit·
    # 本会话标题即其产物）。按 HOOKS 注记"各端适配器名特判"补认，口径同 wbai/qoderdesktop。
    if args.src == "zcode":
        _s4, _u4, _d4 = classify_entries(settings)
        # 2026-12-20·ZCode：UPS 收敛为单出口聚合器后，共享分母项由 ZCODE_PROVIDERS 名册承载（同 qoder 分支先例）
        _ups_cmd = next((c for _, c in (_s4 + _u4)
                         if "ups_aggregator.py" in c and "--profile zcode" in c), "")
        if _ups_cmd:
            mounted |= qoder_ups_carried(_ups_cmd, profile="zcode")
        # 2026-12-26·ZCode：Stop 收敛为单入口聚合器后，共享分母里的 Stop 件由 stop_hook_aggregator 名册承载
        _stop_cmd = next((c for _, c in (_s4 + _u4)
                          if "stop_hook_aggregator.py" in c and "--profile zcode" in c), "")
        if _stop_cmd:
            mounted |= zcode_stop_carried(_stop_cmd)
        if any("zcode_title_namer" in c for _, c in _s4) or \
           any("zcode_title_namer" in c for _, c in _u4):
            mounted.add("session_title_namer 族")
    # 2026-10-25 Qoder CN title_namer 适配器（qodercn_title_namer.py·v0.9.3 同族第五例）：
    # 同日全端排摸坐实——矩阵行 L209 QCN ✅（09-20 实挂 record-only）vs 校验器 ❌（无特判）
    # vs SSOT 登记同错 11/12 =「无漂移」三面一致地错。补认口径同上。
    # （AutoClaw/LobsterAI/Trae Work 的 title_namer ❌ 为矩阵行明记「未接·计入分母」=真缺非假缺·不特判）
    if args.src == "qoder-cn":
        _s5, _u5, _d5 = classify_entries(settings)
        _ups_cmd = next((c for _, c in (_s5 + _u5)
                         if "ups_aggregator.py" in c and "--profile qodercn" in c), "")
        if _ups_cmd:
            mounted |= qoder_ups_carried(_ups_cmd, profile="qodercn")
        # Stop 已收敛为单一聚合器：真实 provider 在端配置根的花名册里，
        # ⛔不能再按 settings 顶层子串判 7 件 Stop 未接入（与 WB 同型假红）。
        _stop_cmd = next((c for _, c in (_s5 + _u5 + _d5)
                          if "stop_hook_aggregator.py" in c), "")
        if _stop_cmd:
            _agg_path = _stop_cmd.split("python3 ")[-1].split()[0]
            _reg_candidates = [
                os.path.join(os.path.dirname(os.path.abspath(_agg_path)),
                             "stop_hooks_registry.json"),
                os.path.expanduser("~/.qoder-cn/stop_hooks_registry.json"),
            ]
            _reg = next((p for p in _reg_candidates if os.path.isfile(p)), "")
            if _reg:
                try:
                    _items = json.load(open(_reg, encoding="utf-8"))
                    _items = _items if isinstance(_items, list) else \
                        _items.get("hooks", _items.get("items", []))
                    _names = {i.get("name", "") if isinstance(i, dict) else str(i)
                              for i in _items}
                    mounted |= {n for n, _, _, _ in HOOKS
                                if any(n.replace(".py", "") in s for s in _names)}
                except Exception as _e:
                    _w = (f"[WARN] qoder-cn Stop 聚合承载证据源不可读（{_reg}: {_e}）"
                          f"——不 credit 承载件（⛔不假绿）")
                    print(_w); log_line(_w)
            else:
                _w = ("[WARN] qoder-cn Stop 聚合器已挂但花名册不可读"
                      "——不 credit 承载件（⛔不假绿）")
                print(_w); log_line(_w)
        if any("qodercn_title_namer" in c for _, c in _s5) or \
           any("qodercn_title_namer" in c for _, c in _u5):
            mounted.add("session_title_namer 族")
    # 分母 = len(hooks_eff)（含 crossend_guard·随 HOOKS 清单派生，2026-11-17 起 13）
    # crossend_guard 定位：跨工具中立守卫（多工具共居家目录均需）
    # 🔴待支持（因平台功能不支持）计入分母·N/A排除分母
    # 2026-09-12：端级合法停用排除分母（SRC_EXCLUDED·如 zcode 的 l3_conclusion）
    hooks_eff = [h for h in HOOKS if h[0] not in SRC_EXCLUDED.get(args.src, set())]
    denominator = len(hooks_eff)
    yes = sum(1 for n, _, _, _ in hooks_eff if n in mounted)
    applicable_filter = list(range(len(hooks_eff)))
    rate = f"{yes}/{denominator}"

    # 形态告警独立于接入率：接入率对得上不代表挂载会执行。
    # 2026-08-30 根治——旧实现"命令子串命中=已挂载"把扁平死形态算进分子，
    # 造成面板全绿而产品实跑半数没跑（本端 9 条·详见 qodercn_config_guard.py 辖区）。
    if dead_only:
        shape_msg = (
            f"[SHAPE] {args.src} {len(dead_only)} 个 Hook 为扁平死形态"
            f"（事件数组条目缺 hooks:[{{type:\"command\",…}}] 包裹）→ ⛔不计入分子：{sorted(dead_only)} "
            f"—— 产品不报错、不执行、无痕迹；修法=补包裹形态"
        )
        print(shape_msg)
        log_line(shape_msg)
    if unverified_only:
        uv_msg = (
            f"[SHAPE?] {args.src} {len(unverified_only)} 个 Hook 包裹形态缺 type=\"command\""
            f"→ {sorted(unverified_only)} —— 该形态在本端是否被执行未实测，"
            f"暂计入分子（⛔不据本端外推判死），须以本端产品回执证活"
        )
        print(uv_msg)
        log_line(uv_msg)

    doc = documented_rate(col)
    _df = documented_fraction(col)
    if _df is not None and _df.split("/")[0] == str(yes) and _df.split("/")[1] != str(denominator):
        _dm = f"[DRIFT-DEN] {args.src} 纯分母变更：文档 {_df} vs 计算 {yes}/{denominator}（分子一致·分子门禁盲区·K007 分母触发腿 2026-10-09）"
        print(_dm); log_line(_dm)
        if args.fix:
            fix_ssot_rate(args.src, yes, denominator, col)
    detail = " | ".join(
        f"{hooks_eff[i][0]}:{'✅' if hooks_eff[i][0] in mounted else '❌'}" for i in applicable_filter
    )

    if doc is not None and doc != str(yes):
        msg = (
            f"[DRIFT] {args.src} 实测 {rate} ≠ 文档记录 {doc}/{denominator} —— "
            f"{cfg_path} 与 SSOT §二·七 脱节，需同步文档（{detail}）"
        )
        print(msg)
        log_line(msg)
        # --fix 模式：低风险自动同步 SSOT 文档
        if args.fix:
            fix_ssot_rate(args.src, yes, denominator, col)
            # 高风险：settings.json 缺 Hook → 仅报告建议，不自动改配置
            missing = [hooks_eff[i][0] for i in applicable_filter if hooks_eff[i][0] not in mounted]
            if missing:
                print(f"[SUGGEST] {args.src} 缺失 Hook：{', '.join(missing)} —— 建议手动补挂（不自动修改配置）")
                log_line(f"[SUGGEST] {args.src} 缺失 {len(missing)} 个 Hook：{missing}")
    else:
        _ok = f"[OK] {args.src} 接入率 {rate} 无漂移（{detail}）"
        print(_ok); log_line(_ok)

    return 0



# ── 布洛陀发布包·路径覆盖层 ──────────────────────────────────
# 装包时安装器生成本机实况的 path_override.py，把上面这些
# **作者态落点**（"[记忆共享中心]/…"）改成本机值或哨兵路径。
# ⛔ 本块必须留在**所有模块级常量之后**——插早了会被后面的定义覆盖回去。
# 作者侧运行（开发工具/ 下）时 path_overlay 不可达 ⇒ ImportError ⇒ 原样运行。
try:
    from path_overlay import apply_override
    apply_override(globals())
except ImportError:
    pass
if __name__ == "__main__":
    _rc = 0
    # 自测口与钩子口分离（2026-12-06·照 card_id_guard 先例）：下方「检红 rc 归 0」是 Stop 钩子
    #   的 fail-open 平台契约，⛔动一字；但 --self-test/--absorb-selftest/--retired-selftest 是
    #   人工/聚合器口，红必须回真 rc——否则本件自测再怎么红，聚合器按 rc 判都读成绿（假绿）。
    _SELFTEST_RUN = any(a in sys.argv for a in ("--self-test", "--absorb-selftest", "--retired-selftest", "--antigravity-selftest"))
    if _SELFTEST_RUN:  # 2026-12-06 补漏（Stop 家族体检·B-2 同族接线）：埋点重定向原先只在自测函数
        #   内部设，实测「自测口 + main 早崩」仍向真台账灌 1 行 hook_auto（跑前/跑后计数差=1，
        #   跑通版差=0）——把顶置提到 __main__ 的自测判定处，覆盖整条自测路径含早崩；
        #   ⛔钩子口不设（无自测旗时 env 不出现，缺省落点表达式逐字不变＝生产零变化）。
        import tempfile as _tf_inj2
        os.environ.setdefault("GUARD_INVOCATION_DIR", os.path.join(
            _tf_inj2.gettempdir(), "guard_invocations_selftest"))
    try:
        _rc = main()
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else 0
        # 步2(2026-10-07 v? 报警噪声根治卡·你令彻底做完):检红rc归0——平台契约下 exit≠0专留真崩,
        #   检红可见性=输出红行+台账(_guard_log_exit/.out/patrol log);⛔不减一行红输出。
        # rc语义边界(2026-11-05 残留项收口·设计取舍非缺陷·勿改成非0)：
        #   [DRIFT] 红行=暴露「注册滞后」(实盘≠SSOT §二·七)。rc=0 仅表示本轮检测不阻断
        #   对话(Hook fail-open)，⛔不代表 SSOT 已同步、更不代表面板已刷新。
        #   处置路径：低风险(纯文档同步)由 --fix 端自动收敛；高风险(缺 Hook)仅 [SUGGEST] 报告。
        #   单写入点现状：SSOT 自动写入仅 qoder-cn 一端(settings.json --src qoder-cn --fix)带 --fix，他端只检不写。
        #   fix_ssot_rate 现已加跨平台锁(2026-11-05)，扩多端 --fix 的并发丢更新前置已解除；
        #   ⚠️是否放开他端 --fix 属未决设计项(见任务卡/FU-244·涉多端并发写 SSOT 与 install 台账 sha)，待你裁。
        if _rc == 1 and not _SELFTEST_RUN:
            _rc = 0

    except Exception as _e_crash:
        _rc = 0
        if _SELFTEST_RUN:
            # 真崩与判红可区分：钩子口照旧 fail-open 退 0；自测口显形并非 0（⛔把崩读成绿）
            print("\u26d4 platform_adaptation_check 自测异常退出（非判红·是真崩）：%r" % (_e_crash,))
            _rc = 1
    finally:
        _guard_log_exit(_rc)
    sys.exit(_rc)
