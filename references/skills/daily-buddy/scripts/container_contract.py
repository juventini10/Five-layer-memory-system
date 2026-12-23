#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
container_contract.py — 「最伟大的我」容器契约（单一真源）

定位：八容器的**定义**与**判定**只住这一个文件。
  - distill_containers.py（骨架生成+校验）import 本件
  - finalize_report.py（月报终检）import 本件
  - ⛔任何消费者再自写一份标记字面量或容器字段 = 漂移，机检见 --selftest

病源（2026-12-22 取证）：占位符黑名单原先在 distill_containers.py:55 与
finalize_report.py:169 各写一份，两份**同缺**「待生成」；月报骨架
（monthly-review-sop.md:549）又教 AI 在填不上时写「待生成」。三件事叠加的结果＝
2026 年五份自画像第6段无一来自设计上游，而 `蒸馏中心.md` 连着三个月记「5/5 通过」。

三态判定（治「假通过」的核心）：
  ✅ pass     = 必含字段齐 + 无未填标记 + （指南针段）溯源指针指向真实存在的上游文件
  🟡 pending  = 内容显式挂「待你确认」且带到期日 → 合法欠账，计入台账，不计入通过
  🔴 fake     = 命中假通过标记（含「待生成」）或字段缺失 → 当场点名，不静默放行

历史形态豁免（v1.1.0·2026-12-22 回填轮）：闸门只判它生效之后的账，⛔用今天的尺子把
  去年的真记录判成"没记录"。落盘名/段制式/空壳三类实盘形态见 SELF_PORTRAIT_* 常量注释。
  · ⚪ na        = 该月段还不存在于格式里（五段制自画像），不判红也不计通过，仅登记
  · 🔴 空壳      = 段存在但只有字段名与模板说明，你一句话没写——真缺，不因"历史"豁免
  · ↩ backfilled = 上游文件自报「溯源回填」：账补上了，但要说清是事后补的，⛔冒充当时就溯源

用法：
  bash $SKILL_ROOT/scripts/dbbin.sh container_contract.py --selftest
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbenv

HOME = str(dbenv.HOME)
GREATEST_ME = os.path.join(os.path.expanduser("[记忆共享中心]"), "最伟大的我")

CONTRACT_VERSION = "1.4.0"

# ── 标记字面量（唯一住所）─────────────────────────────────────
# 🔴 未填充：骨架生成器写进去、AI 该替换掉的占位符
PLACEHOLDER_MARKERS = ["【待填充】", "【AI填充】", "TODO", "待补充", "待填写"]
# 🔴 假通过：历史上被用来"看起来填了"的措辞（2026-12-22 五份自画像第6段逐份取证）
#   「待生成」原不在任何黑名单里——这正是闸门三个月看不见洞的原因
FAKE_PASS_MARKERS = ["待生成", "尚未通过", "待补上游", "待确认上游"]
# 🟡 合法欠账：显式声明"这条等你拍板"，必须同时带到期日，否则降为 🔴
PENDING_MARKERS = ["【待你确认】", "状态：待你确认"]
# 🟡 欠账到期日锚（`到期：YYYY-MM-DD`）
DUE_PATTERN = r"到期[：:]\s*(\d{4}-\d{2}-\d{2})"

ALL_BAD_MARKERS = PLACEHOLDER_MARKERS + FAKE_PASS_MARKERS

# 引用式提及 ≠ 未填槽位（2026-12-22 实测自伤：新写的指南针段里有一句
#   「也不是「待生成」」被整档扫描判红——闸把"讨论这个词"当成"用了这个词"）。
# 判据只认 **书名号式引用**（「」/『』/反引号）：这些是"把词当词"的形态。
# ⛔ 不摘 ASCII/弯引号——2026-09 实测那行 `写"待生成：…"` 是 SOP 指令被整段粘进容器，
#   本身就是缺陷（容器正文里出现操作手册），摘掉＝把真红洗白。
_QUOTED = re.compile(r"「[^」]*」|『[^』]*』|`[^`]*`")


def bare_text(text: str) -> str:
    """摘掉引用片段后的正文——标记只在正文里才算数。"""
    return _QUOTED.sub(" ", text or "")


def bad_hit(text: str, markers=None):
    """返回首个**裸写**命中的未填/假通过标记，无则 None。"""
    bare = bare_text(text)
    for m in (markers or ALL_BAD_MARKERS):
        if m in bare:
            return m
    return None

# ── 指南针段溯源契约 ────────────────────────────────────────
COMPASS_FIELD = "我的指南针"
UPSTREAM_ANCHOR = "上游"          # 写法：`上游：人生版本/2026-12-xxx.md`
LIFE_VERSION_DIR = "人生版本"
# 历史形态登记（2026-12-22 回填轮 `ls -la 最伟大的我/自画像/` 逐件核对，⛔把磁盘上不存在的名字当标准）：
#   落盘名：2026-03~07 = `自画像_YYYY-MM.md`，2026-08 起 = `YYYY-MM.md`（当前.md 软链同目录）。
#   段制式：2026-03~05 = 五段（无指南针/能量地图标题）；2026-06 起出现这两段
#     ——但 06 的指南针段只有字段名没有内容（空壳），07 起写「本段待生成」。
#   契约若不认这些历史形态，回填时就会把"有真内容"判成"文件缺失"，
#   或逼生成器为同一月份再产一份骨架＝同月两本账。
SELF_PORTRAIT_DIR_NAME = "自画像"
SELF_PORTRAIT_LEGACY_TPL = "自画像_{month}.md"
SELF_PORTRAIT_LEGACY_NAME_MONTH = "2026-08"  # 该月起才是规范名 YYYY-MM.md
SELF_PORTRAIT_FORMAT_MONTH = "2026-06"       # 指南针/能量地图两段起点；此前月份豁免这两个字段
SELF_PORTRAIT_FIRST_MONTH = "2026-03"    # 首份自画像，无"对比说明"段（实证：该文件写「首份自画像，无上月对比」）
# 历史月裁决承接标记：人生版本/已接受边界 的价值判断只属**现行周期**一份（平行未来是
#   一个演进中的东西，⛔为 9 个月各立一次债＝8 份永远清不完的假欠账）。
#   回填条目带此标记 → 判定并入现行周期，容器记为 ↩ 而非 🟡。
CARRYOVER_MARK = "裁决承接"
# 溯源回填标记：上游文件与自画像不是同一天产的（回填历史月），指针必须自报这一点，
#   ⛔让回填冒充"当时就溯源过了"。判定单列 backfilled，不混进 pass 计数口径。
BACKFILL_MARK = "溯源回填"

