#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
finalize_report.py — 周期报告统一收口脚本（接触法防误·T0根治）

对标 finalize_diary.py：不调本脚本=拿不到确认JSON=蒸馏报告写不出来=完整性锁不通过。
模型无关——无论什么 LLM 都无法绕过这个物理约束。

功能（原子化·不可拆分）：
  1. 校验报告文件存在+非空+YAML frontmatter合法
  2. 校验报告模块完整性（月报13模块+审计模块 / 周报11模块）
  3. 校验五容器存在性+必含字段（月报专属，周报跳过）
  4. 生成确认JSON（AI最终输出必须包含此JSON中的确认数据）
  5. stdout 输出 JSON，stderr 输出错误详情

退出码（exit 码族统一·2026-09-11 收口·规范见 dbenv.py docstring）：
  0 = 收口成功
  1 = 报告文件缺失 / 参数错误
  2 = 报告模块不完整
  3 = 五容器文件缺失（月报专属）
  4 = 五容器必含字段缺失（月报专属）
  5 = 悬置判定闸判红（周拍配额未走完／月报§1.6 未逐条回填）——原已使用但⛔在册，本次补登记
      逃生阀两腿同规（2026-12-04 月拍腿接上）：Step W 与 Step 4.6 的 rc=2 支均只认显式
      --skip-suspend，命中则继续收口并把 status=gate-red＋skipped＋rc＋candidates_checked 落确认JSON；
      ⛔ 静默跳过、⛔ 降级回 warn-only；未带阀时 sys.exit 在 Step 5 之前，确认JSON 不生成（实况如实标）
  6 = 悬置判定闸在全部候选路径均未命中（2026-12-04 装机态 fail-open 修新增）：
      装配是无条件平铺，"找不到"＝件被删/改名/装坏 ⇒ 拒收，⛔ 降级为"未安装"继续收口；
      唯一出口＝显式 --skip-suspend（有痕：确认JSON 写 gate_missing＋candidates_checked）
  7 = 悬置判定闸**自身异常退出**（rc∉{0,2}：崩溃/用法错/未登记码）——2026-12-04 复验补严：
      原 Step W 只判 `rc==2`，闸崩了（rc=1）时周报照样 sealed＝把"闸挂了"当"检查通过"；
      现三态：0 放行／2 判红拒收(5)／其余非零 loud 拒收(7)，真实 rc 落确认JSON
      （周拍 suspend_weekly.gate_crash／月拍 containers._suspend_gate.status=gate-crash）
      崩溃支同样只认 --skip-suspend 一个出口（2026-12-04 接上）：带阀则 skipped=true＋rc 整份进JSON
  9 = 环境自检失败（沙箱假 python·与业务码 0-4 无歧义）

用法：
  bash $SKILL_ROOT/scripts/dbbin.sh finalize_report.py --type monthly --month 2026-08
  bash $SKILL_ROOT/scripts/dbbin.sh finalize_report.py --type weekly --week 2026-W35

设计哲学（Poka-Yoke 接触法）：
  AI 的最终输出（蒸馏报告）必须包含本脚本 JSON 中的确认数据（模块校验结果+五容器状态）。
  不调本脚本=拿不到 JSON=蒸馏报告写不出来=完整性锁不通过。
  与 finalize_diary.py 的"不调脚本=拿不到灵感=封口确认块写不出来"完全同构。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8")
    _sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# === 环境自愈（第一性原理根治·Hermes 沙箱 HOME 劫持·与其他脚本同律）===
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbenv
import container_contract as CC

HOME = str(dbenv.HOME)
# 2026-12-06 包面卫生：目录名走转义常量（同 workbuddy_skill_health_guard 先例）
_AI_DIR = "\u4e2a\u4ebaAI\u6863\u6848"
SKILL_ROOT = os.path.join(HOME, _AI_DIR, "技能配置", "daily-buddy")
OBSIDIAN_VAULT = os.path.join(HOME, "[日记仓库]")
GREATEST_ME = os.path.join(HOME, _AI_DIR, "最伟大的我")

# ─── 悬置判定闸取径候选（消费侧单一真源·2026-12-04 装机态 fail-open 修）───────────────
# 病灶：两条腿原先各写死 `<root>/脚本中心/记忆蒸馏/suspend_verdict_gate.py`。作者机成立，
#   装机机**永远不成立**——安装器把 `references/scripts` 全量**平铺**进 `脚本中心/` 根
#   （`install_scripts.py:1287` 的 `dst_root` 平铺三源／`:4436` 唯一调用点不接端能力判定），
#   装机机上 `isfile` 恒 False ⇒ 判据从未被调用、`sys.exit(5)` 永不可达＝执行位接不上＝fail-open。
# ⛔ 候选顺序倒置：作者机 `脚本中心/` 根下存在同名历史镜像（压平落点的旧拷贝），
#   先浅后深＝拿旧版跑判据（假判据比没判据更坏）。故**先深后浅**，且 Step W／Step 4.6
#   两条腿共用本常量，⛔ 各写一份路径（两处取径必漂）。
MEMORY_CENTER_ROOT = os.path.join(HOME, _AI_DIR)
GATE_FILE_NAME = "suspend_verdict_gate.py"


