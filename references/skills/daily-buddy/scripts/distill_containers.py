#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
distill_containers.py — 五容器回流骨架生成器+完整性校验器（T0根治·第二层）

定位：从源头消除"AI忘记写五容器"的可能。
  - --generate：生成五容器骨架文件（含必含字段占位符+从月报机械提取的数据）
  - --verify：校验AI填充后的文件是否含必含字段（非占位符）

设计哲学（Poka-Yoke 接触法+定值法）：
  接触法：脚本生成骨架文件=物理存在，AI不会忘记"还有这个容器要写"
  定值法：骨架含固定必含字段=AI不会忘记"还有这个字段要填"
  校验器：--verify模式物理检查=缺字段直接报错，不进入终检

与 finalize_report.py 的关系：
  distill_containers.py --generate → AI填充骨架 → distill_containers.py --verify → finalize_report.py 收口

用法：
  bash $SKILL_ROOT/scripts/dbbin.sh distill_containers.py --generate --month 2026-08
  bash $SKILL_ROOT/scripts/dbbin.sh distill_containers.py --verify --month 2026-08

退出码：
  0 = 生成/校验成功
  1 = 参数错误/月报文件不存在
  2 = 校验失败（--verify模式，有容器缺失或字段为空）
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
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

# === 环境自愈 ===
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dbenv

HOME = str(dbenv.HOME)
GREATEST_ME = os.path.join(os.path.expanduser("[记忆共享中心]"), "最伟大的我")
OBSIDIAN_VAULT = os.path.join(HOME, "[日记仓库]")
SYSLOG_DIR = os.path.join(os.path.expanduser("[记忆共享中心]"), "工作日志", "系统日志")

# 占位符/假通过标记与容器定义：单一真源 = container_contract.py
# （2026-12-22 根治：本件与 finalize_report.py 曾各写一份黑名单，两份同缺「待生成」）
import container_contract as CC