# ── 重力域词表（已接受边界容器的机械判据·2026-12-22 建）────────
# 用途：月报风险表逐月重写措辞，按原文精确名匹配恒 0 命中；改按"约束域"归类计数。
# 维护：判定权在你——增删域或改词表直接改本表，生产器 distill_containers.py 只 import。
GRAVITY_DOMAINS = [
    ("健康与睡眠", r"睡眠|短睡|透支|<\s*6h|6h|运动|锻炼|休息|健康|作息"),
    ("知识存量只进不出", r"概念库|知识库|待消费|认知债|pending|只进不出"),
    ("内容与数据闭环", r"发布|选题|抖音|数据|变现|黑盒|流量|更新"),
    ("工具与规范建设", r"工具|台账|脚本|工作台|规范|规则|安装包|门禁"),
    ("分身与视频线", r"分身|童灵|视频|短片"),
]


def containers(month: str) -> dict:
    """八容器定义（五容器=月报蒸馏既有闭环，三容器=2026-12-22 纳入管道）。

    形状沿用 finalize_report.container_paths：path | (dir+month_pattern) |
    (dir+file_pattern)，外加 required_fields=[(名称, 正则[, 生效月])]、
    prefer_pattern（同月多条目时锁定规范名）、exempt_before/exempt_fields（历史段制豁免）。
    """
    return {
        # === 五容器（原管道，已在跑）===
        "自画像": {
            "tier": "core",
            "path": None,
            "dir": os.path.join(GREATEST_ME, SELF_PORTRAIT_DIR_NAME),
            # 规范名 {month}.md 与历史名 自画像_{month}.md 都算同一个容器（⛔两份都认=同月双账由生成侧防）
            "file_pattern": rf"^({re.escape(month)}|自画像_{re.escape(month)})\.md$",
            # 同月两份时以规范名为准（避免排序碰运气决定读哪份）
            "prefer_pattern": rf"^{re.escape(month)}\.md$",
            "exempt_before": SELF_PORTRAIT_FORMAT_MONTH,
            "exempt_fields": [COMPASS_FIELD, "我的能量地图"],
            "required_fields": [
                ("我现在怎么看自己", r"我现在怎么看自己"),
                # 字段按语义匹配，不按某月标题字面：实盘 2026-06 写的是「本月做对了什么」
                ("做对了什么", r"(最近|本月)做对了什么"),
                ("想通了什么", r"(最近|本月)想通了什么"),
                ("我在回避什么", r"我在回避什么"),
                ("对比段", r"(对比说明|对比上月|无上月对比)"),
                (COMPASS_FIELD, COMPASS_FIELD),
                ("我的能量地图", r"我的能量地图"),
            ],
        },
        "变化轨迹": {
            "tier": "core",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "变化轨迹"),
            "month_pattern": rf"##\s*{re.escape(month)}",
            "required_fields": [("旧认知", r"旧认知"), ("新认知", r"新认知")],
        },
        "认知发现": {
            "tier": "core",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "认知发现"),
            "file_pattern": rf"{re.escape(month)}-.+\.md",
            "required_fields": [("发现", r"发现")],
        },
        "回避模式": {
            "tier": "core",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "回避模式"),
            "file_pattern": rf"{re.escape(month)}-.+\.md",
            "required_fields": [
                # 实盘：跨月回溯条目写的是「回避了什么」，月报蒸馏条目写「模式描述」
                ("模式描述", r"(模式描述|回避了什么)"),
                ("认知象限", r"认知象限", "2026-06"),
            ],
        },
        "成就证据": {
            "tier": "core",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "成就证据"),
            # 规范条目 = {month}-系统建设成果.md。同目录的里程碑卡（2026-08-01-streak_1.md
            # 之类）是日记副产物，⛔拿来顶替月产成果＝用别人的作业交自己的账。
            "file_pattern": rf"^{re.escape(month)}-系统建设成果\.md$",
            "skip_files": ["_模板.md"],
            "required_fields": [
                ("我做对了什么", r"(我做对了什么|做了什么)"),
            ],
        },
        # === 三容器（2026-12-22 纳入：此前既无生产者也无校验者）===
        "人生版本": {
            "tier": "linked",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "人生版本"),
            "file_pattern": rf"{re.escape(month)}-.+\.md",
            "skip_files": ["_模板.md"],
            "carryover": True,
            "required_fields": [
                ("版本设定", r"版本设定"),
                ("待测试问题", r"待测试问题"),
                ("四项评估", r"四项评估"),
                ("原型线索", r"原型线索"),
            ],
        },
        "已接受边界": {
            "tier": "linked",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "已接受边界"),
            "file_pattern": rf"{re.escape(month)}-.+\.md",
            "skip_files": ["_模板.md"],
            "carryover": True,
            "required_fields": [
                ("重力问题陈述", r"重力问题陈述"),
                ("为何是重力", r"为何是重力"),
                ("重新定向", r"重新定向"),
            ],
        },
        "原型试验": {
            "tier": "linked",
            "path": None,
            "dir": os.path.join(GREATEST_ME, "原型试验"),
            "file_pattern": rf"{re.escape(month)}-.+\.md",
            "skip_files": ["_模板.md"],
            "required_fields": [
                ("最小原型", r"最小原型"),
                ("假设", r"假设"),
                ("结果 / 学到什么", r"结果.{0,6}学到什么"),
            ],
        },
    }


