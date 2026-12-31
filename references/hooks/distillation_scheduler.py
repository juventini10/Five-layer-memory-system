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

Version: 1.5.1 (2026-12-23 · 同轮续刀·刷新面假绿根治：`--refresh`（Skill C6 销账后立即重算待做区）
                     此前只在 main() 里折入概念探针，刷新入口不知道有探针——实测 03:13 真库 cursor
                     落后 32 天时一次 --refresh 把 🧲 行抹成「✅ 无逾期」＝刷新动作自己造假绿。
                     修法=新增 _concept_probe_rows() 作两入口共用组装路径（步序法：不给分叉留口）
                     ＋夹具 R1（due 时行必在）／R2 变异（ok 时行必消失，⛔恒过）；--self-test rc=0。）
Version: 1.5.0 (2026-12-23 · Qoder Desktop·皮叔问「概念蒸馏月检到底为了什么·原流程在哪个 skill」触发的职责正名轮：
                     ①键名保留（历史账身份·改了要动 NOTE_KEY 与全部待做账），但 DISTILLATION_TYPES
                       的 skill 字段写明职责＝「断链体检＋账实对账，⛔不产概念卡」＋指认产卡真源
                       （extract_concepts.py 管道，日常由「蒸馏这本书」触发，本项只发现哪些天没闭合）；
                     ②stale 特注补**处置出口**（愿景①：信号必带消费者＋ remedy）——由「先查 cursor 为何
                       不推进」升级为可照抄的 `extract_concepts.py reconcile`（只读）→`--apply`（写账）→
                       剩余空洞才补抽，⛔直接重跑 prepare 会重抽已抽天数；③探针文案随引擎 1.0.14
                       写账根治同步（旧「cursor 与闭合账都不动」已不实）。--self-test 20 夹具 rc=0 复跑绿。）
Version: 1.4.0 (2026-12-23 · 概念月检探针补第二证据面：新增 _concept_log_last_run() 读引擎 log.md 最近
                     ingest，cursor 旧而 log 有实跑 ⇒ 由 due 改判 kind="stale" 并点名「账实不符·
                     ⛔读作这段时间没抽·先修记账再谈补抽」，特注文案按 kind 分叉（整块替换防半覆盖）；
                     夹具 C8/C9/C10（含变异摘除第二证据面的可杀性自证）·--self-test 20 夹具 rc=0。
                     实证=本端把 last_batch_date=2026-11-17 与其派生的 status(36 天) 当两把尺，
                     而 log.md 12 月有 21 条 ingest（概念 451→464）——管道在跑、日进度未闭合（QD-20261223-004）。
Version: 1.3.0 (2026-12-23 · 皮叔令「到期未激活就在对话里点名催·月报本身仍走原流程别改成无人值守」：
                     seal_audit 新增**从未激活判红**——账行零命中但待做区挂 ⏳/🔴 的类型由 SKIP 升红并标
                     first_run（实证 🧲 概念蒸馏月检：待做区逾期4天而射程尺报「账面无欠账」＝该催的没催）；
                     账行示未到期而待做区挂 ⏳ 的两尺不一致改判 warn 显形（⛔静默取其一）；
                     本脚本仍只发现＋提醒，⛔不新增任何无人值守执行入口。
                     配套：注入器派发块按逾期天数分级点名（🔴≥3天或从未激活／🟡1~2天）。
                     夹具 S6~S10 五例含 MUT 可杀性自证（--self-test 全绿·真蒸馏中心 mtime 未被自测改动）。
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

# runtime_paths 声明缺失时⛔让整件不可 import——本文件被 W1 注入器装载取判据（seal_audit），
#   而判据函数只用传入的 content，⛔碰这三个路径常量；import 期即抛会让注入侧退回表格解析
#   （2026-12-02 实盘：钩子环境无 ~/.qoder/doenglingz/runtime_paths.json → DeclNotFound ×3）。
#   所以：路径常量惰性化＋缺失时置 None 并**打印回落事实**；真正需要路径的入口（main/写日志）
#   在用到时 fail-loud，⛔静默用默认值猜路径（runtime_paths 原设计意图保留在消费点）。
try:
    DISTILLATION_CENTER = Path(rp("archive_root", "记忆蒸馏", "蒸馏中心.md"))
    LOG_SCRIPT = Path(rp("skills", "system-logger", "scripts", "append_log_entry.py"))
    BANNER_SCRIPT = Path(rp("skills", "system-logger", "scripts", "render_mode_banner.py"))
    _RP_ERR = None
except Exception as _e:                                    # DeclNotFound 等
    _RP_ERR = "%s: %s" % (type(_e).__name__, str(_e).splitlines()[0])
    HOME_ = Path('[记忆共享中心]')
    DISTILLATION_CENTER = HOME_ / "记忆蒸馏" / "蒸馏中心.md"
    LOG_SCRIPT = HOME_ / "技能配置" / "system-logger" / "scripts" / "append_log_entry.py"
    BANNER_SCRIPT = HOME_ / "技能配置" / "system-logger" / "scripts" / "render_mode_banner.py"
    print("⚠️ runtime_paths 声明缺失（%s）→ 路径回落 home 展开（判据函数⛔用这些常量·"
          "仅 main/--refresh 用；装机端请跑安装器生成声明，⛔长期靠 home 猜）" % _RP_ERR,
          file=sys.stderr)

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
    # 概念管道月度到期（2026-12-12 WB端2.2.36反馈#6·寄生本调度器月拍⛔不新建launchd/计划任务·
    #   同🧬/🗂️先例「机制重构非镀金」）：执行体=知识联邦引擎 extract_concepts.py 管道
    #   （prepare→AI抽概念→commit）。判据源=.batch_state.json 的 last_batch_date（管道自有状态·
    #   ⛔不进蒸馏中心账——概念管道无月段账行，探针直读状态文件）。端侧实证：last_batch_date
    #   停 2026-10-09、63 天无新批次、log.md 末条 skipped: no sources 静默——月度到期扫描补的就是
    #   「无到期提醒」这一层（⛔再出现静默 skipped）。
    # 用户屏名对齐开屏说明用词（2026-12-16 运营裁决：「概念管道/批次/未解析」是作者侧黑话，
    #   装机第一天就在待做表挂一条读不懂的红色"超期"＝问题本身；键名改「概念蒸馏月检」，
    #   与 INSTALL 开屏句「概念蒸馏…」同源。改键名同轮必改 verify_concept_pipeline_alert.py 的 NOTE_KEY）
    "🧲 概念蒸馏月检": {
        "trigger": "启动概念蒸馏月检",
        "skill": "童灵D3（本项职责=概念管道的断链体检＋账实对账，⛔不产概念卡——产卡在 脚本中心/知识联邦引擎/scripts/extract_concepts.py：prepare 收料→AI 抽概念→commit 入库，日常由「蒸馏这本书」随时触发，本项只负责发现哪些天没闭合）",
        "match": "概念蒸馏月检",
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
    # 候选序＝本文件相对推导（装机／作者两态皆成立）→ rp 声明（有则最准）→ home 兜底。
    #   ⚠️ rp 那一项单独包 try：2026-12-02 实盘证明「列表推导里裸调 rp」会让钩子环境装载
    #   distillation_scheduler 后**第一次用判据就抛**（import 成功⛔等于判据可用·PAT-053）。
    _cands = [_here.parents[2] / "技能配置" / "awaken-memory-system" / "scripts" / "distill_due_core.py"]
    try:
        _cands.append(Path(rp("skills", "awaken-memory-system", "scripts", "distill_due_core.py")))
    except Exception:
        pass
    _cands.append(Path('[记忆共享中心]') / "技能配置" / "awaken-memory-system" / "scripts" / "distill_due_core.py")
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


try:
    CAND_FILE = str(Path(rp("archive_root", "未知未知", "待确认候选.md")))
except Exception:   # 同 53 行理由：import 期⛔因路径声明缺失而整件不可装载
    CAND_FILE = str(Path('[记忆共享中心]') / "未知未知" / "待确认候选.md")
CAND_BACKLOG_THRESHOLD = 15  # ≈1.5倍单批正常量（10/批），超=消费面停摆信号

# 概念管道月度到期阈值（2026-12-12 WB端反馈#6）：管道设计为月度节拍（寄生本调度器月拍）——
#   last_batch_date 距今 ≥31 天＝上一个整月无新批次（月拍每月1号跑，跑后当日即清账），
#   可解释、与月拍错峰零假红（对齐 FU-81「到期当天不算逾期」口径：31 天含缓冲）。
CONCEPT_DUE_DAYS = 31


def _concept_state_path():
    """概念管道状态文件 .batch_state.json 的解析（⛔不硬编码作者路径）。
    候选序：rp("kb_engine")（runtime_paths 声明·装机态 SSOT）→ <MC>/知识联邦引擎
    （2026-10-03 独立部署新路径）→ <脚本中心>/知识联邦引擎（旧路径·作者机实位）。"""
    _cands = []
    try:
        _cands.append(Path(rp("kb_engine", ".batch_state.json")))
    except Exception:
        pass
    try:
        _mc = _SCRIPT_CENTER.parent
        _cands.append(_mc / "知识联邦引擎" / ".batch_state.json")
    except Exception:
        pass
    _cands.append(_SCRIPT_CENTER / "知识联邦引擎" / ".batch_state.json")
    for _c in _cands:
        if _c.exists():
            return _c
    return None


def _concept_log_last_run(state_path=None):
    """第二证据面：从 知识联邦引擎/log.md 取最近一次 `ingest` 实跑日期（取不到返回 ''）。

    立法实证（2026-12-23）：`.batch_state.json` 的 cursor 停在 2026-11-17（文件 mtime 11-18），
    而同目录 log.md 里 12 月有 8 天共 21 条 `ingest`（概念数 451→464 一路在涨）——
    只读 cursor 就把"账没闭合"读成了"管道停摆 36 天"，并据此给你报了工作量。
    单源读数＝PAT-073 族（阴性/单源读数当事实）·铁律-046 的枚举面义务同样适用于探针自己。
    """
    try:
        base = Path(state_path) if state_path else (_concept_state_path() or None)
        if base is None:
            return ""
        log = Path(base).parent / "log.md"
        if not log.is_file():
            return ""
        dates = re.findall(r"^## \[(\d{4}-\d{2}-\d{2})\] ingest", log.read_text(encoding="utf-8"), re.M)
        return max(dates) if dates else ""
    except Exception:
        return ""


def check_concept_pipeline_state(state_path=None, today=None):
    """概念管道月度到期探针·四态版（2026-12-16 运营裁决：装机第一天≠超期）。

    返回 (kind, due, due_date, detail)：
      "guide"    管道装好但第一批没跑过（状态文件未生成 / last_batch_date 为空）
                 → due=False：不进 ⏳待执行 表（欠账≠没开张），改在「近日到期」区显形一句引导
      "due"      距上次跑批 ≥CONCEPT_DUE_DAYS 天 → due=True（🔴 点名）
      "blind"    状态读不到/格式异常/路径未解析 → due=True（⛔静默·守卫失明家族 F01 同型）
      "ok"       正常滚动 → due=False 零噪声
    state_path 可注入 → 供隔离夹具（⛔探针不写生产台账·与 check_candidate_backlog 同纪律）。"""
    if today is None:
        today = date.today()
    _p = Path(state_path) if state_path else _concept_state_path()
    if _p is None:
        return ("blind", True, today.isoformat(),
                "概念蒸馏状态文件在哪没声明（装机面缺 kb_engine 路径，候选链也无命中）——按到期显形·⛔静默")
    if not _p.exists():
        return ("guide", False, "",
                "概念蒸馏第一批还没跑过（状态文件还没生成）——不算超期；跑过一次之后每 %d 天没跑会点名提醒" % CONCEPT_DUE_DAYS)
    try:
        st = json.loads(_p.read_text(encoding="utf-8"))
        last = str(st.get("last_batch_date") or "").strip()
    except Exception as _e:
        return ("blind", True, today.isoformat(),
                "概念蒸馏状态不可读（%s: %s）——按到期显形·⛔静默" % (type(_e).__name__, _e))
    if not last:
        return ("guide", False, "",
                "概念蒸馏第一批还没跑过（状态文件在，但没记过跑批日期）——不算超期；跑过一次之后每 %d 天没跑会点名提醒" % CONCEPT_DUE_DAYS)
    try:
        last_d = datetime.strptime(last[:10], "%Y-%m-%d").date()
    except ValueError:
        return ("blind", True, today.isoformat(),
                "概念蒸馏跑批日期格式异常（%r）——按到期显形" % last)
    due_d = last_d.fromordinal(last_d.toordinal() + CONCEPT_DUE_DAYS)
    days = (today - due_d).days
    if days >= 0:
        # 账实对账（第二证据面）：cursor 说停摆而 log.md 在跑 ⇒ 报"记账漏闭合"，⛔报"没抽"
        _log_last = _concept_log_last_run(state_path)
        if _log_last and _log_last > last[:10]:
            return ("stale", True, due_d.isoformat(),
                    "账实不符：cursor 停在 %s（距今 %d 天），但 log.md 最近一次 ingest 实跑在 %s——"
                    "管道在跑、日进度没闭合（BACKFILL／无 bundle 手工补抽分支本就不动 cursor；"
                    "闭合账自引擎 1.0.14 起会动，此前那笔更新被 load 两次丢掉）；"
                    "⛔读作「这段时间没抽」——诊断只到「账实不符」，怎么修在下一条特注的处置句里"
                    % (last[:10], (today - last_d).days, _log_last))
        return ("due", True, due_d.isoformat(),
                "上次跑批 %s（距今 %d 天·%d 天节拍到点）" % (last, (today - last_d).days, CONCEPT_DUE_DAYS))
    return ("ok", False, "", "")


def check_concept_pipeline_due(state_path=None, today=None):
    """三值兼容外壳（历史消费者：verify_concept_pipeline_alert.py 判据单源）——
    语义真相在 check_concept_pipeline_state，本壳只裁掉 kind，⛔不另写判据（防第二本账）。"""
    _k, _due, _dd, _det = check_concept_pipeline_state(state_path=state_path, today=today)
    return _due, _dd, _det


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


def _concept_probe_rows():
    """概念管道探针 → 待做区两表的行（main 与 --refresh **共用同一判据源**）。

    2026-12-23 根治：此前折入 overdue 的动作只写在 main() 里，`--refresh`（完成方
    销账后立即重算的入口）不知道有探针——任一蒸馏 Skill 跑完 C6 一刷，仍逾期的
    🧲 行就被抹成「✅ 无逾期」＝**刷新动作自己造假绿**（实测 cursor 落后 32 天当天
    03:13 的 --refresh 把该行删了）。步序法：两入口走同一条组装路径，不给分叉留口。
    返回 (逾期行 or None, 引导行 or None, kind, detail)。
    """
    _cp_kind, _cp_due, _cp_due_date, _cp_detail = check_concept_pipeline_state()
    if _cp_due:
        return ("🧲 概念蒸馏月检", _cp_due_date), None, _cp_kind, _cp_detail
    if _cp_kind == "guide":
        return None, ("🧲 概念蒸馏月检", "未开跑",
                      "第一批还没跑过·说「蒸馏这本书」就能开跑"), _cp_kind, _cp_detail
    return None, None, _cp_kind, _cp_detail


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
        "1. **童灵读取本区域**，发现 ⏳待执行 **或 🟢今天到期** 项后，在对话中说对应触发词激活对应 Skill——到期当天即属本月义务，⛔等次日转 ⏳ 才做（v1.5·2026-12-02 根治：月度蒸馏批固定在到期日执行，而派发取数只认 ⏳，两者结构性错峰一天，致批当日清单恒空·取证见 `doenglingz_inject_prompt._distill_todo_rows` 注释）",
        "2. 童灵是**调度器不是执行者**（PAT-047授权≠流程豁免）——蒸馏由对应Skill按完整流程执行，童灵不跳过流程代行",
        "3. 蒸馏完成后，对应Skill的C6/终检步骤自动更新蒸馏中心已完成记录",
        "4. 下月1号脚本自动重新检查，已完成的待做项自动清除",
        "5. ⛔本区域由脚本机械生成，禁止手动编辑标记之间的内容",
        "6. 🔍 资产体检（X-AST）同批特注：非蒸馏系 Loop 路径——①次序=排蒸馏三项之后逐条触发（月首单窗多任务，串行防对冲）；②标准=kb-checkup.md 第五节四维度谓词表已是现成标准，clock-loop 阶段1照此展示、你确认后才跑（阶段1不可跳过·PAT-047）；③销账=H路径报告归档 kb_tests/*资产体检报告* 后更新本账行，非 Skill C6 通道",
    ])

    # 候选积压特注（2026-10-26 皮叔令「补，不能留空」·五环节环消费点烟雾报警器）：
    # 达阈值才现身（不达=零噪声）；账权不变——候选处置走看板/一屏两键，不进蒸馏流程
    _note_no = 6  # 特注序号连续化：条件出现的三条⛔硬编码 7/8/9（全新装机 7/8 不触发→用户屏 6. 跳 9.）
    backlog = check_candidate_backlog()
    if backlog >= CAND_BACKLOG_THRESHOLD:
        _note_no += 1
        lines.append(
            f"{_note_no}. ⚠️ 候选积压特注：待确认候选未处置 **{backlog} 条**（阈值{CAND_BACKLOG_THRESHOLD}）"
            "——消费面（看板hero/一屏两键）疑似停摆，请扫 未知未知/待确认候选.md 处置；"
            "本特注为只读探针（distillation_scheduler 每日档自动），⛔非第六蒸馏项，月报1.6兜底不受影响"
        )
    # 飞轮复核逾期探针（2026-10-26 根治：提醒面月度 vs 断链阈值14天频率错配）
    try:
        dlog = str(Path(rp("twin", "scripts", "drift_check_remind.log")))
        fm = re.findall(r'距你最近一次复核 (\d{4}-\d{2}-\d{2}) 已 (\d+) 天', open(dlog, encoding="utf-8").read())
        if fm and int(fm[-1][1]) >= 14:
            _note_no += 1
            lines.append(
                f"{_note_no}. 🔴 飞轮断链特注：距你最近复核 {fm[-1][0]} 已 {fm[-1][1]} 天（阈值14）"
                "——抽检包在 steps/抽检包-*.md 待勾（10张≈10分钟·✅认可/❌推翻+理由），复核到账本行即自清；"
                "本探针=日频主动面，补'提醒面不扩'四层的月度盲区（02§三断链兜底·禁止静默停转）"
            )
    except Exception as e:
        _note_no += 1
        lines.append("%d. ⚠️ 飞轮探针读取异常（%s）——探针自身失明的显形位" % (_note_no, type(e).__name__))
    # 概念蒸馏月度到期特注（2026-12-12 WB端反馈#6·寄生月拍⛔不新建调度件；2026-12-16 运营裁决拆两态）：
    #   到点/失明才现身（不达=零噪声·⛔再出现静默 skipped: no sources）；
    #   第一批没跑过＝引导行，⛔不与"超期"混装同一张红表（#C0450 三态分账）。
    try:
        _cp_kind, _cp_due, _cp_due_date, _cp_detail = check_concept_pipeline_state()
        if _cp_due:
            _note_no += 1
            lines.append(
                f"{_note_no}. 🔴 概念蒸馏月检特注：{_cp_detail}——"
                + ("处置先跑对账再谈补抽：`python3 脚本中心/知识联邦引擎/scripts/extract_concepts.py reconcile`（只读·看哪些天已被概念卡自证闭合）→ 确认后 `reconcile --apply` 写账；"
                   "报告里剩下的「空洞日」才需要真补抽（prepare→AI抽概念→commit）——⛔直接重跑 prepare 会把已抽过的天数重抽一遍。"
                   if _cp_kind == "stale" else
                   "管道停摆≥一个整月（端侧实证 63 天静默 skipped: no sources 形态）；"
                   "童灵说「启动概念蒸馏月检」跑 prepare→AI抽概念→commit 补上；本探针只读 .batch_state.json（⛔不写卡）")
            )
        elif _cp_kind == "guide":
            _note_no += 1
            lines.append(
                f"{_note_no}. 🟢 概念蒸馏首批引导：{_cp_detail}——"
                "童灵说「启动概念蒸馏月检」或直接丢一本书说「蒸馏这本书」即可开跑；本探针只读 .batch_state.json（⛔不写卡）"
            )
    except Exception as e:
        _note_no += 1
        lines.append("%d. ⚠️ 概念蒸馏探针读取异常（%s）——探针自身失明的显形位" % (_note_no, type(e).__name__))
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
try:
    REMINDER_STATE = Path(rp("twin", "scripts", "distillation_scheduler_state.json"))
except Exception:   # 同上·提醒去重账本路径回落 home，缺失只影响提醒面⛔影响判据面
    REMINDER_STATE = Path('[记忆共享中心]') / "数字分身" / "scripts" / "distillation_scheduler_state.json"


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
    # 概念蒸馏月度到期探针（WB端反馈#6·寄生月拍）：到点/失明折入 overdue——
    #   走与蒸馏类型同一张 ⏳待执行 表 + 同一签名去重的系统日志提醒面（可见/可抽检/不静默）。
    #   第一批没跑过（全新装机 day-1）走 🟢 引导：进「近日到期」显形块，⛔进逾期表
    #   ——2026-12-16 运营裁决：新用户第一屏挂一条红色"超期"＋作者黑话，本身就是问题。
    _cp_row, _cp_guide, _cp_kind, _cp_detail = _concept_probe_rows()
    if _cp_row:
        overdue.append(_cp_row)
    if _cp_kind in ("due", "stale", "blind"):
        print(f"  🔴 🧲 概念蒸馏月检: {_cp_detail}")
    elif _cp_kind == "guide":
        print(f"  🟢 🧲 概念蒸馏月检: {_cp_detail}")
    print(f"⏳ 逾期 {len(overdue)} 项")
    for dtype, expected in overdue:
        print(f"  🔴 {dtype}: 预期 {expected}")

    # 生成待做区域
    _upcoming = check_upcoming(expected_dates)
    if _cp_guide:
        _upcoming.append(_cp_guide)
    todo_section = generate_todo_section(overdue, today_str, _upcoming)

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


# ───────────────── v1.4 月拍消费对账闸／v1.5 下沉说明（2026-12-03）
# 判据本体已机械搬移至公共件 `技能配置/awaken-memory-system/scripts/distill_due_core.py`
#   （seal_rows／_row_type_hit／seal_audit／seal_check／EXIT_SEAL_RED）——原因：W1 注入器与
#   唤醒 Skill 都要用这把尺，而它们⛔ 适合 import 本文件（本文件 import 期依赖 runtime_paths
#   声明，2026-12-02 钩子环境实测 DeclNotFound）。搬移=逐字改参数化，⛔ 在此保留第二份实现
#   （同口径两处实现必漂移·指令§6.1；两把尺的口径分工见 core 内 v1.5 段头注释）。
# 本文件仅保留：类型册 DISTILLATION_TYPES（真源）＋ CLI 薄包装 ＝ 消费方之一。

def seal_audit(content: str, today=None):
    """薄包装：注入本文件的类型册，判据在 core。⛔ 在此改判据。"""
    return _load_core().seal_audit(content, DISTILLATION_TYPES, today)


def seal_check(content: str, today=None):
    """薄包装：打印与退出码语义均取自 core.seal_check。"""
    return _load_core().seal_check(content, DISTILLATION_TYPES, today)


def l3_seal_gate() -> int:
    """月拍收口的 L3 闭环物理腿：调用 unified_distill_apply.py --check-l3，rc≠0 或异常 → 返回 3。

    不并入 seal_audit 纯函数（其判据只读蒸馏中心表、供注入器每轮查表）；本腿只在收口 CLI `--seal-check` 执行。
    """
    here = Path(__file__).resolve().parent
    cands = [
        here / "unified_distill_apply.py",
        here / "记忆蒸馏/unified_distill_apply.py",
        Path("[记忆共享中心]") / "脚本中心/unified_distill_apply.py",
        Path.home() / "[记忆共享中心]/脚本中心/unified_distill_apply.py",
    ]
    script = next((c for c in cands if c.is_file()), cands[0])
    if not script.is_file():
        print("SEAL:L3-CHECK RED unified_distill_apply.py 不在位（⛔不静默放行）")
        return 3
    try:
        r = subprocess.run([sys.executable, str(script), "--check-l3"], capture_output=True, text=True, timeout=60)
        if (r.stdout or "").strip():
            print(r.stdout.strip())
        if r.returncode != 0:
            print("SEAL:L3-CHECK RED L3 蒸馏候选未闭环或已晋升正文缺失（整体收口 rc=3，⛔不得宣布蒸馏完成）")
            return 3
        return 0
    except Exception as e:
        print(f"SEAL:L3-CHECK RED L3 闭环闸执行异常按红处理：{e!r}")
        return 3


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

    # ── S6~S10 从未激活点名判红（2026-12-23 皮叔令「到期未激活就在对话里点名催·月报仍走原流程」）
    #   病根实证：🧲 概念蒸馏月检在待做区挂 ⏳逾期4天，而射程尺只读账行 → 判 SKIP
    #   → W1 派发块报「本周期账面无欠账」＝该催的没催（正是新升 铁律-046 的反面案例）
    _core = _load_core()
    _tc = {"🧪 测试月检": {"trigger": "启动测试月检", "skill": "x", "match": "测试月检"},
           "🧪 静默月检": {"trigger": "启动静默月检", "skill": "y", "match": "静默月检"}}
    _hdr = ("| 蒸馏类型 | 预期日期 | 逾期天数 | 状态 | 童灵触发方式 |\n|---|---|---|---|---|\n")
    _c_due = ("<!-- DISTILLATION-TODO:START -->\n" + _hdr
              + "| 🧪 测试月检 | 2026-12-19 | 4天 | ⏳待执行 | 说「启动测试月检」 → x |\n"
                "<!-- DISTILLATION-TODO:END -->\n")
    _a = _core.seal_audit(_c_due, _tc, today=date(2026, 12, 23))
    cases.append(("S6 待做区挂⏳而账行零命中 → 判红＋标 first_run（旧实现落 SKIP＝该催的没催）",
                  len(_a["red"]) == 1 and _a["red"][0][0] == "🧪 测试月检"
                  and _a["red"][0][1].get("first_run") is True and _a["red"][0][1]["days"] == 4))
    cases.append(("S7 未挂待做区的类型仍判跳过（⛔把零账行一律升红＝噪声制造机）",
                  len(_a["skip"]) == 1 and _a["skip"][0][0] == "🧪 静默月检"))
    _c_sched = ("<!-- DISTILLATION-TODO:START -->\n" + _hdr
                + "| 🧪 测试月检 | 2027-01-01 | — | 🟢已排期 | 说「启动测试月检」 → x |\n"
                  "<!-- DISTILLATION-TODO:END -->\n")
    _b = _core.seal_audit(_c_sched, _tc, today=date(2026, 12, 23))
    cases.append(("S8 待做区状态非 ⏳/🔴（已排期）→ 仍落 skip，不升红",
                  not _b["red"] and len(_b["skip"]) == 2))
    _c_drift = ("| 2026-11-20 | 🧪 测试月检 | ✅已完成 | 备注 | 2027-01-01 |\n"
                + "<!-- DISTILLATION-TODO:START -->\n" + _hdr
                + "| 🧪 测试月检 | 2026-12-19 | 4天 | ⏳待执行 | 说「启动测试月检」 → x |\n"
                  "<!-- DISTILLATION-TODO:END -->\n")
    _d = _core.seal_audit(_c_drift, _tc, today=date(2026, 12, 23))
    cases.append(("S10 账行说未到期而待做区挂⏳ → 两把尺不一致判 warn 并显形（⛔静默取其一）",
                  not _d["red"] and len(_d["warn"]) == 1 and "两把尺不一致" in _d["warn"][0][1]))
    _keep_pt = _core.pending_todo            # MUT：撤掉待做区判据，红必须退回 skip（证夹具非恒过）
    try:
        _core.pending_todo = lambda *a, **k: {}
        _m = _core.seal_audit(_c_due, _tc, today=date(2026, 12, 23))
    finally:
        _core.pending_todo = _keep_pt
    cases.append(("S9 变异（短路 pending_todo）→ 测试月检退回 skip 且红清单空（可杀性自证）",
                  not _m["red"] and any(x[0] == "🧪 测试月检" for x in _m["skip"])))

    # ── 概念蒸馏月检探针夹具（WB端反馈#6·四态：超期必红/首批未跑=引导零噪/正常零噪/不可读显形）──
    import json as _json
    _today = date(2026, 12, 12)
    _st_due = os.path.join(d, "bs_due.json")
    _json.dump({"last_batch_date": "2026-10-09"}, open(_st_due, "w", encoding="utf-8"))  # 端侧实证值·63天
    _due, _ddate, _detail = check_concept_pipeline_due(_st_due, today=_today)
    cases.append(("C1 超期批次（10-09·距今天63天≥31）→ due=True 且到期日=11-09",
                  _due is True and _ddate == "2026-11-09"))
    _st_ok = os.path.join(d, "bs_ok.json")
    _json.dump({"last_batch_date": "2026-12-01"}, open(_st_ok, "w", encoding="utf-8"))  # 11天前<31
    _due2, _ddate2, _detail2 = check_concept_pipeline_due(_st_ok, today=_today)
    cases.append(("C2 正常滚动（12-01·距今天11天<31）→ due=False 零噪声", _due2 is False and _ddate2 == ""))
    _due3, _ddate3, _detail3 = check_concept_pipeline_due(os.path.join(d, "不存在.json"), today=_today)
    cases.append(("C3 首批没跑过（状态文件未生成）→ due=False 引导态（⛔不进逾期表·2026-12-16 运营裁决）",
                  _due3 is False and _ddate3 == "" and "第一批" in _detail3))
    _st_bad = os.path.join(d, "bs_bad.json")
    open(_st_bad, "w", encoding="utf-8").write("{not-json")
    _due4, _ddate4, _detail4 = check_concept_pipeline_due(_st_bad, today=_today)
    cases.append(("C4 状态不可读→ due=True 显形（按到期·⛔静默）",
                  _due4 is True and "不可读" in _detail4))
    # 探针注入可杀性（MUT·判据承重）：阈值口径 = due_date = last+31 —— 用 30 天前批次必须不 due
    _st_edge = os.path.join(d, "bs_edge.json")
    _json.dump({"last_batch_date": "2026-11-13"}, open(_st_edge, "w", encoding="utf-8"))  # 恰30天前→due日=12-14 未到
    _due5, _, _ = check_concept_pipeline_due(_st_edge, today=_today)
    cases.append(("C5 阈值边界（恰30天<31）→ due=False（阈值承重·非恒红）", _due5 is False))
    # C6 状态文件在但没记过跑批日期 → 与"未生成"同归引导态（管道装了没开张，⛔算超期）
    _st_empty = os.path.join(d, "bs_empty.json")
    _json.dump({"last_batch_date": ""}, open(_st_empty, "w", encoding="utf-8"))
    _k6, _due6, _dd6, _det6 = check_concept_pipeline_state(_st_empty, today=_today)
    cases.append(("C6 last_batch_date 为空 → kind=guide 且 due=False", _k6 == "guide" and _due6 is False))
    # C7 路径解析不出（装机面没声明 kb_engine·候选链全空）→ 仍属失明，必须 due=True 显形
    #   ⛔与 C3 混态：C3 是"知道在哪但文件没生过"=引导；C7 是"连在哪都不知道"=异常
    _keep_fn = _concept_state_path
    try:
        globals()["_concept_state_path"] = lambda: None
        _k7, _due7, _dd7, _det7 = check_concept_pipeline_state(today=_today)
    finally:
        globals()["_concept_state_path"] = _keep_fn
    cases.append(("C7 路径未解析 → kind=blind 且 due=True（⛔与首批未跑混态）",
                  _k7 == "blind" and _due7 is True and "没声明" in _det7))
    # C8~C10 账实对账（2026-12-23 实证：cursor 停 11-17 而 log.md 12 月有 21 条 ingest）
    _ld = os.path.join(d, "lg"); os.makedirs(_ld, exist_ok=True)
    _st8 = os.path.join(_ld, "state.json")
    # 取 last=10-20 → due_d=11-20 ≤ _today(12-12)，才真进 due 分支（首版误用 11-17 落进 ok）
    _json.dump({"last_batch_date": "2026-10-20"}, open(_st8, "w", encoding="utf-8"))
    open(os.path.join(_ld, "log.md"), "w", encoding="utf-8").write(
        "## [2026-10-19] ingest | 新增3概念\n## [2026-11-30] ingest | 新增4概念\n")
    _k8, _due8, _dd8, _det8 = check_concept_pipeline_state(_st8, today=_today)
    cases.append(("C8 cursor 旧而 log 有更新 → kind=stale 且点名『账实不符』",
                  _k8 == "stale" and _due8 is True and "账实不符" in _det8 and "11-30" in _det8))
    _ld2 = os.path.join(d, "lg2"); os.makedirs(_ld2, exist_ok=True)
    _st9 = os.path.join(_ld2, "state.json")
    _json.dump({"last_batch_date": "2026-10-20"}, open(_st9, "w", encoding="utf-8"))
    open(os.path.join(_ld2, "log.md"), "w", encoding="utf-8").write(
        "## [2026-10-10] ingest | 新增3概念\n")
    _k9, _due9, _dd9, _det9 = check_concept_pipeline_state(_st9, today=_today)
    cases.append(("C9 log 无更新 → 仍 kind=due（⛔把任何情况都说成账实不符）",
                  _k9 == "due" and _due9 is True and "账实不符" not in _det9))
    _keep_log = globals().get("_concept_log_last_run")
    try:
        globals()["_concept_log_last_run"] = lambda *a, **k: ""
        _k10, _, _, _det10 = check_concept_pipeline_state(_st8, today=_today)
    finally:
        globals()["_concept_log_last_run"] = _keep_log
    cases.append(("C10 变异（摘掉第二证据面）→ C8 退回 due 且『账实不符』消失（可杀性自证）",
                  _k10 == "due" and "账实不符" not in _det10))
    # C11~C12 L3 闭环闸接入门自证（临时日志经 DOENGLINGZ_DISTILL_LOG 传给真子进程，⛔不碰真 distillation_log）
    _tmp_l3log = os.path.join(d, "fixture_distill_log.md")
    _hdr9 = "| 日期 | 源文件 | 目标层 | 摘要 | 方向 | 来源类型 | 记录ID | 状态 | 处置凭据 |\n|---|---|---|---|---|---|---|---|---|\n"
    open(_tmp_l3log, "w", encoding="utf-8").write(
        "# fixture\n\n" + _hdr9 + "| 2026-12-31 | `s` | L3 | 候选 | 你→童灵 | 你自述 | `1234abcd` | 未分流 | — |\n")
    _prev_l3env = os.environ.get("DOENGLINGZ_DISTILL_LOG")
    try:
        os.environ["DOENGLINGZ_DISTILL_LOG"] = _tmp_l3log
        _l3rc_bad = l3_seal_gate()
        open(_tmp_l3log, "w", encoding="utf-8").write(
            "# fixture\n\n" + _hdr9 + "| 2026-12-31 | `s` | L3 | 候选 | 你→童灵 | 你自述 | `1234abcd` | 已核销 | 已覆盖去重：自测 |\n")
        _l3rc_ok = l3_seal_gate()
    finally:
        if _prev_l3env is None:
            os.environ.pop("DOENGLINGZ_DISTILL_LOG", None)
        else:
            os.environ["DOENGLINGZ_DISTILL_LOG"] = _prev_l3env
    cases.append(("C11 L3 有「未分流」候选 → l3_seal_gate 返回 3（月拍收口被物理拦下）", _l3rc_bad == 3))
    cases.append(("C12 L3 候选已核销清零 → l3_seal_gate 返回 0", _l3rc_ok == 0))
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
        # ── v1.5.1 刷新面假绿（R1/R2）：--refresh 与 main 必须同一条探针组装路径 ──
        # 病根实证 2026-12-23 03:13：真库 cursor 落后 32 天（探针 due），任一 Skill 跑完
        #   C6 调 --refresh 后，蒸馏中心 🧲 行被抹成「✅ 无逾期」＝刷新动作自己造假绿。
        _real_cp = globals().get("check_concept_pipeline_state")
        try:
            globals()["check_concept_pipeline_state"] = lambda *a, **k: (
                "stale", True, "2026-12-22", "账实不符：夹具探针")
            refresh_todo_only()
            _seg = open(center, encoding="utf-8").read()
            _seg = _seg.split("<!-- DISTILLATION-TODO:END -->")[0]
            ok_r1 = "🧲 概念蒸馏月检" in _seg
            globals()["check_concept_pipeline_state"] = lambda *a, **k: ("ok", False, "", "")
            refresh_todo_only()
            _seg2 = open(center, encoding="utf-8").read()
            ok_r2 = "🧲 概念蒸馏月检" not in _seg2
        finally:
            globals()["check_concept_pipeline_state"] = _real_cp
        print(f"  夹具 R1 探针 due 时 --refresh 仍保留 🧲 行（⛔刷成「无逾期」假绿）：{'✅' if ok_r1 else '❌'}")
        rc = rc or (0 if ok_r1 else 1)
        print(f"  变异体 R2 探针 ok 时 🧲 行消失（证明 R1 的行由探针而来，⛔硬编码恒过）：{'✅' if ok_r2 else '❌'}")
        rc = rc or (0 if ok_r2 else 1)
    finally:
        (DISTILLATION_CENTER, LOG_SCRIPT, BANNER_SCRIPT, REMINDER_STATE, reminder_is_new) = keep
    print("MUT:" + ("OK" if rc == 0 else "FAIL") + f" 蒸馏调度器去重自证（{len(cases)} 夹具＋E1＋R1＋变异 2）")
    return rc


def run_seal_test():
    """--seal-check 判据的出厂自证：七例全在内存构造，⛔不碰真蒸馏中心与真账本（铁律-014①）。

    先自验证（铁律-021①）：T0 断言夹具行集非空且类型列解析无错位——否则后面七例全在空跑。
    变异检验（铁律-021⑤）：把类型归属判据短路回「整行 substring」（2026-11-02 v8.5.5 病根形态），
    T6 必须翻红；不翻＝夹具从没摸到这条腿。
    """
    rc = 0
    # （2026-12-03 判据下沉 core 后本函数不再持有该名字，原 global 声明已删·变异段打 core 模块全局）
    today = date(2026, 12, 2)
    hdr = "| 执行日期 | 蒸馏类型 | 状态 | 执行摘要 | 预期下次 |\n|:-------:|---------|:---:|---------|:-------:|\n"
    row_aging = "| 2026-11-03 | 🔍 资产体检 | ✅ | 首拍完成 | 2026-12-01 |\n"
    row_ok = "| 2026-12-01 | 📊 系统日志蒸馏 | ✅ | 11月真条目1071 | 2027-01-01 |\n"
    row_stall = "| 2026-12-01 | 🗂️ 卡库体检 | ✅ | 跑完没推节律 | 2026-12-01 |\n"
    row_dash = "| 2026-11-03 | 🧬 切片管道复检 | ✅ | 一次性惯例 | — |\n"
    row_pollute = "| 2026-12-01 | 📊 系统日志蒸馏 | ✅ | 摘要里提到 卡库体检 四字 | 2027-01-01 |\n"
    cases = []

    # T0 仪器自证：账行解析本身要能认出列，否则七例全是空转
    probe = _load_core().seal_rows(hdr + row_aging)
    t0 = (len(probe) == 1 and probe[0][0] == "2026-11-03" and "资产体检" in probe[0][1]
          and probe[0][4] == "2026-12-01")
    cases.append(("T0 账行解析自证（列序不错位·输入非空）", t0))

    def audit(body, d=today):
        return seal_audit(hdr + body, d)

    r = audit(row_aging)
    cases.append(("T1 预期12-01未落账→红（收口口径）",
                  any(k == "🔍 资产体检" for k, _ in r["red"])))
    r = audit(row_aging, date(2026, 12, 1))
    cases.append(("T2 到期**当天**收口→仍红（⛔沿用巡检的当天不算红＝本次病根）",
                  any(k == "🔍 资产体检" for k, _ in r["red"])))
    r = audit(row_ok)
    cases.append(("T3 预期2027-01-01→绿",
                  not r["red"] and any(k == "📊 系统日志蒸馏" for k, _ in r["green"])))
    r = audit(row_stall)
    cases.append(("T4 本轮已✅但预期未推进→警告不阻断",
                  not r["red"] and any(k == "🗂️ 卡库体检" for k, _ in r["warn"])))
    r = audit(row_dash)
    cases.append(("T5 预期下次=—→跳过（一次性惯例）",
                  not r["red"] and any(k == "🧬 切片管道复检" for k, _ in r["skip"])))
    # 行序＝先真账行后污染行：⛔反向。顶替只在污染行位于文档末尾时发生
    #   （core 倒序取首命中／本件取 own[-1]，同向），反向摆则变异体测不出东西。
    r = audit("| 2026-11-03 | 🗂️ 卡库体检 | ✅ | 首拍 | 2026-12-01 |\n" + row_pollute)
    cases.append(("T6 摘要列污染负例：🗂️ 仍红且📊仍绿（类型列判据不被顶替）",
                  any(k == "🗂️ 卡库体检" for k, _ in r["red"])
                  and any(k == "📊 系统日志蒸馏" for k, _ in r["green"])))
    r = audit(row_ok)
    cases.append(("T7 类型从未落账（🔄 无行）→跳过并点名原因",
                  any(k == "🔄 统一蒸馏管道" and "零命中" in d for k, d in r["skip"])))
    for name, ok in cases:
        print(f"  夹具 {name}：{'✅' if ok else '❌'}")
        rc = rc or (0 if ok else 1)

    # T8：薄包装（注入本文件类型册）与直调 core 必须同名单——防"包装传错册/参数错位"这种
    #     搬移期最容易犯的错（下沉之后包装是唯一的旧入口，它错了整套下游都静默失准）
    t8_body = hdr + "| 2026-11-03 | 🗂️ 卡库体检 | ✅ | 首拍 | 2026-12-01 |\n" + row_pollute
    ok8 = ([k for k, _ in seal_audit(t8_body, today)["red"]]
           == [k for k, _ in _load_core().seal_audit(t8_body, DISTILLATION_TYPES, today)["red"]]
           and bool([k for k, _ in seal_audit(t8_body, today)["red"]]))
    print(f"  夹具 T8 薄包装≡直调 core 且非空（防类型册漂移）：{'✅' if ok8 else '❌'}")
    rc = rc or (0 if ok8 else 1)

    # ── 变异：类型归属短路 → T6 同一输入必**丢掉** 🗂️ 红（证明夹具真在测此腿）──
    # ⚠️ 2026-12-03 判据下沉后，置哑必须打在**判据所在模块**（core）上。打在薄包装里一个已不存在的
    #    同名变量，判据照跑不误，夹具仍报「变异被抓」＝仪器没接线却显示有读数（铁律-021⑤b）。
    _cm = _load_core()
    real = _cm._row_type_hit
    t6_body = "| 2026-11-03 | 🗂️ 卡库体检 | ✅ | 首拍 | 2026-12-01 |\n" + row_pollute
    try:
        _cm._row_type_hit = lambda raw_type, cfg: True      # 整行式＝类型列判等失效
        mutated = [k for k, _ in _cm.seal_audit(hdr + t6_body, DISTILLATION_TYPES, today)["red"]]
    finally:
        _cm._row_type_hit = real
    normal = [k for k, _ in seal_audit(hdr + t6_body, today)["red"]]
    lost = "🗂️ 卡库体检" in normal and "🗂️ 卡库体检" not in mutated
    print(f"  变异体 类型列判等短路→红集 {normal} → {mutated}"
          f"（🗂️ 应被顶替消失·否则夹具没摸到判据）：{'✅' if lost else '❌'}")
    rc = rc or (0 if lost else 1)
    print("MUT:" + ("OK" if rc == 0 else "FAIL") + f" 月拍对账闸自证（8 夹具＋变异 1·判据真源在 core）")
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
        _cp_row, _cp_guide, _, _ = _concept_probe_rows()   # v1.5.1：与 main 同一条组装路径
        if _cp_row:
            overdue.append(_cp_row)
        today_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        _up = check_upcoming(expected_dates)
        if _cp_guide:
            _up.append(_cp_guide)
        todo_section = generate_todo_section(overdue, today_str, _up)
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
        exit(run_self_test() or run_seal_test())
    if "--seal-check" in sys.argv:
        # v1.4 月拍消费对账（病根注释见 seal_audit 上方 v1.4 段）
        # 用法：月度蒸馏批**收口前**跑一次；exit 3＝有到期未落账项＝⛔不得宣布"月度蒸馏完成"。
        # ⛔与每日巡检（main）口径故意不同：巡检防晨间假红（到期当天不提醒），
        #   本件防收口假绿（到期当天未落账即红）——合并成一个布尔就是 12-01 事故的机制根因。
        try:
            if not DISTILLATION_CENTER.exists():
                print(f"❌ 蒸馏中心不存在: {DISTILLATION_CENTER}（本件 fail-closed，⛔静默放行）")
                exit(1)
            rc_s = seal_check(DISTILLATION_CENTER.read_text(encoding="utf-8"))
            rc_l = l3_seal_gate()
            exit(rc_s if rc_s else rc_l)
        except Exception as e:
            print(f"❌ 月拍对账执行失败，按红处理（rc=3）: {e!r}")
            exit(_load_core().EXIT_SEAL_RED)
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
