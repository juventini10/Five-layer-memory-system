#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""review_ingest.py v1.0 — 抽查回写端（根治「验收抽查断链」「飞轮断链」的落账腿）

病根（2026-12-02）：抽查链只有「生成端」（build_spotpack 出包）和「检出端」
（doenglingz_drift_check_remind 判定②③告警），缺「回写端」——你复核完抽检包后
没有任何工具把结论写回台账 ⇒ 判定②③永远见不到新的「你」行 ⇒ 告警永不清，
链越拉越长（实测 10-17 后 46 天、飞轮 37 天）。本条补的正是断掉的那一段。

用法（你复核完抽检包后一条命令）：
  python3 review_ingest.py --pack steps/抽检包-YYYYMMDD.md --merge-all-ok --cards-all-ok --dry-run
  python3 review_ingest.py --pack ... --merge-all-ok --cards-all-ok          # 真正落账
  python3 review_ingest.py --pack ... --merge-wrong V-20261116-001 --merge-reason "次卡有独有内容"
  python3 review_ingest.py --pack ... --card-wrong S1038 --card-reason "判据不成立"

回写口径（append-only 优先，与两本台账的自身纪律一致）：
  · 合并台账：M-/V- 样本各追加一行「抽查确认」行（确认人/记录人=你）；
    ⛔不改旧行（台账头明令 append-only）。
  · 初审台账：把样本行的「你复核」末格改为「你已复核·认可（日期·抽检包）」——
    该台账自身回写规则即此姿势（先例行 2026-10-26 实样）。
  · 推翻：追加合并台账 V- 行 + step3-overturned.md 一行（回滚动作人工执行，本工具不自动回滚）。
写前备份：两本台账写前各留 .bak-review-<ts>（铁律-005 原始先备份）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
DT = HOME / "[记忆共享中心]" / "数字分身"
STEPS = DT / "steps"
MERGE_LEDGER = HOME / "[记忆共享中心]" / "AI学习库" / "合并台账.md"
REVIEW_LOG = STEPS / "step3-first-review-log.md"
OVERTURNED = STEPS / "step3-overturned.md"

MERGE_ROW_RE = re.compile(
    r"^\|\s*\d+\s*\|\s*((?:M|V)-\d{8}-\d{3})\s*\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([^|]+)\|\s*([^|]*)\|")
CARD_IDX_RE = re.compile(
    r"^-\s*(\d+)\.\s*(\S+)\s*←\s*`step3-first-review-log\.md:L(\d+)`")
TOP_RE = re.compile(r"^## ")


def latest_pack() -> Path | None:
    packs = sorted(STEPS.glob("抽检包-*.md"))
    return packs[-1] if packs else None


def parse_pack(path: Path):
    txt = path.read_text(encoding="utf-8")
    merges = []
    for line in txt.splitlines():
        m = MERGE_ROW_RE.match(line)
        if m:
            merges.append({"id": m.group(1), "date": m.group(2),
                           "primary": m.group(3).strip(), "secondary": m.group(4).strip()})
    cards = []
    for line in txt.splitlines():
        m = CARD_IDX_RE.match(line)
        if m:
            cards.append({"card": m.group(2), "line": int(m.group(3)), "idx": int(m.group(1))})
    return merges, cards


def next_ids(ledger_text: str, prefix: str, day: str, count: int):
    d8 = day.replace("-", "")
    used = [int(m.group(1)) for m in
            re.finditer(re.escape(prefix) + "-" + d8 + r"-(\d{3})", ledger_text)]
    start = max(used + [900]) + 1
    return ["%s-%s-%03d" % (prefix, d8, n) for n in range(start, start + count)]


def insert_after_last(text: str, row_prefix: str, rows: list[str]) -> str:
    lines = text.splitlines(keepends=True)
    last = None
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("| " + row_prefix):
            last = i
    if last is None:
        raise SystemExit("找不到 %s 段表格行，中止（⛔不猜位置）" % row_prefix)
    lines[last + 1:last + 1] = [r + "\n" for r in rows]
    return "".join(lines)


def atomic_write(path: Path, text: str):
    tmp = path.with_suffix(path.suffix + ".tmp-review")
    tmp.write_text(text, encoding="utf-8")
    shutil.copymode(path, tmp)
    os.replace(tmp, path)