def read_text(path: str) -> str:
    if not os.path.isfile(path):
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def field_section(content: str, field: str) -> str:
    """取 `## …字段名…` 到下一个 `##` 之间的正文（与两消费脚本原口径同构）。"""
    m = re.search(rf"##\s*\d*\.?\s*{re.escape(field)}.*?\n(.*?)(?=\n##[^#]|\Z)",
                  content, re.DOTALL)
    return m.group(1).strip() if m else ""


# 空壳判据：段里有字段名、有引用式模板说明，但没有你写的一句话。
# 光看"段非空"会被骗——2026-06 的指南针段整段是 _模板.md 的字段清单（实证）。
SHELL_MIN_CHARS = 20


def substantive_len(seg: str) -> int:
    """段内真内容字符数：剥掉引用行（模板/指令常落在这里）、字段名标签、括注、标点。"""
    body = "\n".join(l for l in (seg or "").splitlines() if not l.lstrip().startswith(">"))
    body = re.sub(r"^\s*[-*]\s*\*\*[^*]+\*\*\s*[：:]", "", body, flags=re.M)
    body = re.sub(r"（[^）]*）", "", body)
    body = re.sub(r"[\s\-—–·*#|、，。：:；;/]", "", body)
    return len(body)


# ── 溯源契约生效月（2026-12-22 定）────────────────────────────
# 上游指针是 2026-12-22 才立的新法，⛔溯及既往：2026-08~11 的指南针段是你自己写的
#   真内容（只是没有指针）。一律判红＝把闸门变成噪音，下轮就没人读了（愿景①反例）。
#   生效月之前有内容无指针 → 🟡legacy（计入欠账显形，⛔不算假通过）；
#   含假通过标记（如「待生成」）→ 任何月份一律 🔴，那是"当时就谎称通过"。
COMPASS_EFFECTIVE_MONTH = "2026-12"


# ── 段内「模板指令残留 / 诚实未产声明」行 ──
# 判定前先剥离：这两类行里的「待生成」不是本月的未填状态，而是模板说明或诚实声明。
# 不剥离的后果（2026-12-22 实证）：07/08/09 三个月自画像**有真实指南针内容**，
# 却因同段一句「本段待生成（不阻塞月报）」被整段判 🔴——把历史判成假红，与判假通过同样有害。
_TEMPLATE_HINT = re.compile(
    r"(?:本段待生成|不阻塞月报|尚未通过[ \t]*Shall[ \t]*We[ \t]*Talk"
    r"|先核对.{0,60}本段只写|（若[^\n]{0,40}→写)"
)
# 模板指令句式：若 X→做 Y（行首括号内的写法说明）
_TEMPLATE_IFTHEN = re.compile(r"^\s*[（(]?若.{0,40}?→")


def strip_instruction_lines(seg: str) -> str:
    """剥离段内模板指令/诚实未产声明行，返回用于「假通过与空壳判定」的净文本。

    ⛔整段按 blockquote 丢弃（初版做法）：你实盘把指南针正文写在 `>` 引用块里
    （2026-07「用系统产出，而非只建系统」），整块丢弃＝把真内容量成空壳＝假红。
    """
    keep = [l for l in (seg or "").splitlines()
            if not (_TEMPLATE_HINT.search(l) or _TEMPLATE_IFTHEN.match(l))]
    return "\n".join(re.sub(r"^>[ \t]?", "", l) for l in keep)


