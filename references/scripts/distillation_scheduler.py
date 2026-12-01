#!/usr/bin/env python3
"""
distillation_scheduler.py — 蒸馏任务调度器（L1机械发现层）
每月1号自动检查蒸馏中心逾期项，生成待做清单，写入蒸馏中心+系统日志。

设计原则（童灵愿景裁决2026-09-03）：
- 机械不可跳过（S014自觉是安慰剂机械是药）
- 幂等（重复运行结果一致）
- 只更新标记区域，不影响其他内容
- 逾期项写入系统日志提醒
- 童灵是调度器不是执行者（PAT-047授权≠流程豁免）——本脚本只发现+提醒，不执行蒸馏

Version: 1.2.0 (2026-10-10 · FU-81 丙方案落地：判定口径第三要素「阈值」上移收口——
                     check_overdue 委托 distill_due_core.classify，到期日当天(days==0)不再计逾期红，
                     根治月初巡检半天结构性假红（10-01实锤·不修则11-01必复现）；core 装载函数化 _load_core）
Version: 1.0.0 (2026-09-03)
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass

import re
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime, date


def _script_center() -> Path:
    for parent in Path(__file__).resolve().parents:
        if parent.name == "脚本中心":
            return parent
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "脚本中心"
        if candidate.is_dir():
            return candidate
    raise RuntimeError("无法定位脚本中心，请先运行安装器生成 runtime_paths 声明")


_SCRIPT_CENTER = _script_center()
if str(_SCRIPT_CENTER) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_CENTER))
from runtime_paths import rp

DISTILLATION_CENTER = Path(rp("archive_root", "记忆蒸馏", "蒸馏中心.md"))
LOG_SCRIPT = Path(rp("skills", "system-logger", "scripts", "append_log_entry.py"))
BANNER_SCRIPT = Path(rp("skills", "system-logger", "scripts", "render_mode_banner.py"))

START_MARKER = "<!-- DISTILLATION-TODO:START -->"
END_MARKER = "<!-- DISTILLATION-TODO:END -->"

# 三套蒸馏的配置（蒸馏中心记录的类型名 → 触发词 → 对应Skill）
DISTILLATION_TYPES = {
    "📊 系统日志蒸馏": {
        "trigger": "启动系统日志月度蒸馏",
        "skill": "system-logger",
        "match": "系统日志蒸馏",
    },
    "📓 日记月报": {
        "trigger": "启动每日伙伴月报",
        "skill": "daily-buddy",
        "match": "日记月报",
    },
    "🧠 成长箱蒸馏": {
        "trigger": "启动成长箱月度蒸馏",
        "skill": "growth-box",
        "match": "成长箱",
    },
    "🔄 统一蒸馏管道": {
        "trigger": "启动蒸馏",
        "skill": "unified-distillation",
        "match": "统一蒸馏管道",
    },
    # 任务C·高频卡→人格切片管道（皮叔 2026-10-13 令「我要打通」）：飞轮第三条腿挂月度节拍
    #   执行体=童灵D3（机械候选清单脚本 kb_slice_candidates.py 待建·首拍前落）+你逐卡终审
    #   ⛔不新建调度件——寄生本调度器月拍（S030 机制重构非镀金）
    # 资产体检·月拍（皮叔 2026-10-21 四步案步骤3·寄生本调度器，⛔不新建调度件·同🧬先例）
    #   执行体=clock-loop Phase X-AST（v4.19.0上线·四维度谓词表见 kb-checkup.md 第五节）
    "🔍 资产体检": {
        "trigger": "loop 资产体检",
        "skill": "clock-loop",
        "match": "资产体检",
    },
    # 卡库体检·月拍（2026-10-21 MemHub评估线派生·寄生本调度器⛔不新建launchd·闭合C-091死数据）
    #   执行体=童灵D3 跑 kb_card_stats.py + task_card_scatter.py 出僵尸/热卡候选+散落度触发判定→你定归档/施工
    #   （task_card_scatter=2026-10-21 R7分支B接线·你绿字「接」·真源 知识联邦引擎/scripts/·只读报表件）
    "🗂️ 卡库体检": {
        "trigger": "卡库体检",
        "skill": "童灵D3（跑 kb_card_stats.py + task_card_scatter.py·僵尸/热卡候选+散落度双条件触发判定→你定归档/是否起聚合施工窗）",
        "match": "卡库体检",
    },
    "🧬 切片管道复检": {
        "trigger": "启动切片管道复检",
        "skill": "童灵D3+你终审（切片候选/衰减出册）",
        "match": "切片管道复检",
    },
}


_core_cache = None


def _load_core():
    """装载 distill_due_core（FU-81 丙方案落地 2026-10-10：取行+阈值两消费处共用·单模块实例）。

    🔴 2026-10-03 位置根治（triwich L2 裁决落地）：core 随 awaken Skill 分发到
       $MC/技能配置/awaken-memory-system/scripts/（INSTALL.md:420-421 实测落点）·
       ⛔ 原作者侧绝对路径指向开发资产、不入包 ⇒ 端用户必崩。
       launchd 经软链执行时 __file__.resolve() 落在 $MC/脚本中心/ ⇒ 候选1（数字分身相对路径）不命中，
       由候选2 home 形态兜底命中·两候选指向同一实体文件。找不到即 FAIL，绝不静默跳过。
    """
    global _core_cache
    if _core_cache is not None:
        return _core_cache
    import importlib.util
    _here = Path(__file__).resolve()
    _cands = [
        _here.parents[2] / "技能配置" / "awaken-memory-system" / "scripts" / "distill_due_core.py",
        Path(rp("skills", "awaken-memory-system", "scripts", "distill_due_core.py")),
    ]
    _p = next((c for c in _cands if c.exists()), None)
    if _p is None:
        raise FileNotFoundError(
            "蒸馏判定公共口径模块未找到，候选路径: " + " | ".join(str(c) for c in _cands)
            + " —— 端用户请先安装 awaken-memory-system Skill"
        )
    _spec = importlib.util.spec_from_file_location("distill_due_core", _p)
    _core = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_core)
    _core_cache = _core
    return _core


def parse_latest_expected_dates(content: str) -> dict:
    """解析蒸馏中心，提取每套蒸馏最近的预期下次日期。
    全文单一口径扫描（distill_due_core.extract_expected），不依赖 ## YYYY-MM 月段结构。
    issue#9 根治（2026-11-03·tiger5325报告）：原「缺月段 return {} 早退」短路了下方委托——
    蒸馏中心一旦格式重构无月段，调度器静默失明、月度蒸馏整月漏跑无信号（F01实测2026-10/11两月）。
    """
    # v1.1 盲区修补（2026-10-01·ZCode·你令附带发现根治）：原逻辑只扫最新月段——
    # 类型在最新月段无行时（如系统日志蒸馏最后一跑落在上一月段）即整体隐身=调度盲区
    # （实锤：2026-10-01 TODO 只标了成长箱、漏标预期 2026-10-01 的系统日志蒸馏）。
    # 修法=全段回溯：按文档顺序（月段天然时序）取每种类型最后一条账行的「下次执行日期」。
    # v1.1.1 补（同日·自引用伪影根治）：先剔除 TODO 自生成标记区再扫——否则调度器回读
    # 自己的输出行（含管道符+预期日期）→ 已完成项粘滞不被清除。
    # ⛔ 判定口径已上移至 distill_due_core（单一真源）——2026-10-02 根治。
    #   原实现为本文件私有一份，与 awaken_distill_due_check.py 各写各的，
    #   抄文档的那个抄错（详见 awaken_distill_due_check.py 同日修复记录）。
    #   依据：指令编写规范 §6.1 单一来源原则（同口径两处实现=必漂移）。
    # 装载与阈值判定共用 _load_core()（FU-81 丙方案落地 2026-10-10·单模块实例·位置根治注释见该函数）
    return _load_core().extract_expected(content, DISTILLATION_TYPES)


def check_overdue(expected_dates: dict, today: date = None) -> list:
    """逾期检查 · 口径真源 = distill_due_core.classify（FU-81 丙方案落地 2026-10-10）。

    v1.0 私有口径 today >= expected：到期日当天即逾期红。实害（2026-10-01 实锤）——
    月度蒸馏本就定在 N 日跑，晨间巡检先于当日执行 → 必报逾期🟡，当日跑完销账又静默
    = 结构性半天假红，每月1号必复现（11-01/12-01…）。
    落地后：仅 🟡/🔴（days<0·真逾期）入列；到期当天（days==0）= 🔵即将到期，不提醒。
    非日期串由 core.classify 返回 (None, None) 自然跳过（与原 ValueError 分支等价）。
    """
    if today is None:
        today = date.today()
    core = _load_core()
    overdue = []
    for dtype, expected_str in expected_dates.items():
        level, _detail = core.classify(expected_str, today)
        if level in ("🟡已逾期", "🔴严重逾期"):
            overdue.append((dtype, expected_str))
    return overdue


def check_upcoming(expected_dates: dict, today: date = None) -> list:
    """今日/近日到期显形（2026-12-01 修·LRN-202611-05）。

    病灶：旧口径只让 🟡/🔴 进待做区，到期当天（days==0）归 🔵即将到期 → 不提醒也不显形，
    于是「今天正好到期」这件事在账面上不存在。11 月三套蒸馏整月未跑、12-01 当天待做区却显示
    「✅ 无逾期」= 把到期日藏起来，正是本条要根的根因。
    修法：可见性分离——逾期仍走 🔴/🟡 入列（发提醒），🔵 只进「⏰ 近日到期」块（**只显形不发提醒**，
    避免 FU-81 已定案的「到期当天必报假红」回潮）。
    """
    if today is None:
        today = date.today()
    core = _load_core()
    upcoming = []
    for dtype, expected_str in expected_dates.items():
        level, detail = core.classify(expected_str, today)
        if level == "🔵即将到期":
            upcoming.append((dtype, expected_str, detail or ""))
    return upcoming


CAND_FILE = str(Path(rp("archive_root", "未知未知", "待确认候选.md")))
CAND_BACKLOG_THRESHOLD = 15  # ≈1.5倍单批正常量（10/批），超=消费面停摆信号


def check_candidate_backlog() -> int:
    """候选积压探针：未处置候选条数（候选集-处置集，与看板消化判定v2同口径）。
    读失败/文件缺失返回0——探针⛔永不拖垮调度器主流程（失败默认放行同route纪律）。"""
    try:
        import re as _re
        text = open(CAND_FILE, encoding="utf-8").read()
        secs = _re.findall(r'## (\d{4}-\d{2}-\d{2}) 候选[^\n]*\n((?:- 残差#[^\n]*\n?)+)', text)
        if not secs:
            return 0
        day, body = secs[-1]
        disposed = set()
        for m in _re.finditer(r'^## \d{4}-\d{2}-\d{2} 处置[\s\S]*?(?=^## |\Z)', text, _re.M):
            disposed.update(_re.findall(r'残差#(\d+)', m.group(0)))
        for m in _re.finditer(r'<!-- DISPOSED: ([^>]*)-->', text):
            disposed.update(_re.findall(r'#(\d+)', m.group(1)))
        return len([x for x in _re.findall(r'^- 残差#(\d+)', body, _re.M) if x not in disposed])
    except Exception:
        return 0


def generate_todo_section(overdue: list, today_str: str, upcoming: list = None) -> str:
    """生成待做蒸馏区域的Markdown内容（v1.3 2026-12-01：新增 upcoming 显形块·只显形不提醒）"""
    today = date.today()
    lines = [
        START_MARKER,
        "",
        "## 🔔 待做蒸馏（自动生成·distillation_scheduler.py）",
        "",
        f"> 最后更新：{today_str} | 每日检查逾期项（v1.2 起月首＋每日双档·完成行落账次日即清）| 机械生成⛔禁止手动编辑标记之间内容",
        "",
        "| 蒸馏类型 | 预期日期 | 逾期天数 | 状态 | 童灵触发方式 |",
        "|---------|---------|---------|------|-------------|",
    ]

    if not overdue:
        lines.append("| — | — | — | ✅ 无逾期 | — |")
    else:
        for dtype, expected_str in overdue:
            expected = datetime.strptime(expected_str, "%Y-%m-%d").date()
            days_overdue = (today - expected).days
            trigger = DISTILLATION_TYPES[dtype]["trigger"]
            lines.append(
                f"| {dtype} | {expected_str} | {days_overdue}天 | ⏳待执行 | 童灵说「{trigger}」 |"
            )

    if upcoming:
        lines.extend([
            "",
            "### ⏰ 今日/近日到期（显形·不提醒·到期当天也看得见）",
            "",
            "| 蒸馏类型 | 预期日期 | 状态 | 童灵触发方式 |",
            "|---------|---------|------|-------------|",
        ])
        for dtype, expected_str, detail in upcoming:
            trigger = DISTILLATION_TYPES[dtype]["trigger"]
            lines.append(f"| {dtype} | {expected_str} | 🟢{detail or '即将到期'} | 童灵说「{trigger}」 |")

    lines.extend([
        "",
        "### 调度说明",
        "",
        "1. **童灵读取本区域**，发现⏳待执行项后，在对话中说对应触发词，激活对应Skill执行蒸馏",
        "2. 童灵是**调度器不是执行者**（PAT-047授权≠流程豁免）——蒸馏由对应Skill按完整流程执行，童灵不跳过流程代行",
        "3. 蒸馏完成后，对应Skill的C6/终检步骤自动更新蒸馏中心已完成记录",
        "4. 下月1号脚本自动重新检查，已完成的待做项自动清除",
        "5. ⛔本区域由脚本机械生成，禁止手动编辑标记之间的内容",
        "6. 🔍 资产体检（X-AST）同批特注：非蒸馏系 Loop 路径——①次序=排蒸馏三项之后逐条触发（月首单窗多任务，串行防对冲）；②标准=kb-checkup.md 第五节四维度谓词表已是现成标准，clock-loop 阶段1照此展示、你确认后才跑（阶段1不可跳过·PAT-047）；③销账=H路径报告归档 kb_tests/*资产体检报告* 后更新本账行，非 Skill C6 通道",
    ])

    # 候选积压特注（2026-10-26 皮叔令「补，不能留空」·五环节环消费点烟雾报警器）：
    # 达阈值才现身（不达=零噪声）；账权不变——候选处置走看板/一屏两键，不进蒸馏流程
    backlog = check_candidate_backlog()
    if backlog >= CAND_BACKLOG_THRESHOLD:
        lines.append(
            f"7. ⚠️ 候选积压特注：待确认候选未处置 **{backlog} 条**（阈值{CAND_BACKLOG_THRESHOLD}）"
            "——消费面（看板hero/一屏两键）疑似停摆，请扫 未知未知/待确认候选.md 处置；"
            "本特注为只读探针（distillation_scheduler 每日档自动），⛔非第六蒸馏项，月报1.6兜底不受影响"
        )
    # 飞轮复核逾期探针（2026-10-26 根治：提醒面月度 vs 断链阈值14天频率错配）
    try:
        dlog = str(Path(rp("twin", "scripts", "drift_check_remind.log")))
        fm = re.findall(r'距你最近一次复核 (\d{4}-\d{2}-\d{2}) 已 (\d+) 天', open(dlog, encoding="utf-8").read())
        if fm and int(fm[-1][1]) >= 14:
            lines.append(
                f"8. 🔴 飞轮断链特注：距你最近复核 {fm[-1][0]} 已 {fm[-1][1]} 天（阈值14）"
                "——抽检包在 steps/抽检包-*.md 待勾（10张≈10分钟·✅认可/❌推翻+理由），复核到账本行即自清；"
                "本探针=日频主动面，补'提醒面不扩'四层的月度盲区（02§三断链兜底·禁止静默停转）"
            )
    except Exception as e:
        lines.append("8. ⚠️ 飞轮探针读取异常（%s）——探针自身失明的显形位" % type(e).__name__)
    lines.extend([
        "",
        END_MARKER,
    ])

    return "\n".join(lines)


def update_distillation_center(content: str, todo_section: str) -> str:
    """更新蒸馏中心的待做区域。如果标记已存在则替换，否则在维护规则前插入。"""
    if START_MARKER in content and END_MARKER in content:
        pattern = rf'{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}'
        content = re.sub(pattern, todo_section, content, flags=re.DOTALL)
    else:
        # 在"## 维护规则"之前插入
        marker = "## 维护规则"
        if marker in content:
            content = content.replace(
                marker,
                f"{todo_section}\n\n---\n\n{marker}",
                1
            )
        else:
            content = content.rstrip() + "\n\n---\n\n" + todo_section + "\n"

    return content


# ───────────────── v1.2（2026-10-01·Qoder CN 童灵 D3·调度器由"每月1号"改"每日刷新"的前置件）─────────────────
# 病根：调度器只在每月 1 号跑 ⇒ 完成行（下次执行日期改成下月）写完后，待做区仍挂 ⏳ 直到下月 1 号，
#       实测今天 09:39 生成的两条 ⏳（📊系统日志蒸馏／🔄统一蒸馏管道）在 12:xx 就已真实完成，
#       却要挂满整月——读到它的人会**重跑整月蒸馏**（重复劳动＋双本账）。这是「在册≠在跑」的调度侧镜像。
# 修法：调度器改每日跑（plist：月首 + 每日双档）。但每日跑会撞开一个**新的**失效模式——
#       `write_system_log()` 原先无去重：逾期项每天刷一条系统日志＝把提醒刷成噪声，
#       而噪声会让真提醒失去信用（§3.5 假红面）。⇒ 去重是每日化的**前置件**，不是后续优化。
# 判据：去重键＝**(逾期项集合 × 逾期周档)**，⛔按日去重（同日只一条 ≠ 整月只一条）。
#       同集合同周档 → 只提醒一次；跨过 7/14/21 天档视为升级、允许再提醒一次；
#       集合变化（新增逾期项／某项被清）→ 立即再提醒。留痕状态文件与被提醒对象同目录，可删可回收。
REMINDER_STATE = Path(rp("twin", "scripts", "distillation_scheduler_state.json"))


def reminder_signature(overdue, today=None):
    """提醒去重签名＝排序后的「类型@预期日期#周N」串。周档＝逾期天数//7。"""
    today = today or date.today()
    parts = []
    for dtype, expected_str in sorted(overdue):
        expected = datetime.strptime(expected_str, "%Y-%m-%d").date()
        parts.append("%s@%s#周%d" % (dtype, expected_str, max((today - expected).days, 0) // 7))
    return "|".join(parts)


def reminder_is_new(sig, state_path=None):
    """签名与上次不同（或无状态文件）→ 应提醒。⛔读不到状态文件时**放行提醒**（回落律：
    仪器失灵不得顺带把提醒也吞掉——那会把「假绿」换成「假静默」）。"""
    p = Path(state_path) if state_path else REMINDER_STATE
    try:
        prev = json.loads(p.read_text(encoding="utf-8")).get("sig")
    except (OSError, ValueError):
        return True, None
    return (sig != prev), prev


def reminder_record(sig, state_path=None):
    """提醒写成功后落签名。失败不抛（提醒已发出，记账失败⛔不回滚成"没提醒"）。"""
    p = Path(state_path) if state_path else REMINDER_STATE
    try:
        p.write_text(json.dumps({"sig": sig, "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
                                ensure_ascii=False), encoding="utf-8")
        return True
    except OSError:
        return False


def write_system_log(overdue: list) -> bool:
    """逾期项写入系统日志提醒"""
    if not overdue:
        return True

    today = date.today()
    items = []
    for dtype, expected_str in overdue:
        expected = datetime.strptime(expected_str, "%Y-%m-%d").date()
        days = (today - expected).days
        items.append(f"{dtype}（逾期{days}天）")
    summary = "、".join(items)

    log_content = f"""### 蒸馏调度器提醒（自动·distillation_scheduler.py）
- **工具**：豆包
- **完成**：<NOW>
- **类型**：提醒
- **涉及文件**：<记忆共享中心>/记忆蒸馏/蒸馏中心.md（待做蒸馏区域已更新）
- **对话摘要**：每日检查蒸馏中心逾期项（L1机械发现层·v1.2 起同「逾期集合×周档」去重，⛔每日刷同一条提醒）
- **结论**：⚠️ 发现{len(overdue)}项蒸馏逾期：{summary}。童灵可读取蒸馏中心待做区域，说对应触发词激活Skill执行。童灵是调度器不是执行者（PAT-047），蒸馏由对应Skill按完整流程执行。
- **来源**：🟢验证
- **置信度**：🟢A
"""

    try:
        # 先跑banner（满足Skill流程要求，输出丢弃）
        subprocess.run(
            ["python3", str(BANNER_SCRIPT), "--mode", "日写入"],
            capture_output=True, timeout=10
        )
        result = subprocess.run(
            ["python3", str(LOG_SCRIPT), "--tool", "豆包"],
            input=log_content,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode == 0
    except Exception as e:
        print(f"⚠️ 系统日志写入失败: {e}")
        return False


def main():
    today_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"=== 蒸馏调度器 {today_str} ===")

    # 读取蒸馏中心
    if not DISTILLATION_CENTER.exists():
        print(f"❌ 蒸馏中心不存在: {DISTILLATION_CENTER}")
        return 1

    content = DISTILLATION_CENTER.read_text(encoding="utf-8")

    # 解析预期日期
    expected_dates = parse_latest_expected_dates(content)
    print(f"📊 解析到 {len(expected_dates)}/3 套蒸馏的预期日期")
    for dtype, expected in expected_dates.items():
        print(f"  {dtype}: 预期 {expected}")

    # 检查逾期
    overdue = check_overdue(expected_dates)
    print(f"⏳ 逾期 {len(overdue)} 项")
    for dtype, expected in overdue:
        print(f"  🔴 {dtype}: 预期 {expected}")

    # 生成待做区域
    todo_section = generate_todo_section(overdue, today_str, check_upcoming(expected_dates))

    # 更新蒸馏中心
    new_content = update_distillation_center(content, todo_section)
    DISTILLATION_CENTER.write_text(new_content, encoding="utf-8")
    print(f"✅ 蒸馏中心待做区域已更新")

    # 写入系统日志（仅逾期·且签名未提醒过）
    if overdue:
        sig = reminder_signature(overdue)
        fresh, prev = reminder_is_new(sig)
        if not fresh:
            print(f"⚪ 逾期提醒已在同周档发过（签名未变）→ 跳过系统日志，防每日刷噪声")
        elif write_system_log(overdue):
            reminder_record(sig)
            print(f"✅ 系统日志提醒已写入（签名已落账·同周档不再重复）")
        else:
            print(f"⚠️ 系统日志写入失败（未落签名→下次仍会重试，⛔不静默吞）")
    else:
        print(f"✅ 无逾期，跳过系统日志")

    print(f"=== 调度器运行完成 ===")
    return 0


def run_self_test():
    """去重判据的出厂自证：函数级五例 ＋ **端到端两跑**（真 main() 走假 sink，验"第二次不再刷日志"）。

    ⛔只测函数不测通道＝§3.5「判据缺一半」——本文件的真失效模式发生在 main 的写日志分支上，
    所以 e2e 是必需项；e2e 用临时目录里的假蒸馏中心＋假 append 脚本，⛔不碰真日志与真账本。
    """
    import tempfile, os
    # ⚠️ global 必须先于本函数内任何一次对这些名字的**使用**（Python 语法要求；
    #   原先把 global 写在 e2e 段里 → "used prior to global declaration" SyntaxError·本轮实踩）
    global DISTILLATION_CENTER, LOG_SCRIPT, BANNER_SCRIPT, REMINDER_STATE, reminder_is_new
    rc = 0
    d = tempfile.mkdtemp(prefix="distill-st-")
    st = os.path.join(d, "state.json")
    today = date(2026, 10, 20)
    one = [("🔄 统一蒸馏管道", "2026-10-01")]
    sig1 = reminder_signature(one, today)
    cases = []
    cases.append(("S1 首见集合→应提醒", reminder_is_new(sig1, st)[0] is True))
    reminder_record(sig1, st)
    cases.append(("S2 同集合同周档→跳过（去重生效）", reminder_is_new(sig1, st)[0] is False))
    two = one + [("📊 系统日志蒸馏", "2026-10-01")]
    cases.append(("S3 集合新增一项→应提醒", reminder_is_new(reminder_signature(two, today), st)[0] is True))
    later = date(2026, 10, 31)                      # 同一项逾期满 30 天 → 跨到第 4 周档
    cases.append(("S4 同项跨周档→升级再提醒", reminder_is_new(reminder_signature(one, later), st)[0] is True))
    cases.append(("S5 状态文件不可读→放行提醒（回落律·不换成假静默）",
                  reminder_is_new(sig1, os.path.join(d, "nope", "s.json"))[0] is True))
    for name, ok in cases:
        print(f"  夹具 {name}：{'✅' if ok else '❌'}")
        rc = rc or (0 if ok else 1)

    # ── e2e：真 main() 两次，假 sink 计数写入次数 ──
    center = os.path.join(d, "蒸馏中心.md")
    open(center, "w", encoding="utf-8").write(
        "## 2026-10\n\n| 日期 | 类型 | 状态 | 摘要 | 下次执行日期 |\n|---|---|---|---|---|\n"
        "| 2026-09-01 | 🔄 统一蒸馏管道 | ✅ | 上轮 | 2026-10-01 |\n\n## 维护规则\n")
    stub = os.path.join(d, "fake_log.py")
    counter = os.path.join(d, "writes")
    open(stub, "w", encoding="utf-8").write(
        "import sys\n"
        "p = %r\n"
        "if '--tool' in sys.argv:      # 只数真日志写入，banner 那趟不计（否则基数就是假的）\n"
        "    open(p, 'a').write('x\\n')\n" % counter)
    keep = (DISTILLATION_CENTER, LOG_SCRIPT, BANNER_SCRIPT, REMINDER_STATE, reminder_is_new)
    try:
        DISTILLATION_CENTER = Path(center)
        LOG_SCRIPT = Path(stub)
        BANNER_SCRIPT = Path(stub)          # 假 banner 脚本（同样只写计数文件，无副作用）
        # 根治夹具隔离缺陷(2026-10-21)：e2e 必须用独立干净 state，⛔不复用上方法 reminder_record(sig1,st) 污染过的 st
        #   ——否则 sig1(用today=10-20) 与 e2e main(真today) 周档巧合相同→首跑误判已提醒→写0→E1假红
        e2e_state = os.path.join(d, "e2e_state.json")
        REMINDER_STATE = Path(e2e_state)
        main()                              # 第一次：有逾期 → 应写 1 条
        first = os.path.exists(counter) and len(open(counter).read().strip().split("\n")) or 0
        main()                              # 第二次：同集合同周档 → 不应再写
        second = len(open(counter).read().strip().split("\n")) if os.path.exists(counter) else 0
        ok_e2e = (first == 1 and second == 1)
        print(f"  夹具 E1 端到端两跑→系统日志写入次数 {first}→{second}（应恒为 1）：{'✅' if ok_e2e else '❌'}")
        rc = rc or (0 if ok_e2e else 1)
        # ── 变异：把去重判据短路成"永远是新签名"→ E1 同输入必翻红（证明判据在跑）──
        real = reminder_is_new
        try:
            reminder_is_new = lambda sig, state_path=None: (True, None)
            open(counter, "w").close()
            main(); main()
            n = len(open(counter).read().strip().split("\n")) if os.path.exists(counter) else 0
        finally:
            reminder_is_new = real
        ok_mut = (n == 2)
        print(f"  变异体 去重短路→两跑写入 {n} 条（应为 2·若仍为 1 说明 e2e 从未触达判据）：{'✅' if ok_mut else '❌'}")
        rc = rc or (0 if ok_mut else 1)
    finally:
        (DISTILLATION_CENTER, LOG_SCRIPT, BANNER_SCRIPT, REMINDER_STATE, reminder_is_new) = keep
    print("MUT:" + ("OK" if rc == 0 else "FAIL") + f" 蒸馏调度器去重自证（{len(cases)} 夹具＋E1＋变异 1）")
    return rc


def refresh_todo_only() -> int:
    """立即重算待做区（不写系统日志提醒·幂等·失败不阻断调用方）。

    用法：`python3 distillation_scheduler.py --refresh`
    调用时机：任一蒸馏 Skill 的 C6/终检**写完 ✅ 账行之后**——让待做区即刻反映
    「该项已完成」，消除「完成到销账」的窗口（重复派发/重复劳动的来源）。

    ⛔ 与 main() 的差别：main() 每日档会**写系统日志提醒**（含去重签名），
       本入口**只刷待做区状态**——完成瞬间再刷一条提醒＝噪声面（提醒疲劳的来源）。
    ⛔ 幂等：同一账本状态重复跑，待做区内容逐字不变。
    """
    try:
        if not DISTILLATION_CENTER.exists():
            print(f"❌ 蒸馏中心不存在: {DISTILLATION_CENTER}")
            return 1
        content = DISTILLATION_CENTER.read_text(encoding="utf-8")
        expected_dates = parse_latest_expected_dates(content)
        overdue = check_overdue(expected_dates)
        today_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        todo_section = generate_todo_section(overdue, today_str, check_upcoming(expected_dates))
        new_content = update_distillation_center(content, todo_section)
        # 幂等护栏：内容无变化则不写盘（避免无谓 mtime 抖动触发他端 watcher）
        if new_content == content:
            print(f"✅ 待做区已是最新（{len(overdue)} 项逾期·无变化·未写盘）")
            return 0
        DISTILLATION_CENTER.write_text(new_content, encoding="utf-8")
        print(f"✅ 待做区已重算（{len(overdue)} 项仍逾期·已刷新·未发提醒）")
        return 0
    except Exception as e:
        # ⛔ 失败不阻断调用方：蒸馏本体已完成·待做区同步是辅助面·降级不阻塞销账
        print(f"⚠️ 待做区重算失败（不阻断销账）: {e}")
        return 0


if __name__ == "__main__":
    import sys
    if "--self-test" in sys.argv:
        exit(run_self_test())
    if "--refresh" in sys.argv:
        # ── v1.3（2026-11-02·你「启动月度蒸馏=能做的全做完」根因修复）──────────────
        # 病根：完成行落账后，待做区要等**次日**调度器跑才清 → 完成到销账之间有窗口，
        #   窗口内读到的人会以为该项还没做 → 重跑（重复劳动+双本账）。
        #   实锤（2026-11-02）：10-23 18:38 生成的待做区，到 11-02 22:32 成长箱蒸馏已完成，
        #   但待做区仍挂「🧠 成长箱蒸馏 ⏳待执行」⇒ 派发清单会重复派发已完成的项。
        # 修法：给完成方一个**立即重算**入口——Skill 的 C6/终检写完 ✅ 账行后调本入口，
        #   待做区即刻重算（不写系统日志提醒·只刷状态·幂等）。
        #   ⛔ 只刷待做区·不产提醒（提醒归每日档·避免"完成后又刷一条提醒"的噪声面）。
        #   ⛔ 失败不阻断调用方（蒸馏已完成 ≠ 待做区必须同步成功·降级不阻塞销账）。
        exit(refresh_todo_only())
    exit(main())
