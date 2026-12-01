#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
regen_ailib_index.py — AI学习库 INDEX.md 编译产物生成器（D-F11 精神·S017 自锁落地）
职责: 从 AI学习库 卡片 frontmatter 全量重建 INDEX.md（frontmatter+说明块保留，表格体重建）。
      早期卡缺字段从旧 INDEX 历史行补（key 归一: #S005 == 立场卡#S005）。
      ⛔只读卡片+只写 INDEX.md；卡片 frontmatter 零改动（派生数据重建·永不手写）。
用法: python3 regen_ailib_index.py
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys, os, re, glob, subprocess
from datetime import datetime

HOME = os.path.expanduser("~")
_AILIB_CANDIDATES = [
    os.path.join(HOME, "[日记仓库]", "2-知识库", "09-AI学习库"),   # 真源（2026-12-01 修：原写 [日记仓库] 占位符未替换→glob 0 张→"无卡片可索引"，S1135 建卡后无法进 INDEX）
    os.path.join(HOME, "[记忆共享中心]", "知识库", "AI学习库"),                             # 软链/作者机兜底
]
AILIB_DIR = (os.environ.get("KB_AILIB_ROOT")
             or next((d for d in _AILIB_CANDIDATES if os.path.isdir(d)), _AILIB_CANDIDATES[0]))  # 2026-10-18 Loop硬隔离：沙箱env优先·防作者机直跑写真库  # 2026-10-12 C''波次2(卡内部台账·软链缓冲期逮出的漏改第1处·拆链前清单清零)
INDEX_FILE = os.path.join(AILIB_DIR, "INDEX.md")
LINT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lint_collision_card.py")

# 非卡功能文件排除清单（2026-10-26 根治「在盘索引缺席」假红）：这些件与卡共库
#   （09-AI学习库）但非卡——评测报告/五本功能台账/候选队列，各有活消费者、物理位置不可挪：
#   触发台账.md ← record_card_trigger.py 数据源；跨类型碰撞候选-蓝图索引卡↔立场卡.md ←
#   cross_type_collision_scan.py 生产物 + good-good-study topic-selection.md 池3硬编码路径；
#   碰撞卡多视角评测.md ← 检索语料 doc_corpus.json 收录；引用台账.md ←
#   derive_reading_status.py / scan_citation_candidates.py 消费（L3/L4 派生源）；
#   合并台账.md ← build_spotpack.py / doenglingz_drift_check_remind.py 消费（④.6 去重验收账）；
#   技能卡候选台账.md ← 技能卡④.5 管线（候选/被挡清单）；
#   冲突判定台账.md ← scan_card_citations.py v1.1 消费（冲突复审出口）；
#   跨类型碰撞候选-概念卡↔立场卡.md ← cross_type_collision_scan.py 概念卡×立场卡扫描产物（候选队列·2026-11-04 建档时漏登记）。
#   regen 按「目录下 *.md=卡」假设扫描，无 card_id 即列"账实脱钩"——对上述各件是判据失配假红（件数⛔写死进注释：派生计数必漂，以集合本身为真源）。
#   ⛔新功能文件入本目录须登记此清单，否则回到假红显形——宁假红勿静默（fail-loud 精神不变）。
NON_CARD_FILES = {
    "碰撞卡多视角评测.md",
    "触发台账.md",
    "跨类型碰撞候选-蓝图索引卡↔立场卡.md",
    "跨类型碰撞候选-概念卡↔立场卡.md",
    "引用台账.md",
    "冲突判定台账.md",
    "合并台账.md",
    "技能卡候选台账.md",
}

# 2026-09-30 缺件自愈（与包内 references/知识联邦引擎-min/scripts/regen_ailib_index.py **同源同构**·
#   ⛔防「同一逻辑两处实现」判据漂移）：无 INDEX.md 时原逻辑走 `old=""` → 下方结构正则
#   `^(---\n.*?\n---\n)(.*?)(\n\| 卡号)` 定位失败 rc=1 ＝**首张落卡必失败**（新装端用户态）。
#   作者机有历史 INDEX 故不显症状（典型「作者态 vs 端用户态口径分离」）；此骨架令两侧同语义
#   （幂等·仅在缺件时生效）。骨架结构必须满足该正则：frontmatter + 说明块 + 表头。
_DEFAULT_INDEX_SKELETON = """---
title: AI学习库索引
type: index
note: 编译产物·由 regen_ailib_index.py 全量重建
---

> 本文件为**编译产物**（AI学习库卡片 frontmatter 的机械聚合），⛔DO NOT 手工编辑；
> 增删改卡后重跑 `regen_ailib_index.py` 即重建。

| 卡号 | 主题 | 类型 | 领域 | reading_status | 日期 | 来源 |
|------|------|------|------|:---:|------|------|
"""