def compass_provenance(content: str, month: str) -> dict:
    """自画像「我的指南针」段溯源判定——本契约的牙。

    返回 {verdict: pass|backfilled|pending|legacy|na|fake, detail, upstream}
    · pass      ：段内 `上游：人生版本/<file>` 指向的文件真实存在且非占位
    · backfilled：同上，但上游文件带「溯源回填」标记=事后补的，账要单独记
    · pending   ：段内显式【待你确认】+ 到期日 → 合法欠账
    · legacy    ：生效月前有内容无指针（承认真内容，计欠账不判假通过）
    · na        ：七段制前的五段制历史自画像，无指南针段（不判红不计通过）
    · fake      ：命中假通过标记（含「待生成」）/ 无上游指针 / 上游文件不存在或含占位
                  注：模板指令行与「本段待生成（不阻塞月报）」诚实声明行⛔计入假通过判据
                      （strip_instruction_lines 先剥离），但剥离后无实质内容仍判 🔴＝虚账不豁免
    """
    seg = field_section(content, COMPASS_FIELD)
    out = {"verdict": "fake", "detail": "", "upstream": None}
    if not seg:
        # 七段制之前（2026-03~06）自画像本就是五段制，无指南针段是历史形态而非造假
        if month < SELF_PORTRAIT_FORMAT_MONTH:
            out["verdict"] = "na"
            out["detail"] = (f"该月自画像为 {SELF_PORTRAIT_FORMAT_MONTH} 前的五段制历史形态，"
                             "无指南针段——不判红也不计通过，仅登记")
            return out
        out["detail"] = "指南针段正文为空"
        return out

    backfilled = BACKFILL_MARK in seg

    seg_core = strip_instruction_lines(seg)   # 净文本：剥掉指令/诚实声明后再判假通过与空壳
    hit = bad_hit(seg_core)
    bad = [hit] if hit else []          # 引号内提及=元话语，不算未填
    pend = [p for p in PENDING_MARKERS if p in seg]
    due = re.search(DUE_PATTERN, seg)

    m = re.search(rf"{UPSTREAM_ANCHOR}[：:]\s*({LIFE_VERSION_DIR}/[^\s，。;；)]+\.md)", seg)
    if m:
        rel = m.group(1)
        out["upstream"] = rel
        up_path = os.path.join(GREATEST_ME, rel)
        up_content = read_text(up_path)
        if not up_content:
            out["detail"] = f"上游指针指向不存在的文件：{rel}"
            return out
        up_hit = bad_hit(up_content)
        up_bad = [up_hit] if up_hit else []
        if up_bad:
            out["detail"] = f"上游文件仍含未填标记：{rel}（{up_bad[0]}）"
            return out
        if pend:
            out["verdict"] = "pending"
            out["detail"] = f"上游 {rel} 存在，本段仍挂待你确认" + (f"（{due.group(1)}）" if due else "（无到期日）")
            if not due:
                out["verdict"] = "fake"
                out["detail"] += "；待确认欠账未带到期日=不可追踪"
            return out
        out["verdict"] = "pass"
        out["detail"] = f"溯源成立：{rel}"
        if backfilled or BACKFILL_MARK in up_content:
            out["verdict"] = "backfilled"
            out["detail"] = f"溯源成立但为回填产物：{rel}（{BACKFILL_MARK}）"
        return out

    if pend:
        out["verdict"] = "pending" if due else "fake"
        out["detail"] = "无上游指针，已显式挂欠账" + (f"（到期 {due.group(1)}）" if due else "（无到期日=不可追踪）")
        return out

    if bad:
        out["detail"] = f"命中假通过标记：{bad[0]}"
        return out
    if substantive_len(seg_core) < SHELL_MIN_CHARS:
        declared = seg_core != seg
        out["detail"] = ("指南针段除未产声明外无实质内容＝虚账（诚实声明不顶账）" if declared
                         else "指南针段为空壳模板：字段名/说明在，你写的一句话没有")
        return out
    if month < COMPASS_EFFECTIVE_MONTH and substantive_len(seg_core) >= SHELL_MIN_CHARS:
        out["verdict"] = "legacy"
        out["detail"] = (f"生效月（{COMPASS_EFFECTIVE_MONTH}）前有内容无指针——"
                         "承认真内容存在，计入欠账不判假通过")
        return out
    out["detail"] = "无上游指针，且未显式声明欠账"
    return out


def classify(text: str) -> str:
    """一段内容 → bad(🔴) / pending(🟡) / clean(✅)。"""
    if bad_hit(text):
        return "bad"
    if any(p in text for p in PENDING_MARKERS):
        return "pending"
    return "clean"


def month_section(content: str, month: str) -> str:
    """取本月段：`## …2026-03…` 或 `## 3月`，到下一个 `##` 为止（同月多段拼接）。

    为什么必须抠段而不是整文件判：变化轨迹一个文件堆多个月，`旧认知/新认知`
    可能只存在于往月段里——整文件判＝上月经验替本月顶缸＝假通过的另一张脸。
    为什么认 `## 3月`：2026-07-18 那批跨月回溯文件（`2026-03~06-回溯提炼.md`）
    用中文月名分段——契约只认 `YYYY-MM` 就会把"有记录"读成"没记录"。
    """
    m_num = str(int(month[5:7]))
    secs = re.findall(rf"##\s*[^\n]*{re.escape(month)}[^\n]*\n(.*?)(?=\n##[^#]|\Z)",
                      content, re.DOTALL)
    secs += re.findall(rf"##\s*0?{m_num}\s*月[^\n]*\n(.*?)(?=\n##[^#]|\Z)",
                       content, re.DOTALL)
    return "\n".join(s for s in secs if s.strip()).strip()


# ── 跨月回溯文件名（2026-12-22 回填轮实盘发现）──────────────────
# 2026-07-18 那批文件叫 `2026-03~06-回溯提炼.md` / `2026-05~06-回溯提炼.md`：
#   一份顶替 4 个月。旧 file_pattern 要求文件名以本月开头 → 03~05 全被判 ⛔missing，
#   而磁盘上记录一直在那儿。认它，但计入"回填"口径，⛔与当月原生条目混成一类。
RANGE_NAME = re.compile(r"^(\d{4})-(\d{2})~(?:(\d{4})-)?(\d{2})-")


def name_covers_month(fname: str, month: str) -> bool:
    """文件名是否为覆盖本月的**跨月**条目。⛔单月前缀不算跨月，
    否则 `{month}-xxx.md` 这种当月原生条目会被自己标成回填。"""
    m = RANGE_NAME.match(fname)
    if not m:
        return False
    y1, m1, y2, m2 = m.groups()
    start = f"{y1}-{m1}"
    end = f"{y2 or y1}-{m2}" if m2 else start
    return start <= month <= end


