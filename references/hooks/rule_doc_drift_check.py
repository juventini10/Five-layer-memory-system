#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rule_doc_drift_check.py — 铁律版索引表描述 vs 实盘常驻文件 一致性检查

设计定位（2026-09-15 童灵执行·三明智L2结论落地）：
- 三明智L2评估发现：铁律版索引表写"008已通过MEMORY+SOUL双启动"，
  但实盘MEMORY.md里只有一句指路，008骨架实际只在SOUL.md。
- 本脚本机械检查：索引表声称常驻的铁律，在目标文件里是否真的存在。
- 只报告不自动修复——发现漂移输出⚠️，人决定怎么改。

检查项：
1. resident铁律（索引表标"已通过...强启动"）→ 目标文件里能否搜到该铁律的关键词
2. MEMORY.md里的铁律骨架段（001/002/005）→ 和索引表声称的resident状态是否一致
3. 索引表编号连续性（001-022，009占位）

退出码：0=全部一致，1=有漂移
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import os
import re
import sys

HOME = os.path.expanduser("~")
TIELU_FILE = os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "记忆规则", "用户基本规则-铁律版.md")
MEMORY_FILE = os.path.join(HOME, ".workbuddy", "MEMORY.md")
SOUL_FILE = os.path.join(HOME, ".workbuddy", "user-85eac45f-30b5-450c-b931-5853dc89877c-personal", "SOUL.md")
# Qoder Desktop 端：底线压缩态（001/002/005 口诀）常驻落点（2026-11-17 你令·派生副本须有机械消费者）
QODER_SOUL_FILE = os.path.join(HOME, ".qoder", "rules", "core-soul.md")

# --- 检查1 判据（2026-11-17 换检测器·非调参·#S900）---------------------------
# 病名：原判据 name[:4] 是概率性文字锚法，实测两处假阳性——
#   001「先看清，再动手」前4字吞进中文逗号「先看清，」，而 MEMORY.md 实文作
#      「001 先看清：」不带逗号 → 尺子失配，grep 已证内容在位（非缺失）。
#   008 在 SOUL.md 的常驻形态是回复格式模板本体，不含编号/名称/口诀任何文字锚
#      → 文字锚法结构性判不了，需内容锚。
# 治法：候选集从被检对象（索引表该行）自身派生，任一命中即在场；仅对"模板态常驻、
#   零文字锚"的铁律另挂内容锚——内容锚是布线知识（哪条在哪个载体以何形态存在），
#   归检查器职责，⛔不复制规则条文文本→不构成第二本账；锚失效会报⚠️=负例即信号。
CONTENT_ANCHORS = {"008": "【意图分类】"}
_PUNCT_RE = re.compile(r"[，、。（）()：:；;·\s“”‘’\"']")


def residency_candidates(name, koujue):
    """强锚候选集，全部由索引表该行自身派生：名称全串/去标点名称/去标点前4字/口诀。"""
    clean = _PUNCT_RE.sub("", name)
    out, seen = [], set()
    for c in (name, clean, clean[:4], koujue):
        c = (c or "").strip()
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return out


def residency_hit(text, num, name, koujue):
    """返回命中的锚（str），全不中则返回 None。"""
    for c in residency_candidates(name, koujue):
        if c in text:
            return c
    anchor = CONTENT_ANCHORS.get(num)
    if anchor and anchor in text:
        return f"内容锚{anchor}"
    return None