def read_file(path: str) -> str:
    if not os.path.exists(path):
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def write_file(path: str, content: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        # 铁律-005：--force 覆盖已填充容器前先落 .bak（骨架覆盖真内容＝不可逆丢稿）
        shutil.copy2(path, path + ".bak-" + datetime.now().strftime("%y%m%d_%H%M%S"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def extract_from_monthly_report(month: str) -> dict:
    """从月报中机械提取可用于五容器的数据"""
    report_path = os.path.join(OBSIDIAN_VAULT, "1-每日计划", "03-月报", f"{month}-月总结.md")
    content = read_file(report_path)
    if not content:
        return {"error": f"月报文件不存在: {report_path}"}

    extracted = {
        "report_path": report_path,
        "highlights": [],
        "lowpoints": [],
        "core_insights": [],
        "risks": [],
        "system_achievements": [],
        "partner_advice": "",
    }

    # 提取高光时刻
    hl_match = re.search(r"(?:高光时刻|高光与槽点|核心高光).*?\n(.*?)(?=\n##|\n###|\Z)", content, re.DOTALL)
    if hl_match:
        for line in hl_match.group(1).split("\n"):
            line = line.strip()
            if line and not line.startswith("#") and _is_prose(line):
                extracted["highlights"].append(line)
                if len(extracted["highlights"]) >= 5:
                    break

    # 提取核心洞察/感悟
    insight_patterns = [r"核心洞察", r"本月最核心", r"认知突破", r"想通了"]
    for pat in insight_patterns:
        m = re.search(rf"{pat}.*?\n(.*?)(?=\n##|\n###|\Z)", content, re.DOTALL)
        if m:
            for line in m.group(1).split("\n"):
                line = line.strip()
                if line and not line.startswith("#") and _is_prose(line):
                    extracted["core_insights"].append(line)
                    if len(extracted["core_insights"]) >= 5:
                        break
            if extracted["core_insights"]:
                break

    # 提取风险预警
    risk_match = re.search(r"(?:下月风险预警|风险表|风险预警).*?\n(.*?)(?=\n##|\Z)", content, re.DOTALL)
    if risk_match:
        for line in risk_match.group(1).split("\n"):
            line = line.strip()
            if line and "|" in line and not line.startswith("|---") and "风险" not in line[:5]:
                extracted["risks"].append(line)
                if len(extracted["risks"]) >= 5:
                    break

    # 提取系统建设成果
    sys_match = re.search(r"(?:系统建设|系统建设与技术成果|8月系统建设).*?\n(.*?)(?=\n##|\Z)", content, re.DOTALL)
    if sys_match:
        for line in sys_match.group(1).split("\n"):
            line = line.strip()
            if line and not line.startswith("#") and _is_prose(line):
                extracted["system_achievements"].append(line)
                if len(extracted["system_achievements"]) >= 10:
                    break

    # 提取伙伴建议
    advice_match = re.search(r"(?:伙伴建议|🦞伙伴建议).*?\n(.*?)(?=\n##|\Z)", content, re.DOTALL)
    if advice_match:
        extracted["partner_advice"] = advice_match.group(1).strip()[:500]

    return extracted


def generate_self_portrait(month: str, data: dict) -> str:
    """生成自画像骨架（7段必含字段）"""
    prev_month = month  # 简化：AI自己读取上月自画像
    return f"""---
title: 自画像_{month}
type: self_portrait
month: {month}
created: {datetime.now().strftime("%Y-%m-%d")}
source: 月报蒸馏（distill_containers.py生成骨架）
---

# 自画像 · {month}

> 本文件由 distill_containers.py 生成骨架，AI填充认知蒸馏内容。
> 必含7段，缺一不可（--verify模式会校验）。

## 1. 我现在怎么看自己

【待填充】从本月日记/月报中提炼对自己的整体认知。

## 2. 最近做对了什么

【待填充】本月做对的关键决策/行为（参考月报高光时刻）。

> 月报高光参考：
{chr(10).join(f'- {h}' for h in data.get('highlights', [])[:3]) or '- （无）'}

## 3. 最近想通了什么

【待填充】本月的认知突破/顿悟（参考月报核心洞察）。

> 月报洞察参考：
{chr(10).join(f'- {i}' for i in data.get('core_insights', [])[:3]) or '- （无）'}

## 4. 我在回避什么

【待填充】本月发现的回避模式（参考月报风险预警+伙伴建议）。

> 月报风险参考：
{chr(10).join(f'- {r}' for r in data.get('risks', [])[:3]) or '- （无）'}

## 5. 对比说明（变了什么+没变什么）

【待填充】对比上月自画像，哪些认知变了，哪些没变。

## 6. 我的指南针（我可能成为谁）

【待填充】从人生版本/最新文件提取"我可能成为谁"，段内写溯源指针：
`上游：人生版本/{month}-<条目名>.md`

> 上游为空时⛔写「待生成」——该词自 v3.58.0 起是**假通过标记**，`--verify` 当场判红
> （病源：2026-07~11 五份自画像连着三个月报"5/5 通过"，而本段没有一次真来自上游）。
> 合法形态只有一种：`【待你确认】人生版本/ 本月无条目，到期：YYYY-MM-DD`——
> 先跑 `--generate`，本脚本会从本月月报/成就证据/认知发现机械开采候选条目补上上游。

## 7. 我的能量地图（耗能项/充能项）

【待填充】从本月认知发现+回避模式+日记提取耗能项与充能项。

### 充能项
- 【待填充】

### 耗能项
- 【待填充】
"""


def generate_change_trajectory(month: str, data: dict) -> str:
    """生成变化轨迹骨架（本月段+≥1条转折）"""
    return f"""## {month}

> 本文件由 distill_containers.py 生成骨架，AI填充认知转折。
> 必含≥1条"旧认知→新认知"转折，缺一不可（--verify模式会校验）。

### 转折1

- **旧认知**：【待填充】
- **新认知**：【待填充】
- **触发事件**：【待填充】（参考月报核心洞察）
- **CORE.md是否需更新**：【待填充】是/否

> 月报洞察参考：
{chr(10).join(f'- {i}' for i in data.get('core_insights', [])[:3]) or '- （无）'}

### 转折2（如有）

- **旧认知**：【待填充】
- **新认知**：【待填充】
- **触发事件**：【待填充】
- **CORE.md是否需更新**：【待填充】
"""


def generate_cognitive_discovery(month: str, data: dict) -> str:
    """生成认知发现骨架（含"发现"段）"""
    return f"""---
title: 认知发现_{month}-月报蒸馏
type: cognitive_discovery
month: {month}
discovery_type: 自发现
created: {datetime.now().strftime("%Y-%m-%d")}
source: 月报蒸馏（distill_containers.py生成骨架）
---

# 认知发现 · {month}（月报蒸馏）

> 本文件由 distill_containers.py 生成骨架，AI填充非S级认知突破。
> 与S级顿悟总记录去重：S级已单独存，本文件只收非S级认知突破。
> 必含"发现"段，缺一不可（--verify模式会校验）。

## 发现

【待填充】本月最核心的非S级认知突破（参考月报核心洞察）。

> 月报洞察参考：
{chr(10).join(f'- {i}' for i in data.get('core_insights', [])[:3]) or '- （无）'}

## 机制拆解

【待填充】这个认知发现背后的机制是什么？

## 为什么是认知陷阱

【待填充】为什么之前会陷入这个认知盲区？

## 用户自述（原文）

【待填充】从日记中提取用户原文表述。

## 自省提醒

【待填充】未来如何避免再次陷入？
"""


def generate_avoidance_pattern(month: str, data: dict) -> str:
    """生成回避模式骨架（3段必含：模式描述/认知象限/对质状态）"""
    return f"""---
title: 回避模式_{month}-月报蒸馏
type: avoidance_pattern
month: {month}
created: {datetime.now().strftime("%Y-%m-%d")}
source: 月报蒸馏（distill_containers.py生成骨架）
---

# 回避模式 · {month}（月报蒸馏）

> 本文件由 distill_containers.py 生成骨架，AI填充未闭环议题。
> 与现有回避条目去重：已记录的补充信号，新规避模式才新建。
> 必含3段（模式描述/认知象限/对质状态），缺一不可（--verify模式会校验）。

## 模式描述

【待填充】具体在回避什么 + 信号证据（数据/事件）。
参考月报风险表+伙伴建议（批评/盲区）提取未闭环议题。

> 月报风险参考：
{chr(10).join(f'- {r}' for r in data.get('risks', [])[:3]) or '- （无）'}

> 伙伴建议参考：
{data.get('partner_advice', '')[:300] or '（无）'}

## 认知象限

**未知已知**（默认值；回避模式本质是用户未完全意识到的规避，不标则兜底未知已知；取值∈{{已知已知,已知未知,未知已知,未知未知}}）

## 对质状态

**待对质**（对质 = 未知已知→已知已知 转化，对齐 SHADOW 对质机制）
"""


def generate_achievement_evidence(month: str, data: dict) -> str:
    """生成成就证据骨架（系统建设成果维度·2段必含）"""
    achievements = data.get("system_achievements", [])
    return f"""---
title: 成就证据_{month}-系统建设成果
type: achievement_evidence
month: {month}
dimension: 系统建设
created: {datetime.now().strftime("%Y-%m-%d")}
source: 月报蒸馏（distill_containers.py生成骨架）
---

# 成就证据 · {month}（系统建设成果）

> 本文件由 distill_containers.py 生成骨架，AI填充系统建设维度成就。
> 视角重构：每条系统日志"AI做了什么" → 改写为"我决策并推动了什么"
> 与周报/日记主通道已写的成就证据不重复——本文件只收"系统日志视角的系统建设成果"维度
> 必含2段（我做对了什么≥3条/投入重心），缺一不可（--verify模式会校验）。

## 我做对了什么（系统建设维度）

【待填充】≥3条，每条"做了什么 + 为什么算我的决策推动"。

> 月报系统建设参考（AI需改写为"我决策并推动了什么"视角）：
{chr(10).join(f'- {a}' for a in achievements[:8]) or '- （无）'}

### 1. 【待填充】

做了什么：【待填充】
为什么算我的决策推动：【待填充】

### 2. 【待填充】

做了什么：【待填充】
为什么算我的决策推动：【待填充】

### 3. 【待填充】

做了什么：【待填充】
为什么算我的决策推动：【待填充】

## 投入重心（系统日志词频）

【待填充】当月高频词 Top5（从系统日志统计）。

| 排名 | 高频词 | 出现次数 | 说明 |
|:---:|--------|:---:|------|
| 1 | 【待填充】 | 【待填充】 | 【待填充】 |
| 2 | 【待填充】 | 【待填充】 | 【待填充】 |
| 3 | 【待填充】 | 【待填充】 | 【待填充】 |
| 4 | 【待填充】 | 【待填充】 | 【待填充】 |
| 5 | 【待填充】 | 【待填充】 | 【待填充】 |
"""


# ── 三容器生产者（2026-12-22 纳入管道：此前既无生产者也无校验者）──
# 设计约束（第一性原理）：AI 只做**开采**，不做**想象**。
#   人生版本/已接受边界 含价值判断→只摆证据+机械判据，判定字段留【待你确认】+到期日；
#   原型试验 是已发生的事实→可全自动填，无需待确认。

TRIAL_PATTERN = re.compile(r"试验|验证|灰度|沙箱|夹具|selftest|负例|一次性|原型|回归|预筛")


def _shift_month(month: str, delta: int) -> str:
    y, m = int(month[:4]), int(month[5:7])
    idx = y * 12 + (m - 1) + delta
    return "%04d-%02d" % (idx // 12, idx % 12 + 1)


def _month_report_text(month: str) -> str:
    return read_file(os.path.join(OBSIDIAN_VAULT, "1-每日计划", "03-月报",
                                  f"{month}-月总结.md"))


RISK_HEAD = re.compile(r"^#{1,4}[^\n]*风险预警[^\n]*\n(.*?)(?=\n#|\Z)", re.M | re.S)
RISK_CELL_SKIP = {"风险", "风险点", "风险名", "#", "条目"}


def _risk_names(month: str) -> list:
    """月报「下月风险预警」表的首列（风险名），逐月独立解析。

    2026-12-22 重写：原先借用 extract_from_monthly_report()['risks']，而那份提取的
    锚点是全文首个"风险预警"字样——命中正文里"见风险预警"这类引用句，导致
    2026-09/07 返回 0 行却无人报错（**采集失败被当成无风险**＝重力筛查的分母说谎）。
    现按标题行锚定，命中行数由调用方计入覆盖率显形。
    """
    names = []
    for seg in RISK_HEAD.findall(_month_report_text(month)):
        for line in seg.split("\n"):
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            head = cells[0] if cells else ""
            if not head or set(head) <= set("-: ") or head in RISK_CELL_SKIP:
                continue
            names.append(head)
    return names


def _phrase(line: str, limit: int = 96) -> str:
    """月报原文行 → 可读短语：表格取最长语义单元，剥引用符/加粗星号/进度条。"""
    s = (line or "").strip()
    if s.startswith("|"):
        cells = [c.strip() for c in s.strip("|").split("|")]
        cells = [c for c in cells if c and not set(c) <= set("-: ") and "█" not in c]
        s = max(cells, key=len) if cells else s
    s = re.sub(r"^[>\-\*\s]+", "", s).replace("**", "").replace("`", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit]


# 脚注/路径/口径说明行：2026-03 回填试跑实证——老格式月报的「数据来源：/Users/...」
# 被当成系统建设成果抽进人生版本的版本设定，产出一句谁也读不懂的候选。
JUNK_LINE = re.compile(r"^(数据来源|来源|出处|注|表[:：]|口径|判据|复算[:：]|说明)"
                       r"|/Users/|~/|\bhttp[s]?://")


def _is_prose(s: str) -> bool:
    """够不够当"版本设定"的证据：过短/纯符号/进度条/脚注路径行都不算。"""
    if len(s) < 12 or "█" in s:
        return False
    if JUNK_LINE.search(s):
        return False
    return not re.fullmatch(r"[\d\W]*", s)


def gravity_candidates(month: str, lookback: int = 6) -> dict:
    """机械判据：同一**约束域**在 lookback 个月内出现 ≥3 个不同月份 → 重力候选。

    为什么不按风险名原文精确匹配（2026-12-22 实测否掉）：你每月重写风险措辞，近 6 月
    17 条风险名归一化后最多重复 2 次 ⇒ 精确匹配恒 0 命中＝把"闸没牙"伪装成"没有重力"。
    故按域词表归类，词表真源 = `container_contract.GRAVITY_DOMAINS`（你可编辑）。
    ⛔不替你判定它是不是真边界——这里只给"重复了几个月"的事实。
    """
    agg, coverage = {}, []
    for i in range(lookback):
        mm = _shift_month(month, -i)
        names = _risk_names(mm)
        coverage.append((mm, len(names)))
        for nm in names:
            for dom, pat in CC.GRAVITY_DOMAINS:
                if re.search(pat, nm, re.I):
                    agg.setdefault(dom, {}).setdefault(mm, []).append(_phrase(nm, 60))
    cand = [(d, len(ms), ms) for d, ms in agg.items() if len(ms) >= 3]
    cand.sort(key=lambda x: (-x[1], x[0]))
    return {"candidates": cand, "coverage": coverage,
            "parsed": sum(1 for _, n in coverage if n)}


def month_trial_entries(month: str, limit: int = 12) -> list:
    """从本月系统日志开采带试验/验证特征的任务条目（已发生的事实）。"""
    out = []
    if not os.path.isdir(SYSLOG_DIR):
        return out
    for fname in sorted(os.listdir(SYSLOG_DIR)):
        if not fname.startswith("系统日志_") or month not in fname or not fname.endswith(".md"):
            continue
        body = read_file(os.path.join(SYSLOG_DIR, fname))
        for blk in re.split(r"(?=^### )", body, flags=re.M):
            if not blk.startswith("### "):
                continue
            head = blk.split("\n", 1)[0]
            typ = re.search(r"^\s*-\s*\*\*类型\*\*[：:]\s*(.+)$", blk, re.M)
            con = re.search(r"^\s*-\s*\*\*结论\*\*[：:]\s*(.+)$", blk, re.M)
            fil = re.search(r"^\s*-\s*\*\*涉及文件\*\*[：:]\s*(.+)$", blk, re.M)
            hay = head + " " + (typ.group(1) if typ else "") + " " + (con.group(1) if con else "")
            if TRIAL_PATTERN.search(hay):
                out.append({
                    "title": re.sub(r"^###\s*", "", head).strip(),
                    "type": (typ.group(1).strip() if typ else "未标类型"),
                    "conclusion": (con.group(1).strip()[:400] if con else ""),
                    "files": len(re.split(r"[；;、]", fil.group(1))) if fil else 0,
                })
            if len(out) >= limit:
                return out
    return out


def _due(month: str, day: int = 5) -> str:
    """欠账到期日：次月 day 日（与月报节拍对齐）。

    补跑历史月时次月早已过去——写一个已过期日期＝生出来当天就逾期，欠账失去意义。
    故到期日取 `max(次月day, 今天+7天)`：当月正常节拍不变，补跑自动落到未来。
    """
    nominal = "%s-%02d" % (_shift_month(month, 1), min(day, 28))
    floor = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    return max(nominal, floor)


def generate_life_versions(month: str, data: dict, trials: list) -> str:
    """人生版本候选：从月报北极星/洞察/成就机械开采，判定与想象留你。"""
    due = _due(month)
    pools = [("月报高光", data.get("highlights", [])),
             ("月报洞察", data.get("core_insights", [])),
             ("系统建设", data.get("system_achievements", []))]
    ev = []
    for label, rows in pools:
        for r in rows:
            p = _phrase(r)
            if _is_prose(p):
                ev.append((label, p))
                break                     # 每池只取第一条合格证据，⛔堆同一来源
    risk = next((_phrase(r) for r in data.get("risks", []) if _is_prose(_phrase(r))),
                "本月月报风险表未采到条目")
    _ev = lambda i: f"{ev[i][0]}：{ev[i][1]}" if len(ev) > i else "（本月无可开采的合格证据）"
    lines = [f"""---
title: 人生版本候选_{month}-月报开采
type: plan
date: {datetime.now().strftime("%Y-%m-%d")}
version: v1.0
status: 待你确认
summary: 由本月月报机械开采的方向候选，非AI想象
source: distill_containers.py --generate（月报第6.5步） | 发现者：Qoder Desktop
author: 皮叔
tags: [人生版本]
area: 人生版本
---
# 人生版本候选 · {month}

> 生成：distill_containers.py（开采，不想象）｜ 状态：待你确认 ｜ 到期：{due}
> 来源字段全部指向本月月报/成就证据/认知发现原文；五年时间线与四项评估属你的想象，
> AI ⛔代填，一律留 `【待你确认】`——这是合法欠账态，会被 --verify 计入 🟡 而非 ✅。

## 候选方向

### 1. 【待你确认】命名（六字内）

- **版本设定**：「{_ev(0)}」
- **五年时间线要点**：【待你确认】第一年 / 第三年 / 第五年
- **待测试问题**：
  1. 这个方向在本月已点名的约束「{risk}」面前是否仍然成立？
  2. 它与我本月的实际投入重心一致吗（见成就证据/{month}-系统建设成果.md）？
- **四项评估**：物力【待你确认】｜喜欢程度【待你确认】｜自信心【待你确认】｜一致性【待你确认】
- **反愿景**：【待你确认】（这一版若不走会沦为的样子）
- **原型线索**：{('「'+_phrase(trials[0]['title'], 80)+'」') if trials else '本月系统日志无试验类条目可挂'}
"""]
    if len(ev) >= 2:
        lines.append(f"""
### 2. 【待你确认】命名（六字内）

- **版本设定**：「{_ev(1)}」
- **五年时间线要点**：【待你确认】第一年 / 第三年 / 第五年
- **待测试问题**：
  1. 这条路的第一个可证伪动作是什么？
- **四项评估**：物力【待你确认】｜喜欢程度【待你确认】｜自信心【待你确认】｜一致性【待你确认】
- **反愿景**：【待你确认】
- **原型线索**：{('「'+_phrase(trials[1]['title'], 80)+'」') if len(trials) > 1 else '无'}
""")
    lines.append(f"""
## 开采依据（可复算）

| 候选 | 证据来源 | 合格证据条数 |
|---|---|---|
| 1 | {_ev(0)} | {len(ev)} |
| 到期日 | {due}（次月月报节拍与生成日+7 取较晚者） | — |

```
复算：bash $SKILL_ROOT/scripts/dbbin.sh distill_containers.py --generate --month {month}
判据：高光/洞察/系统建设三池各取首条合格原文（≥12字·非进度条·非纯符号），AI⛔改写字面
```
""")
    return "".join(lines)


def generate_boundaries(month: str, data: dict) -> str:
    """已接受边界候选：连续≥3月重复出现的约束域 = 重力候选，判定留你。"""
    due = _due(month)
    g = gravity_candidates(month)
    cand, cov, parsed = g["candidates"], g["coverage"], g["parsed"]
    rows = "".join(
        f"| {i} | {nm} | {n}/6 | {', '.join(sorted(ms))} |\n"
        for i, (nm, n, ms) in enumerate(cand[:8], 1)
    ) or "| — | 近 6 月无 ≥3 个月重复的约束域 | 0 | — |\n"
    # v3.58.1 修生产者漏产：本函数曾只渲染 cand[0] 一条判定槽，
    #   候选清单却列了 5 条——清单说"有 5 个重力候选"，正文只给你 1 个可判的位置，
    #   剩下 4 条既没被判也没被记＝账面上的隐形欠账。逐条建槽，一条不漏。
    verdicts = "".join(
        f"### {i}. {nm}\n\n"
        f"- **重力问题陈述**：{nm}——近 6 月在 {len(ms)} 个月份的风险表中重复出现\n"
        f"- **重复原文（逐月照抄·可回指）**：\n"
        + "".join(f"  - {mm}：{' / '.join(v)}\n" for mm, v in sorted(ms.items()))
        + "- **为何是重力（不是可设计问题）**：【待你确认】外部约束证据是什么？\n"
        "- **重新定向**：【待你确认】接受之后，能量转到哪个可设计版本？\n"
        f"- **关联**：人生版本/{month}-月报开采 / 认知发现/{month}-月报蒸馏\n\n"
        for i, (nm, _n, ms) in enumerate(cand[:8], 1)
    ) or ("### （无候选）\n\n- **重力问题陈述**：近 6 月无 ≥3 个月重复的约束域\n"
          "- **为何是重力（不是可设计问题）**：不适用\n- **重新定向**：不适用\n\n")
    cov_head = " | ".join(m for m, _ in cov)
    cov_sep = "---|" * len(cov)
    cov_row = " | ".join(str(n) if n else "⚠️0" for _, n in cov)
    body = [f"""---
title: 已接受边界候选_{month}-重力筛查
type: explanation
date: {datetime.now().strftime("%Y-%m-%d")}
version: v1.0
status: 待你确认
summary: 近6月月报风险表按约束域归类的重力候选
source: distill_containers.py --generate（月报第6.5步） | 发现者：Qoder Desktop
author: 皮叔
tags: [已接受边界]
area: 已接受边界
---
# 已接受边界候选 · {month}

> 机械判据：同一约束域在近 6 个月的月报风险表中出现于 ≥3 个不同月份 → 重力候选。
> 域词表真源 = `container_contract.GRAVITY_DOMAINS`（你可增删，⛔在生产器里另写一份）。
> AI 只给证据与判据，⛔不替你判定"这是不可变现实"——那是接受边界的前提，属价值判断。
> 状态：待你确认 ｜ 到期：{due}

## 采集覆盖率（先验尺再读数）

| 月份 | {cov_head} |
|---|{cov_sep}
| 风险行数 | {cov_row} |

本月可采月份 **{parsed}/{len(cov)}**。⚠️0 的月份＝该月月报风险表未被判据解析出行，
**不等于该月无风险**（采集失败与事实为空是两件事，混为一谈＝分母说谎）。

## 重力候选清单

| # | 约束域 | 命中月数 | 出现月份 |
|---|---|---|---|
{rows}
## 逐条判定（判定权在你）

{verdicts}## 筛查口径（可复算）

```
读取 03-月报/{{近6月}}-月总结.md 的「风险预警」表首列 → 按 GRAVITY_DOMAINS 归类 → 命中 ≥3 个不同月份即候选
复跑：bash $SKILL_ROOT/scripts/dbbin.sh distill_containers.py --generate --month {month}
```
"""]
    return "".join(body)


def generate_prototypes(month: str, trials: list) -> str:
    """原型试验：已发生事实，可全自动填（唯一无需待确认的容器）。"""
    body = [f"""---
title: 原型试验_{month}-系统日志开采
type: plan
date: {datetime.now().strftime("%Y-%m-%d")}
version: v1.0
status: 完成
summary: 本月系统日志中试验/验证类条目的原型台账
source: distill_containers.py --generate（月报第6.5步） | 发现者：Qoder Desktop
author: 皮叔
tags: [原型试验]
area: 原型试验
---
# 原型试验 · {month}

> 判据：系统日志条目（标题/类型/结论）命中
> `试验|验证|灰度|沙箱|夹具|selftest|负例|一次性|原型|回归|预筛` 即收录。
> 本容器记的是**已发生**的事，故状态=完成，无需待确认（与人生版本/边界不同源）。

"""]
    if not trials:
        body.append(f"""## 本月未开采到试验类条目

- **最小原型**：【待你确认】本月系统日志无命中条目（判据见下）
- **假设**：【待你确认】
- **结果 / 学到什么**：零命中本身是信号——本月没有低成本试错，全在存量上作业。
- **下一步**：到期：{_due(month)}

```
复算：grep -E '试验|验证|灰度|沙箱|夹具|selftest|负例|原型|回归|预筛' \\
  工作日志/系统日志/系统日志_{month}-*.md
```
""")
    for i, t in enumerate(trials, 1):
        body.append(f"""## {i}. {t['title'][:60]}

- **最小原型**（本月实做的一次性动作，非待设计）：「{_phrase(t['title'], 120)}」
- **假设**：「{_phrase(t['type'], 60)}」
- **结果 / 学到什么**：{('「' + _phrase(t['conclusion'], 150) + '」') if t['conclusion'] else '（该条目结论字段为空）'}
- **成本**：系统日志「涉及文件」分列计数 {t['files']} 项
- **出处**：工作日志/系统日志/系统日志_{month}-*.md（标题行回指）

""")
    return "".join(body)


def relink_current(month: str) -> str:
    """`自画像/当前.md` 归主：由本脚本机械重链到本月自画像，⛔再不停在旧月。

    病源：当前.md 原为指向 2026-08.md 的软链，9/10/11 三个月自画像排在它后面而无人
    更新；全库零引用=没有主人。现给它主人=本函数，消费者=月报第6.5步。
    """
    src = os.path.join(GREATEST_ME, "自画像", f"{month}.md")
    cur = os.path.join(GREATEST_ME, "自画像", "当前.md")
    if not os.path.isfile(src):
        return f"跳过重链（本月自画像不存在）: {src}"
    target = f"{month}.md"
    if os.path.islink(cur) and os.readlink(cur) == target:
        return f"当前.md 已在位 → {target}"
    if os.path.exists(cur) or os.path.islink(cur):
        old = os.readlink(cur) if os.path.islink(cur) else "实体文件"
        os.replace(cur, cur + ".bak-" + datetime.now().strftime("%Y%m%d_%H%M%S"))
        os.symlink(target, cur)
        return f"当前.md 重链 {old} → {target}（原件已备份 .bak-*）"
    os.symlink(target, cur)
    return f"当前.md 新建软链 → {target}"


def verify_containers(month: str) -> dict:
    """八容器三态校验——判定逻辑单一真源在 container_contract.py。

    返回体保留 legacy 键（containers/all_pass/missing_files/empty_fields）
    供 SOP 与既有引用消费，另加 pending/compass 两个新面。
    """
    res = CC.verify_all(month)
    legacy = {"containers": {}, "all_pass": res["all_pass"],
              "missing_files": [], "empty_fields": [], "month": month,
              "pending": res["pending"], "summary": res["summary"],
              "contract": res["contract"]}
    for name, r in res["containers"].items():
        defs = CC.containers(month)[name]["required_fields"]
        if r["status"] == "missing":
            # 容器整体缺失时逐字段标不存在（⛔ 沿用"缺键=没记"的老坑：
            #   此前 missing 也走下面的推导式，字段全成 filled:true＝JSON 自证清白）
            fields = {f[0]: {"exists": False, "filled": False} for f in defs}
        else:
            fields = {f[0]: {"exists": f[0] not in r["missing_fields"],
                             "filled": f[0] not in r["missing_fields"]} for f in defs}
        legacy["containers"][name] = {
            "path": r["file"], "exists": r["status"] != "missing",
            "status": r["status"], "tier": r["tier"],
            "compass": r.get("compass"), "note": r.get("note", ""),
            "missing_fields": r["missing_fields"],
            "fields": fields,
        }
        if r["status"] == "missing":
            legacy["missing_files"].append(name)
        for mf in r["missing_fields"]:
            legacy["empty_fields"].append(f"{name}.{mf}")
    return legacy


def main():
    # 环境自检（exit 码族统一·2026-09-11 收口：环境故障=9，与参数错误1区分）
    if not dbenv.self_check(verbose=True):
        sys.exit(9)

    parser = argparse.ArgumentParser(description="八容器回流骨架生成器+三态校验器")
    parser.add_argument("--generate", action="store_true", help="生成八容器骨架/候选文件（5 core + 3 linked）")
    parser.add_argument("--verify", action="store_true", help="按 container_contract 校验八容器三态")
    parser.add_argument("--month", help="月份 YYYY-MM")
    parser.add_argument("--months", help="批量回填多个月：逗号分隔（如 2026-03,2026-04）或区间 2026-03:2026-10")
    parser.add_argument("--linked-only", action="store_true",
                        help="只产三容器（人生版本/已接受边界/原型试验），⛔动五容器与当前.md")
    parser.add_argument("--quiet", action="store_true", help="批量模式：每月份只报一行")
    parser.add_argument("--force", action="store_true", help="强制覆盖已存在的骨架文件")
    try:
        args = parser.parse_args()
    except SystemExit as e:
        # --help 的 SystemExit(0) 必须原样放行（v3.52.6·否则 help 被误报为参数错误）
        if e.code == 0:
            raise
        sys.exit(1)

    if not args.generate and not args.verify:
        print("❌ 必须指定 --generate 或 --verify", file=sys.stderr)
        sys.exit(1)

    months = _parse_months(args)
    if not months:
        print("❌ 必须指定 --month 或 --months", file=sys.stderr)
        sys.exit(1)
    sys.exit(_dispatcher(months, args))


def _parse_months(args) -> list:
    """--months 支持逗号列表与 `A:B` 闭区间；单月仍走 --month（老 SOP 调用面不变）。"""
    if not args.months:
        return [args.month] if args.month else []
    out = []
    for part in args.months.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            a, b = [x.strip() for x in part.split(":", 1)]
            cur = a
            while cur <= b:
                out.append(cur)
                cur = _shift_month(cur, 1)
        else:
            out.append(part)
    return out

def stamp_backfill(path: str, month: str, carryover: bool = False):
    """跨月补采的条目必须自报出身：`溯源回填` 由 container_contract 单列为 ↩。

    ⛔让 12 月补的账冒充"当月就溯源过了"——回填不是造假，冒充才是。
    """
    now = datetime.now()
    if now.strftime("%Y-%m") == month:
        return ""
    content = read_file(path)
    if not content or CC.BACKFILL_MARK in content:
        return ""
    lines = content.splitlines(keepends=True)
    for i, l in enumerate(lines):
        if l.startswith("# "):
            extra = ""
            if carryover and now.strftime("%Y-%m") > month:
                extra = (f"> {CC.CARRYOVER_MARK}：本条目的待裁决项并入现行周期"
                         f"（{now.strftime('%Y-%m')}），⛔为同一个平行未来逐月立债。\n")
            lines.insert(i + 1, f"\n> {CC.BACKFILL_MARK}：本条目产出于 {now.strftime('%Y-%m-%d %H:%M')}"
                              f"，上游是 {month} 的月总结与系统日志——当月未记、事后补采，账分开算。\n" + extra)
            break
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(lines))
    return CC.BACKFILL_MARK


def _generate_one(month: str, args):
    # === --generate 模式 ===
    if args.generate:
        # 从月报提取数据
        data = extract_from_monthly_report(month)
        if "error" in data:
            print(f"❌ {data['error']}", file=sys.stderr)
            print("   请先完成月报生成（第1步），再调用本脚本生成五容器骨架。", file=sys.stderr)
            return 1

        generated = []
        skipped = []

        if not args.linked_only:
            # 1. 自画像
            sp_path = os.path.join(GREATEST_ME, "自画像", f"{month}.md")
            legacy = os.path.join(GREATEST_ME, "自画像",
                                  CC.SELF_PORTRAIT_LEGACY_TPL.format(month=month))
            if os.path.exists(legacy) and not os.path.exists(sp_path) and not args.force:
                skipped.append(f"自画像（{month} 前是历史名 自画像_{month}.md，"
                               f"⛔另起一份=同月双账）: {legacy}")
            elif os.path.exists(sp_path) and not args.force:
                skipped.append(f"自画像（已存在，使用--force覆盖）: {sp_path}")
            else:
                write_file(sp_path, generate_self_portrait(month, data))
                generated.append(f"自画像: {sp_path}")

            # 2. 变化轨迹（追加到现有文件或新建）
            ct_dir = os.path.join(GREATEST_ME, "变化轨迹")
            os.makedirs(ct_dir, exist_ok=True)
            # 查找是否有本月段
            ct_existing = None
            if os.path.isdir(ct_dir):
                for fname in os.listdir(ct_dir):
                    if not fname.endswith(".md"):
                        continue
                    content = read_file(os.path.join(ct_dir, fname))
                    if CC.month_section(content, month):
                        ct_existing = fname
                        break
            if ct_existing and not args.force:
                skipped.append(f"变化轨迹（已有本月段，使用--force覆盖）: {ct_existing}")
            else:
                # 新建或追加到变化轨迹主文件
                ct_main = os.path.join(ct_dir, f"{month}-月报提炼.md")
                if os.path.exists(ct_main) and not args.force:
                    skipped.append(f"变化轨迹（文件已存在，使用--force覆盖）: {ct_main}")
                else:
                    write_file(ct_main, generate_change_trajectory(month, data))
                    generated.append(f"变化轨迹: {ct_main}")

            # 3. 认知发现
            cd_path = os.path.join(GREATEST_ME, "认知发现", f"{month}-月报蒸馏.md")
            if os.path.exists(cd_path) and not args.force:
                skipped.append(f"认知发现（已存在，使用--force覆盖）: {cd_path}")
            else:
                write_file(cd_path, generate_cognitive_discovery(month, data))
                generated.append(f"认知发现: {cd_path}")

            # 4. 回避模式
            ap_path = os.path.join(GREATEST_ME, "回避模式", f"{month}-月报蒸馏.md")
            if os.path.exists(ap_path) and not args.force:
                skipped.append(f"回避模式（已存在，使用--force覆盖）: {ap_path}")
            else:
                write_file(ap_path, generate_avoidance_pattern(month, data))
                generated.append(f"回避模式: {ap_path}")

            # 5. 成就证据
            ae_path = os.path.join(GREATEST_ME, "成就证据", f"{month}-系统建设成果.md")
            if os.path.exists(ae_path) and not args.force:
                skipped.append(f"成就证据（已存在，使用--force覆盖）: {ae_path}")
            else:
                write_file(ae_path, generate_achievement_evidence(month, data))
                generated.append(f"成就证据: {ae_path}")

        # 6-8. 三容器生产者（v3.58.0 纳入管道·此前零生产者零校验）
        trials = month_trial_entries(month)
        lv_path = os.path.join(GREATEST_ME, "人生版本", f"{month}-月报开采.md")
        bd_path = os.path.join(GREATEST_ME, "已接受边界", f"{month}-重力筛查.md")
        pt_path = os.path.join(GREATEST_ME, "原型试验", f"{month}-系统日志开采.md")
        for nm, path, maker in (
            ("人生版本", lv_path, lambda: generate_life_versions(month, data, trials)),
            ("已接受边界", bd_path, lambda: generate_boundaries(month, data)),
            ("原型试验", pt_path, lambda: generate_prototypes(month, trials)),
        ):
            if os.path.exists(path) and not args.force:
                skipped.append(f"{nm}（已存在，使用--force覆盖）: {path}")
            else:
                write_file(path, maker())
                stamp_backfill(path, month, carryover=(nm in ("人生版本", "已接受边界")))
                generated.append(f"{nm}: {path}")

        # 9. 当前.md 归主（机械重链，⛔再不停在旧月）
        relink = "跳过（--linked-only 不动当前.md）" if args.linked_only else relink_current(month)

        # 输出结果
        if args.quiet:
            print(f"✅ {month}：生成 {len(generated)} · 跳过 {len(skipped)} · 试验条目 {len(trials)}")
            return 0
        print("✅ 八容器骨架/候选生成完成")
        print(f"   月份: {month}")
        print(f"   已生成: {len(generated)} 个")
        for g in generated:
            print(f"   ✅ {g}")
        if skipped:
            print(f"   已跳过（已存在）: {len(skipped)} 个")
            for s in skipped:
                print(f"   ⏭️ {s}")
        print(f"   🔗 {relink}")
        print(f"   本月试验条目开采: {len(trials)} 条")
        print()
        print("📌 下一步：")
        print("   1. AI填充五个 core 骨架文件中的【待填充】内容")
        print("   2. 人生版本/已接受边界 的【待你确认】字段由你裁决（带到期日）")
        print("   3. 运行 --verify 校验八容器三态")
        print("   4. 校验通过后运行 finalize_report.py 收口")
        return 0


def _verify_one(month: str):
    # === --verify 模式 ===
    result = verify_containers(month)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    cs = result["containers"]
    core = [n for n, c in cs.items() if c["tier"] == "core"]
    linked = [n for n, c in cs.items() if c["tier"] == "linked"]
    npass = sum(1 for n in core if cs[n]["status"] == "pass")
    npend = sum(1 for n in core + linked if cs[n]["status"] == "pending")
    nbad = [n for n in core + linked if cs[n]["status"] in ("fake", "incomplete")]
    nmiss = [n for n in core + linked if cs[n]["status"] == "missing"]
    nlinked_bad = [n for n in linked if cs[n]["status"] in ("fake", "incomplete", "missing")]

    # core 硬闸：五容器不达标即红（口径不变）
    # linked 显形闸：三容器欠账不阻断月报，但必须显形并升级——
    #   连续两轮欠账由 finalize_report.py 的 linked_debt 台账负责升级判定
    if result["all_pass"]:
        _pd = result["pending"]
        print(f"\n✅ 八容器校验通过（{month}）：{result['summary']}｜"
              f"core {npass}/{len(core)} pass"
              + (f"，🟡待你确认欠账 {len(_pd)} 项：{', '.join(_pd)}（带到期日，可追踪）"
                 if _pd else "，无待确认欠账"), file=sys.stderr)
        return 0
    if nlinked_bad and npass == len(core) and not nbad:
        print(f"\n🟡 五容器通过，三容器欠账显形（{month}）：", file=sys.stderr)
        for n in nlinked_bad:
            c = cs[n]
            why = (c.get("note") or "") + " " + "；".join(c["missing_fields"])
            print(f"   🟡 {n}（{c['status']}）：{why.strip()}｜路径 {c['path']}", file=sys.stderr)
        print(f"   计数：✅{npass} 🟡{npend} 🔴0 ⛔{len(nlinked_bad)}"
              f"（linked 层不阻断月报，欠账已入台账，连续两轮未清由终检升级）", file=sys.stderr)
        return 0
    print(f"\n❌ 容器校验失败（{month}）：", file=sys.stderr)
    if result["missing_files"]:
        print(f"   缺失文件: {', '.join(result['missing_files'])}", file=sys.stderr)
    if result["empty_fields"]:
        print(f"   空字段/未填充/假通过: {', '.join(result['empty_fields'])}", file=sys.stderr)
    comp = cs.get("自画像", {}).get("compass")
    if comp:
        print(f"   指南针溯源：{comp['verdict']}｜{comp['detail']}"
              + (f"｜{comp['upstream']}" if comp.get("upstream") else ""), file=sys.stderr)
    print("   请先运行 --generate 生成骨架，填充【待填充】内容后重新校验。", file=sys.stderr)
    return 2



def _dispatcher(months, args):
    rc = 0
    for m in months:
        if args.generate:
            rc = max(rc, _generate_one(m, args) or 0)
        if args.verify:
            rc = max(rc, _verify_one(m) or 0)
    return rc


if __name__ == "__main__":
    main()