def check_container(name: str, cdef: dict, month: str) -> dict:
    """单容器三态判定（两消费者共用，⛔各自再写一套）。"""
    res = {"name": name, "tier": cdef.get("tier", "core"), "status": "unknown",
           "file": None, "missing_fields": [], "marker": None, "note": "",
           "backfilled": False, "range_only": False}

    def judge(content: str, path: str):
        cls = classify(content)
        res["marker"] = cls
        fields = cdef["required_fields"]
        if cdef.get("exempt_before") and month < cdef["exempt_before"]:
            keep = [f for f in fields if f[0] not in cdef.get("exempt_fields", [])]
            skipped = [f[0] for f in fields if f[0] in cdef.get("exempt_fields", [])]
            if skipped:
                res["note"] = (res["note"] + "；" if res["note"] else "") + \
                    f"{month} 早于该容器现行形态，豁免字段：{'、'.join(skipped)}"
            fields = keep
        for f in fields:
            fname, pat = f[0], f[1]
            if len(f) > 2 and month < f[2]:
                continue          # 字段是 f[2] 月才立的新法，⛔溯及既往判红
            if not re.search(pat, content):
                res["missing_fields"].append(fname)
        if cls == "bad":
            # 与 compass_provenance 同一把尺：模板指令行 / 诚实未产声明行⛔计入标记判据
            # （2026-07~09 实证——那三个月有真实指南针正文，却因同段一句「本段待生成」被判 🔴）
            hit = bad_hit(strip_instruction_lines(bare_text(content)))
            if hit:
                res["status"] = "fake"
                res["missing_fields"].append(f"含未填/假通过标记：{hit}")
            elif res["missing_fields"]:
                res["status"] = "incomplete"
            else:
                res["status"] = "pass"
                res["note"] += "标记仅出现在模板指令/未产声明行，按历史形态放行（⛔算假通过）"
        elif res["missing_fields"]:
            res["status"] = "incomplete"
        elif cls == "pending":
            if cdef.get("carryover") and CARRYOVER_MARK in content:
                res["status"] = "pass"
                res["backfilled"] = True
                res["note"] = (res["note"] + "；" if res["note"] else "") + \
                    "历史月欠账已并入现行周期裁决（⛔同一平行未来立 9 份债）"
            else:
                res["status"] = "pending"
            if res["status"] == "pending" and not re.search(DUE_PATTERN, content):
                res["status"] = "fake"
                res["missing_fields"].append("待确认欠账未带到期日=不可追踪")
        else:
            res["status"] = "pass"

    if cdef.get("path"):
        path = cdef["path"]
        res["file"] = path
        content = read_text(path)
        if not content:
            res["status"] = "missing"
            return res
        judge(content, path)
        return res

    dir_path = cdef["dir"]
    if not os.path.isdir(dir_path):
        res["status"] = "missing"
        res["file"] = dir_path
        res["note"] = "目录不存在"
        return res
    skip = set(cdef.get("skip_files", []))
    pat = cdef.get("file_pattern")
    mon = cdef.get("month_pattern")
    hits = []
    for fname in sorted(os.listdir(dir_path)):
        if not fname.endswith(".md") or fname in skip:
            continue
        fpath = os.path.join(dir_path, fname)
        content = read_text(fpath)
        ranged = name_covers_month(fname, month)
        if pat and not re.match(pat, fname) and not ranged:
            continue
        if mon and not re.search(mon, content) and not ranged:
            continue
        if mon or ranged:
            scoped = month_section(content, month)
            if scoped:
                content = scoped
            elif ranged:
                res["range_only"] = True
            if ranged:
                res["backfilled"] = True
        hits.append((fpath, content))
    if not hits:
        res["status"] = "missing"
        res["file"] = dir_path
        res["note"] = "目录内无本月条目（_模板.md 不计）"
        return res
    res["file"] = hits[0][0]
    prefer = cdef.get("prefer_pattern")
    if prefer:
        for i, (fpath, _) in enumerate(hits):
            if re.match(prefer, os.path.basename(fpath)):
                # 有规范条目就只按规范条目判：⛔让同目录里程碑卡/旧名副本稀释判据
                res["file"] = fpath
                if len(hits) > 1:
                    res["note"] = (res["note"] + "；" if res["note"] else "") + \
                        f"按规范名单独判定（同月另有 {len(hits)-1} 个条目）"
                hits = [hits[i]]
                break
    joined = "\n".join(c for _, c in hits)
    judge(joined, res["file"])
    if len(hits) > 1:
        res["note"] = (res["note"] + "；" if res["note"] else "") + f"本月 {len(hits)} 个条目"
    if res["range_only"]:
        res["note"] = (res["note"] + "；" if res["note"] else "") + \
            "本月无独立段，判定取自跨月回溯条目"
    res["backfilled"] = res["backfilled"] or any(BACKFILL_MARK in c for _, c in hits)
    return res


def verify_all(month: str) -> dict:
    """八容器全量校验 + 自画像指南针溯源，返回三态汇总。"""
    defs = containers(month)
    out = {"month": month, "contract": CONTRACT_VERSION, "containers": {},
           "pass": [], "pending": [], "fail": [], "missing": [],
           "na": [], "backfilled": [], "summary": ""}
    for name, cdef in defs.items():
        r = check_container(name, cdef, month)
        if r.get("backfilled"):
            out["backfilled"].append(name)
        if name == "自画像" and r["file"] and r["status"] in ("pass", "fake", "incomplete"):
            content = read_text(r["file"])
            prov = compass_provenance(content, month)
            r["compass"] = prov
            if prov["verdict"] == "fake":
                r["status"] = "fake"
                r["missing_fields"].append(f"指南针溯源失败：{prov['detail']}")
            elif prov["verdict"] in ("pending", "legacy") and r["status"] == "pass":
                r["status"] = "pending"
            elif prov["verdict"] == "na":
                out["na"].append(f"{name}（{prov['detail']}）")
        out["containers"][name] = r
        bucket = {"pass": "pass", "pending": "pending", "fake": "fail",
                  "incomplete": "fail", "missing": "missing"}.get(r["status"], "fail")
        out[bucket].append(name)
    out["all_pass"] = not (out["fail"] or out["missing"])
    out["summary"] = (f"✅{len(out['pass'])} 🟡{len(out['pending'])} "
                      f"🔴{len(out['fail'])} ⛔{len(out['missing'])}")
    if out["na"]:
        out["summary"] += f" ⚪历史形态{len(out['na'])}"
    if out["backfilled"]:
        out["summary"] += f" ↩回填{len(out['backfilled'])}"
    return out