def _declared_center_root():
    """用**现成入口**问出记忆中心根：`runtime_paths.rp("archive_root")`。

    现成链路（⛔ 自拟第二套推导，逐个可回指）：
      · `脚本中心/runtime_paths.py:75/93` 定义 `PathKeyMissing`／`DeclNotFound`，
        `rp(key, *parts, optional=True)` 键缺返回 None（docstring 明令调用方显式处理 None）；
      · `脚本中心/runtime_paths.json` 顶层键 `archive_root` ＝记忆中心根（安装器写，
        作者机现值 `~/<档案根>`）；另有 `script_center` 等键；
      · 声明定位由 `runtime_paths._default_file()` 负责：`BULUOTUO_RUNTIME_PATHS` →
        `DOENGLINGZ_CONFIG_DIR`（两档都认）→ 模块同目录，**已含自定义根场景**；
      · 导入＋guarded 回落惯例照拄 `脚本中心/记忆蒸馏/distillation_scheduler.py:45,52-66`
        （声明缺失时⛔ 让整件不可 import——本件被注入器/钩子装载，import 期抛错＝炸链）。
    返回：解析到的中心根（字符串）；解析不到返回 None（调用方⛔ 拿它当空串用）。
    """
    for _sc in (os.path.join(MEMORY_CENTER_ROOT, "脚本中心"),
                str(Path(__file__).resolve().parents[3] / "脚本中心")):
        if os.path.isdir(_sc) and _sc not in sys.path:
            sys.path.insert(0, _sc)
    try:
        from runtime_paths import rp          # 现成入口
        _v = rp("archive_root", optional=True)
        return os.path.expanduser(_v) if _v else None
    except Exception as _e:                    # DeclNotFound／模块不在等
        print("⚠️ runtime_paths 未能解析中心根（%s）——候选链仅剩默认根两条落点；"
              "若你的记忆中心不在 `%s`，请跑安装器生成 runtime_paths.json（键 archive_root）"
              "或设 BULUOTUO_RUNTIME_PATHS 指向声明文件" % (type(_e).__name__, MEMORY_CENTER_ROOT),
              file=sys.stderr)
        return None


def _gate_candidates():
    """候选链：**默认根深 → 默认根扁平 → 解析根深 → 解析根扁平**（realpath 去重保序）。

    ⛔ 解析根排在默认根之前：作者机 `archive_root` 与默认根同值，但一旦安装器写的声明
      与开发树不同（例如声明指向另一份档案树），前置它会**盖掉开发真源**＝拿别处的件跑判据。
      默认根在前保证作者机照旧命中候选1。
    ⛔ 再加「本件位置反推中心根」这一组候选（2026-12-04 复验回炉删）：派单只授权
      `runtime_paths` 这一个现成入口，反推＝第二套自拟路径推导；且实测有害——作者机上把
      `DB_HOME` 指到临时树时，反推根会命中**真实档案里的闸**，隔离测试因此串味
      （跑出 rc=5 而非 6/7）。用户自救面已由 stderr 自诊断文案覆盖（跑安装器生成
      `runtime_paths.json` 或设 `BULUOTUO_RUNTIME_PATHS`），⛔ 用「串到真盘」换兜底。
      注：`_declared_center_root()` 内部仍按 `__file__` 找 **runtime_paths 模块本体**以便
      import（模块定位≠闸路径候选，不进本链）。
    """
    roots = [MEMORY_CENTER_ROOT]
    _d = _declared_center_root()
    if _d:
        roots.append(_d)
    out = []
    for r in roots:
        # 同一根内**先深后浅**：深＝开发树（记忆蒸馏/），浅＝装机平铺落点
        for sub in (("记忆蒸馏",), ()):
            out.append(os.path.join(r, "脚本中心", *sub, GATE_FILE_NAME))
    seen, uniq = set(), []
    for p in out:
        # 去重按 realpath（macOS /tmp↔/private/tmp 同一目录，⛔ 让失败文案重复列同一路径）
        _k = os.path.realpath(p)
        if _k not in seen:
            seen.add(_k)
            uniq.append(p)
    return uniq


GATE_PATH_CANDIDATES = _gate_candidates()


def resolve_gate_path():
    """按序返回首个存在的判定闸路径；全缺返回 None（调用方须 loud 非零退出，⛔ 静默跳过）。"""
    for _p in GATE_PATH_CANDIDATES:
        if os.path.isfile(_p):
            return _p
    return None


def gate_candidates_echo():
    """把查过的每个候选连同命中态打出来（失败文案必可回指『它到底找了哪儿』）。"""
    return "\n".join("   查过候选%d：%s（isfile=%s）"
                     % (i, p, os.path.isfile(p))
                     for i, p in enumerate(GATE_PATH_CANDIDATES, 1))

# 占位符/假通过标记：单一真源 = container_contract.py（⛔ 本件再写字面量＝漂移，机检见契约 --selftest）
# 病源（2026-12-22 取证）：本行原写一份缺「待生成」的黑名单，与 distill_containers.py:55 同缺，
#   导致月报骨架教 AI 写的「待生成」两把闸都看不见＝2026 五份自画像第6段假通过三个月。

# === 月报模块清单（从 monthly-review-spec.md 提取·必含模块·宽松关键词匹配）===
# 注意：实际月报可能用中文数字编号（一、二、三）或emoji编号（1️⃣、2️⃣），
# 正则匹配核心关键词，不绑定编号格式。
MONTHLY_REQUIRED_MODULES = [
    ("⚓ 北极星对齐", r"北极星对齐"),
    ("高光时刻 & 槽点", r"高光.{0,5}槽点|高光与槽点|高光时刻"),
    ("❖ 日记质量评估", r"日记质量"),
    ("核心概览｜数据真相", r"核心概览"),
    ("时间分配｜精力流向", r"时间分配"),
    ("睡眠健康+能量统计", r"睡眠健康"),
    ("账号进展", r"账号进展"),
    ("阅读与知识体系", r"阅读与知识"),
    ("系统建设", r"系统建设"),
    ("下月风险预警", r"下月风险预警|风险预警"),
    ("下月3件事", r"下月.{0,3}件事|下月3件事|下月三件事"),
    ("伙伴建议", r"伙伴建议"),
]

