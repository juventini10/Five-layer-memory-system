#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
"""
derive_reading_status.py — reading_status 事件派生脚本（质证回写管道根治方案·三期）
      v1.2(2026-10-11·真源方向律恢复)：作者你措辞口径回填生产位（10-10 包内装配带入脱敏措辞·致全库 L3/L4 失明+L2 标签包侧化）——脱敏属出包构建链职责，生产位永驻作者口径
职责: 从卡片内「质证事件记录」机械派生 reading_status（L2 判定），更新 INDEX.md status 列。
      ⛔只读卡片+只写 INDEX.md；卡片 frontmatter 零改动（与 regen_ailib_index.py 同构）。
      ⛔只认明确模式，不猜——无法判定的标"待人工"。
      二期升级（2026-08-23·三明智L3评估后）：
        - 新增只升不降 rank 校验（防 S006 被错误降级）
        - 新增 L4 派生规则（引用≥3 且 至少1次你决策引用 = 高置信内化）
      三期升级（2026-08-23·负反馈回路）：
        - 新增负反馈事件检测（应用失败/你质疑/新反证）
        - 负反馈不自动降级，标记"待你复审"（audit_recheck）
        - 用户确认后手动降级（保守设计：降级权归用户）

L2 判定规则（card-schema 原定义"你质疑后卡片存活/修正"）:
  卡内存在 ≥1 个你质证事件 → L2。
  你质证事件模式（任一行匹配）:
    a) 「质证修正」「质证记录」上下文行中含「你锤」或「你宣告」或「你拍板」
    b) 行内含「信息性反证生效」且行内含「用户」
    c) ⚠️ 未实现「你质证/你已质证」裸词识别——一次 dry-run 误升 764 张（误命中"待你质证""你质证/自动化断言"等描述性/待质证语境）。实际仅识别上方明确动作（你锤/你宣告/你拍板/质证修正…用户/信息性反证…用户）及分身质通过等。如需以"你质证"表达质证，请手标 frontmatter reading_status。
  ⛔「只接受一半」式 AI steelman 回应不构成你质证事件（那是 AI 的回应段）。

用法:
  python3 derive_reading_status.py             # 全量派生+写 INDEX
  python3 derive_reading_status.py --dry-run   # 只报告，不写
  python3 derive_reading_status.py --ge-report  # 你质证事件统计（选题反哺信号）
"""
import sys, os, re, glob
from datetime import datetime

from _paths import AILIB_DIR

INDEX_FILE = os.path.join(AILIB_DIR, "INDEX.md") if AILIB_DIR else None
LEDGER_FILE = os.path.join(AILIB_DIR, "引用台账.md") if AILIB_DIR else None

DRY_RUN = "--dry-run" in sys.argv

# 你质证事件模式（保守·只认明确动作+质证上下文）
GE_PATTERNS = [
    re.compile(r"你锤"),                                    # 强：你锤=质证打回动作
    re.compile(r"质证修正[^|]*你"),                          # 质证修正上下文含用户（修正由用户驱动）
    re.compile(r"你宣告"),                                   # 用户明示通过
    re.compile(r"你拍板[^|]*?(?:质证|L2|卡片)"),              # 你拍板且与质证相关
    # 2026-10-26 中立化别名接线（ggs v1.2.2/1.2.3 把模板与条文改成「用户锤/用户宣告/
    #   用户决策引用」，派生端仍你-only → 按新模板写的卡 has_ge_event 恒 False，L2 派生路径
    #   对其关闭=未来必损；本轮实测 1094 卡零用户系样本，故无既有受害者，纯补射程）
    re.compile(r"用户锤"),
    re.compile(r"用户宣告"),
    re.compile(r"用户拍板[^|]*?(?:质证|L2|卡片)"),
    re.compile(r"用户决策[^|]*?(?:质证|通过|认可)"),
    re.compile(r"质证修正[^|]*用户"),
    re.compile(r"信息性反证生效[^|]*你"),                     # 让步判据触发+用户同语境
    re.compile(r"分身质(?:证)?通过"),                         # 强：分身初审通过=代理你质证（兼容"分身质通过/分身质证通过"两种写法）
    re.compile(r"分身宣告"),                                # 分身（分身）明示通过
    re.compile(r"分身初审[^|]*通过"),                         # 分身初审通过
    re.compile(r"分身[^|]*认可"),                            # 分身认可
]
# 分层终审「机制层自动通过」标记（2026-09-21 新增档）——用户 2026-09-08 授权：
#   低风险机制层/方法层 + 高置信度 → 分身自动通过（既非你亲质证、也非 pending 待抽检）。
#   根治实证：该档缺失 → 14 张卡（S976-S990）被写成"待用户抽检" → 门禁判"认可未闭环"
#   → 9/20 转正体检记为尾债（伪债）。一档缺位，全链误判。
MECH_PASS_PATTERN = re.compile(r"机制层自动通过")
# 排除行（描述性引用·非事件记录）
EXCLUDE_PATTERN = re.compile(
    r"等你质证|待你质证|你质证升级|待用户终审|终审交用户|"
    r"你质证对话|你质证记录|你质证历史|你质证反馈|"
    r"精细加工标记.*你质证|"
    r"待分身质证|分身质证升级|分身.*待审核"
)