# ── 负例夹具（验牙：历史真实形态必被抓）────────────────────────
def _selftest() -> int:
    import tempfile
    cases = []

    def add(name, text, want):
        cases.append((name, text, want))

    add("历史形态1·写待生成", "## 我的指南针\n待生成：尚未通过 Shall We Talk Step4.5\n", "bad")
    add("历史形态2·原样贴模板", "## 我的指南针\n【待填充】从人生版本/最新文件提取\n", "bad")
    add("历史形态3·合法欠账", "## 我的指南针\n【待你确认】上游为空，到期：2027-01-05\n", "pending")
    add("正常态·已填充", "## 我的指南针\n从内容创作转向系统建设。\n", "clean")
    add("引用式提及·不算未填", "## 我的指南针\n本段不是「待生成」，上游已存在。\n", "clean")
    add("裸写仍判红·历史形态", "## 我的指南针\n本段待生成（不阻塞月报）。\n", "bad")
    add("SOP指令被粘进容器", '## 我的指南针\n（若人生版本/为空→写"待生成：尚未通过 Step4.5"，不阻塞月报）\n', "bad")

    rc = 0
    for name, text, want in cases:
        got = classify(text)
        flag = "OK" if got == want else "FAIL"
        if got != want:
            rc = 1
        print(f"[{flag}] {name}：期望 {want}，实得 {got}")

    # 溯源负例：指向不存在文件 / 指向上游仍含占位
    with tempfile.TemporaryDirectory() as td:
        global GREATEST_ME
        keep = GREATEST_ME
        GREATEST_ME = td
        try:
            os.makedirs(os.path.join(td, "人生版本"), exist_ok=True)
            p1 = compass_provenance("## 我的指南针\n上游：人生版本/2026-12-无.md\n", "2026-12")
            print(f"[{'OK' if p1['verdict']=='fake' else 'FAIL'}] 溯源负例·上游文件不存在 → {p1['verdict']}")
            with open(os.path.join(td, "人生版本", "2026-12-a.md"), "w", encoding="utf-8") as f:
                f.write("## 版本设定\n【待填充】\n")
            p2 = compass_provenance("## 我的指南针\n上游：人生版本/2026-12-a.md\n", "2026-12")
            print(f"[{'OK' if p2['verdict']=='fake' else 'FAIL'}] 溯源负例·上游仍含占位 → {p2['verdict']}")
            with open(os.path.join(td, "人生版本", "2026-12-a.md"), "w", encoding="utf-8") as f:
                f.write("## 版本设定\n五年内把方法论做成可复制课程。\n")
            p3 = compass_provenance("## 我的指南针\n上游：人生版本/2026-12-a.md\n", "2026-12")
            print(f"[{'OK' if p3['verdict']=='pass' else 'FAIL'}] 溯源正例·上游真实存在 → {p3['verdict']}")

            # 回填标记：上游存在但自报「溯源回填」→ 单列 backfilled，⛔混进 pass 冒充当时就溯源
            with open(os.path.join(td, "人生版本", "2026-05-b.md"), "w", encoding="utf-8") as f:
                f.write(f"## 版本设定\n{BACKFILL_MARK}：2026-12-22 由 2026-05-月总结 开采\n"
                        "把散点打磨收敛成可复制的规范体系。\n")
            p4 = compass_provenance("## 我的指南针\n上游：人生版本/2026-05-b.md\n", "2026-12")
            print(f"[{'OK' if p4['verdict']=='backfilled' else 'FAIL'}] 回填标记 → {p4['verdict']}")

            # 空壳负例：字段名+模板说明齐全，你一句话没写（2026-06 实盘形态）
            shell = compass_provenance(
                "## 我的指南针\n\n> ⚠️ 先核对 CORE.md(L1) 是否已覆盖工作观/人生观；若重叠，本段只写\"详见 CORE\"。\n\n"
                "- **工作观（为什么工作）**：（前向生成补充维度，从认知发现/成就证据提炼）\n"
                "- **人生观（人生意义）**：\n- **二者一致性判断**：\n", "2026-06")
            print(f"[{'OK' if shell['verdict']=='fake' else 'FAIL'}] 空壳负例·字段名在内容空 → "
                  f"{shell['verdict']}｜{shell['detail']}")

            # 历史名+五段制：契约必须认 自画像_YYYY-MM.md 并豁免两段，⛔判 missing 谎称没记录
            os.makedirs(os.path.join(td, "自画像"), exist_ok=True)
            with open(os.path.join(td, "自画像", "自画像_2026-04.md"), "w", encoding="utf-8") as f:
                f.write("# 自画像 · 2026-04\n## 我现在怎么看自己\n在学着把系统给人用。\n"
                        "## 本月做对了什么\n把三件事收口。\n## 本月想通了什么\n工具不是资产。\n"
                        "## 我在回避什么\n仍然不敢录视频。\n## 首份自画像，无上月对比\n略\n")
            r4 = check_container("自画像", containers("2026-04")["自画像"], "2026-04")
            ok4 = r4["status"] == "pass" and "豁免" in r4["note"]
            print(f"[{'OK' if ok4 else 'FAIL'}] 历史名+五段制 → {r4['status']}｜缺字段{r4['missing_fields']}"
                  f"｜{r4['note']}")
            # 同月两份（规范名+历史名并存）→ 以规范名为准并在 note 显形
            with open(os.path.join(td, "自画像", "2026-04.md"), "w", encoding="utf-8") as f:
                f.write("# 自画像 · 2026-04\n## 我现在怎么看自己\n重写版。\n"
                        "## 本月做对了什么\n略。\n## 本月想通了什么\n略。\n"
                        "## 我在回避什么\n略。\n## 对比说明（vs 2026-03）\n略。\n")
            r5 = check_container("自画像", containers("2026-04")["自画像"], "2026-04")
            ok5 = os.path.basename(r5["file"]) == "2026-04.md" and "同月另有 1 个条目" in r5["note"]
            print(f"[{'OK' if ok5 else 'FAIL'}] 同月两份 → 读 {os.path.basename(r5['file'])}"
                  f"｜{r5['note']}")

            # 跨月回溯文件名：2026-03~06 的记录一直在磁盘上，旧尺读不见＝谎称"没记录"
            for d in ("成就证据", "回避模式"):
                os.makedirs(os.path.join(td, d), exist_ok=True)
            with open(os.path.join(td, "成就证据", "2026-03~06-回溯提炼.md"), "w",
                      encoding="utf-8") as f:
                f.write("# 成就证据 · 2026-03~06 回溯提炼\n## 3月\n"
                        "### 第一期口播从0到1（03-24~25）\n- **做了什么**：录制并上线第一期\n"
                        "- **为什么能做成**：先做再求好\n## 4月\n### 连续10期达成\n- **做了什么**：日更\n")
            with open(os.path.join(td, "回避模式", "2026-03~06-回溯提炼.md"), "w",
                      encoding="utf-8") as f:
                f.write("## 1. 视频录制——跨3个月的核心回避\n- **回避了什么**：视频录制\n"
                        "- **模式演进**：3月连续8天回避\n")
            with open(os.path.join(td, "成就证据", "2026-07~09-回溯提炼.md"), "w",
                      encoding="utf-8") as f:
                f.write("## 7月\n- **做了什么**：不该命中 2026-04\n")
            r6 = check_container("成就证据", containers("2026-04")["成就证据"], "2026-04")
            ok6 = r6["status"] == "pass" and r6["backfilled"] and "2026-07~09" not in (r6["file"] or "")
            print(f"[{'OK' if ok6 else 'FAIL'}] 跨月回溯名 → {r6['status']}"
                  f"｜回填标记{r6['backfilled']}｜读 {os.path.basename(r6['file'] or '-')}"
                  f"｜{r6['note']}")
            # 无月份分段的回溯条目：整条顶本月，必须在 note 显形（⛔静默算原生条目）
            r7 = check_container("回避模式", containers("2026-03")["回避模式"], "2026-03")
            ok7 = r7["status"] == "pass" and "跨月回溯" in r7["note"]
            print(f"[{'OK' if ok7 else 'FAIL'}] 回溯条目无月段 → {r7['status']}"
                  f"｜认知象限按 2026-06 生效月豁免｜{r7['note']}")
            # 生效月之后仍要认账：2026-06 起缺认知象限＝真缺
            r8 = check_container("回避模式", containers("2026-06")["回避模式"], "2026-06")
            ok8 = "认知象限" in r8["missing_fields"]
            print(f"[{'OK' if ok8 else 'FAIL'}] 生效月起·缺新字段必红 → {r8['missing_fields']}")
            # 日记里程碑卡⛔顶替月产成果（当月没有系统建设成果.md 时必判 missing）
            with open(os.path.join(td, "成就证据", "2026-12-03-late_145t.md"), "w",
                      encoding="utf-8") as f:
                f.write("# 里程碑 · 连续 145 天晚睡达标\n- **做了什么**：打卡\n")
            r9 = check_container("成就证据", containers("2026-12")["成就证据"], "2026-12")
            # 裁决承接：历史月带标记→↩不计 🟡；不带标记→仍 🟡（⛔让静默漏网蒙过去）
            for tag, extra in (("承接", True), ("未承接", False)):
                with open(os.path.join(td, "人生版本", "2026-05-c.md"), "w", encoding="utf-8") as f:
                    f.write("## 版本设定\n【待你确认】命名\n"
                            "- **待测试问题**：约束下是否成立\n"
                            "- **四项评估**：物力【待你确认】\n- **原型线索**：「灰度一次」\n"
                            "到期：2027-01-05\n"
                            + (f"> {CARRYOVER_MARK}：并入 2026-12 现行周期\n" if extra else ""))
                rr = check_container("人生版本", containers("2026-05")["人生版本"], "2026-05")
                want = "pass" if extra else "pending"
                print(f"[{'OK' if rr['status']==want else 'FAIL'}] 裁决承接·{tag} → {rr['status']}"
                      f"（期望 {want}）")
                if rr["status"] != want:
                    rc = 1
            # 整篇标记只出现在指令行 → ⛔判假通过（历史自画像真实形态 2026-07~09）
            with open(os.path.join(td, "人生版本", "2026-04-instr.md"), "w", encoding="utf-8") as f:
                f.write("## 版本设定\n> ⚠️ 人生版本/ 仅有模板，尚未通过 Shall We Talk Step4.5 "
                        "生成正式文件——本段待生成（不阻塞月报）。\n"
                        "> 当前可锚定的方向：**\"用系统产出，而非只建系统\"**——工具链的价值在被使用。\n"
                        "- **待测试问题**：这个方向在已点名约束面前是否成立\n"
                        "- **四项评估**：物力高｜喜欢程度中｜自信心中｜一致性高\n"
                        "- **原型线索**：「安全词收窄施工：只留安静模式」\n")
            r10 = check_container("人生版本", containers("2026-04")["人生版本"], "2026-04")
            want10 = "pass"
            print(f"[{'OK' if r10['status'] == want10 else 'FAIL'}] 指令行冒充未填 → {r10['status']}"
                  f"（期望 {want10}｜{r10['missing_fields']}）")
            if r10["status"] != want10:
                rc = 1
            ok9 = r9["status"] == "missing"
            print(f"[{'OK' if ok9 else 'FAIL'}] 里程碑卡冒充月产成果 → {r9['status']}"
                  f"（期望 missing）")
            if p1["verdict"] != "fake" or p2["verdict"] != "fake" or p3["verdict"] != "pass":
                rc = 1
            if p4["verdict"] != "backfilled" or shell["verdict"] != "fake" or not ok4 or not ok5:
                rc = 1
            if not ok6 or not ok7 or not ok8 or not ok9:
                rc = 1
        finally:
            GREATEST_ME = keep

    # 溯源生效月负例（⛔ 不溯及既往，但新法月起无指针必红）
    legacy = compass_provenance(
        "## 我的指南针\n用 AI 变现（北极星 90 天）。我可能成为把五层记忆系统做成可交付产品的创造者。\n",
        "2026-10")
    fresh = compass_provenance(
        "## 我的指南针\n用 AI 变现（北极星 90 天）。我可能成为把五层记忆系统做成可交付产品的创造者。\n",
        "2026-12")
    for label, got, want in (("生效月前·有内容无指针", legacy["verdict"], "legacy"),
                             ("生效月起·有内容无指针", fresh["verdict"], "fake")):
        print(f"[{'OK' if got == want else 'FAIL'}] {label} → {got}（期望 {want}）")
        if got != want:
            rc = 1

    # 假红防线（2026-12-22 实证）：你把指南针正文写在 blockquote 里，
    # ⛔因同段一句「本段待生成（不阻塞月报）」把有内容的月份判成假通过＝把历史量成假红
    for label, body, mon, want in (
        ("真内容在引用块+同行未产声明", "> ⚠️ 人生版本/ 仅有模板，尚未通过 Shall We Talk Step4.5 "
         "生成正式文件——本段待生成（不阻塞月报）。\n>\n> 当前可锚定的方向："
         "**\"用系统产出，而非只建系统\"**——工具链的价值在被使用而非被完善。", "2026-07", "legacy"),
        ("只有未产声明无实质内容", "> ⚠️ 先核对 CORE.md 是否已覆盖工作观/人生观；若重叠，"
         "本段只写\"详见 CORE\"，不重复。\n\n- **工作观（为什么工作）**：（前向生成补充维度）"
         "\n- **人生观（人生意义）**：\n", "2026-06", "fake"),
        ("模板指令行（若…→写\"待生成…\"）不算未填",
         "我正在成为\"用AI杠杆做内容变现的人\"——本月视频破万与分身落地是这条路径的两个支点，"
         "前提是停止用系统建设自我安慰。\n\n（若人生版本/为空→写\"待生成：尚未通过 Shall We Talk "
         "Step4.5 生成人生版本\"，不阻塞月报）", "2026-09", "legacy"),
    ):
        got = compass_provenance(f"## 我的指南针\n\n{body}\n", mon)
        print(f"[{'OK' if got['verdict'] == want else 'FAIL'}] 溯源·{label} → {got['verdict']}"
              f"（期望 {want}｜{got['detail'][:40]}）")
        if got["verdict"] != want:
            rc = 1

    # 漂移自检：两个消费者不得再自写标记字面量
    here = os.path.dirname(os.path.abspath(__file__))
    for script in ("distill_containers.py", "finalize_report.py"):
        sp = os.path.join(here, script)
        if not os.path.isfile(sp):
            continue
        body = read_text(sp)
        dup = re.search(r'^(PLACEHOLDER_MARKERS|FAKE_PASS_MARKERS)\s*=', body, re.M)
        if dup:
            print(f"[FAIL] 漂移：{script} 仍自写标记定义（{dup.group(1)}）——单一真源被绕过")
            rc = 1
        else:
            print(f"[OK] 漂移闸：{script} 无本地标记定义")
        if "container_contract" not in body:
            print(f"[FAIL] 接线闸：{script} 未 import container_contract")
            rc = 1
        else:
            print(f"[OK] 接线闸：{script} 已 import 契约件")

    print("SELFTEST:%s" % ("OK" if rc == 0 else "FAIL"))
    return rc


def main():
    ap = argparse.ArgumentParser(description="八容器契约（单一真源）")
    ap.add_argument("--selftest", action="store_true", help="负例夹具+漂移闸")
    ap.add_argument("--verify", metavar="MONTH", help="按契约校验八容器（YYYY-MM）")
    ap.add_argument("--list", action="store_true", help="打印容器定义")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(_selftest())
    if a.verify:
        res = verify_all(a.verify)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["all_pass"] else 2)
    if a.list:
        for n, d in containers("YYYY-MM").items():
            loc = d.get("path") or d.get("dir")
            print(f"{n}\t{d['tier']}\t{loc}\t{[t[0] for t in d['required_fields']]}")
        sys.exit(0)
    ap.print_help()


if __name__ == "__main__":
    main()
