#!/usr/bin/env python3
"""
finalize_diary.py — 日记封口脚本（物理约束·模型无关）

用法：
  python3 scripts/finalize_diary.py --date 2026-07-24

功能（原子化·不可拆分）：
  1. 读取当天日记，校验 5 个核心 SECTION 非空
  2. 生成次日骨架（复用 create_skeleton 逻辑，幂等）
  3. 将今日「明日目标」写入次日骨架续接锚点
  4. stdout 输出 JSON 确认块（AI 输出格式物理依赖此数据）

退出码：
  0 = 封口成功
  1 = 文件缺失 / 参数非法 / 日记完整性校验失败（缺失 SECTION，多路径共用）
  2 = 次日骨架生成失败
  3 = 概念进料门禁阻断（当日无 ingest 条目且未显式 --skip-ingest·v3.20.1）
  4 = 评级门禁阻断（rating 为待评定/非法值 或 rating_reason 为空·v3.22.0 无跳过选项）
  5 = 参数错误（argparse 缺参/未知参数；日期格式非法归 exit 1·2026-09-01 实测复核）
  6 = 格式门禁阻断（v4.1.0 全模块格式校验不过：速读层/含金量/睡眠紧凑/心情/伙伴建议/来源/有才显示/结尾/年度进度条·2026-08-07 认可"格式合规从AI自律下沉为物理校验"）
  8 = 反思沉淀门禁阻断（当日封口且系统日志有实质条目但 [童灵思考]=0 且未显式 --skip-reflection·
      v3.57.8 装闸 / v3.57.9 加补录豁免；封口日早于真实今天 → 自动 backfill 放行并落系统日志留痕，
      不再要求人工带 flag；7 已退役不复用）
  9 = 环境自检失败（沙箱假python/假HOME·2026-09-03 从 exit 2 拆出后曾记 7，2026-10-23 与实现统一为 9；7 不再使用）

  ⚠️ 版本命名空间注：上方 v4.1.0 = finalize_diary 内置格式校验模块自身的版本号，
  与 Skill 主版本（SKILL.md frontmatter version，如 3.44.x）独立演进，勿混淆。

设计原理（Poka-Yoke 接触法）：
  AI 的"日记完成"输出必须包含本脚本产出的灵感原文。
  不调本脚本 = 拿不到灵感 = 输出格式不完整 = 完整性锁不通过。
  模型无关——无论什么 LLM 都无法绕过这个物理约束。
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
import calendar
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# === Import create_skeleton 核心函数 ===
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbenv  # 环境自愈：破除沙箱 HOME 劫持
from create_skeleton import (
    build_skeleton,
    diary_path_for_date,
    weekday_cn,
    DIARY_BASE,
)

# 概念进料 log 路径改用 dbenv 解析（破除沙箱 HOME 污染）
FED_LOG = dbenv.HOME / "[记忆共享中心]" / "脚本中心" / "知识联邦引擎" / "log.md"  # v3.52.7 路径修复：原缺"脚本中心"导致 FED_LOG 恒不存在→封口恒报"引擎不可用"
FED_LOG_LEGACY = dbenv.HOME / "[记忆共享中心]" / "知识联邦引擎" / "log.md"  # 旧位置回退（迁移前）

# === 常量 ===
REQUIRED_SECTIONS = [
    ("SLEEP", "睡眠质量"),
    ("GOALS", "今日工作"),
    ("MOOD_ENERGY", "心情与能量"),
    ("INSIGHTS", "今日感悟"),
    ("SUMMARY", "今日总结"),
]

# 判定 SECTION 为空的标志词（骨架占位符）
EMPTY_MARKERS = [
    "待填写", "待明早数据", "待晚间复盘", "⚠️ 待",
    "（待填写）", "— | —",
]


def read_concept_cursor():
    """读概念管道连续闭合游标 last_batch_date（.batch_state.json·与 log.md 同目录）。
    引擎不在 / 状态文件缺失 / 不可读 → None（端用户无引擎属正常·跳过本门禁）。"""
    for fed in (FED_LOG, FED_LOG_LEGACY):
        st = fed.parent / ".batch_state.json"
        if fed.exists() and st.exists():
            try:
                return (json.loads(st.read_text(encoding="utf-8")).get("last_batch_date") or "") or None
            except Exception:
                return None
    return None


def read_concept_ingest(date: datetime.date, ingest_date: datetime.date = None):
    """读知识联邦 log.md 的 ingest 条目。
    date=日记日期；ingest_date=实际抽取日（补录场景，默认同 date）。
    返回: (status, text)
      status: "ok"=有条目(含合法跳过) / "missing"=引擎在但查询日无条目 / "no-engine"=引擎不可用
    """
    fed_log = FED_LOG if FED_LOG.exists() else FED_LOG_LEGACY
    if not fed_log.exists():
        return ("no-engine", "⚠️ 知识联邦引擎不可用（分享版无引擎属正常）")
    lookup = ingest_date or date
    try:
        lines = fed_log.read_text(encoding="utf-8").splitlines()
    except Exception as e:
        return ("no-engine", f"⚠️ log.md 读取失败: {e}")
    prefix = f"## [{lookup}] ingest"
    hits = [ln.strip() for ln in lines if ln.strip().startswith(prefix)]
    if hits:
        # 同日期可能有多条 ingest（如先"新增N"、后"合并M"分两次写）
        # 聚合各计数再返回，禁止取 hits[-1]——否则末条"新增0概念"会掩盖真实新增
        # （实证：2026-10-28 先新增4后合并4，旧逻辑取末条误报"新增0概念"·漏洞1根治）
        agg = {"新增": 0, "合并": 0, "拒收": 0, "去重": 0}
        for h in hits:
            for k in agg:
                m = re.search(rf"{k}(\d+)", h)
                if m:
                    agg[k] += int(m.group(1))
        mtime = re.search(r"记录时间[:：]\s*([0-9\-: ]+)", hits[-1])
        last_time = mtime.group(1).strip() if mtime else ""
        note = f"（{len(hits)}次 ingest 已聚合）" if len(hits) > 1 else ""
        text = (f"## [{lookup}] ingest | 新增{agg['新增']}概念 合并{agg['合并']} "
                 f"拒收{agg['拒收']} 去重{agg['去重']} | 记录时间:{last_time}{note}")
        if lookup != date:
            text += f"（补录·ingest 记于 {lookup}）"
        return ("ok", text)
    return ("missing", "⚠️ 概念抽取未跑")


def read_concept_cards(ingest_date: datetime.date) -> list:
    """读概念层卡片，返回 derived_date == ingest_date 的卡片清单（供 §9.1 模块6 数据驱动呈现）。
    返回: [{"id","name","source","owner","definition","derived_date"}, ...]。
    纯读取幂等，单文件失败 skip，不碰抽取脚本。
    漏洞3 根治：把真实卡号/卡名/一句话摘要/来源下发给 AI，模块6 由数据驱动而非记忆驱动（压缩场景不再丢）。
    漏洞5 支撑：source 与 derived_date 一并下发，供跨日补录归属判断。
    """
    concept_dir = dbenv.HOME / "[日记仓库]" / "2-知识库" / "08-概念层"
    cards = []
    if not concept_dir.exists():
        return cards
    target = ingest_date.isoformat()
    for p in sorted(concept_dir.glob("*.md")):
        try:
            t = p.read_text(encoding="utf-8")
        except Exception:
            continue
        parts = t.split("---", 2)
        if len(parts) < 3:
            continue
        fm = parts[1]
        # 简易 frontmatter 解析：支持多行列表（source_cards）
        fm_fields = {}
        cur_key = None
        cur_lines = []
        for line in fm.splitlines():
            m = re.match(r'^([A-Za-z_]+):\s*(.*)$', line)
            if m and not line.startswith(" "):
                if cur_key is not None:
                    fm_fields[cur_key] = "\n".join(cur_lines).strip()
                cur_key = m.group(1)
                cur_lines = [m.group(2)]
            else:
                if cur_key is not None:
                    cur_lines.append(line)
        if cur_key is not None:
            fm_fields[cur_key] = "\n".join(cur_lines).strip()

        def get(k):
            return fm_fields.get(k, "").strip().strip('"')

        if get("derived_date") != target:
            continue
        cid = get("concept_id")
        cname = get("concept_name")
        if not cid or not cname:
            continue
        # source_cards：取列表项（- 开头），拼成逗号分隔；非列表则原样
        raw_src = get("source_cards")
        src_items = re.findall(r'-\s*(.+)$', raw_src, re.M)
        source = "；".join(s.strip().strip('"') for s in src_items) if src_items else raw_src
        cards.append({
            "id": cid,
            "name": cname,
            "source": source,
            "owner": get("source_owner"),
            "definition": get("definition"),
            "derived_date": get("derived_date"),
        })
    return cards


# === 反思沉淀门禁（v3.57.8 新增·日级动作位） ===
# 病根（2026-12-13 实测）：[童灵思考] 通道自 v3.10.15 起在 system-logger 侧只是 ☑SHOULD，
# 写侧无动作位——12-04=23、12-05=13 条由当天那批装闸/TSL 自查活动驱动；活动一停，
# 12-06~12-12 七天 0 条，同期系统日志照写 134 条（通道没坏，是没人走）。
# 判据同源声明：本闸与 `脚本中心/分身/tsl_verify.py` 的 L7-5 读同一个标记（`### ... [童灵思考]`），
# 差异只在口径——tsl_verify=窗口级且做时刻配对（标题后 12 行内「完成：HH:MM」≥since），
# 本闸=日级有无（≥1）且落在每日封口的必经动作位。⛔不新建标记、不新建字段；
# 让行留痕（v3.57.9）复用既有台账=当日系统日志，经 append_log_entry.py 唯一合法通道写入。
REFLECTION_MARKER = "[童灵思考]"
# 排除集按 2026-12-13 实盘 `- **类型**` 取值分布定（12-08：巡检4/告警3；12-11：巡检2/告警1/工程9）。
# 失效方向有意选在"更严"一侧：他端若改用别的类型标签，命中不到本集合 → 计为实质条目 → 闸显形，
# ⛔不会静默免检（静默免检＝把闸做成纸面）。
MECHANICAL_TYPES = {"巡检+自愈", "告警"}


def read_twin_reflection(date: datetime.date):
    """统计当日系统日志的反思标记与实质条目。

    返回 (status, n_refl, n_sub, n_mech, path_str)：
      ok       当日 ≥1 条 [童灵思考]
      exempt   当日无实质条目（零条目 / 仅机械巡检 / 无日志文件与目录）——免检但必须显形
      missing  有实质条目且 [童灵思考]=0 → 门禁阻断
    """
    syslog_dir = dbenv.HOME / "[记忆共享中心]" / "工作日志" / "系统日志"
    path = syslog_dir / f"系统日志_{date.isoformat()}.md"
    if not syslog_dir.is_dir() or not path.is_file():
        return "exempt", 0, 0, 0, str(path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return "exempt", 0, 0, 0, str(path)

    n_refl = n_sub = n_mech = 0
    cur_type = None
    in_entry = False

    def _flush():
        nonlocal n_sub, n_mech
        if not in_entry:
            return
        if (cur_type or "").strip() in MECHANICAL_TYPES:
            n_mech += 1
        else:
            n_sub += 1

    for ln in lines:
        if ln.startswith("### "):
            _flush()
            in_entry = True
            cur_type = None
            if REFLECTION_MARKER in ln:
                n_refl += 1
        elif ln.startswith("## "):
            _flush()
            in_entry = False
            cur_type = None
        elif in_entry and cur_type is None:
            m = re.match(r"^\s*-\s*\*\*类型\*\*\s*[:：]\s*(.+)$", ln)
            if m:
                cur_type = m.group(1)
    _flush()

    if n_refl >= 1:
        return "ok", n_refl, n_sub, n_mech, str(path)
    if n_sub == 0:
        return "exempt", n_refl, n_sub, n_mech, str(path)
    return "missing", n_refl, n_sub, n_mech, str(path)


APPEND_LOG = "技能配置/system-logger/scripts/append_log_entry.py"


def append_reflection_note(gate, sealed, n_sub, n_mech, end_name):
    """把"反思闸被让过"记一行进当日系统日志（既有台账·不建平行账）。

    走 append_log_entry.py 唯一合法通道（时间锚由脚本捕获，AI 碰不到时间值）。
    失败/未给端名/跨件缺失一律降级为 stderr 提示＋可执行命令，⛔不阻断封口——
    封口是主路，留痕是副路；副路故障不得拖死主路。
    """
    script = dbenv.HOME / APPEND_LOG
    cmd_hint = ("printf '%%s' \"$NOTE_BODY\" | python3 %s --tool \"%s\""
                % (script, end_name or "<端名>"))
    if not end_name:
        print("⚠️ 反思闸留痕未落账（未传 --end-name）——请手动补一行：", file=sys.stderr)
        print("   %s" % cmd_hint, file=sys.stderr)
        return "no-tool"
    if not script.is_file():
        print("⚠️ 反思闸留痕跳过：本机无 %s（端用户未装 system-logger？）" % APPEND_LOG, file=sys.stderr)
        return "no-script"
    body = "\n".join([
        "### 反思闸让行（封口日期 %s · %s）" % (sealed, gate),
        "- **工具**：%s" % end_name,
        "- **完成**：<NOW>",
        "- **类型**：系统建设",
        "- **结论**：封口 %s 时反思沉淀门禁未满足（当日实质条目 %d 条、%s=0、机械巡检 %d 条），"
        "以 %s 放行；反思义务不追认历史日，本行为可抽检留痕。" % (
            sealed, n_sub, REFLECTION_MARKER, n_mech, gate),
        "- **来源**：🟢验证（finalize_diary.py Step 1.55 判据读数）",
        "- **置信度**：🟢A",
    ])
    cmd = [dbenv.real_python_cmd(), str(script), "--tool", end_name,
           "--logdir", str(dbenv.HOME / "[记忆共享中心]" / "工作日志" / "系统日志")]
    try:
        r = subprocess.run(cmd, input=body, capture_output=True, text=True, timeout=60)
    except Exception as e:
        print("⚠️ 反思闸留痕调用异常：%s——请手动补一行：%s" % (e, cmd_hint), file=sys.stderr)
        return "error"
    if r.returncode != 0:
        print("⚠️ 反思闸留痕写入失败（rc=%s）：%s" % (
            r.returncode, (r.stderr or r.stdout or "").strip()[:200]), file=sys.stderr)
        print("   手动补：%s" % cmd_hint, file=sys.stderr)
        return "fail"
    print("✅ 反思闸让行已落当日系统日志一行（rc=0·seal 见下）", file=sys.stderr)
    return "ok"


def read_diary(date: datetime.date) -> str:
    """读取指定日期的日记文件内容"""
    path = diary_path_for_date(date)
    if not path.exists():
        print(f"❌ 日记文件不存在: {path}", file=sys.stderr)
        sys.exit(1)
    return path.read_text(encoding="utf-8")


def extract_section(content: str, section_name: str) -> str:
    """提取指定 SECTION 的内容（从标记到下一个 --- 分隔线）"""
    pattern = rf'<!-- SECTION: {section_name} -->\n(.*?)(?=\n---|\Z)'
    m = re.search(pattern, content, re.DOTALL)
    if m:
        return m.group(1).strip()
    return ""


def is_section_filled(section_content: str) -> bool:
    """判断 SECTION 是否有实际内容（非空且非占位符）"""
    if not section_content:
        return False
    # 去掉标题行后看剩余内容
    lines = [l.strip() for l in section_content.split('\n')
             if l.strip() and not l.strip().startswith('#')]
    if not lines:
        return False
    # 检查是否全是占位符
    text = '\n'.join(lines)
    for marker in EMPTY_MARKERS:
        text = text.replace(marker, "")
    # 去掉表格框架（|---|）和空表格行
    text = re.sub(r'\|[-\s:]+\|', '', text)
    text = re.sub(r'\|\s*\|', '', text)
    text = text.replace('|', '').replace('>', '').replace('-', '').strip()
    return len(text) > 5  # 至少有一些有意义的内容


def validate_diary(content: str) -> list:
    """校验日记核心 SECTION，返回缺失列表"""
    missing = []
    for section_id, section_name in REQUIRED_SECTIONS:
        section_content = extract_section(content, section_id)
        if not is_section_filled(section_content):
            missing.append(section_name)
    return missing


def extract_tomorrow_goals(content: str) -> str:
    """从今日日记中提取「明日目标」内容"""
    pattern = r'<!-- SECTION: TOMORROW -->.*?##[^\n]*\n(.*?)(?=\n---|\Z)'
    m = re.search(pattern, content, re.DOTALL)
    if m:
        text = m.group(1).strip()
        # 去掉 > 引用标记和"待晚间复盘"占位符
        if "待晚间复盘" in text or not text:
            return ""
        # 提取要点，合并为一行（v3.52.10 去噪：⛔表头/分隔线/小标题/规则注不进锚点）
        items = []
        for line in text.split('\n'):
            raw = line.strip()
            if not raw or raw.startswith('#') or raw.startswith('📌'):
                continue
            if raw.startswith('|'):
                cells = [c.strip() for c in raw.strip('|').split('|')]
                if len(cells) >= 2 and cells[0].isdigit():
                    task = cells[1]
                    if task and "待" not in task:
                        items.append(task)
                continue
            body = raw.lstrip('->•● ')
            if body and "待" not in body:
                items.append(body)
        return " / ".join(items[:3]) if items else ""
    return ""


def extract_rating(content: str) -> str:
    """从日记 YAML 提取评级"""
    m = re.search(r'^rating:\s*"?([^"\n]+)"?', content, re.MULTILINE)
    if m:
        r = m.group(1).strip()
        return r if r != "待评定" else "未评定"
    return "未评定"


VALID_RATINGS = {"S", "A", "B", "C", "N"}  # achievement-rules.md 定义的全部合法等级（YAML存储层仅核心字母，+/-修饰符只入callout）


def extract_rating_reason(content: str) -> str:
    """从日记 YAML 提取评级理由"""
    m = re.search(r'^rating_reason:\s*"?([^"\n]*)"?', content, re.MULTILINE)
    return m.group(1).strip() if m else ""


def rating_callout_type(rating: str) -> str:
    """评级 → callout 分色类型（v3.33 唯一版：S/A→success、B→note、C→warning、N→info）"""
    if rating in ("S", "A"):
        return "success"
    if rating == "B":
        return "note"
    if rating == "C":
        return "warning"
    return "info"


def fill_rating_callout(content: str, rating: str, reason: str) -> str:
    """回填正文「待评定」占位为正文 callout 分色评级（物理写入，消除 AI 漏填隐患）。
    若正文已是正确的分色 callout 则保持不变（幂等）。"""
    ctype = rating_callout_type(rating)
    new_line = f"> [!{ctype}] 🏆 今日含金量：**{rating}**（{reason}）"
    # 匹配旧的「待评定」占位或旧的任意分色 callout（无论评级是否一致，统一按 YAML 重写）
    pattern = re.compile(
        r'^>\s*\[!(?:success|note|warning|info)\]\s*🏆 今日含金量：\*\*[^\*]*\*\*（[^）]*）',
        re.MULTILINE,
    )
    if pattern.search(content):
        return pattern.sub(new_line, content, count=1)
    return content


def check_speedread(content: str) -> list:
    """速读层格式校验（v3.33.0 + v4.0.0·2026-08-07 诊断：8/2、8/3 速读层空白/格式漂移）。
    返回违规列表；空列表=通过。
    校验项：
      1. 速读层标题存在（模板一致性）
      2. 速读层区域不含『待晚间复盘』占位符（未生成=头版空白）
      3. 速读层区域含信号表表头 `| 信号 |`（格式唯一版=表格版，禁文本版漂移）
      4. 速读层区域含 7天趋势 sparkline 行（v4.0.0 零依赖可视化·`📈 近7天趋势`）
    """
    violations = []
    m = re.search(r'【今日速读[^\n]*】\n(.*?)(?=\n---|\Z)', content, re.DOTALL)
    if not m:
        return ["速读层标题缺失（模板不一致）"]
    section = m.group(1)
    if "待晚间复盘" in section:
        violations.append("速读层仍为『待晚间复盘』占位符（未生成）")
    if "| 信号 |" not in section:
        violations.append("速读层缺信号对比表（| 信号 | 表头）——非表格版格式")
    if "近7天趋势" not in section:
        violations.append("速读层缺 7天趋势 sparkline 行（📈 近7天趋势）——v4 零依赖可视化未生成")
    if "📅 今年已过" not in section or "█" not in section:
        violations.append("速读层年度进度行缺 20 格进度条（v4.1.0：📅 今年已过 ██████░░ {P}% (Day N/365)）")
    return violations


def check_advice_section(content: str, require_present: bool = False) -> list:
    """伙伴建议三段式+署名校验（v3.52.7 抽出·--check-advice 严格模式复用）"""
    v = []
    m = re.search(r'<!-- SECTION: BUDDY_ADVICE -->\n(.*?)(?=\n---\s*\n?$)', content, re.DOTALL)
    adv = m.group(1) if m else ''
    if not adv or "待晚间复盘" in adv:
        if require_present:
            v.append("伙伴建议未写（封口后必须补写并跑 --check-advice）")
        return v
    for k in ["我看见的", "我想问的", "需关注"]:
        if k not in adv:
            v.append(f"伙伴建议缺「{k}」（仅👁️/❓/📌三段式）")
    # emoji 区间须含 Misc Symbols/Dingbats（U+2600-27BF，如 ⚡=U+26A1）+ 常用 Emoji 区
    # 根治 2026-10-29：原正则仅认 U+1F000-1FAFF，把 5-8 月主力署名「WorkBuddy ⚡」
    # 判为缺署名，迫使执行者改挂他端 emoji（🦞 实为 Qclaw 专属）→ 权威源被实现细节绑架。
    # 已 dry-run 验证：195 行真样本零回归，负样本（无 emoji 行）仍不命中。
    if not re.search(r'^—— .*[\u2600-\u27BF\u2B00-\u2BFF\U0001F000-\U0001FAFF]', adv, re.M):
        v.append("伙伴建议缺署名（—— 你的 {动态前缀} {工具名} {emoji}）")
    return v


def check_diary_format(content: str) -> list:
    """全模块格式门禁（v4.1.0·2026-08-07 认可：格式合规从 AI 自律下沉为物理校验）。
    返回违规列表；空列表=通过。逐模块对照 diary-template.md v4 标准。"""
    v = check_speedread(content)  # 速读层：标题/占位符/信号表/sparkline/进度条
    # 含金量行：callout 分色 + 评级 + 括号理由（评级必须为合法等级字母，杜绝「待评定」占位漏网）
    if not re.search(r'^>\s*\[!(?:success|note|warning|info)\]\s*🏆 今日含金量：\*\*(?:S|A|B|C|N)\*\*（', content, re.M):
        v.append("含金量行非 callout 分色格式（[!success/note/warning/info] 🏆 **S/A/B/C/N**（理由））")
    # 睡眠区：紧凑三件套（无文字墙残留）+ 评级行 + 有设备字符条
    m = re.search(r'<!-- SECTION: SLEEP -->\n(.*?)(?=\n<!-- SECTION:|\Z)', content, re.DOTALL)
    if m:
        sec = m.group(1)
        for k in ["睡眠目标预设", "各阶段明细", "一致性复盘", "日记评级联动"]:
            if k in sec:
                v.append(f"睡眠模块含文字墙残留「{k}」（v4 紧凑三件套：指标表+字符条+评级行）")
        if "最终睡眠质量客观评级" not in sec:
            v.append("睡眠模块缺「最终睡眠质量客观评级」行")
        if "估算" not in sec and "📊 睡眠结构" not in sec:
            v.append("有设备日睡眠缺字符条形图（📊 睡眠结构）")
    # YAML sleep_duration 单位门禁（v4.2.0·2026-08-25根治：AI曾写入分钟数如390而非小时数如6.5·diary-template.md规范单位=小时）
    m_sd = re.search(r'^\s*sleep_duration:\s*([\d.]+)', content, re.M)
    if m_sd:
        sd_val = float(m_sd.group(1))
        if sd_val > 24:
            v.append(f"YAML sleep_duration 单位错误（值={sd_val}>24，应为小时数如6.5，禁止分钟数如{int(sd_val)}·diary-template.md规范）")
        elif sd_val == 0:
            v.append("YAML sleep_duration 为0（睡眠数据未填写）")
    # 心情区：三分三行 + 生理状态分 + 联动分析
    m = re.search(r'<!-- SECTION: MOOD_ENERGY -->\n(.*?)(?=\n---\n\n<!-- SECTION:|\Z)', content, re.DOTALL)
    mood = m.group(1) if m else ''
    if mood:
        for k in ["**⚡ 精力**：预测", "**🧘 平静**：预测", "**😌 满意**：实测", "生理状态分", "联动分析"]:
            if k not in mood:
                v.append(f"心情模块缺「{k}」（模板：三分维度三行+生理状态分+联动分析）")
    # 伙伴建议：三段式 + 署名（v3.52.7 抽为独立函数·供 --check-advice 复用）
    v.extend(check_advice_section(content, require_present=False))
    # 灵感来源限字
    for line in content.split("\n"):
        if line.strip().startswith("> 来源：") and len(line.strip()) > 30:
            v.append("灵感来源行超长（>30字，v4 限一行≤15字·书名+来源）")
    # 有才显示：里程碑/悬置空表残留
    m = re.search(r'<!-- SECTION: MILESTONES -->\n(.*?)(?=\n<!-- SECTION:|\Z)', content, re.DOTALL)
    if m and re.search(r'\|\s*—\s*\|\s*—\s*\|\s*—\s*\|', m.group(1)):
        v.append("里程碑为空表未省略（v4 有才显示：无变更整块删）")
    m = re.search(r'<!-- SECTION: SUSPENSION -->\n(.*?)(?=\n<!-- SECTION:|\Z)', content, re.DOTALL)
    if m and re.search(r'\|\s*1\s*\|\s*\|\s*\|\s*\|\s*悬置\(未闭合\)\s*\|', m.group(1)) and "T5" not in m.group(1):
        v.append("悬置区为空表未省略（v4 有才显示：无残差整块删）")
    # 结尾铁律
    if not content.rstrip().endswith("---"):
        v.append("日记结尾非 `---`（v4 结尾铁律：署名 + ---）")
    return v


def extract_inspiration_from_file(path: Path) -> str:
    """从骨架文件中提取灵感闪现原文"""
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8")
    m = re.search(r'💡\s*\*\*灵感闪现\*\*：(.+?)(?:\n|$)', text)
    if m:
        quote = m.group(1).strip()
        if "待填入" not in quote:
            return quote
    return ""


def write_anchor_to_skeleton(skeleton_path: Path, anchor_text: str):
    """将续接锚点写入次日骨架（v3.52.9：正则整行覆盖，不限于空占位符）"""
    if not skeleton_path.exists() or not anchor_text:
        return
    content = skeleton_path.read_text(encoding="utf-8")
    new_line = f'> 📌 昨天说今天要做：{anchor_text}'
    content2, n = re.subn(r'^> 📌 昨天说今天要做：.*$', new_line, content, count=1, flags=re.M)
    if n:
        skeleton_path.write_text(content2, encoding="utf-8")


def main():
    # ─── 环境自检（第一性原理根治·沙箱假 python 拒绝空跑·exit 码族统一：环境故障=9）───
    if not dbenv.self_check(verbose=True):
        sys.exit(9)
    parser = argparse.ArgumentParser(description='日记封口（物理约束）')
    parser.add_argument('--date', required=True, help='当天日期，格式 YYYY-MM-DD')
    parser.add_argument('--skip-ingest', action='store_true',
                        help='显式跳过概念进料门禁（有痕跳过·封口块将如实标注未跑）')
    parser.add_argument('--skip-reflection', action='store_true',
                        help='显式跳过反思沉淀门禁（仅当日封口适用；早于今天的封口自动走 backfill·均落系统日志留痕）')
    parser.add_argument('--end-name', default=None,
                        help='执行封口的端名（须为 system-logger 工具白名单值，如 "Qoder Desktop"）'
                             '——反思闸让行时用它经 append_log_entry.py 落一行台账；未传则降级为 stderr 提示+可执行命令')
    parser.add_argument('--ingest-date', default=None,
                        help='概念进料查询日期（补录场景：ingest 记在实际抽取日，默认=--date）')
    parser.add_argument('--check-advice', action='store_true',
                        help='仅校验伙伴建议三段式+署名（封口后写建议时单独跑·未写即红）')
    try:
        args = parser.parse_args()
    except SystemExit as e:
        # argparse 参数错误默认 exit 2——与语义 exit 2（次日骨架生成失败）冲突
        # 重映射为专用 exit 5（参数错误·2026-08-10 第一性原理根治：exit 数字语义唯一）
        # --help 的 SystemExit(0) 必须原样放行（v3.52.6·否则 help 被误报为参数错误）
        if e.code == 0:
            raise
        raise SystemExit(5)

    try:
        today = datetime.date.fromisoformat(args.date)
    except ValueError as e:
        print(f"❌ 日期格式错误: {e}", file=sys.stderr)
        sys.exit(1)

    # === Step 1: 读取并校验今日日记 ===
    diary_content = read_diary(today)

    if args.check_advice:
        v = check_advice_section(diary_content, require_present=True)
        if v:
            print("❌ 伙伴建议校验失败：", file=sys.stderr)
            for x in v:
                print("   - %s" % x, file=sys.stderr)
            sys.exit(6)
        print("ADVICE:OK 伙伴建议三段式+署名通过")
        sys.exit(0)

    missing = validate_diary(diary_content)

    if missing:
        print(f"❌ 日记完整性校验失败，以下 SECTION 为空:", file=sys.stderr)
        for s in missing:
            print(f"   - {s}", file=sys.stderr)
        print(f"请先补齐以上内容，再调用本脚本封口。", file=sys.stderr)
        sys.exit(1)

    # === Step 1.5: 概念进料门禁（D-F9 · v3.20.1 物理阻断） ===
    ingest_lookup = today
    if args.ingest_date:
        try:
            ingest_lookup = datetime.date.fromisoformat(args.ingest_date)
        except ValueError:
            print(f"❌ --ingest-date 格式错误: {args.ingest_date}", file=sys.stderr)
            sys.exit(1)
    ingest_status, ingest_text = read_concept_ingest(today, ingest_lookup)
    if ingest_status == "missing" and not args.skip_ingest:
        print("❌ 概念进料门禁：知识联邦 log.md 无当日 ingest 条目。", file=sys.stderr)
        print("   先执行工作流C步骤5.5：extract_concepts.py prepare → AI抽概念 → commit", file=sys.stderr)
        print("   （无源日 prepare 会自动写 skipped 条目，同样可过门禁）", file=sys.stderr)
        print("   确需跳过：加 --skip-ingest（封口块将如实标注'未跑·显式跳过'）", file=sys.stderr)
        sys.exit(3)
    if ingest_status == "missing" and args.skip_ingest:
        ingest_text = "⚠️ 概念抽取未跑（--skip-ingest 显式跳过）"

    # === Step 1.52: 概念日闭合门禁（2026-12-25·根治「空洞日攒到月检」） ===
    # 病根：1.5 只查「当日有没有 ingest 条目」，当日跑过 5.5 就过；但概念账的连续闭合尾
    #   （.batch_state.json last_batch_date）可能没跟上（跳过/半跑/未收口），欠账一直攒到
    #   月检 31 天到期才被发现（实证 2026-12-24：8 个空洞日）。
    # 判据：last_batch_date 必须 ≥ 昨天（日记日期-1）。当晚 5.5 的 prepare 是补齐式窗口
    #   （从 cursor+1 全量含欠账天），commit 后 cursor 恰好=昨天 → 正常日必过；
    #   不过 → exit 3，先把欠账天一起补掉再封口（⛔ --skip-ingest 不绕本闸）。
    _cur = read_concept_cursor()
    if _cur:
        try:
            _curd = datetime.date.fromisoformat(_cur[:10])
        except ValueError:
            _curd = None
        _floor = today - datetime.timedelta(days=1)
        if _curd is not None and _curd < _floor:
            _gap = (_floor - _curd).days
            print("❌ 概念日闭合门禁：概念账未闭合到昨天（last_batch_date=%s，应 ≥ %s，欠 %d 天）。"
                  % (_cur[:10], _floor.isoformat(), _gap), file=sys.stderr)
            print("   先走步骤5.5：extract_concepts.py prepare（补齐式窗口自动从 cursor+1 全量含欠账天）→ AI抽概念 → commit", file=sys.stderr)
            print("   补完再重跑 finalize_diary.py。", file=sys.stderr)
            sys.exit(3)

    # v3.57.9 变更注记：①补录豁免——封口日早于真实今天时 missing 不再 exit 8，改记 backfill
    #   （历史日的反思不可追认，且不能逼执行者记 flag）；②skipped/backfill 均经
    #   append_log_entry.py 落一行进当日系统日志（既有台账），端名由 --end-name 显式传入，
    #   缺失或写入失败一律降级为 stderr 提示＋可执行命令，不阻断封口。
    # === Step 1.55: 反思沉淀门禁（v3.57.8 物理阻断·有痕跳过） ===
    # 落点选择理由：反思的natural cadence 是"当天收口"，而封口是每日必经动作位；
    # 装在 append_log_entry.py 会把每条普通日志都变成需配套反思（噪音税），故不装那侧。
    refl_status, n_refl, n_sub, n_mech, refl_path = read_twin_reflection(today)
    # 补录判定（v3.57.9）：封口日期早于真实今天 ⇒ 当晚的反思时机已过，补写历史日
    # =把今天的认知记成那天的认知（假顿悟同型），故不硬红、改记 backfill 留痕。
    # ⚠️代价如实声明：跨午夜封昨日业务日（铁律-008 跨午夜场景）也落 backfill 而非红——
    #   这是免假红的代价，但每次 backfill 都进系统日志，一周内频次本身成为审计对象。
    is_backfill = (today < datetime.date.today())
    refl_note = "not-needed"  # 让行留痕落账状态：ok/no-tool/no-script/fail/error/not-needed
    if refl_status == "missing" and not is_backfill and not args.skip_reflection:
        print("❌ 反思沉淀门禁：当日系统日志有 %d 条实质条目，%s 为 0。" % (n_sub, REFLECTION_MARKER), file=sys.stderr)
        print("   明细：%s（机械巡检类另计 %d 条，不计入门槛）" % (refl_path, n_mech), file=sys.stderr)
        print("   补一条（唯一合法通道，⛔手写标题——手写=标记与内容不符，蒸馏分流即失真）：", file=sys.stderr)
        print("     printf '%s' \"$ENTRY_BODY\" | python3 [记忆共享中心]/技能配置/system-logger/scripts/append_log_entry.py --tool <端名> --reflection", file=sys.stderr)
        print("   确需跳过：加 --skip-reflection（封口 JSON 将如实标注 reflection_gate=skipped，不静默放行）", file=sys.stderr)
        sys.exit(8)
    if refl_status == "exempt":
        print("ℹ️ 反思闸免检：当日无实质条目（机械巡检 %d 条·实质 0 条·反思 %d 条）；判据源 %s"
              % (n_mech, n_refl, refl_path), file=sys.stderr)
    refl_gate = {"missing": "blocked", "exempt": "exempt", "ok": "ok"}[refl_status]
    if refl_status == "missing" and is_backfill:
        refl_gate = "backfill"
        print("⚠️ 反思闸按补录放行：封口日 %s 早于今天，当日实质条目 %d 条、%s=0"
              "（reflection_gate=backfill·封口块须原样呈现·让行留痕见下）"
              % (today.isoformat(), n_sub, REFLECTION_MARKER), file=sys.stderr)
        refl_note = append_reflection_note("backfill", today.isoformat(), n_sub, n_mech, args.end_name)
    if refl_status == "missing" and not is_backfill and args.skip_reflection:
        refl_gate = "skipped"
        print("⚠️ 反思闸显式跳过：当日实质条目 %d 条、%s=0（封口 JSON reflection_gate=skipped·封口块须原样呈现·让行留痕见下）"
              % (n_sub, REFLECTION_MARKER), file=sys.stderr)
        refl_note = append_reflection_note("skipped", today.isoformat(), n_sub, n_mech, args.end_name)


    # 漏洞3 修复：把真实卡数据下发给 AI，模块6 由数据驱动（非记忆驱动·压缩场景不再丢）
    concept_cards = read_concept_cards(ingest_lookup) if ingest_status == "ok" else []
    concept_module_required = len(concept_cards) > 0
    if concept_module_required:
        print("🔒 概念卡已抽取（%d 张）·封口对话「🧠 今日新增概念卡」模块为【必做·不可省略】" % len(concept_cards), file=sys.stderr)
        print("   §9.1 模块6 须逐张呈现：**C-XXX 概念名**：一句话摘要（≤30字）·数据见 JSON concept_cards（id/name/definition/source）", file=sys.stderr)
        print("   ⛔DO NOT 因对话压缩/截断而丢弃该模块；若 --ingest-date≠日记日，source 非当日的卡须标注（补录·source X-XX-XX）", file=sys.stderr)

    # === Step 1.6: 评级门禁（v3.22.0 物理阻断·无跳过选项） ===
    # 背景：2026-07-31 错评事故（适用不存在的"番茄<16硬项"）+ 2026-07-10 待评定漏网封口。
    # 评级=全流程含金量最高判定，文本层门禁可被跳（7/26 实证），故下沉脚本层。
    # 设计：不提供 --skip 选项——评级无合法跳过场景（休整日有 N 级，不存在"不评级的日记"）。
    diary_rating = extract_rating(diary_content)
    diary_rating_reason = extract_rating_reason(diary_content)
    if diary_rating not in VALID_RATINGS:
        print(f"❌ 评级门禁：rating 当前为「{diary_rating}」，合法值为 S/A/B/C/N（不带引号·不带+/-）。", file=sys.stderr)
        print("   评级前先 Read references/achievement-rules.md（唯一权威源）+ sleep-module.md §四，再回填 YAML。", file=sys.stderr)
        sys.exit(4)
    if not diary_rating_reason:
        print("❌ 评级门禁：rating_reason 为空——评级必须附可追溯理由（引条款依据），否则拒绝封口。", file=sys.stderr)
        sys.exit(4)

    # === Step 1.65: 回填正文含金量 callout（v3.40.2 新增·消除 AI 漏填「待评定」占位） ===
    # 在格式门禁前先按 YAML 评级重写正文「待评定」占位，保证正文与 YAML 一致。
    diary_content = fill_rating_callout(diary_content, diary_rating, diary_rating_reason)
    diary_path = DIARY_BASE / today.strftime("%Y-%m") / f"{today}.md"
    diary_path.write_text(diary_content, encoding="utf-8")
    print(f"✅ 正文含金量 callout 已回填为「{diary_rating}」（{rating_callout_type(diary_rating)}）", file=sys.stderr)

    # === Step 1.7: 全模块格式门禁（v4.1.0 物理阻断·无跳过选项） ===
    # 背景：2026-08-07 诊断"格式合规无物理约束、靠AI自律不可靠"——8/2/3 速读层空白、
    # 8/5/6 格式漂移、8/1 睡眠文字墙、伙伴建议4种格式并存、W31 错误信息抄4天。
    # 修法：把"模板格式"从文本层指导下沉为脚本层物理校验，与评级门禁(exit 4)同级。
    format_violations = check_diary_format(diary_content)
    if format_violations:
        print("❌ 格式门禁：日记未达 diary-template.md v4 模板标准：", file=sys.stderr)
        for vv in format_violations:
            print(f"   - {vv}", file=sys.stderr)
        print("   按模板逐模块修正后重新封口（速读层/含金量/睡眠紧凑/心情/伙伴建议/来源/有才显示/结尾/年度进度条）。", file=sys.stderr)
        sys.exit(6)

    # === Step 2: 生成次日骨架（幂等） ===
    tomorrow = today + datetime.timedelta(days=1)
    tomorrow_str = str(tomorrow)
    tomorrow_path = DIARY_BASE / tomorrow.strftime("%Y-%m") / f"{tomorrow}.md"

    if tomorrow_path.exists():
        print(f"ℹ️ 次日骨架已存在（幂等跳过）: {tomorrow_path}", file=sys.stderr)
    else:
        try:
            skeleton = build_skeleton(tomorrow_str)
            tomorrow_path.parent.mkdir(parents=True, exist_ok=True)
            tomorrow_path.write_text(skeleton, encoding="utf-8")
            print(f"✅ 次日骨架已生成: {tomorrow_path}", file=sys.stderr)
        except Exception as e:
            print(f"❌ 次日骨架生成失败: {e}", file=sys.stderr)
            sys.exit(2)

    # === Step 3: 写入续接锚点 ===
    anchor = extract_tomorrow_goals(diary_content)
    if anchor:
        write_anchor_to_skeleton(tomorrow_path, anchor)
        print(f"✅ 续接锚点已写入次日骨架", file=sys.stderr)

    # === Step 4: 提取确认数据并输出 JSON ===
    inspiration = extract_inspiration_from_file(tomorrow_path)
    rating = extract_rating(diary_content)

    # === Step 5: 计算年度进度 ===
    day_of_year = today.timetuple().tm_yday
    days_in_year = 366 if calendar.isleap(today.year) else 365
    year_progress = round(day_of_year / days_in_year * 100, 1)
    # 生成进度条（20格）
    filled = int(year_progress / 5)
    bar = '█' * filled + '░' * (20 - filled)
    year_progress_display = f"{bar} {year_progress}% (Day {day_of_year}/{days_in_year})"

    result = {
        "status": "sealed",
        "today": str(today),
        "today_rating": rating,
        "tomorrow_skeleton": f"{tomorrow}.md",
        "tomorrow_inspiration": inspiration,
        "tomorrow_anchor": anchor if anchor else "（今日未设明日目标）",
        "year_progress": year_progress_display,
        "concept_ingest": ingest_text,
        "concept_module_required": concept_module_required,
        "concept_cards": concept_cards,
        "reflection_gate": refl_gate,
        "reflection_note": refl_note,
        "reflection_counts": {"reflections": n_refl, "substantive": n_sub,
                              "mechanical": n_mech, "source": refl_path},
    }

    # stdout 输出 JSON — AI 必须从此处取数据填入封口确认块
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