# 负反馈事件模式（三期新增）：检测到后标记"待你复审"，不自动降级
# 触发条件：应用失败/你质疑/新反证 → 降级权归用户（保守设计）
NF_PATTERNS = [
    re.compile(r"应用失败"),                                  # 立场被应用但决策失败
    re.compile(r"立场[^|]*已过时"),                           # 立场被新证据推翻
    re.compile(r"你质疑[^|]*降级"),                           # 用户明确要求降级
    re.compile(r"质证回退"),                                  # 质证结论：回退到低级
    re.compile(r"你宣告[^|]*降级"),                           # 你宣告该立场不再适用
    re.compile(r"与[^|]*新证据矛盾"),                         # 新证据与立场矛盾
]
# 排除行（非负反馈）
NF_EXCLUDE_PATTERN = re.compile(
    r"等用户复审|待复审|复审中|复审记录"
)


def has_ge_event(text):
    """判定卡内是否存在你质证事件（保守·只认明确动作+质证上下文）"""
    lines = text.split("\n")
    for line in lines:
        # 先过排除过滤器
        if EXCLUDE_PATTERN.search(line):
            continue
        for pat in GE_PATTERNS:
            if pat.search(line):
                return True, line.strip()[:80]
    return False, ""


def has_nf_event(text):
    """判定卡内是否存在负反馈事件（三期新增）
    返回 (是否负反馈, 证据行)
    负反馈不自动降级，仅标记待你复审
    """
    lines = text.split("\n")
    for line in lines:
        if NF_EXCLUDE_PATTERN.search(line):
            continue
        for pat in NF_PATTERNS:
            if pat.search(line):
                return True, line.strip()[:80]
    return False, ""