def parse_fm(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"')
    return fm

def norm_cid(c):
    """归一卡号：#S005 / 立场卡#S005 → 立场卡#S005（表格 key 统一）"""
    return c if c.startswith(("立场卡", "技能卡")) else ("立场卡" + c if c.startswith("#S") else "技能卡" + c)

def parse_history(text):
    hist = {}
    for line in text.split("\n"):
        if not line.startswith("| #") and not line.startswith("| 立场卡") and not line.startswith("| 技能卡"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        cid = norm_cid(cells[0])
        if len(cells) == 6:
            hist[cid] = {"src": cells[2], "evid": cells[3], "date": cells[5]}
        elif len(cells) == 7:
            hist[cid] = {"src": cells[6], "evid": "", "date": cells[5]}
    return hist

def main():
    # 管道闸（gate A·2026-08-07 立·根除静默失败）：重建 INDEX 前强制 lint --strict
    # 任何含碰撞来源的卡不合规（HARD/SOFT 任一）→ 非零退出拒建，S054 类事故结构上不可能
    lint = subprocess.run([sys.executable, LINT_PATH, "--strict"], capture_output=True, text=True)
    if lint.stdout:
        print(lint.stdout, end="")
    if lint.returncode != 0:
        raise SystemExit(f"❌ 碰撞卡 lint 未过（exit={lint.returncode}）——拒绝重建 INDEX。先按上面 lint 报错修卡，再重跑 regen。")
    old = open(INDEX_FILE, encoding="utf-8").read() if os.path.exists(INDEX_FILE) else ""
    # 2026-09-30 缺件自愈（见 _DEFAULT_INDEX_SKELETON 注释）：新装无 INDEX.md 时以骨架为基底，
    # ⛔不因缺件而 rc=1（那会让端用户「首张落卡」永久失败）。与包内 -min 版同源同构。
    if not old:
        old = _DEFAULT_INDEX_SKELETON
    hist = parse_history(old)
    # ── gate A2：新增卡落库前结构硬闸（2026-10-26 根治·good-good-study 评估轮 #34/#10）
    #    病根：card_schema_check.py 这道闸"在位但不在链上"——regen 零调用，实测 6 张
    #      新卡里 3 张今日 rc=1 却已被 INDEX 以「主题=?」收编（? 兜底=把缺字段静默编译进索引）。
    #    设计：只挡"本轮新增"（cid 不在旧 INDEX 者），存量不追溯判红（⛔假红海啸·与 REL 缓冲同构）；
    #      闸件缺失→显形告警并放行（装机态降级口径，⛔不静默当作已核）。
    _GATE = os.path.expanduser("[记忆共享中心]/技能配置/good-good-study/scripts/card_schema_check.py")
    if os.path.exists(_GATE):
        _new = []
        for _p in sorted(glob.glob(os.path.join(AILIB_DIR, "*.md"))):
            if os.path.basename(_p) == "INDEX.md":
                continue
            _cid = parse_fm(open(_p, encoding="utf-8").read()).get("card_id", "")
            if _cid and _cid not in hist:
                _new.append((_p, _cid))
        _failed = []
        for _p, _cid in _new:
            r = subprocess.run([sys.executable, "-B", _GATE, _p], capture_output=True, text=True)
            if r.returncode != 0:
                _failed.append((_cid, (r.stdout + r.stderr).strip().splitlines()[-2:]))
        if _failed:
            print("\n".join("   · %s：%s" % (c, " / ".join(x)) for c, x in _failed))
            raise SystemExit(f"❌ {len(_failed)} 张**新增**卡未过 card_schema_check 硬闸——拒绝编进 INDEX。"
                             f"补全字段后重跑（存量卡不受本闸追溯）。")
        print(f"✅ gate A2 新增卡结构闸：{len(_new)} 张新增全部过闸（存量不追溯）")
    else:
        print(f"⚠️ gate A2 未生效：找不到 {_GATE}（装机态/换机属设计内，本闸降级放行·显形不静默）")
    cards = []
    skipped_no_cid = []
    excluded_non_card = []
    for p in sorted(glob.glob(os.path.join(AILIB_DIR, "*.md"))):
        if os.path.basename(p) == "INDEX.md":
            continue
        if os.path.basename(p) in NON_CARD_FILES:
            excluded_non_card.append(os.path.basename(p))
            continue
        fm = parse_fm(open(p, encoding="utf-8").read())
        cid = fm.get("card_id", "")
        if not cid:
            # fail-loud（2026-10-02·守卫规范 §3.5「崩点静默/静默 continue」同族根治·§3.9c 崩点静默律）：
            # 原为静默 continue → 无 card_id 的卡永不进 INDEX 且零告警；S827/S828/S975/S1061 四张卡
            # 曾因此长期"磁盘有、索引无"而无人知（10-02 审计补登 INDEX，下次重建又被抹掉＝补登≠根治）。
            # ⛔DO NOT 静默跳过——"扫到但认不出"必须显形，否则该形态永久静默（对齐 story: 同源律两通道口径须一致）。
            skipped_no_cid.append(os.path.basename(p))
            continue
        # 机械断言（S017自锁·2026-08-06）：文件名 MUST 以 card_id 开头——命名漂移零容忍
        fname = os.path.basename(p).replace(".md", "")
        if not fname.startswith(cid):
            raise SystemExit(f"❌ 命名漂移: 文件名 '{fname}' 不以 card_id '{cid}' 开头——"
                             f"按 card-schema 重命名为 '{cid}-{{主题}}.md'")
        topic = fm.get("topic", "?")
        typ = fm.get("type", "?")
        dom = fm.get("领域分诊", "?")
        status = fm.get("reading_status", "L1")
        date = fm.get("date", "")
        src = (fm.get("碰撞来源") or fm.get("触发残差") or fm.get("触发来源") or "").strip()
        h = hist.get(cid, {})
        if not date: date = h.get("date", "")
        if not src: src = h.get("src", "")
        cards.append(f"| {cid} | {topic} | {typ} | {dom} | {status} | {date} | {src} |")
    if excluded_non_card:
        print(f"ℹ️ 已排除 {len(excluded_non_card)} 件非卡功能文件（登记于 NON_CARD_FILES·设计内共库非脱钩）：")
        for fn in excluded_non_card:
            print(f"   - {fn}")
    if skipped_no_cid:
        print(f"⚠️ 跳过 {len(skipped_no_cid)} 张无 card_id 的卡（frontmatter 缺失/畸形·永不会进 INDEX）：")
        for fn in skipped_no_cid:
            print(f"   - {fn}")
        print("   ⛔ 这些卡实体在盘但索引缺席＝账实脱钩；补齐 frontmatter 后重跑本脚本。")
    if not cards:
        print("⚠️ 无卡片可索引"); return 1
    cards.sort(key=lambda r: r.split("|")[1].strip())
    header = "| 卡号 | 主题 | 类型 | 领域 | reading_status | 日期 | 来源 |"
    sep = "|------|------|------|------|:---:|------|------|"
    body = "\n".join(cards)

    # 提取旧文件 frontmatter（--- 到 ---）与首个表格前的说明块
    m = re.match(r"^(---\n.*?\n---\n)(.*?)(\n\| 卡号)", old, re.S)
    if not m:
        print("❌ 无法定位旧 INDEX 结构"); return 1
    frontmatter, pre_notes = m.group(1), m.group(2)
    # 提取表格后说明块（留存机制等）：从第一个 `---` 分隔（表格后）到文件尾
    # post 说明块：留存机制段，到下一个表格行或文件尾截断（防抓进旧表格）
    post_match = re.search(r"\n---\n(> \*\*留存机制[\s\S]*?)(?=\n\| #|\n\| 立场卡|\n\| 技能卡|\n\| 卡号|$)", old)
    post_notes = post_match.group(1).rstrip() if post_match else ""

    # 严格幂等：frontmatter/pre_notes/post_notes 全部 strip 归一，空白不参与状态
    new = (frontmatter.rstrip() + "\n\n" + pre_notes.strip() + "\n\n" +
           header + "\n" + sep + "\n" + body)
    if post_notes:
        new += "\n\n---\n" + post_notes.strip()
    new = new.rstrip() + "\n"
    open(INDEX_FILE, "w", encoding="utf-8").write(new)
    print(f"✅ INDEX.md 重建完成: {len(cards)} 张卡 | {datetime.now().strftime('%H:%M')}")

    # 向量化挂接（第二刀·2026-08-07）：INDEX 重建后顺带增量检查知识向量库（零新增流水线）
    # build_kb_vectors.py 无变化时秒级返回（md5 复用不加载模型），有新卡才编码；失败不影响 INDEX 结果
    vec_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_kb_vectors.py")
    try:
        subprocess.run([sys.executable, vec_script], check=False)
    except Exception as e:
        print(f"⚠️ 向量库增量检查失败（不影响 INDEX 结果）: {e}")

    # reading_status 派生挂接（质证回写管道根治·2026-08-17）：
    # derive_reading_status.py 从卡内质证事件记录机械派生 L2，写 INDEX status 列
    # （与 INDEX 编译同构；无事件零变更，失败不影响 INDEX 结构结果）
    derive_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "derive_reading_status.py")
    try:
        subprocess.run([sys.executable, derive_script], check=False)
    except Exception as e:
        print(f"⚠️ reading_status 派生失败（不影响 INDEX 结构结果）: {e}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
