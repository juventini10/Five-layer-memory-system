#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""install_scripts.py — 布洛陀「脚本体系」安装器（包根·单一数据源）

用法：
    python3 install_scripts.py "<记忆共享中心绝对路径>"
    python3 install_scripts.py --dry-run "<记忆共享中心绝对路径>"

做三件事（幂等·可重复跑·重跑即修复）：
    ① 生成脚本中心    <记忆共享中心>/脚本中心/     ← references/scripts 全量 + references/hooks
    ①a 数字分身套件   <记忆共享中心>/数字分身/     ← references/digital-twin（scripts/devtools/gates/k2造芯/hexaco答题件）
    ①b 规则层数据     <记忆共享中心>/记忆规则/     ← rule_*.yaml + 三层规则文件
    ② 部署钩子副本    ~/.workbuddy/hooks/…          ← 按下方 ROSTER 表（主件 + 同目录依赖）
    ③ 注册 settings.json hooks                      ← 同一个 ROSTER 表驱动

🌐 多端语义（--platform <端ID>）：
    ①②③ 是「有 hook 事件端」的完整链；①/①a/①b 是**与端无关的公共资产**，任何端都装。
    无 hook 事件的端（hooks_event=false）只跳过 ②③，①/①a/①b 照常——
    端特有部分（规则落盘 / launchd patrol 等）由 adapters/<端>/<install_entry> 承载。

🔑 设计约束（根治「名册有、文件没搬」缺口）：
    ROSTER 是**唯一数据源**——②搬运与③注册读同一个数组，物理上不可能出现
    「已注册但没有文件」或「有文件但没注册」。新增/删除钩子只改这一处。

判据依据：布洛陀安装包设计通用规范 条文1「出包判据 = 端用户侧设施可达性」——
    凡注册进 settings.json 的钩子，其执行文件必须先落在端用户可达路径。

作者：布洛陀体系 | 版本：1.0.0 | 日期：2026-09-21
"""

import argparse
import ast
import io
import glob
import json
import re
import os
import shutil
import stat
import pathlib
import datetime
import hashlib
import sys
# Windows 控制台默认 cp1252/cp936，强制 stdout/stderr UTF-8（同包 data_contamination_check.py 先例）
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

PKG = os.path.dirname(os.path.abspath(__file__))
PLACEHOLDER = "[记忆共享中心]"
# 三源目录同名冲突闸的排除面：OS/运行时自造元数据不是版本资产（⛔判「滞后副本」无语义）。
# 消费方 = deploy_script_center；与 mirror-sync `purge_package_junk` 的确定性垃圾面同判据。
PKG_CONFLICT_OS_META = {".DS_Store", "Thumbs.db", "desktop.ini"}
# 2026-10-26（zhangyan#2 根治）：守护日志中心占位符 → 用户机绝对路径。
# launchd 不展开 ~，渲染必须是绝对路径；目录由 write_user_versions 创建（施工项 F）。
LOG_CENTER_PLACEHOLDER = "[日志中心]"
# 2026-10-27（G路径体检 C7-2）：日志中心按平台派生——原无条件写 macOS 形态，
#   Windows 端会建出 C:\\Users\\<user>\\Library\\Logs\\buluotuo（mac 目录族误落·单平台假设）。
if os.name == "nt":
    LOG_CENTER_PATH = os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "buluotuo", "Logs")
else:
    LOG_CENTER_PATH = os.path.expanduser("~/Library/Logs/buluotuo")
# 2026-10-10 十一轮：畸形前缀归一化（双拼病防御）——旧模板/已发布包可能残留
# 波浪号斜杠紧贴占位符的形态（deident tilde 化 + relocate 裸形态规则残留前缀），
# 纯 replace 后变 `~//Users/...`（Mac）/ `~/C:/Users/...`（Win）⇒ expanduser 静默失效。
# 替换前统一剥前缀，重装旧包也治愈存量。
TILDE_PREFIXED = "~/" + PLACEHOLDER
# 路径变量（--platform 覆盖·默认 WorkBuddy 兼容）
HOOKS_ROOT = os.path.join(os.path.expanduser("~"), ".workbuddy", "hooks")
_LANDED_INDEX = None  # P12 根治：deploy_hooks 全量落地件索引 [(rel, srcdir)]·写侧保护与指纹建档共用
# v2.0.1 多端：注册期已知端与配置根（默认 workbuddy=旧行为；--platform 分支覆盖）
_PLATFORM_ID = "workbuddy"
_CFG_ROOT_ABS = os.path.join(os.path.expanduser("~"), ".workbuddy")
# 本端 capability 全文（工单件① 数据化·2026-12-01）：端专属注册 env/args、聚合入口、核验形态等
#   机制开关一律经 `_cap_get()` 读声明，⛔再用 `_PLATFORM_ID == "<端名>"` 当判据。
#   端中立原则：adapters/<端>/capability.yaml 是唯一数据源，新端接入不改安装器。
_CAP = {}
_NT_WIRING_WARNED = set()   # 同名件只点名一次（⛔每条 ROSTER 刷一行=告警疲劳）

SETTINGS = os.path.join(os.path.expanduser("~"), ".workbuddy", "settings.json")

# ─────────────────────────────────────────────────────────────────────────
# 钩子总表（唯一数据源）：(事件, 落位子目录, 包内目录, 主件, [同目录依赖…])
#   落位子目录 "." = ~/.workbuddy/hooks/ 根；其余 = 该子目录
#   改这张表 = 同时改「搬运」与「注册」两件事
# ─────────────────────────────────────────────────────────────────────────
ROSTER = [
    # —— 布洛陀核心 ——
    ("UserPromptSubmit", "route", "references/scripts", "route_inject_prompt.py",
     ["router.py", "format_contract.py", "hook_protocol.py"]),
    ("UserPromptSubmit", "rule", "references/scripts", "rule_fragment_inject.py",
     ["rule_triggers_loader.py", "rule_triggers.yaml", "hook_protocol.py"]),
    ("UserPromptSubmit", ".", "references/scripts", "secret_key_guard.py",
     ["hook_protocol.py"]),
    ("UserPromptSubmit", ".", "references/scripts", "ttl_expiry_guard.py",
     ["hook_protocol.py"]),
    ("UserPromptSubmit", ".", "references/scripts", "session_tail_inject.py", []),
    ("Stop", ".", "references/hooks", "route_unknown_unknown.py", []),
    ("Stop", "rule", "references/scripts", "rule_three_layer_guard.py",
     ["rule_triggers_loader.py", "rule_triggers.yaml", "hook_protocol.py"]),
    ("Stop", ".", "references/scripts", "systemlog_stophook_check.py", []),
    ("Stop", ".", "references/scripts", "reply_tail_guard.py", []),
    # 2026-10-27：铁律-026 执行位随包（作者令「真的对用户有帮助就去执行」）。全端注册是安全的：
    #   取不到 last_assistant_message 载荷的端由 _load_reply() 回退原文，无签名格式即静默跳过。
    ("Stop", ".", "references/scripts", "reply_time_truth_guard.py", []),
    ("Stop", ".", "references/scripts", "post_change_guard.py", []),
    ("Stop", ".", "references/scripts", "delivery_boundary_guard.py", []),
    ("PreToolUse", ".", "references/scripts", "edit_heading_guard.py", []),
    ("PreToolUse", ".", "references/scripts", "skill_write_gate_guard.py", []),
    ("PreToolUse", ".", "references/scripts", "skill_spec_read_guard.py", []),
    ("PreToolUse", ".", "references/scripts", "grep_sandbox_guard.py", []),
    ("SessionStart", ".", "references/scripts", "crossend_guard.py", []),
    # —— 2026-10-03 补进 18 件（端中立·实测无作者侧依赖·此前"在包里但从不注册"=死件）——
    # 事件归属**取自本机 settings.json 实挂**（⛔ 不凭印象分配事件）。
    # ⚠️ 维护提醒：新增/停用只改这一处表，deploy_hooks / register_hooks / --verify 三处同源。
    ("UserPromptSubmit", ".", "references/scripts", "kb_inject_prompt.py",
     ["runtime_paths.py"]),
    ("UserPromptSubmit", ".", "references/scripts", "route_miss_feeder.py", []),
    ("PreToolUse", ".", "references/scripts", "change_reflux_guard.py", []),
    ("Stop", ".", "references/scripts", "audit_search_kb.py", []),
    ("Stop", ".", "references/scripts", "card_id_guard.py", []),
    ("Stop", ".", "references/scripts", "change_closedloop_guard.py", []),
    ("Stop", ".", "references/scripts", "design_family_guard.py", []),
    ("Stop", ".", "references/scripts", "feedback_detect.py", []),
    ("Stop", ".", "references/scripts", "guard_heartbeat_check.py", ["hook_cmd_path.py"]),
    ("Stop", ".", "references/scripts", "record_card_trigger.py", ["transcript_reader.py"]),
    # —— 对话标题自动命名（2026-10-03 补·脱敏后纳入·依赖 session_title_utils.py 同在脚本中心）——
    ("UserPromptSubmit", ".", "references/scripts", "session_title_namer.py",
     ["session_title_utils.py"]),
    ("Stop", ".", "references/scripts", "route_audit.py", ["router.py"]),
    ("Stop", ".", "references/scripts", "route_guard_audit.py", []),
    ("Stop", ".", "references/scripts", "triwich_closeout_guard.py", []),
    ("Stop", ".", "references/scripts", "vision_gate.py", []),
    ("Stop", ".", "references/scripts", "workbuddy_config_guard.py", []),
    ("Stop", ".", "references/scripts", "workbuddy_inject_chain_guard.py", ["hook_cmd_path.py"]),
    ("Stop", ".", "references/scripts", "workbuddy_skill_health_guard.py", ["skill_health_common.py"]),

    # —— 守卫族自动体检入口（2026-10-03 补·落 <MC>/数字分身/guards/）——
    # ⚠️ 跑的是「脚本中心 + guards/ 目录」下全部 *guard.sh（文件系统即真相源·新增守卫零配置接入）
    # deps=部署但不注册（Windows 承载孪生件·2026-10-11 批次6）：注册哪条由 _hook_command 按平台选
    ("Stop", ".", "references/scripts", "run_registry_guards.sh", ["run_registry_guards.ps1"]),

    # —— 数字分身（随分身启用；未部署分身者钩子会安全空转）——
    ("UserPromptSubmit", ".", "references/digital-twin/devtools", "doenglingz_inject_prompt.py",
     ["tsl_emit.py", "tsl_round.py", "tsl_relay_ready.py", "tsl_end_verify.py", "tsl_verify.py", "transcript_reader.py"]),
    # 2026-11-04 事件腿接线根治（10-13 登记「在包但各端 setup 未做」→ 腿B 判尸体的存量）：
    #   此前 promote 件随包落盘却从不注册＝文件在、腿不响。作者侧 11-04 本机实挂活证后入 ROSTER。
    #   ⚠️ matcher：ROSTER 无 matcher 列（register_hooks 生成条目不带 matcher），故本件以"全工具触发"挂载——
    #     功能安全：脚本第 5-6 行 `toolName!="Skill" → return 0` 在 _log 之前早退，不刷屏、不误升档（11-04 实证）。
    #   ⚠️ DOENGLINGZ_CONFIG_DIR 由 _hook_command 对 doenglingz_* 前缀件在非WB端自动注入；
    #     DOENGLINGZ_SRC 全 installer 0 次注入 ⇒ 装机端 promote 行落 src=unknown，
    #     属**先于本行存在的跨件存量**（同表 injector 行亦不带 --src，其 line 147 明写"判不出→不猜、按 unknown 落账·宁缺勿假"）；
    #     影响面＝审计归属读数，不影响升档（declare_guard _expected_tier 只按 session_id 取最近 d_tier 行，不比 src）。
    #     根治需给 ROSTER 加 args/env 列（涉三处同源与 injector 家族），⛔不在本行夹带——已另登待决。
    ("PreToolUse", ".", "references/digital-twin/devtools", "doenglingz_skill_onduty_tier_promote.py", []),
    ("Stop", ".", "references/digital-twin/devtools", "twin_verdict_ledger.py", []),
    ("Stop", ".", "references/digital-twin/devtools", "twin_changelog_guard.py", []),
    # 2026-11-29 全端 TSL 单生产者：所有端统一 Stop 只验与序列等值。
    ("Stop", ".", "references/digital-twin/devtools", "doenglingz_level_declare_guard.py",
     ["transcript_reader.py"]),
    ("Stop", ".", "references/digital-twin/devtools", "tsl_closeout_guard.py",
     ["tsl_tree_hook.py", "tsl_round.py", "transcript_reader.py"]),
    ("Stop", ".", "references/digital-twin/devtools", "tsl_tree_hook.py",
     ["tsl_verify.py", "tsl_round.py", "transcript_reader.py"]),
]

TEXT_EXT = (".py", ".sh", ".yaml", ".yml", ".json", ".md",
            ".ps1", ".plist", ".template", "",
            ".jsonl", ".txt", ".cmd", ".swift")  # 2026-10-20 反馈：Skill 拷贝链实际含这四类文本，
                                                 # 旧白名单外=占位符原文出包（当前 0 处·防未来静默）
            # 2026-10-11 批次6：A2/E3 根治——原白名单漏这几类，
                                               # 其中占位符永不本地化（Win 侧必错根·真机 T16 报 12 件）

# ─── R1 转义地雷根治（2026-10-11 _fill转义地雷根治卡）───────────────────
# 病根：Win 的 mc 含反斜杠，裸 replace 填进"会二次解析反斜杠"的格式面就吃字面——
#   .py 串内 \a→BEL（真机 WinError 123 实证）、C:\Users 的 \U→SyntaxError 编译即死；
#   .json 串内 \U→loads 崩、\b\f\n\r\t→静默变控制符；.yaml 双引号 scalar 同毒。
# 修法：仅对转义敏感面填入前把 mc 换正斜杠（Win32 API/Python/JSON/YAML/shell 全域接受），
#   .ps1/.plist/.md/.sh/conffiles 等展示与字面语义面保留反斜杠原样（不改变显示）。
# 本体先例：L925/955/959/969 hooks 命令串早已用 .replace("\\", "/") 同型解法。
SLASH_FILL_EXT = (".py", ".json", ".yaml", ".yml", ".template")
_FILL_REPORT = []  # R2 门禁原料：本轮被填写盘的 (path, ext)

def _mc_for(ext, mc):
    """按目标扩展名选 mc 变体：转义敏感面→正斜杠；其余→原样。"""
    return mc.replace("\\", "/") if ext in SLASH_FILL_EXT else mc

# ─────────────────────────────────────────────────────────────────────────
# 数字分身套件（2026-09-30 补部署契约·根治「入包了不活」）
#   判据＝端用户侧设施可达性：凡被端用户可见物（Skill 正文/安装文档/守卫豁免表）
#   以运行/指令形态引用的件，必须在装机态可达。落点由包内既有引用自证：
#     · checklist_backfill.py:29  → [记忆共享中心]/数字分身/scripts/verify_checklist_gate.py
#     · launchd_health_check.sh   → [记忆共享中心]/数字分身/scripts/{state_bus_sync,sync_readme_scripts_index}.py
#     · skill_spec_read_guard.py:39 / skill_write_gate_guard.py:42 → 豁免路径 /数字分身/scripts/
#   未列入本表的 digital-twin/scripts 件＝作者侧运营工具（造评测集/发布灰度/多端巡检/
#   launchd 自检），已由 mirror-manifest 的 digitaltwin-scripts@v2（intersection_only）
#   排除出包——它们对端用户零用户。
# ─────────────────────────────────────────────────────────────────────────
DT_SUITE = {
    # Skill 运行依赖（good-good-study / growth-box / daily-buddy / triwich 引用）
    "scripts": ("count_card_topic.py", "auto_pass_audit.py", "batch_auto_pass.py",
                "job_probation_check.py", "job_audit_check.py",
                "error_candidate_miner.py", "verify_checklist_gate.py",
                "state_bus_sync.py",          # growth-box SKILL.md:540 硬指令「晋升后必须 --update」
                "doenglingz_drift_check_remind.py",
                "com.doenglingz.drift-check-remind.plist.template",
                # 2026-10-19 Q3路线C装机周期守护两件（声明见 digital-twin/guardians.json·Q6门禁②对账）
                "com.doenglingz.slice-watch.plist.template",
                "slice-watch-install-task.ps1",
                # 2026-10-21 G2装机对等·蒸馏调度月拍守护两件（声明见 guardians.json·维护方令「必须让win和MAC用户都正常使用」）
                "com.buluotuo.distill-scheduler.plist.template",
                "distill-scheduler-install-task.ps1",
                # K2 造芯链路引用（立场卡 triggers 机械核验 / H4 冲突样本采集）
                "blank_claim_guard.py", "h4_sample_log.py"),
    # 童灵治理套件（守护/闸门运行器/TSL 报告器）
    #   · doenglingz_guard.py ＝ gates/G2.json 的 delegate（红线触碰检查实现）
    #     且被 adapters/lobsterai/setup.sh 复制进插件 lib/
    #   · shadow_append.py ＝ daily-buddy 的 SHADOW.md 合法写入口（Skill 明载必走）
    "devtools": ("doenglingz_guard.sh", "doenglingz_guard.py", "gate_runner.py",
                 "doenglingz_tsl_report.py", "shadow_append.py",
                 # 2026-09-30 纳管 by ZCode（发布者令「评估ZCode能否经安装包完整安装·数字分身面」）：
                 # ZCode 形态分身钩子件（guard_zcode=ZCode 专属守护 / position3=岗位3触达 /
                 # level_declare+tsl_closeout=06 §1.6 挂载边界反查两件·全端义务）。
                 # 端中立部署：非 ZCode 端装了不挂载=零副作用；ZCode setup.sh 注册时引用本部署面。
                 "doenglingz_guard_zcode.py", "position3_notify.py",
                 "doenglingz_level_declare_guard.py", "tsl_closeout_guard.py",
                 "tsl_verify.py", "tsl_echo_hook.py", "tsl_tree_hook.py",
                 # 2026-09-30 补·LobsterAI 运行面需要（WB ROSTER 已注册 Stop 两件·非 WB 端
                 # 此前不在 DT_SUITE → 数字分身 devtools 不部署 → 端用户钩子指针悬空）：
                 "twin_verdict_ledger.py", "twin_changelog_guard.py"),
    # 守卫族（2026-10-03 补·承 registry_guards.sh 的"文件系统即真相源"机制）
    #   registry_guards.sh ＝ Stop 钩子入口·自动发现并跑同目录全部 *guard.sh
    #   kb_index_guard.sh ＝ 知识池↔INDEX 一致性（修复前"曾存在数周零使用"）
    # ⛔ 端中立：两件内 ⛔ 无作者侧路径（GUARD_DIR/DOC_CHECK 均走环境变量+同目录缺省）
    #   skill_version_guard.sh ＝ Skill 版本 ↔ 其 CHANGELOG 顶版对账（⛔ 不带 changelog_guard：
    #     它检查记忆规则三层的 CHANGELOG，而该文件不在包内 ⇒ 端用户机无对象可守）
    #   registry_guards.ps1 ＝ Windows 等价实现（run_registry_guards.ps1:17 直指此件；
    #     原白名单只有 .sh ⇒ Win 端 Guards 目录无 ps1 ⇒ 入口回退 bash（Win 无 bash）
    #     ⇒ 整个守卫族静默空转。2026-10-23 V2.2.9 Win 反馈 P2-1 根治）
    "guards": ("registry_guards.sh", "registry_guards.ps1",
               "kb_index_guard.sh", "skill_version_guard.sh"),
    # 闸门声明（G1-G4 + health_probes）＝ Phase A2 骨架明载项
    "gates": None,          # None = 整目录
    # K2 造芯管线（2026-09-30 补·闭合 Phase A3「造芯管线可跑」承诺）
    #   判据＝INSTALL.md §数字分身完整版单装 Phase A3 明载「33 题答案在位 → 造芯管线可跑
    #   （你自己蒸馏规格书→切片）」，且 adapters/traework/setup.sh 缺 slices 时的提示路径
    #   直指本目录 → 不装＝端用户死引用（条文 17 腿A/腿D）。
    #   ⛔ 只装自足造芯三件：k2_slice_generator（规格书→切片·stdlib only）/
    #   hexaco_slice_generator（人格向量→基座切片）/ k2_slice_probe（试切体积探针）。
    #   同目录其余件＝作者侧实验产物（d4_behavior 评测集 2.8MB / D1 调研清单生成器
    #   读作者侧 日记仓库+AI学习库）→ ⛔不入包（条文 1 端用户侧前提）。
    "k2-slice-generator": ("k2_slice_generator.py", "hexaco_slice_generator.py",
                           "k2_slice_probe.py"),
    # 人格测评答题件（2026-09-30 补·养成链第一步入职入口·判定标准「用户更好体验」）
    #   判据＝养成链第一步「答题」必须有装机态入口：AI 安装完成后直接 open 答题页，
    #   用户零找路。⛔只装测评白名单件（题库+自建答题页+官方答题卡+官方计分键PDF）——
    #   2026-10-10 收敛：hexaco/ 包内终态=这五件本体（作者侧回流的互照套件×3/探针题库
    #   （含本体读数H4.75·脱敏红线回归）/60简版/runner 六件已移出至
    #   数字分身/HEXACO测评/包内移出-20261010/；verify §3.8 hexaco终态穷举断言在岗防再回流。）
    #   2026-10-15 C27 增量：`hexaco_selfbuild_scorer.py`（自建 100 题自动计分器）入部署面——
    #   题库 §八 第4条自陈待办「写入 scorer → 随包」此前从未落地，D2 计分实际由 AI 手算 96 个数
    #   （E2E 实测首轮手抄错 2 题）。⛔只装不引导=死件，同轮把 INSTALL/step8/入门指南的 D2 口径
    #   从「粘贴给 AI 算」改为「跑本脚本」，并在 verify §3.8 加在位断言（缺件即红·防再次漂移）。
    #   2026-10-15 C34 增量：官方卷计分链入部署面——`hexaco_official_scorer.py`＋键表投影
    #   `hexaco_official_keytable-100.json`（PDF 机器投影·头含 sha 溯源）＋`HEXACO-100-HTML答题页.html`
    #   （此前官方页在包不部署：答题卡/PDF 已部署而答题入口缺失=官方链断点，本卡补全）。
    #   ⛔只装不引导=死件：同轮改答题卡口径＋INSTALL D2 官方命令行＋verify §3.8 清单/引导断言。
    "hexaco": ("自建100题-分身版-题库-v1.md", "自建100题-答题页-v1.html",
               "HEXACO-100完整版-官方中文-答题卡.md",
               "ScoringKeys_100.pdf", "hexaco_selfbuild_scorer.py",
               "hexaco_official_scorer.py", "hexaco_official_keytable-100.json"),  # P28作者裁决2026-10-18：官方壳页移出包面（答题页物理单源=自建版；官方参照物保留）
    # 装机日引导三件（2026-09-30 补·全端统一造芯流程）：
    #   人格向量空模板 / 规格书骨架模板 / 通用入门指南。装机日 AI 从本目录复制模板到
    #   「数字分身/」根、改名、陪用户填，再跑 k2-slice-generator 造切片。
    #   全端共享同一份 → 任意端造芯流程一致；端差异只在 adapters/<端>/ 接入。
    "onboarding": ("童灵·人格向量-空模板.json", "童灵·人格规格书-骨架模板.md",
                   "入门指南-通用版.md", "08-会话级L7验证清单-骨架模板.md"),
}


def deploy_digital_twin(mc, dry=False):
    """部署数字分身运营套件 → <MC>/数字分身/{scripts,devtools,gates}/（幂等）。

    ⚠️ **只覆盖运营套件，不碰用户数据**（2026-10-03 明确·跨端共享铁律）：
      DT_SUITE 只含 scripts/devtools/gates/k2-slice-generator/hexaco/onboarding
      ——这些是**工具/模板/运营件**，重复安装覆盖是安全的。
      用户数据（童灵·人格规格书.md / K2切片蒸馏/slices/ 下的已生成切片）
      **不在 DT_SUITE 中**，本函数永不触碰——重复安装不会覆盖用户已填的
      人格规格书和已生成的切片。
    """
    base = os.path.join(PKG, "references", "digital-twin")
    dst_root = os.path.join(mc, "数字分身")
    n = 0
    _ctx = _deploy_ctx(mc, dry)
    for sub, files in DT_SUITE.items():
        src_dir = os.path.join(base, sub)
        if not os.path.isdir(src_dir):
            continue
        names = sorted(os.listdir(src_dir)) if files is None else list(files)
        for name in names:
            src = os.path.join(src_dir, name)
            if not os.path.isfile(src):
                continue
            if not dry:
                os.makedirs(os.path.join(dst_root, sub), exist_ok=True)
            _guarded_copy(src, os.path.join(dst_root, sub, name), mc,
                          os.path.join("数字分身", sub, name), dry, _ctx)
            n += 1
    if not dry:                      # 占位符替换（与脚本中心同惯例）
        for root, _dn, fs in os.walk(dst_root):
            for name in fs:
                if name.endswith(TEXT_EXT):
                    _fill(os.path.join(root, name), mc)
    _deploy_closeout(mc, _ctx, "twin", dry)
    if not dry:
        assert_no_ph_residue([x[1] for x in _ctx["landed"]], "数字分身/")
    # #6 判据源随包（2026-10-27）：TSL 协议骨架装机落位到与作者机同形的记忆蓝图目录，
    #   使 LEVEL_SRC 默认路径在用户机可读（三层防御第 1 层=默认落位；第 2 层 env 覆盖、
    #   第 3 层缺失显形已在守卫内）。⛔ 不覆盖用户已有同名件（防冲用户改过的副本）。
    try:
        # P2-9（remediation 2026-12-12）：本腿改用函数参数 mc（原用全局 MC_PATH——沙箱/测试
        #   直接调 deploy_digital_twin 时 NameError 被 try 吞=静默不落）+ dry-run 不落盘。
        _skel = os.path.join(mc, "数字分身", "onboarding", "08-会话级L7验证清单-骨架模板.md")
        _dst_dir = os.path.join(mc, "记忆蓝图", "04_系统文件设计", "数字分身设计哲学")
        _dst = os.path.join(_dst_dir, "08-会话级L7验证清单-骨架模板.md")
        if os.path.isfile(_skel):
            if dry:
                print("  [dry-run] TSL 协议骨架拟落: %s" % _dst)
            else:
                os.makedirs(_dst_dir, exist_ok=True)
                # V2.2.38 写侧保护原语收口：本处注释早已声明「⛔不覆盖用户已有同名件」，
                # 但实现是无条件 copy2（声明与行为互斥·端机 G-02 同族）。改为缺才建。
                if os.path.isfile(_dst):
                    print("  ⏭️ TSL 协议骨架已在位·存量保留不覆盖: %s" % _dst_dir)
                else:
                    shutil.copy2(_skel, _dst)
                    print("  ✓ TSL 协议骨架落位: %s" % _dst_dir)
    except Exception as _e:
        print("  !! TSL 协议骨架落位失败（不阻塞·判据源缺失会显形）: %s" % _e)
    # #14 判据源随包（2026-12-12 WB端2.2.36反馈#14 根治）：变更回流映射表落位到与作者机
    #   同形的 <MC>/记忆蓝图/04_系统文件设计/——change_reflux_guard 的"全表"指路行读这里，
    #   旧包不分发该件 ⇒ 守卫指路行永不打印＝引用悬空但静默。⛔ 不覆盖用户已有同名件
    #   （与上方 TSL 骨架腿同款写侧保护）；意外缺失由守卫提示行显式自报（双保险）。
    try:
        # P2-9（remediation 2026-12-12）：mc 参数 + dry-run 不落盘 + 拷贝后 _fill
        #   （related: 行残留 [记忆共享中心] 字面=端机读到的指路地址错误·P1-1 附带）。
        _crm_src = os.path.join(PKG, "references", "templates", "记忆蓝图",
                                "04_系统文件设计", "变更回流映射表.md")
        _crm_dir = os.path.join(mc, "记忆蓝图", "04_系统文件设计")
        _crm_dst = os.path.join(_crm_dir, "变更回流映射表.md")
        if os.path.isfile(_crm_src):
            if dry:
                print("  [dry-run] 变更回流映射表拟落: %s" % _crm_dst)
            else:
                os.makedirs(_crm_dir, exist_ok=True)
                if os.path.isfile(_crm_dst):
                    print("  ⏭️ 变更回流映射表已在位·存量保留不覆盖: %s" % _crm_dst)
                else:
                    shutil.copy2(_crm_src, _crm_dst)
                    _fill(_crm_dst, mc)
                    print("  ✓ 变更回流映射表落位: %s（#14 判据源随包·已 _fill·change_reflux_guard 全表指路真源）" % _crm_dst)
        else:
            print("  ⚠️ 包内缺 变更回流映射表.md（templates/记忆蓝图/04_系统文件设计/）——"
                  "change_reflux_guard 将显式自报缺失（#14 断言位·发布包缺陷非端侧问题）")
    except Exception as _e:
        print("  !! 变更回流映射表落位失败（不阻塞·守卫缺失自报兜底）: %s" % _e)
    return n


# ─────────────────────────────────────────────────────────────────────────
# 装机态运行落点自举（2026-10-13 根治·封包前置·包宪法命题二「防误 > 防错」）
#   判据＝凡被 Skill 以运行形态引用、且首跑即 sys.exit(1)/exit(2) 的落点文件，
#   装机态必须物理可达（条文 17 腿A：不装＝端用户死引用）。
#   实跑定位的硬隐患集（源=references/digital-twin/scripts 逐脚本读 exit 绑定）：
#     · job_probation_check.py load_ledger  缺台账            → exit(1)
#     · job_probation_check.py record       缺岗位定义          → exit(1)
#     · batch_auto_pass.py                  缺 step3 初审台账   → exit(1)
#     · job_audit_check.py                  缺台账              → exit(2)
#   （概念碰撞成就.md 属成就系统，随 references/成就系统 整目录复制路由投递，本函数不重复；
#    step3-blocked-cards.md 由 job_probation_check 的「首张发生时创建 + 不存在跳过」优雅处理，
#    step3-handover-protocol.md 无脚本硬 exit → 均不入自举，守「精准不过界」）。
#   ⛔ 不补造历史数据：只写「空骨架」（零决策/零记录），与「不补造」纪律正交。
#   幂等律（硬边界①可观测 + 存量机保护）：目标已存在＝用户数据，⛔绝不覆盖，仅报 skipped。
# ─────────────────────────────────────────────────────────────────────────
def _ledger_skeleton(mc):
    """岗位台账空骨架：三在岗岗位以 probation 起步、零决策。
    JOB-002 蒸馏调度岗不设推翻率台账（编号非断档·见 ledger_scope_note）。"""
    today = datetime.date.today()
    end = today + datetime.timedelta(days=30)          # 试用期 1 个月
    iso = lambda d: d.strftime("%Y-%m-%d")

    def job(name, system, level):
        return {"job_name": name, "system": system,
                "probation_start": iso(today), "probation_end": iso(end),
                "status": "probation", "authorization_level": level,
                "decisions": [],
                "stats": {"total": 0, "approved": 0, "rejected": 0,
                          "modified": 0, "questioned": 0, "self_corrected": 0,
                          "rejection_rate": 0.0}}

    return {
        "version": "1.0", "last_updated": iso(today),
        "description": ("童灵岗位试用期推翻率台账——自动记录童灵每次决策后你的响应，"
                        "试用期结束时自动统计推翻率，输出转正评估报告。"
                        "符合愿景①全自动化（不需要人工统计）。"),
        "ledger_path": os.path.join(mc, "数字分身", "job_probation_ledger.json"),
        "check_script": os.path.join(mc, "数字分身", "scripts", "job_probation_check.py"),
        "response_types": {"approved": "✅你确认通过", "rejected": "❌你拒绝",
                           "modified": "🔄你要求修改",
                           "questioned": "❓你质疑评估角度/方式方法"},
        "conversion_criteria": {
            "time": "试用期满1个月（从上岗日期起算）",
            "quality": "试用期内推翻率<15%",
            "confirmation": "你确认转正（你可凭实战背景直接拍板转正，不受15%阈值限制）",
            "post_conversion": ("🟡试用期→🟢在岗，授权等级可按演进路径申请升级"
                               "（L1→L2→L3→L4，每级升级需重新试用期验证），"
                               "推翻率持续监控但不需每月复测"),
            "failure_handling": ("推翻率≥15%或你主动决定不转正：①延长试用期1个月"
                                "（回炉复测）②降级授权等级（如L3→L2）③收回岗位"
                                "（🔴已收回，岗位编号保留不删除）。具体处理方式由你决定")},
        "ledger_scope_note": ("JOB-002蒸馏调度岗不设推翻率台账（其运转检验=蒸馏中心按账核），"
                              "编号非断档"),
        "jobs": {
            "JOB-001": job("立场卡价值预筛岗",
                           "good-good-study (知识库立场卡)", "L1预筛（价值过滤）"),
            "JOB-003": job("成长箱审核岗", "growth-box", "L1审核"),
            "JOB-004": job("技能卡审核岗（七闸）",
                           "good-good-study (AI学习库技能卡)", "L1七闸审核"),
        },
    }


def _first_review_skeleton():
    """step3 初审台账 0 态骨架：表头就绪、零数据行（batch_auto_pass 正则扫到 0 行
    返回空 dict、job_audit_check 日志ID数=台账 0 决策=齐，均不崩）。"""
    return (
        "# Step 3 · 分身初审台账（童灵上岗记录）\n\n"
        "> **路由**：good-good-study SKILL.md ④入库（A线动作）+ AI学习库 INDEX.md\n"
        "> **硬格式**：层级归属 / 置信度 / 裁决+边界 / 依据 / 升级声明 / 可回溯理由\n"
        "> **决策ID规则**：JOB-{编号}-{YYYYMMDD}-{NNN}（岗位-日期-当日序号）\n"
        "> **下游**：你推翻 → 台账 response 更新；月度汇总 → 规格书迭代\n\n"
        "## 📋 初审记录\n\n"
        "| 序号 | 日期 | 卡ID | 层级归属 | 置信度 | 裁决+边界 | 依据 | 升级声明 | 你复核 |\n"
        "|:---|:---|:---|:---|:---|:---|:---|:---|:---|\n"
        "<!-- 首张初审卡由岗1预筛时按 record 动作追加于本表；装机初始为空 -->\n"
    )


def _distillation_center_skeleton():
    """装机态蒸馏中心初始账（G1·2026-10-21 K007评估·维护方「月初蒸馏带上资产体检」提案收口）。
    入账四类型=装机态执行Skill在场的（system-logger/daily-buddy/growth-box/clock-loop X-AST）；
    ⛔统一蒸馏管道/切片管道复检不入账——装机态无执行实体，入账=假待办（实事求是红线）。
    日期口径：蒸馏三件预期下次=次月28日（产品使用契约节奏）；🔍资产体检=非日期文本「用户自定」→classify自动跳过=默认不提醒不替用户决定节奏（维护方2026-10-21令），用户改列为日期即自行订阅。
    幂等：走 bootstrap_runtime_state 缺才建通道，存量机已有账⛔绝不覆盖。
    """
    today = datetime.date.today()
    month_tag = "%04d-%02d" % (today.year, today.month)
    ny, nm = (today.year + (today.month == 12), today.month % 12 + 1)
    nxt = "%04d-%02d-28" % (ny, nm)
    ts = today.isoformat()
    rows = [
        ("📊 系统日志蒸馏", "装机首配·首次月度蒸馏按账执行"),
        ("📓 日记月报", "装机首配·首次月报按账执行"),
        ("🧠 成长箱蒸馏", "装机首配·首次月度蒸馏按账执行"),
        ("🔍 资产体检", "clock-loop Phase X-AST·想查时说「loop 资产体检」即可；节奏由你定，系统不替你排"),
    ]
    body = "\n".join(
        "| %s | %s | 🟡 基线建立 | %s | %s |"
        % (ts, k, note, ("用户自定（默认不提醒）" if k == "🔍 资产体检" else nxt))
        for k, note in rows)
    return (
        "# 蒸馏中心（新装初始态·安装器缺才建·有则不覆盖）\n\n"
        "> 账行=完成账一条；唤醒巡检（蒸馏待办三级检测）与蒸馏调度器读本账出到期提醒。\n"
        "> 下方标记区内容由调度脚本机械生成，⛔禁止手改标记之间内容。\n\n"
        "## %s\n"
        "| 执行日期 | 蒸馏类型 | 状态 | 执行摘要 | 预期下次 |\n"
        "|:-------:|---------|:---:|---------|:-------:|\n"
        "%s\n\n"
        "<!-- DISTILLATION-TODO:START -->\n\n"
        "<!-- DISTILLATION-TODO:END -->\n\n"
        "## 维护规则\n"
        "1. 每完成一次蒸馏/体检，在本月段追加一条账（格式同上表，预期下次=完成后推一个月）\n"
        "2. 想手动触发，直接说触发词（如「loop 资产体检」「启动系统日志月度蒸馏」）\n"
        "3. 体检行右列默认非日期=不提醒；想要定期提醒，把该列改成日期（如 2026-12-28）即订阅，改回文字即退订（调度器对非日期自动跳过）\n"
        "4. 自定义蒸馏类型（如「📅 周蒸馏」）合法：行格式同上表，「预期下次」填 YYYY-MM-DD 即纳入到期检测（周蒸馏建议节律=完成日+7天）；填文字/—则该行不参与检测（WB反哺 FB-20260924-005 收口·2026-11-01）\n"
    ) % (month_tag, body)


def _shadow_skeleton():
    """L5 潜意识层空骨架（V2.2.38·端机 G-01 根治·纳入既有「装机态运行落点自举」清单）。

    病根：daily-buddy 机械睡眠闸明载必走 shadow_append.py，而该件首跑即 exit 3
    （目标不存在 / 无锚点段）。安装器原先不装 潜意识层/，step7 又明文「SHADOW.md
    直接从数据提取生成，不使用模板」，且全文不规定锚点段 ⇒ 全新装机与 step7 重构
    两条路径都拒写，作者机因 SHADOW 是历史活文件恰好有该段而恒绿（作者机测不出）。
    修法按本清单既有幂等律：缺才建空骨架、零条目、⛔不补造历史数据；
    锚点段是 shadow_append 的写入契约，必须在此物理就位。
    """
    return (
        "---\n"
        "title: SHADOW\n"
        "type: log\n"
        "status: active\n"
        "version: v4.2\n"
        "date: %s\n"
        "summary: 潜意识层·知行偏差追踪与对质记录\n"
        "source: 潜意识层/SHADOW.md\n"
        "---\n\n"
        "# SHADOW — 潜意识层（L5）\n\n"
        "> 装机空骨架·零条目。条目由 daily-buddy 复盘经 shadow_append.py 写入，⛔手工编辑。\n\n"
        "## 🔍 知行偏差追踪（Q29）\n\n"
        "（待首次复盘填入）\n\n"
        "## 📌 对质偏好（Q30）\n\n"
        "（待首次复盘填入）\n\n"
        "## 📋 日报联动⚠️记录\n\n"
        "## ✅ 已解决归档\n"
    ) % datetime.date.today().isoformat()


def bootstrap_runtime_state(mc, dry=False):
    """缺才建、有则绝不覆盖（存量机用户数据保护）。返回逐项落点清单供打印。"""
    dt_root = os.path.join(mc, "数字分身")
    targets = (
        (os.path.join(dt_root, "job_probation_ledger.json"),
         lambda: json.dumps(_ledger_skeleton(mc), ensure_ascii=False, indent=2) + "\n"),
        (os.path.join(dt_root, "steps", "step3-first-review-log.md"),
         _first_review_skeleton),
        (os.path.join(mc, "记忆蒸馏", "蒸馏中心.md"),
         _distillation_center_skeleton),
        (os.path.join(mc, "潜意识层", "SHADOW.md"),
         _shadow_skeleton),
    )
    report = []
    for path, gen in targets:
        rel = os.path.relpath(path, mc)
        if os.path.exists(path):
            report.append("skipped·存量保留 %s" % rel)
            continue
        if not dry:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with _write_text(path) as f:
                f.write(gen())
        report.append("created %s" % rel)

    # ④ L6 分身同步账本种子（P0-3 根治·2026-10-23 V2.2.9 Win 反馈）
    #    原实现只部署 state_bus_sync.py 不调用 ⇒ 装完 数字分身/state_bus.json 不存在
    #    ⇒ tsl_verify.py L6 恒显 ⚪「本机未启用自动同步」，端用户看到的是「功能没做」，
    #    实际是账本对象从未被创建。缺才建：存量机/升级机已有账本一律不碰。
    bus = os.path.join(dt_root, "state_bus.json")
    if os.path.exists(bus):
        report.append("skipped·存量保留 数字分身/state_bus.json")
    else:
        _sync = os.path.join(dt_root, "scripts", "state_bus_sync.py")
        if dry or not os.path.isfile(_sync):
            report.append("pending 数字分身/state_bus.json（dry-run 或脚本缺失）")
        else:
            import subprocess as _sp
            # ⚠️ 账本落点由 DIGITALTWIN_HOME 决定（state_bus_sync 默认 [记忆共享中心]/数字分身）；
            # 端用户记忆中心可能在 D:\SLcenter ⇒ 必须显式传入，否则种到作者路径=端上仍然没有账本。
            _env = dict(os.environ)
            _env["DIGITALTWIN_HOME"] = dt_root
            try:
                r1 = _sp.run([sys.executable, _sync], capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=180, env=_env)
                # 成功判据＝账本真的落盘（⛔不看 rc）：state_bus_sync 在装机态先种子、后检查，
                # 判据源 watcher 缺失时检查段 rc=4，但账本已建 = 本步目标已达成。
                if not os.path.isfile(bus):
                    report.append("⚠️ state_bus 种子未生成（rc=%d·不阻断安装）" % r1.returncode)
                else:
                    r2 = _sp.run([sys.executable, _sync, "--update"],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, env=_env)
                    report.append("created 数字分身/state_bus.json（种子%s）"
                                  % ("+--update" if r2.returncode == 0
                                     else "+--update rc=%d" % r2.returncode))
            except Exception as exc:
                report.append("⚠️ state_bus 自举异常: %s（不阻断安装）" % exc)
    return report



def install_end_rules(dry=False):
    """端配置根规则投影（cross-end-guard·P2-2 根治·2026-10-23 V2.2.9 Win 反馈）。

    背景：crossend_guard.py 随包部署并挂 SessionStart，但它读
    <config_root>/rules/cross-end-guard.md 的 STRIP 段作特征名清单源；
    规则不部署 ⇒ parse_signatures() 返回 [] ⇒ 守卫 sys.exit(0) 静默放行
    （装上了，一分钟都没检测过）。本函数把包内规则投影到端配置根。

    幂等：已存在且非空则跳过（⛔不覆盖用户改过的规则）。
    """
    src = os.path.join(PKG, "references", "rules", "cross-end-guard.md")
    if not os.path.isfile(src):
        return "MISSING 包内 references/rules/cross-end-guard.md"
    dst_dir = os.path.join(_CFG_ROOT_ABS, "rules")
    dst = os.path.join(dst_dir, "cross-end-guard.md")
    if os.path.isfile(dst) and os.path.getsize(dst) > 0:
        return "skipped·存量保留 %s" % dst
    if dry:
        return "pending %s（dry-run）" % dst
    os.makedirs(dst_dir, exist_ok=True)
    with open(src, encoding="utf-8") as f:
        body = f.read()
    # 端路径校正：包内规则默认写 ~/.workbuddy（WB 版），投影到其他端时换成实际配置根
    body = body.replace("~/.workbuddy", _CFG_ROOT_ABS).replace("[配置根]", _CFG_ROOT_ABS)
    with _write_text(dst) as f:
        f.write(body)
    return "created %s" % dst


TIDY_L3_COMMAND_TEXT = "帮我把行为规则 L3 改成按需加载，原有规则一条都不许删"
L3_CORE_WARN_BYTES = 8192
L3_CORE_WARN_NO_TRIG_ITEMS = 20


def _audit_l3_core_for_installer(mc):
    """只读体检 L3 通用核负荷（供收尾提示）：永不写盘、永不抛异常打断安装。

    与 unified_distill_apply --tidy-l3 同一口径：已标 mode: items 的小节不计入通用核负荷，
    有可整理目标小节且（正文 >8KB 或无触发词条目 >=20）才返回 show=True。
    """
    try:
        spec = os.path.join(mc, "数字分身", "童灵·人格规格书.md")
        if not os.path.isfile(spec):
            return {"show": False}
        text = open(spec, encoding="utf-8", errors="replace").read()
        m = re.search(r"(?m)^## L3 · .*?(?=^## L?[1-6] · |^## 🔁|^## 📍|^## 🎯|\Z)", text, re.M | re.S)
        if not m:
            return {"show": False}
        hm = re.search(r"(?m)^## L3[^\n]*$", m.group(0))
        if not hm:
            return {"show": False}
        body = m.group(0)[hm.end():]
        core_bytes, core_no_trig = 0, 0
        candidates = []
        mode_re = re.compile(r"^\s*mode\s*[:：]\s*([A-Za-z_]+)\s*$")
        trig_re = re.compile(r"^\s+triggers\s*[:：]")
        for ch in re.split(r"(?m)(?=^### )", body)[1:]:
            ch_clean = re.sub(r"\n---\s*$", "", ch.strip()).strip()
            if not ch_clean:
                continue
            sm = re.match(r"^###\s+([^\s]+)\s+([^\n]+)", ch_clean)
            num = sm.group(1) if sm else ch_clean.splitlines()[0].lstrip("# ").strip()
            mm = re.search(r"(?m)^\s*mode\s*[:：]\s*([A-Za-z_]+)\s*$", ch_clean)
            mode_val = mm.group(1).lower() if mm else "core"
            if mode_val not in ("core", "items"):
                return {"show": False}
            if mode_val == "items":
                continue
            clean_ch = "\n".join(ln for ln in ch_clean.splitlines() if not mode_re.match(ln)).strip()
            bl = clean_ch.splitlines()[1:]
            b_bytes = len("\n".join(bl).encode("utf-8"))
            item_cnt = sum(1 for x in bl if x.startswith("- "))
            blocks, cur = [], None
            for x in bl:
                if x.startswith("- "):
                    if cur is not None:
                        blocks.append(cur)
                    cur = [x]
                elif cur is not None and x.startswith((" ", "\t")):
                    cur.append(x)
                else:
                    if cur is not None:
                        blocks.append(cur)
                    cur = None
            if cur is not None:
                blocks.append(cur)
            no_trig = sum(1 for b in blocks if not any(trig_re.match(y) for y in b[1:]))
            core_bytes += b_bytes
            core_no_trig += no_trig
            if b_bytes >= 2048 or item_cnt >= 10:
                candidates.append(num)
        show = bool(candidates) and (core_bytes > L3_CORE_WARN_BYTES or core_no_trig >= L3_CORE_WARN_NO_TRIG_ITEMS)
        return {"show": show, "core_bytes": core_bytes, "core_no_trig": core_no_trig,
                "candidates": candidates}
    except Exception:
        return {"show": False}


def _detect_existing_twin(mc):
    """检测用户是否已在其他端造过芯（跨端共享·不重复造芯）。

    判据（双条件同时满足才算"已有分身"）：
      ① <MC>/数字分身/童灵·人格规格书.md 存在（用户已填实的人格规格书）
      ② <MC>/数字分身/K2切片蒸馏/slices/ 下有切片文件（生成器已跑过）

    只检测不操作——返回 True/False，调用方决定打印什么。
    ⛔ 本函数不删除/覆盖任何用户数据。
    """
    spec = os.path.join(mc, "数字分身", "童灵·人格规格书.md")
    slices_dir = os.path.join(mc, "数字分身", "K2切片蒸馏", "slices")
    if not os.path.isfile(spec):
        return False
    if not os.path.isdir(slices_dir):
        return False
    entries = os.listdir(slices_dir)
    if not entries:
        return False
    return any(os.path.isfile(os.path.join(slices_dir, f)) for f in entries)


def pre_install_health_check(mc, platform_id, cap=None, cfg_root=None, dry=False):
    """安装前端体检报告（2026-10-03·条文20/21）：检测端之后、部署之前，
    扫描记忆共享中心下已有资产，输出已有/缺失清单 + 端能力 + 建议操作。

    三种场景：
      - 新用户：全部缺失 → 走完整安装
      - 老用户：有什么缺什么 → 建议增量装
      - 跨端用户：公共资产已在位（其他端装过）→ 只装端适配

    只扫描不操作——返回 dict 含资产状态，调用方决定是否继续。
    """
    tag = "[dry-run] " if dry else ""
    print()
    print("━━━━━━━━ 🩺 安装前端体检报告 ━━━━━━━━")

    # ── 1. 扫描公共资产（记忆中心级·跨端共享）──
    assets = {}
    # 脚本中心
    sc = os.path.join(mc, "脚本中心")
    assets["脚本中心"] = os.path.isdir(sc) and any(
        os.path.isfile(os.path.join(sc, f)) for f in os.listdir(sc)
    ) if os.path.isdir(sc) else False
    # 知识联邦引擎（2026-10-21：脚本面归拢后实盘在 脚本中心/知识联邦引擎/；旧顶层落点兼容）
    kb = os.path.join(mc, "脚本中心", "知识联邦引擎")
    if not os.path.isdir(kb):
        kb = os.path.join(mc, "知识联邦引擎")
    assets["知识联邦引擎"] = os.path.isdir(kb)
    # 数字分身（运营套件在位）
    dt = os.path.join(mc, "数字分身")
    dt_scripts = os.path.join(dt, "scripts")
    assets["数字分身套件"] = os.path.isdir(dt_scripts)
    # 数字分身（用户已造芯）
    assets["数字分身·已造芯"] = _detect_existing_twin(mc)
    # 记忆规则
    rd_dir = os.path.join(mc, "记忆规则")
    assets["记忆规则"] = os.path.isdir(rd_dir) and any(
        name in os.listdir(rd_dir) for name in RULE_FILES
    ) if os.path.isdir(rd_dir) else False
    # Skill（技能配置）
    skills_dir = os.path.join(mc, "技能配置")
    skill_count = 0
    if os.path.isdir(skills_dir):
        skill_count = sum(
            1 for d in os.listdir(skills_dir)
            if os.path.isfile(os.path.join(skills_dir, d, "SKILL.md"))
        )
    assets["Skill"] = skill_count > 0
    assets["_skill_count"] = skill_count
    # 五系统文件在位（2026-10-15 C29 根治·两分支合一到声明解析）：
    # 旧 zwork 特判锚表键名「自定义指令.md」与名单失配（静默少计=本卡键名漂移的又一处实例）；
    # 旧扁平分支把名单键当文件名（WB 字段型恒判缺失、声明了 memories/ 子目录的端也判缺失）——
    # 判据面与落点面不相交。现=system_file_targets() 按端声明解析三形态（~/、::、platform://），
    # 端自有实体经声明值表达 ⇒ platform_id=="zwork" 特判退役（端中立+1）。
    # 行为差如实注：zwork 在位计数 4→5（第五件 AGENTS.md 实体在位·旧因键名失配漏计）；
    # 其余端计数只增不减（字段型/子目录型从恒缺失变为按声明判）。
    _cap = cap or {}
    if not _cap.get("system_file_paths") and platform_id:
        _cp = os.path.join(PKG, "adapters", platform_id, "capability.yaml")
        if os.path.isfile(_cp):
            _cap = load_capability(_cp)
    targets = system_file_targets(cfg_root or mc, _cap)
    sys_present = []
    for name, v in targets.items():
        if isinstance(v, dict):
            ok = True if "platform" in v else os.path.isfile(v.get("file", ""))
            # platform://=端自有托管面（verify 同口径判信任源）；字段级=宿主文件在位即计
        else:
            ok = bool(v) and os.path.isfile(v) and os.path.getsize(v) > 0
        if ok:
            sys_present.append(name)
    assets["五系统文件"] = len(sys_present)
    assets["_sys_files"] = sys_present

    # ── 2. 判定用户身份 ──
    public_assets = ["脚本中心", "数字分身套件", "记忆规则", "Skill"]
    public_present = sum(1 for k in public_assets if assets.get(k))
    # F10 根治（2026-10-17）：资产存在 ≠ 老用户——全新用户走完 step5 后，五系统文件/
    # 规则/Skill 已由步骤文档预生成，旧判据（public_present>=2 ⇒ 老用户）把**在装的新用户**
    # 误报"老用户"+建议"增量升级"，与 INSTALL Step -0.6 播报 B「机器上没有旧版本」矛盾。
    # 正源=安装完成标记（.install/version·step7 7c 写；或 step7-done.md）——
    # 无标记=首次安装进行中（现有资产是步骤5 产物·非旧版遗留）。
    _ever_installed = (os.path.isfile(os.path.join(mc, ".install", "version"))
                       or os.path.isfile(os.path.join(mc, ".install", "step7-done.md"))
                       # 2026-10-20 反馈#2：versions.json 是安装末尾写入的组件快照，
                       # 其存在=装过（老用户）；旧判据漏它 → 老用户被误判"首次安装进行中"。
                       or os.path.isfile(os.path.join(mc, ".install", "versions.json")))
    if not _ever_installed:
        user_type = "新用户（首次安装进行中·现有资产为步骤5 预生成·非旧版遗留）"
        suggestion = "完整安装（继续走完 step6-7·⛔ 不按老用户跳过问卷等前置）"
    elif public_present == 0 and assets["五系统文件"] == 0:
        user_type = "新用户"
        suggestion = "完整安装（全部资产从零部署）"
    elif assets["数字分身·已造芯"] and public_present >= 3:
        user_type = "跨端老用户（已在其他端造过芯）"
        suggestion = "增量升级（公共资产已在位·只补缺的和端适配·跳过造芯）"
    elif public_present >= 2:
        user_type = "老用户"
        suggestion = "增量升级（只补缺的，不覆盖已有的）"
    else:
        user_type = "半安装态（安装中断过）"
        suggestion = "从中断处继续（补装缺失资产）"

    # ── 3. 输出报告 ──
    print("检测到端：%s" % (cap.get("display_name", platform_id) if cap else platform_id))
    print("用户身份：%s" % user_type)
    print()
    print("【已有资产】")
    for k in ["五系统文件", "脚本中心", "知识联邦引擎", "数字分身套件",
              "数字分身·已造芯", "记忆规则", "Skill"]:
        v = assets.get(k)
        if k == "五系统文件":
            print("  %s：%s（%d/4在位：%s）" % (
                "✅" if v >= 4 else ("⚠️" if v > 0 else "❌"),
                k, v, ", ".join(assets["_sys_files"]) or "无"))
        elif k == "Skill":
            print("  %s：%s（%d个）" % ("✅" if v else "❌", k, assets["_skill_count"]))
        elif k == "数字分身·已造芯":
            print("  %s：%s" % ("✅" if v else "❌", k))
        else:
            print("  %s：%s" % ("✅" if v else "❌", k))

    # 缺失清单
    missing = [k for k in public_assets if not assets.get(k)]
    if assets["五系统文件"] < 4:
        missing.append("五系统文件（缺%d个）" % (4 - assets["五系统文件"]))
    if missing:
        print()
        print("【缺失/待升级】")
        for m in missing:
            print("  ⚠️  %s" % m)

    # ── 4. 端能力分析 ──
    if cap:
        caps = cap.get("capabilities", {})
        print()
        print("【端能力】")
        cap_labels = {
            "hooks_event": ("Hook事件", "有" if caps.get("hooks_event") else "无"),
            "rules_inject": ("规则目录直落", "支持" if caps.get("rules_inject") else "不支持（UI粘贴）"),
            "skill_symlink": ("Skill软链", "支持" if caps.get("skill_symlink") else "不支持（手动安装）"),
            "settings_json": ("settings.json", "有" if caps.get("settings_json") else "无"),
            "custom_directive": ("自定义指令", "支持" if caps.get("custom_directive") else "不支持"),
        }
        for key, (label, val) in cap_labels.items():
            if key in caps:
                print("  · %s：%s" % (label, val))

    print()
    print("【建议操作】%s" % suggestion)
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    if not dry:
        print("（体检完成·继续安装·如需中止请按 Ctrl+C）")
    print()
    return {"user_type": user_type, "assets": assets, "suggestion": suggestion}


def _status(path):
    """统计用：返回 'ok' 表示普通文件存在。"""
    return os.path.isfile(path)


def _fill_text(txt, mc, ext=None, paths=None):
    """占位符替换（**纯函数版**·⛔ 不写盘）。

    拆出来的原因：断章增量要求「先在内存里替换好，再整块写进段里」，
    否则会出现「包模板已填、用户文件已填」两份不同占位符 ⇒ 冲突判定误报。
    ext=目标文件扩展名（R1·2026-10-11）：转义敏感面自动斜杠化 mc；不传=原样（.md 文档面）。
    paths=F4 根治（2026-10-17）：{MEMORY_CENTER/DIARY_REPO/KNOWLEDGE_BASE/DIARY_SUBDIR}
      —— 旧版只换 [记忆共享中心]，[日记仓库]/[知识库]/[日记子目录] 安装器零管辖
      ⇒ 走完主路径+step6 文档 glob（漏 .py）后技能 .py 仍残留 16 处字面量，
      日记采集/成就追踪脚本路径全错（10-14「12 件残留」的变形复发）。括号+花括号双形态都换。
    """
    t = (txt or "").replace(TILDE_PREFIXED, PLACEHOLDER)
    t = t.replace(PLACEHOLDER, _mc_for(ext or "", mc))
    t = t.replace("{" + PLACEHOLDER[1:-1] + "}", _mc_for(ext or "", mc))
    # 2026-10-26（zhangyan#2）：[日志中心] → ~/Library/Logs/buluotuo 绝对路径
    # （路径无反斜杠，无转义面问题；花括号形态同 F4 双形态惯例一并登记）
    t = t.replace(LOG_CENTER_PLACEHOLDER, LOG_CENTER_PATH)
    t = t.replace("{" + LOG_CENTER_PLACEHOLDER[1:-1] + "}", LOG_CENTER_PATH)
    if paths:
        for _key, _ph in (("DIARY_REPO", "日记仓库"), ("KNOWLEDGE_BASE", "知识库"),
                          ("DIARY_SUBDIR", "日记子目录")):
            _v = (paths or {}).get(_key)
            if _v:
                # 2026-10-20：.py/.json 转义敏感面统一正斜杠（否则 Windows 路径的 \_ 等
                # 会落进普通字符串 → SyntaxWarning / 编译雷；fill_syntax_scan 真机实锤）
                _v = _mc_for(ext or "", _v)
                # 先处理带家目录前缀的形态（~/[日记仓库] 直接填成绝对值，否则变 ~/C:/… 双前缀）
                t = (t.replace("~/[" + _ph + "]", _v)
                      .replace("~/{ " + _ph + " }", _v)
                      .replace("~/{" + _ph + "}", _v)
                      .replace("[" + _ph + "]", _v)
                      .replace("{" + _ph + "}", _v))
        # 2026-10-20：花括号新占位符（vault 探测态）——旧实现只有 [日记仓库]/[知识库]，
        # 新增 {{DIARY_ROOT}}/{{KB_ROOT}} 无填充器 ⇒ 装机后原样残留（审查实锤）。
        for _ph, _key in (("{{DIARY_ROOT}}", "DIARY_ROOT"), ("{{KB_ROOT}}", "KB_ROOT")):
            _v = (paths or {}).get(_key)
            if _v:
                _v = _mc_for(ext or "", _v)
                t = t.replace(_ph, _v)
        # 2026-12-16 端用户反馈根治：{{OBSIDIAN_VAULT}}/{{EBOOK_DIR}} 两枚占位符
        # 旧占位符表无填充器 ⇒ 10 件 29 处（+EBOOK 7 处）装机后原样残留。
        # OBSIDIAN_VAULT = vault 根（= DIARY_REPO·与 [日记仓库] 同值）；EBOOK_DIR = 文档约定默认 ~/电子书。
        _ov = (paths or {}).get("DIARY_REPO")
        if _ov:
            t = t.replace("{{OBSIDIAN_VAULT}}", _mc_for(ext or "", _ov))
        t = t.replace("{{EBOOK_DIR}}", _mc_for(ext or "", os.path.expanduser("~/电子书")))
    return t


def _read_install_paths(mc):
    """F4（2026-10-17）：从 <mc>/.install/step3-done.md 读路径变量，喂 _fill_text。

    缺 DIARY_SUBDIR（step3-done 模板无此键·日记子目录在 step6 才定）时回落
    包内通行约定 1-每日计划/01-日记（step6-skill-install 步骤1 示例值）。
    """
    out = {"DIARY_SUBDIR": "1-每日计划/01-日记"}
    p = os.path.join(mc, ".install", "step3-done.md")
    if os.path.isfile(p):
        try:
            for line in open(p, encoding="utf-8"):
                m = re.match(r"^(MEMORY_CENTER|DIARY_REPO|KNOWLEDGE_BASE|DIARY_SUBDIR)=(.+)$",
                             line.strip())
                if m:
                    out[m.group(1)] = m.group(2).strip()
        except OSError:
            pass
    # 占位态视为缺省
    for _k in ("DIARY_REPO", "KNOWLEDGE_BASE"):
        _v = (out.get(_k) or "").strip()
        if _v.startswith("[") or _v.startswith("{{"):
            out.pop(_k, None)
    try:
        _dr = detect_diary_root(mc)                      # …/1-每日计划/01-日记
        out["DIARY_ROOT"] = _dr
        out.setdefault("DIARY_REPO", os.path.dirname(os.path.dirname(_dr)))
        out["KB_ROOT"] = detect_kb_root(mc)
        out.setdefault("KNOWLEDGE_BASE", out["KB_ROOT"])
    except Exception:
        pass
    return out


_FILL_PATHS_CACHE = {}


def _fill(path, mc, dry=False):
    """占位符替换：<记忆共享中心> → 实际绝对路径（仅文本类文件·R1 按扩展名转义适配）。

    2026-12-06 端机反馈 N-03 根治：原实现只换 [记忆共享中心]/[日志中心] 两枚，
    [日记仓库]/[知识库]/[日记子目录]（及 {{DIARY_ROOT}}/{{KB_ROOT}}）在 hooks 与
    脚本中心副本里原样落盘 ⇒ record_card_trigger 每轮 Stop 刷 path-error、触发台账
    静默写不进（端用户实测）。修法＝替换体统一走技能面同一纯函数 _fill_text(paths=…)，
    全程一个替换链、⛔不再两本账。幂等：已替换文本再跑无副作用。
    """
    if not path.endswith(TEXT_EXT):
        return 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            txt = f.read()
    except (OSError, UnicodeDecodeError):
        return 0
    _PHS = ("[日记仓库]", "[知识库]", "[日记子目录]", "{{DIARY_ROOT}}", "{{KB_ROOT}}",
            "{{OBSIDIAN_VAULT}}", "{{EBOOK_DIR}}")
    if (PLACEHOLDER not in txt and LOG_CENTER_PLACEHOLDER not in txt
            and not any(ph in txt for ph in _PHS)):
        return 0
    txt = txt.replace(TILDE_PREFIXED, PLACEHOLDER)  # 十一轮：畸形前缀归一化
    n = txt.count(PLACEHOLDER) + txt.count(LOG_CENTER_PLACEHOLDER)
    if not dry:
        ext = os.path.splitext(path)[1]
        _paths = _FILL_PATHS_CACHE.get(mc)
        if _paths is None:
            try:
                _paths = _read_install_paths(mc)
            except Exception:
                _paths = {}
            _FILL_PATHS_CACHE[mc] = _paths
        txt = _fill_text(txt, mc, ext, _paths)
        with _write_text(path) as f:
            f.write(txt)
        if ext in (".py", ".json"):
            _FILL_REPORT.append(path)  # R2 门禁原料（仅语法可判面登记）
    return n


def _ph_residue(path):
    """本轮落地件残留占位符检查（2026-12-06 N-03 回归闸）。

    .py 走 AST 只看字符串常量（注释里的占位符字样不算残留）；
    .sh/.ps1 按行剥注释后扫。返回命中的占位符列表。
    """
    try:
        src = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    phs = ("[日记仓库]", "[知识库]", "[日记子目录]", "{{DIARY_ROOT}}", "{{KB_ROOT}}",
           "{{OBSIDIAN_VAULT}}", "{{EBOOK_DIR}}")
    if path.endswith(".py"):
        try:
            tree = ast.parse(src)
        except SyntaxError:
            return []
        vals = [n.value for n in ast.walk(tree)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        return [ph for ph in phs if any(ph in v for v in vals)]
    if path.endswith((".sh", ".ps1")):
        body = "\n".join(ln.split("#")[0] for ln in src.splitlines())
        return [ph for ph in phs if ph in body]
    return []


def assert_no_ph_residue(landed, scope):
    """落地件残留占位符显形（包缺陷·非用户问题；⛔不阻断安装，但 verify 面同判）。"""
    bad = []
    for item in landed:
        p = item[1] if isinstance(item, (tuple, list)) and len(item) >= 2 else str(item)
        hit = _ph_residue(p)
        if hit:
            bad.append("%s(%s)" % (os.path.basename(p), ",".join(hit)))
    if bad:
        print("⚠️ %s 占位符残留 %d 件（安装器替换链缺陷·请报发布方）: %s"
              % (scope, len(bad), "; ".join(bad[:8])))
    return bad


def fill_syntax_guard():
    """R2 填后语法门禁（2026-10-11 根治卡）：本轮被填 .py 必过 compile、.json 必过 loads。

    病名：语法雷靠真机运行时才炸=用户侧首触即死；本门禁把检出左移到装机当轮。
    ⛔不吞不静默——失败件由调用方并入 bad 列表（rc=1 阻断+进回执原料）。
    返回 bad 字符串列表（空=全绿）。
    """
    import json as _json
    bad = []
    for p in _FILL_REPORT:
        try:
            # utf-8-sig：BOM 开头 .py 在 import 层合法，直读 utf-8 会假报（2026-10-11 全机扫首跑逮到）
            src = open(p, encoding="utf-8-sig").read()
            if p.endswith(".py"):
                compile(src, p, "exec")
            else:
                _json.loads(src)
        except Exception as e:
            bad.append("填后语法雷:%s(%s)" % (p, str(e)[:100]))
    return bad


def _copy(src, dst, dry=False):
    if dry:
        return not os.path.exists(dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    # 软链感知（V2.2.38·端机 G-03 兜底）：目的端是软链时 copy2 穿透写链接目标，
    # Windows 上可抛 WinError 32 使装包中途崩。改为解析到真实落点再写，
    # 链接形态本身保持不动（用户已软链化的拓扑不被安装器破坏）。
    real = os.path.realpath(dst) if os.path.islink(dst) else dst
    os.makedirs(os.path.dirname(real), exist_ok=True)
    shutil.copy2(src, real)
    try:
        os.chmod(real, os.stat(real).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass
    return True


def _write_text(path):
    """安装器唯一合法文本落盘通道：显式锁死换行语义。
    Win 下默认文本模式会把内存中的 \n 翻译成 \r\n 落盘 ⇒ 落盘字节 ≠ 包内字节，
    下一轮升级 deploy_skills 的字节比对把全部件误判为"本机改动"（虚假损失清单＋整树备份）。
    2026-12-18 Windows 真机 CI 实证：同一件二次装 (82, 0, 82)，Mac 侧同码为 (5, 77, 0)。"""
    return open(path, "w", encoding="utf-8", newline="")


def _relkey(*parts):
    """台账/字典键的唯一合法形态：相对路径，恒用 "/" 连接（跨 OS 稳定）。

    Windows 上 os.path.join/normpath/relpath 产出 "\\trich\\pages\\p.md"，而本文件另一批
    键位（_dir_file_md5s / LEDGER_PROTECT / derived-face.json）是 "/" 形态——两种约定共存
    时，任何跨约定比对结构上永不成立。2026-12-18 Windows 真机 CI 实证：deploy_skills 的
    rp 走 normpath（反斜杠），派生件台账键走 "/"，`derived.get(rp)` 恒 None ⇒ 零改动二次装
    仍报 (5, 77, 5)；同一行 `rp in LEDGER_PROTECT` 也恒 False——**用户运行台账的保护失效**。
    Mac/Linux 因 os.sep == "/" 而两形态相同，本机自测必绿。
    "/" 形态的相对路径在 Windows 上同样可直接用于 os.path.join，故取 "/" 为唯一约定。"""
    out = "/".join(p for p in parts if p and p != ".")
    return out.replace("\\", "/").replace(os.sep, "/") if out else out


def _rekey_ledger(data):
    """读侧归一：旧 Windows 装机写进 JSON 台账的键是反斜杠形态，按 "/" 查必失配
    （失配＝基线视为"无记录"＝把包侧更新误计为本机改动并白刷备份）。加载即归一，
    使修复后的读侧对老用户同样有效（一轮自愈，无需迁移脚本）。"""
    if not isinstance(data, dict):
        return {}
    return {(_relkey(k) if isinstance(k, str) else k): v for k, v in data.items()}


def _md5(p):
    try:
        return hashlib.md5(p.read_bytes()).hexdigest()
    except Exception:
        return "-"


def _sha8(path):
    """P12 内容指纹（2026-10-19）：sha256 前8位，读不了返回 '-'。"""
    try:
        return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:8]
    except Exception:
        return "-"  # 注意：⛔在此吞 NameError 类编程错——改动本函数后必跑沙箱装实测（P12 自测逮过本病）


def _pkg_side_fixed(rec, src):
    """三态判据单源（2026-12-12 WB端反馈#7 根治·docs_patch 阶段 H）：
    「包侧已修」= 包内件当前 sha8 ≠ 装时基线 pkg_sha8（作者已发新版）。
    hooks 域（deploy_hooks）与脚本中心域（_guarded_copy）同一把尺·⛔两域各写一份判据。"""
    if not rec:
        return False
    base_p = rec.get("pkg_sha8", "-")
    return bool(base_p) and base_p != "-" and _sha8(src) != base_p


def _write_sidecar(src, dst, mc, dry=False):
    """态②落地：包侧已修但本机件被保护 ⇒ 包侧新版（占位符已填形态）写 `<dst>.pkg-new` sidecar。
    v2.2.38 remediation P1-3：填充改用与部署链同一函数口径——_read_install_paths(mc) 传
    `paths=`（[日记仓库]/[知识库]/[日记子目录]/{{DIARY_ROOT}}/{{KB_ROOT}} 全填·原版只填
    [记忆共享中心]/[日志中心] 两枚 ⇒ 指引「改名回正位」会产出带字面占位符的坏件，N-03 同族复发）。
    写后 `_ph_residue` 断言（.py/.json 字符串常量级·注释不误报）——残留即告警⛔静默。
    ⛔静默覆盖、⛔永久阻断官方修复——用户可 diff 合并、或删除本机件+把 .pkg-new 改名回正位、
    或直接删除本机件后重装（保护自然放行）。dry-run 不落盘只返回拟落路径。"""
    side = dst + ".pkg-new"
    if dry:
        return side
    try:
        with open(src, "r", encoding="utf-8") as f:
            _txt = _fill_text(f.read(), mc, ext=os.path.splitext(src)[1] or None,
                              paths=_read_install_paths(mc))
        with _write_text(side) as f:
            f.write(_txt)
        _res = _ph_residue(side)
        if _res:
            print("⚠️ sidecar 占位符残留（%s）：复制后请手工补填——⛔按指引改名前先处理" % _res)
        return side
    except Exception as e:
        print("⚠️ sidecar 写入失败（%s → %s）： %s" % (src, side, e))
        return None


def _hook_fingerprints_path():
    return os.path.join(os.path.dirname(SETTINGS), "hook_fingerprints.json")


def write_hook_fingerprints(deployed, dry=False):
    """P12 升级第三层判定基线：逐钩子记录 {sub: {pkg_sha8, installed_sha8, srcdir}}。
    旧基线只有事件→basename 清单（存在性两层），差异不可见——本件补内容指纹参照系。"""
    if dry:
        return False
    fp = _hook_fingerprints_path()
    data = {}
    if os.path.isfile(fp):
        try:
            with open(fp, encoding="utf-8") as f:
                data = _rekey_ledger(json.load(f))
        except Exception:
            data = {}
    index = globals().get("_LANDED_INDEX")
    if index:
        # P12 根治：全量落地件（主件+依赖）逐件建档，写侧保护与三态呈报同一参照系
        for rel, srcdir in index:
            landing = os.path.join(HOOKS_ROOT, rel)
            src = os.path.join(PKG, srcdir, os.path.basename(rel))
            data[_relkey(rel)] = {"pkg_sha8": _sha8(src), "installed_sha8": _sha8(landing),
                         "srcdir": srcdir}
    else:
        for ev, subpath, srcdir, _m in deployed:
            bname = os.path.basename(subpath)
            landing = os.path.join(HOOKS_ROOT, subpath)
            src = os.path.join(PKG, srcdir, bname)
            data[_relkey(subpath)] = {"pkg_sha8": _sha8(src), "installed_sha8": _sha8(landing),
                             "srcdir": srcdir}
    tmp = fp + ".tmp"
    try:
        # ⚠️ 2026-11-01 半装根治：写入目录（如 <cfg>/plugins/<插件名>/hooks/）由端 setup 创建，
        #    端 setup 缺席/失败时本件直写 ⇒ FileNotFoundError 未捕获 ⇒ **整个安装中止＝半装**
        #    （脚本中心 322 件已落·端注册面/自检/回执全无）。修法=写前自建目录（幂等·exist_ok）
        #    ＋写失败降级不崩（本安装器既有风格「降级不阻塞·公共资产继续部署」·⛔不静默吞·显形告警）。
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with _write_text(tmp) as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, fp)
    except OSError as e:
        print("⚠️ 钩子内容指纹基线写入失败（%s）——升级三态判定降级·⛔不阻断安装" % e)
        return False
    print("🧭 钩子内容指纹基线已写：%d 件（升级三态判定的参照系·P12）→ %s" % (len(data), fp))
    return True


def report_hook_three_state():
    """P12 三态呈报（核验/升级窗口只读）：同 / 本机已改 / 包侧更新 / 双边已改。
    判据=装时基线（installed_sha8）分别与「盘上现状」「包内现状」比差。"""
    fp = _hook_fingerprints_path()
    if not os.path.isfile(fp):
        print("ℹ️ 钩子内容指纹基线不存在（旧装机）——下次 --deploy/安装 自动生成（P12）")
        return {}
    try:
        with open(fp, encoding="utf-8") as f:
            data = _rekey_ledger(json.load(f))
    except Exception:
        print("⚠️ 指纹基线不可读（不阻断核验）")
        return {}
    same = mine = theirs = both = 0
    names = {"mine": [], "theirs": [], "both": []}
    for subpath, rec in sorted(data.items()):
        landing = os.path.join(HOOKS_ROOT, subpath)
        src = os.path.join(PKG, rec.get("srcdir", "references/scripts"), os.path.basename(subpath))
        cur_l, cur_p = _sha8(landing), _sha8(src)
        base_i, base_p = rec.get("installed_sha8", "-"), rec.get("pkg_sha8", "-")
        # ⛔不用 cur_l==cur_p 判「同」：landing 经 _fill 占位符本地化，与包内原文恒差
        #    （P12 沙箱实测 32 件假报「包侧更新」的病根）。判据=各自 vs 装时基线的位移。
        l_moved = cur_l != base_i
        p_moved = cur_p != base_p
        if not l_moved and not p_moved:
            same += 1
            continue
        if l_moved and p_moved:
            both += 1; names["both"].append(subpath)
        elif l_moved:
            mine += 1; names["mine"].append(subpath)
        else:
            theirs += 1; names["theirs"].append(subpath)
    print("钩子内容三态（vs 装时基线·P12）：状态未变 %d ｜ 本机已改 %d ｜ 包侧更新可达 %d ｜ 双边已改 %d"
          % (same, mine, theirs, both))
    for k, lab in (("mine", "本机已改（重装⛔不覆盖你的件·要收包侧新修须手工合并）"),
                   ("theirs", "包侧更新（盘上仍是装时态·重装即到达新版）"),
                   ("both", "双边已改（须人判合并）")):
        if names[k]:
            show = ", ".join(names[k][:8]) + ("…" if len(names[k]) > 8 else "")
            print("   · %s：%d 件：%s" % (lab, len(names[k]), show))
    return {"same": same, "mine": names["mine"], "theirs": names["theirs"], "both": names["both"]}


def report_script_center_three_state(mc=None):
    """脚本中心域三态呈报（v2.2.38 H·#7：判据单源 _pkg_side_fixed·账本分域声明）。
    基线=deploy_fingerprints.json（脚本中心域落地件）——与 hooks 域 hook_fingerprints.json
    分文件的原因=两域落点集不同；判据/呈报格式同一把尺（⛔两套判据）。--verify 只读。"""
    _mc = mc or MC_PATH  # D3（verify_pkg）：接收 mc 参数（--verify 调用点在 main 赋值 MC_PATH 前）；直调无参回退全局
    p = _deploy_fp_path(_mc)
    if not os.path.isfile(p):
        print("ℹ️ 脚本中心指纹基线不存在（旧装机）——下次安装自动生成")
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            data = _rekey_ledger(json.load(f))
    except Exception:
        print("⚠️ 脚本中心指纹基线不可读（不阻断核验）")
        return {}
    same = mine = theirs = both = 0
    _unreachable = []
    names = {"mine": [], "theirs": [], "both": []}
    for rel, rec in sorted(data.items()):
        landing = os.path.join(_mc, rel)  # D3b（verify_pkg 09）：循环体同参化——--verify 分支在 main 赋值 MC_PATH 前调用，读未定义全局=NameError
        # P2-3（remediation·夹具修正）：srcdir=完整目录（references/知识联邦引擎-min/scripts 等三段形）；
        #   旧基线无 srcdir 回退 references/scripts；两者都探不到 → 「源路径不可达」显形（⛔静默按未变=漏报根因）
        src_p = os.path.join(PKG, rec.get("srcdir", "references/scripts"), os.path.basename(rel))
        if not os.path.isfile(src_p):
            _fb = os.path.join(PKG, "references/scripts", os.path.basename(rel))
            if os.path.isfile(_fb):
                src_p = _fb
        cur_l, cur_p = _sha8(landing), _sha8(src_p)
        base_i, base_p = rec.get("installed_sha8", "-"), rec.get("pkg_sha8", "-")
        if cur_l == "-" and base_i == "-":
            continue
        l_moved = cur_l != base_i
        if cur_p == "-":
            _unreachable.append(rel)  # P2-3 夹具实证：源路径探不到时静默按未变=漏报根因
            p_moved = False
        else:
            p_moved = cur_p != base_p
        if not l_moved and not p_moved:
            same += 1
        elif l_moved and p_moved:
            both += 1; names["both"].append(rel)
        elif l_moved:
            mine += 1; names["mine"].append(rel)
        else:
            theirs += 1; names["theirs"].append(rel)
    print("脚本中心内容三态（vs 装时基线·判据单源）：状态未变 %d ｜ 本机已改 %d ｜ 包侧更新可达 %d ｜ 双边已改 %d"
          % (same, mine, theirs, both))
    if _unreachable:
        print("   ⚠️ %d 件包侧源路径不可达（按未变处理·⛔静默）：%s" % (len(_unreachable), ", ".join(_unreachable[:6])))
    for k, lab in (("mine", "本机已改（重装⛔不覆盖·overlay 可固化）"),
                   ("theirs", "包侧更新（重装即到达新版）"),
                   ("both", "双边已改（.pkg-new sidecar 已落·须人判合并）")):
        if names[k]:
            print("   · %s：%d 件：%s" % (lab, len(names[k]), ", ".join(names[k][:8]) + ("…" if len(names[k]) > 8 else "")))
    return {"same": same, "mine": names["mine"], "theirs": names["theirs"], "both": names["both"]}


def _sweep_ghost_mc(mc, home, dry=False):
    """装后清扫：把历史版本误建的字面 `[记忆共享中心]` 幽灵目录移到备份（⛔永不删除·tiger①存量根治 2026-10-20）。

    判据（极保守）：
      - 只认字面名 `[记忆共享中心]` 的**目录**，扫描 HOME 根与 MC 根；
      - 处置=**移动**到 `<MC>/.install/ghost-sweep/<name>-<ts>/`（可逆·用户可自行还原）；
      - 移动失败只告警不中止安装（不因清扫失败坏掉主流程）；
      - 合法数据零风险：整个目录原样搬走，不做任何删除/筛选。
    """
    import time as _t
    name = "[记忆共享中心]"
    roots = [home]
    try:
        if mc and os.path.abspath(mc) != os.path.abspath(home):
            roots.append(mc)
    except Exception:
        pass
    dest_root = os.path.join(mc, ".install", "ghost-sweep") if mc else os.path.join(home, ".install", "ghost-sweep")
    ts = _t.strftime("%Y%m%d_%H%M%S")
    found = 0
    for root in roots:
        cand = os.path.join(root, name)
        if not os.path.isdir(cand):
            continue
        found += 1
        if dry:
            print("[dry-run] 装后清扫将移动: %s → %s" % (cand, dest_root))
            continue
        _root_tag = "home" if os.path.abspath(root) == os.path.abspath(home) else "mc"
        dest = os.path.join(dest_root, "%s-%s-%s" % (name, ts, _root_tag))
        try:
            os.makedirs(dest_root, exist_ok=True)
            shutil.move(cand, dest)
            print("🧹 装后清扫：已移动幽灵目录 %s → %s（可逆·⛔未删除）" % (cand, dest))
        except Exception as e:
            print("⚠️ 装后清扫：%s 移动失败（%r）——保留原位，请手动处理" % (cand, e))
    if not found and not dry:
        print("🧹 装后清扫：未发现字面占位符幽灵目录（干净）")
    return 0


def _derived_ledger_path(mc):
    return os.path.join(mc, ".install", "derived-face.json")


def _read_derived_ledger(mc):
    """读「装机态派生件台账」（缺件/坏件回退空表——退化为改动前行为，不阻断安装）。"""
    try:
        with open(_derived_ledger_path(mc), encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return {}
    return {} if not isinstance(d, dict) else _rekey_ledger(d)


def _write_derived_ledger(mc, entries):
    path = _derived_ledger_path(mc)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        merged = _read_derived_ledger(mc)
        merged.update(entries)
        tmp = path + ".tmp"
        with _write_text(tmp) as f:
            json.dump(merged, f, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError as e:
        print("⚠️ 派生件台账未落盘（下次升级会把重算差异误计为本机改动）: %r" % e)


def _dir_file_md5s(root):
    out = {}
    for cur, _dirs, files in os.walk(root):
        for fn in files:
            p = os.path.join(cur, fn)
            key = _relkey(os.path.relpath(p, root))
            out[key] = _md5(pathlib.Path(p))
    return out


def rebuild_page_manifests(dst_root, names, dry=False):
    """装机态页指纹本机重算（2026-12-18·2.2.40 Loop K2 根治·与 K6 同族判据）。

    页指纹（页 frontmatter 声明位 + pages/manifest.json 表内值）是**字节派生物**，
    而它随包走的路上页体被改过两次：投影脱敏（作者路径→`[记忆共享中心]`）＋
    本安装器填占位符（→用户机绝对路径）。 ⇒ 随包指纹对用户机真实字节必不成立：
      · 翻页回执锁只比对两份投影元数据，用户改页体不会翻红（可观测性名存实亡）；
      · Skill 自带 `make_manifest.py check` 在装机态恒红（用户拿到假红尺）。
    修法＝落件后调用**包内自带**的 make_manifest.py 在本机重算一次
    （⛔安装器另写一套指纹算法＝第二本账）。判据通用：凡落盘 Skill 同时具备
    `scripts/make_manifest.py` 与 `pages/` 即重算，⛔按 Skill 名单硬编码。
    失败不阻断安装（逐件显形；残留态＝改动前行为，不更差）。
    返回 (重算件数, 失败清单)。

    **重算副作用必须登记**（2026-12-18 独立审查 E1 实证·同一 MC 二次装·用户零改动仍报
    "本机改动件 5 件将被包内版覆盖"并落 5 份备份）：本腿改的是落盘字节，而部署腿判"本机改动"
    的尺子是「包内填充体 md5 ≠ 盘面 md5」——重算天然制造这个差。不登记＝下次升级的损失清单
    开始撒谎（把机器派生物算成用户数据），且每次升级白刷一份备份。
    修法＝重算完成后把**本腿实际改动过的件**（前后 md5 差集，⛔按目录名猜范围）记入
    `<MC>/.install/derived-face.json`；部署腿只在「盘面 md5 == 台账登记值」时豁免，
    用户真改过的页面 md5 必然对不上台账 → 仍进损失清单（豁免面不会扩大化）。
    """
    rebuilt, failed = 0, []
    derived_updates = {}
    import subprocess
    mc = os.path.dirname(dst_root)
    for name in sorted(names or []):
        skill = os.path.join(dst_root, name)
        mm = os.path.join(skill, "scripts", "make_manifest.py")
        if not (os.path.isfile(mm) and os.path.isdir(os.path.join(skill, "pages"))):
            continue
        if dry:
            print("[dry-run] 装机态页指纹重算: %s" % name)
            rebuilt += 1
            continue
        try:
            before = _dir_file_md5s(skill)
            r = subprocess.run([sys.executable, "-B", mm, "build", "--root", skill],
                               capture_output=True, timeout=180)
            out = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
            if r.returncode != 0:
                failed.append("%s（build rc=%d：%s）" % (name, r.returncode, out.replace("\n", " ")[:120]))
                continue
            v = subprocess.run([sys.executable, "-B", mm, "check", "--root", skill],
                               capture_output=True, timeout=180)
            vout = (v.stdout + v.stderr).decode("utf-8", "replace").strip()
            if v.returncode != 0:
                failed.append("%s（重算后 check 仍红：%s）" % (name, vout.replace("\n", " ")[:120]))
                continue
            rebuilt += 1
            tail = (vout.splitlines() or [""])[-1][:90]   # check 零输出时不炸 IndexError（假红）
            print("🔑 页指纹已按本机字节重算: %s（%s）" % (name, tail))
            after = _dir_file_md5s(skill)
            for rel, md5 in after.items():
                if before.get(rel) != md5:
                    derived_updates["%s/%s" % (name, rel)] = md5
        except Exception as e:
            failed.append("%s（%r）" % (name, e))
    if derived_updates:
        _write_derived_ledger(mc, derived_updates)
    for f in failed:
        print("⚠️ 页指纹重算未成功: %s —— 该机翻页回执锁仍按随包指纹判，建议手动跑 "
              "`python3 <技能配置>/<skill>/scripts/make_manifest.py build --root <skill>`" % f)
    return rebuilt, failed


def deploy_skills(mc, dry=False, only=None):
    """Skill 面程序化部署腿（2026-10-11 批次8·T16 根因 + D1 收编三件之二）。

    病根：安装器原先对 Skill 面**只数不装**（detect_assets 里 skill_count），真正落盘
    靠 INSTALL/steps 里的 `cp -r` + 手工 perl 替换 ⇒ 745 处占位符的本地化交给人/端 AI
    逐次执行。真机 Windows 演练（verify.sh 检装后产物）实测 12 件残留未替换 =
    端用户拿到死链。这是"人工步骤被当成机制"的典型：它不是失败得响亮，而是漏得安静。

    本腿做三件事（一次落地 D1 提的『留存/损失清单/探针』里的前两件）：
      ①逐件复制 references/skills/<name> → <MC>/技能配置/<name>，复制后对每个落盘件
        跑 _fill（含 .ps1/.plist/.template——TEXT_EXT 已扩，见 A2/E3 根治）；
      ②覆盖前逐件比对：目标已存在且 md5 不同 ⇒ 记入 `.install/upgrade-losses.md`
        （路径+双方 md5+备份去向），终端显形条数；⛔不阻断（升级授权在用户），但必须留痕；
        例外＝装机态重算的派生件（`.install/derived-face.json` 登记过且盘面未再变），
        那类差异是本安装器自己造的，计入"本机改动"＝损失清单撒谎；
        例外还＝换行等价件（盘面字节只在行尾多 \r，源自 2026-12-18 前旧安装器在
        Windows 文本模式落盘的换行翻译）——本机内容未变，同样⛔入清单，本次按包内字节改写归一。
      ③被覆盖件先备份进 <MC>/记忆琥珀/升级前备份_<ts>/<skill>/（命名与 rollback 的
        BACKUP_KINDS 对齐由 rollback 腿负责，本处只写不吞）。
    幂等：内容与包内件一致且无占位符残留 ⇒ 计入"跳过"，不重写不刷 mtime。
    """
    src_root = os.path.join(PKG, "references", "skills")
    dst_root = os.path.join(mc, "技能配置")
    if not os.path.isdir(src_root):
        print("!! 包内 references/skills 缺失（应报发布缺陷）：%s" % src_root)
        return 0, 0, 0
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = os.path.join(mc, "记忆琥珀", "升级前备份_" + ts)
    losses, n_deploy, n_skip, n_derived, n_newline = [], 0, 0, 0, 0
    derived = _read_derived_ledger(mc)   # 装机态重算台账：只有盘面 md5 == 登记值才豁免（见 rebuild_page_manifests）
    # afeng#2（2026-10-26）：升级覆盖保护名单（skill 内相对路径）。
    # triwich decision-room.md = 概念碰撞运行台账，用户数据，升级覆盖=数据灭失。
    LEDGER_PROTECT = ("triwich/references/decision-room.md",)
    _PATHS_CACHE = _read_install_paths(mc)  # F4：一次读取·全程复用
    names = sorted(os.listdir(src_root))
    if only:
        names = [n for n in names if n in only]
    for name in names:
        s_dir = os.path.join(src_root, name)
        if not os.path.isdir(s_dir) or not os.path.isfile(os.path.join(s_dir, "SKILL.md")):
            continue
        d_dir = os.path.join(dst_root, name)
        for cur, _dirs, files in os.walk(s_dir):
            rel = os.path.relpath(cur, s_dir)
            for fn in files:
                sp = os.path.join(cur, fn)
                # 键位走唯一约定 "/"（⛔normpath：Win 下产反斜杠键，与台账/保护名单形态结构上永不相等）
                rp = _relkey(name, rel, fn)
                dp = os.path.join(dst_root, rp)
                body = None
                try:
                    with open(sp, "r", encoding="utf-8") as f:
                        body = _fill_text(f.read(), mc, os.path.splitext(fn)[1], _PATHS_CACHE)
                except (UnicodeDecodeError, OSError):
                    body = None                      # 二进制件：原样复制
                if os.path.isfile(dp):
                    # afeng#2（2026-10-26）：运行台账保护名单——接收端已积累的运行台账
                    # ⛔升级永不覆盖（包内保持初态模板供首装，仅保护用户机已写数据）。
                    if rp in LEDGER_PROTECT:
                        n_skip += 1
                        print("  🔒 台账保护（不覆盖）: %s" % rp)
                        continue
                    same = False
                    if body is not None:
                        try:
                            same = hashlib.md5(body.encode("utf-8")).hexdigest() == _md5(pathlib.Path(dp))
                        except Exception:
                            same = False
                    else:
                        same = _md5(pathlib.Path(sp)) == _md5(pathlib.Path(dp))
                    if not same and body is not None:
                        # 2026-12-24 反馈#3（WB 2.2.43 升级实测）：斜杠形态等价——手工回填
                        # 常写全正斜（C:/…/记忆库），安装器对 .md 等非转义面按 mc 原样填
                        # （Windows 的 os.path.join 产混用形态 C:/…\记忆库）⇒ 同一内容被判
                        # 「本机改动/未登记差异」并进损失清单。判等前两侧统一正斜，⛔不改写盘字节。
                        try:
                            same = (hashlib.md5(body.encode("utf-8").replace(b"\\", b"/")).hexdigest()
                                    == hashlib.md5(pathlib.Path(dp).read_bytes().replace(b"\\", b"/")).hexdigest())
                        except Exception:
                            same = False
                    if same:
                        n_skip += 1
                        continue
                    nl_equiv = False
                    if body is not None and not same:
                        # 换行等价（2026-12-18 Windows 换行翻译案遗留迁移）：旧安装器在 Win
                        # 文本模式落盘把 \n 写成 \r\n，用户一个字节没改却与包内字节不等。
                        # 这类件⛔计入"本机改动"（虚假损失清单+白刷备份），但仍按包内新体覆盖
                        # ——覆盖后即归一为包内字节，_sha8 三态随之对齐。
                        try:
                            _raw = pathlib.Path(dp).read_bytes()
                            nl_equiv = (hashlib.md5(body.encode("utf-8")).hexdigest()
                                        == hashlib.md5(_raw.replace(b"\r\n", b"\n")).hexdigest())
                        except Exception:
                            nl_equiv = False
                    if nl_equiv:
                        n_newline += 1
                    elif derived.get(rp) == _md5(pathlib.Path(dp)):
                        # 装机态重算产物（页指纹/manifest）：内容可由包体+本机重算复现，
                        # ⛔不是用户改动 ⇒ 不进损失清单、不占备份；仍按包内新体覆盖，
                        # 覆盖后由 rebuild_page_manifests 当场重算回来。
                        n_derived += 1
                    else:
                        losses.append(rp)
                        if not dry:
                            bp = os.path.join(backup_root, rp)
                            os.makedirs(os.path.dirname(bp), exist_ok=True)
                            try:
                                shutil.copy2(dp, bp)
                            except OSError:
                                pass
                if dry:
                    n_deploy += 1
                    continue
                os.makedirs(os.path.dirname(dp), exist_ok=True)
                if body is None:
                    shutil.copy2(sp, dp)
                else:
                    tmp = dp + ".tmp-deployskills"
                    with _write_text(tmp) as f:
                        f.write(body)
                    os.replace(tmp, dp)
                n_deploy += 1
    if not dry and losses:
        os.makedirs(os.path.join(mc, ".install"), exist_ok=True)
        lp = os.path.join(mc, ".install", "upgrade-losses.md")
        with _write_text(lp) as f:
            f.write("# 升级将被覆盖的本机改动件（程序化部署腿生成·⛔静默覆盖）\n\n"
                    "备份去向：`%s`\n\n| 件 | 本机 md5 | 包内 md5 |\n|---|---|---|\n" % backup_root)
            for rp in losses:
                f.write("| %s | %s | %s |\n" % (rp, _md5(pathlib.Path(os.path.join(dst_root, rp))),
                                                 "-（见备份）"))
        print("⚠️ [损失清单] 本机改动件 %d 件将被包内版覆盖：.install/upgrade-losses.md（备份 %s）"
              % (len(losses), backup_root))
    if n_derived:
        print("♻️ [派生件] %d 件为装机态重算差异（非用户改动·不入损失清单·不占备份）" % n_derived)
    if n_newline:
        print("🧷 [换行归一] %d 件本机件仅因旧安装器的 Windows 换行翻译与包内不等"
              "（非用户改动·不入损失清单·不占备份·本次按包内字节改写）" % n_newline)
    rebuild_page_manifests(dst_root, names, dry=dry)
    return n_deploy, n_skip, len(losses)


# ─────────────────────────────────────────────────────────────────────────
# 写侧保护原语（V2.2.38·端机 G-02 根治）
#   病根：保护机制按部署腿各自实现——deploy_skills 有备份+损失清单、deploy_hooks 有
#   指纹三态、install_rule_files 有断章增量、_ledger_skeleton 有幂等律，唯独
#   deploy_script_center 与 DT_SUITE devtools 走裸 _copy ⇒ 端侧补丁装一次丢一次，
#   形成「修好→装包→回退」循环，且与 G-01 互相放大（修好的写入口被覆盖回旧锚点）。
#   修法：抽公共原语，两条腿接上，⛔不新造第二套保护语义（与 deploy_hooks P12 同构）。
#   三态：①盘上件 ≠ 装时基线 ⇒ 本机改过，跳过不覆盖（protected·显形呈报）
#         ②盘上件 = 基线而包侧件已变 ⇒ 包侧更新，备份后覆盖（losses 留痕）
#         ③无基线（首装/历史装机）⇒ 备份后落件并建档
# ─────────────────────────────────────────────────────────────────────────
def _deploy_fp_path(mc):
    return os.path.join(mc, ".install", "deploy_fingerprints.json")


def _load_deploy_fp(mc):
    p = _deploy_fp_path(mc)
    if os.path.isfile(p):
        try:
            with open(p, encoding="utf-8") as f:
                return _rekey_ledger(json.load(f))
        except Exception:
            print("⚠️ deploy_fingerprints.json 不可解析——本轮回退无基线行为"
                  "（改件无跳过保护·仍备份+留痕）")
    return {}


def _deploy_ctx(mc, dry=False):
    return {
        "base": {} if dry else _load_deploy_fp(mc),
        "protected": [], "losses": [], "landed": [], "written": set(), "sidecars": [],
        "backup_root": os.path.join(mc, "记忆琥珀",
                                    "升级前备份_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S")),
    }


def _guarded_copy(src, dst, mc, rel, dry, ctx):
    rel = _relkey(rel)   # 键位归一：基线/保护/损失/landed 全用 "/" 形态（见 _relkey docstring）
    """走保护原语的落件。返回 True=已落件（或 dry 拟落），False=本机改动被保护跳过。"""
    # 本轮已写过的同一落点不再过保护判据：脚本中心由三个源目录平铺到同一 dst，
    # 第二三次落件时盘上件是本轮自己刚写的（且尚未占位符替换），与上轮基线必然不等，
    # 误判成「本机改动」会把包侧更新挡掉（自引入缺陷·隔离两遍装实测逮到）。
    # 同源异内容另有 deploy_script_center 的 _PKG_CONFLICTS 闸负责，本处不重复判。
    if rel in ctx["written"]:
        if not dry:
            _copy(src, dst, dry)
        return True
    cur = _sha8(dst) if os.path.isfile(dst) else None
    rec = ctx["base"].get(rel)
    if rec and cur and cur not in (rec.get("installed_sha8"), rec.get("pkg_sha8"), "-"):
        if rel not in ctx["protected"]:      # 三源目录平铺同一落点·⛔重复计数
            ctx["protected"].append(rel)
        # v2.2.38 H（#7 态②·脚本中心域）：本机已改且包侧已修 ⇒ 落 .pkg-new sidecar（判据单源 _pkg_side_fixed）
        if _pkg_side_fixed(rec, src) and not dry:
            _sc = _write_sidecar(src, dst, mc, dry)
            if _sc and rel not in ctx.setdefault("sidecars", []):
                ctx["sidecars"].append((rel, _sc))
        return False
    if cur is not None:
        pkg_now = _sha8(src)
        if rec is None or rec.get("pkg_sha8") != pkg_now:
            if rel not in ctx["losses"]:
                ctx["losses"].append(rel)
            if not dry:
                bp = os.path.join(ctx["backup_root"], rel)
                try:
                    os.makedirs(os.path.dirname(bp), exist_ok=True)
                    shutil.copy2(dst, bp)
                except OSError:
                    pass
    if dry:
        return True
    _copy(src, dst, dry)
    ctx["written"].add(rel)
    # v2.2.38 remediation P2-3：landed 带 srcdir（包内源目录）——三态呈报/基线按记录源路径取
    #   包侧 sha（旧实现只探 references/scripts/<basename> ⇒ KB 引擎-min 与 hooks/devtools
    #   独有件的「包侧更新可达/双边已改」永不显形）
    # P2-3 夹具修正：srcdir=完整目录（references/知识联邦引擎-min/scripts 三段形·两段截断会让
    #   report 探不到包侧件静默按未变——夹具实证）
    ctx["landed"].append((rel, dst, _sha8(src),
                          os.path.dirname(os.path.relpath(src, PKG)).replace(os.sep, "/")))
    return True


def _deploy_closeout(mc, ctx, scope, dry=False):
    """写指纹基线 + 损失/保护清单 + 终端显形。⛔静默覆盖是本原语要治的病。"""
    if dry:
        if ctx["protected"]:
            print("  [dry-run] 🛡️ 本机改动将跳过 %d 件（%s）" % (
                len(ctx["protected"]), ", ".join(ctx["protected"][:6])))
        return
    if ctx["landed"]:
        data = _load_deploy_fp(mc)
        for _landed in ctx["landed"]:
            rel, dst, pkg_sha = _landed[0], _landed[1], _landed[2]
            _srcdir = _landed[3] if len(_landed) > 3 else "references/scripts"  # P2-3：旧调用兼容
            data[_relkey(rel)] = {"pkg_sha8": pkg_sha, "installed_sha8": _sha8(dst), "srcdir": _srcdir}
        p = _deploy_fp_path(mc)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp-deployfp"
        with _write_text(tmp) as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    if ctx["protected"]:
        print("  🛡️ 本机改动保护（%s）：%d 件未被包版覆盖：%s" % (
            scope, len(ctx["protected"]),
            ", ".join(ctx["protected"][:8]) + ("…" if len(ctx["protected"]) > 8 else "")))
        print("     要收包侧新版：手工合并，或删除该件后重装即回包版。")
    if ctx.get("sidecars"):
        # v2.2.38 H（#7 态②收口）：双边已改（本机改动+包侧已修）的 sidecar 清单——可抽检三件套：路径/期望/实际 sha
        print("  📎 双边已改 sidecar（包侧新版已落 .pkg-new·占位符已填）：%d 件" % len(ctx["sidecars"]))
        for rel, side in ctx["sidecars"][:8]:
            _dst = side[:-len(".pkg-new")]
            print("     · %s\n       本机(现盘) sha8=%s ｜ 包侧新版 sha8=%s\n       合并：diff %s %s → 改本机件 → 删 .pkg-new；"
                  "移除本机补丁：删 %s 后重装（保护放行·官方新版直达）" % (
                rel, _sha8(_dst), _sha8(side), side, _dst, _dst))
    if ctx["losses"]:
        lp = os.path.join(mc, ".install", "upgrade-losses-%s.md" % scope)
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        with _write_text(lp) as f:
            f.write("# 本次覆盖的已存在件（%s·写侧保护原语生成·⛔静默覆盖）\n\n"
                    "备份去向：`%s`\n\n| 件 | 覆盖前 sha8 | 包内 sha8 |\n|:---|:---|:---|\n"
                    % (scope, ctx["backup_root"]))
            for rel in ctx["losses"]:
                bp = os.path.join(ctx["backup_root"], rel)
                f.write("| %s | %s | %s |\n" % (
                    rel, _sha8(bp) if os.path.isfile(bp) else "-",
                    _sha8(os.path.join(mc, rel))))
        print("  ⚠️ [损失清单] %s：%d 件已存在件被包版覆盖（备份 %s）→ .install/upgrade-losses-%s.md"
              % (scope, len(ctx["losses"]), ctx["backup_root"], scope))


def deploy_script_center(mc, dry=False):
    """①生成脚本中心（用户拥有的完整脚本副本）。

    🔴 **2026-10-03 补第三拷贝源 `references/digital-twin/devtools`**（hermes 端缺口根治）：

    **病根**：`runtime_paths` 的 `devtools` 键 → `<MC>/脚本中心`（安装器写死的落点），
    而 **16 个插件的全部脚本引用都走 `rp("devtools")`**。
    分身件（`doenglingz_inject_prompt.py` / `tsl_tree_hook.py` / 三只读守卫 …）
    却只由 `deploy_digital_twin` 部署到 `<MC>/数字分身/devtools/` ⇒ **两个落点**。

    ⇒ 端用户机上：`os.path.join(rp("devtools"), "doenglingz_inject_prompt.py")`
    指向一个**不存在**的文件 ⇒ `_INJECT` 悬空 ⇒ `pre_llm_call` 注入链**静默空转**
    （插件自己 `except: return None` ⇒ 不报错·不阻断·童灵恒驻核不上岗）。
    ⛔ 这正是 12 号协议 §5.7「作者机 100% 测不出」同族病：作者机 `脚本中心/`
    是开发工具的历史镜像 ⇒ 件都在 ⇒ 本机全绿。

    **修法选型（两候选）**：

    | 方案 | 动作 | 代价 |
    |:---|:---|:---|
    | **B1 部署面同步**（本函数·采用） | 分身件同源副本也落 `<MC>/脚本中心/` | 一处改动·零插件改动 |
    | B2 插件引用根改指 | 插件改走 `rp("twin")+"devtools"` | 改 N 个插件·**引入第二个取件面** |

    选 B1 的理由：`devtools` 键是**插件唯一取件面**（声明层单一真源），
    副本必须就位——**不是给键加别名**。
    `数字分身/devtools/` 那份**继续保留**（`deploy_hooks` 的 ROSTER 钩子链从那里拷，
    职责不同·不废）；两份同名同源 ⇒ sha 相同 ⇒ `devtools_single_source_guard`
    判据③不报分叉。

    """
    dst_root = os.path.join(mc, "脚本中心")
    n = 0
    _ctx = _deploy_ctx(mc, dry)
    # 🔴 2026-10-07 冲突显形化（皮叔「彻底根治」·病根＝平铺覆盖静默拿旧版）：
    #   三目录平铺到同一 dst_root ⇒ 同名文件**后复制者覆盖先复制者**，
    #   而遍历序 ≠ 内容新旧 ⇒ 端用户静默拿到滞后副本。
    #   实测铁证：hook_protocol.py 的 v0.2 修复标记在 dt-devtools 侧缺失，
    #   而 dt-devtools 遍历序最后 ⇒ 恒赢 ⇒ 端用户拿无修复版。
    #   修法：**同名异内容即显式失败**——⛔ 不静默覆盖、⛔ 不自动挑边
    #   （挑边＝猜；猜错＝把新版丢掉·比报错更坏）。
    #   判据＝_deident_norm 归一（路径形态差异不算冲突·脱敏本就如此）。
    _seen = {}         # name -> (dir, normalized_text)
    _conflicts = []    # [(name, first_dir, dup_dir)]
    for d in ("references/scripts", "references/hooks",
              "references/digital-twin/devtools"):   # ⛔ 第三源·见 docstring
        src_dir = os.path.join(PKG, d)
        if not os.path.isdir(src_dir):
            continue
        if not dry:
            os.makedirs(dst_root, exist_ok=True)
        for name in sorted(os.listdir(src_dir)):
            src = os.path.join(src_dir, name)
            if not os.path.isfile(src):
                continue
            # 🔴 OS 残料不参与同名判定、也不落用户脚本中心（2026-12-17 e2e 实证）：
            #   Finder 在使用机上随时重建 `.DS_Store`，mirror-sync `purge_package_junk` 清完又长；
            #   两目录各一份且字节不等 ⇒ 本闸把零价值元数据判成「滞后副本」⇒ 装机当场中止。
            #   这类件本就归归档排除面管辖（⛔随包出货），判它新旧没有语义。
            #   ⛔只排除枚举出的残料名，真内容件照旧必红——牙见
            #   `开发工具/buluotuo-release-sync/tests/test_conflict_gate_osmeta.py`（T1/T4）。
            if name in PKG_CONFLICT_OS_META:
                continue
            try:
                with open(src, encoding="utf-8", errors="replace") as f:
                    _norm = _deident_norm(f.read())
            except Exception:
                _norm = None
            if _norm is not None and name in _seen:
                _prev = _seen[name][1]
                if _prev is not None and _prev != _norm:
                    _conflicts.append((name, _seen[name][0], d))
            elif _norm is not None:
                _seen[name] = (d, _norm)
            _guarded_copy(src, os.path.join(dst_root, name), mc,
                          os.path.join("脚本中心", name), dry, _ctx)
            n += 1
    if _conflicts:
        # Fail-Loud：把「静默覆盖」变成「装包当场报错」——端用户负担＝装不上且看见原因，
        # 而非装上了却在几周后表现为「功能时灵时不灵」。
        # ⚠️ dry-run 只报告不阻断（dry-run 语义＝"看会发生什么"·阻断留给真实执行）。
        # ⚠️ 本函数返回契约是**单个 int**（main() L1932 按 int 收）⇒ 不改返回类型，
        #    改用模块级标志 _PKG_CONFLICTS，由 main() 统一 exit 1。
        global _PKG_CONFLICTS
        _PKG_CONFLICTS = list(_conflicts)
        print("!! 脚本中心同名冲突 %d 处（⛔ 不自动挑边·不静默覆盖·%s）："
              % (len(_conflicts),
                 "即将中止安装" if (not dry and os.environ.get("_BLUOLUO_PKG_CONFLICT_STRICT", "1") == "1")
                 else "仅报告·继续安装"))
        for name, a, b in _conflicts[:12]:
            print("   - %s：%s ≠ %s" % (name, a, b))
        if len(_conflicts) > 12:
            print("   ...及另外 %d 处" % (len(_conflicts) - 12))
        print("!! 修法：删掉滞后副本（三目录本应同源），或补 manifest 登记声明差异是端变体。")
        print("!! 审计工具：开发工具/buluotuo-release-sync/pkg_conflict_audit.py")
        # 硬阻断：开关打开且非 dry-run 时**在函数内**中止——
        #   放main() 里会漏（本函数可被单独调用·实测开关无效）。
        #   ✅ 默认开（2026-10-07 步4收口·QoderCN 清账完成：三目录 268 同名件 raw 全归一·audit --strict rc=0·strict 实跑 808 件 0 冲突）。
        #   逃生口：_BLUOLUO_PKG_CONFLICT_STRICT=0 显式关（仅供清障调试·⛔端用户常态不该用）。
        if not dry and os.environ.get("_BLUOLUO_PKG_CONFLICT_STRICT", "1") == "1":
            print("!! 安装中止：%d 处同名异内容未声明留哪份 —— "
                  "端用户装到未声明的版本比装不上更坏。" % len(_conflicts))
            raise SystemExit(1)
    # ③ 知识联邦引擎-min（卡生产引擎·真源独立部署 → <MC>/知识联邦引擎/·2026-10-03 从脚本中心下独立）
    #    边界确认：min版=端用户运行必需的最小集（2026-10-10 腿F案后 16 件·计数以目录实盘为准：
    #    原9件=向量构建/概念提取/碰撞扫描/阅读状态推导/索引重建/源哈希/卡片元数据同步+2环境路径助手；
    #    补收7件=SKILL.md 引用却未随包的碰撞闭环承诺资产（sync_collision_queue/lint_collision_card/
    #    concept_projection/scan_card_citations/cross_type_collision_scan/scan_citation_candidates/concept_coverage_stats）；
    #    （2026-10-07 你裁决：模型压缩件 quantize_export 撤出对外包·作者自用；量化识别逻辑保留在 build/search 内·仅产物存在时生效）
    #    完整版含作者侧运营数据（cache/logs/vectors/calibration 等）→ ⛔不入包。
    #    ⚠️ route_table.json 例外(2026-10-19 Q1 归正)：非运营数据，是 search_kb 引擎根
    #      **功能判据**(search_kb L88 靠"目录含 route_table.json"选根·缺则语义层降级 BM25)，
    #      V2.2.4 审计#1 判定为分发漏件已补入包·勿再按旧口径当"运营数据"删掉。
    #    vectors/INDEX 属派生产物(用户机 build_kb_vectors/regen 自建)·仍 ⛔ 不入包(隐私+无用)。
    kb_dst = os.path.join(mc, "脚本中心", "知识联邦引擎")
    min_src = os.path.join(PKG, "references", "知识联邦引擎-min")
    if os.path.isdir(min_src):
        for root, dirs, files in os.walk(min_src):
            rel = os.path.relpath(root, min_src)
            tdir = kb_dst if rel == "." else os.path.join(kb_dst, rel)
            if not dry:
                os.makedirs(tdir, exist_ok=True)
            for name in sorted(files):
                _guarded_copy(os.path.join(root, name), os.path.join(tdir, name), mc,
                              os.path.relpath(os.path.join(tdir, name), mc), dry, _ctx)
                n += 1
        if not dry:
            for root, _dn, fs in os.walk(kb_dst):
                for name in fs:
                    if name.endswith(TEXT_EXT):
                        _fill(os.path.join(root, name), mc)
    # 占位符替换（脚本中心里的副本·全层级遍历）
    if not dry:
        for root, dirs, files in os.walk(dst_root):
            for name in files:
                p = os.path.join(root, name)
                if name.endswith(TEXT_EXT):
                    _fill(p, mc)
    _deploy_closeout(mc, _ctx, "scripts", dry)
    if not dry:
        assert_no_ph_residue([x[1] for x in _ctx["landed"]], "脚本中心/")
    # #14 可选本地生成件声明（2026-12-12 WB端2.2.36反馈#14 第二项·隐私隔离裁定）：
    #   data/kb_no_map.json（作者私人书目映射 191KB）⛔不随包分发——record_card_trigger
    #   缺件时在有书名提及的轮次显式自报并降级（见该件 _warn_kbmap），此处装机时声明一次，
    #   防端用户把「缺失自报」误读为安装缺陷（INSTALL.md「可选本地生成件」节同口径）。
    if not dry:
        print("  ℹ️ 可选本地生成件: <MC>/脚本中心/data/kb_no_map.json 未随包分发（私人数据隔离）——"
              "书名归一需要时运行 python3 <MC>/脚本中心/kb_no_map.py 生成；缺失时 record_card_trigger 自报降级，非安装缺陷")
    return n


RULE_DATA = ["rule_triggers.yaml", "rule_conflict_signals.yaml", "match_coverage_baseline.json"]  # v2.1.3 腿F清账轮+匹配面存量账（match_coverage_check.py --check 消费·装机即有豁免基线，缺则 fail-closed exit2）
"""规则层运行时数据：铁律硬墙（rule_fragment_inject / rule_three_layer_guard）
从 `<MC>/记忆规则/` 读这些文件——缺则硬墙**静默零注入**（实测：rc=0、无输出、无报错）
或缺冲突信号（退化为内置默认组）。包内源在 references/scripts/，安装时必须落到 `<MC>/记忆规则/`。"""


def install_rule_data(mc, dry=False):
    """把规则层运行时数据装到 <MC>/记忆规则/。

    ⚠️ 2026-10-09 缺陷②根治（布洛陀2.1.0上游反馈·本机端=唯一主源，安装包=下游映射）：
    原语义＝无条件幂等覆盖，会把终端**手工维护**的 rule_triggers.yaml 真源
    冲成包内编译产物（实证：40 条→30 条，032-040 触发规格全丢＝预注入硬墙缺位）。
    新语义：覆盖前查目标文件头（前 8 行）的外部维护声明——命中「本机不引入 / 手工维护+⛔」
    任一标记 ⇒ [SKIP] 保留用户版并显形告警，⛔不静默覆盖；未命中 ⇒ 维持幂等覆盖（标准流）。
    （配套：rule_triggers.yaml / rule_conflict_signals.yaml 已入 conffiles 三路比较册。）

    ⚠️ SD-1 根治（2026-10-22 上游反馈单V2·方案A 判据跳过）：
    文件头关键词闸只护"知道往头里写声明"的机器——实证=Win 用户机 2.2.4/2.2.8 两连覆盖
    （43→38/50→38·客户脱敏红线013 触发失效·全程无报错）。本腿加**物理判据**：
    每次装机把写入件的 sha256 指纹存 <MC>/.install/rule_data_snapshot.json；
    下次装机本机件 hash≠基线 ⇒ 装后被手改 ⇒ SKIP+差异摘要+冲突回执，⛔不静默覆盖；
    hash==基线 ⇒ 未动 ⇒ 维持幂等覆盖（标准流）。判据对 RULE_DATA 全件生效，
    一次投入覆盖整类问题（Skill 面 deploy_skills md5 比对先例的规则层同构，消防线强度分裂）。
    老版装机无快照：首见件只写基线不拦截（无从判定过去，第二次装机起保护）。"""
    done = []
    _snap_path = os.path.join(mc, ".install", "rule_data_snapshot.json")
    try:
        _snap = json.load(io.open(_snap_path, encoding="utf-8")) if os.path.isfile(_snap_path) else {}
    except Exception:
        _snap = {}
    _sd1_conflicts = []
    for name in RULE_DATA:
        src = os.path.join(PKG, "references/scripts", name)
        if not os.path.isfile(src):
            continue
        dst_dir = os.path.join(mc, "记忆规则")
        if not dry:
            os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, name)
        # 缺陷②根治：外部维护声明检测（标记判据取自用户文件头，如
        #   「# ⛔ 本机不引入 gen_rule_triggers.py 编译器」/「手工维护」）
        _maint = False
        if os.path.isfile(dst):
            try:
                _head = "\n".join(open(dst, encoding="utf-8").read(4096).splitlines()[:8])
                _maint = ("本机不引入" in _head) or ("手工维护" in _head and "⛔" in _head)
            except Exception:
                _maint = False
        if _maint:
            print("     └ [SKIP] %s：目标文件头声明外部/手工维护——保留你的版本，不覆盖（缺陷②根治·本机=主源）" % name)
            done.append(name + "(SKIP·保留本机版)")
            continue
        # SD-1 物理判据（2026-10-22）：声明闸之后、覆盖之前——hash 对比上次装机写入基线
        if os.path.isfile(dst):
            _cur8 = _sha8(dst)
            _base8 = _snap.get(name)
            if _base8 and _cur8 != "-" and _base8 != "-":
                if _cur8 != _base8:
                    _sd1_conflicts.append((name, dst, src, _cur8, _base8))
                    print("     └ [SKIP] %s：本机件与上次装机基线不一致（%s≠%s）——装后被手改，保留你的版本；"
                          "差异摘要见 .install/rule-data-conflicts.md（SD-1 根治·判据跳过）" % (name, _cur8, _base8))
                    done.append(name + "(SKIP·检出本机改动·保留)")
                    continue
            elif not _base8:
                print("     └ [BASE] %s：快照无此件基线（老版本装机）——本次写入基线，下次装机起生效保护" % name)
        _copy(src, dst, dry)
        if not dry:
            _fill(dst, mc)
            _snap[name] = _sha8(dst)
        done.append(name)
    if not dry:
        try:
            os.makedirs(os.path.dirname(_snap_path), exist_ok=True)
            with _write_text(_snap_path) as _f:
                json.dump(_snap, _f, ensure_ascii=False, indent=1)
        except Exception as _e:
            print("     └ ⚠️ 快照写入失败（SD-1 保护本轮未落·不阻断安装）：%s" % _e)
        if _sd1_conflicts:
            _cp = os.path.join(mc, ".install", "rule-data-conflicts.md")
            try:
                with _write_text(_cp) as _f:
                    _f.write("# 规则层本机改动冲突（SD-1 判据跳过生成·⛔静默覆盖的对账回执）\n\n")
                    for _n, _d, _s, _c, _b in _sd1_conflicts:
                        try:
                            _dl = len(io.open(_d, encoding="utf-8").read().splitlines())
                        except Exception:
                            _dl = -1
                        try:
                            _sl = len(io.open(_s, encoding="utf-8").read().splitlines())
                        except Exception:
                            _sl = -1
                        _f.write("- **%s**：本机 %d 行·包内 %d 行｜本机指纹 %s·上次写入基线 %s\n"
                                 "  处置：本机版已原样保留未覆盖；如需包内新版，人工 diff 合并后删除快照里该件条目重跑安装\n"
                                 % (_n, _dl, _sl, _c, _b))
                print("     └ [冲突回执] %d 件本机改动已显形：%s" % (len(_sd1_conflicts), _cp))
            except Exception as _e:
                print("     └ ⚠️ 冲突回执写入失败：%s" % _e)
    return done


RULE_FILES = ["用户基本规则-铁律版.md", "用户基本规则-摘要版.md", "用户基本规则-详解存档版.md"]
# C14（2026-10-15）：摘要版三表的 [Qn·答案待注入]/[Qn·规则待派生] 是 step5 注入位，
# 装后必然 ≠模板——重跑链A 不得判"用户手改"。模式与模板占位格同源（C08 定稿格式）。
_SUMMARY_FILL_RX = r"\[Q\d+·(?:答案待注入|规则待派生)\]"
"""三层规则文件：铁律硬墙的**注入源**（rule_fragment_inject 读铁律版做预注入；
rule_three_layer_guard 读三层做版本一致性 + 冲突路由校验）。

安装语义＝**断章增量**（2026-10-02 断章引擎落地·宪法 §2.0 C1-C7）：
⛔ 不再幂等覆盖——用户在铁律版里加的条目 / 调过的顺序 / 改过的措辞**必须原样保留**，
布洛陀只写自己那一个标记段（`<!-- BULUOTUO:BEGIN rules.xxx -->`）。
升级时只替换段内正文；段外一字节不动；段内被用户手改 ⇒ 报冲突不自动覆盖。
（历史语义：幂等覆盖·见 .bak-20261002-premerge/install_scripts.py）"""


def _load_merge_engine():
    """载入断章增量引擎（references/scripts/buluotuo_merge.py）。

    ⚠️ 用 importlib 按路径载入，不加进 sys.path：⛔ 免得把整个
    references/scripts/ 目录暴露成可导入包（那里全是钩子脚本）。
    """
    import importlib.util
    mpath = os.path.join(PKG, "references", "scripts", "buluotuo_merge.py")
    if not os.path.isfile(mpath):
        raise RuntimeError("断章引擎缺失：%s（安装中止·⛔不回退到覆盖）" % mpath)
    spec = importlib.util.spec_from_file_location("buluotuo_merge", mpath)
    if spec is None or getattr(spec, "loader", None) is None:
        raise RuntimeError("断章引擎无法载入：%s（安装中止·⛔不回退到覆盖）" % mpath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rule_sid(name):
    """规则文件名 → 段 id。`用户基本规则-铁律版.md` ⇒ `rules.tielu`。

    ⚠️ 段 id 必须**稳定**：一旦发出去就不能改，否则升级时找不到旧段
    ⇒ 会当成"文件里没有本段" ⇒ 追加第二个半截段（实测踩过标记不配对）。
    """
    return {
        "用户基本规则-铁律版.md": "rules.tielu",
        "用户基本规则-摘要版.md": "rules.summary",
        "用户基本规则-详解存档版.md": "rules.detail",
    }.get(name, "rules." + name.replace(".md", ""))


def _rule_version(text):
    """抽三层规则文件的版本号（正文区 `> 版本：v8.28 | 创建：…`）。

    ✅ 返回如 "v8.28"；⛔ 抽不到返回 None（调用方据此走完整合并·⛔ 不假设一致）。
    ⚠️ 版本号在**正文区不在 frontmatter**——与铁律版「三层共享同一版本号」纪律配套：
       改任一层 ⇒ 三层版本号一起升 ⇒ 比对时三件必须一起看。
    """
    import re as _re
    m = _re.search(r"^>\s*版本[：:]\s*(v[\d.]+)", text, _re.M)
    return m.group(1) if m else None


_TIELU_HEAD_RE = re.compile(r"^###\s*铁律-(\d{3})", re.M)
_HEAD_STOP_RE = re.compile(r"^#{2,3}\s", re.M)


def _norm_cmp(s):
    """条目正文归一（与断章引擎 _cmp_norm 同口径：删纯空行·rstrip·不动缩进）。"""
    return "\n".join(l.rstrip() for l in (s or "").splitlines() if l.strip())


def _rule_items(text):
    """全文解析为 {编号: 归一正文}。条目= `^### 铁律-NNN` 行至下一个 ##/### 标题行。"""
    items = {}
    for m in _TIELU_HEAD_RE.finditer(text):
        nxt = _HEAD_STOP_RE.search(text, m.end())
        end = nxt.start() if nxt else len(text)
        items[int(m.group(1))] = _norm_cmp(text[m.end():end])
    return items


_TTL_EXPIRY_RX = re.compile(r"(过期[:：]\s*)[^\]\n]*(?=\])")


def _ttl_expiry_norm(text):
    """把条目正文里的「过期: <日期/安装日+N>」统一换成「过期: <TTL>」，只用于比较、不落盘。"""
    return _TTL_EXPIRY_RX.sub(r"\g<1><TTL>", text)


def _tielu_precheck(cur_text, new_body):
    """缺陷①根治（2026-10-09·布洛陀2.1.0上游反馈）：铁律版无标记段时的号位/等价预检。

    病根：断章引擎 C5「文件已存在且无段⇒追加文末」是盲写——终端铁律版若还是
    幂等覆盖时代的 plain 文件（内容≈上游但编号/裁剪不同），首升断章包必然整file
    双份（号位错开者出现「铁律-013 两次且语义冲突」级事故；标准用户同号双份同样坏）。
    判据（本机=唯一主源，包是下游映射，⛔包侧不抢写主源号位空间）：
      上游条 vs 本机条 → 同号等值 / 换号等价 / 同号异文(冲突) / 本机没有(新增)。
    除「任一侧无铁律结构(本判据不适用)」外，任何非全等价 ⇒ 不写、只显形
    （与 C7 报告不裁决哲学同构；上游新增条目的归属由主源侧裁决，⛔不自动追加到本机上界之后）。
    返回 (verdict, lines)：verdict ∈ SAFE / EQUIV / CONFLICT
    ⚠️ 等价比较先归一 TTL「过期」字段：到期日是安装日推算出来的每机状态，不是条目内容。
    不归一 ⇒ 早一次装机写入的历史文件与本次解析正文恒差几十条日期行，
    「全等价」被误判成「号位冲突」，用户升级时收到一条本该静默的裁决请求（2026-12-01 V2.2.35 夹具 P8 实测）。
    """
    cur_items = {k: _ttl_expiry_norm(v) for k, v in _rule_items(cur_text).items()}
    new_items = {k: _ttl_expiry_norm(v) for k, v in _rule_items(new_body).items()}
    if not new_items or not cur_items:
        return "SAFE", []                      # 任一侧无铁律结构 ⇒ 交引擎常规路径
    norm2num = {}
    for k, v in cur_items.items():
        norm2num.setdefault(v, k)
    n_equiv = n_conflict = n_new = 0
    lines = []
    for num in sorted(new_items):
        if num in cur_items and new_items[num] == cur_items[num]:
            n_equiv += 1
            lines.append("铁律-%03d：同号等值（重复注入将双份）" % num)
        elif new_items[num] in norm2num:
            n_equiv += 1
            lines.append("铁律-%03d ↔ 本机铁律-%03d：换号等价（内容已在·跳过）" % (num, norm2num[new_items[num]]))
        elif num in cur_items:
            n_conflict += 1
            lines.append("铁律-%03d：同号异文（号位冲突·须人工裁决）⚠️" % num)
        else:
            n_new += 1
            lines.append("铁律-%03d：上游新增·本机没有（归主源侧裁决是否吸收，包不代写）" % num)
    if n_conflict or n_new:
        return "CONFLICT", lines
    if n_equiv == len(new_items):
        return "EQUIV", lines
    return "CONFLICT", lines


_TTL_LAW_RX = re.compile(r"###\s+(铁律-\d{3})")
_TTL_STAMP_RX = re.compile(r"过期[:：]\s*(?:安装日\+(\d+)d|(\d{4}-\d{2}-\d{2}))")


def _ttl_stamp_map(text):
    """按 (铁律号, 序位) 收集 TTL 日期，返回 {(law, i): (Nd, 绝对日期或 None)}。

    设计哲学（2026-12-01 用户令「TTL 要通用」）：模板不再发作者侧绝对日期，
    故模板里是 `安装日+90d`，用户机文件里是解析后的绝对日期，两形态都要认。
    """
    out, law, idx = {}, "", {}
    for line in (text or "").splitlines():
        mh = _TTL_LAW_RX.match(line)
        if mh:
            law = mh.group(1)
            idx.setdefault(law, 0)
            continue
        for m in _TTL_STAMP_RX.finditer(line):
            i = idx.get(law, 0)
            idx[law] = i + 1
            out[(law, i)] = (m.group(1), m.group(2))
    return out


def _ttl_base_resolve(text, base=None, old_text=None):
    """把模板 TTL 基期落成绝对日期（v1·2026-12-01）。

    - 首装：`过期: 安装日+90d` ⇒ 当天 + 90 天（基期＝安装日）。
    - 升级：同一铁律同一序位在旧文件里已有绝对日期 ⇒ 沿用它，
      ⛔不重置用户机的到期时钟（否则每次升级都把到期日推后，审计永远不到期）。
    返回 (新文本, 新起算条数, 沿用条数)。
    """
    base = base or datetime.date.today()
    old = _ttl_stamp_map(old_text) if old_text else {}
    law = ""
    idx = {}
    stats = {"new": 0, "keep": 0}
    out = []
    for line in text.splitlines():
        mh = _TTL_LAW_RX.match(line)
        if mh:
            law = mh.group(1)
            idx.setdefault(law, 0)
        if line.startswith("> TTL:"):
            line = re.sub(r"写入：\d{4}-\d{2}-\d{2}", "写入：安装日", line)
            line = re.sub(r"上次复审：\d{4}-\d{2}-\d{2}", "上次复审：安装日", line)
            line = re.sub(r"过期：\d{4}-\d{2}-\d{2}", "过期：安装日+90d", line)

        def _sub(m, _law=law):
            i = idx.get(_law, 0)
            idx[_law] = i + 1
            kept = old.get((_law, i))
            if kept and kept[1]:
                stats["keep"] += 1
                return "过期: %s" % kept[1]
            nd = m.group(1) or "90"
            stats["new"] += 1
            return "过期: %s" % (base + datetime.timedelta(days=int(nd))).isoformat()

        out.append(_TTL_STAMP_RX.sub(_sub, line))
    return "\n".join(out) + ("\n" if text.endswith("\n") else ""), stats["new"], stats["keep"]


def _rule_sec_sha(bm, text, sid):
    """规则段指纹（16 位·与 bm._cmp_norm 同口径）：.install 基线快照对账用。"""
    import hashlib as _hl
    _fm, _bd = bm.split_frontmatter(text or "")
    if not _bd:
        return None
    try:
        _sec = bm.read_section(_bd, sid)
    except Exception:
        return None
    if _sec is None:
        return None
    return _hl.sha256(bm._cmp_norm(_sec).encode("utf-8")).hexdigest()[:16]


def _carry_summary_answers(bm, old_text, new_text, sid):
    """摘要版升级 carry-over（2026-12-15 端用户反馈根治）：旧段 Q 表里已注入的
    答案/派生规则 → 搬进新模板占位格（按 Qn 行对齐）。无搬运返回 None。"""
    import re as _re
    _ofm, _ob = bm.split_frontmatter(old_text or "")
    if not _ob:
        return None
    try:
        _os = bm.read_section(_ob, sid)
    except Exception:
        return None
    if not _os:
        return None
    _row = _re.compile(r"^\|\s*(Q\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|\s*$")
    _ph = _re.compile(r"^\[Q\d+·(?:答案待注入|规则待派生)\]$")
    old = {}
    for ln in _os.splitlines():
        m = _row.match(ln)
        if m:
            old[m.group(1)] = (m.group(3).strip(), m.group(4).strip())
    if not old:
        return None
    out, changed = [], False
    for ln in new_text.splitlines():
        m = _row.match(ln)
        if m and m.group(1) in old:
            q, theme = m.group(1), m.group(2).strip()
            ans, rule = m.group(3).strip(), m.group(4).strip()
            oa, orl = old[q]
            if _ph.match(ans) and oa and not _ph.match(oa):
                ans, changed = oa, True
            if _ph.match(rule) and orl and not _ph.match(orl):
                rule, changed = orl, True
            ln = "| %s | %s | %s | %s |" % (q, theme, ans, rule)
        out.append(ln)
    if not changed:
        return None
    return "\n".join(out) + ("\n" if new_text.endswith("\n") else "")


def install_rule_files(mc, dry=False):
    """把三层规则文件装到 <MC>/记忆规则/（**断章增量**·⛔ 不覆盖用户改动）。

    返回 [(文件名, status, msg)]，status ∈
    CREATED / UPDATED / UNCHANGED / CONFLICT。
    ⚠️ CONFLICT 不静默吞掉：调用方须把它排印给用户（C7·报告不裁决）。
    """
    bm = _load_merge_engine()
    src_dir = os.path.join(PKG, "references/templates")
    dst_dir = os.path.join(mc, "记忆规则")
    backup_dir = os.path.join(mc, "记忆琥珀", "安装前备份")
    done = []
    # ── 2026-12-15 端用户反馈根治：「官方旧版≠手改」误判 ──
    #   病根：C7 冲突判据拿 old_section 比「新模板」⇒ 跨版本旧文件必判 CONFLICT（v8.38→v8.64
    #   三件原样保留·永远升不上）。修：① 装机基线快照 .install/rule_files_snapshot.json
    #   （装完记段指纹 sid→sha）：下次升级 old==基线 ⇒ 未手改 ⇒ 放行段内升级；
    #   ② 无基线老装机（首见）：旧版本行≠新版本 ⇒ 按官方旧版放行（写前 do_backup 仍备份）；
    #   ③ 摘要版已注入答案 → 升级 carry-over。基线不符（真手改）→ 仍旧 CONFLICT·零改动。
    _snap_path = os.path.join(mc, ".install", "rule_files_snapshot.json")
    try:
        _snap = json.load(io.open(_snap_path, encoding="utf-8")) if os.path.isfile(_snap_path) else {}
    except Exception:
        _snap = {}
    _snap_dirty = False
    for name in RULE_FILES:
        src = os.path.join(src_dir, name)
        if not os.path.isfile(src):
            continue
        if not dry:
            os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, name)
        sid = _rule_sid(name)
        # 模板原文同样过一遍占位符替换，否则冲突判定会误报（用户文件是替换后的）
        with open(src, "r", encoding="utf-8") as f:
            _tpl_raw = _fill_text(f.read(), mc)
        _old_txt = None
        if os.path.isfile(dst):
            try:
                with open(dst, "r", encoding="utf-8", errors="replace") as _of:
                    _old_txt = _of.read()
            except Exception:
                _old_txt = None
        # TTL 基期通用化（2026-12-01）：模板发相对基期，落位时按安装日算；
        # 升级沿用你机已有日期，⛔不重置到期时钟。
        body, _ttl_new, _ttl_keep = _ttl_base_resolve(_tpl_raw, old_text=_old_txt)
        tpl = body
        # ── 版本号参与判定说明（2026-10-03·你判据「和用户现有版本号不一致就是有差异」）
        #   ⚠️ **版本号只作说明·⛔ 不作跳过条件**——首版曾写成"版本一致即跳过"，
        #      实测抓到回归：用户在段内改了内容但版本号没变时，预筛直接 UNCHANGED
        #      ⇒ **用户改动被静默忽略**（与增量保护初衷相反）。已回退为"仍走段比对·版本号进 msg"。
        #   ✅ 版本号的真实价值：① 告诉用户「包内 vX → 你的是 vY」② 段级 CONFLICT 时提供上下文。
        _v_new = _rule_version(tpl)
        _v_old = _rule_version(open(dst, encoding="utf-8").read()) if os.path.isfile(dst) else None
        _vtag = ""
        if _v_new and _v_old:
            _vtag = "版本 %s→%s" % (_v_old, _v_new) if _v_new != _v_old else "版本一致 %s" % _v_new
        # ── 2026-12-15 官方旧版判定：基线快照 / 无基线按版本行（见函数头注释）──
        if os.path.isfile(dst) and name == "用户基本规则-摘要版.md":
            try:
                _carried = _carry_summary_answers(bm, _old_txt, tpl, sid)
            except Exception:
                _carried = None
            if _carried:
                tpl = body = _carried
        _h_old = _rule_sec_sha(bm, _old_txt, sid) if _old_txt else None
        _h_new = _rule_sec_sha(bm, tpl, sid)
        _official_upgrade = False
        if _h_old is not None and _h_new is not None and _h_old != _h_new:
            _snap_e = _snap.get(sid)
            _base = _snap_e.get("sha") if isinstance(_snap_e, dict) else None
            if _base:
                if _base == _h_old:
                    _official_upgrade = True
            elif _v_old and _v_new and _v_old != _v_new:
                _official_upgrade = True
                print("     ├ [无基线·版本行判定] %s：本机 %s ≠ 包 %s（老装机无指纹基线）→ 按官方旧版升级（旧版写前备份）"
                      % (name, _v_old, _v_new))
        # ── 缺陷①根治（2026-10-09）：铁律版·无标记段·已有铁律结构 ⇒ 追加前必过号位/等价预检 ──
        if sid == "rules.tielu" and os.path.isfile(dst):
            _cur0 = open(dst, encoding="utf-8").read()
            if bm.BEGIN_TMPL.format(sid=sid) not in _cur0:
                _pv, _plines = _tielu_precheck(_cur0, body)
                if _pv != "SAFE":
                    for _l in _plines:
                        print("     ├ [号位预检] %s" % _l)
                    _pmsg = ("上游条目与本机全等价——本机已有全部内容，⛔不重复注入（缺陷①预检）"
                             if _pv == "EQUIV" else
                             "存在号位冲突或上游新增——⛔未写入你的文件（本机=主源·包不代写·请人工裁决）")
                    done.append((name, "PRECHECK_SKIP", _pmsg + ("·" + _vtag if _vtag else "")))
                    continue
        # ── F5 根治（2026-10-17·10-14 D3 复发）：用户盘若是 5d-8 裸拷（占位符未本地化），
        #    旧逻辑拿「填充后的模板 tpl」比「裸拷的用户文件」⇒ **字节完全相同也报
        #    "已被用户修改"**（沙箱实测：铁律版 md5 双侧一致仍判 CONFLICT）。
        #    纯占位符差异 = 良性本地化修复：就地填充，⛔不判冲突，⛔不当用户改动。
        if os.path.isfile(dst) and not dry:
            _cur = open(dst, encoding="utf-8").read()
            if _cur != tpl and _fill_text(_cur, mc) == tpl:
                with _write_text(dst) as _wf:
                    _wf.write(tpl)
                done.append((name, "LOCALIZED",
                             "裸拷占位符未本地化·已就地填充（良性修复·非用户改动·不判冲突）"))
                if not dry:
                    _h_loc = _rule_sec_sha(bm, tpl, sid)
                    if _h_loc:
                        _snap[sid] = {"sha": _h_loc, "version": _v_new or ""}
                        _snap_dirty = True
                continue
        try:
            ok, st, msg = bm.upsert_file_body(
                dst, sid, body,
                template_full=tpl,
                inject_exempt_re=(_SUMMARY_FILL_RX if name == "用户基本规则-摘要版.md" else None),
                do_backup=not dry,
                backup_dir=backup_dir,
                dry=dry,
                official_upgrade=_official_upgrade,
            )
        except bm.MergeError as e:
            done.append((name, "MERGE_ERROR", str(e)))
            continue
        if not ok:                      # CONFLICT
            done.append((name, st, (msg + "·" + _vtag) if _vtag else msg))
            continue
        done.append((name, st, (msg + "·" + _vtag) if _vtag else msg))
        if not dry:
            try:
                _now_txt = open(dst, encoding="utf-8").read()
                _h_now = _rule_sec_sha(bm, _now_txt, sid)
                if _h_now:
                    _snap[sid] = {"sha": _h_now, "version": _rule_version(_now_txt) or ""}
                    _snap_dirty = True
            except Exception:
                pass
    if _snap_dirty and not dry:
        try:
            os.makedirs(os.path.dirname(_snap_path), exist_ok=True)
            with _write_text(_snap_path) as _sf:
                json.dump(_snap, _sf, ensure_ascii=False, indent=1)
        except Exception as _e:
            print("     └ ⚠️ 规则层基线快照写入失败（不阻断安装·下次升级退化为无基线判定）：%s" % _e)
    # ── 缺陷③根治（2026-10-09）：详解存档旧名/权威名双名并存显形（改名迁移不静默）──
    _old_nm = os.path.join(dst_dir, "用户基本规则-详解存档.md")
    _new_nm = os.path.join(dst_dir, "用户基本规则-详解存档版.md")
    if os.path.isfile(_old_nm) and os.path.isfile(_new_nm):
        print("   ⚠️ [双名并存] 记忆规则/ 下「用户基本规则-详解存档.md」(旧名)与「用户基本规则-详解存档版.md」(权威名)同时存在："
              "守卫/注入以权威名为准；旧名若含权威名没有的增量，请先并入权威名，再把旧名移入 记忆琥珀/ 归档（⛔不静默处置）")
    return done


def _hook_signature_reconcile(verbose=True):
    """#13 函数签名对账（v2.2.38·docs_patch 阶段·WB端反馈#13 根治）。

    病根（端侧实证）：安装器投递的 hook_protocol.py 落后于包内同源件 2.4KB——缺 is_hook_alert
    函数，注入器 v1.52 首跑 AttributeError 全轮降级（幸有 fail-loud·否则静默）。旧判据只看
    文件大小/存在性，抓不到「同源件函数签名落后」。本对账用 AST 抽函数名集合：
      期望集 = 包内同源件（references/hooks/hook_protocol.py·投影真源）
      实测集 = 已落 <HOOKS_ROOT>/hook_protocol.py
      缺任一函数 ⇒ ❌ + 打印（路径/实际 sha8/缺函数名/期望来源）——安装件不匹配任何已知
      包版本时，唯一诊断=删件重装（写侧保护放行·官方新版直达）。
    返回 (ok, 摘要行)——ok=False 时摘要行进部署后自检 bad（⛔静默）。"""
    import ast as _ast
    src_p = os.path.join(PKG, "references", "hooks", "hook_protocol.py")
    dst_p = os.path.join(HOOKS_ROOT, "hook_protocol.py")

    def _defs(p):
        try:
            t = _ast.parse(open(p, encoding="utf-8", errors="replace").read())
        except Exception as e:
            return None, "%s: %s" % (type(e).__name__, str(e)[:60])
        return {n.name for n in _ast.walk(t)
                if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef))}, ""

    expect, err1 = _defs(src_p)
    if expect is None:
        if verbose:
            print("⚠️ hook_protocol 签名对账：包内同源件不可解析（%s）——本轮未判·⛔不当作已通过" % err1)
        return True, ""
    got, err2 = _defs(dst_p) if os.path.isfile(dst_p) else (set(), "")
    if got is None:
        if verbose:
            print("❌ hook_protocol 签名对账：已落件非合法 Python（%s sha8=%s）——%s" % (dst_p, _sha8(dst_p), err2))
        return False, "hook_protocol.py（已落件解析失败）"
    missing = sorted(expect - got)
    if not missing:
        if verbose:
            print("✅ hook_protocol 签名对账：已落件 %d 函数 ⊇ 包内同源件期望集（同源 sha8=%s）" % (len(got), _sha8(src_p)))
        return True, ""
    # v2.2.38 remediation P2-10：已知版本归因三分支（装时基线 hook_fingerprints.json）
    #   旧版（本机未改·基线 installed==盘上且基线 pkg==包侧·基线 pkg_sha8 ≠ 包侧当前）→「修复版发布前旧件·删件重装」
    #   本机已改（盘上 ≠ 基线 installed）→「本机自改缺函数·⛔勿删件（丢改动）——diff 合并或 .pkg-new sidecar」
    #   未知（无基线）→「无装时基线·按旧件处理建议核对」
    _fp = _hook_fingerprints_path()
    _rec = None
    try:
        _base = json.load(open(_fp, encoding="utf-8")) if os.path.isfile(_fp) else {}
        for _k, _v in _base.items():
            if os.path.basename(_k) == "hook_protocol.py":
                _rec = _v
                break
    except Exception:
        pass
    _cur_sha = _sha8(dst_p)
    _base_i = (_rec or {}).get("installed_sha8", "-")
    _base_p = (_rec or {}).get("pkg_sha8", "-")
    _pkg_now = _sha8(src_p)
    if _rec and _cur_sha == _base_i and _base_p != _pkg_now:
        _branch = ("装时旧版（本机未改·基线件 sha8=%s ≠ 包侧当前 %s）——修复版发布前旧件；"
                   "修复=删除该件后重装（写侧保护放行·官方新版直达），⛔手改补函数" % (_base_i, _pkg_now))
    elif _rec and _cur_sha != _base_i:
        _branch = ("本机自改件（盘上 sha8=%s ≠ 装时基线 %s）——⛔勿直接删件（丢你的改动）；"
                   "diff 合并缺函数进本机件，或等 .pkg-new sidecar 对照" % (_cur_sha, _base_i))
    else:
        _branch = "无装时基线（%s）——按旧件处理：核对来源后删件重装或手工对齐" % ("基线无此件" if _rec else "基线缺失")
    if verbose:
        print("❌ hook_protocol 签名对账：已落件缺 %d 函数 [%s]" % (len(missing), ", ".join(missing[:8])))
        print("   已落件：%s（sha8=%s·%sB）" % (dst_p, _cur_sha,
              os.path.getsize(dst_p) if os.path.isfile(dst_p) else 0))
        print("   期望来源：包内同源件（sha8=%s·%d 函数）｜归因：%s" % (_sha8(src_p), len(expect), _branch))
    return False, "hook_protocol.py（缺 %d 函数：%s）" % (len(missing), ", ".join(missing[:4]))


OVERLAY_REL = os.path.join("doenglingz", "overlay")  # 用户补丁位（v2.2.38 H·#7）：<配置根>/doenglingz/overlay/


def deploy_overlay(mc, hooks_root, dry=False):
    """用户 overlay/补丁位应用腿（v2.2.38 H·WB端反馈#7 根治·单一优先级）。

    设计裁定（愿景四方向自决·代价见证据文件 03）：
      - overlay 位 = `<配置根>/doenglingz/overlay/`——与 hooks_disabled.json（用户级停用清单）
        同根 = 端差异配置单一家园；在升级覆盖域之外 ⇒ **overlay 永不被升级覆盖**。
      - 两个挂载段（显式声明·不猜）：`overlay/MC/<相对落点>` → `<MC>/<相对落点>`；
        `overlay/hooks/<相对落点>` → 本端 hooks 落点/<相对落点>。
      - 应用 = 逐件 copy2 覆盖到落点（用户明确意图·⛔不走写侧保护判据），但覆盖前把盘上现态
        备份到 `<MC>/记忆琥珀/overlay替换前备份_<ts>/`（铁律-005·可回退）。
      - 挂载段外/无落点根的条目 → 显形忽略（⛔静默吞）。
      - 应用发生在全部 deploy 腿之后（包内件先落、overlay 后覆盖）·幂等（重装重应用）。
    返回 (applied, skipped) 计数。"""
    # v2.2.38 remediation P1-2：overlay 位解析改「cfg 根优先 → MC 回退」——
    #   文档/播报写的是 <配置根>/doenglingz/overlay/（WB 配置根=~/.workbuddy），旧实现默认
    #   只读 <MC>/doenglingz/overlay ⇒ 按文档放置的补丁在默认安装流静默 0 应用（评审 P1-2）。
    #   _CFG_ROOT_ABS=main() 按 --platform/--cfg-root 实算的端配置根；DOENGLINGZ_CONFIG_DIR
    #   env 与 MC 形态保留为兼容回退（已有 MC 形态用户不破坏）。
    cands = []
    if _CFG_ROOT_ABS:
        cands.append(os.path.join(_CFG_ROOT_ABS, OVERLAY_REL))
    _cfg = os.environ.get("DOENGLINGZ_CONFIG_DIR")
    if _cfg:
        cands.append(os.path.join(os.path.expanduser(_cfg), "doenglingz", "overlay"))
    cands.append(os.path.join(mc, OVERLAY_REL))
    ov_root = next((c for c in cands if os.path.isdir(c)), None)
    if not ov_root:
        return 0, 0
    import time as _t
    backup_root = os.path.join(mc, "记忆琥珀",
                               "overlay替换前备份_" + _t.strftime("%Y%m%d_%H%M%S"))
    mounts = {"MC": mc, "hooks": hooks_root}
    applied = skipped = 0
    shown = []
    for dirpath, _dn, files in os.walk(ov_root):
        for fn in files:
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, ov_root).replace("\\", "/")
            seg = rel.split("/", 1)[0]
            rest = rel.split("/", 1)[1] if "/" in rel else None
            if seg not in mounts or not rest:
                skipped += 1
                if len(shown) < 8:
                    shown.append(rel)
                continue
            dst = os.path.join(mounts[seg], *rest.split("/"))
            if not os.path.isfile(dst):
                skipped += 1          # overlay 只覆盖既有官方落点——新文件请走正规渠道（防误挂全量灌入）
                if len(shown) < 8:
                    shown.append(rel + "（落点不存在·忽略）")
                continue
            if not dry:
                bp = os.path.join(backup_root, rest)
                os.makedirs(os.path.dirname(bp), exist_ok=True)
                shutil.copy2(dst, bp)
                shutil.copy2(src, dst)
            applied += 1
            if len(shown) < 8:
                shown.append(rel)
    tag = "[dry-run] " if dry else ""
    print("%s🧩 用户 overlay 应用：%d 件替换 / %d 件跳过（位=<配置根>/doenglingz/overlay/·挂载段 MC|hooks）" % (tag, applied, skipped))
    if shown:
        print("   " + "; ".join(shown))
    if applied and not dry:
        print("   覆盖前现态备份：%s（铁律-005 可回退）" % backup_root)
        print("   移除 overlay 文件后重装 = 回包内官方件（overlay 只在安装时应用·平时不被触碰）")
    return applied, skipped


def deploy_hooks(dry=False):
    """②部署钩子副本：ROSTER 表驱动（主件 + 同目录依赖）。
    P12 根治（作者 2026-10-19 指令·愿景最优解）：覆盖腿写侧保护——
    盘上件 ≠ 装时基线（=本机被人工动过）⇒ ⛔静默覆写，跳过并显形呈报；
    包侧新修且盘上件仍是装时态 ⇒ 照常到达（升级通道不关闭）；
    无基线（首装/历史装机）⇒ 按旧行为落件并建档。裁决入口=--verify 三态呈报。"""
    deployed, missing, protected = [], [], []
    fp = _hook_fingerprints_path()
    base = {}
    if os.path.isfile(fp):
        try:
            with open(fp, encoding="utf-8") as f:
                base = _rekey_ledger(json.load(f))
        except Exception as e:
            try:
                shutil.copy2(fp, fp + ".bad")
            except OSError:
                pass
            print("⚠️ hook_fingerprints.json 存在但不可解析(%s)——本轮回退无基线行为（全量落件·改件无保护），坏基线已存证 %s.bad（F2）" % (e, fp))
            base = {}
    landed = []  # (rel, srcdir)：全量落地件（主件+依赖），供指纹基线建档
    landed_paths = []  # 2026-12-06 N-03 回归闸：本轮实际落盘路径（占位符残留检查用）
    # 2026-12-17 C14 净室升级实测（2.2.38→2.2.39）根治：ROSTER 两条 Stop 行（doenglingz_inject_prompt
    #   与 tsl_tree_hook）共用依赖件 tsl_verify.py ⇒ 同轮第二次落件时盘上件是**本轮刚写的填占位符新版**，
    #   与上轮基线 installed_sha8/pkg_sha8 必然不等，旧判据把它误读成「本机已改」→ 包侧更新被挡、
    #   造出与正位字节相同的假 sidecar、--verify 恒红＝升级路死结。同 bug 脚本中心域（deploy 脚本
    #   ctx["written"] 段）已修，本行为 hooks 域补齐同语义守卫。⛔不用整文件哈希豁免（会漏 loc 差异）。
    _landed_rels = set()
    _disabled_set = _disabled_hooks()
    disabled_skipped = []
    for ev, loc, srcdir, main, deps in ROSTER:
        dst_dir = HOOKS_ROOT if loc == "." else os.path.join(HOOKS_ROOT, loc)
        for fname in [main] + list(deps):
            src = os.path.join(PKG, srcdir, fname)
            if not _status(src):
                missing.append("%s/%s" % (srcdir, fname))
                continue
            rel = "%s/%s" % (loc, fname) if loc != "." else fname
            # 2026-12-06 Q-13（B4）：用户停用清单命中主件 ⇒ 跳过落件与注册（依赖照装·见 helper docstring）。
            if fname == main and (fname in _disabled_set or rel in _disabled_set):
                disabled_skipped.append(rel)
                continue
            dst = os.path.join(dst_dir, fname)
            rec = base.get(rel) if base else None
            if rec and os.path.isfile(dst) and not dry and rel not in _landed_rels:
                cur = _sha8(dst)
                if cur not in (rec.get("installed_sha8"), rec.get("pkg_sha8"), "-"):
                    # 2026-12-06 端机反馈 N-08 通道（批 B5）：保护分两态显形——
                    #   包侧件哈希 ≠ 装机时基线 ⇒ 作者已发新版（建议合并）；
                    #   相等 ⇒ 包侧未动，只是保护本机改动。⛔不静默只列名字。
                    _pkg_fixed = _pkg_side_fixed(rec, src)  # v2.2.38 H：三态判据单源（原内联同语义）
                    protected.append((rel, _pkg_fixed))
                    if _pkg_fixed and not dry:
                        # v2.2.38 H（#7 态②）：本机已改且包侧已修 ⇒ 落 .pkg-new sidecar（占位符已填形态）
                        # + 打印可执行合并/移除指引——⛔静默覆盖、⛔永久阻断官方修复。
                        _sc = _write_sidecar(src, dst, MC_PATH, dry)
                        if _sc:
                            print("   📎 sidecar 已落：%s（包侧新版·占位符已填）——diff 合并后删除本文件；"
                                  "或删除本机件并把 .pkg-new 改名回正位；或删除本机件重装（保护放行）" % _sc)
                    continue  # 本机已改：保护不覆写，且⛔进本轮基线重写清单（F1：否则盘上改后哈希污染参照系，二次重装失去保护+三态谎报"未变"）
            _copy(src, dst, dry)
            if not dry:
                _fill(os.path.join(dst_dir, fname), MC_PATH)
                landed_paths.append(dst)
            landed.append((rel, srcdir))
            _landed_rels.add(rel)
        deployed.append((ev, "%s/%s" % (loc, main) if loc != "." else main, srcdir, main))
    global _LANDED_INDEX
    _LANDED_INDEX = landed
    if protected:
        _pf = [r for r, fixed in protected if fixed]
        _po = [r for r, fixed in protected if not fixed]
        print("🛡️ 本机改动保护（P12 写侧根治）：%d 件未被包版覆盖" % len(protected))
        if _pf:
            print("   🔼 包侧已发新版（建议合并；或删除该件后重装即回包版）：")
            print("      " + ", ".join(_pf[:8]) + ("…" if len(_pf) > 8 else ""))
        if _po:
            print("   ↔ 包侧未变（仅保护本机改动）：%s" % (
                ", ".join(_po[:8]) + ("…" if len(_po) > 8 else "")))
        print("   差异明细见 --verify 三态呈报。")
    if disabled_skipped:
        print("⏸ 用户停用清单（<配置根>/doenglingz/hooks_disabled.json）跳过 %d 个钩子：%s"
              % (len(disabled_skipped), ", ".join(disabled_skipped[:8])))
    if not dry:
        assert_no_ph_residue(landed_paths, "hooks/")
    return deployed, missing


def _disabled_hooks():
    """用户级钩子停用清单（2026-12-06 端机反馈 Q-13·批 B4）。

    病根：register_hooks 按 basename 补齐缺失钩子 ⇒ 用户手工摘掉的钩子每次升级被装回。
    形态：`<配置根>/doenglingz/hooks_disabled.json` = {"disabled": ["文件名或 hooks/相对路径", ...]}
    fail-open：清单缺失/损坏 ⇒ 空集（⛔坏清单不得挡安装）。只允许停主件，依赖照装（否则 import 断）。
    """
    p = os.path.join(_CFG_ROOT_ABS, "doenglingz", "hooks_disabled.json")
    try:
        d = json.load(open(p, encoding="utf-8")).get("disabled") or []
        return {str(x).strip() for x in d if str(x).strip()}
    except (OSError, ValueError, AttributeError):
        return set()


def _pyexe_nt():
    """Windows 侧 python 实体（原逻辑不变，抽出供 _hook_command 与迁移比对共用）。"""
    cands = glob.glob(os.path.join(
        os.path.expanduser("~"), ".workbuddy", "binaries", "python",
        "versions", "*", "python.exe"))
    return cands[0].replace("\\", "/") if cands else "python"


def _interp_for(subpath):
    """按扩展名选解释器（A3 根治·2026-10-10 刚叔 V2.1.0 提请单）。

    病根：原 `_hook_command` 无条件把钩子件交给 python——Windows 拼成
    `python.exe run_registry_guards.sh`、mac/Linux 拼成 `python3 同一件`，两者都是
    SyntaxError，Stop 守卫链入口装机即哑（ROSTER 40 条 .py/.sh·.sh 必死）。
    判据=凡注册命令一律按扩展名分派；未知扩展名回落 bash（⛔不回落 python——
    python 能跑的件由 .py 显式表达，回落 python 等于把"不知道"当"能跑"）。
    """
    ext = subpath.rsplit(".", 1)[-1].lower() if "." in subpath.rsplit("/", 1)[-1] else ""
    # Windows 优先走同名 .ps1 承载（2026-10-11 批次6 根治）：.sh 交给 bash 属"环境推断"，
    # 包内 step6 明文禁止该推断（Git Bash 的 $ 展开与原生 bash 不同）。故只要 HOOKS_ROOT
    # 下存在同名 .ps1，Windows 就用 powershell 跑它——把"能不能跑"从假设换成有承载。
    if os.name == "nt" and ext == "sh":
        twin = os.path.join(HOOKS_ROOT, subpath.rsplit("/", 1)[-1][:-3] + ".ps1")
        if os.path.isfile(twin):
            return ("powershell -NoProfile -ExecutionPolicy Bypass -File")
    if ext == "py":
        return '"%s"' % _pyexe_nt() if os.name == "nt" else "python3"
    if ext == "ps1":
        return ("powershell -NoProfile -ExecutionPolicy Bypass -File" if os.name == "nt"
                else "pwsh -NoProfile -ExecutionPolicy Bypass -File")
    return "bash"


def _cap_get(key, default=None):
    """当前端 capability 声明的统一读取入口（工单件① 数据化·2026-12-01）。

    main() 的 --platform 分支会预置 `_CAP`；但安装器也被夹具/verify/联动工具按模块函数直接调用，
    那时 `_CAP` 还是空——若判据只读全局，声明就变成"看谁调用才生效"。缺失时按 _PLATFORM_ID
    就地装载，保证同一份 capability 声明在任何入口下读到的结果一致（夹具 Q09a/Q09b 实测过）。
    """
    global _CAP
    if not _CAP:
        _p = os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml")
        if os.path.isfile(_p):
            try:
                _CAP = load_capability(_p) or {}
            except Exception:
                _CAP = {}
    _v = _CAP.get(key)
    return default if _v is None else _v


def _wire_expand(v):
    """声明值占位展开：{cfg_root}/{mc}/{pkg}/{platform}——⛔在 YAML 写死任何机器的绝对路径。"""
    return (str(v).replace("{cfg_root}", _CFG_ROOT_ABS)
            .replace("{mc}", globals().get("MC_PATH", ""))
            .replace("{pkg}", globals().get("PKG", ""))
            .replace("{platform}", _PLATFORM_ID))


def _apply_hook_wiring(cmd, wire):
    """把 capability 声明的 env/args 拼进注册命令串。

    `env_prefix: env` 保留历史字节形态（`env K=V cmd` vs 直接 `K=V cmd`），⛔为统一风格
    改动已装机用户的命令串——等价基线（hook_command_equiv.py）要求逐字节不变。
    """
    kv = ["%s=%s" % (k, _wire_expand(val)) for k, val in (wire.get("env") or {}).items()]
    head = (("env " if wire.get("env_prefix") else "") + " ".join(kv) + " ") if kv else ""
    tail = "".join(" " + _wire_expand(x) for x in (wire.get("args") or []))
    return head + cmd + tail


def _hook_command(subpath):
    """构造 settings.json 里要写的命令行（按平台 × 按脚本类型双维分派）。"""
    p = os.path.join(HOOKS_ROOT, subpath).replace("\\", "/")
    interp = _interp_for(subpath)
    if os.name == "nt":
        # N13 显形（2026-12-01·工单件① 续条）：端声明的 hook_command_wiring 目前只在 POSIX
        #   侧接线，Windows 分支沿用历史命令串（未经真机 CI 证据前⛔擅自扩面＝拿装机行为赌博）。
        #   静默丢失比延迟接线更坏，故当场点名报一次。
        _bn = os.path.basename(subpath)
        if (_cap_get("hook_command_wiring") or {}).get(_bn) and _bn not in _NT_WIRING_WARNED:
            _NT_WIRING_WARNED.add(_bn)
            print("⚠️ [端声明未接线] %s 的 hook_command_wiring 在 Windows 侧尚未消费（见 12-01 卡 N13）" % _bn)
        rp = os.path.join(_CFG_ROOT_ABS, "doenglingz", "runtime_paths.json").replace("\\", "/")
        ext = subpath.rsplit(".", 1)[-1].lower() if "." in subpath else ""
        if ext == "py":
            # 2026-12-24·WB Windows 装机失效根治（治一类）：runpy.run_path 不会把脚本
            #   目录加进 sys.path（装机端实测 ModuleNotFoundError 静默死），凡经此
            #   wrapper 的 py 钩子一律补 sys.path → 同目录件互见；组件侧自守为第二腿。
            code = ("import os,runpy,sys;os.environ['BULUOTUO_RUNTIME_PATHS']=sys.argv[1];"
                    "os.environ['MSYS_NO_PATHCONV']='1';_s=sys.argv[2];"
                    "sys.path.insert(0,os.path.dirname(_s));sys.argv=[_s];"
                    "runpy.run_path(_s,run_name='__main__')")
            return '%s -c "%s" "%s" "%s"' % (interp, code, rp, p)
        if ext == "sh":
            twin = os.path.join(HOOKS_ROOT, os.path.basename(subpath)[:-3] + ".ps1")
            if os.path.isfile(twin):
                p = twin.replace("\\", "/")
                ext = "ps1"
        if ext == "ps1":
            q = lambda s: "'" + s.replace("'", "''") + "'"
            return ('powershell -NoProfile -ExecutionPolicy Bypass -Command '
                    '"$env:BULUOTUO_RUNTIME_PATHS=%s;$env:MSYS_NO_PATHCONV=\'1\';& %s"'
                    % (q(rp), q(p)))
        return '%s "%s"' % (interp, p)
    cmd = "%s %s" % (interp, p)
    # 工单件① 根治（2026-12-01·Qoder Desktop）：端专属注册 env/args 改由 capability 声明驱动。
    #   原四处 `if _PLATFORM_ID == "qodercn" and basename == …`（ups 聚合器 / stop 聚合器 /
    #   TSL 两件 / 等级申报件）已数据化进 adapters/qodercn/capability.yaml，
    #   新端接入只写 YAML、⛔不再改安装器。等价证明＝开发工具/buluotuo-release-sync/
    #   hook_command_equiv.py 基线（13 端 × posix/nt × 1198 条命令串逐字节一致）。
    _wire = (_cap_get("hook_command_wiring") or {}).get(os.path.basename(subpath))
    if _wire:
        return _apply_hook_wiring(cmd, _wire)
    # v2.0.1 多端（2026-09-30 L3审计根治）：非WB端注册分身运行时钩子时注入配置根 env——
    # 缺省回 ~/.workbuddy=state/采样台账落点错位；DOENGLINGZ_CONFIG_DIR 由本命令显式给定。
    if _PLATFORM_ID not in ("", "workbuddy") and os.path.basename(subpath).startswith(("doenglingz_", "twin_")):
        cmd = "DOENGLINGZ_CONFIG_DIR=%s %s" % (_CFG_ROOT_ABS, cmd)
        # 2026-11-04 端归属根治（工单件①）：promote 件 line 105 `"src": os.environ.get("DOENGLINGZ_SRC") or "unknown"`
        #   ⇒ 只给 CONFIG_DIR 时，装机端事件腿写的台账行落 src=unknown，端维度审计无法聚合。
        #   installer 手里有 _PLATFORM_ID（--platform 显式给定·非猜测），故在此注入即合规。
        # ⛔ Trae 系双端例外且必须例外：Trae Work / TraeCode 的 dataFolderName 均为 `.trae-cn`，
        #   **物理共用同一个 hooks.json**（实证：TraeCode agent-hooks.log 有派发、Trae Work 全 0 字节）。
        #   注入字面端名＝把另一端的台账归属与 W1 署名双双串端＝2026-09-09 用户定红线的「签名串端」同型事故。
        #   该场景由 injector 的 `--src auto`（detect_end() 读 ICUBE_APP_ROOT/ICUBE_PRODUCT_BRAND_NAME 机械判端）承载；
        #   promote 件尚无 auto 支路 ⇒ Trae 系继续落 unknown（宁缺勿假），根治需把 auto 判据提到共享件，见工单件①续条。
        if _PLATFORM_ID not in ("traecn", "traework"):
            cmd = "DOENGLINGZ_SRC=%s %s" % (_PLATFORM_ID, cmd)
    # E2E⑤空载根治(2026-10-06·条文47装机面·逐件取证实锤)：hooks 副本 rp.py 无同邻声明json——
    #   声明唯一写点=<配置根>/doenglingz/runtime_paths.json 不复制不软链(单源)，注册时走 rp 解析链第1档 env 注入；
    #   跨平台⛔symlink 依赖·未用 env 的件零副作用。
    cmd = 'BULUOTUO_RUNTIME_PATHS="%s" %s' % (
        (os.path.join(_CFG_ROOT_ABS, "doenglingz", "runtime_paths.json")).replace("\\", "/"), cmd)
    return cmd


def write_guard_baseline(deployed, dry=False):
    """C4-D 派生写入腿：期望基线 hook_baseline.json 生成（capability guard_baseline_seed=="py" 才写）。
    期望集=deploy_hooks 全量推导（⛔非注册回声=非"装了什么"而是"该装什么"）；
    调用侧已保证包内缺失(missing)非空时不调=装机器缺陷不算到用户头上(GIGO闸)。"""
    try:
        cap_p = os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml")
        seed = (load_capability(cap_p) or {}).get("guard_baseline_seed", "") if os.path.isfile(cap_p) else ""
    except Exception:
        seed = ""
    if seed != "py":
        return False
    fp = os.path.join(os.path.dirname(SETTINGS), "hook_baseline.json")
    if dry:
        print("[dry-run] 期望基线将写 → %s" % fp)
        return False
    exp = {}
    for ev, sub, _sd, _m in deployed:
        exp.setdefault(ev, []).append(__import__("os").path.basename(sub))
    tmp = fp + ".tmp"
    try:
        # 同 write_hook_fingerprints：写前自建目录（幂等）＋写失败降级不崩（⛔基线缺失不阻断安装）
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with _write_text(tmp) as f:
            json.dump(exp, f, ensure_ascii=False, indent=2)
        os.replace(tmp, fp)
    except OSError as e:
        print("⚠️ 期望基线写入失败（%s）——期望面判据降级·⛔不阻断安装" % e)
        return False
    print("🧭 期望基线已写：%d 事件 %d 条 → %s" % (len(exp), sum(len(v) for v in exp.values()), fp))
    return True


def _write_stop_registry(deployed, dry=False):
    """声明了聚合 Stop 入口（`aggregated_hook_entries` 带 registry 的那条）的端：
    Stop provider 名册从部署清单派生，升级时合并既有 provider。

    工单件① 数据化（2026-12-01）：启用与聚合入口件名都读同一份 capability 声明
    （⛔另立 `stop_provider_registry` 键造第二本账，⛔写死端名/件名）。
    只写新用户可执行的通用路径，不复制作者机 registry；既有注册项若不在本轮部署集，
    按原样保留，避免升级静默抹掉作者/用户自定义 provider。
    """
    _stop_spec = next((s for s in (_cap_get("aggregated_hook_entries") or [])
                       if isinstance(s, dict) and s.get("registry")), None)
    _agg = str((_stop_spec or {}).get("aggregator") or "")
    if not _agg or not any(
            ev == "Stop" and main == _agg
            for ev, _sub, _sd, main in deployed):
        return False
    entries = []
    deployed_mains = set()
    for ev, sub, _sd, main in deployed:
        if ev != "Stop" or main == _agg:
            continue
        deployed_mains.add(main)
        entries.append({
            "name": main,
            "command": _hook_command(sub),
            "timeout": 60,
            "async": False,
        })
    fp = os.path.join(os.path.dirname(SETTINGS), "stop_hooks_registry.json")
    existing = []
    if os.path.isfile(fp):
        try:
            with open(fp, encoding="utf-8") as f:
                existing = json.load(f)
            if not isinstance(existing, list):
                existing = []
        except (OSError, ValueError):
            existing = []
    def _main_of(entry):
        name = str(entry.get("name", ""))
        if ".py" in name:
            return name[:name.index(".py") + 3]
        cmd = str(entry.get("command", "")).replace('"', " ").split()
        for token in cmd:
            if token.endswith(".py"):
                return os.path.basename(token)
        return name
    preserved = [e for e in existing if isinstance(e, dict) and _main_of(e) not in deployed_mains]
    entries = preserved + entries
    if dry:
        print("[dry-run] Stop provider 名册将写 → %s（%d 条·保留 %d 条既有）"
              % (fp, len(entries), len(preserved)))
        return True
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    tmp = fp + ".tmp"
    with _write_text(tmp) as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    os.replace(tmp, fp)
    print("🧭 Stop provider 名册已写：%d 条（保留既有 %d）→ %s"
          % (len(entries), len(preserved), fp))
    return True


def register_hooks(deployed, dry=False):
    """③注册 settings.json（幂等：已挂的按 basename 跳过）。"""
    data = {}
    if os.path.isfile(SETTINGS):
        try:
            with open(SETTINGS, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            print("!! settings.json 解析失败（未改动）：%s" % e)
            return -1, -1, -1  # P08：注册面不可用哨兵（三元组契约保持·F9）——调用侧据 [0]==-1 判非零
    hooks = data.setdefault("hooks", {})

    # 2026-10-20 反馈#1：改名 fork 的重复注册去重（同一注入钩子被官方+用户重放注册两次）。
    # 判据=**同内容副本**（用户改名只改文件名，内容不变）：候选命令脚本存在且 sha 与官方件一致
    # ⇒ 视为同一钩子，⛔不再追加第二条。⛔ 不用后缀族判定——kb_inject/doenglingz_inject 同后缀
    # 但不同职能，按族合并会漏注册（E2E 实锤：两件被判同族漏挂）。
    def _sha(p):
        try:
            import hashlib
            with open(p, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        except Exception:
            return None

    def _script_base(cmd):
        """从命令体取实际执行的脚本名（兼容 PowerShell 单引号与 POSIX 裸 token）。"""
        cands = re.findall(r'["\']([^"\']+\.(?:py|sh|ps1))["\']', cmd or "")
        if cands:
            return os.path.basename(cands[-1].replace("\\", "/"))
        for tok in (cmd or "").split():
            t = tok.strip('"\'')
            if t.endswith((".py", ".sh", ".ps1")):
                return os.path.basename(t.replace("\\", "/"))
        return None

    def _same_hook_copy(lst, subpath):
        # 2026-12-23 反馈#4：subpath 传「命令实际脚本名」（Windows 同名 .ps1），
        # 否则 sha 对照的是 .sh 而命令里挂的是 .ps1，改名副本判据恒假。
        off = os.path.join(HOOKS_ROOT, subpath)
        off_sha = _sha(off)
        if not off_sha:
            return False
        for grp in lst:
            if not isinstance(grp, dict):
                continue
            for h in grp.get("hooks", []):
                cmd = (h.get("command") or "") if isinstance(h, dict) else ""
                cand = _script_base(cmd)
                if not cand:
                    continue
                candp = cand if os.path.isabs(cand) else os.path.join(HOOKS_ROOT, cand)
                if os.path.basename(candp) == os.path.basename(subpath):
                    continue
                if _sha(candp) == off_sha:
                    return True
        return False

    def find_hook(lst, basename, canonical=None):
        """返回首个命令体含目标脚本名的 hook dict（无则 None）——存在性判定与迁移共用。

        2026-12-23 反馈#4：`basename` 是 ROSTER 源名（Windows 为 .sh），
        `canonical` 是 _hook_command 实际执行的脚本名（Windows 同名 .ps1）。
        只按源名做子串幂等键时，Windows 每次升级都判「未挂」再追加一条（2→3 实证）。
        """
        keys = [basename] + ([canonical] if canonical and canonical != basename else [])
        for grp in lst:
            if not isinstance(grp, dict):
                continue
            for h in grp.get("hooks", []):
                if isinstance(h, dict) and any(k in h.get("command", "") for k in keys):
                    return h
        return None

    added = skipped = migrated = 0
    stop_pruned = False
    stale_pruned = 0
    if os.name == "nt":
        for ev, groups in list(hooks.items()):
            if not isinstance(groups, list):
                continue
            kept_groups = []
            for grp in groups:
                if not isinstance(grp, dict):
                    kept_groups.append(grp)
                    continue
                hs = grp.get("hooks")
                if not isinstance(hs, list):
                    kept_groups.append(grp)
                    continue
                kept_hooks = []
                for h in hs:
                    cmd = str((h or {}).get("command", "")) if isinstance(h, dict) else ""
                    norm = cmd.replace("\\", "/").lower()
                    stale = ("知识联邦引擎" in cmd and "python" in norm
                             and (".venv" in norm or "venv" in norm))
                    if stale:
                        stale_pruned += 1
                        print("🧹 清理旧版知识引擎 Hook：%s" % cmd[:180])
                    else:
                        kept_hooks.append(h)
                if kept_hooks:
                    kept_groups.append(dict(grp, hooks=kept_hooks))
            hooks[ev] = kept_groups
        if stale_pruned:
            print("🧹 旧版知识引擎残留 Hook 已清理：%d 条（原 settings 自动备份）" % stale_pruned)
    # 单一聚合入口（工单件① 数据化·2026-12-01）：原 `if _PLATFORM_ID == "qodercn"` 特判改为
    #   读 capability.aggregated_hook_entries；只清理包内已知 provider 的旧直挂，
    #   用户自造 Hook 必须保留；缺聚合器时保持原样并让 verify 报缺。
    _agg_specs = [s for s in (_cap_get("aggregated_hook_entries") or [])
                  if isinstance(s, dict)]
    _managed_scripts = set()
    if _agg_specs:
        _managed_scripts.update(os.path.basename(row[3]) for row in ROSTER)
        if os.path.isfile(os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml")):
            for _row in (_CAP.get("extra_hooks") or []):
                if isinstance(_row, (list, tuple)) and len(_row) >= 4:
                    _managed_scripts.add(os.path.basename(str(_row[3])))
            for _item in ((_CAP.get("hooks_surface") or {}).get("delivered") or []):
                if isinstance(_item, dict) and _item.get("script"):
                    _managed_scripts.add(os.path.basename(str(_item["script"])))
        # 聚合入口自身不算 provider（原硬编码 {"ups_aggregator.py","stop_hook_aggregator.py"}）
        _managed_scripts.difference_update(
            str(s.get("aggregator") or "") for s in _agg_specs)

        def _prune_aggregated_groups(groups, aggregator):
            kept, agg_seen = [], False
            for grp in groups or []:
                if not isinstance(grp, dict):
                    kept.append(grp)
                    continue
                hs = []
                for h in grp.get("hooks") or []:
                    if not isinstance(h, dict):
                        hs.append(h)
                        continue
                    cmd = str(h.get("command") or "")
                    if aggregator in cmd:
                        if not agg_seen:
                            hs.append(h); agg_seen = True
                    elif not any(name in cmd for name in _managed_scripts):
                        hs.append(h)
                if hs:
                    kept.append(dict(grp, hooks=hs))
            return kept

        # 事件×聚合件 从声明取：registry 字段非空 = 该事件走 provider 名册（Stop 形态），
        #   否则只收拢聚合入口（UPS 形态）。控制流与原 qodercn 特判逐支对应，⛔不改顺序。
        _ups_ag = next((str(s.get("aggregator") or "") for s in _agg_specs
                        if s.get("event") == "UserPromptSubmit" and not s.get("registry")), "")
        _stop_ag = next((str(s.get("aggregator") or "") for s in _agg_specs if s.get("registry")), "")
        if _ups_ag and any(ev == "UserPromptSubmit" and main == _ups_ag
                           for ev, _sub, _sd, main in deployed):
            hooks["UserPromptSubmit"] = _prune_aggregated_groups(
                hooks.get("UserPromptSubmit"), _ups_ag)
            deployed = [row for row in deployed
                        if row[0] != "UserPromptSubmit" or row[3] == _ups_ag]
        if _stop_ag and any(ev == "Stop" and main == _stop_ag
                           for ev, _sub, _sd, main in deployed):
            _write_stop_registry(deployed, dry)
            _stop_before = sum(len(g.get("hooks") or []) for g in (hooks.get("Stop") or [])
                               if isinstance(g, dict))
            hooks["Stop"] = _prune_aggregated_groups(hooks.get("Stop"), _stop_ag)
            _stop_after = sum(len(g.get("hooks") or []) for g in (hooks.get("Stop") or [])
                              if isinstance(g, dict))
            stop_pruned = _stop_before != _stop_after
            deployed = [row for row in deployed
                        if row[0] != "Stop" or row[3] == _stop_ag]
    for ev, sub, _sd, _m in deployed:
        arr = hooks.setdefault(ev, [])
        base = os.path.basename(sub)
        want = _hook_command(sub)
        canon = _script_base(want) or base
        exist = find_hook(arr, base, canon)
        if exist is None and _same_hook_copy(arr, canon):
            # 同族已挂（用户改名副本）：⛔不再追加第二条，保留用户原参数
            skipped += 1
            continue
        if exist is not None:
            # 旧命令定向迁移（A3 根治二腿）：幂等键原为 basename，命令体一旦写错
            # （如 .sh 交给 python）就永久锁死——重装只"跳过"不"纠正"。现比对命令体，
            # 不一致即就地改写。⛔不动命令体不含该 basename 的用户自造条目。
            want_timeout = 90 if _m == "stop_hook_aggregator.py" else None
            timeout_ok = want_timeout is None or exist.get("timeout") == want_timeout
            if exist.get("command") == want and timeout_ok:
                skipped += 1
                continue
            if not dry:
                exist["command"] = want
                if want_timeout is not None:
                    exist["timeout"] = want_timeout
            migrated += 1
            continue
        if not dry:
            hook_rec = {"type": "command", "command": want}
            if _m == "stop_hook_aggregator.py":
                hook_rec.update({"name": "stop_hook_aggregator", "timeout": 90})
            arr.append({"hooks": [hook_rec]})
        added += 1

    # 2026-12-23 反馈#4：历史重复条目收敛（N→1）。按命令实际脚本名判重，
    # 只清本轮部署集托管的钩子；用户自造 hook 零触碰。
    managed = {_script_base(_hook_command(sub)) for ev, sub, _sd, _m in deployed}
    managed.discard(None)
    dedup = 0
    for ev, groups in hooks.items():
        if not isinstance(groups, list):
            continue
        seen = set()
        kept_groups = []
        for grp in groups:
            if not isinstance(grp, dict):
                kept_groups.append(grp)
                continue
            hs = []
            for h in grp.get("hooks") or []:
                c = str(h.get("command") or "") if isinstance(h, dict) else ""
                key = _script_base(c)
                if key and key in managed:
                    if key in seen:
                        dedup += 1
                        print("🧹 清理重复托管 Hook：%s" % c[:180])
                        continue
                    seen.add(key)
                hs.append(h)
            if hs:
                kept_groups.append(dict(grp, hooks=hs))
        hooks[ev] = kept_groups

    if not dry and (added or migrated or stop_pruned or stale_pruned or dedup):
        if os.path.isfile(SETTINGS):
            shutil.copy2(SETTINGS, SETTINGS + ".bak-installscripts")
        with _write_text(SETTINGS) as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    if migrated:
        print("🔁 旧命令定向迁移：%d 条解释器/参数形态按类型纠正（升级不再锁死历史错写）" % migrated)
    if dedup:
        print("🧹 重复托管 Hook 收敛：%d 条（同脚本名仅留首条）" % dedup)
    return added, migrated, skipped


def _smoke_registered_hooks(deployed, dry=False):
    """④装后冒烟（2026-12-24·WB Windows 死件根治配套·反馈件 20261224）：
    「文件落盘+已注册」两层自检探不到 import 级死件——title 钩子在 Windows wrapper
    下 ModuleNotFoundError 即死且零日志，②③全绿。冒烟=用装机器自己生成的注册命令
    真跑一遍（stdin 喂 {} 探针·15s 短超时），stderr 含 Traceback 当场红。
    语义：rc=0=过；rc≠0 且 stderr 含 Traceback=死件；rc≠0 无 Traceback=非零退出
    （多数钩子对空输入正常 no-op 走此路·不算死件只计数）。
    作用域：只冒烟 .py 件（本次死件类）；只挂标准注册分支——setup 模式注册面归端
    setup，本函数生成的命令≠端实际注册命令，测了是假证据。"""
    subs = []
    for _ev, sub, _sd, _m in deployed:
        if sub.endswith(".py") and sub not in subs:
            subs.append(sub)
    if dry:
        print("[dry-run] ④装后冒烟将真跑 %d 件 .py 钩子（探针 stdin={}·15s 超时）" % len(subs))
        return 0
    import subprocess as _sp
    ok = dead = nonzero = 0
    for sub in subs:
        cmd = _hook_command(sub)
        try:
            p = _sp.run(cmd, shell=True, input="{}\n", capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=15)
            err = (p.stderr or "").strip()
            if p.returncode == 0:
                ok += 1
            elif "Traceback" in err:
                tail = err.splitlines()[-1].strip() if err else ("rc=%d" % p.returncode)
                print("   ❌ 冒烟死件：%s → %s" % (os.path.basename(sub), tail[:160]))
                dead += 1
            else:
                nonzero += 1
        except _sp.TimeoutExpired:
            print("   ❌ 冒烟死件：%s → 15s 超时（疑似悬挂·人工核查）" % os.path.basename(sub))
            dead += 1
        except OSError as e:
            print("   ⚠️ 冒烟无法启动：%s（%s）——按非零退出计" % (os.path.basename(sub), e))
            nonzero += 1
    print("🧭 ④装后冒烟：%d 件 .py → OK %d · 死件 %d · 非零退出 %d"
          % (len(subs), ok, dead, nonzero))
    return dead


def _landing_bases(mc_):
    """落盘核共享基座清单（2026-10-06 G3·单一真源）：装机态=hooks 副本；作者机=档案树直连
    （5c/8 公共部署→脚本中心 + 各端 setup 指向真源）。文件必须真实存在于任一位——判据变宽不变松。"""
    return [HOOKS_ROOT,
            os.path.join(mc_ or "", "脚本中心"),
            # 2026-10-25 Trae CN 入包：脚本面归拢子目录后，端交付件按职能分居
            # 路由/守卫/分身/内容创作——不列＝真件在盘却判"未落盘"假红。
            os.path.join(mc_ or "", "脚本中心", "路由"),
            os.path.join(mc_ or "", "脚本中心", "守卫"),
            os.path.join(mc_ or "", "脚本中心", "分身"),
            os.path.join(mc_ or "", "脚本中心", "内容创作"),
            # 2026-10-25：Trae CN delivered 实核新增两处（feedback_detect/route_inject_prompt 真身所在）
            os.path.join(mc_ or "", "脚本中心", "记忆蒸馏"),
            os.path.join(mc_ or "", "脚本中心", "Skill路由引擎", "scripts"),
            os.path.join(mc_ or "", "开发工具"),
            os.path.join(mc_ or "", "开发工具", "知识联邦引擎", "scripts"),
            os.path.join(mc_ or "", "开发工具", "changelog-guard"),
            os.path.join(mc_ or "", "开发工具", "Skill路由引擎", "scripts"),
            os.path.join(mc_ or "", "数字分身", "devtools"),
            os.path.join(mc_ or "", "数字分身", "数字分身脚本"),
            os.path.join(mc_ or "", "数字分身", "scripts"),
            os.path.join(mc_ or "", "数字分身", "guards")]


_VERIFY_CONTENT_STATE = {}


def _verify_deployed_forms(mc=None, hooks_root=None, settings_path=None):


    """核对已装态：ROSTER 里每个钩子①文件是否落盘 ②settings.json 是否已注册；
    若给了记忆中心路径，再核 ③规则层运行时数据（铁律硬墙的数据源）是否就位。

    🔴 2026-10-09 作用域根治（闸6 第一遍 rc=1 的跨端真因）：
       原签名只收 `mc`，钩子落点读**全局** `HOOKS_ROOT`（L58 写死 `~/.workbuddy/hooks`）。
       `main()` 对 `HOOKS_ROOT` 的重新赋值**当时是函数局部变量**（Python 无 global 声明）
       ⇒ 非 WB 端（Hermes/Qoder CN/ZCode…）传 `--cfg-root` 时，本函数仍去查 **WB 的 hooks 目录**
       ⇒ 钩子明明装到了端自己的配置根，却报「未落盘/未注册」⇒ 假红 ⇒ 闸6 判「第一遍 rc=1」。
       修法＝把端实际的 hooks_root / settings_path **显式传参**（⛔不靠全局·作用域不跨函数传递）。
       调用方不传时回落全局（WB 旧行为不变·向后兼容）。
       ⚠️ 2026-10-25 订正（**本段「当时」二字不可删·那是历史读数**）：`main()` 现已在
       **L3084 声明 `global HOOKS_ROOT, SETTINGS, _PLATFORM_ID, _CFG_ROOT_ABS`**
       ⇒ 该重新赋值**已是模块级生效**（实测：minimaxcode 沙箱 dry-run「② 钩子部署 56 件 →
       `<cfg>/hooks/`」·⛔不是 `~/.workbuddy/hooks`）⇒ 「函数局部」现状已不成立，
       但**显式传参那条修法仍保留**（双保险·本函数不依赖全局）。
    """

    # ── B-min·包版本驱动 diff 自查（v3·2026-10-13·import版·提示层⛔不阻断）──
    # 治「新件入包→老端查不出缺」·基线：.install/versions.json vs component-versions.json
    # v3改用import调用(version_diff.run_diff)·不依赖subprocess(v2根因=安装器没import它)
    # ⛔不改 verify 的 rc 判定(diff落后≠装失败)·mc为空跳过·异常静默不阻断
    try:
        if mc:
            _vd_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "references", "scripts")
            if _vd_dir not in sys.path:
                sys.path.insert(0, _vd_dir)
            import version_diff as _vd
            _rep = _vd.run_diff(mc)
            if _rep and _rep.strip():
                print(_rep.rstrip())
    except Exception as _e:
        print("ℹ️ 版本 diff 自查跳过（提示层·不阻断）：%s" % _e)

    if mc and not route_guard_config_ok(mc):
        print("!! 护栏规则真源缺失或 rules 为空：%s/脚本中心/route_guard_config.json" % mc)
        return 1
    if mc and not shadow_frontmatter_ok(mc):
        print("!! SHADOW frontmatter 七键缺失或未闭合：%s/潜意识层/SHADOW.md" % mc)
        return 1

    _hr = hooks_root if hooks_root else HOOKS_ROOT
    _st = settings_path if settings_path else SETTINGS
    _VERIFY_CONTENT_STATE["hooks"] = report_hook_three_state() or {}
    try:
        _VERIFY_CONTENT_STATE["sc"] = report_script_center_three_state(mc) or {}  # v2.2.38 D3：传 verify_deployed 的 mc 参数（⛔读全局 MC_PATH——--verify 分支在 main 赋值前调用会 NameError）
    except Exception as _e:
        print("⚠️ 脚本中心三态呈报异常（不阻断核验）：%s" % _e)
    try:
        _sig_ok, _sig_line = _hook_signature_reconcile()  # v2.2.38 remediation P2-10：签名对账+归因进 --verify（只读·无副作用）
        if not _sig_ok:
            print("⚠️ hook_protocol 签名对账（--verify 只读呈报·不拦 rc）：%s" % _sig_line)
    except Exception as _e:
        print("⚠️ hook_protocol 签名对账异常（不阻断核验）：%s" % _e)
    # 与部署共用同一份 ROSTER/RULE_DATA —— 核查口径不可能与安装口径脱节。
    # 返回 0=全过；1=有缺失（明细打印到 stdout）。

    # ── 端SSOT 声明完整性自检（2026-10-06 新增·防同类复发机械拦）────────────────
    #   病根实证（本日两连击）：①autoclaw capability 缺 hooks_registration_face
    #     ⇒ 插件制端被判成 settings 面 ⇒ 去核不存在的 cli/config.json ⇒ 38 件全假红；
    #     ②qodercn/hermes 的 delivered 用行内 dict 写，而无 PyYAML 环境的 _mini_yaml
    #     认不出来 ⇒ 全降级 str ⇒ L962 抛 AttributeError ⇒ **整条 verify 崩**。
    #   两者同族：**端声明面缺失 ⇒ 判据面与落点面不相交 ⇒ 静默失败或全假红**。
    #   本自检把「声明缺失」在核验**开始前**显形，⛔不再让缺声明的端一路跑到崩溃/假红。
    try:
        _cp = os.path.join(PKG, "adapters", _PLATFORM_ID or "workbuddy", "capability.yaml")
        _cd = load_capability(_cp) or {}
        _capz = _cd.get("capabilities") or {}
        # 判据 v2（2026-10-06 自曝假阳后修）：**任一**注册面形态声明存在即放行——
        #   hooks_registration_face（install_scripts 分派用）/ hooks_mechanism（端声明
        #   「本端钩子走什么机制」）/ hooks_alternative（非标准机制顶替·为真）。
        #   v1 只认 hooks_registration_face ⇒ 把 zcode/traework（两者都有 hooks_mechanism
        #   + hooks_alternative + hooks_surface·声明完整）误判成缺声明 = **假红**。
        _declared = bool(_cd.get("hooks_registration_face")) \
            or bool(_capz.get("hooks_mechanism")) \
            or bool(_capz.get("hooks_alternative")) \
            or bool(_cd.get("hooks_surface"))
        if _capz and not _capz.get("hooks_event", True) and not _declared:
            print("🔴 [端SSOT声明自检] %s：capabilities.hooks_event=false（声明本端无标准 hook 面）"
                  " 但 hooks_registration_face / hooks_mechanism / hooks_alternative / hooks_surface "
                  "四者全缺 ⇒ 核验会落到错误的注册面形态（2026-10-06 autoclaw 实证：38 件全假红）。"
                  "请在该端 capability.yaml 补声明。" % _PLATFORM_ID)
    except Exception:
        pass
    # ── MC 缺省解析（2026-10-03 补·根治「无参 --verify 假红」）──────────────────
    #   病根：不带 MC 参数跑 `--verify` 时，下方 zcode 形态分支 base=sc=None
    #   ⇒ 落盘核恒 miss ⇒ 误报「脚本中心未落盘 7 件」**假红**（实盘 7 件齐备）。
    #   修法：缺省回落到标准记忆共享中心 ~/个人AI档案（存在即用；不存在才退化为仅核注册面）。
    if not mc:
        _d = os.path.expanduser("~/个人AI档案")
        if os.path.isdir(_d):
            mc = _d
    miss_file, miss_reg, miss_rd = [], [], []
    # ── 端形态分支（2026-10-03·条文19 判据与变换一致）：zcode 类端（settings_json=false + hooks_alternative=true）
    #    的 ROSTER 变换＝[5c/8]（公共部署→脚本中心 + 端 setup 注册 config.json 指向脚本中心）——
    #    ⛔ 按 settings.json+HOOKS_ROOT 旧判据核＝双错位假红（注册面错 + 落盘位置错）。
    cap = {}
    if _PLATFORM_ID:
        _cap_path = os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml")
        if os.path.isfile(_cap_path):
            cap = load_capability(_cap_path) or {}
    _caps = cap.get("capabilities", {})
    # ── 插件承载型端分支（2026-10-03·LobsterAI 端实证·条文13/33 扩展）──────────
    #   宿主第三方插件承载 hooks（非 settings.json / cli/config.json / launchd）——
    #   注册面=宿主 openclaw.json 的 plugins.entries/allow。按 capability
    #   hooks_registration_face 显式分派；⛔按 zcode_form 核 cli/config.json ⇒
    #   端注册面恒空 ⇒ 本端交付面全判“未注册”假红（2026-10-03 实测 39 件假红）。
    plugin_form = (_PLATFORM_ID not in (None, "", "workbuddy")
                   and cap.get("hooks_registration_face") == "openclaw_plugins")
    if plugin_form:
        _cfg_root = _CFG_ROOT_ABS or os.path.expanduser(cap.get("config_root", ""))
        ojson = os.path.join(_cfg_root, "openclaw.json")
        reg_text = ""
        if os.path.isfile(ojson):
            try:
                reg_text = open(ojson, encoding="utf-8", errors="ignore").read()
            except Exception:
                reg_text = ""
        cap_text = open(os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml"),
                        encoding="utf-8").read()
        # ① 插件 id 注册核 —— 2026-12-01 N15 根治（原写法两处越界，实测让 autoclaw/lobsterai/zwork
        #    在全新机上**恒红**，红的是闸不是包）：
        #    a) 原 `^\\s*-\\s*item$` 全文正则会把 capability.yaml 里与插件无关的列表项一并当插件核
        #       ⇒ 改只抓 `plugin_ids:` 该块（作用域收窄，⛔不依赖 YAML 解析器是否支持列表）；
        #    b) 原要求**全部**声明 id 出现在宿主 openclaw.json，而该文件由宿主自己生成
        #       （adapters/*/setup.sh 明文「安装器不写」），且包内 `adapters/<端>/plugins/` 无源的
        #       插件本不是本包交付物 ⇒ 只核**包内确有 plugins/ 源**的 id（hermes 19 件全在包内＝照核）；
        #    c) 宿主文件不存在（全新机·宿主没启动过）⇒ 记「未覆盖」显式声明，
        #       ⛔既不计红也不静默判绿；报绿必带基数（核几件/跳过几件）。
        _blk = re.search(r"^plugin_ids:\s*\n((?:[ \t]*-[ \t]+\S+[ \t]*\n)+)", cap_text, re.M)
        plugin_ids = re.findall(r"-\s*([A-Za-z0-9_.\-]+)", _blk.group(1)) if _blk else []
        _plug_src = os.path.join(PKG, "adapters", _PLATFORM_ID, "plugins")
        shipped = [p for p in plugin_ids if os.path.isdir(os.path.join(_plug_src, p))]
        host_side = [p for p in plugin_ids if p not in shipped]
        if not _blk:
            print("ℹ️ 本端 capability 未声明 plugin_ids → 插件注册腿不适用（核 0 件）")
        elif not os.path.isfile(ojson):
            print("ℹ️ 宿主注册面 %s 尚不存在（全新机·宿主未启动过）→ 本腿记未覆盖，不计红也不判绿" % ojson)
            print("ℹ️ 未覆盖基数：应核 %d 件·其中包内交付 %d 件·宿主侧 %d 件（本腿未执行任何断言）"
                  % (len(plugin_ids), len(shipped), len(host_side)))
        else:
            for pid in shipped:
                if pid not in reg_text:
                    miss_reg.append("plugin:" + pid)
            print("ℹ️ 插件注册核验基数：包内交付 %d/%d 件参与核；宿主侧插件 %d 个非本包交付·不核"
                  % (len(shipped), len(plugin_ids), len(host_side)))
        # ② 交付脚本落盘核（src 分派·与 zcode 同构）
        entries = re.findall(
            r"script:\s*([A-Za-z0-9_.\-]+\.py)[^\n]*?src:\s*([A-Za-z0-9_/\-.])",
            cap_text)
        if not entries:
            entries = [(main_f, "references/scripts") for _ev, _loc, _sd, main_f, _deps in ROSTER]
        sc = os.path.join(mc, "脚本中心") if mc else None
        n_files = 0
        for fname, src_rel in entries:
            n_files += 1
            if "digital-twin" in src_rel:
                base = os.path.join(mc, "数字分身", "devtools") if mc else None
            else:
                base = sc
            if mc is not None and not (base and os.path.isfile(os.path.join(base, fname))):
                miss_file.append("%s (%s)" % (fname, src_rel))
        if mc:
            for name in RULE_DATA + RULE_FILES:
                if not os.path.isfile(os.path.join(mc, "记忆规则", name)):
                    miss_rd.append("记忆规则/%s" % name)
        print("钩子总表核查（%s 形态：注册面=%s（宿主插件表）· 落盘按 src 分派 · 核验清单=capability hooks_surface %d 件）"
              % (_PLATFORM_ID, ojson, n_files))
        if miss_reg:
            print("!! 端注册面（openclaw.json 插件表）缺 %d 项：%s" % (len(miss_reg), ", ".join(miss_reg)))
        if miss_file:
            print("!! 脚本中心未落盘 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
        if miss_rd:
            print("!! 规则数据缺失 %d 件：%s" % (len(miss_rd), ", ".join(miss_rd)))
        if miss_reg or miss_file or miss_rd:
            return 1
        print("✅ 本端交付面 %d/%d 脚本已落盘 + %d 个插件已注册（宿主 openclaw.json 插件表）%s"
              % (n_files, n_files, len(plugin_ids), " · 规则层就位" if mc else ""))
        return 0
    # ── MiniMax Code 形态（2026-10-25 入包·第 6 种注册面）─────────────────────────
    #   Plugin Hook 端——注册面 = <配置根>/plugins/bulutuo-guards/hooks/hooks.json
    #   （由插件 manifest .minimax-plugin/plugin.json 的 "hooks" 数组声明装载）。
    #   ⚠️ 为何独立分支：①zcode_form 判 settings_json=false + hooks_alternative=true ⇒ 本端不匹配
    #     （本端 hooks_alternative 未声明）；②plugin_form 判 openclaw_plugins ⇒ 本端不匹配；
    #     ③标准分支按 SETTINGS 读 settings.json ⇒ 本端恒读空 ⇒ 交付面全件假红。
    #   ⛔ 核验清单 = capability hooks_surface.delivered（端交付面 SSOT·条文33）——
    #     不用 len(ROSTER) 全集（会把「WB 域件」误判为本端欠账·与 zcode 同族教训）。
    # 核验形态从声明取（工单件① 数据化）：端名不再进判据
    minimaxcode_form = (_cap_get("hooks_verify_face") == "minimax_plugin")
    if minimaxcode_form:
        _cfg_root = _CFG_ROOT_ABS or os.path.expanduser(cap.get("config_root", "~/.minimax"))
        _mj_hooks = os.path.join(_cfg_root, "plugins", "bulutuo-guards", "hooks", "hooks.json")
        _mj_plugin_manifest = os.path.join(_cfg_root, "plugins", "bulutuo-guards",
                                           ".minimax-plugin", "plugin.json")
        reg_text = ""
        if os.path.isfile(_mj_hooks):
            try:
                reg_text = open(_mj_hooks, encoding="utf-8", errors="ignore").read()
            except Exception:
                reg_text = ""
        cap_text = open(os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml"),
                        encoding="utf-8").read()
        # ① 插件 manifest 注册核（宿主按 "hooks" 数组装载挂点·缺声明＝装了不派发）
        if not os.path.isfile(_mj_plugin_manifest):
            miss_reg.append("plugin-manifest:.minimax-plugin/plugin.json")
        else:
            try:
                _mj_man = json.load(open(_mj_plugin_manifest, encoding="utf-8"))
                _mj_hookarr = _mj_man.get("hooks") or []
                if "hooks/hooks.json" not in _mj_hookarr:
                    miss_reg.append("plugin-manifest:hooks[]未声明hooks/hooks.json")
            except Exception:
                miss_reg.append("plugin-manifest:不可解析")
        # ② 交付脚本落盘核 + 注册核（src 分派·与 zcode 同构）
        entries = re.findall(
            r"script:\s*([A-Za-z0-9_.\-]+\.py)[^\n]*?src:\s*([A-Za-z0-9_/\-.]+)", cap_text) if cap_text else []
        if not entries:
            entries = [(main_f, "references/scripts") for _ev, _loc, _sd, main_f, _deps in ROSTER]
        sc = os.path.join(mc, "脚本中心") if mc else None
        n_files = 0

        def _delivered_ok_mc(_mc, _base, _fname):
            """落盘核（⛔ 只回答「这端有没有这件」，不回答「该不该在某个目录」）。"""
            if _base and os.path.isfile(os.path.join(_base, _fname)):
                return True
            if _base and os.path.isdir(_base):
                for _dp, _dn, _fs in os.walk(_base):
                    if _fname in _fs:
                        return True
            if _mc:
                for _rel in (("自定义层", "待完成工作", "路由家族", "scripts"), ("脚本中心",)):
                    if os.path.isfile(os.path.join(_mc, *_rel, _fname)):
                        return True
            return False

        for fname, src_rel in entries:
            n_files += 1
            if "digital-twin" in src_rel:
                base = os.path.join(mc, "数字分身", "devtools") if mc else None
            elif src_rel.startswith("adapters/"):
                base = os.path.join(_CFG_ROOT_ABS or "", "hooks") if _CFG_ROOT_ABS else None
            else:
                base = sc
            if mc is not None and not _delivered_ok_mc(mc, base, fname):
                miss_file.append("%s (%s)" % (fname, src_rel))
            # 注册核：⛔ 按【被包脚本名】判（Stop 命令里有两个脚本——适配器 + 被包件）
            if fname not in reg_text:
                miss_reg.append(fname)
        if mc:
            for name in RULE_DATA + RULE_FILES:
                if not os.path.isfile(os.path.join(mc, "记忆规则", name)):
                    miss_rd.append("记忆规则/%s" % name)
        print("钩子总表核查（%s 形态：注册面=%s（插件 hooks.json）· 落盘按 src 分派 · 核验清单=capability hooks_surface %d 件）"
              % (_PLATFORM_ID, _mj_hooks, n_files))
        if mc is None:
            print("ℹ️ 未提供记忆共享中心路径且默认 ~/个人AI档案 不存在——仅核注册面，跳过落盘/规则核验（用法：--verify <MC>）")
        if miss_reg:
            print("!! 端注册面（插件 hooks.json）缺 %d 项：%s" % (len(miss_reg), ", ".join(miss_reg)))
        if miss_file:
            print("!! 脚本中心未落盘 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
        if miss_rd:
            print("!! 规则数据缺失 %d 件（铁律硬墙会静默零注入）：%s" % (len(miss_rd), ", ".join(miss_rd)))
        if miss_reg or miss_file or miss_rd:
            return 1
        print("✅ 本端交付面 %d/%d 钩子已落盘并注册（Plugin Hook 注册面）%s"
              % (n_files, n_files, " · 规则层就位" if mc else ""))
        return 0
    # ── Antigravity 形态（2026-11-27 入包·第 7 种注册面）─────────────────────────
    #   原生六事件 protojson 端——注册面 = <配置根>/config/hooks.json（4 组统一适配器入口）
    #   + <配置根>/config/skills.json（原生多路径直挂白名单）。
    #   核验清单 = capability hooks_surface.delivered（端交付面 SSOT·条文33）。
    antigravity_form = (_cap_get("hooks_verify_face") == "antigravity_config")
    if antigravity_form:
        _cfg_root = _CFG_ROOT_ABS or os.path.expanduser(cap.get("config_root", "~/.gemini"))
        _ag_hooks = os.path.join(_cfg_root, "config", "hooks.json")
        _ag_skills = os.path.join(_cfg_root, "config", "skills.json")
        reg_text = ""
        if os.path.isfile(_ag_hooks):
            try:
                reg_text = json.dumps(json.load(open(_ag_hooks, encoding="utf-8")), ensure_ascii=False)
            except Exception:
                reg_text = ""
        if mc:
            import subprocess as _ag_sp
            _ag_reg = os.path.join(PKG, "adapters", "antigravity", "hooks", "register_antigravity.py")
            _ag_adapter = os.path.join(_cfg_root, "config", "hooks", "antigravity_hook_adapter.py")
            try:
                _ag_chk = _ag_sp.run(
                    [sys.executable, _ag_reg, _cfg_root, mc, _ag_adapter, "check", sys.executable],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
                if _ag_chk.returncode != 0:
                    miss_reg.append("Antigravity 注册面读回失败: %s" % (_ag_chk.stdout + _ag_chk.stderr).strip()[-300:])
            except Exception as _ag_e:
                miss_reg.append("Antigravity 注册面检查器异常: %r" % _ag_e)
        else:
            for _flag in ("--session-start", "--pre-invocation", "--post-tool-use", "--stop"):
                if "antigravity_hook_adapter.py" not in reg_text or _flag not in reg_text:
                    miss_reg.append("hooks.json(%s)" % _flag)
            if not os.path.isfile(_ag_skills):
                miss_reg.append("skills.json(缺失)")
        cap_text = open(os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml"),
                        encoding="utf-8").read()
        entries = re.findall(
            r"script:\s*([A-Za-z0-9_.\-]+\.py)[^\n]*?src:\s*([A-Za-z0-9_/\-.]+)", cap_text)
        sc = os.path.join(mc, "脚本中心") if mc else None
        n_files = 0
        for fname, src_rel in entries:
            n_files += 1
            found_ok = False
            for _base in (
                os.path.join(_cfg_root, "config", "hooks"),
                os.path.join(_cfg_root, "hooks"),
                os.path.join(mc, "数字分身", "devtools") if mc else None,
                sc,
            ):
                if not _base or not os.path.isdir(_base):
                    continue
                if os.path.isfile(os.path.join(_base, fname)):
                    found_ok = True
                    break
                for _dp, _dn, _fs in os.walk(_base):
                    if fname in _fs:
                        found_ok = True
                        break
                if found_ok:
                    break
            if mc is not None and not found_ok:
                miss_file.append("%s (%s)" % (fname, src_rel))
        if mc:
            for name in RULE_DATA + RULE_FILES:
                if not os.path.isfile(os.path.join(mc, "记忆规则", name)):
                    miss_rd.append("记忆规则/%s" % name)
        print("钩子总表核查（%s 形态：注册面=%s · 核验清单=capability hooks_surface %d 件）"
              % (_PLATFORM_ID, _ag_hooks, n_files))
        if miss_reg:
            print("!! 端注册面（config/hooks.json 或 skills.json）缺 %d 项：%s" % (len(miss_reg), ", ".join(miss_reg)))
        if miss_file:
            print("!! 脚本未落盘 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
        if miss_rd:
            print("!! 规则数据缺失 %d 件：%s" % (len(miss_rd), ", ".join(miss_rd)))
        if miss_reg or miss_file or miss_rd:
            return 1
        print("✅ 本端交付面 %d/%d 钩子已落盘并注册（Antigravity config/hooks.json + skills.json）%s"
              % (n_files, n_files, " · 规则层就位" if mc else ""))
        return 0
    zcode_form = (_PLATFORM_ID not in (None, "", "workbuddy")
                  and _caps.get("settings_json") is False
                  and _caps.get("hooks_alternative") is True)
    if zcode_form:
        reg_text = ""
        # 2026-10-25 Trae Work 端退役：注册面走标准 <配置根>/cli/config.json（原 traework launchd/patrol 分支随之移除）
        cfg_root = _CFG_ROOT_ABS or os.path.expanduser(cap.get("config_root", "~/.zcode"))
        cfg_json = os.path.join(cfg_root, "cli", "config.json")
        if os.path.isfile(cfg_json):
            try:
                reg_text = json.dumps(json.load(open(cfg_json, encoding="utf-8")), ensure_ascii=False)
            except Exception:
                reg_text = ""
        cap_text = open(os.path.join(PKG, "adapters", _PLATFORM_ID, "capability.yaml"), encoding="utf-8").read() if _PLATFORM_ID else ""
        sc = os.path.join(mc, "脚本中心") if mc else None
        # 核验清单=capability hooks_surface.delivered（端交付面 SSOT·条文33）——
        # ⛔ 用 ROSTER 全集核 zcode＝把「WB 域件（作者端实盘亦未挂）」误判为 zcode 欠账
        entries = re.findall(
            r"script:\s*([A-Za-z0-9_.\-]+\.py)[^\n]*?src:\s*([A-Za-z0-9_/\-.]+)", cap_text) if cap_text else []
        if not entries:
            entries = [(main_f, "references/scripts") for _ev, _loc, _sd, main_f, _deps in ROSTER]
        n_files = 0

        def _delivered_ok(_mc, _base, _fname):
            """落盘核（2026-10-21·脚本面归拢子目录后根治假红）。
            判定顺序：①平铺原址 ②递归 脚本中心 任意子目录 ③实际交付面回落
            自定义层/待完成工作/路由家族/scripts（route_guard_audit 的真身所在）。
            ⛔ 只回答「这端有没有这件」，不回答「该不该在某个目录」——布局归拢属安装器域。"""
            if _base and os.path.isfile(os.path.join(_base, _fname)):
                return True
            if _base and os.path.isdir(_base):
                for _dp, _dn, _fs in os.walk(_base):
                    if _fname in _fs:
                        return True
            if _mc:
                for _rel in (("自定义层", "待完成工作", "路由家族", "scripts"), ("脚本中心",)):
                    if os.path.isfile(os.path.join(_mc, *_rel, _fname)):
                        return True
            return False

        for fname, src_rel in entries:
            n_files += 1
            # 落盘核按 src 分派（判据从变换规则推导·[5/8][5b/8][5c/8] 各归各位）
            if "digital-twin" in src_rel:
                base = os.path.join(mc, "数字分身", "devtools") if mc else None
            elif src_rel.startswith("adapters/"):
                base = os.path.join(_CFG_ROOT_ABS or "", "hooks") if _CFG_ROOT_ABS else None
            else:
                base = sc
            if mc is not None and not _delivered_ok(mc, base, fname):
                miss_file.append("%s (%s)" % (fname, src_rel))
            if fname not in reg_text:
                miss_reg.append(fname)
        if mc:
            for name in RULE_DATA + RULE_FILES:
                if not os.path.isfile(os.path.join(mc, "记忆规则", name)):
                    miss_rd.append("记忆规则/%s" % name)
        print("钩子总表核查（%s 形态：注册面=%s · 落盘按 src 分派 · 核验清单=capability hooks_surface %d 件）"
              % (_PLATFORM_ID, cfg_json, n_files))
        if mc is None:
            print("ℹ️ 未提供记忆共享中心路径且默认 ~/个人AI档案 不存在——仅核注册面，跳过落盘/规则核验（用法：--verify <MC>）")
        if miss_file:
            print("!! 脚本中心未落盘 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
        if miss_reg:
            print("!! 端注册面未注册 %d 件：%s" % (len(miss_reg), ", ".join(miss_reg)))
        if miss_rd:
            print("!! 规则数据缺失 %d 件（铁律硬墙会静默零注入）：%s" % (len(miss_rd), ", ".join(miss_rd)))
        if miss_file or miss_reg or miss_rd:
            return 1
        # 分母=实际核验清单（n_files），⛔ 不用 len(ROSTER)——traework 交付面 7 件 ≠ 全端 ROSTER 19 件，
        #   用 ROSTER 长度会把「只核了 7 件」说成「19/19 全过」＝数字不实（G3 派生一致性）。
        print("✅ 本端交付面 %d/%d 钩子已落盘并注册（全端 ROSTER %d 件）%s"
              % (n_files, n_files, len(ROSTER), " · 规则层就位" if mc else ""))
        return 0
    # ── 无 hook 端分支（2026-10-03·条文13/20·根治无hook端verify假红）：
    #    豆包办公等端（hooks_event=false + hooks_alternative≠true）既无 settings.json
    #    也无替代钩子机制——按标准分支核 HOOKS_ROOT/SETTINGS = 双错位假红。
    #    此类端的守卫靠"端专属Skill内嵌校验"实现（非独立hook进程），
    #    verify 只核公共资产（脚本中心/数字分身/规则数据），跳过钩子核查。
    no_hook_form = (_PLATFORM_ID not in (None, "", "workbuddy")
                    and _caps.get("hooks_event") is False
                    and _caps.get("hooks_alternative") is not True)
    if no_hook_form:
        print("公共资产核查（%s 形态：无 hook 机制·守卫靠端专属Skill内嵌校验·跳过钩子核查·只核公共资产）"
              % _PLATFORM_ID)
        # 只核公共资产：脚本中心 / 数字分身 / 规则数据
        if mc:
            sc = os.path.join(mc, "脚本中心")
            dt = os.path.join(mc, "数字分身")
            if not os.path.isdir(sc):
                miss_file.append("脚本中心/（目录缺失）")
            if not os.path.isdir(dt):
                miss_file.append("数字分身/（目录缺失）")
            for name in RULE_DATA + RULE_FILES:
                if not os.path.isfile(os.path.join(mc, "记忆规则", name)):
                    miss_rd.append("记忆规则/%s" % name)
        else:
            print("ℹ️ 未提供记忆共享中心路径——仅核端形态，跳过公共资产核验（用法：--verify <MC>）")
        if miss_file:
            print("!! 公共资产缺失 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
        if miss_rd:
            print("!! 规则数据缺失 %d 件（铁律硬墙会静默零注入）：%s" % (len(miss_rd), ", ".join(miss_rd)))
        if miss_file or miss_rd:
            return 1
        print("✅ 公共资产全部就位（脚本中心 + 数字分身 + 规则数据%s）·钩子本端不适用（由端专属Skill内嵌校验承载）"
              % (" · 规则层就位" if mc else ""))
        return 0
    data = {}
    if os.path.isfile(_st):
        try:
            with open(_st, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
    hooks = data.get("hooks", {}) if isinstance(data, dict) else {}

    # Stop 聚合面核验（工单件① 数据化·2026-12-01）：件名/超时/名册文件名全读声明，
    #   ⛔再写死 `_PLATFORM_ID == "qodercn"`；未声明该机制的端（含 workbuddy）行为不变。
    _stop_spec = next((s for s in (_cap_get("aggregated_hook_entries") or [])
                       if isinstance(s, dict) and s.get("registry")), None)
    if _stop_spec:
        _stop_ag = str(_stop_spec.get("aggregator") or "")
        _stop_to = int(_stop_spec.get("timeout") or 90)
        _stop_regfile = str(_stop_spec.get("registry") or "stop_hooks_registry.json")
        _stop_live = [h for grp in (hooks.get("Stop") or []) if isinstance(grp, dict)
                      for h in (grp.get("hooks") or []) if isinstance(h, dict)]
        _stop_aggs = [h for h in _stop_live if _stop_ag in str(h.get("command") or "")]
        if len(_stop_aggs) != 1:
            miss_reg.append("Stop 必须且只能注册一条 %s（用户自造 Hook 不计）" % _stop_ag)
        elif _stop_aggs[0].get("timeout") != _stop_to:
            miss_reg.append("%s timeout 必须为 %d" % (_stop_ag, _stop_to))
        _stop_registry = os.path.join(os.path.dirname(_st), _stop_regfile)
        try:
            with open(_stop_registry, encoding="utf-8") as f:
                _stop_items = json.load(f)
            if not isinstance(_stop_items, list) or not _stop_items:
                miss_reg.append("%s 必须为非空 provider 列表" % _stop_regfile)
        except (OSError, ValueError):
            miss_reg.append("%s 缺失或不可解析" % _stop_regfile)

    def registered(ev, base, carrier=None, extra=()):
        # 候选=主名/载体名 + ROSTER deps + .ps1 孪生名（issue#12：Windows 注册写 .ps1 而核验搜 .sh 原名恒红；
        # 不判 os.name，兼容 Git Bash 下 MSYS Python os.name=="posix" 的场景）。
        needles = []
        for _n in [carrier or base] + [os.path.basename(str(_x)) for _x in (extra or ())]:
            if _n and _n not in needles:
                needles.append(_n)
        if base.lower().endswith(".sh") and (base[:-3] + ".ps1") not in needles:
            needles.append(base[:-3] + ".ps1")
        for grp in hooks.get(ev, []) or []:
            if not isinstance(grp, dict):
                continue
            for h in grp.get("hooks", []):
                if isinstance(h, dict) and any(_n in h.get("command", "") for _n in needles):
                    return True
        return False

    # ── 非WB settings 端按 capability 交付面核（2026-10-06 G3首轮自证·"判据未随端形态演化=假红"同族）──
    #   qodercn 等端（hooks_surface 有声明·条文33端交付面SSOT）按 ROSTER 全集核＝把 WB 域件
    #   （workbuddy_* 三件等）判成本端欠账假红。装机态不受影响：hooks 全集落盘=capability 超集，
    #   子集判据照样过——判据变准不变松。WB(_PLATFORM_ID 空/workbuddy)域行为零改动。
    _cap_surf = (cap or {}).get("hooks_surface") or {}
    _deliv = _cap_surf.get("delivered") or []
    if _PLATFORM_ID not in (None, "", "workbuddy") and _deliv:
        _bases = _landing_bases(mc)
        # ── 交付面条目双形态（2026-10-10 hermes 假绿根治）──────────────────
        # 病根实证：本节只取 `script`/`event` 两个键，而 hermes 的 delivered 是
        #   `{plugin: 名字, events: [E1,E2]}` 形态 ⇒ _fn 恒空 ⇒ 16 条全部
        #   `continue` ⇒ miss_file/miss_reg 恒空 ⇒ 打印「16/16 已落盘并注册」
        #   **一件都没检过**。这正是「判据只认一种端形态 = 对别的端恒假绿」。
        # ⇒ 按声明真实形态分别取值 + 分别核验，⛔ 不放宽成不检（必须真检）：
        #     plugin 形态：① 端注册面 ~/.hermes/plugins/<名>/plugin.yaml 存在
        #                   ② 其 provides_hooks **含声明事件**（⛔不再只对插件名）
        #                   ③ 包内有源 adapters/<端>/plugins/<名>/
        #     script 形态：维持原判据（落盘 + registered）
        _plug_reg = os.path.join(_CFG_ROOT_ABS or os.path.expanduser(cap.get("config_root", "~/.hermes")), "plugins")
        for _e in _deliv:
            # 2026-10-06 防御：端SSOT 条目若为裸字符串（capability 用了非受控子集写法
            # 或 _mini_yaml 未能还原行内 dict），按「只有文件名、无事件」降级处理，
            # ⛔不再让 .get() 抛 AttributeError 把整条 verify 打断（v1.89 口径崩过一版）。
            if isinstance(_e, dict) and _e.get("plugin"):
                _pn = str(_e.get("plugin", "")).strip()
                _pevs = _e.get("events") or []
                if isinstance(_pevs, str):
                    # ⚠️ _mini_yaml 不解析行内 list ⇒ `events: [a, b]` 会成一个
                    #   带方括号的整串（实测"[pre_llm_call, post_llm_call]"）。
                    #   ⛔ 不剥方括号 ⇒ 拆出 "[pre_llm_call" 恒不等于真事件名
                    #   ⇒ 每个多事件插件必报假红（2026-10-10 实测 3 件 6 处）。
                    _pevs = _pevs.strip().lstrip("[").rstrip("]")
                    _pevs = [x.strip().strip("\"'") for x in _pevs.split(",") if x.strip()]
                elif isinstance(_pevs, (list, tuple)):
                    _pevs = [str(x).strip().strip("\"'").lstrip("[").rstrip("]")
                             for x in _pevs if str(x).strip()]
                if not _pn:
                    continue
                _pyaml = os.path.join(_plug_reg, _pn, "plugin.yaml")
                if not os.path.isfile(_pyaml):
                    miss_reg.append("%s（插件未安装：%s 不在）" % (_pn, _pyaml))
                    continue
                try:
                    _ptxt = open(_pyaml, encoding="utf-8").read()
                except OSError:
                    miss_reg.append("%s（plugin.yaml 不可读）" % _pn)
                    continue
                _tail = _ptxt.split("provides_hooks:")[1] if "provides_hooks:" in _ptxt else ""
                _declared_evs = re.findall(r"^\s*-\s*([a-z_]+)\s*$", _tail, re.M)
                for _ev in _pevs:
                    if _ev and _ev not in _declared_evs:
                        miss_reg.append("%s（声明事件 %s 不在其 provides_hooks %s 中）"
                                        % (_pn, _ev, _declared_evs or "[]"))
                if not os.path.isdir(os.path.join(PKG, "adapters", _PLATFORM_ID, "plugins", _pn)):
                    miss_file.append("%s（包内 adapters/%s/plugins/ 无源）" % (_pn, _PLATFORM_ID))
                continue
            if isinstance(_e, dict):
                _fn, _evn = _e.get("script", ""), _e.get("event", "")
            else:
                _fn, _evn = str(_e).strip(), ""
            if not _fn:
                continue
            if not any(b and os.path.isfile(os.path.join(b, _fn)) for b in _bases):
                miss_file.append(_fn)
            if _evn and not registered(_evn, _fn, _e.get("carrier") if isinstance(_e, dict) else None):
                miss_reg.append(_fn)
            if not _evn:
                # P08 假绿钩子根治（2026-10-19）：deliv 条目丢 event（_mini_yaml 降级/声明漂移）
                # 原 `if _evn and` 短路=注册面整件免检——恒真判据正是本卡警告的病。
                # 现 fail-loud：声明降级=判据失效，显式判红而不是放行。
                miss_reg.append("%s（deliv 条目无 event 声明·注册面不可核·⛔不静默放行）" % _fn)
        if mc:
            for _name in RULE_DATA + RULE_FILES:
                if not os.path.isfile(os.path.join(mc, "记忆规则", _name)):
                    miss_rd.append("记忆规则/%s" % _name)
        print("钩子总表核查（%s 形态：注册面=%s · 核验清单=capability hooks_surface %d 件·端SSOT口径）"
              % (_PLATFORM_ID, os.path.basename(_st), len(_deliv)))
        if miss_file:
            print("!! 未落盘 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
        if miss_reg:
            print("!! 未注册 %d 件：%s" % (len(miss_reg), ", ".join(miss_reg)))
        if miss_rd:
            print("!! 规则数据缺失 %d 件：%s" % (len(miss_rd), ", ".join(miss_rd)))
        if miss_file or miss_reg or miss_rd:
            return 1
        print("✅ 本端交付面 %d/%d 钩子已落盘并注册（全端 ROSTER %d 件·端SSOT口径）"
              % (len(_deliv), len(_deliv), len(ROSTER)))
        return 0

    n_files = 0
    for ev, loc, _sd, main_f, deps in ROSTER:
        dst_dir = _hr if loc == "." else os.path.join(_hr, loc)
        _bs = _landing_bases(mc)
        for fname in [main_f] + list(deps):
            n_files += 1
            if not any(b and os.path.isfile(os.path.join(b, fname)) for b in [dst_dir] + _bs):
                miss_file.append("%s/%s" % (loc, fname) if loc != "." else fname)
        if not registered(ev, main_f, extra=[os.path.basename(_d) for _d in (deps or []) if isinstance(_d, str)]):
            miss_reg.append(main_f)

    if mc:
        for name in RULE_DATA + RULE_FILES:
            if not os.path.isfile(os.path.join(mc, "记忆规则", name)):
                miss_rd.append("记忆规则/%s" % name)

    print("钩子总表核查（数据源=install_scripts.py ROSTER·%d 个钩子 / %d 个文件）" % (len(ROSTER), n_files))
    if miss_file:
        print("!! 未落盘 %d 件：%s" % (len(miss_file), ", ".join(sorted(set(miss_file)))))
    if miss_reg:
        print("!! 未注册 %d 件：%s" % (len(miss_reg), ", ".join(miss_reg)))
    if miss_rd:
        print("!! 规则数据缺失 %d 件（铁律硬墙会静默零注入）：%s" % (len(miss_rd), ", ".join(miss_rd)))
    if miss_file or miss_reg or miss_rd:
        return 1

    print("✅ %d/%d 钩子已落盘并注册%s"
          % (len(ROSTER), len(ROSTER), " · 规则层就位" if mc else ""))
    return 0


def _end_takes_skills():
    """本端是否承载 Skill 面落位（capability.skill_symlink 声明；缺省 True＝按承载算）。"""
    caps = _cap_get("capabilities") or {}
    v = caps.get("skill_symlink") if isinstance(caps, dict) else None
    return True if v is None else bool(v)


def _verify_skill_face(mc):
    """Skill 面核验（v2.2.44·2026-12-24·WB 2.2.43 升级实测反馈#1）：包内 references/skills/
    <name>/（含 SKILL.md 的目录=必装清单·动态枚举·⛔手抄名单）逐件核 <MC>/技能配置/<name>/
    是否在位。此前 --verify 只核钩子/规则层/脚本中心 ⇒ 技能面整面 0 件仍 rc=0 全绿。
    返回 (缺失件键列表, 技能数, 总件数)；缺失键形如 "yearring/scripts/extract_annual.py"。"""
    sk_root = os.path.join(PKG, "references", "skills")
    if not os.path.isdir(sk_root):
        return [], 0, 0
    miss, n_skill, n_file = [], 0, 0
    for name in sorted(os.listdir(sk_root)):
        sdir = os.path.join(sk_root, name)
        if not os.path.isfile(os.path.join(sdir, "SKILL.md")):
            continue
        n_skill += 1
        for cur, _dirs, files in os.walk(sdir):
            for fn in files:
                n_file += 1
                rel = os.path.relpath(os.path.join(cur, fn), sdir).replace(os.sep, "/")
                if not os.path.isfile(os.path.join(mc, "技能配置", name, rel)):
                    miss.append("%s/%s" % (name, rel))
    return miss, n_skill, n_file


def verify_deployed(mc=None, hooks_root=None, settings_path=None):
    """已装态核验入口（2026-12-16 端用户反馈根治）：存在性核验（forms）之外，
    加**内容对账红黄分级**——堵「35 个 sidecar 在场仍全绿」假象。
      红（rc=1）：hooks/脚本中心 双边已改 both（新版未进执行位）｜盘上残留 *.pkg-new sidecar。
      黄（不改 rc·只显形）：仅本机已改 mine ｜ 仅包侧有新版未落 theirs。
    数据=report_*_three_state 返回值（同判据不重算）+ _scan_pkg_new_sidecars 盘上扫描。"""
    _VERIFY_CONTENT_STATE.clear()
    rc = _verify_deployed_forms(mc, hooks_root, settings_path)
    red, yel = [], []
    # v2.2.44（2026-12-24·WB 2.2.43 反馈#1）：Skill 面核验入 --verify——此前技能面 0 件仍全绿。
    _sk_miss = []
    if mc and _end_takes_skills():
        _sk_miss, _sk_n, _sk_f = _verify_skill_face(mc)
        if _sk_miss:
            red.append("Skill 面缺失 %d 件（<MC>/技能配置 未落）: %s%s"
                       % (len(_sk_miss), ", ".join(_sk_miss[:8]),
                          " …" if len(_sk_miss) > 8 else ""))
        else:
            print("✅ Skill 面：%d 个技能 %d 件在位（<MC>/技能配置）" % (_sk_n, _sk_f))
    for _lab, _k in (("hooks", "hooks"), ("脚本中心", "sc")):
        _st = _VERIFY_CONTENT_STATE.get(_k) or {}
        if _st.get("both"):
            red.append("%s 双边已改 %d 件（新版未进执行位·须人判合并）: %s"
                       % (_lab, len(_st["both"]), ", ".join(_st["both"][:8])))
        if _st.get("mine"):
            yel.append("%s 本机已改 %d 件: %s" % (_lab, len(_st["mine"]), ", ".join(_st["mine"][:6])))
        if _st.get("theirs"):
            yel.append("%s 包侧有新版未落 %d 件: %s" % (_lab, len(_st["theirs"]), ", ".join(_st["theirs"][:6])))
    _scs = _scan_pkg_new_sidecars(mc)
    if _scs:
        red.append("sidecar 残留 %d 件（.pkg-new 待人工合并）: %s"
                   % (len(_scs), ", ".join(os.path.basename(x) for x in _scs[:8])))
    for _y in yel:
        print("🟡 [内容对账·黄] %s" % _y)
    for _r in red:
        print("🔴 [内容对账·红] %s" % _r)
    if not red and not yel:
        print("✅ 内容对账：hooks/脚本中心 无偏离（三态同 · 无 sidecar 残留）")
    if red:
        if _sk_miss:
            print("↳ Skill 面修复入口：python3 install_scripts.py --platform %s --deploy-skills <MC>"
                  % (_PLATFORM_ID or "workbuddy"))
        return 1
    return rc


def gate_check(platform_id):
    """发版前置门禁（用户令·2026-10-03·全端通用）：端适配 100% 才放行打包该端。

    把「自身 100% 才许映射」从单端点状修补升级为全端发版门禁——任一端未达 100% → 拒绝打包。

    🔴 2026-10-10 死链根治（9/9 端恒 rc=2·git 考古 --gate 从未在 pac 里存在过）：
       旧实现委派给 `platform_adaptation_check.py --gate --pkg-root`，而 pac 的 argparse
       只有 `--src/--fix/--absorb/--absorb-selftest` ⇒ subprocess 拿到 argparse 的
       rc=2（**参数拒绝·非业务判红**），上游把 2 当「门禁拒绝」而**错误信息已被吞**。
       ⇒ 该门禁自 2026-10-03 引入起**一次都没跑通过**，却一直在宣称"放行"。
    根因不是 pac 坏，是**委派目标选错**：
       · pac = 「接入率漂移校验」（文档 vs 实盘·check_hermes 等），无三面判据；
       · 三面判据（面A 五系统文件 / 面B 钩子面 / 面C 数字分身面）**只在 verify.sh**
         （§1.5/§1.6/twin_surface·L648/650：PASS 全过 exit 0，有 FAIL exit 1）。
    ⇒ 本函数改为**委派 verify.sh**（判据真源），pac 退为附加漂移检查并如实标注其语义。
    """
    import subprocess
    _pkg_dir = os.path.dirname(os.path.abspath(__file__))
    verify = os.path.join(_pkg_dir, "verify.sh")
    verify_ps1 = os.path.join(_pkg_dir, "verify.ps1")
    if not os.path.isfile(verify):
        print("❌ 发版门禁脚本缺失: %s（三面判据真源·打包前须随包分发）" % verify)
        return 2
    pkg_cfg = os.path.join(_pkg_dir, "references", "scripts", "route_guard_config.json")
    try:
        with open(pkg_cfg, encoding="utf-8") as f:
            _cfg_data = json.load(f)
        if not _cfg_data.get("rules"):
            raise ValueError("rules 为空")
    except (OSError, ValueError, TypeError) as e:
        print("❌ 发版门禁：护栏规则真源缺失/损坏 %s（%s）⇒ 拒绝发布" % (pkg_cfg, e))
        return 2

    # 2026-10-27（G路径体检 C7-6）：发版门禁补 ps1 腿——原只委派 verify.sh，
    #   Windows 端发版从不跑 verify.ps1 ⇒ ps1 侧判据缺陷永远到不了发版流程。
    if os.name == "nt" and os.path.isfile(verify_ps1):
        _pwsh = shutil.which("pwsh") or shutil.which("powershell")
        if not _pwsh:
            print("⚠️ 发版门禁：Windows 端未找到 pwsh/powershell，verify.ps1 腿跳过（显形·静默不许）")
        else:
            print("─" * 60)
            print("🔒 发版前置门禁（Win 行为层）：verify.ps1")
            _r1 = subprocess.run(
                [_pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", verify_ps1,
                 "-Platform", platform_id],
                capture_output=True, text=True, encoding="utf-8", errors="replace")
            sys.stdout.write(_r1.stdout)
            sys.stderr.write(_r1.stderr)
            if _r1.returncode != 0:
                print("❌ 发版门禁未过：verify.ps1 有 FAIL ⇒ 拒绝打包/发版该端")
                return _r1.returncode
            print("✅ verify.ps1 腿通过（rc=0）")

    print("─" * 60)
    print("🔒 发版前置门禁：端适配三面判据（verify.sh §1.5 系统文件 / §1.6 钩子面 / twin_surface）")
    try:
        r = subprocess.run(["bash", verify, "--platform", platform_id],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        # ⚠️ 2026-11-01 同族崩全局根治：Windows 无 bash（git-bash/WSL 皆无）时
        #    subprocess 抛 FileNotFoundError 未捕获 ⇒ 发版门禁自身崩（无门禁读数·流程中断）。
        #    修法=起不来即显形并判失败（⛔不静默跳过·门禁缺失不能装作通过）。
        print("❌ 发版门禁：无法启动 bash（%s）——verify.sh 三面判据跑不了 ⇒ 拒绝打包/发版该端" % e)
        return 2
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        print("❌ 发版门禁未过：三面有 FAIL ⇒ 拒绝打包/发版该端（明细见上）")
        return r.returncode
    print("✅ 发版门禁通过：三面判据全过（verify.sh rc=0）")

    # ── 附加：接入率漂移（pac·语义=文档 vs 实盘·⛔ 不是三面门禁·失败只提示不拦）──
    pac = os.path.join(_pkg_dir, "platform_adaptation_check.py")
    if os.path.isfile(pac):
        # ⚠️ 源机自指噪声（2026-10-10）：包内那份 pac 的 LOG 是占位符形态
        #   `[记忆共享中心]/脚本中心/logs/…`（deident 规则4 所致·装机时才替换成用户真实路径）。
        #   在**源机**上跑它 ⇒ 占位符不被替换 ⇒ 真在包内造出
        #   `[记忆共享中心]/脚本中心/logs/platform_adaptation_check.log` ⇒ 随后被
        #   pkg_cleanliness_check 当「运行时日志 *.log」报 FAIL（门禁自己污染自己·第二类自指）。
        #   ⇒ 跑后清理该占位目录（用户机上此路径本就该指向记忆中心·不涉及真实资产）。
        _self_ref = os.path.join(_pkg_dir, PLACEHOLDER)
        p = subprocess.run([sys.executable, pac, "--src", platform_id],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if os.path.isdir(_self_ref):
            shutil.rmtree(_self_ref, ignore_errors=True)
        if p.returncode == 0:
            print("✅ 附加检查：接入率无漂移（platform_adaptation_check.py --src %s）" % platform_id)
        else:
            print("⚠️ 附加检查：接入率漂移（platform_adaptation_check.py rc=%d）——"
                  "不影响放行，但发布前应核对" % p.returncode)
            if p.stdout:
                sys.stdout.write(p.stdout)
    return 0


def write_user_versions(mc, dry=False):
    """安装末尾：把包侧 component-versions.json 落到用户 .install/versions.json，
    供下次升级做组件级对比（命题③：对比读真实文件，不靠自报）。
    幂等：已存在则覆盖（包版本始终是最新口径）。"""
    src = os.path.join(PKG, "references", "component-versions.json")
    if not os.path.isfile(src):
        print("!! 包内 component-versions.json 缺失，跳过版本快照写入")
        return False
    dst_dir = os.path.join(mc, ".install")
    if dry:
        print("[dry-run] 将写入 %s/versions.json（组件级版本快照）" % dst_dir)
        return True
    os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(src, os.path.join(dst_dir, "versions.json"))
    # zhangyan#6（2026-10-26）：`.install/version` 单文件版本锚——用户/守卫一眼读版本，
    # 不必解析 versions.json；幂等覆盖（包版本始终是最新口径）。
    try:
        _vm = os.path.join(PKG, "version.md")
        _m = re.match(r'^version:\s*["\']?([^"\'\s#]+)', open(_vm, encoding="utf-8").read())
        if _m:
            with _write_text(os.path.join(dst_dir, "version")) as _vf:
                _vf.write(_m.group(1) + "\n")
    except Exception as _e:
        print("!! .install/version 写入失败（不阻塞·versions.json 仍在）：%s" % _e)
    # zhangyan#2（2026-10-26）：守护日志目录预创建（[日志中心] 渲染目标·launchd 首写前在位）
    try:
        os.makedirs(LOG_CENTER_PATH, exist_ok=True)
    except OSError as _e:
        print("!! 守护日志目录创建失败（不阻塞·守护首跑自建）：%s" % _e)
    # G2-2·装机归属登记：把本次判定端与 config_root 记入快照（verify/升级对账用·判定证据链回写）
    try:
        _vp = os.path.join(dst_dir, "versions.json")
        _v = json.load(open(_vp, encoding="utf-8"))
        _v["platform_installed"] = _PLATFORM_ID
        _v["config_root_installed"] = _CFG_ROOT_ABS
        json.dump(_v, _write_text(_vp), ensure_ascii=False, indent=2)
    except Exception as _e:
        print("!! 装机归属登记写入失败（不阻塞·版本快照原件仍在）：%s" % _e)
    print("①c 版本快照：组件级版本已写入 %s/versions.json（供升级对比）" % dst_dir)
    return True


def route_guard_config_ok(mc):
    """护栏规则真源必须随包落盘且三条规则非空，缺件即 fail-closed。"""
    p = os.path.join(mc, "脚本中心", "route_guard_config.json")
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        return bool(data.get("rules"))
    except (OSError, ValueError, TypeError):
        return False


def _package_version():
    try:
        text = open(os.path.join(PKG, "version.md"), encoding="utf-8").read()
        m = re.match(r'^\s*version:\s*["\']?([0-9.]+)', text)
        return m.group(1) if m else ""
    except OSError:
        return ""


def _backup_upgrade_file(mc, path, label):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = os.path.join(mc, "记忆琥珀", "升级前备份_" + ts, label)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(path, dst)
    return dst


def shadow_frontmatter_ok(mc):
    p = os.path.join(mc, "潜意识层", "SHADOW.md")
    if not os.path.isfile(p):
        return True
    try:
        with open(p, encoding="utf-8", newline="") as f:
            lines = f.read().splitlines()
        if not lines or lines[0].strip() != "---":
            return False
        close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if close is None:
            return False
        keys = {line.split(":", 1)[0].strip() for line in lines[1:close] if ":" in line}
        return {"title", "type", "status", "version", "date", "summary", "source"} <= keys
    except OSError:
        return False


def ensure_shadow_frontmatter(mc, dry=False):
    """旧 SHADOW 只补七个托管键，正文与用户键保持原样。"""
    p = os.path.join(mc, "潜意识层", "SHADOW.md")
    if not os.path.isfile(p):
        return 0
    with open(p, encoding="utf-8", newline="") as f:
        lines = f.read().splitlines(keepends=True)
    nl = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    defaults = {
        "title": "SHADOW", "type": "log", "status": "active", "version": "v4.2",
        "date": datetime.date.today().isoformat(),
        "summary": "潜意识层·知行偏差追踪与对质记录", "source": "潜意识层/SHADOW.md",
    }
    if lines and lines[0].strip() == "---":
        close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if close is None:
            raise ValueError("SHADOW frontmatter 缺闭合 ---")
        keys = {line.split(":", 1)[0].strip() for line in lines[1:close] if ":" in line}
        missing = [k for k in defaults if k not in keys]
        if not missing:
            return 0
        ins = ["%s: %s%s" % (k, defaults[k], nl) for k in missing]
        new_lines = lines[:close] + ins + lines[close:]
    else:
        new_lines = ["---" + nl] + ["%s: %s%s" % (k, v, nl) for k, v in defaults.items()] + ["---" + nl, nl] + lines
    if dry:
        print("[dry-run] 将补 SHADOW frontmatter: %s" % p)
        return 1
    backup = _backup_upgrade_file(mc, p, "潜意识层/SHADOW.md")
    with _write_text(p) as f:
        f.write("".join(new_lines))
    print("🔁 SHADOW 结构补全：%s（备份 %s）" % (p, backup))
    return 1


# 2026-12-06 端机反馈 Q-12/N-05 根治（批 B1）：版本戳迁移限域。
#   旧实现「布洛陀\s*[vV]?\d+\.\d+\.\d+」不分语境全文替换 ⇒ 历史叙述被刷成当前版
#   （用户实证「2026-07-21 已合并官方布洛陀 V1.2.1」被改成 V2.2.36，时间线失真）。
#   新判据三层：
#     ① 行首字段锚（当前版本声明）：布洛陀系统版本/布洛陀版本/系统版本/安装包版本/包版本/当前版本
#     ② 旧形态（布洛陀 + 版本号）仅当该行不含历史词（已合并/历史/沿革/曾/原为/前值/迁移自/此前/旧版）
#     ③ 其余一律不动（模板自身 v1.x 版本、记忆蓝图版本轨迹等本来就不该被迁移）
_VERSION_FIELD_RE = re.compile(
    r'^(\s*>?\s*)((?:布洛陀系统版本|布洛陀版本|系统版本|安装包版本|包版本|当前版本)\s*[:：]\s*[vV]?\s*)'
    r'\d+\.\d+\.\d+', re.M)
_HISTORY_MARKERS = ("已合并", "历史", "沿革", "曾", "原为", "前值", "迁移自",
                    "此前", "旧版", "升级记录", "变更记录", "曾用", "初版")


def _migrate_package_version_text(text, pkgver):
    if not pkgver:
        return text
    # ① 字段锚：当前版本声明一律迁到当前包版本
    text = _VERSION_FIELD_RE.sub(lambda m: m.group(1) + m.group(2) + pkgver, text)
    # ② 旧形态：仅无历史词的行（历史叙述原样保留）
    out = []
    for line in text.splitlines(keepends=True):
        if "布洛陀" in line and not any(h in line for h in _HISTORY_MARKERS):
            line = re.sub(r'(布洛陀\s*(?:安装包)?\s*[vV]?\s*)\d+\.\d+\.\d+',
                          lambda m: m.group(1) + pkgver, line)
        out.append(line)
    return "".join(out)


def migrate_system_file_versions(mc, cfg_root, cap=None, dry=False):
    """只迁移明确的包版本标记，绝不替换模板/内容自身的 v1.x 版本。"""
    pkgver = _package_version()
    if not pkgver:
        raise ValueError("version.md 不可读，拒绝迁移版本戳")
    paths = [os.path.join(mc, "核心层", "CORE.md"),
             os.path.join(mc, "情境层", "动态状态快照.md")]
    for rel in (system_file_targets(cfg_root, cap) or {}).values():
        if isinstance(rel, str) and rel.lower().endswith(".md"):
            paths.append(rel)
    # 2026-12-23 反馈#3：宿主在配置根层仍可能实际读取旧版系统文件（WB 根 USER.md 实证），
    # 而 system_file_targets 对 user-profile:// 只解析出用户档子目录 ⇒ 根层不在迁移集。
    # 并集补入根层五件（按存在性过滤，端中立、零端名硬编码），只迁明确包版本戳。
    for name in SYS_FILE_NAMES:
        if name.lower().endswith(".md"):
            paths.append(os.path.join(cfg_root, name))
    changed = 0
    for p in dict.fromkeys(paths):
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", newline="") as f:
            old = f.read()
        new = _migrate_package_version_text(old, pkgver)
        if new == old:
            continue
        _changed_lines = sum(1 for a, b in zip(old.splitlines(), new.splitlines()) if a != b)
        if dry:
            # 2026-12-06（批 B1）：dry-run 打印行级差异（改哪几行当场可见·⛔不再盲迁）
            print("[dry-run] 将迁移包版本戳 → %s: %s（%d 行）" % (pkgver, p, _changed_lines))
            for _a, _b in zip(old.splitlines(), new.splitlines()):
                if _a != _b:
                    print("    - %s" % _a.strip()[:140])
                    print("    + %s" % _b.strip()[:140])
            changed += 1
            continue
        backup = _backup_upgrade_file(mc, p, "端系统文件/" + os.path.basename(p))
        with _write_text(p) as f:
            f.write(new)
        print("🔁 包版本戳迁移：%s（→ %s·%d 行·备份 %s）" % (p, pkgver, _changed_lines, backup))
        changed += 1
    return changed


def _strip_inline_comment(s):
    """剥行内注释：只截「引号外、行首或空白后」的 #（YAML 规范），
    引号内的 #（如 URL #锚点）保留。"""
    out, q, prev = [], None, ""
    for ch in s:
        if q:
            out.append(ch)
            if ch == q and prev != "\\":
                q = None
        elif ch in "\"'":
            q = ch; out.append(ch)
        elif ch == "#" and (prev == "" or prev in " \t"):
            break
        else:
            out.append(ch)
        prev = ch
    return "".join(out).rstrip()


def _yaml_cast(v):
    """把一个标量字符串转成 bool/None/数字/行内列表/字符串（受控子集）。"""
    v = v.strip()
    if v == "":
        return None
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    low = v.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "~", "none"):
        return None
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_yaml_cast(x) for x in _split_inline(inner)] if inner else []
    for num in (int, float):
        try:
            return num(v)
        except ValueError:
            pass
    return v


def _split_inline(s):
    """拆行内列表，尊重引号与嵌套 [..]/{..}。"""
    out, buf, q, depth = [], "", None, 0
    for ch in s:
        if q:
            buf += ch
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch; buf += ch
        elif ch in "[{":
            depth += 1; buf += ch
        elif ch in "]}":
            depth = max(0, depth - 1); buf += ch
        elif ch == "," and depth == 0:
            out.append(buf.strip()); buf = ""
        else:
            buf += ch
    if buf.strip() != "":
        out.append(buf.strip())
    return out


def _parse_inline_dict(s):
    """解析 YAML 行内映射 `{k: v, k2: v2}`（2026-10-06 新增·根治 verify 端SSOT口径全线崩）。
    病根实证：capability.yaml 的 `hooks_surface.delivered` 全部写成行内 dict
      （`- {script: kb_inject_prompt.py, event: UserPromptSubmit, src: ...}`），
      而 _mini_yaml 的列表分支只做 _yaml_cast ⇒ 26/16/29/7/35 条**全降级成 str**
      ⇒ install_scripts L962 的 `_e.get("script")` 抛 AttributeError
      ⇒ **qodercn / hermes 两端 --verify 直接崩**（PyYAML 本机不可用，兜底路径必经）。
      即：v1.89「端SSOT口径」判据在无 PyYAML 环境**从未跑通过**，工单记的
      「qodercn ✅26/26·hermes ✅16/16」是假绿。
    切分口径：按 `,` 切后 strip（⛔不能用 `", "`——capability 里存在逗号后多空格的
      对齐写法 `{script: x.py,     note: ...}`）；无 `:` 的碎段拼回上一键（值含逗号的保护）。"""
    s = s.strip()
    if not (s.startswith("{") and s.endswith("}")):
        return None
    inner = s[1:-1].strip()
    out = {}
    if not inner:
        return out
    for part in inner.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" not in part and out:
            k = list(out)[-1]                     # 值里含逗号 → 拼回上一键
            out[k] = "%s, %s" % (out[k], part)
            continue
        k, _, v = part.partition(":")
        k = k.strip()
        if k:
            out[k] = _yaml_cast(_strip_inline_comment(v).strip())
    return out


def _mini_yaml(text):
    """极简 YAML 解析（仅 capability.yaml 受控子集）：缩进 map / key:value /
    行内 [..] / 行内 {..} / '- ' 列表 / '|' 多行块 / 整行 # 注释。PyYAML 缺失时兜底，零第三方依赖。"""
    root = {}
    stack = [(-1, root)]                       # (indent, container)
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        body = raw.strip()
        if body == "" or body.startswith("#"):
            i += 1; continue
        ind = len(raw) - len(raw.lstrip(" "))
        while stack and ind <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if body.startswith("- ") or body == "-":
            if isinstance(parent, list):
                item = _strip_inline_comment(body[1:]).strip()
                d = _parse_inline_dict(item)      # 2026-10-06：行内 dict 还原（根因修复）
                parent.append(d if d is not None else _yaml_cast(item))
            i += 1; continue

        key, _, val = body.partition(":")
        key = key.strip()
        val = _strip_inline_comment(val).strip()

        if val in ("|", ">"):
            block, j, base = [], i + 1, None
            while j < len(lines):
                r = lines[j]
                if r.strip() == "":
                    block.append(""); j += 1; continue
                d = len(r) - len(r.lstrip(" "))
                if d <= ind:
                    break
                if base is None:
                    base = d
                block.append(r[base:] if len(r) >= base else r.lstrip(" "))
                j += 1
            while block and block[-1] == "":
                block.pop()
            parent[key] = "\n".join(block) + "\n"
            i = j; continue

        if val == "":
            k, nxt = i + 1, None
            while k < len(lines):
                if lines[k].strip() and not lines[k].strip().startswith("#"):
                    nxt = lines[k]; break
                k += 1
            is_list = bool(nxt and nxt.strip().startswith("-")
                           and (len(nxt) - len(nxt.lstrip(" "))) > ind)
            child = [] if is_list else {}
            parent[key] = child
            stack.append((ind, child))
            i += 1; continue

        parent[key] = _yaml_cast(val)
        i += 1
    return root


def load_capability(path, mc=None):
    """读 capability：优先 PyYAML；环境缺失时走内置极简解析（端用户零安装）。

    ⚠️ **读时占位符替换**（2026-10-02 补·立规：给用户的东西必须是脱敏通用版）：
    `capability.yaml` 里的 `hooks_ssot` / `hooks_validator` 指向**记忆中心里的文件**。
    此前它们直接写死作者的目录名 ⇒ ① 泄露作者环境 ② **用户机器上根本不存在**，
    校验器永远跑不了。
    ⇒ 改用既有占位符 `[记忆共享中心]`，**在读取时**替换成本机实况。
    ⛔ 注意：capability 是**被解析**的，⛔ **不经过 `_fill()`**（那只处理被复制的文件）
    ——所以必须在这里补一步，否则占位符永远留在字面量里。
    """
    raw = open(path, encoding="utf-8").read()
    if PLACEHOLDER in raw:
        # ⚠️ **只读已有值，绝不扫描**——扫描会递归：
        #    `_detect_platform_from_env()` → 本函数 → 再扫 capability → ∞。
        #    来源优先级：显式参数 › 环境变量 › main() 已解析的 MC_PATH 全局。
        mc = mc or os.environ.get("BULUOTUO_MEMORY_CENTER") \
            or globals().get("MC_PATH") or ""
        if mc:
            raw = raw.replace(PLACEHOLDER, mc.rstrip("/"))
        # ⛔ 解析不出时**原样返回**：不炸、不静默替调用者决定；
        #    残留字面量只影响 hooks_ssot/hooks_validator 这类"校验器路径"字段，
        #    config_root 等仍正常。main() 会因 MC_PATH 必填而先于本处 fail-loud。
    return _parse_cap_text(raw)


def _parse_cap_text(raw):
    try:
        import yaml
        return yaml.safe_load(raw)
    except ModuleNotFoundError:
        return _mini_yaml(raw)


def resolve_install_entry(cap, platform_key=None):
    """按操作系统从 capability 派生端 setup 入口（端名无关）。

    新声明优先：``install_entries: {posix: setup.sh, windows: setup.ps1}``；
    未声明的平台继续沿用既有 ``install_entry`` / ``setup.sh``，因此其他端行为不变。
    """
    caps = cap.get("capabilities") or {}
    platform_key = platform_key or ("windows" if os.name == "nt" else "posix")
    entries = caps.get("install_entries") or cap.get("install_entries") or {}
    if isinstance(entries, dict) and entries.get(platform_key):
        return str(entries[platform_key])
    return str(caps.get("install_entry") or cap.get("install_entry") or "setup.sh")


def build_setup_command(entry, script_path, mc="", dry_run=False):
    """把能力声明的入口翻译成可执行命令；bash 契约保持原样，ps1 用命名参数。"""
    if str(entry).lower().endswith(".ps1"):
        if os.name == "nt":
            runtime = shutil.which("powershell") or shutil.which("powershell.exe") or shutil.which("pwsh")
        else:
            runtime = shutil.which("pwsh")
        cmd = [runtime or "pwsh", "-NoLogo", "-NoProfile", "-NonInteractive",
               "-ExecutionPolicy", "Bypass", "-File", script_path]
        if mc:
            cmd.extend(["-MemoryCenter", mc])
        if dry_run:
            cmd.append("-DryRun")
        return cmd
    cmd = ["bash", script_path]
    if mc:
        cmd.append(mc)
    if dry_run:
        cmd.append("--dry-run")
    return cmd


# ── 脱敏归一（2026-10-07 · deploy_script_center 同名冲突判据单一真源）──────
# 冲突清单模块级标志（deploy_script_center 写入·main() 读·⛔ 不改函数返回契约）
_PKG_CONFLICTS = []
# 为什么需要：包内三目录是同源镜像，本应逐字相同，但脱敏深度不同
#   （references/scripts 留「个人AI档案/」前缀、digital-twin/devtools 已换成「~/」）
#   → 直接比字节必然全冲突；必须先归一路径形态再比。
# ⛔ 只归一「档案路径字面量」本身 · ⛔ 不吞整个调用（否则 join 内的真实差异被吞 → 误判同源）。
# 同步真源：开发工具/buluotuo-release-sync/pkg_conflict_audit.py::normalize（两侧同判据）
import re as _re

_ARCHROOT_FULL = _re.compile(r"""["'](?:个人AI档案|\[记忆共享中心\]|~)/(?:[^"']*)["']""")
_ARCHROOT_BARE = _re.compile(r"""["'](?:个人AI档案|\[记忆共享中心\])/?["']""")
_TILDE_BARE = _re.compile(r"""["']~["']""")
_HOMEPLUS = _re.compile(r"""expanduser\(\s*HOME\s*\+\s*["'][^"']*["']\s*\)""")
# 2026-10-12 根治假红：shell ${VAR} 与 $VAR 语义等价（沙箱 R1 要求 .sh 一律花括号），
#   归一为 $VAR，与 pkg_conflict_audit.normalize 同律——缺此条会把等价写法误判同名冲突。
_BRACE = _re.compile(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}')


def _deident_norm(text):
    """脱敏归一：路径形态统一 + 去注释/空行/docstring → 同名冲突判定用。"""
    out, in_doc = [], False
    for ln in text.splitlines():
        st = ln.strip()
        q3 = st[:3]
        if q3 in ('"""', "'''") and not (st.endswith(q3) and len(st) > 5):
            in_doc = not in_doc
            continue
        if in_doc:
            continue
        if q3 in ('"""', "'''") and st.endswith(q3):
            continue
        t = '' if st.startswith('#') else ln.split('#')[0]
        if not t.strip():
            continue
        t = _HOMEPLUS.sub('expanduser("ARCHROOT")', t)
        t = _ARCHROOT_FULL.sub('"ARCHROOT"', t)
        t = _ARCHROOT_BARE.sub('"ARCHROOT"', t)
        t = _TILDE_BARE.sub('"ARCHROOT"', t)
        t = _BRACE.sub(r'$\1', t)
        out.append(_re.sub(r"\s+", " ", t).strip())
    return "\n".join(out)


# ── 运行路径语义键 → 目录约定（端中立：⛔ 不含任何端名/作者目录名）──────
# ⚠️ 这些是**目录名**（相对档案根），不是绝对路径。安装器按本机实况填值。
RUNTIME_PATH_DIRS = {
    # ⚠️ **落点必须等于安装器实际写入的位置**（`deploy_script_center` 的
    #    `os.path.join(mc, "脚本中心")` / 知识联邦引擎装在其下）。
    # 🔴 2026-10-02 取证实锤：原值写 `开发工具` —— 那是**作者侧**目录，
    #    端用户机器上**根本不存在** ⇒ build_runtime_paths 因存在性过滤跳过该键
    #    ⇒ `rp("devtools")` 抛 PathKeyMissing ⇒ 16 插件里 22 处调用全炸。
    #    ⛔ 而作者机上该目录存在 ⇒ 本机三关闸门 100% 测不出来（假绿）。
    #    ⇒ 键名表达**职责**、落点由安装器事实决定，二者解耦。
    "devtools":      "脚本中心",
    # 🔴 2026-10-21 根治（Trae CN 端复检实证）：脚本面归拢后 知识联邦引擎 实盘在
    #    `脚本中心/知识联邦引擎/`，顶层并无此目录。原值 "知识联邦引擎" 会产出一个
    #    **存在于声明、不存在于磁盘**的死键（build_runtime_paths 的存在性过滤只挡
    #    安装期；已安装端不会自动重算）⇒ 消费方 rp("kb_engine") 静默取空。
    #    与本文件上方注释「知识联邦引擎装在其下」对齐为子目录元组。
    "kb_engine":     ("脚本中心", "知识联邦引擎"),
    "script_center": "脚本中心",
    "worklog":       "工作日志",
    "twin":          "数字分身",
    "blueprint":     "记忆蓝图",
    "skills":        "技能配置",
    "knowledge":     "知识库",
    "kb_root":       "知识库",   # 知识库根（⛔ 不假设 Obsidian：默认 MC/知识库·零 Obsidian 依赖；安装期自动探测用户 vault，命中即采用，否则回落 MC/知识库）
    "diary_root":    ("日记", "1-每日计划", "01-日记"),   # 日记根（⛔ 不假设 Obsidian：默认 MC/日记/1-每日计划/01-日记·零 Obsidian 依赖；安装期随 vault 探测，命中即采用，否则回落 MC/日记）
    "k2_slices":     ("数字分身", "K2切片蒸馏"),
    "twin_slices":   ("数字分身", "K2切片蒸馏", "slices"),
    "twin_spec":     ("数字分身", "童灵·人格规格书.md"),
    "custom_route":  ("自定义层", "待完成工作", "路由家族"),
    "memory_amber":  "记忆琥珀",
}
# 注意：`archive_root` 本身＝记忆中心（不进这张表·它就是根）


def detect_kb_root(archive_root):
    """知识库根探测（零配置优先·最便捷）：
    - 扫描家目录含 .obsidian 标记的目录（Obsidian vault 权威信号）⇒ 命中即采用，用户无感；
    - 否则回落 MC/知识库（装机态默认，安装器建库面）。
    ⚠️ 仅做"位置探测"，不校验卡内容、不硬编码任何作者/用户专属目录名——引擎 _first_live
       会按实际卡位自适应回落，故空 vault 也安全（回落 MC 默认）。探测异常静默回落默认，不阻断安装。
    声明优先：write_runtime_paths 在重装时保留用户已声明的 kb_root（条文47 单源真相）。"""
    root = os.path.abspath(os.path.expanduser(archive_root))
    home = os.path.expanduser("~")
    cands = []
    try:
        for d in sorted(os.listdir(home)):
            pd = os.path.join(home, d)
            if os.path.isdir(pd) and os.path.isdir(os.path.join(pd, ".obsidian")):
                cands.append(pd)
    except Exception:
        pass
    for c in cands:
        if os.path.isdir(c):
            return os.path.abspath(c)
    return os.path.join(root, "知识库")

def detect_diary_root(archive_root):
    """日记根探测（零配置优先·最便捷）：
    - 扫描家目录含 .obsidian 标记的目录（Obsidian vault 权威信号）⇒ 命中则日记位＝该 vault/1-每日计划/01-日记，用户无感；
    - 否则回落 MC/日记/1-每日计划/01-日记（装机态默认，安装器建库面）。
    ⚠️ 仅做"位置探测"，不校验内容、不硬编码任何作者/用户专属目录名。探测异常静默回落默认，不阻断安装。
    声明优先：write_runtime_paths 在重装时保留用户已声明的 diary_root（条文47 单源真相）。"""
    root = os.path.abspath(os.path.expanduser(archive_root))
    home = os.path.expanduser("~")
    vault = None
    try:
        for d in sorted(os.listdir(home)):
            pd = os.path.join(home, d)
            if os.path.isdir(pd) and os.path.isdir(os.path.join(pd, ".obsidian")):
                vault = pd
                break
    except Exception:
        pass
    if vault:
        return os.path.join(os.path.abspath(vault), "1-每日计划", "01-日记")
    return os.path.join(root, "日记", "1-每日计划", "01-日记")

def build_runtime_paths(archive_root, cap=None, exists_check=True):
    """由「档案根 + 目录约定」算出本机的运行路径声明。

    - `archive_root` ＝ 记忆中心（用户可命名成任何东西）
    - 目录不存在 ⇒ 该键**不写入声明**（插件取它时报错，而不是指着一个空目录）
    - `exists_check=False` 时全写（用于 dry-run / 测试夹具）

    ⚠️ 为什么"目录不存在就不写"：声明里放一个不存在的路径 = 让脚本对着
    空目录跑 = **静默空转**。缺键抛错能在安装时就显形。
    """
    root = os.path.abspath(os.path.expanduser(archive_root))
    out = {"archive_root": root}
    for key, rel in RUNTIME_PATH_DIRS.items():
        p = os.path.join(root, *(rel if isinstance(rel, tuple) else (rel,)))
        if exists_check and not os.path.exists(p):
            continue
        out[key] = p
    out["kb_root"] = detect_kb_root(root)
    out["diary_root"] = detect_diary_root(root)
    return out


def blt_is_sandbox_root(p):
    """路径是否落在**系统临时区**（沙箱装/夹具装的指纹）。

    ⛔ 不判"是不是 /tmp 字面"——macOS 的 TMPDIR 在 `/var/folders/…/T/`，
    只认 /tmp 会放过一半沙箱。走 realpath 再比前缀（/tmp → /private/tmp 同源）。
    """
    import tempfile
    try:
        rp = os.path.realpath(os.path.abspath(os.path.expanduser(p)))
    except Exception:
        return False
    cand = [tempfile.gettempdir(), "/tmp", "/private/tmp", "/var/folders", "/private/var/folders"]
    for t in cand:
        if not t:
            continue
        t = os.path.realpath(t) if os.path.isabs(t) else t
        base = t.rstrip(os.sep)
        if not base:
            continue
        if rp == base or rp.startswith(base + os.sep):
            return True
    return False


def write_runtime_paths(archive_root, cap=None, cfg_root=None, dry=False):
    """生成 `<配置根>/doenglingz/runtime_paths.json`（**安装器唯一写入口**）。"""
    import importlib.util as _il
    rp_path = os.path.join(PKG, "references", "scripts", "runtime_paths.py")
    if not os.path.isfile(rp_path):
        raise RuntimeError("运行路径解析器缺失：%s" % rp_path)
    spec = _il.spec_from_file_location("runtime_paths", rp_path)
    if spec is None or getattr(spec, "loader", None) is None:
        raise RuntimeError("运行路径解析器无法载入：%s" % rp_path)
    mod = _il.module_from_spec(spec)
    spec.loader.exec_module(mod)
    target_cfg = cfg_root or _CFG_ROOT_ABS
    # 🔴 K9b（2026-12-18 实证根治·沙箱装污染真配置根）：
    #   病形 —— 隔离装只换了 `--mc`（记忆中心指到 /tmp/osmeta_live.XXXX/mc），
    #   却**没换 --cfg-root** ⇒ 声明仍写进真机 `<HOME>/.workbuddy/doenglingz/`，
    #   把用户/作者机的 14 键运行路径整体替换成已删除的临时目录（12-17 12:35 实案：
    #   archive_root=/tmp/osmeta_live.2PvUOq/mc，该目录早已不存在）。
    #   为什么严重 —— runtime_paths 是 16 个插件与全部守卫的**唯一取路径入口**，
    #   键还在、值全死 ⇒ 不报错、只空转 = 静默失效（比缺键更坏，缺键会抛 PathKeyMissing）。
    #   修法 —— 沙箱 MC × 真配置根 = 组合本身就不成立，当场硬失败并给出处置口；
    #   ⛔ 不静默改道（改道=装错地方还不说）。逃生阀 BLT_ALLOW_MIXED_ROOTS=1 仅供有意混装留痕。
    if not dry:
        _tcfg_abs = os.path.abspath(os.path.expanduser(target_cfg))
        if blt_is_sandbox_root(archive_root) and not blt_is_sandbox_root(_tcfg_abs) \
                and not os.environ.get("BLT_ALLOW_MIXED_ROOTS"):
            raise RuntimeError(
                "拒绝写入：记忆中心在临时区（%s）而配置根在真机（%s）——"
                "隔离装必须同时传 --cfg-root <临时目录>，否则会把本机运行路径声明污染成死路径。"
                "确属有意混装则设 BLT_ALLOW_MIXED_ROOTS=1。"
                % (os.path.abspath(os.path.expanduser(archive_root)), _tcfg_abs))
    mod.reset_cache()
    os.environ["BULUOTUO_RUNTIME_PATHS"] = os.path.join(
        os.path.expanduser(target_cfg), "doenglingz", "runtime_paths.json")
    # 插件会按语义键取路径；标准目录必须先由安装器创建，再写入声明，
    # 否则 worklog/custom_route/memory_amber 等键被 exists_check 静默省略。
    if not dry:
        for _key, _rel in RUNTIME_PATH_DIRS.items():
            _p = os.path.join(os.path.abspath(os.path.expanduser(archive_root)),
                              *(_rel if isinstance(_rel, tuple) else (_rel,)))
            _target = os.path.dirname(_p) if _key == "twin_spec" else _p
            os.makedirs(_target, exist_ok=True)
    data = build_runtime_paths(archive_root, cap, exists_check=not dry)
    # 2026-10-20：kb_root/diary_root 若为默认库位且不存在 → 先建再声明
    #（不破"声明里不放不存在路径"不变量；vault 命中时本就存在，不触碰）
    if not dry:
        for _k in ("kb_root", "diary_root"):
            _p = data.get(_k)
            if _p and not os.path.isdir(_p):
                try:
                    os.makedirs(_p, exist_ok=True)
                except OSError:
                    data.pop(_k, None)
    # 声明优先：重装时保留用户已声明的 kb_root（条文47 单源真相·不重探测覆盖）
    _existing = os.path.join(os.path.expanduser(target_cfg), "doenglingz", "runtime_paths.json")
    if os.path.isfile(_existing):
        try:
            with open(_existing, encoding="utf-8") as _ef:
                _ex = json.load(_ef).get("kb_root")
            if _ex:
                data["kb_root"] = os.path.expanduser(_ex)
        except Exception:
            pass

    # 声明优先：重装时保留用户已声明的 diary_root（条文47 单源真相·不重探测覆盖）
    if os.path.isfile(_existing):
        try:
            with open(_existing, encoding="utf-8") as _ef:
                _exd = json.load(_ef).get("diary_root")
            if _exd:
                data["diary_root"] = os.path.expanduser(_exd)
        except Exception:
            pass
    if dry:
        return data, None
    written = mod.write(data)
    # 2026-12-06 端机反馈 N-10 根治：调度腿（launchd / Windows 计划任务）启动时**不带 env**
    #   ⇒ runtime_paths.py 探测链只能走第 3 档「模块同目录」；而声明唯一写点在
    #   <配置根>/doenglingz/ ⇒ 调度器必然 DeclNotFound（用户端实测 rc=1·mac plist 同病）。
    #   修法：在 <MC>/脚本中心/ 落同内容镜像（与 runtime_paths.py 同目录）——单源仍是
    #   配置根那份，本处为可及性镜像；每次安装重写，内容恒与声明一致。
    try:
        _mc_scripts = os.path.join(os.path.abspath(os.path.expanduser(archive_root)), "脚本中心")
        if os.path.isdir(_mc_scripts):
            _mirror = os.path.join(_mc_scripts, "runtime_paths.json")
            _tmp = _mirror + ".tmp-decl"
            with _write_text(_tmp) as _mf:
                json.dump(data, _mf, ensure_ascii=False, indent=1)
            os.replace(_tmp, _mirror)
            if not written:
                written = _mirror
    except OSError as _me:
        print("⚠️ runtime_paths 脚本中心镜像写入失败（调度腿将依赖 env）：%s" % _me)
    return data, written


SYS_FILE_NAMES = ("SOUL.md", "IDENTITY.md", "USER.md", "MEMORY.md", "自定义指令")
"""端系统文件的标准名单（step5 合成 / 落点解析 / 段 id 解析 共用单一真源）。
五件=条文32 权威口径（SSOT=01-安装包设计通用规范 条文32＋WB设计哲学02§六）：
SOUL品格/IDENTITY身份/USER画像+童灵/MEMORY导航/自定义指令（执行准则）。
C29 根治（2026-10-15）：第五件旧协议名 customPrompt.md≠条文32 的「自定义指令」，
三个读者（verify.sh／capability 声明／本名单）三套解读=键名漂移病灶；归一后段 id
经 system_file_segments 的 slug 映射保持旧派生值（⛔断章锚点漂移）。"""

# ── 路径覆盖目标：常量名 → 覆盖策略 ─────────────────────────────────
# ⚠️ 端名**只出现在这张表里**（端差异的唯一声明处·cross-platform 单一真源）。
#    公共件 ⛔ 不出现端名；安装器只照单执行。
#
# 四种覆盖策略（⛔ 不可混为一谈——首版全塞成"端家目录"是范畴错误）：
#   ("sentinel",)          作者专属资产·**恒指哨兵**（用户机上本就没有）
#   ("self",)              **包自身落点**（用户把包装哪就指哪）
#   ("mc", "<MC 相对路径>") 安装器**自己交付进记忆中心**的件（K9·2026-12-18）：
#                            件在 → 指真身（尺才量得到本包交付的那一端）；
#                            件不在 → 哨兵（原有 exists 防御照常生效·不恒真）。
#                            ⛔ 用 ("sentinel",) 覆盖本包已交付的件＝把尺子蒙起来
#                            还宣称"该端未接入"＝假阴性（装机态对本包唯一端恒盲）。
#   ("end", "<家目录名>")  预留：仅当某常量真的是「某端的**配置**落点」时用
#                          ⚠️ ⛔ **不要**用它覆盖「端里的**脚本**路径」——
#                             脚本在作者侧开发工具里，指向端家目录会让
#                             `exists()` 返 True 而文件并不在 ⇒ 又一条恒真判据。
PATH_OVERRIDE_TARGETS = {
    # ── platform_adaptation_check.py ──
    # ⚠️ 本区**不是一律恒哨兵**（旧注「全部是作者侧脚本/文档 ⇒ 恒哨兵」系不实·K9 2026-12-18 纠）：
    #    AUTOCLAW/LOBSTERAI/TRAEWORK 三端不随本包交付 ⇒ 恒哨兵（用户机上本就没有）；
    #    DOUBAOWORK 两件由本包 adapters/doubaowork/setup.sh 实装 ⇒ 必须指真身，
    #    否则该端接入率尺在装机态恒判"未接入"＝对本包唯一交付端永久假阴性。
    "AUTOCLAW_PATROL":      ("sentinel",),
    "LOBSTERAI_PATROL":     ("sentinel",),
    "TRAEWORK_PATROL":      ("sentinel",),   # K9 补登记：旧表零条目 ⇒ 跑 --src traework 时读到占位符回填路径，判成 [BROKEN]「镜像被清理」＝方向错误的假报警
    "DOUBAOWORK_PATROL":    ("mc", "脚本中心/Skill路由引擎/scripts/route_doubaowork_patrol.sh"),
    "DOUBAOWORK_HEARTBEAT": ("mc", "自定义层/待完成工作/路由家族/.patrol/last_run_doubaowork.ts"),
    "DSH_PLUGIN":           ("sentinel",),
    "LOG":                  ("sentinel",),   # 作者侧日志·用户机不需要
    "SSOT":                 ("sentinel",),   # 作者的跨端接入指南文档
    # ── content-gate.py ──
    # ⛔ 原为硬编码作者包路径 ⇒ 用户装别处时闸门扫空目录 = **静默放行一切污染**。
    #    覆盖成"包自身落点"后，闸门在任何安装位置都真跑。**这是本表最有价值的一条。**
    "DEFAULT_PACKAGE":      ("self",),
}


def write_path_override(cfg_root=None, dry=False, mc=None):
    """生成 `path_override.py`（作者态常量 → 本机实况）。

    **为什么要这张表**：`platform_adaptation_check.py` 等把作者态落点写成
    模块级常量（`AUTOCLAW_PATROL = expanduser("[记忆共享中心]/…")`）。
    拷进包后，它们在**任何用户机器上都是错的**，而且因为长得像正常绝对路径，
    **不报错、只是永远指向不存在的地方**——比抛异常更难查。

    **本表只写"本机没有的"**：把这类常量指向哨兵路径（永不存在），
    脚本里原有的 `os.path.exists(...)` 判断照常生效 ⇒ 结果是"该端未接入"，
    **既不崩、也不恒真、还能如实报告"这一端没装"**。

    ⚠️ 端中立：本函数⛔ 不含任何端名特判——端差异由 capability 的
    `path_override_keys` 声明（哪个常量对应哪个端），本函数只照单执行。
    """
    import importlib.util as _il
    po_path = os.path.join(PKG, "references", "scripts", "path_overlay.py")
    if not os.path.isfile(po_path):
        raise RuntimeError("路径覆盖层缺失：%s" % po_path)
    spec = _il.spec_from_file_location("path_overlay", po_path)
    if spec is None or getattr(spec, "loader", None) is None:
        raise RuntimeError("路径覆盖层无法载入：%s" % po_path)
    mod = _il.module_from_spec(spec)
    spec.loader.exec_module(mod)

    target_cfg = os.path.expanduser(cfg_root or _CFG_ROOT_ABS)
    os.environ["BULUOTUO_PATH_OVERRIDE"] = os.path.join(
        target_cfg, "doenglingz", "path_override.py")

    # 按策略逐项算覆盖值
    table = {}
    for const_name, spec in PATH_OVERRIDE_TARGETS.items():
        kind = spec[0]
        if kind == "sentinel":
            table[const_name] = mod.sentinel(const_name)
        elif kind == "mc":
            # 本包已交付进记忆中心的件：指真身（尺子量得到），件不在才退哨兵。
            # mc 取用优先级：显式参数 › main() 的 MC_PATH 全局 › 环境变量
            #（⛔ 直调/早于 main 赋值时读裸全局 = NameError·D3 同族教训）。
            _base = (mc or globals().get("MC_PATH")
                     or os.environ.get("BULUOTUO_MEMORY_CENTER") or "")
            real = os.path.join(_base, spec[1]) if _base else ""
            table[const_name] = (real if real and os.path.exists(real)
                                 else mod.sentinel(spec[1]))
        elif kind == "self":
            # ⭐ 包自身落点：用户把包装哪就指哪 ⇒ content-gate 闸门任何位置都真跑
            table[const_name] = PKG
        else:  # "end"
            real = os.path.join(os.path.expanduser("~"), spec[1])
            table[const_name] = (real if os.path.exists(real)
                                 else mod.sentinel(spec[1]))
    if dry:
        return table, None
    return table, mod.write_override(table)
"""端系统文件的标准名单（step5 合成 / 落点解析 / 段 id 解析 共用单一真源）。"""


def _resolve_profile_dir(cfg_root, glob_pat):
    """宿主用户档子目录解析（`user-profile://` 形态专用·2026-11-29）。

    glob 模式由端声明（capability `system_file_profile_glob`）——
    ⛔ 本函数不含任何端名硬编码（端中立性·t7 判据继续适用）。
    多候选取最近修改（宿主活跃档）；glob 声明缺失或零命中 ⇒ 回落 config_root
    （旧版宿主四件仍在配置根/新机首装前=向后兼容）。"""
    if not glob_pat:
        return cfg_root
    import glob as _glob
    try:
        cands = [c for c in _glob.glob(os.path.join(cfg_root, glob_pat))
                 if os.path.isdir(c)]
    except Exception:
        cands = []
    if not cands:
        return cfg_root
    return max(cands, key=os.path.getmtime)


def system_file_targets(cfg_root, cap=None):
    """端系统文件落点解析：读 capability 的 `system_file_paths`，未声明的端回落配置根。

    ⚠️ **为什么需要它（2026-10-02）**：step5 原写死「4 个系统文件 → `[配置根]/`」，
    对扁平配置根的端正确，但存在**混合结构**的端——部分文件在子目录、某个文件
    无载体。写错 ⇒ 文件在盘上但端根本不读，而 verify 只查"文件在不在"
    ⇒ **恒真判据（假绿）**。

    返回 {文件名: 绝对路径 / None / 结构化目标}：
      · None = 该端**无载体**（⛔ 不许写配置根 ⇒ 会成永远不被加载的孤儿文件，
        须由调用方并入主载体）
      · {"file": …, "field": …} = 字段级目标（条文32 形态 `宿主文件::a.b.c`，
        如 WB 设置框字段——⛔ 按普通 md 整写会毁用户配置，调用方须走端设置通道）
      · {"platform": …} = 平台原生载体（`platform://…`，按平台机制信任，无文件目标可写）
    形态解析（C29·2026-10-15）：`~/` 开头=绝对路径声明（expanduser·⛔不拼 config_root）；
    其余相对值=拼 config_root（扁平端向后兼容）。
    第四形态（2026-11-29·WB 落点迁移修正）：`user-profile://` 前缀=宿主按用户 id 分档的
    子目录——子目录 glob 模式由端声明（`system_file_profile_glob`·⛔解析器零端名硬编码，
    端中立性由 test_system_file_targets::t7 继续钉死）；多候选取最近修改（宿主活跃档）；
    声明缺失或零命中回落 config_root（旧版宿主/新机首装前=向后兼容）。
    端中立性：cap 为 None 或未声明 ⇒ 全部落配置根（**向后兼容**·扁平端行为不变）。
    ⛔ 本函数**不含任何端名特判**：端差异只经 capability 声明进入（见
    `system_file_paths`）。这是端中立性的机械保证——判据见
    `test_system_file_targets.py::t7_endpoint_neutral`。
    """
    paths = (cap or {}).get("system_file_paths") or {}
    out = {}
    for name in SYS_FILE_NAMES:
        rel = paths.get(name, name)          # 未声明 ⇒ 默认配置根（扁平端）
        if rel is None:
            out[name] = None                 # 无载体·调用方并入主载体
            continue
        rel = str(rel)
        if rel.startswith("platform://"):
            out[name] = {"platform": rel}    # 平台托管≠文件目标（verify 侧同口径判信任源）
            continue
        if rel.startswith("user-profile://"):
            # 宿主用户档子目录（2026-11-29 WB 落点迁移修正·glob 经声明进入）
            prof = _resolve_profile_dir(cfg_root, (cap or {}).get("system_file_profile_glob"))
            out[name] = os.path.join(prof, rel[len("user-profile://"):])
            continue
        if "::" in rel:                      # 字段级目标：宿主文件 + 字段路径
            fpart, jpart = rel.split("::", 1)
            fpath = os.path.expanduser(fpart) if fpart.startswith("~") \
                else os.path.join(cfg_root, fpart)
            out[name] = {"file": fpath, "field": jpart}
            continue
        out[name] = os.path.expanduser(rel) if rel.startswith("~") \
            else os.path.join(cfg_root, rel)
    return out


def system_file_segments(cap=None):
    """系统文件的断章段 id（宪法 C1）。未声明 ⇒ 按文件名派生稳定 id。"""
    segs = (cap or {}).get("system_file_segments") or {}
    # C29·段 id 防漂移：键名归一只改协议层，未声明时的派生 slug 保持旧值
    # （sys.customprompt 一经断章不可改——改了找不到旧段=半截段事故，见声明该段的端 yaml 段注）
    _SEG_SLUG = {"自定义指令": "customprompt"}
    out = {}
    for name in SYS_FILE_NAMES:
        out[name] = segs.get(name) or "sys." + _SEG_SLUG.get(
            name, name.replace(".md", "").lower())
    return out


def _detect_platform_from_env():
    """G2-2 走查根治·环境自证：平台是机器环境事实，不是调用者声明（S021 声明/验证二分）。
    返回盘上实况命中的 [(端ID, config_root原始值), ...]；显式参数与此对照，缺省时以此为准。
    ⛔本函数只产出"候选+证据"，绝不静默替调用者决定——多/零命中由 main() fail-loud 转人。"""
    hits = []
    adir = os.path.join(PKG, "adapters")
    for pid in sorted(os.listdir(adir)):
        cap_p = os.path.join(adir, pid, "capability.yaml")
        if not os.path.isfile(cap_p):
            continue
        try:
            cr = load_capability(cap_p).get("config_root", "")
        except Exception:
            print("!! adapters/%s/capability.yaml 解析失败——端目录命名漂移/字段缺失在此显形（免疫层判据）" % pid)
            continue
        if not cr:
            print("!! adapters/%s/capability.yaml 缺 config_root 字段（免疫层判据·不静默跳过）" % pid)
            continue
        if os.path.isdir(os.path.expanduser(cr)):
            hits.append((pid, cr))
    return hits

def _scan_pkg_new_sidecars(mc=None):
    """扫盘上 *.pkg-new sidecar（2026-12-16·安装后真实态·⛔不靠 ctx 传话）。
    扫描面=hooks 落点(HOOKS_ROOT) + <MC>/脚本中心（_write_sidecar 两调用域）。返回排序路径列表。"""
    roots = []
    try:
        if HOOKS_ROOT and os.path.isdir(HOOKS_ROOT):
            roots.append(HOOKS_ROOT)
    except Exception:
        pass
    _mc = mc or globals().get("MC_PATH") or ""
    if _mc:
        _p = os.path.join(_mc, "脚本中心")
        if os.path.isdir(_p):
            roots.append(_p)
    out = []
    for _r in roots:
        for _dp, _dn, _fn in os.walk(_r):
            if "__pycache__" in _dp or "/.git" in _dp:
                continue
            for _f in _fn:
                if _f.endswith(".pkg-new"):
                    out.append(os.path.join(_dp, _f))
    return sorted(out)


def _emit_receipt(mc, cfg_root, platform, bad=None, pending=None,
                  conflicts=0, hard_err=0, sidecars=None):
    """装后调 `install_receipt.py` 产出到货回执（唯一出口·⛔ 禁手写副本）。

    ## 为什么是**子进程**而不是 import
    回执生成器 ⛔ 不 import 安装器（避免装载期依赖倒挂），反向 import 会把
    整个安装器的模块级常量（HOOKS_ROOT/SETTINGS…）拖进回执上下文，
    那样回执的"落点"就依赖安装器的全局态——**正是台账 §1.7「同一事实两套实现」
    的温床**。子进程 = 两个程序各自的解析器互不污染。

    ⚠️ 显式传 `--degrade`/`--pending-manual`：自检发现的缺失与待收尾项
    **必须进回执**（约束3：缺项必须显式告知）。⛔ 不靠"端 AI 自己再查一遍"。
    """
    import subprocess as _sp
    # 回执生成器在包内 references/scripts/（安装器本体在包根·⛔ 两层不是一层）
    script = os.path.join(PKG, "references", "scripts", "install_receipt.py")
    if not os.path.isfile(script):
        print("[receipt] ❌ 回执生成器缺失：%s" % script)
        return 2
    argv = [sys.executable, script, "--platform", platform, "--mc", mc]
    if cfg_root:
        argv += ["--config-root", cfg_root]
    argv += ["--package", PKG]
    for b in (bad or []):
        argv += ["--degrade", "部署后自检缺失：%s" % b]
    if conflicts:
        argv += ["--degrade", "规则层冲突 %d 项（用户文件未被覆盖·需人工裁决）" % conflicts]
    if hard_err:
        argv += ["--degrade", "规则层硬失败 %d 项" % hard_err]
    if sidecars:
        # 2026-12-16 端用户反馈根治：sidecar（双边已改保护留的 .pkg-new）必须进回执 degraded
        # ——否则装完摘要全绿、新版没进执行位，读数骗人。件名列出（>10 截断）。
        _snames = ", ".join(os.path.basename(x) for x in sidecars[:10])
        argv += ["--degrade",
                 "本机改动保护 sidecar 待人工合并 %d 件：%s%s（.pkg-new·diff 合并后删 · --verify 看三态）"
                 % (len(sidecars), _snames, "…" if len(sidecars) > 10 else "")]
    for p in (pending or []):
        argv += ["--pending-manual", p]
    r = _sp.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    sys.stdout.write(r.stdout or "")
    if r.returncode not in (0, 1):
        sys.stderr.write(r.stderr or "")
        return r.returncode
    if r.returncode == 1:
        print("[receipt] verdict=failed（必需能力/组件缺失·⛔ 不可视为装好）")
    return 0


def print_install_summary(cfg_root, platform, health=None):
    """安装完成汇总报告（用户侧表格·从 installed_manifest.json 派生·2026-10-03·条文17）。

    结构：
      顶部：一句话结论
      中部：分类汇总表格（资产类别/状态/说明·最多3列·每格≤20字）
      底部：失败项详情（如有）+ 下一步提示

    数据单一真源=installed_manifest.json（机器侧），本函数只做展示层派生，
    ⛔ 不另抄数据、不硬编码数量。
    """
    manifest_path = os.path.join(os.path.expanduser(cfg_root or "~"),
                                  "doenglingz", "installed_manifest.json")
    if not os.path.isfile(manifest_path):
        return  # 回执不存在（dry-run或回执生成失败）→ 不打印汇总
    try:
        with open(manifest_path, encoding="utf-8") as f:
            rec = json.load(f)
    except (OSError, ValueError):
        return

    verdict = rec.get("verdict", "unknown")
    counts = rec.get("counts", {})
    components = rec.get("components", {})
    capabilities = rec.get("capabilities", [])
    degraded = rec.get("degraded", [])
    pending = rec.get("pending_manual", [])

    # ── 顶部：一句话结论 ──
    if verdict == "ok":
        conclusion = "✅ 底座全部通过：资产就位（分身未入职前，整个安装未完成）"
    elif verdict == "degraded":
        conclusion = "🟡 底座就绪（降级）：核心资产通过，%d项待收尾；分身未入职=安装未完成" % len(degraded + pending)
    else:
        conclusion = "❌ 安装未完成：%d项必需能力缺失（含分身件时同样适用「没装他=没装完」）" % counts.get("required_missing", 0)
    print()
    print("━━━━━━━━ 📋 安装报告（底座）━━━━━━━━")
    print(conclusion)
    print()

    # ── 中部：分类汇总表格 ──
    print("【安装清单】")
    print("| 资产类别 | 状态 | 说明 |")
    print("|---|---|---|")
    # 组件侧
    comp_labels = {
        "script_center": ("脚本中心", "脚本中心"),
        "digital_twin": ("数字分身", "数字分身"),
        "rule_data": ("记忆规则", "记忆规则"),
        "runtime_paths": ("运行路径声明", "运行路径"),
        "path_overlay": ("路径覆盖层", "路径覆盖"),
        "plugins": ("插件", "插件"),
    }
    for key, (label, _short) in comp_labels.items():
        c = components.get(key, {})
        status = c.get("status", "unknown")
        if status == "installed":
            print("| %s | ✅ | 就位 |" % label)
        elif status == "missing":
            print("| %s | ❌ | 缺失 |" % label)
        else:
            print("| %s | ⚪ | %s |" % (label, status))
    # 能力侧（只列required+installed的，简化展示）
    req_installed = [i for i in capabilities if i.get("severity") == "required" and i.get("status") == "installed"]
    req_missing = [i for i in capabilities if i.get("severity") == "required" and i.get("status") == "missing"]
    if req_installed:
        print("| 端能力(必需) | ✅ | %d/%d就位 |" % (len(req_installed), len(req_installed) + len(req_missing)))
    if req_missing:
        print("| 端能力(必需) | ❌ | 缺%d项 |" % len(req_missing))

    # ── 底部：失败项/待收尾 + 下一步 ──
    if degraded or pending:
        print()
        print("⚠️ 待手动收尾（不影响已装功能）：")
        for i, item in enumerate(degraded + pending, 1):
            print("  %d. %s" % (i, item[:80]))

    # 本端能力对照（**数据源 = adapters/<端>/capability.yaml·唯一真源**·2026-10-03 补）
    # ⚠️ 为什么补这一段：「装完你得到什么」此前只在安装**开头**说过（Step -0.9），
    #    装**完**只给资产表（组件/能力键），⛔ 用户拿不到"我这端拿到了什么"的人话版。
    #
    # 🔴 **⛔ 不读 CAPABILITY-MATRIX.md**（首版就是这么写的，当场翻车）：
    #   ① 它是**派生数据**（由 gen_capability_matrix.py 生成），⛔ 不是真相；
    #   ② 列位是**位置依赖**的——按 `_cells[_col]` 取值，_cells[0] 是能力名、数据从 1 开始，
    #      ⛔ 硬编码列号必然错位（首版实测：WB 端把 Trae Work 的值当成自己的报出来）；
    #   ③ 表头显示名（AutoClaw/豆包办公/ZCode）与 platform id 不是一一对应 ⇒ 还得维护映射表。
    #   ⇒ 正解：直接读本端 capability.yaml 的 capabilities + missing_semantics，
    #      ⛔ 零列位依赖 · ⛔ 零映射表 · 加端自动正确。
    _cap_path = os.path.join(PKG, "adapters", platform, "capability.yaml")
    if os.path.isfile(_cap_path):
        try:
            _cap = load_capability(_cap_path)
            _caps = _cap.get("capabilities") or {}
            _sem = _cap.get("missing_semantics") or {}
            if _caps:
                print()
                print("【本端能力对照】（数据源 = adapters/%s/capability.yaml）" % platform)
                print("| 这台机器能做的事 | 支持 | 不支持会怎样 |")
                print("|:---|:---:|:---|")
                for _k, _v in _caps.items():
                    _on = bool(_v)
                    _s = str(_sem.get(_k, "")).strip()
                    # required = 缺了用不了布洛陀本体；optional = 少一块功能（属正常态）
                    _impact = ("🔴 缺了用不了本体" if _s == "required"
                               else "🟡 少一块功能（属正常态）")
                    print("| %s | %s | %s |" % (_k, "✅" if _on else "⚪ 不涉及", _impact if _on else "—"))
                print("> ✅ 端声明支持 · ⚪ 本端形态上不涉及（⛔ 不是缺陷）· 语义按 capability 的 missing_semantics")
        except Exception as _e:
            print("   [i] 本端能力对照读取跳过：%s" % _e)

    # 下一步提示（基于体检结果和分身状态）
    print()
    print("📌 下一步：")
    if health and health.get("assets", {}).get("数字分身·已造芯"):
        print("  你的数字分身已在位，无需重复造芯。")
    else:
        print("  造出你的数字分身（答题→填模板→跑生成器），详见数字分身/onboarding/入门指南-通用版.md")
    # 记忆琥珀双轨 + 知识联邦（2026-10-03 补·原 step6.5/INSTALL 有话术但装完总账里没有）
    print("  记忆琥珀已就位：每天自动备份只留 7 天；想永久留住的，说「帮我永久保存某某文件」")
    _kb_min_n = len([f for f in os.listdir(os.path.join(PKG, "references", "知识联邦引擎-min", "scripts"))
                    if f.endswith(".py")])
    print("  知识联邦引擎（抽卡/撞卡）已装核心 %d 件：完整版大半是运行数据缓存，对你没用还占地方，故只装核心" % _kb_min_n)
    if platform == "doubaowork":
        print("  豆包办公端：将 ~/.doubaowork-config/doubaowork-paste.md 粘贴到「设置→工作模式任务设置→工作任务偏好指令」并保存（该框上限10000字符，paste.md约4700字，剩余空间充足）")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()


def _mc_write_probe(mc):
    """写前探测硬闸（2026-10-21 ·Win E盘安全策略拦截案根治（用户实测报障））：
    批量落件前对目标 MC 做 mkdir+试写+试删——Defender 受控文件夹/杀软勒索防护
    拦程序写盘的现场在这里暴露，⛔不留「289件崩中间=半安装态」给端用户。
    机制不靠 AI 自觉：脚本级硬闸，文档条款忘了也会被这里拦住并给出指路。
    返回 0=可写放行；1=被拦，指路文案已打印。"""
    probe_dir = os.path.join(mc, ".install", ".probe-tmp")
    probe_file = os.path.join(probe_dir, "p.tmp")
    try:
        os.makedirs(probe_dir, exist_ok=True)
        with _write_text(probe_file) as f:
            f.write("probe")
        os.remove(probe_file)
        os.rmdir(probe_dir)
    except (PermissionError, OSError) as e:
        print("❌ 写前探测被拦：你的安全策略阻止程序写入 %s（%r）" % (mc, e))
        print("   最常见来源：Windows Defender「受控文件夹访问」或杀软勒索防护对")
        print("   批量脚本写入的误拦（本安装要落 289+ 件）——不是安装包代码出错。")
        print("   放行指引：Defender → 病毒和威胁防护 → 管理受控文件夹访问 →")
        print("   添加允许应用（python.exe），或把该目录移出保护文件夹；第三方杀软找「信任/白名单」。")
        print("   替代路径：先装默认位 %s 跑通全链再迁移；E/D 盘安装须过本探测。" % os.path.join(os.path.expanduser("~"), "个人AI档案"))
        print("   半安装态安抚：之前装到一半失败过不用返工——重跑安装，Step 0 分流会自动")
        print("   判「半安装态」走修复模式接着修（rollback 兜底件也在包里）。")
        return 1
    return 0


def _surface_gate_preflight():
    """发布面内容级门禁预检（2026-10-23 v2.2.10 Win 阻断根治·安装即自检）。

    病根两连（均真机实证）：
      ① zip 内 distill-scheduler-install-task.ps1 被打成 3 字节纯 BOM——件在、
         guardians.json 声明它、INSTALL.md 引导注册，五腿判据全绿；而空 ps1 被 PS
         当合法脚本执行、退出码 0 ⇒ 蒸馏调度守护静默不跑（件数守恒≠内容守恒）。
      ② search_kb.py 顶层 import fcntl，Windows import 即崩；旧判据的「全文出现
         sys.platform 即豁免」被 100KB 脚本一票打穿（判据缺陷≠包缺陷）。
    根治=安装前先过 platform_compat 内容级判据（检查⑭空/近空件 + P1导入守卫
    收窄为祖先链判定），RED 即拒装——⛔不把坏包装上用户机（愿景①：机制自动
    运转，不依赖发布者记得跑门禁）。
    逃生阀（须显式+理由自留痕）：BLT_SKIP_SURFACE_GATE=1（隔离装/夹具场景）。
    """
    if os.environ.get("BLT_SKIP_SURFACE_GATE") == "1":
        print("⚠️ 发布面内容级门禁已显式跳过（BLT_SKIP_SURFACE_GATE=1·理由自留痕）")
        return 0
    import subprocess as _sp
    _pkg_root = os.path.dirname(os.path.abspath(__file__))
    _gate = os.path.join(_pkg_root, "references", "scripts", "platform_compat.py")
    if not os.path.isfile(_gate):
        print("⚠️ 门禁件缺失（references/scripts/platform_compat.py）——按缺失处置，拒绝静默安装：")
        print("   包内容不完整（连门禁自己都没打进来）·请重新获取发布包")
        return 2
    def _gate_run():
        # 2026-12-06（批A出包实测·安装前置被拖成分钟级）：platform_compat 全量 21 项在
        #   1700+ 文件包上 8-10 分钟，而本预检的设计意图只是两项判据——改走 --preflight-only
        #   （检查⑭空/近空件 + P1导入守卫）。全量检查仍归发布链（generate/守卫）真跑；
        #   ⛔不降判据强度、⛔不改两项判据实现。
        return _sp.run([sys.executable, _gate, _pkg_root, "--preflight-only"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900)
    try:
        _r = _gate_run()
        # ⚠️ 2026-11-01 D16 门禁竞态根治（镜像同步守护改写包树）：
        #   病根＝镜像同步守护（launchd com.qclaw.mirror-sync）在门禁**扫描期间**改写包内
        #   文件 ⇒ platform_compat 遍历中途遇文件消失/半写 ⇒ 子进程崩 ⇒ 退出码非 0
        #   ⇒ 安装器判「包内容有缺陷」**拒装**。实证：11 端沙箱全新安装串行跑里 1 端
        #   被拒（lobsterai exit=2）·同包直跑却 0 缺陷＝**飘**⇒ 用户装包被随机拒。
        #   治法①＝失败时打印子进程 **stderr**（原实现只打 stdout 尾巴 ⇒ 崩在何处
        #   完全不可见 ⇒ 不可诊断·本轮两次让我误判成真缺陷）。
        #   治法②＝**有界重试 1 次**（包树稳定后必过）；仍红才拒装（⛔不无限重试·
        #   ⛔不静默吞·两次结果都显形）。
        if _r.returncode != 0:
            print("⚠️ 发布面内容级门禁首次未过——打印子进程 stderr 并有界重试 1 次"
                  "（疑竞态：镜像同步守护可能在扫描期间改写包树）")
            _e1 = (_r.stderr or "").strip()
            if _e1:
                print("── 首次 stderr 尾 ──\n%s" % _e1[-1200:])
            _r = _gate_run()
            if _r.returncode == 0:
                print("✅ 发布面内容级门禁重试通过（首次失败＝扫描期间包树被并发改写·非包缺陷）")
                return 0
    except Exception as _e:
        print("❌ 门禁执行自身故障（大声报·不静默放过）: %r" % (_e,))
        return 2
    _tail = (_r.stdout or "")[-1500:]
    if _r.returncode != 0:
        print("❌ 发布面内容级门禁未通过（重试后仍红）——拒绝安装（包内容有缺陷·判据见上）：")
        print(_tail)
        _e2 = (_r.stderr or "").strip()
        if _e2:
            print("── stderr 尾 ──\n%s" % _e2[-1200:])
        print("   若为隔离装/夹具且确认可跳过：BLT_SKIP_SURFACE_GATE=1（逃生阀·理由自留痕）")
        return 2
    print("✅ 发布面内容级门禁通过（preflight-only·2 项：⑭空/近空件 + P1导入守卫；全量 21 项归发布链）")
    return 0


def main():
    # ─── 发布面内容级门禁预检（2026-10-23 v2.2.10 Win 阻断根治）───
    _gate_rc = _surface_gate_preflight()
    if _gate_rc != 0:
        sys.exit(_gate_rc)
    # ─── v2.0 多平台分发：--platform 参数 ───
    _plat_ap = argparse.ArgumentParser(add_help=False)
    _plat_ap.add_argument("--platform", default="workbuddy", help="目标平台(默认workbuddy=向后兼容)")
    # 🔴 2026-10-04 根治「隔离装污染真机声明」：
    #   病根 —— cfg_root 硬从 capability.yaml 读（如 `~/.hermes`），
    #   **⛔ 无 CLI 覆盖入口** ⇒ 隔离/夹具装（闸5 干净用户机）必然把
    #   `<cfg_root>/doenglingz/runtime_paths.json` 写成临时 MC 路径
    #   （实测：真机 12 键 → 5 键·worklog 缺失·后续只读闸全红）。
    #   ⇒ 覆盖参数 + 显形声明，隔离装从此**不碰真机配置根**。
    _plat_ap.add_argument("--cfg-root", default=None,
                          help="覆盖端配置根（隔离装/夹具用·⛔ 不传则读 capability.yaml）")
    # 2026-10-21：早期解析也带上位置参数 mc——setup 委派在完整 argparse 之前执行，
    #   旧写法取 sys.argv[-1] 会在「MC 在前/带 flag」时取到参数名 ⇒ setup.sh rc=2。
    _plat_ap.add_argument("mc", nargs="?", default="",
                          help="记忆共享中心（位置参数·供 setup 委派早期读取）")
    _platform_explicit = any(a == "--platform" for a in sys.argv)  # G2-2·显式/缺省分轨（while 清除前判定）
    # F3/F21（2026-10-17）：查询模式（--list/--verify）不需要端上下文——ROSTER 是全局数据。
    _QUERY_MODE = ("--list" in sys.argv) or ("--verify" in sys.argv) or ("--sweep-ghost" in sys.argv)
    _plat_args, _ = _plat_ap.parse_known_args()
    # 从 argv 中清除 --platform 避免主 parser 报 unrecognized
    while "--platform" in __import__("sys").argv:
        i = __import__("sys").argv.index("--platform")
        __import__("sys").argv[i:i+2] = []
    if _plat_args.cfg_root:
        while "--cfg-root" in __import__("sys").argv:
            i = __import__("sys").argv.index("--cfg-root")
            __import__("sys").argv[i:i+2] = []
    global HOOKS_ROOT, SETTINGS, _PLATFORM_ID, _CFG_ROOT_ABS, _CAP
    # ─── G2-2 根治·缺省不再静默回落 workbuddy：环境自证 + fail-loud 转人 ───
    _env_hits = _detect_platform_from_env()
    if not _platform_explicit:
        # F21（2026-10-17）：--list 是只读查询（ROSTER 全局·不依赖端），旧逻辑在多端机
        # 被 fail-loud 拦住 ⇒ 用户连钩子总表都查不了。查询模式跳过判定（--verify 仍需端
        # 上下文·保持 fail-loud）。
        if _QUERY_MODE and "--verify" not in sys.argv and len(_env_hits) != 1:
            _plat_args.platform = "workbuddy"
            print("ℹ️ 查询模式（--list）：跳过平台判定（钩子总表为全局数据·不依赖端上下文）")
        elif len(_env_hits) == 1:
            _plat_args.platform = _env_hits[0][0]
            print("🔌 平台自动判定：%s（依据：盘上唯一命中 config_root %s）" % _env_hits[0])
        elif len(_env_hits) == 0:
            print("❌ 未在本机发现任何端 config_root（全新机？）——拒绝按静默缺省装错端。")
            print("   请按 INSTALL Step -0.5 运行时进程证据显式传 --platform <端ID>；确为 WorkBuddy 端请显式传 --platform workbuddy。")
            sys.exit(2)
        else:
            print("❌ 本机共存多个端 config_root，机器无法自证本次在给哪个端装——拒绝静默择一：")
            for _pid, _cr in _env_hits:
                print("   · %s → %s" % (_pid, _cr))
            print("   请显式传 --platform <本次实际在装的端ID>（依据=运行时进程证据）。")
            sys.exit(2)
    elif len(_env_hits) == 1 and _env_hits[0][0] != _plat_args.platform:
        print("⚠️ 盘上环境探测命中 %s（%s），本次显式指定 %s——按显式部署；若显式值为误传，请核对运行时进程证据（判定依据已显形可抽检）。"
              % (_env_hits[0][0], _env_hits[0][1], _plat_args.platform))
    # 非 hook 端：只跳过 ②③（钩子搬运/注册）；①脚本中心 / ①a数字分身 / ①b规则层 与端无关，
    # 照常部署（2026-09-30 根治：此前委派后 sys.exit(0) 把公共资产一并吞掉——
    # 矩阵标 ✅完整、INSTALL.md 承诺「脚本体系一次装齐」，实装却零脚本零分身＝假绿）
    _skip_hooks = False
    # 注册执行方（2026-10-25 Trae CN 入包）：capability.hooks_registration=="setup" 时
    #   安装器只做 ② 部署、③ 注册由端 setup.sh 单点写入（防双写/两本账）。
    _hook_reg_mode = ""
    # ⚠️ 2026-11-01 D15 自引入缺陷根治（D5 配套·端到端实装门禁 e2e 实锤）：
    #   `_reg_face` 原只在 `if platform != "workbuddy"` 分支内赋值（读 capability），
    #   却被下游**共享路径**引用（本行 3596 的 `_reg_face == "openclaw_plugins"`）
    #   ⇒ workbuddy 平台走 WB 分支（无 capability 读取）⇒ 该名未绑定
    #   ⇒ `UnboundLocalError: cannot access local variable '_reg_face'`
    #   ⇒ **整个安装中止** ⇒ 钩子 0 件落盘 ⇒ e2e ①②③④⑤ 五项全红。
    #   病根＝把分支内局部名当共享名用（⛔同「装机链自证标志只在 1/8 端认」族）。
    #   修法＝与 `_hook_reg_mode` 同级**分支前预置默认值**（workbuddy 走默认注册面·
    #   ⛔空串≠openclaw_plugins ⇒ 行为与修复前逐字一致）。
    _reg_face = ""
    # ⚠️ 2026-11-01 D15 同族第二处（机械扫描一次揪全·不逐个撞）：
    #   `_install_mode` 原同样只在 `if platform != "workbuddy"` 分支内赋值，
    #   却被 D7 的「二次委派」共享路径引用（`if (not _QUERY_MODE) and _install_mode and ...`）
    #   ⇒ workbuddy 平台 ⇒ UnboundLocalError ⇒ 安装中止（沙箱实跑 exit=1 实锤）。
    #   `alt_setup` 同族：靠 `_plat_args.platform not in (..., "workbuddy")` 短路侥幸未崩
    #   ⇒ 一改条件就复发 ⇒ 一并预置（⛔不靠短路保命）。
    #   机械口径＝「分支内赋值 ⇒ 共享路径可引用」改为「**分支前预置 ⇒ 分支内可覆写**」。
    _install_mode = not any(a in sys.argv for a in ("--verify", "--list", "-h", "--help",
                                                    "--gate", "--sweep-ghost"))
    alt_setup = None
    # 端 setup 退出码约定：0=全成功；3=文件已全量落盘·仅「待手动收尾项」（如受限的 launchd 注册）
    #   未完成——降级不阻塞（条文16），安装器继续装公共资产；其余非零=真失败（中止）
    _pending_manual = []
    _delegate_fail = None  # 端 setup 退出码（非 0/3）·收尾非零上报·⛔不中止公共资产部署
    if _plat_args.platform != "workbuddy":
        # 读 capability.yaml
        cap_path = os.path.join(PKG, "adapters", _plat_args.platform, "capability.yaml")
        if not os.path.isfile(cap_path):
            print(f"❌ 平台 {_plat_args.platform} 不存在: {cap_path}"); sys.exit(2)
        cap = load_capability(cap_path)
        cfg_root = os.path.expanduser(cap.get("config_root", "~/.unknown"))
        if _plat_args.cfg_root:
            # 隔离装/夹具显式覆盖（2026-10-04）·⛔ 默认不覆盖真机配置根
            cfg_root = os.path.abspath(os.path.expanduser(_plat_args.cfg_root))
            print("[cfg-root] 覆盖为 %s（隔离装·不碰真机声明）" % cfg_root)
        HOOKS_ROOT = os.path.join(cfg_root, "hooks")
        # 注册面分派（2026-10-25 Trae CN 入包·条文33）：hooks_registration_face 显式声明
        #   本端注册文件形态。hooks_json 端（Trae CN）= <配置根>/hooks.json，
        #   ⛔ 不是 settings.json —— 按 settings.json 读＝注册面恒空 ⇒ 交付面全件假红
        #   （与 2026-10-03 plugin 端 39 件假红同族：判据面与落点面不相交）。
        # 2026-10-25 MiniMax Code 入包：新增第 6 种注册面形态 **minimax_plugin_hooks**
        #   = <配置根>/plugins/<插件名>/hooks/hooks.json（由插件 manifest 的 "hooks" 数组声明装载）。
        #   ⚠️ 病根：原写法是**二值**（"hooks_json" if ... else "settings.json"）⇒ 任何新形态
        #   都会静默落到 settings.json 面 ⇒ 又一次"判据面≠落点面"假红。
        #   修法：**分派表穷举 + 未知形态 fail-loud**（⛔ 不再静默兜底到 settings.json）。
        _reg_face = cap.get("hooks_registration_face") or ""
        _REG_FACE_MAP = {
            "hooks_json": os.path.join(cfg_root, "hooks.json"),
            "minimax_plugin_hooks": os.path.join(
                cfg_root, "plugins", "bulutuo-guards", "hooks", "hooks.json"),
            # ⚠️ 2026-11-01 装机面注册面形态补齐（D5·autoclaw/lobsterai 装包当场中止）：
            #   核验面（L1858 plugin_form）认 openclaw_plugins＝宿主 openclaw.json 的
            #   plugins.entries/allow，装机面此前只认 2 种 ⇒ 插件承载型端一进来就
            #   「未知 hooks_registration_face」return 1 ⇒ **装包中止·cfg 落点 0 文件**
            #   （2026-11-01 沙箱实跑 autoclaw exit=1 实锤）。修法=补第 3 种形态，
            #   路径与核验面 L1862 同源（⛔同源不同面＝同型假红制造机）。
            "openclaw_plugins": os.path.join(cfg_root, "openclaw.json"),
            "antigravity_config_hooks": os.path.join(cfg_root, "config", "hooks.json"),
        }
        if _reg_face in _REG_FACE_MAP:
            SETTINGS = _REG_FACE_MAP[_reg_face]
        elif _reg_face:
            # 未知注册面形态 ⇒ 显式失败（⛔ 不得静默落到 settings.json·那是假红的制造机）
            print("❌ [注册面分派] 未知 hooks_registration_face=%r（本端 capability 声明）——"
                  "已知形态: %s。⛔ 不静默回退 settings.json（回退＝判据面≠落点面＝假红）。"
                  % (_reg_face, ", ".join(sorted(_REG_FACE_MAP))))
            return 1
        else:
            SETTINGS = os.path.join(cfg_root, "settings.json")
        _PLATFORM_ID = _plat_args.platform
        _CFG_ROOT_ABS = cfg_root
        _CAP = dict(cap or {})
        # v2.0.1 端专属钩子（数据化·capability.extra_hooks·ROSTER 唯一数据源不变·
        # deploy/注册/核查三处循环自动覆盖，不另抄清单）
        for _er in (cap.get("extra_hooks") or []):
            ROSTER.append(tuple(_er))
        # ⚠️ 2026-10-03 回归修正：委派只属安装模式——--verify/--list/--help/--gate 是查询面，
        #    走委派会把端 setup 真跑一遍（本端实测 --verify 触发了完整安装流程输出）。
        #    ⛔ 2026-11-01 D15：`_install_mode` 定义已**上移至平台分支之前**（单一真源）
        #    ——原在此处赋值 ⇒ workbuddy 平台走不到 ⇒ 共享路径引用时 UnboundLocalError。
        # 钩子形态分派：hooks_event=false → 跳过标准钩子注册（端钩子由端 setup 自管·条文8）
        _hook_reg_mode = cap.get("hooks_registration") or ""
        if not cap.get("capabilities", {}).get("hooks_event", False):
            _skip_hooks = True
            if cap.get("capabilities", {}).get("hooks_alternative", False):
                print(f"ℹ️ 本端({_plat_args.platform})为非标准 hook 机制({cap.get('hooks_mechanism', 'extensions/patrol')})·不走标准钩子注册，钩子由端 setup 部署")
            else:
                print(f"⚠️ 本端({_plat_args.platform})无 hook 机制·跳过标准钩子部署/注册")
        else:
            print(f"📦 目标平台: {cap.get('display_name', _plat_args.platform)} · 配置根: {cfg_root}")

        if _install_mode:
            # ─── 端 setup 委派 = 所有非占位端的公共步骤（2026-10-03 条文13扩展·与钩子形态解耦）───
            # 旧逻辑只在 hooks_alternative=true 时委派 ⇒ hermes(hooks_event=true)/doubaowork
            # (hooks_alternative=false) 的端部署脚本永不执行——状态表「✅完整」实装零端件（假绿·条文5）。
            # 新逻辑：一律按能力声明派生入口（install_entries 平台覆盖 › install_entry › setup.sh）；
            # 端确不适用自动委派须显式声明 setup_dispatch: manual（⛔静默不委派=隐式假绿回归）。
            _caps = cap.get("capabilities", {})
            entry = resolve_install_entry(cap)
            alt_setup = os.path.join(PKG, "adapters", _plat_args.platform, entry)
            if (_caps.get("setup_dispatch") or cap.get("setup_dispatch")) == "manual":
                print(f"ℹ️ 本端({_plat_args.platform})声明 setup_dispatch: manual——端专属部署由端 AI 按 adapters/{_plat_args.platform}/ 内文档执行（显式声明·非静默跳过）")
            elif os.path.isfile(alt_setup):
                import subprocess as _sp
                mech = cap.get("hooks_mechanism", "extensions/patrol")
                # 🔴 2026-10-21 修：旧写法取 sys.argv[-1]，MC 在前/带 flag 时取到的是参数名
                #    ⇒ mc_arg 为空 ⇒ setup.sh 报「未给记忆共享中心路径」rc=2（本端实测）。
                #    以 argparse 解析结果为准（位置参数 mc），⛔ 不猜末尾 token。
                mc_arg = _plat_args.mc or ""
                _dry_run = "--dry-run" in sys.argv
                # 声明 Skill 软链能力的端，setup 会检查 <MC>/技能配置；必须在委派前先落 Skill，
                # 否则首装必然“端接入未完成”，而 --deploy-skills 又在此后才执行。
                if _caps.get("skill_symlink") is True and mc_arg:
                    deploy_skills(mc_arg, dry=_dry_run)
                _sp_cmd = build_setup_command(entry, alt_setup, mc_arg, _dry_run)
                _setup_runtime = "PowerShell" if str(entry).lower().endswith(".ps1") else "bash"
                _env = dict(os.environ)
                # 🔴 2026-10-11 沙箱实测逮到的真污染：本委派从不传 cfg_root ⇒ setup.sh 回落
                #   它自己的默认值 `$HOME/.hermes` ⇒ 隔离验证时插件/备份/三关闸门全落在
                #   **真机运行面**（实测：真机 plugins 被包内投影覆写、doenglingz/backups 多出
                #   一份、__pycache__ 重生）。铁律「会写运行面的闸须带隔离 cfg_root」的**委派侧**
                #   欠账——闸自身有 --cfg-root，委派时没透传 = 隔离链断在中间。
                #   setup.sh / setup.ps1 的取值入口 = DOENGLINGZ_CONFIG_DIR。
                if _CFG_ROOT_ABS:
                    _env["DOENGLINGZ_CONFIG_DIR"] = _CFG_ROOT_ABS
                # C30（2026-10-15）：装机链自证标志——安装器自己知道「此刻 MC 本就该是空的/未成型」
                # （INSTALL 主命令场景：新手先建空文件夹再跑）。端 setup 见此标志把空/未成型 MC
                # 判 ⏳ 中途态继续落端件；⛔ 非空且无指纹仍硬拒（人直跑 setup.sh 无此标志=原守卫完整）。
                _env["BLT_INSTALL_CHAIN"] = "1"
                # 🔴 2026-12-01 全新机根治（hermes 端实测 exit=2 的真因）：bash 委派只把 MC 当
                #   **位置参数**传（build_setup_command），而 8 个端的 setup 读的是
                #   **BULUOTUO_MEMORY_CENTER** 环境变量（实 grep：antigravity/doubaowork/hermes/
                #   lobsterai/qodercn/qoderdesktop/qwen/zcode），只有 lobsterai/zwork 解析位置参数
                #   ——两套契约不相交 ⇒ 端 setup 只能回落"扫 HOME 找含『开发工具』的目录"，
                #   全新机（隔离 HOME）扫不到即 exit=2「未找到记忆中心」。作者机上这一腿是
                #   **宿主存量兜出来的假绿**。改法取端中立一侧：委派时同时导出该 env，
                #   ⛔不给每个端各补一份位置参数解析（那才是八本账）。
                if mc_arg:
                    _env["BULUOTUO_MEMORY_CENTER"] = mc_arg
                # bash 端保持 MC 位置参数 + --dry-run；PowerShell 端由 build_setup_command
                # 翻译为 -MemoryCenter / -DryRun，避免把 bash 契约硬套到 Windows。
                if _dry_run:
                    _env["DRY"] = "1"
                print(f"ℹ️ 委派端部署入口 {entry}（{_setup_runtime}·install_entries/install_entry 单一真源·条文13）")
                # ⚠️ 2026-11-01 D8 顺序根治：端 setup 写的注册面里，钩子命令路径择优查的是
                #   「①<CFG>/hooks/<name>＝端上副本 ②<MC>/脚本中心/**/<name>＝作者态」⇒
                #   委派时 <CFG>/hooks/ 还空（② 钩子部署在其后）⇒ 择优**回落 MC 路径**
                #   ⇒ 注册面命令指向 MC 而非端上副本 ⇒ 与安装器部署面不一致
                #   ⇒ 升级三态判定/内容指纹基线对不上（D8·判据面≠落点面同族）。
                #   修法=委派前先部署钩子副本（幂等·钩子段会再跑一次·内容同源）。
                if not _skip_hooks:
                    # ⚠️ MC_PATH 全局提前落（⛔原在 argparse 之后才赋值⇒此处调 deploy_hooks 会 NameError）：
                    #   deploy_hooks 内部读 MC_PATH（骨架模板/占位符替换）⇒ 委派前调用必须先有值。
                    #   用 globals() 赋值避开「global 声明前赋值」SyntaxError；⛔空 MC 不预部署。
                    if _plat_args.mc:
                        globals()["MC_PATH"] = _plat_args.mc.rstrip("/")
                    _pre_dep, _pre_missing = deploy_hooks("--dry-run" in sys.argv)
                    if _pre_missing:
                        print("   !! 包内缺失（应报缺陷）：%s" % ", ".join(_pre_missing))
                try:
                    rc = _sp.run(_sp_cmd, env=_env).returncode
                except OSError as e:
                    # ⚠️ 2026-11-01 同族崩全局根治：端 setup 以 `bash <setup.sh>` 委派·
                    #    目标机无 bash 时（Windows 无 git-bash/WSL）subprocess 抛 FileNotFoundError
                    #    ⇒ 未捕获 ⇒ 整个安装中止＝半装（公共资产也没落）。
                    #    修法=起不来即按「端接入未完成」降级不阻塞（沿用本段既有 rc≠0 语义·
                    #    ⛔不谎称端接入已完成·显形告警）。
                    rc = 127
                    print(f"❌ 端 setup({entry}) 无法启动（{e}）——本端委派需 {_setup_runtime} 运行时"
                          f"·端接入未完成（降级不阻塞·公共资产继续部署）")
                if rc == 3:
                    # 端 setup 退出码 3 = 文件已全量落盘·仅「待手动收尾项」(受限的 launchd 注册)未完成
                    # → 降级不阻塞(条文16)：记入 _pending_manual，继续装公共资产（⛔不整体中止）
                    _pending_manual.append(
                        "%s 端 %s：规则/分身核/patrol 脚本已落盘·仅「%s」注册待手动收尾"
                        "（按上方命令在系统终端执行）" % (_plat_args.platform, entry, mech))
                    print("   ⚠️ 端 setup(%s) 退出码 3：文件已全量落盘·仅 %s 注册待手动收尾"
                          "（降级不阻塞·公共资产继续部署）" % (entry, mech))
                elif rc not in (0, None):
                    # 2026-09-30 根治：端接入失败**不再中止**公共资产部署（降级不阻塞·对齐 rc==3 先例）。
                    # 公共资产（脚本中心/分身套件/规则层）与端接入解耦——端 setup 失败时仍落盘，
                    # 收尾以非零码显式上报（⛔非假绿：失败进 _pending_manual + 末尾 return 非零）。
                    _delegate_fail = rc
                    _pending_manual.append(
                        "%s 端 %s：退出码 %d·端接入未完成（公共资产继续部署·请在 %s 端真机复核）"
                        % (_plat_args.platform, entry, rc, _plat_args.platform))
                    print(f"   ❌ 端 setup({entry}) 退出码 {rc}·端接入未完成（降级不阻塞·公共资产继续部署·需在 {_plat_args.platform} 端复核）")
                    # C30遗留③裁决(2026-10-16·用户令按愿景最优解)：维持"解耦部署"设计（公共资产
                    #   与端接入正交·部分成功优于全失败），强化出口告知——误指目录的用户须看得见撤回路。
                    print(f"   ↳ 若本目录系误指：公共资产已落在 {mc_arg or '<MC>'}，可用包根 rollback.sh 撤回本次写入后重跑（端拒≠MC合法，两问分开核）")
                # 委派成功 ≠ 全装完——继续走下面的公共资产部署（①/①a/①b）
            else:
                print(f"⚠️ 本端({_plat_args.platform})未找到端部署入口 {entry}，且 capability 未声明 setup_dispatch: manual——端适配面不完整，请核对该端 adapter")

        else:
            # F3（2026-10-17）：本 else 配对的是「platform != workbuddy」——是 **WB 分支**
            # （WB 无独立 setup 入口·能力内建安装器本体），原文案"查询模式"在真实 WB 安装时
            # 也打印=误导。查询模式的判定在下方 _QUERY_MODE。
            if not _QUERY_MODE:
                print("ℹ️ WorkBuddy 端：无独立 setup 入口（端能力内建安装器本体·直接部署）")
    # ── 端自定义安装后喊话（2026-10-03·修：原挂在 `platform != "workbuddy"` 分支内
    #    ⇒ **WorkBuddy 端永远走不到这里·自己的 post_install_message 永远不打印**。
    #    根因：当日把喊话从 hooks_event 分支移出时，落点连同整个块一起留在了非 WB 分支内。
    #    ⛔ 端中立：任何端声明了 post_install_message 都要在安装终端呈现（WB 端尤其——
    #    它的自定义指令是「设置框字段」形态，用户看不到就等于没装）。
    _cap_for_msg = cap if _plat_args.platform != "workbuddy" else load_capability(
        os.path.join(PKG, "adapters", "workbuddy", "capability.yaml"))
    _msg = _cap_for_msg.get("post_install_message")
    if _msg and not _QUERY_MODE:  # F3：--list/--verify 只读查询真跳过喊话（旧版无条件打印）
        print()
        print(_msg)
    # ─── 以下为 WorkBuddy/有hook端的原有逻辑（HOOKS_ROOT/SETTINGS 已按需覆盖）───
    global MC_PATH
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("mc", nargs="?", help="记忆共享中心绝对路径")
    ap.add_argument("--dry-run", action="store_true", help="只报告不写盘")
    ap.add_argument("--list", action="store_true", help="只打印钩子总表")
    ap.add_argument("--deploy-skills", action="store_true",
                  help="程序化部署 Skill 面（逐件复制+占位符本地化+覆盖前损失清单）·2026-10-11 批次8")
    ap.add_argument("--verify", action="store_true", help="核对已装态（文件落盘 + 已注册；带 MC 路径时再核规则数据）")
    ap.add_argument("--gate", action="store_true",
                    help="发版前置门禁（用户令·2026-10-03）：端适配 100%% 才放行打包——调 platform_adaptation_check.py --gate")
    ap.add_argument("--sweep-ghost", nargs="?", const="", default=None, metavar="HOME",
                    help="只跑装后幽灵目录清扫（tiger① 存量根治·真机验证用）：扫描 HOME 根与 MC 根的字面 [记忆共享中心] 目录并移动到 .install/ghost-sweep 备份（⛔不删除）")
    a = ap.parse_args()
    if getattr(a, "deploy_skills", False):
        _mc0 = a.mc or MC_PATH
        _d, _s, _l = deploy_skills(os.path.expanduser(str(_mc0)), dry=a.dry_run)
        print("④ Skill 面程序化部署：落位 %d 件 · 幂等跳过 %d 件 · 本机改动待覆盖 %d 件" % (_d, _s, _l))
        # P11 根治（2026-10-19）：端 setup.sh 委派的 [4/5] 建链跑在④落位之前（时序倒置恒 0/10 却 rc=0）
        # ⇒ 落位后对有 setup.sh 的端触发 --relink-skills 复链巡检；不足 10 判非零，⛔ rc=0 收场
        if not a.dry_run and _plat_args.platform not in (None, "", "workbuddy"):
            _relink_entry = resolve_install_entry(cap)
            if cap.get("relink_skills") is True and _relink_entry.lower().endswith(".sh"):
                _sh = os.path.join(PKG, "adapters", str(_plat_args.platform), _relink_entry)
                if os.path.isfile(_sh):
                    import subprocess as _sp2
                    # F5（审查 2026-10-19）：委派三件套=expanduser + 隔离 cfg_root env + 链内标志，
                    # 与 L2618 沙箱污染铁律同口径；缺 BLT_INSTALL_CHAIN 会把合法中途态误判硬拒。
                    _env2 = dict(os.environ)
                    _env2["BLT_INSTALL_CHAIN"] = "1"
                    if _CFG_ROOT_ABS:
                        _env2["DOENGLINGZ_CONFIG_DIR"] = _CFG_ROOT_ABS
                        _env2["QODERCN_HOME"] = _CFG_ROOT_ABS
                    _rr = _sp2.run(["bash", _sh, os.path.expanduser(str(_mc0)), "--relink-skills"], env=_env2)
                    if _rr.returncode != 0:
                        print("!! Skill 复链巡检失败（rc=%d）：落位后软链必须 10/10 在位（P11）" % _rr.returncode)
                        sys.exit(1)
                    print("✅ Skill 复链巡检通过（落位后 [4/5] 重跑·10 链在位）")
                else:
                    print("!! relink_skills=true 但 setup.sh 不可达：%s" % _sh)
                    sys.exit(1)
            else:
                print("ℹ️ 本端未声明可用的 relink_skills/setup.sh，跳过复链巡检（能力声明·非静默）")
        sys.exit(0)

    if a.verify:
        return verify_deployed(a.mc, hooks_root=HOOKS_ROOT, settings_path=SETTINGS)

    if a.gate:
        return gate_check(_plat_args.platform)

    if getattr(a, "sweep_ghost", None) is not None:
        _home = os.path.expanduser(a.sweep_ghost or "~")
        _mc = os.path.expanduser(a.mc or "") or _home
        return _sweep_ghost_mc(mc=_mc, home=_home, dry=a.dry_run)

    if a.list:
        print("%-18s %-8s %-28s %s" % ("事件", "落位", "主件", "依赖"))
        for ev, loc, sd, main, deps in ROSTER:
            print("%-18s %-8s %-28s %s" % (ev, "hooks/"+loc if loc != "." else "hooks", main, " ".join(deps) or "-"))
        print("\n共 %d 个钩子（事件分布：%s）" % (
            len(ROSTER),
            ", ".join("%s=%d" % (e, sum(1 for r in ROSTER if r[0] == e))
                      for e in dict.fromkeys(r[0] for r in ROSTER))))
        return 0

    MC_PATH = (a.mc or "").rstrip("/")
    if not MC_PATH:
        print("用法：python3 install_scripts.py \"<记忆共享中心绝对路径>\"  [--dry-run]")
        return 2
    if not os.path.isabs(MC_PATH):
        print("!! 记忆共享中心必须是绝对路径：%s" % MC_PATH)
        return 2

    # 写前探测硬闸（2026-10-21·Win安全策略拦截案·详见 _mc_write_probe 文档串）
    #   查询面(--verify/--list/--gate)已在上方提前 return，到此处=安装/升级模式；
    #   dry-run 不写盘故跳过探测（保持「只报告不写」语义零污染）。
    if not a.dry_run:
        _prc = _mc_write_probe(MC_PATH)
        if _prc:
            return _prc

    tag = "[dry-run] " if a.dry_run else ""
    print("%s记忆共享中心 = %s" % (tag, MC_PATH))

    # ─── 🔴 安装前端体检报告（2026-10-03·条文20/21）：检测端之后、部署之前 ───
    # 扫描已有资产→输出新/老/跨端用户身份+缺失清单+端能力+建议操作
    # 查询模式（--verify/--list）跳过体检（那是查询面不是安装面）
    # 2026-10-08 zwork 形态修正（D3 验收轮）：平台托管型五系统文件=端自有实体（条文48），
    # ⛔按 _CFG_ROOT_ABS（WB 落点）拼检=判据面与落点面不相交（沙盒实测 0/4 假红·verdict 仍 ok
    # 但【已有资产】四红误导端 AI 判用户身份）。传 None→函数内回落 mc+platform 锚点通道。
    _health_cfg_root = None if _plat_args.platform == "zwork" else _CFG_ROOT_ABS
    _health = pre_install_health_check(
        MC_PATH, _plat_args.platform,
        cap=locals().get("cap"),
        cfg_root=_health_cfg_root,
        dry=a.dry_run,
    )

    # 知识库骨架（2026-10-06 E2E⑤ record_card_trigger 末层归因）：`knowledge` 键消费面要求
    #   安装器写 runtime_paths 时目录存在（exists_check 跳缺目录 ⇒ 键缺=端用户 PathKeyMissing）；
    #   空目录=端侧 sucair/立场卡合法写入落点·⛔个人数据不入（P-2 投影边界）
    if not a.dry_run:
        os.makedirs(os.path.join(MC_PATH, "知识库"), exist_ok=True)
        # 检索源骨架（2026-11-29 Trae CN 根治）：此前五目录只由豆包 adapter [5c/8] 建，
        #   其它端只得到空的知识库根 ⇒ 用户把卡放进 AI学习库 都可能因目录不存在而落空，
        #   search_kb 布局探测拿不到端用户态 ⇒ 0 候选「检索源不可达」。端中立，装完即有。
        for _kb_sub in ("知识池", "读书笔记", "概念卡", "AI学习库", "蓝图索引卡"):
            os.makedirs(os.path.join(MC_PATH, "知识库", _kb_sub), exist_ok=True)
        os.makedirs(os.path.join(MC_PATH, "成长箱", "learnings"), exist_ok=True)
        # 检索源落位件（2026-11-29 哑资产根治）：骨架只是空目录，端用户装完面对的是
        #   「库在哪、卡怎么放、检索怎么跑」三问全无答案 ⇒ 与豆包 adapter [5c/8] 同形的
        #   两件资产在此端中立落位（⛔ 此前只有豆包端有，其余 10 端装完是纯空壳）。
        #   ① 放卡说明 → <MC>/知识库/README-往这里放卡.md（告知型资产·承 C0347 触点全覆盖）
        #   ② 示例卡   → <MC>/知识库/AI学习库/立场卡#S000-…md（装完首次检索可当场见命中·
        #      它自述要解决的正是「0 候选」与「引擎坏了」长得一样这件事）
        # ⛔ 不覆盖用户既有同名件（用户可能改过/删过），与脚本中心老用户资产一律不动同例。
        _kb_seed_src = os.path.join(PKG, "references", "知识联邦种子卡")
        _kb_seed_readme = os.path.join(_kb_seed_src, "README-往这里放卡.md")
        _kb_root_dst = os.path.join(MC_PATH, "知识库")
        if os.path.isfile(_kb_seed_readme):
            _kb_rd_dst = os.path.join(_kb_root_dst, "README-往这里放卡.md")
            if not os.path.exists(_kb_rd_dst):
                shutil.copy2(_kb_seed_readme, _kb_rd_dst)
        for _seed_name in sorted(os.listdir(_kb_seed_src)) if os.path.isdir(_kb_seed_src) else []:
            if _seed_name == "README-往这里放卡.md" or not _seed_name.endswith(".md"):
                continue
            _seed_dst = os.path.join(_kb_root_dst, "AI学习库", _seed_name)
            if not os.path.exists(_seed_dst):
                shutil.copy2(os.path.join(_kb_seed_src, _seed_name), _seed_dst)
    n_center = deploy_script_center(MC_PATH, a.dry_run)
    _sc_dst = os.path.join(MC_PATH, "脚本中心")
    _sc_landed = sum(len(fs) for _r, _d, fs in os.walk(_sc_dst)) if os.path.isdir(_sc_dst) else 0
    print("%s① 脚本中心：清单 %d 条·落盘 %d 件 → %s/脚本中心/（知识联邦引擎独立部署 → %s/脚本中心/知识联邦引擎/）"
          % (tag, n_center, _sc_landed, MC_PATH, MC_PATH))
    # 2026-10-07 冲突显形化收口：deploy_script_center 检测到同名异内容时写 _PKG_CONFLICTS，
    #   此处决定是否中止安装。
    #   ⚠️ 本轮**只报告不阻断**——理由：现包存量 52 处冲突（27 处 scripts 侧受 manifest 管、
    #   25 处两侧均未受管·真源待定），开阻断会让**所有端用户立刻装不上**，
    #   那是把「拿到旧版」换成「装不上」·负担更大。
    #   ⇒ 分两步：①先恢复装机可用（本行只报）②存量清完后由 _BLUOLUO_PKG_CONFLICT_STRICT 切硬阻断。
    #   开关真源=环境变量 _BLUOLUO_PKG_CONFLICT_STRICT（2026-10-07 清账完成·默认开·=0 显式关）。
    #   留此开关而非删代码：⛔ 阻断机制必须先于存量清理存在，否则清完账又会被下一个副本破功。
    if _PKG_CONFLICTS:
        _strict = os.environ.get("_BLUOLUO_PKG_CONFLICT_STRICT", "1") == "1"
        if _strict and not a.dry_run:
            print("!! 安装中止：脚本中心存在 %d 处同名异内容冲突（见上）。" % len(_PKG_CONFLICTS))
            print("!! 端用户装到未声明的版本比装不上更坏 —— 请先清副本或补 manifest 登记。")
            sys.exit(1)
        print("ℹ️ 冲突阻断已被环境变量显式关闭（_BLUOLUO_PKG_CONFLICT_STRICT=0）·存量 %d 处仅报告"
              % len(_PKG_CONFLICTS))
    # 脚本中心真源唯一·各端调用方式告知（2026-10-03·条文13）
    if _skip_hooks:
        print("   ℹ️ 脚本中心真源在 %s/脚本中心/·本端无 hook 机制·守卫靠端专属Skill内嵌校验实现（非独立hook进程）·脚本可手动调用" % MC_PATH)
    else:
        print("   ℹ️ 脚本中心真源在 %s/脚本中心/·钩子已注册指向真源（不复制副本）" % MC_PATH)

    n_dt = deploy_digital_twin(MC_PATH, a.dry_run)
    print("%s①a 数字分身套件：%d 件 → %s/数字分身/{%s}/"
          % (tag, n_dt, MC_PATH, ",".join(DT_SUITE.keys())))
    for _bs in bootstrap_runtime_state(MC_PATH, a.dry_run):
        print("   %s①a+ 运行落点自举：%s" % (tag, _bs))
    print("   %s①a++ 端规则投影：%s" % (tag, install_end_rules(a.dry_run)))

    # v2.2.44（2026-12-24·WB 2.2.43 升级实测反馈#1 阻断级根治）：WorkBuddy 主流程此前
    #   ⛔没有 Skill 面部署腿——deploy_skills 只在 `--deploy-skills` 显式分支与非 WB 端
    #   setup 委派前被调 ⇒ WB 主命令跑完 rc=0 而 <MC>/技能配置 可整面为空（隔离实测 2.2.43：
    #   0 件落位·--verify 还全绿）⇒ 升级用户的新 Skill（yearring）/新增件
    #   （daily-buddy/scripts/container_contract.py）落不了地。此处接上同一腿（幂等）。
    if _plat_args.platform == "workbuddy":
        _skd, _sks, _skl = deploy_skills(MC_PATH, dry=a.dry_run)
        print("%s④ Skill 面程序化部署：落位 %d 件 · 幂等跳过 %d 件 · 本机改动待覆盖 %d 件"
              % (tag, _skd, _sks, _skl))

    rd = install_rule_data(MC_PATH, a.dry_run)
    rf = install_rule_files(MC_PATH, a.dry_run)
    # 装后清扫（tiger① 存量根治·2026-10-20）：字面 `[记忆共享中心]` 幽灵目录 → 移入备份（⛔不删除）
    _sweep_ghost_mc(mc=MC_PATH, home=os.path.expanduser("~"), dry=a.dry_run)
    _st = {"CREATED": "新建", "UPDATED": "更新", "UNCHANGED": "无变化",
           "CONFLICT": "⚠️冲突", "MERGE_ERROR": "❌硬失败",
           "PRECHECK_SKIP": "⚠️号位预检·未写"}
    n_conflict = n_err = 0
    # ── 运行路径声明（插件/脚本的唯一取路径入口）──────────────────
    # 🔴 **cap 必须在这里可及**（2026-10-02 dry-run 抓出）：
    #   上一阶段遗留 `a.cap`（argparse 里**从来没有** --cap 这个参数）
    #   ⇒ Namespace 无该属性 ⇒ write_runtime_paths 抛 AttributeError
    #   ⇒ 该异常被外层 try 吞成"[runtime_paths] ❌"，**降级不阻塞**
    #   ⇒ 用户看到的是"路径声明没生成"，但安装继续往下跑（假绿）。
    #   修法：用主流程已加载的 `cap`（L973 `cap = load_capability(...)`），
    #   并在 workbuddy 分支显式兜 None——⛔ 不再用不存在的 argparse 属性。
    try:
        rpd, rpw = write_runtime_paths(
            MC_PATH, locals().get("cap"), cfg_root=_CFG_ROOT_ABS, dry=a.dry_run)
        print("[runtime_paths] %s（%d 键）" % (rpw or "(dry-run)", len(rpd)))
    except Exception as e:
        print("[runtime_paths] ❌ %s" % e)
        n_err += 1
    # ── 路径覆盖层：把作者态常量改成本机实况（防"指向不存在处却不报错"）──
    try:
        # 🔴 **返回值是二元组 (table, written_path)**（2026-10-02 修）：
        #   旧版 `ovl_written = write_path_override(...)` 把整个 tuple
        #   交给 `"%s" % (ovl_written or ...)` ⇒ TypeError:
        #   not all arguments converted during string formatting
        #   ⇒ 被 except 吞成"[path_overlay] ❌"，而**函数其实成功了**——
        #   报错的是调用方。这是"异常信息指向错误对象"的实例：
        #   看 `[path_overlay] ❌` 会误判成"覆盖层生成失败"，实际它已在盘上。
        _ovl_table, _ovl_path = write_path_override(
            cfg_root=_CFG_ROOT_ABS, dry=a.dry_run, mc=MC_PATH)
        print("[path_overlay] %s" % (_ovl_path or "(dry-run · 表已算 %d 项)"
                                      % len(_ovl_table)))
    except Exception as e:
        print("[path_overlay] ❌ %s" % e)
        if os.environ.get("BULUOTUO_TRACEBACK"):
            import traceback as _tb
            _tb.print_exc()
        n_err += 1
    # 断章增量状态逐项排印（C7：冲突/硬失败必须让用户看见，⛔ 不静默吞）
    _st = {"CREATED": "新建", "UPDATED": "更新", "UNCHANGED": "无变化",
           "CONFLICT": "⚠️冲突", "MERGE_ERROR": "❌硬失败",
           "PRECHECK_SKIP": "⚠️号位预检·未写"}
    n_conflict = n_err = 0
    for _name, _stt, _msg in rf:
        print("   · %s：%s" % (_name, _st.get(_stt, _stt)))
        if _stt == "CONFLICT":
            n_conflict += 1
            print("     └ %s（你的文件未被改动·请人工裁决）" % _msg)
        elif _stt == "MERGE_ERROR":
            n_err += 1
            print("     └ %s" % _msg)
        elif _stt == "PRECHECK_SKIP":
            n_conflict += 1
            print("     └ %s（你的文件未被改动）" % _msg)
    print("%s①b 规则层：触发规格 %s + 三层规则文件 %d 件 → %s/记忆规则/（断章增量·⛔不覆盖你的改动）"
          % (tag, ", ".join(rd) if rd else "（包内无）", len(rf), MC_PATH))
    if n_conflict or n_err:
        print("   ⚠️ 规则层：%d 项冲突 · %d 项硬失败 —— 用户文件均未被覆盖（写入件才有备份："
              "记忆琥珀/安装前备份/；纯冲突=零写入·原文即在盘上）" % (n_conflict, n_err))
    if n_conflict:
        # 2026-12-06 端机反馈 N-09（批 B2 导流）：冲突的根因是定制写进了官方标记段内部。
        print("   💡 定制迁移指引：若你的条目写在 `BULUOTUO:BEGIN … END` 标记段内部，每次升级都会冲突；"
              "模板尾部已预留「端侧扩展区（USER-EXTEND:BEGIN）」，把定制迁到该行之后即可永久免合并。")

    if _skip_hooks:
        print("%s②③ 钩子部署/注册：跳过（本端无 hook 事件·端适配承载非标准机制·公共资产已装）" % tag)
    elif _hook_reg_mode == "setup" or _reg_face == "openclaw_plugins":
        # ③ 由端 setup 单点写入（hooks_registration: setup）——防双写/两本账。
        # ② 仍由安装器部署副本（ROSTER + extra_hooks），端 setup 只负责注册文件。
        # ⚠️ 2026-11-01 D5 配套：插件承载型端（openclaw_plugins）的注册面=宿主 openclaw.json 的
        #    plugins.entries/allow（核验面 L1858 同源判据）⇒ 安装器若按标准分支往 openclaw.json
        #    塞 "hooks" 键＝**错面写入宿主配置**（⛔污染·且核验面不认该键）⇒ 同「setup」语义跳过 ③。
        deployed, missing = deploy_hooks(a.dry_run)
        print("%s② 钩子部署：%d 件 → %s/" % (tag, len(deployed), HOOKS_ROOT))
        if missing:
            print("   !! 包内缺失（应报缺陷）：%s" % ", ".join(missing))
        print("%s③ 钩子注册：由端 setup 单点写入（hooks_registration=setup·插件承载型端同语义·安装器跳过）→ %s" % (tag, SETTINGS))
        if not missing:
            write_guard_baseline(deployed, a.dry_run)
            write_hook_fingerprints(deployed, a.dry_run)
        else:
            print("!! 包内缺失在列 → 跳过基线写入（装机器缺陷不算到用户头上·C4-D GIGO闸）")
    else:
        deployed, missing = deploy_hooks(a.dry_run)
        print("%s② 钩子部署：%d 件 → %s/" % (tag, len(deployed), HOOKS_ROOT))
        if missing:
            print("   !! 包内缺失（应报缺陷）：%s" % ", ".join(missing))

        _rh = register_hooks(deployed, a.dry_run)
        if _rh[0] == -1:
            print("!! ③ 注册失败：settings.json 不可用（上方报错）——钩子面未注册，rc 判红（P08 假绿根治）")
            return 1
        added, migrated, skipped = _rh
        if not missing:
            write_guard_baseline(deployed, a.dry_run)
            write_hook_fingerprints(deployed, a.dry_run)  # P12：内容指纹第三层基线
        else:
            print("!! 包内缺失在列 → 跳过基线写入（装机器缺陷不算到用户头上·C4-D GIGO闸）")
        print("%s③ 钩子注册：新增 %d · 迁移纠正 %d · 已存在跳过 %d → %s" % (tag, added, migrated, skipped, SETTINGS))

        # ④装后冒烟（2026-12-24）：注册≠能跑——Windows wrapper 死件类只能真跑抓。
        #   死件不阻断安装（半装好优于装一半），但必须当场显红，禁静默。
        if not missing:
            if os.environ.get("BULUOTUO_SKIP_SMOKE"):
                print("%s④装后冒烟：跳过（BULUOTUO_SKIP_SMOKE=1）" % tag)
            else:
                _n_dead = _smoke_registered_hooks(deployed, a.dry_run)
                if _n_dead:
                    print("⛔ 冒烟发现死件 %d 件——已注册但启动即死，对应功能将静默失效，请勿静默忽略" % _n_dead)
                    print("   （病类样本：反馈件 20261224 title 钩子 Windows wrapper ModuleNotFoundError·零日志）")

    # ★ 二次委派（2026-11-01 D7 顺序根治）：端 setup 第一次跑时 **MC 尚未成型**（公共资产
    #   尚未落盘）⇒ 端指纹自检/分身核组装/模板取件会落空 ⇒ 端面半残（2026-11-01 多端沙箱
    #   实跑实证：doubaowork/hermes 端接入未完成）。
    #   修法=公共资产与② 钩子部署落完后**再委派一次**（端 setup 均幂等·命中即跳过·
    #   二次跑只补 MC 依赖件：分身核/指纹件/模板源）。成功⇒撤销首次的「端接入未完成」判定。
    if (not _QUERY_MODE) and _install_mode and _plat_args.platform not in (None, "", "workbuddy") \
            and alt_setup and os.path.isfile(alt_setup):
        print("%s③ 补跑：端 setup 二次委派（公共资产已落·MC 已成型→端指纹/分身核/模板可取件）" % tag)
        try:
            rc2 = _sp.run(_sp_cmd, env=_env).returncode
        except OSError as _e2:
            rc2 = 127
            print("   ❌ 二次委派无法启动（%s）——首次判定保持" % _e2)
        if rc2 in (0, None):
            _delegate_fail = None
            _pending_manual = [_p for _p in _pending_manual
                               if not _p.startswith("%s 端 %s" % (_plat_args.platform, entry))]
            print("   ✅ 二次委派成功（rc=0）——端接入面已补齐（首次未完成判定撤销）")
        else:
            print("   ❌ 二次委派 rc=%d（首次判定保持·端接入面可能仍残）" % rc2)

    # 旧版用户文件结构迁移：只补托管键/包版本戳，正文与用户内容不动
    try:
        ensure_shadow_frontmatter(MC_PATH, a.dry_run)
        migrate_system_file_versions(MC_PATH, _CFG_ROOT_ABS, _cap_for_msg, a.dry_run)
    except Exception as _migrate_e:
        print("!! 升级迁移失败（未完成部分保留备份）：%r" % _migrate_e)
        return 1

    # 写版本快照（供升级时组件级对比）— dry-run 也打印，不写盘
    write_user_versions(MC_PATH, a.dry_run)

    if a.dry_run:
        print("[dry-run] 跳过部署后自检（未写盘）")
        return 0

    # 自检：登记进 settings.json 的每个钩子 + 依赖件，是否真的在盘上
    # （非 hook 端本就未部署钩子 → 跳过本腿，⛔不把"设计不装"报成缺陷）
    bad = []
    if not _skip_hooks:
        # 2026-10-25 Trae CN 入包：部署后自检口径须与 --verify 一致（条文19 判据与变换一致）——
        #   声明了 hooks_surface.delivered 的端按端交付面核（⛔ 用 ROSTER 全集核＝把 WB 域件
        #   判成本端欠账 ⇒ 装完即假红）。
        _deliv_chk = ((_cap_for_msg or {}).get("hooks_surface") or {}).get("delivered") or []
        if _plat_args.platform not in (None, "", "workbuddy") and _deliv_chk:
            _bases_chk = _landing_bases(MC_PATH)
            for _e in _deliv_chk:
                _fn = _e.get("script", "") if isinstance(_e, dict) else str(_e).strip()
                if not _fn:
                    continue
                if not any(b and os.path.isfile(os.path.join(b, _fn)) for b in _bases_chk):
                    bad.append(_fn)
        else:
            for ev, loc, sd, main, deps in ROSTER:
                dst_dir = HOOKS_ROOT if loc == "." else os.path.join(HOOKS_ROOT, loc)
                for fname in [main] + list(deps):
                    if not os.path.isfile(os.path.join(dst_dir, fname)):
                        bad.append("%s/%s" % (loc, fname) if loc != "." else fname)
    # 自检：数字分身套件是否落盘（Skill 正文引用它们·缺＝端用户跑 Skill 即断）
    for sub, files in DT_SUITE.items():
        sdir = os.path.join(MC_PATH, "数字分身", sub)
        if files is None:
            if not os.path.isdir(sdir):
                bad.append("数字分身/%s/（整目录缺失）" % sub)
            continue
        for name in files:
            if not os.path.isfile(os.path.join(sdir, name)):
                bad.append("数字分身/%s/%s" % (sub, name))
    # 自检：规则层（触发规格 + 三层规则文件）是否就位——缺任一件硬墙都会静默/报错
    for name in RULE_DATA + RULE_FILES:
        if not os.path.isfile(os.path.join(MC_PATH, "记忆规则", name)):
            bad.append("记忆规则/%s" % name)
    if not _skip_hooks:
        try:
            _sig_ok, _sig_line = _hook_signature_reconcile()  # v2.2.38 I（#13）：函数签名对账·缺函数=安装不完整
            if not _sig_ok:
                bad.append("hooks/" + _sig_line)
        except Exception as _e:
            print("⚠️ hook_protocol 签名对账异常（不阻塞自检其余项）：%s" % _e)
    if not route_guard_config_ok(MC_PATH):
        bad.append("脚本中心/route_guard_config.json（缺失或 rules 为空·护栏会 fail-open）")
    if not shadow_frontmatter_ok(MC_PATH):
        bad.append("潜意识层/SHADOW.md（frontmatter 七键缺失或未闭合）")
    # R2 填后语法门禁（2026-10-11 _fill 转义雷根治卡）：被填 .py/.json 编译级复检
    bad.extend(fill_syntax_guard())
    if bad:
        print("!! 部署后自检发现缺失/语法雷 %d 件：%s" % (len(bad), ", ".join(sorted(set(bad)))))
        return 1
    if _skip_hooks:
        print("✅ 部署后自检：脚本中心 + 数字分身套件 + 规则数据全部落盘"
              "（钩子本端不适用·由端适配承载）")
    else:
        print("✅ 部署后自检：%d 个钩子 + 依赖件 + 规则数据全部落盘" % len(ROSTER))

    # ─── 🧩 用户 overlay 应用腿（v2.2.38 H·#7：包内件先落→overlay 后覆盖·单一优先级）───
    try:
        deploy_overlay(MC_PATH, HOOKS_ROOT, a.dry_run)
    except Exception as _e:
        print("⚠️ overlay 应用异常（%s: %s）——不阻塞安装·overlay 件下次安装重应用" % (type(_e).__name__, _e))

    # ─── 🔴 到货回执（装后唯一出口·⛔ 禁手写副本）──────────────────
    # 放在**部署后自检之后**：自检的 `bad` 列表此时已算出，正是回执的原料。
    # ⚠️ dry-run **不写回执**——回执的语义是"到货了"，演练时写它=假到货。
    if a.dry_run:
        print("[dry-run] 跳过安装回执（未写盘·回执语义=到货·演练写它即假到货）")
    else:
        _sidecars_now = _scan_pkg_new_sidecars(MC_PATH)
        if _sidecars_now:
            print("⚠️ sidecar 待人工合并 %d 件（.pkg-new）: %s%s"
                  % (len(_sidecars_now),
                     ", ".join(os.path.basename(x) for x in _sidecars_now[:10]),
                     "…" if len(_sidecars_now) > 10 else ""))
        _rc = _emit_receipt(MC_PATH, _CFG_ROOT_ABS, _plat_args.platform,
                            bad=bad, pending=_pending_manual,
                            conflicts=n_conflict, hard_err=n_err,
                            sidecars=_sidecars_now)
        if _rc != 0:
            print("⚠️ 安装回执生成返回 rc=%d（见上方报错）·⛔ 回执缺失即'装成什么样'不可查" % _rc)
        # ─── 安装完成汇总报告（用户侧表格·从回执JSON派生·2026-10-03）───
        if not a.dry_run:
            print_install_summary(_CFG_ROOT_ABS, _plat_args.platform, health=_health)

    # ─── 待手动收尾项（条文16 降级不阻塞·⛔不静默：显式告知，否则端用户不知道 patrol 未注册）───
    if _pending_manual:
        print()
        print("━━━━━━━━ ⚠️ 待手动收尾项（不影响上面已落盘的功能·降级不阻塞）━━━━━━━━")
        for _it in _pending_manual:
            print("  · %s" % _it)

    # ─── 统一下一步：造你自己的数字分身（全端通用·与端接入机制无关）───
    #   造芯流程所有端一致（单一真源）；端差异只在 adapters 接入，已在上面完成。
    #   🔴 2026-10-03 跨端共享：先检测是否已在其他端造过芯——
    #      已有分身 → 跳过造芯提示，只做端接入；无分身 → 才打印造芯三步。
    ob = os.path.join(MC_PATH, "数字分身", "onboarding")
    dt_root = os.path.join(MC_PATH, "数字分身")   # 正式件落点=生成器默认读的路径（口径对齐 INSTALL.md/k2 SPEC_DEFAULT）
    gen = os.path.join(MC_PATH, "数字分身", "k2-slice-generator")
    if _detect_existing_twin(MC_PATH):
        print()
        print("━━━━━━━━ ✅ 检测到你已有数字分身（人格规格书+切片在位），跳过造芯流程 ━━━━━━━━")
        print("本端只做接入链接。你的分身文件在：%s/数字分身/" % MC_PATH)
        print("  · 人格规格书：%s" % os.path.join(dt_root, "童灵·人格规格书.md"))
        print("  · K2切片：%s" % os.path.join(dt_root, "K2切片蒸馏", "slices"))
        print("  · 入门指南（随时可查）：%s" % os.path.join(ob, "入门指南-通用版.md"))
        print("（各端「怎么接入」由本端适配器承载；分身本体跨端共享，无需重复造芯。）")
        _la = _audit_l3_core_for_installer(MC_PATH)
        if _la.get("show"):
            print()
            print("━━━━━━━━ 🧭 行为规则（L3）按需装载提示（可选建议·不改文件） ━━━━━━━━")
            print("  · 你的行为规则（L3）中尚未按需加载的小节正文约 %.1f KB，其中无专属触发词的条目约 %d 条。" % (
                _la["core_bytes"] / 1024.0, _la["core_no_trig"]))
            print("  · 本次安装未改动你的规格书。如果你想平时只加载精简目录、聊到相关话题再加载对应细则，直接对我说：")
            print("    「%s」" % TIDY_L3_COMMAND_TEXT)
            print("  · 执行前会自动备份规格书并逐字核验规则零丢失，核验不过自动回滚；不想动的小节可点名保留。")
            print("  · 这是可选优化建议不是安装故障，自检（verify）不会把它判为失败。")
    else:
        print()
        print("━━━━━━━━ 下一步：造出你自己的数字分身 ━━━━━━━━")
        print("文件已装齐，但分身的「人格」得你自己造（不套用任何人的现成答案）。全端同一套流程：")
        print("  1) 答题：HEXACO 100 题（性情）+ 33 题 CORE（身份 / 愿景）")
        print("  1b) 计分：把答题页导出的 JSON 交给随包脚本跑（⛔AI 不心算 96 个数·手算必漂）：")
        print("       python3 \"%s\" \"<答题页导出的.json>\""
              % os.path.join(dt_root, "hexaco", "hexaco_selfbuild_scorer.py"))
        print("       （同目录先跑 --selftest 可验计分器完好；退出码 0=可进下一步，1=有直线作答告警，2=作答作废须重测）")
        print("  2) 复制模板→改名→填（模板是「空壳」，生成器只读改名后的正式文件·不认模板名）：")
        print("       源：%s" % os.path.join(ob, "童灵·人格向量-空模板.json"))
        print("       为：%s" % os.path.join(dt_root, "童灵·人格向量.json"))
        print("       源：%s" % os.path.join(ob, "童灵·人格规格书-骨架模板.md"))
        print("       为：%s" % os.path.join(dt_root, "童灵·人格规格书.md"))
        print("       然后和 AI 一起把「为」这两个文件按你自己的资料填实（⛔别在模板原件上填）。")
        print("  3) 跑生成器（确定性产出，不依赖模型发挥）：")
        print("       python3 \"%s\"" % os.path.join(gen, "hexaco_slice_generator.py"))
        print("       python3 \"%s\"" % os.path.join(gen, "k2_slice_generator.py"))
        print("  全程大白话引导 → %s" % os.path.join(ob, "入门指南-通用版.md"))
        print("（各端「怎么接入」由本端适配器承载；上面「造分身」流程所有端一致。）")
    if _delegate_fail is not None:
        print()
        print("❌ 端接入未完成（端 setup 退出码 %d）——公共资产已部署，请按上方 [X]/待收尾项在 %s 端真机复核"
              % (_delegate_fail, _plat_args.platform))
        return _delegate_fail
    return 0


if __name__ == "__main__":
    sys.exit(main())
