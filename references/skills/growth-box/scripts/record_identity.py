#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""record_identity.py — 成长箱"一条记录"的身份判据唯一住所（SSOT）

立病根：同一份 learnings 数据在不同消费者处有不同切分判据（有的只认 `## [ID]` 括号形，
有的双方言兼容），写入口形态与读侧口径不同源 ⇒ 观测面静默缩水 ⇒ 空绿灯。
本模块把"什么算一条记录"收进一处，消费者只许 import 或登记豁免。

用法：
  python3 record_identity.py <文件/目录> [...]        差集显形（标题总数 vs 进域条目数）
  python3 record_identity.py <路径> --json            同上，机器可读
  python3 record_identity.py --self-test              夹具自测（正/负/变异）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import io
import json
import os
import re
import sys

__version__ = "1.2.0"

# ── 身份判据（唯一住所·消费者⛔再内联第二套）────────────────────────────
# 括号形：`## [内部记录] 标题` / `### [QCN-T-001] 标题`
# 裸形　：`## 内部记录 | 标题` / `## ERR-20261207-006 标题`
BRACKET_ID = r"\[([^\]]+)\]"
BARE_ID = r"([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+-\d{1,4})"
RECORD_HEAD_RE = re.compile(
    r"^(#{2,4})\s+(?:" + BRACKET_ID + r"|" + BARE_ID + r")", re.M
)
SPLIT_RE = re.compile(r"(?=^#{2,4}\s+(?:" + BRACKET_ID + r"|" + BARE_ID + r"))", re.M)
# 登记用：字面串相等即口径一致（跨根消费者无法 import 时，由守卫比对）
SSOT_PATTERN = RECORD_HEAD_RE.pattern

# 断言域生效日（ID 日期）：此前条目一律"显形不阻断"，此后新条目硬断言。
# 一个口径同时管两件事：
#   ① 方言放宽——原括号单方言尺子对目录内 295 条裸形记录零覆盖＝空绿灯（2026-12-20 实证：
#      同一条目改写成括号形后立刻被判出缺 Why 与 Area 越枚举两项实伤）；
#   ② 边界修正——裸形标题成为切分锚点后，原先被并块掩盖的存量缺口会露出（实证 内部记录
#      缺 How to apply，属他端历史条目，本端⛔代改正文）。
# ⛔按 Logged 祖父化（Logged 可回填＝负例逃逸·v2.6.0 同一教训）；按 ID 日期（写入时铸造）。
# ⛔一步切红：实测存量缺口 10 条，红风暴＝等于没有闸（v2.3.0b 自述教训）。
DOMAIN_ASSERT_FROM = "2026-12-20"


def is_assertable(rec):
    """该记录是否进硬断言域：ID 日期≥生效日；无日期形 ID 的括号条目沿用原域（不丢既有覆盖）。"""
    if rec["id_date"]:
        return rec["id_date"] >= DOMAIN_ASSERT_FROM
    return rec["dialect"] == "bracket"


DATE_ID_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-(\d{4})(\d{2})(\d{2})-\d{1,4}$")

# 正文引用形（v1.2.0 从 growth_box_schema_check.py L253 私有 ID_RX 原样搬入·零行为变更）。
# 语义与上面两个不同，⛔混用：本形不判"什么算一条记录"，只从散文/表格里抓"提到了哪个 ID"，
# 供蒸馏配对（🔴表行 ↔ 🔴详情）与交叉引用对账使用。历史上它在消费者里是第四套私有形状
# （`[A-Z]{1,4}-?20\d{6}-\d{2,4}`），与记录切分口径不同源⇒改形状只能改一处这件事不成立。
# 归真源后：形状变更＝本文件一处改＋跑 consumers --self-test；⛔在消费者再内联第二套。
# 已知形状差（如实显形，⛔静默扩大断言面）：本形不认多段前缀 `JOB-003-20260919-006`（记录形认），
#   放宽会改变 pair_audit 判定结果，属行为变更而非归一——挂账见 `references/记录身份存量债务.md`。
ID_MENTION_RE = re.compile(r"[A-Z]{1,4}-?20\d{6}-\d{2,4}")

# ── 候选卡（成长箱/candidates/CANDIDATES.md）身份判据 ────────────────────
# 与 learnings 记录同族不同域：候选卡是人/童灵终审前的素材，`### [CAND-YYYYMMDD-NN]`。
# 2026-12-20 实证同一判据在 growth_signal_collector.py（4 处）与 growth_decision_gate.py
# （3 处）各写一遍，含 `^### \[` 锚定与不锚定两种形态——正是 learnings 侧刚根治的多副本病，
# 故一并收进本模块（⛔再内联第三份）。
CAND_ID_PTN = r"CAND-(\d{8})-([0-9]+|[A-Z][A-Z0-9]*)"
CAND_HEAD_RE = re.compile(r"^### \[" + CAND_ID_PTN + r"\]\s*(.+)$", re.M)
CAND_SPLIT_RE = re.compile(r"(?=^### \[CAND-)", re.M)
CAND_MARK_RE = re.compile(r"^### \[CAND-", re.M)          # 计数/存在性（行首锚定）
CAND_INLINE_ID_RE = re.compile(r"### \[(" + CAND_ID_PTN + r")\]")  # 正文内引用形（组1=完整 ID）