# 月报审计模块（第1.5/1.6/阅读分析/Skill健康等·必含）
MONTHLY_AUDIT_MODULES = [
    ("📖 阅读分析/知识库健康", r"阅读分析|知识库健康"),
    ("🔧 Skill健康度", r"Skill健康度|技能健康"),
    ("📋 认知画像聚合", r"认知画像|能量预判自画像|决策命中率|灵感重复"),
    ("🌀 悬置显形", r"悬置显形|显形台账"),
    # L5 潜意识层回流（2026-10-02 新增·Hermes 童灵 D3）
    # 为什么加这条：月报已查「睡眠健康」，却不查「睡眠偏差有没有回流 SHADOW」——
    # 门禁查格式不查闭环。实证 2026-09 月报 finalize 16/16 通过，
    # 但 SHADOW「月度蒸馏统计」表停在 2026-07 行（8/9 两个月整段断回流），
    # 且月报自身「层级回流总览」段也无 L5 行（8月有）。断回流与"全通过"同时发生。
    # 本条把「回流」纳入月报终检的必含面 → 漏回流当场红，不靠下一个谁恰好想起来。
    # ⚠️ 判据取「L5/潜意识/SHADOW」三选一宽松匹配：月报正文提一句即过，
    #    但【无】三个字任一出现仍算通过（当月确实无偏差时允许显式声明「无」）。
    ("🧠 L5 潜意识层回流", r"L5|潜意识|SHADOW"),
]

# === 周报模块清单（从 weekly-review-spec.md 提取·必含模块）===
WEEKLY_REQUIRED_MODULES = [
    ("📸 本周快照", r"📸\s*本周快照|本周快照"),
    ("❖ 日记质量评估", r"❖\s*📋?\s*日记质量评估"),
    ("📌 月目标对齐", r"📌\s*月目标对齐"),
    ("🎯 核心概览", r"🎯\s*核心概览"),
    ("1️⃣ 进度追踪", r"1️⃣\s*进度追踪"),
    ("2️⃣ 数据分析", r"2️⃣\s*数据分析"),
    ("3️⃣ 问题与解决方案", r"3️⃣\s*问题与解决方案"),
    ("4️⃣ 90天目标对齐", r"4️⃣\s*90天目标对齐"),
    ("5️⃣ 情景层卡点", r"5️⃣\s*情景层卡点"),
    ("6️⃣ 上周计划完成", r"6️⃣\s*上周计划完成"),
    ("7️⃣ 本周计划+伙伴建议", r"7️⃣\s*本周计划|7️⃣.*伙伴建议"),
]

# === 八容器定义（月报专属）——定义单一真源 = container_contract.py ===
def container_paths(month: str) -> dict:
    """返回八容器定义（5 core + 3 linked）。

    2026-12-22 收口：本函数原先自写五容器字段清单，与 distill_containers.py 的骨架
    各写一份＝两本账（改一边另一边不知道）。现直接投影契约件。
    """
    return CC.containers(month)


# linked 层欠账台账（⛔不落 /tmp——记忆规则：证据须有持久住所）
DEBT_LEDGER = os.path.join(GREATEST_ME, ".容器欠账台账.json")