def backup(path: Path):
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, path.with_name(path.name + ".bak-review-" + ts))


def overturn_rows(text: str, day: str, cards, merges, card_reason, merge_reason):
    nums = [int(m.group(1)) for m in re.finditer(r"^\|\s*(\d+)\s*\|", text, re.M)]
    n = max(nums + [0]) + 1
    rows = []
    for c in cards:
        rows.append("| %d | %s | %s | 童灵原判见初审台账 L%s | 你推翻：%s | — | 待蒸馏消化 |"
                    % (n, day, c["card"], c["line"], card_reason))
        n += 1
    for m in merges:
        rows.append("| %d | %s | %s | 童灵合并判定 | 你推翻：%s | — | 待蒸馏消化+回滚评估 |"
                    % (n, day, m["id"], merge_reason))
        n += 1
    return rows


def main():
    ap = argparse.ArgumentParser(description="抽查回写端：把你对抽检包的复核结论写回台账（append-only 优先）")
    ap.add_argument("--pack", default=None, help="抽检包路径（默认取 steps/ 最新一份）")
    ap.add_argument("--merge-all-ok", action="store_true", help="合并操作抽查：全部认可")
    ap.add_argument("--merge-wrong", action="append", default=[], metavar="ID",
                    help="合并操作抽查：指定 ID 判错（可多次）")
    ap.add_argument("--merge-reason", default="", help="合并判错理由（一句）")
    ap.add_argument("--cards-all-ok", action="store_true", help="初审卡片抽查：全部认可")
    ap.add_argument("--card-wrong", action="append", default=[], metavar="CARD",
                    help="初审卡片抽查：指定卡号推翻（可多次）")
    ap.add_argument("--card-reason", default="", help="卡片推翻理由（一句）")
    ap.add_argument("--dry-run", action="store_true", help="只打印将要做的事，不写盘")
    args = ap.parse_args()

    if not (args.merge_all_ok or args.merge_wrong or args.cards_all_ok or args.card_wrong):
        raise SystemExit("至少给一个复核结论：--merge-all-ok / --merge-wrong / --cards-all-ok / --card-wrong")

    pack = Path(args.pack).expanduser() if args.pack else latest_pack()
    if not pack or not pack.exists():
        raise SystemExit("抽检包不可达（默认取 数字分身/steps/ 下最新 抽检包-*.md）")
    merges, cards = parse_pack(pack)
    day = datetime.now().strftime("%Y-%m-%d")
    pack_name = pack.name

    # ── 合并台账：校验 ID ∈ 样本 ──
    sample_ids = {m["id"] for m in merges}
    for wid in args.merge_wrong:
        if wid not in sample_ids:
            raise SystemExit("--merge-wrong %s 不在本包合并样本（%s）" % (wid, ", ".join(sorted(sample_ids)) or "空"))
    if (args.merge_all_ok or args.merge_wrong) and not merges:
        raise SystemExit("本包无合并操作抽查样本，--merge-* 不适用")

    ok_merges = []
    if args.merge_all_ok:
        ok_merges = [m for m in merges if m["id"] not in set(args.merge_wrong)]
    bad_merges = [m for m in merges if m["id"] in set(args.merge_wrong)]

    # ── 初审卡片：校验卡号 ∈ 样本 ──
    sample_cards = {c["card"] for c in cards}
    for wc in args.card_wrong:
        if wc not in sample_cards:
            raise SystemExit("--card-wrong %s 不在本包卡片样本（%s）" % (wc, ", ".join(sorted(sample_cards)) or "空"))
    ok_cards = []
    if args.cards_all_ok:
        ok_cards = [c for c in cards if c["card"] not in set(args.card_wrong)]
    bad_cards = [c for c in cards if c["card"] in set(args.card_wrong)]

    plan = []
    ledger_text = MERGE_LEDGER.read_text(encoding="utf-8")
    m_rows = []
    v_rows = []
    if ok_merges:
        m_ok = [m for m in ok_merges if m["id"].startswith("M-")]
        v_ok = [m for m in ok_merges if m["id"].startswith("V-")]
        for m in m_ok:
            if "抽查确认（原 %s" % m["id"] in ledger_text:
                plan.append("跳过（已确认）：%s" % m["id"])
                continue
            ids = next_ids(ledger_text + "\n".join(m_rows), "M", day, 1)
            m_rows.append("| %s | %s | %s | %s | 抽查确认（原 %s） | 你 | — | — | 抽检包 %s·确认日 %s |"
                          % (ids[0], day, m["primary"], m["secondary"], m["id"], pack_name, day))
            plan.append("合并台账追加确认行：%s（原 %s）" % (ids[0], m["id"]))
        for m in v_ok:
            if "抽查确认（原 %s" % m["id"] in ledger_text:
                plan.append("跳过（已确认）：%s" % m["id"])
                continue
            ids = next_ids(ledger_text + "\n".join(v_rows), "V", day, 1)
            v_rows.append("| %s | %s | %s | %s | — | 抽查确认（原 %s） | 通过·抽检包 %s | 你 |"
                          % (ids[0], day, m["primary"], m["secondary"], m["id"], pack_name))
            plan.append("合并台账追加确认行：%s（原 %s）" % (ids[0], m["id"]))
    for m in bad_merges:
        plan.append("合并台账追加推翻行（原 %s）：%s" % (m["id"], args.merge_reason or "（缺理由·须补）"))

    review_text = REVIEW_LOG.read_text(encoding="utf-8")
    review_lines = review_text.splitlines(keepends=True)
    review_updates = []
    for c in ok_cards:
        i = c["line"] - 1
        if i < 0 or i >= len(review_lines) or c["card"] not in review_lines[i]:
            plan.append("跳过（溯源行号不符）：%s L%s" % (c["card"], c["line"]))
            continue
        ln = review_lines[i]
        cells = ln.rstrip("\n").split("|")
        if len(cells) < 3:
            plan.append("跳过（行结构异常）：%s" % c["card"])
            continue
        last = len(cells) - 2
        if "你已复核" in cells[last]:
            plan.append("跳过（已复核）：%s" % c["card"])
            continue
        cells[last] = " 你已复核·认可（%s·抽检包%s） " % (day, pack_name)
        review_lines[i] = "|".join(cells) + ("\n" if ln.endswith("\n") else "")
        review_updates.append(c["card"])
        plan.append("初审台账行更新：%s（L%s 末格→你已复核·认可）" % (c["card"], c["line"]))
    for c in bad_cards:
        plan.append("推翻登记：%s → step3-overturned.md（%s）" % (c["card"], args.card_reason or "（缺理由·须补）"))

    print("🧾 回写计划（包=%s）" % pack_name)
    for p in plan:
        print("  · " + p)
    if args.dry_run:
        print("（dry-run：未写盘）")
        return 0

    # ── 写盘 ──
    changed_files = []
    if m_rows or v_rows or bad_merges:
        backup(MERGE_LEDGER)
        text = ledger_text
        if m_rows:
            text = insert_after_last(text, "M-", m_rows)
        if v_rows:
            text = insert_after_last(text, "V-", v_rows)
        if bad_merges:
            v_bad = ["| %s | %s | %s | %s | — | 抽查推翻（原 %s） | %s | 你 |"
                     % (next_ids(text, "V", day, 1)[0], day, m["primary"], m["secondary"],
                        m["id"], (args.merge_reason or "未填理由").replace("|", "/"))
                     for m in bad_merges]
            text = insert_after_last(text, "V-", v_bad)
        atomic_write(MERGE_LEDGER, text)
        changed_files.append(str(MERGE_LEDGER))
    if review_updates:
        backup(REVIEW_LOG)
        atomic_write(REVIEW_LOG, "".join(review_lines))
        changed_files.append(str(REVIEW_LOG))
    if bad_cards or bad_merges:
        backup(OVERTURNED)
        otext = OVERTURNED.read_text(encoding="utf-8")
        rows = overturn_rows(otext, day, bad_cards, bad_merges, args.card_reason or "未填理由",
                             args.merge_reason or "未填理由")
        otext = otext.rstrip("\n") + "\n\n" + "\n".join(rows) + "\n"
        atomic_write(OVERTURNED, otext)
        changed_files.append(str(OVERTURNED))

    print("✅ 回写完成：%s" % "、".join(Path(p).name for p in changed_files))
    print("   下一步：python3 scripts/doenglingz_drift_check_remind.py 复跑提醒器，判定②③应清")
    return 0


if __name__ == "__main__":
    sys.exit(main())