def parse_index_table(text):
    """解析 INDEX 表格，返回行列表（保留原行文本）"""
    rows = []
    for line in text.split("\n"):
        if not line.startswith("| 立场卡") and not line.startswith("| 技能卡"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        rows.append({"raw": line, "cid": cells[0], "cells": cells})
    return rows


def load_ledger():
    """读引用台账，返回 {card_id: [分类列表]}"""
    ledger = {}
    if not os.path.exists(LEDGER_FILE):
        return ledger
    with open(LEDGER_FILE, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("|") or "卡号" in line or "---" in line:
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            # v1.1(2026-10-11) K卡通道扩展（断点B·任务卡2026-10-11-CSK三卡定位）：#K 行与 #S 行同准入
            if len(cells) < 4 or not (cells[0].startswith("#S") or cells[0].startswith("#K")):
                continue
            cid = ("立场卡" if cells[0].startswith("#S") else "技能卡") + cells[0]
            cat = cells[3]
            # v1.3(2026-10-11) 次数感知：使用声明行支持「×N」批次计数（如 K007 14轮实跑·绑逐轮确认产出·跨任务去重防刷）
            _mult = 1
            if cat == "使用声明":
                _mm = re.search(r"×(\d+)", cells[2] if len(cells) > 2 else "")
                if _mm:
                    _mult = max(1, int(_mm.group(1)))
            ledger.setdefault(cid, []).append((cat, _mult))
    return ledger


def derive_status(card_text):
    """从卡内质证事件派生 status（v1.4·2026-08-23 用户纠正标签虚报）

    标签必须如实区分质证主体：你亲质证 vs 分身质通过。
    分身质通过 ≠ 你已质证——把分身代批标成"你已质证"=虚报用户的动作。
    """
    found, evid = has_ge_event(text=card_text)
    if found:
        # 区分质证主体：你亲质证（你锤/你宣告/你拍板）vs 分身质通过
        # ⛔ 排除「依据链/来源卡」行——那里的你拍板/你宣告是描述权威来源，
        #    不是本次质证事件（2026-09-11 S995/S999 来源标注误升实证）
        SOURCE_LINE_MARK = ("- 权威", "- 推理", "- 反例", "来源卡", "source_", "依据链")
        ge_personal = False
        for line in card_text.split("\n"):
            if line.startswith(SOURCE_LINE_MARK):
                continue
            for p in [
                re.compile(r"你锤"), re.compile(r"你宣告"),
                re.compile(r"你拍板"), re.compile(r"质证修正[^|]*你"),
                # 2026-10-26 同上：亲质证动作的作者中立写法一并认（否则 L2 标签仍偏你-only）
                re.compile(r"用户锤"), re.compile(r"用户宣告"),
                re.compile(r"用户拍板"), re.compile(r"质证修正[^|]*用户"),
                re.compile(r"信息性反证生效[^|]*你"),
            ]:
                if p.search(line):
                    ge_personal = True
                    break
            if ge_personal:
                break
        if ge_personal:
            return "L2（你已质证）", evid
        # 机制层自动通过（用户 09-08 分层终审授权）——优先于 pending 标签：
        #   不冒充你亲质证、也不制造"待用户抽检"假债。
        for line in card_text.split("\n"):
            if MECH_PASS_PATTERN.search(line):
                return "L2（机制层自动通过·皮叔09-08授权）", line.strip()[:80]
        return "L2（分身已质证·待你抽检）", evid
    return None, ""  # 无事件 → 不改变（保持现 status）


# 只升不降：status 阶梯 rank（L1 < L2 < L3 < L4）
STATUS_RANK = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}


def status_rank(status_str):
    """从 status 字符串提取 rank（未知=0）"""
    for k, v in STATUS_RANK.items():
        if status_str.startswith(k):
            return v
    return 0


def derive_upper_status(cid, ledger, card_text, cur_rank=0):
    """从引用台账派生 L3/L4（v1.3·2026-10-11 多信号·你三令「用了就是用了·达次数童灵判·你零日常参与」）：
      信号=使用声明（任务完结声明·绑产出物·跨任务去重·×N 批次感知）＋你决策引用（显式点名·旧路保留）
      L3 = 使用≥1 或 你决策≥1
      L4 = 使用≥3（反复被用且无反证·童灵判定·机制/方法层）或 你决策≥2
      价值层卡（level=价值层）：童灵只提名不升格（宪法第11条·cap L3+提名标注）
      ⛔防虚报闸：使用声明须绑产出物（声明于任务完结·非文档罗列）＋月度抽检＋你推翻率监控＋负反馈待复审（NF 通道不变）
      历史：2026-09-11 根治（AI 依据引用不单独升格·137/135 虚标案）——本案以「使用声明绑产出物」继承其防虚报意图，同时消除「你显式点名」的承诺衰减点（S009/S886）。
    """
    cats = ledger.get(cid, [])
    use_n = sum(n for c, n in cats if c.startswith("使用声明"))
    ge_n = sum(1 for c, n in cats if ("你决策引用" in c or "用户决策引用" in c))
    is_value = re.search(r"^level:\s*价值层", card_text, re.M) is not None
    if use_n >= 3 or ge_n >= 2:
        if is_value:
            return "L3（已应用·价值层童灵提名待你终审）", f"引用台账：使用×{use_n}·你决策×{ge_n}（价值层cap·提名待你终审）"
        return "L4（已内化）", f"引用台账：使用×{use_n}·你决策×{ge_n}（童灵判定·机制/方法层）"
    # L2 前提闸（v1.3·S010 正确性前提）：使用声明路径升 L3 须卡已过质证（L2）——用未质证的卡=用未验证的东西；
    # 你决策路径豁免（显式点名=最强信号·你对未质证卡的采纳本身即认可）
    if ge_n >= 1:
        return "L3（已应用）", f"引用台账：你决策引用×{ge_n}"
    if use_n >= 1 and cur_rank >= 2:
        return "L3（已应用）", f"引用台账：使用×{use_n}（卡已L2·你验收待累积）"
    return None, ""


def ge_report():
    """你质证事件统计（选题反哺信号·三期）"""
    cards = {}
    for p in sorted(glob.glob(os.path.join(AILIB_DIR, "*.md"))):
        base = os.path.basename(p)
        if base == "INDEX.md" or not (base.startswith("立场卡") or base.startswith("技能卡")):
            continue
        with open(p, encoding="utf-8") as f:
            cards[base] = f.read()
    events = []
    for base, text in cards.items():
        found, evid = has_ge_event(text)
        if found:
            # 提取锤点/宣告主题
            m = re.search(r"(?:你|用户)锤[^）]*[“”]([^“”]+)", text) or re.search(r"(?:你|用户)宣告[^）]*", text)
            topic = m.group(0)[:60] if m else evid
            events.append((base.split("-")[0], topic))
    print(f"🔨 你质证事件统计: {len(events)} 张卡")
    for cid, topic in events:
        print(f"   {cid}: {topic}")
    return 0


def main():
    if "--ge-report" in sys.argv:
        return ge_report()
    cards = {}
    for p in sorted(glob.glob(os.path.join(AILIB_DIR, "*.md"))):
        base = os.path.basename(p)
        if base == "INDEX.md" or not (base.startswith("立场卡") or base.startswith("技能卡")):
            continue
        with open(p, encoding="utf-8") as f:
            cards[base] = f.read()

    with open(INDEX_FILE, encoding="utf-8") as f:
        index_text = f.read()

    rows = parse_index_table(index_text)
    ledger = load_ledger()
    changes = []
    audit = []  # 有质证段但无用户事件的卡（待人工关注）
    nf_audit = []  # 负反馈标记（三期新增）：待你复审降级

    for row in rows:
        cid = row["cid"]
        # 卡文件名 = cid-主题.md，匹配目录里的文件
        card_text = None
        for base, text in cards.items():
            if base.startswith(cid + "-") or base.startswith(cid + "."):
                card_text = text
                break
        if card_text is None:
            continue
        cur = row["cells"][4] if len(row["cells"]) > 4 else ""
        cur_rank = status_rank(cur)
        # 优先级：L3/L4（台账派生） > L2（质证事件派生）
        upper, upper_evid = derive_upper_status(cid, ledger, card_text, cur_rank=cur_rank)
        if upper and status_rank(upper) > cur_rank:
            changes.append((cid, cur, upper, upper_evid))
            continue
        new_status, evid = derive_status(card_text)
        # 只升不降：status rank 必须更高才应用；但标签虚报修正（同rank不同主体标签）也须纠正
        if new_status and (status_rank(new_status) > cur_rank or (new_status != cur and status_rank(new_status) == cur_rank)):
            changes.append((cid, cur, new_status, evid))
        # 有质证上下文但无用户事件 → 审计提示
        elif not new_status and ("质证修正" in card_text or "质证记录" in card_text):
            if not any(w in card_text for w in (a + s for a in ("你", "用户") for s in ("锤", "宣告", "拍板"))):
                audit.append(cid)
        # 负反馈检测（三期新增）：标记待你复审
        nf_found, nf_evid = has_nf_event(card_text)
        if nf_found and cur_rank >= 3:
            nf_audit.append((cid, cur, nf_evid))

    print(f"📚 扫描卡片: {len(cards)} 张 | INDEX 行: {len(rows)} 行 | 台账条目: {sum(len(v) for v in ledger.values())} 条")
    print(f"🔧 派生变更: {len(changes)} 张")
    for cid, cur, new, evid in changes:
        print(f"   {cid}: {cur} → {new}")
        print(f"      证据: {evid}")
    print(f"👁️  有质证段但无你事件（保持现状态）: {len(audit)} 张")
    for cid in audit:
        print(f"   - {cid}")
    print(f"⚠️  负反馈标记（待你复审·不自动降级）: {len(nf_audit)} 张")
    for cid, cur, nf_evid in nf_audit:
        print(f"   - {cid} [{cur}]: {nf_evid}")

    if DRY_RUN:
        print("ℹ️  dry-run 模式：不写入 INDEX")
        return 0

    if changes:
        new_text = index_text
        for cid, cur, new, evid in changes:
            # 更新该行的 status 列（第6列）
            pattern = re.compile(r"^(\| " + re.escape(cid) + r" \|.*?\n)", re.M)
            for m in pattern.finditer(new_text):
                line = m.group(1)
                cells = line.strip().strip("|").split("|")
                cells = [c.strip() for c in cells]
                if len(cells) >= 5 and cells[4] != new:
                    cells[4] = new
                    new_line = "| " + " | ".join(cells) + " |\n"
                    new_text = new_text.replace(line, new_line, 1)
                    break
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            f.write(new_text)
        print(f"✅ INDEX.md 已更新（{len(changes)} 处 status 派生写入）")
    else:
        print("✅ 无变更（所有卡 status 已与事件记录一致）")
    return 0


if __name__ == "__main__":
    from _paths import INSTALLED
    if not INSTALLED:
        print("❌ 未安装态：请先完成安装（需 [记忆共享中心]/脚本中心 布局）")
        sys.exit(1)
    sys.exit(main())