def iter_candidates(text):
    """返回 [{id, date, seq, title, line, body}]；body=标题行到下一候选卡标题前。"""
    heads = list(CAND_HEAD_RE.finditer(text))
    out = []
    for i, m in enumerate(heads):
        start = m.start()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        block = text[start:end]
        out.append({
            "id": "CAND-%s-%s" % (m.group(1), m.group(2)),
            "date": m.group(1),
            "seq": m.group(2),
            "title": m.group(3).strip(),
            "line": text.count("\n", 0, start) + 1,
            "heading": block.split("\n", 1)[0].strip(),
            "body": block,
        })
    return out


def id_date(rid):
    """记录 ID 里的日期（YYYY-MM-DD）；非日期形 ID 返回空串。"""
    m = DATE_ID_RE.match(rid or "")
    return "%s-%s-%s" % m.groups() if m else ""


def iter_records(text):
    """返回 [{id, id_date, level, dialect, line, heading, body}]；body=标题行到下一条记录标题前。"""
    heads = list(RECORD_HEAD_RE.finditer(text))
    out = []
    for i, m in enumerate(heads):
        start = m.start()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        block = text[start:end]
        heading = block.split("\n", 1)[0].strip()
        rid = (m.group(2) or m.group(3) or "").strip()
        out.append({
            "id": rid,
            "id_date": id_date(rid),
            "level": len(m.group(1)),
            "dialect": "bracket" if m.group(2) else "bare",
            "line": text.count("\n", 0, start) + 1,
            "heading": heading,
            "body": block,
        })
    return out


def block_texts(text):
    """消费者直接替换原 `re.split(r"(?=^##+\\s+\\[)", ...)` 的产物：条目体列表。"""
    return [r["body"] for r in iter_records(text)]


def id_of(block):
    """从条目体取记录 ID（供调用方复用，⛔再写一份正则）。"""
    first = block.split("\n", 1)[0]
    m = RECORD_HEAD_RE.match(first)
    return (m.group(2) or m.group(3) or "").strip() if m else ""


def blindspot(text):
    """差集显形：文件里有哪些"看起来像标题却没进断言域"的行。

    返回 dict：headings_total / records / by_dialect / excluded_samples（前若干条 `##+` 非记录标题）。
    任何消费者口径分叉都会先在这里体现为 records 数对不上，而不是靠人想起来去查。
    """
    all_heads = [l.strip() for l in text.splitlines() if re.match(r"^#{2,4}\s+\S", l)]
    recs = iter_records(text)
    rec_set = {r["heading"] for r in recs}
    by_dialect = {}
    for r in recs:
        by_dialect[r["dialect"]] = by_dialect.get(r["dialect"], 0) + 1
    return {
        "headings_total": len(all_heads),
        "records": len(recs),
        "by_dialect": by_dialect,
        "excluded_samples": [h for h in all_heads if h not in rec_set][:12],
    }


# ── 差集显形 CLI ──────────────────────────────────────────────────────
TARGET_PATTERNS = ["*_errors.md", "LEARNINGS.md", "ERRORS.md", "FEATURE_REQUESTS.md"]


def _files_from(args):
    files = []
    for a in args:
        if os.path.isdir(a):
            for name in sorted(os.listdir(a)):
                if any(re.fullmatch(p.replace("*", ".*"), name) for p in TARGET_PATTERNS):
                    files.append(os.path.join(a, name))
        elif os.path.isfile(a):
            files.append(a)
    return files