def _prev_month(month: str) -> str:
    y, m = int(month[:4]), int(month[5:7])
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def read_debt_ledger() -> dict:
    try:
        with open(DEBT_LEDGER, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_debt_ledger(month: str, names: list, core_pending: list = None,
                      note: str = None) -> dict:
    """本月欠账写台账，返回 {升级名单, 台账路径}。

    升级判据（愿景③自主进化·欠账不会永远只显形）：同一 linked 容器在上月台账已挂账，
    本月仍欠 ⇒ 连续两轮 ⇒ 从「显形不阻断」升级为硬闸，由你裁决清账或改契约。
    core_pending 只记账不升级——那是你自己的裁决位，⛔我用超时逼他拍板。
    """
    ledger = read_debt_ledger()
    prior = ledger.get(_prev_month(month), {})
    carried = sorted(set(names) & set(prior.get("linked_debt", [])))
    ledger[month] = {"linked_debt": sorted(names),
                     "core_pending": sorted(core_pending or []),
                     "recorded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    if note:      # 事后补账必须留痕：这行记的是"何时清的"，不是"当月就有"
        ledger[month]["note"] = note
    try:
        with open(DEBT_LEDGER, "w", encoding="utf-8") as f:
            json.dump(ledger, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
        ledger_written = True
    except Exception as e:                       # 台账写不进＝升级判定失去记忆，必须显形
        carried.append(f"⚠️台账写入失败（{e}）——连续两轮判定下轮会失忆")
        ledger_written = False
    return {"escalated": carried, "path": DEBT_LEDGER, "written": ledger_written}


def read_file(path: str) -> str:
    """读取文件内容，不存在则返回空字符串"""
    if not os.path.exists(path):
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def check_yaml_frontmatter(content: str) -> tuple:
    """检查YAML frontmatter是否合法，返回(是否合法, 缺失字段列表)"""
    if not content.startswith("---"):
        return False, ["无YAML frontmatter（文件不以---开头）"]
    m = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not m:
        return False, ["YAML frontmatter格式错误（无闭合---）"]
    yaml_text = m.group(1)
    missing = []
    # 必留字段检查（对齐文件格式规范v2.2.0分层）
    for field in ["type", "date", "summary", "source", "complies_with"]:
        if not re.search(rf"^{field}\s*:", yaml_text, re.MULTILINE):
            missing.append(f"YAML缺必留字段：{field}")
    return len(missing) == 0, missing


def check_modules(content: str, modules: list) -> tuple:
    """检查报告模块是否齐全，返回(通过数, 缺失模块列表)"""
    missing = []
    for name, pattern in modules:
        if not re.search(pattern, content):
            missing.append(name)
    return len(modules) - len(missing), missing


def check_container(container_def: dict, month: str) -> dict:
    """单容器三态判定——判定逻辑单一真源在 container_contract.py。

    本件只补一条契约外的启发式（文件过短＝可能空模板），其余全量委托，
    ⛔ 不再自写占位符扫描/字段循环（原三份重复逻辑＝2026-12-22 假通过病的土壤）。
    """
    out = CC.check_container("", container_def, month)
    state = {"status": out["status"], "missing_fields": out["missing_fields"],
             "file": out["file"], "has_placeholder": out["marker"] == "bad",
             "tier": out["tier"], "note": out.get("note", "")}
    if state["status"] == "incomplete" and state["file"]:
        content = read_file(state["file"])
        if 0 < len(content) < 50:
            state["missing_fields"].append("文件内容过少（可能为空模板）")
    return state


def get_report_path(report_type: str, month: str = None, week: str = None) -> str:
    """根据类型和周期返回报告文件路径"""
    if report_type == "monthly":
        return os.path.join(OBSIDIAN_VAULT, "1-每日计划", "03-月报", f"{month}-月总结.md")
    elif report_type == "weekly":
        return os.path.join(OBSIDIAN_VAULT, "1-每日计划", "02-周报", f"{week}-周报.md")
    return ""


def main():
    # ─── 环境自检（第一性原理根治·沙箱假 python 拒绝空跑·exit 码族统一：环境故障=9）───
    if not dbenv.self_check(verbose=True):
        sys.exit(9)

    parser = argparse.ArgumentParser(description="周期报告统一收口（接触法防误）")
    parser.add_argument("--type", required=True, choices=["monthly", "weekly"],
                        help="报告类型：monthly=月报 / weekly=周报")
    parser.add_argument("--month", help="月份 YYYY-MM（月报必填）")
    parser.add_argument("--week", help="周次 YYYY-WXX（周报必填）")
    parser.add_argument("--skip-containers", action="store_true",
                        help="显式跳过五容器校验（月报专属·有痕跳过·封口块将如实标注）")
    parser.add_argument("--skip-suspend", action="store_true",
                        help="有痕跳过悬置周拍核账闸（周报专属·确认JSON 标 skipped=true·周报「数据异常」行须外露）")
    try:
        args = parser.parse_args()
    except SystemExit as e:
        # --help 的 SystemExit(0) 必须原样放行（v3.52.6·否则 help 被误报为参数错误）
        if e.code == 0:
            raise
        raise SystemExit(1)

    # 参数校验
    if args.type == "monthly" and not args.month:
        print("❌ 参数错误：月报必须提供 --month YYYY-MM", file=sys.stderr)
        sys.exit(1)
    if args.type == "weekly" and not args.week:
        print("❌ 参数错误：周报必须提供 --week YYYY-WXX", file=sys.stderr)
        sys.exit(1)

    period = args.month if args.type == "monthly" else args.week
    report_path = get_report_path(args.type, args.month, args.week)

    # === Step 1: 校验报告文件存在+非空 ===
    if not os.path.exists(report_path):
        print(f"❌ 报告文件不存在: {report_path}", file=sys.stderr)
        print("   请先完成报告生成（第1步），再调用本脚本收口。", file=sys.stderr)
        sys.exit(1)

    report_content = read_file(report_path)
    if len(report_content) < 500:
        print(f"❌ 报告文件内容过少（{len(report_content)}字节），可能为空模板或未完成", file=sys.stderr)
        sys.exit(1)

    # === Step 2: 校验YAML frontmatter ===
    yaml_ok, yaml_missing = check_yaml_frontmatter(report_content)
    if not yaml_ok:
        print("❌ YAML frontmatter校验失败：", file=sys.stderr)
        for m in yaml_missing:
            print(f"   - {m}", file=sys.stderr)
        sys.exit(1)

    # === Step 3: 校验报告模块完整性 ===
    if args.type == "monthly":
        required_modules = MONTHLY_REQUIRED_MODULES + MONTHLY_AUDIT_MODULES
    else:
        required_modules = WEEKLY_REQUIRED_MODULES

    modules_passed, modules_missing = check_modules(report_content, required_modules)
    modules_total = len(required_modules)

    if modules_missing:
        print(f"❌ 报告模块不完整（{modules_passed}/{modules_total}通过），缺失模块：", file=sys.stderr)
        for m in modules_missing:
            print(f"   - {m}", file=sys.stderr)
        print("", file=sys.stderr)
        print("🔄 【自动补全指令】（自主进化·AI可自动执行）：", file=sys.stderr)
        period_flag = "--week" if args.type == "weekly" else "--month"
        print(f"   1. 回溯报告生成步骤，补齐缺失模块：{', '.join(modules_missing)}", file=sys.stderr)
        print(f"   2. 确保报告文件路径：{report_path}", file=sys.stderr)
        print(f"   3. 补齐后重新运行：bash {SKILL_ROOT}/scripts/dbbin.sh finalize_report.py --type {args.type} {period_flag} {period}", file=sys.stderr)
        sys.exit(2)

    # === Step W: 悬置周拍核账闸（周报专属·2026-12-03 新增，判据真源在记忆蒸馏/suspend_verdict_gate.py）===
    # 为什么挂这里（皮叔 2026-12-03 问「周拍清单谁来做、怎么做，是不是放周报环节」）：
    #   上一刀把 --weekly 生成的清单交给 launchd 日志，但那份日志⛔ 消费者，plist 末位又写了
    #   exit 0 把 rc 吞掉 ⇒ #C0145「告警有产生没人读」在我自己刚造的件上复现。
    #   周报是每周一本来就会被产出、且一定会被读的动作，所以：执行者=生成周报的在场端、
    #   拦截者=本收口件、显示位=周报正文。⛔ 再新建一个「每周记得去看日志」的人工义务。
    # 本处只调用＋转译退出码，⛔ 复制判据（防双本账）。
    weekly_gate = None      # ⚠️ 本段在 result 定义（见下方 500+ 行）之前执行，⛔ 直接写 result
    if args.type == "weekly":
        gate_w = resolve_gate_path()      # 两条腿共用 GATE_PATH_CANDIDATES（⛔ 在此另写路径）
        if gate_w:
            rw = subprocess.run([sys.executable, gate_w, "--verify-weekly"],
                                capture_output=True, text=True)
            weekly_lines = [l for l in rw.stdout.splitlines() if l.startswith("WEEKLY:")]
            # 三态先行建档（rc 一律如实记录，⛔ 只在放行分支记）：崩溃分支也要能在 JSON 里回指
            weekly_gate = {"rc": rw.returncode,
                           "skipped": bool(getattr(args, "skip_suspend", False)),
                           "scope": next((l for l in weekly_lines if "SCOPE" in l), "")}
            if rw.returncode == 2:
                print("❌ 悬置周拍配额未走完——本拍清单存在未表态条目，拒收周报：", file=sys.stderr)
                for l in weekly_lines[:14]:
                    print(f"   {l.strip()}", file=sys.stderr)
                print("", file=sys.stderr)
                print("🔄 【自动补全指令】：", file=sys.stderr)
                print("   1. 打开清单：档案根/自定义层/待完成工作/悬置周拍-高优先表态清单.md",
                      file=sys.stderr)
                print("   2. 对未表态的每条按 §1.6 R 码表态（R1 转<容器>+依据<指针>／R2 待<具体条件>（判定日…）"
                      "／R3 误标-已转出／R4 →课题<名>）", file=sys.stderr)
                print(f"   3. 复跑核对：python3 {gate_w} --verify-weekly （rc=0 才继续）", file=sys.stderr)
                print(f"   4. 通过后重新收口：bash {SKILL_ROOT}/scripts/dbbin.sh finalize_report.py "
                      f"--type weekly --week {period}", file=sys.stderr)
                print("   ⚠️ 逃生阀：本周确实无法清（如条数多寡失衡）时显式带 --skip-suspend 有痕跳过，"
                      "⛔ 静默放行；跳过理由进确认JSON 并在周报「数据异常」行外露", file=sys.stderr)
                if not args.skip_suspend:
                    sys.exit(5)
                print("⚠️ 已按 --skip-suspend 有痕跳过（确认JSON 内 suspend_weekly.skipped=true）",
                      file=sys.stderr)
            elif rw.returncode != 0:
                # R3 窄口补严（2026-12-04 复验抓出的既有缺陷，与本修同源必修）：原实现是
                #   `if rw.returncode == 2` 白名单＋else 只打信息，于是**闸自己崩了（rc=1 用法错/
                #   异常）时周报照样 sealed**＝把"闸挂了"当"检查通过"（#C0150 恒真判据同族）。
                #   现三态：rc=0 放行／rc=2 拒收 exit(5)／其余非零＝闸异常，loud 拒收 exit(7)，
                #   真实 rc 落 JSON（suspend_weekly.rc＋gate_crash）。⛔ 降级回 warn-only。
                print("❌ 悬置周拍核账闸异常退出（rc=%s）——⛔ 把“闸挂了”当“检查通过”，拒收周报（exit=7）："
                      % rw.returncode, file=sys.stderr)
                print("   闸自身输出（真实报错在此，⛔ 静默吞掉）：", file=sys.stderr)
                for l in ((rw.stdout or "") + (rw.stderr or "")).strip().splitlines()[:10]:
                    print("     " + l[:160], file=sys.stderr)
                print(f"   复现：python3 {gate_w} --verify-weekly ；闸本体的问题归闸件线，⛔ 本件代修。",
                      file=sys.stderr)
                weekly_gate.update({"gate_crash": True,
                                    "note": "判定闸非零异常退出＝拒收（exit=7），rc 已如实落 JSON"})
                if not args.skip_suspend:
                    sys.exit(7)
                print("⚠️ 已按 --skip-suspend 有痕跳过闸异常（确认JSON suspend_weekly.gate_crash=true＋rc=%s）"
                      % rw.returncode, file=sys.stderr)
            else:
                for l in weekly_lines:
                    if "SCOPE" in l or "VERDICT" in l:
                        print(f"ℹ️  [周拍核账] {l.strip()}", file=sys.stderr)
        else:
            # F2 全候选皆缺＝真故障（件被删／改名／装坏），⛔ 再"WARN 后继续"——
            #   那正是装机态 fail-open 的形状：闸没跑而周报照收，rc=5 永不可达。
            #   与刚落地的 CONTAINER_ENUM「读不到即 die」同一律，退出码 6（本件族表内新码，
            #   语义在此文件 docstring 同步登记）。
            print("❌ 悬置判定闸在全部候选路径均未命中——无法核账，拒收周报（exit=6）：", file=sys.stderr)
            print(gate_candidates_echo(), file=sys.stderr)
            print("   依据：装配无条件平铺（install_scripts.py:1287 dst_root 平铺三源／:4436 唯一调用点"
                  "不接端能力判定）⇒ “找不到”只可能是件被删/改名/装坏，⛔ 当“未安装”降级。", file=sys.stderr)
            print("   修法：从真源 `脚本中心/记忆蒸馏/suspend_verdict_gate.py` 恢复该件，"
                  "或确认安装器已把 references/scripts 平铺进 `脚本中心/`。", file=sys.stderr)
            print('   中心根：已按现成入口 `runtime_paths.rp("archive_root")` 解析过一次；'
                  "若你的记忆中心不在默认位置，请跑安装器生成 `runtime_paths.json`（键 `archive_root`），"
                  "或设 `BULUOTUO_RUNTIME_PATHS` 指向该声明文件后重跑本件。", file=sys.stderr)
            print("   逃生阀：确需本周放行时带 --skip-suspend 有痕跳过（跳过理由＋查过的候选全落确认JSON）。",
                  file=sys.stderr)
            if not args.skip_suspend:
                sys.exit(6)
            weekly_gate = {"rc": None,
                           "skipped": True,
                           "gate_missing": True,
                           "candidates_checked": list(GATE_PATH_CANDIDATES),
                           "note": "gate-missing+skip-suspend：判定闸全候选未命中，已显式有痕跳过（非静默）"}
            print("⚠️ 已按 --skip-suspend 有痕跳过（确认JSON suspend_weekly.gate_missing=true＋"
                  "candidates_checked 留痕）", file=sys.stderr)

    # === Step 4: 校验八容器（月报专属·三态判定·真源=container_contract.py）===
    containers_check = {}
    ledger = None
    if args.type == "monthly" and not args.skip_containers:
        containers = container_paths(args.month)
        missing_core = []
        incomplete_core = []
        pending_core = []
        linked_debt = []      # 阻断候选：linked 层没干活（⛔不再静默缺席）
        linked_pending = []   # 合法欠账：等你裁决，带到期日，永不升级为红
        for cname, cdef in containers.items():
            cresult = check_container(cdef, args.month)
            if cname == "自画像" and cresult.get("file"):
                comp = CC.compass_provenance(read_file(cresult["file"]), args.month)
                cresult["compass"] = comp
                if comp["verdict"] == "fake" and cresult["status"] == "pass":
                    cresult["status"] = "fake"
                    cresult["missing_fields"].append("指南针溯源失败：" + comp["detail"])
                elif comp["verdict"] in ("pending", "legacy") and cresult["status"] == "pass":
                    # legacy（生效月前有内容无指针）与 pending 同档：记欠账，⛔算干净通过
                    # 与 container_contract.verify_all 同一口径——两把尺不一致=2026-12-22 自查发现
                    cresult["status"] = "pending"
            containers_check[cname] = cresult
            st = cresult["status"]
            if cdef.get("tier", "core") == "core":
                if st == "missing":
                    missing_core.append(cname)
                elif st in ("incomplete", "fake"):
                    incomplete_core.append(cname)
                elif st == "pending":
                    pending_core.append(cname)
            elif st in ("missing", "incomplete", "fake"):
                linked_debt.append(cname)
            elif st == "pending":
                linked_pending.append(cname)

        def _show_pending(label, names):
            today = datetime.now().strftime("%Y-%m-%d")
            for c in names:
                cr = containers_check[c]
                due = re.search(CC.DUE_PATTERN, read_file(cr.get("file") or ""))
                mark = "🟡"
                tail = "（⛔无到期日=不可追踪）"
                if due:
                    overdue = due.group(1) < today
                    mark = "⚠️逾期" if overdue else "🟡"
                    tail = f"（到期 {due.group(1)}{'·已过' if overdue else ''}）"
                print(f"   {mark} {c}：待你确认欠账{tail}", file=sys.stderr)

        if missing_core:
            print(f"❌ core 容器文件缺失（{len(missing_core)}/5）：", file=sys.stderr)
            for c in missing_core:
                print(f"   - {c}（路径: {containers_check[c]['file']}）", file=sys.stderr)
            print("", file=sys.stderr)
            print("🔄 【自动补全指令】（自主进化·AI可自动执行）：", file=sys.stderr)
            print(f"   1. 调用骨架生成器：bash {SKILL_ROOT}/scripts/dbbin.sh distill_containers.py --generate --month {args.month}", file=sys.stderr)
            print(f"   2. AI填充五个 core 骨架文件中的【待填充】内容（按月报SOP第6.5步6.5.1-6.5.5规范）", file=sys.stderr)
            print(f"   3. 校验完整性：bash {SKILL_ROOT}/scripts/dbbin.sh distill_containers.py --verify --month {args.month}", file=sys.stderr)
            print(f"   4. 校验通过后重新收口：bash {SKILL_ROOT}/scripts/dbbin.sh finalize_report.py --type monthly --month {args.month}", file=sys.stderr)
            sys.exit(3)

        if incomplete_core:
            print(f"❌ core 容器必含字段缺失/含未填或假通过标记（{len(incomplete_core)}/5不完整）：", file=sys.stderr)
            for c in incomplete_core:
                print(f"   - {c}：{containers_check[c]['missing_fields']}", file=sys.stderr)
            comp = containers_check.get("自画像", {}).get("compass")
            if comp and comp["verdict"] != "pass":
                print(f"   - 指南针溯源：{comp['verdict']}｜{comp['detail']}"
                      + (f"｜{comp['upstream']}" if comp.get("upstream") else ""), file=sys.stderr)
            print("", file=sys.stderr)
            print("🔄 【自动补全指令】（自主进化·AI可自动执行）：", file=sys.stderr)
            print(f"   1. 回溯补齐以下容器的缺失字段（⛔「待生成」等同未填，闸已能认出）：", file=sys.stderr)
            for c in incomplete_core:
                print(f"      - {c}：{', '.join(containers_check[c]['missing_fields'])}", file=sys.stderr)
            print(f"   2. 指南针段两种合法形态：`上游：人生版本/{args.month}-<条目>.md` 指向真实已填文件，"
                  f"或 `【待你确认】…到期：YYYY-MM-DD` 显式挂欠账", file=sys.stderr)
            print(f"   3. 校验完整性：bash {SKILL_ROOT}/scripts/dbbin.sh distill_containers.py --verify --month {args.month}", file=sys.stderr)
            print(f"   4. 校验通过后重新收口：bash {SKILL_ROOT}/scripts/dbbin.sh finalize_report.py --type monthly --month {args.month}", file=sys.stderr)
            sys.exit(4)

        # === Step 4.5: linked 三容器欠账显形 + 台账升级（2026-12-22 纳入管道）===
        # 设计：三容器此前既无生产者也无校验者＝管道外的孤儿。一次性硬闸会让历史月报全炸，
        #   故第一轮「显形+记台账」不阻断，连续两轮仍欠 → 升级 exit=4（欠账不许永远只显形）。
        ledger = write_debt_ledger(args.month, linked_debt + linked_pending, pending_core)
        if linked_debt:
            print(f"🟡 linked 容器欠账显形（{len(linked_debt)}/3，本月不阻断）：", file=sys.stderr)
            for c in linked_debt:
                cr = containers_check[c]
                why = "；".join(cr["missing_fields"]) or cr.get("note", "")
                print(f"   - {c}（{cr['status']}）：{why}｜查过路径 {cr['file']}", file=sys.stderr)
            print(f"   补法：bash {SKILL_ROOT}/scripts/dbbin.sh distill_containers.py --generate --month {args.month}"
                  f"（三容器有机械开采器，开采不想象）", file=sys.stderr)
            if ledger["escalated"]:
                print(f"   🔴 连续两轮未清，升级为硬闸：{ledger['escalated']}（台账 {ledger['path']}）", file=sys.stderr)
                print("   处置：清账后重跑，或由你显式改契约（⛔ 删台账蒙混过关＝换个姿势假通过）", file=sys.stderr)
                sys.exit(4)
        if linked_pending:
            print("🟡 linked 容器待你确认（有到期日=合法欠账，⛔不升级为红）：", file=sys.stderr)
            _show_pending("linked", linked_pending)
        if pending_core:
            print("🟡 core 容器待你确认（段内容齐，仅裁决位挂账）：", file=sys.stderr)
            _show_pending("core", pending_core)

        # === Step 4.6: 悬置显形判定回填 + 月报产出物对账（月报SOP第1.6步·物理拦截）===
        # 判据真源=脚本中心/记忆蒸馏/suspend_verdict_gate.py；本处只调用+转译退出码，⛔不复制判据（防双本账）
        gate = resolve_gate_path()        # 与 Step W 同一处常量（⛔ 在此另写路径＝第二本账）
        if gate:
            gr = subprocess.run([sys.executable, gate, "--month", args.month, "--verify"],
                                capture_output=True, text=True)
            if gr.returncode == 2:
                print("❌ 月报SOP第1.6步未逐条回填（悬置显形判定闸 exit=%d）：" % gr.returncode, file=sys.stderr)
                print((gr.stdout + gr.stderr).strip(), file=sys.stderr)
                print("", file=sys.stderr)
                print("🔄 【自动补全指令】（自主进化·AI可自动执行）：", file=sys.stderr)
                print(f"   1. 取回填骨架：python3 {gate} --month {args.month} --generate", file=sys.stderr)
                print("   2. 逐条把 悬置区.md 的 `显形:` 行改成 R1-R4（R2 必须写具体条件+复核日期，空条件仍判红）", file=sys.stderr)
                print(f"   3. 复跑校验直到通过：python3 {gate} --month {args.month} --verify", file=sys.stderr)
                print(f"   4. 通过后重新收口：bash {SKILL_ROOT}/scripts/dbbin.sh finalize_report.py --type monthly --month {args.month}", file=sys.stderr)
                # 逃生阀接上（2026-12-04 源侧小修）：本支原先 `sys.exit(5)` **无出口**，而 Step W 同场景
                #   有阀——两腿同 fail-closed 时，装坏/存量未清的机器月报直接收不了，只能先修件。
                #   与 Step W 同律：显式 --skip-suspend 才放行，且**必落结构化痕迹**（⛔ 静默跳过、
                #   ⛔ 降级回 warn-only）。痕迹字段与已统一的 `_suspend_gate` 同形：
                #   status/skipped/rc/candidates_checked/note（＋file 便于回指件名）。
                print("   ⚠️ 逃生阀：本月确实无法清时显式带 --skip-suspend 有痕跳过，⛔ 静默放行；"
                      "跳过痕迹进确认JSON containers._suspend_gate（status=gate-red＋rc＋查过的候选）",
                      file=sys.stderr)
                if not args.skip_suspend:
                    # ⚠️ 拒收路径在 Step 5 之前退出 ⇒ 确认JSON 不生成，补全指令只到 stderr（可回指实况）
                    sys.exit(5)
                containers_check["_suspend_gate"] = {
                    "status": "gate-red",
                    "file": GATE_FILE_NAME,
                    "skipped": True,
                    "rc": gr.returncode,
                    "candidates_checked": list(GATE_PATH_CANDIDATES),
                    "note": "red+skip-suspend：悬置显形判定闸判红（月报§1.6 未逐条回填），"
                            "已显式有痕跳过（非静默），下月仍须清"}
                print("⚠️ 已按 --skip-suspend 有痕跳过判红（确认JSON containers._suspend_gate."
                      "status=gate-red＋rc=%s）" % gr.returncode, file=sys.stderr)
            elif gr.returncode != 0:
                # R3 三态补严（与 Step W 同律）：原 `!= 0` 一支把"闸崩了"和"回填没做完"混成
                #   同一句话（且都走 exit(5)），非 2 的崩溃码被当成业务判红＝口径错。现拆开：
                #   rc=2＝判红 exit(5)；其余非零＝闸异常 exit(7)，真实 rc 落 JSON 可回指。
                print("❌ 悬置显形判定闸异常退出（rc=%s）——⛔ 把“闸挂了”当“检查通过”，拒收月报（exit=7）："
                      % gr.returncode, file=sys.stderr)
                for _l in ((gr.stdout or "") + (gr.stderr or "")).strip().splitlines()[:10]:
                    print("     " + _l[:160], file=sys.stderr)
                print(f"   复现：python3 {gate} --month {args.month} --verify ；闸本体的问题归闸件线，⛔ 本件代修。",
                      file=sys.stderr)
                containers_check["_suspend_gate"] = {
                    "status": "gate-crash",
                    "file": GATE_FILE_NAME,
                    "skipped": bool(args.skip_suspend),
                    "rc": gr.returncode,
                    "candidates_checked": list(GATE_PATH_CANDIDATES),
                    "note": ("判定闸非零异常退出＝拒收（exit=7），rc 已如实记录（本支在 Step 5 之前退出，"
                             "痕迹只到 stderr）"
                             if not args.skip_suspend else
                             "crash+skip-suspend：判定闸异常退出，已显式有痕放行（非静默），"
                             "rc 落确认JSON 可回指，闸本体问题归闸件线")}
                if not args.skip_suspend:
                    sys.exit(7)
                print("⚠️ 已按 --skip-suspend 有痕跳过闸异常（确认JSON containers._suspend_gate."
                      "status=gate-crash＋skipped=true＋rc=%s）" % gr.returncode, file=sys.stderr)
            # 通过≠无话可说：软警告与口径行必须转译出来，⛔静默吞掉读数（铁律-021⑧c）
            for line in gr.stdout.splitlines():
                if "GATE:WARN" in line or "GATE:SCOPE" in line:
                    print("ℹ️  [1.6闸转译] %s" % line.strip(), file=sys.stderr)
        else:
            # F2/F2b（与 Step W 同律）：全候选皆缺＝真故障 ⇒ loud 非零退出，⛔ WARN 后继续；
            #   逃生阀必须在这一支也接上——否则装机端一旦装坏就彻底锁死月报，无显式出路。
            print("❌ 悬置判定闸在全部候选路径均未命中——无法执行月报§1.6 对账，拒收月报（exit=6）：",
                  file=sys.stderr)
            print(gate_candidates_echo(), file=sys.stderr)
            print("   依据：装配无条件平铺（install_scripts.py:1287 dst_root 平铺三源／:4436 唯一调用点"
                  "不接端能力判定）⇒ “找不到”＝件被删/改名/装坏，⛔ 当“未安装”降级。", file=sys.stderr)
            print("   修法：从真源 `脚本中心/记忆蒸馏/suspend_verdict_gate.py` 恢复该件，"
                  "或确认 references/scripts 已平铺进 `脚本中心/`。", file=sys.stderr)
            print('   中心根：已按现成入口 `runtime_paths.rp("archive_root")` 解析过一次；'
                  "若你的记忆中心不在默认位置，请跑安装器生成 `runtime_paths.json`（键 `archive_root`），"
                  "或设 `BULUOTUO_RUNTIME_PATHS` 指向该声明文件后重跑本件。", file=sys.stderr)
            print("   逃生阀：确需本次放行时带 --skip-suspend 有痕跳过（落确认JSON containers._suspend_gate）。",
                  file=sys.stderr)
            if not args.skip_suspend:
                sys.exit(6)
            # R2（2026-12-04 复验抓出）：确认 JSON 的消费点在 `result["containers_check"]`
            #   推导式里对每个值取 `v["status"]`，只豁免 `_skip` 键——原先这里赋的是**字符串**，
            #   月拍带 --skip-suspend 时直接 TypeError → rc=1（逃生阀反而把月报炸了）。
            #   修法取"对齐结构"而非"给消费点开特例"：落成与五容器同形的 dict，
            #   ⛔ 在消费处加 isinstance 分支（那是把脏数据留在链里，且两腿 JSON 结构会继续分叉）。
            containers_check["_suspend_gate"] = {
                "status": "skipped",
                "file": GATE_FILE_NAME,
                "skipped": True,
                "rc": None,          # 闸没跑成＝无 rc，显式写 None 与两腿同形（⛔ 缺键→读方分不清"没跑"与"没记"）
                "gate_missing": True,
                "candidates_checked": list(GATE_PATH_CANDIDATES),
                "note": "missing-all-candidates+skip-suspend：判定闸全候选未命中，已显式有痕跳过（非静默）"}
            print("⚠️ 已按 --skip-suspend 有痕跳过（确认JSON containers._suspend_gate 记录查过的候选）",
                  file=sys.stderr)

    elif args.type == "monthly" and args.skip_containers:
        containers_check = {"_skip": "显式跳过五容器校验（--skip-containers）"}

    # === Step 5: 生成确认JSON ===
    result = {
        "status": "sealed",
        "type": args.type,
        "period": period,
        "report_path": report_path,
        "report_check": {
            "modules_total": modules_total,
            "modules_passed": modules_passed,
            "yaml_valid": True,
        },
        "sealed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    if args.type == "weekly" and weekly_gate is not None:
        # 周拍核账结果进确认 JSON＝告警的消费端（#C0145 要求「有产生必须有读者」，
        #   上一刀只落 launchd 日志＋exit 0 吞 rc，等于我自己复现了那个病）
        result["suspend_weekly"] = weekly_gate

    if args.type == "monthly":
        # `_suspend_gate` 整份透传（2026-12-04 源侧小修随动）：下面的推导式只取 status/file 两键，
        #   会把逃生阀要求的 skipped/rc/candidates_checked/note **洗掉**——痕迹写了但进不了确认JSON，
        #   等于"有痕"只在源码里成立。⛔ 给消费点开 isinstance 特例（那是在掩盖），改为按键选择性透传。
        result["containers_check"] = {}
        for k, v in containers_check.items():
            if k == "_skip":
                continue
            if k == "_suspend_gate":
                result["containers_check"][k] = dict(v)
            else:
                # 三态判定全量透传（2026-12-22）：原先只留 status/file，把「为什么 fake」
                #   和指南针溯源洗掉＝确认JSON里只剩结论没有依据，你无法抽检。
                result["containers_check"][k] = {
                    "status": v["status"], "file": v.get("file"),
                    "tier": v.get("tier"), "missing_fields": v.get("missing_fields", []),
                    "compass": v.get("compass"),
                }
        if ledger is not None:
            result["linked_debt"] = {"month": args.month,
                                     "ledger": ledger["path"],
                                     "written": ledger["written"],
                                     "escalated": ledger["escalated"]}
        if args.skip_containers:
            result["containers_check"] = {"_skip": "显式跳过五容器校验（--skip-containers）"}

    # stdout 输出 JSON — AI 必须从此处取数据填入蒸馏报告确认块
    print(json.dumps(result, ensure_ascii=False, indent=2))

    # stderr 输出成功摘要
    print(f"✅ {args.type}报告收口成功：{period}", file=sys.stderr)
    print(f"   模块校验：{modules_passed}/{modules_total} 通过", file=sys.stderr)
    if args.type == "monthly" and not args.skip_containers:
        # 计数从判定结果实算（⛔ 写死 5/5——2026-12-22 五份自画像「待生成」期间，
        #   distill_containers 的 `5/5容器完整` 就是被这样写死后照抄进蒸馏中心的）
        _st = {k: v.get("status") for k, v in containers_check.items()
               if v.get("tier") == "core"}
        _lt = {k: v.get("status") for k, v in containers_check.items()
               if v.get("tier") == "linked"}
        _bad = ("missing", "incomplete", "fake")
        print(f"   八容器三态：core ✅{sum(1 for s in _st.values() if s == 'pass')}/5"
              f" 🟡待你裁决{sum(1 for s in _st.values() if s == 'pending')}"
              f"｜linked 🟡欠账显形{sum(1 for s in _lt.values() if s in _bad)}"
              f" 🟡待你裁决{sum(1 for s in _lt.values() if s == 'pending')}"
              f"｜台账 {DEBT_LEDGER}", file=sys.stderr)


if __name__ == "__main__":
    main()