def read_file(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def parse_index_table(tielu_text):
    """从铁律版提取加载时机索引表，返回 [(编号, 名称, 加载时机描述, resident判断, 末列口诀)]"""
    rows = []
    in_table = False
    for line in tielu_text.splitlines():
        if "加载时机索引表" in line and "##" in line:
            in_table = True
            continue
        if in_table:
            if line.startswith("## ") and "加载时机" not in line:
                break
            m = re.match(r"\|\s*(\d{3})\s*\|([^|]+)\|([^|]+)\|", line)
            if m:
                num = m.group(1).strip()
                name = m.group(2).strip()
                timing = m.group(3).strip()
                cells = [c.strip() for c in line.split("|")[1:-1]]
                koujue = cells[-1] if len(cells) >= 4 else ""
                is_resident = "强启动" in timing or "无需额外 Read" in timing or "已通过" in timing
                rows.append((num, name, timing, is_resident, koujue))
    return rows


def check():
    tielu = read_file(TIELU_FILE)
    memory = read_file(MEMORY_FILE)
    soul = read_file(SOUL_FILE)

    if not tielu:
        print("❌ 铁律版文件不存在:", TIELU_FILE)
        return 1

    issues = []
    rows = parse_index_table(tielu)
    print(f"📋 索引表解析到 {len(rows)} 条铁律")
    print()

    # 载体缺件如实显形：⛔不把"读不到"降级成"内容不在"（铁律-028 否定断言先扫全载体）
    for label, path, text in (("MEMORY.md", MEMORY_FILE, memory), ("SOUL.md", SOUL_FILE, soul)):
        if text is None:
            issues.append(f"⚠️ 常驻载体不存在: {path}——索引表声称在此常驻的铁律无法对账（缺件≠内容缺失，两种红不混）")
            print(f"  ⚪ {label} 文件缺失: {path}")
    print()

    # 检查1: resident铁律是否真的在目标文件里
    print("=== 检查1: resident铁律实盘验证（判据=索引表行自身派生 + 内容锚表）===")
    for num, name, timing, is_resident, koujue in rows:
        if not is_resident:
            continue

        # 索引表说"通过MEMORY.md硬路牌 + SOUL.md强启动"
        claims_memory = "MEMORY" in timing
        claims_soul = "SOUL" in timing

        hit_memory = residency_hit(memory, num, name, koujue) if memory is not None else None
        hit_soul = residency_hit(soul, num, name, koujue) if soul is not None else None

        print(f"  {num} {name[:20]:<22} | 索引表声称: MEMORY={claims_memory} SOUL={claims_soul} | 实盘: MEMORY={'✅' + str(hit_memory) if hit_memory else '❌'} SOUL={'✅' + str(hit_soul) if hit_soul else '❌'}")

        if claims_memory and memory is not None and not hit_memory:
            issues.append(f"⚠️ {num} {name}: 索引表声称在MEMORY.md常驻，但名称/去标点前缀/口诀/内容锚全不中")
        if claims_soul and soul is not None and not hit_soul:
            issues.append(f"⚠️ {num} {name}: 索引表声称在SOUL.md常驻，但名称/去标点前缀/口诀/内容锚全不中")
    print()

    # 检查2: MEMORY.md铁律骨架段实际内容
    print("=== 检查2: MEMORY.md铁律骨架段实盘 ===")
    if memory is None:
        print("  ⚪ 跳过（载体缺件，已在检查1 前显形，不重复计红）")
    skeleton_section = re.search(r"铁律骨架.*?\n(.*?)(?=\n##|\Z)", memory or "", re.DOTALL)
    if skeleton_section:
        skeleton_text = skeleton_section.group(1)
        print(f"  MEMORY.md铁律骨架段内容:")
        for line in skeleton_text.strip().splitlines():
            if line.strip():
                print(f"    {line.strip()}")
        # 提取编号
        skeleton_ids = re.findall(r"(\d{3})\s", skeleton_text)
        print(f"  实盘常驻编号: {skeleton_ids}")
    else:
        if memory is not None:
            issues.append("⚠️ MEMORY.md未找到'铁律骨架'段")
    print()

    # 检查3: 索引表编号连续性
    print("=== 检查3: 索引表编号连续性 ===")
    nums = [int(r[0]) for r in rows]
    # 预期集从被检对象自身派生（B8 根治·2026-10-10 刚叔提请单·条文19 判据-变换一致性）：
    # 原硬编码 range(1,23) 在规则晋升到 037/038 条后把 023-038 全判成"多出编号"＝15 项假阳性，
    # 真·空洞反被淹没；规则每晋升一次这条判据就自动过期，属"判据未随对象演化"标准形态。
    # 跨源一致性（索引行数 vs 正文条目数）由检查1 负责，此处不重复计数职责。
    _hi = max(nums) if nums else 0
    expected = list(range(1, _hi + 1))
    missing = [n for n in expected if n not in nums]
    extra = sorted({n for n in nums if nums.count(n) > 1})
    if missing:
        issues.append(f"⚠️ 索引表缺少编号: {missing}")
    if extra:
        issues.append(f"⚠️ 索引表重号: {extra}")
    if not missing and not extra:
        print(f"  ✅ 001-{_hi:03d} 连续（无空洞·无重号·预期集随索引表自身派生）")
    print()

    # 检查4: Qoder Desktop core-soul 底线压缩态 vs 铁律版索引表末列口诀
    # 判据从被检对象自身派生（承检查3 的 B8 纪律）：⛔不在本件硬编码口诀串，
    # 否则铁律版改了这里不会跟——那正是要防的漂移本身。
    # 039 于 2026-11-19 入列：待办块分诊闸以压缩态常驻，无此检查=散文冒充硬约束（铁律-040 同族）。
    print("=== 检查4: Qoder Desktop core-soul 底线压缩态（001/002/005/039）===")
    qoder_soul = read_file(QODER_SOUL_FILE)
    if qoder_soul is None:
        print(f"  ⚪ 跳过：本端常驻件不存在（未安装 Qoder Desktop）{QODER_SOUL_FILE}")
    else:
        for num in ("001", "002", "005", "039"):
            m = re.search(r"^\|\s*" + num + r"\s*\|(.*)$", tielu, re.MULTILINE)
            if not m:
                issues.append(f"⚠️ {num}: 铁律版索引表无该行，本端压缩态失去真源锚")
                continue
            cells = [c.strip() for c in m.group(1).split("|") if c.strip()]
            koujue = cells[-1] if cells else ""
            if not koujue:
                issues.append(f"⚠️ {num}: 铁律版索引表末列口诀为空，无法对账")
                continue
            hit = koujue in qoder_soul
            print(f"  {num} | 真源口诀「{koujue[:28]}」| core-soul={'✅在' if hit else '❌缺'}")
            if not hit:
                issues.append(f"⚠️ {num}: 铁律版口诀「{koujue}」在 ~/.qoder/rules/core-soul.md 中搜不到（派生副本漂移或被盗改）")
    print()

    # 报告
    print("=" * 50)
    if issues:
        print(f"🔍 发现 {len(issues)} 处漂移:")
        for i in issues:
            print(f"  {i}")
        return 1
    else:
        print("✅ 全部一致，无漂移")
        return 0


if __name__ == "__main__":
    sys.exit(check())