def _report(paths):
    agg = {"files": 0, "headings_total": 0, "records": 0, "bracket": 0, "bare": 0}
    rows = []
    for p in paths:
        with io.open(p, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        b = blindspot(text)
        rows.append({"file": p, **b})
        agg["files"] += 1
        agg["headings_total"] += b["headings_total"]
        agg["records"] += b["records"]
        agg["bracket"] += b["by_dialect"].get("bracket", 0)
        agg["bare"] += b["by_dialect"].get("bare", 0)
    return agg, rows


# ── 自测（含必红负例）────────────────────────────────────────────────
_FIX_BRACKET = "## [内部记录] 括号形\n\n**Logged**: 2026-01-01\n"
_FIX_BARE = "## 内部记录 | 裸形\n\n**Logged**: 2026-01-01\n"
_FIX_PIPE_ONLY = "## 说明：这一行不是记录\n\n正文\n"
_FIX_TOOL_ID = "### [QCN-T-001] 工具专属方言\n\n**Logged**: 2026-01-01\n"


def _self_test():
    ok = True

    def chk(label, cond):
        nonlocal ok
        if not cond:
            ok = False
        print("  %s %s" % ("✅" if cond else "❌", label))

    print("===== record_identity.py（v%s）--self-test =====" % __version__)
    both = _FIX_BRACKET + _FIX_BARE + _FIX_PIPE_ONLY + _FIX_TOOL_ID
    recs = iter_records(both)
    chk("正例·双方言全部进域 = 3", len(recs) == 3)
    chk("正例·裸形 ID 解析正确", recs[1]["id"] == "内部记录")
    chk("正例·工具专属短 ID 进域", recs[2]["id"] == "QCN-T-001")
    chk("正例·ID 日期语义", recs[0]["id_date"] == "2026-01-01" and recs[2]["id_date"] == "")
    chk("正例·行号定位可回源", recs[2]["line"] == both[:both.index("### [QCN")].count("\n") + 1)
    chk("正例·非记录标题不入域", all(r["id"] != "说明：这一行不是记录" for r in recs))
    b = blindspot(both)
    chk("差集显形·counts 自洽(标题4=记录3+排除1)", b["headings_total"] == 4 and b["records"] == 3)
    # 负例（必红）：只认括号形的旧尺子会把裸形漏掉——用它当"分叉探针"
    old = [x for x in re.split(r"(?=^##+\s+\[)", both, flags=re.M) if re.match(r"^##+\s+\[", x)]
    chk("负例·旧括号尺子对同一文本少算 1 条(证明分叉可测)", len(old) == 2)
    # 方言祖父化：老裸形显形不阻断，新裸形必进断言（按 ID 日期，⛔按 Logged）
    old_bare = {"dialect": "bare", "id_date": "2026-01-01"}
    new_bare = {"dialect": "bare", "id_date": "2099-01-01"}
    chk("负例·裸形新条目必进断言域", is_assertable(new_bare) is True)
    chk("边界·裸形存量退出硬断言(防红风暴)", is_assertable(old_bare) is False)
    chk("变异·SSOT 串非空且含裸形分支", BARE_ID in SSOT_PATTERN)
    # ── 候选卡域（v1.1.0）──
    cand = ("# 候选池\n\n前言不是卡\n\n### [CAND-20261220-001] 卡甲\n\n**状态**：⏳\n\n"
            "### [CAND-20261220-002] 卡乙\n\n**状态**：✅\n\n### 说明段（不是卡）\n")
    cs = iter_candidates(cand)
    chk("正例·候选卡切分=2 且前言不入库", len(cs) == 2 and cs[0]["id"] == "CAND-20261220-001")
    chk("正例·候选卡 body 含所属子段", "状态" in cs[0]["body"] and "说明段" in cs[1]["body"])
    chk("正例·split 与 iter 同数（re.M 活性）",
        len([b for b in CAND_SPLIT_RE.split(cand) if CAND_HEAD_RE.match(b)]) == len(cs))
    chk("负例·非 CAND 标题不进候选域", all("说明段" not in c["heading"] for c in cs))
    chk("变异·CAND_MARK 计数与 iter 同集合基准", len(CAND_MARK_RE.findall(cand)) == len(cs))
    # ── 正文引用形（v1.2.0 归一）──
    prose = "承接 QCN-20261011-018 与 R-20261012-01 两案，另见 JOB-003-20260919-006。"
    got = ID_MENTION_RE.findall(prose)
    chk("正例·引用形抓出 R-/QCN- 两族", sorted(got) == ["QCN-20261011-018", "R-20261012-01"], )
    chk("边界·多段前缀 JOB-003-* 不进引用形（记录形却进·形状差已挂账）",
        "JOB-003-20260919-006" not in got and bool(DATE_ID_RE.match("JOB-003-20260919-006")))
    chk("变异·引用形未被用作记录切分判据", ID_MENTION_RE.pattern not in SPLIT_RE.pattern)

    print("✅✅ --self-test 全过" if ok else "❌ --self-test 有项不过")
    return 0 if ok else 1


def main():
    argv = sys.argv[1:]
    if not argv or "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    if "--self-test" in argv:
        return _self_test()
    as_json = "--json" in argv
    as_count = "--count" in argv
    paths = _files_from([a for a in argv if not a.startswith("-")])
    if as_count:
        n = 0
        for p in paths:
            with io.open(p, "r", encoding="utf-8", errors="replace") as f:
                n += len(iter_records(f.read()))
        print(n)
        return 0
    if not paths:
        print("❌ 没有匹配到目标文件（目录模式只认 %s）" % "/".join(TARGET_PATTERNS))
        return 1
    agg, rows = _report(paths)
    if as_json:
        print(json.dumps({"aggregate": agg, "files": rows}, ensure_ascii=False))
        return 0
    print("📏 记录身份差集（SSOT v%s）" % __version__)
    for r in rows:
        print("  %s｜标题 %d·进域 %d（括号 %d／裸形 %d）·未进域样例 %d"
              % (os.path.basename(r["file"]), r["headings_total"], r["records"],
                 r["by_dialect"].get("bracket", 0), r["by_dialect"].get("bare", 0),
                 len(r["excluded_samples"])))
    print("─" * 58)
    print("合计：文件 %d·标题 %d·进域 %d（括号 %d／裸形 %d）"
          % (agg["files"], agg["headings_total"], agg["records"], agg["bracket"], agg["bare"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
