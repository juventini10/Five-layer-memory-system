#!/usr/bin/env python3
# version: v1.0
"""ironlaw_audit.py — 铁律到期审计只读清单（成长箱月度蒸馏并行轨）

判据源 = [记忆共享中心]/记忆规则/用户基本规则-铁律版.md（SSOT），只读，不改规则文件。
用法：
  python3 ironlaw_audit.py --due [--days 30] [--scan-logs]
  python3 ironlaw_audit.py --all [--scan-logs]
  python3 ironlaw_audit.py --check          # 有任何已过期 -> exit 1
  python3 ironlaw_audit.py --selftest
退出码：0=查询成功/无过期；1=--check 有已过期；2=判据源缺失或格式异常。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
__version__ = "v1.0"

import argparse
import os
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

HOME = Path.home()
MC = Path(os.environ.get("MEMORY_CENTER") or (HOME / "[记忆共享中心]"))
TIELU = MC / "记忆规则" / "用户基本规则-铁律版.md"
LOG_DIRS = [
    MC / "成长箱" / "learnings",
    MC / "工作日志" / "系统日志",
]
HEAD_RE = re.compile(r"^### (铁律-\d+)：(.+)$")
TTL_RE = re.compile(r"过期[:：]\s*(\d{4}-\d{2}-\d{2})")
EXEC_RE = re.compile(r"执行位[=：]|`[^`]+\.(?:py|sh)`|承接器[=：]|消费者[=：]")


def parse_laws(path=TIELU):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    heads = [(i, m.group(1), m.group(2).strip()) for i, line in enumerate(lines)
             if (m := HEAD_RE.match(line))]
    laws = []
    for idx, (pos, lid, title) in enumerate(heads):
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(lines)
        body = "\n".join(lines[pos:end])
        dates = [datetime.strptime(d, "%Y-%m-%d").date() for d in TTL_RE.findall(body)]
        laws.append({
            "id": lid,
            "title": re.sub(r"（.*$", "", title).strip(),
            # 2026-12-01 修：空号/已合并占位条不参与到期判定。
            # 实证：铁律-009 标题即「（已合并入008·v8.8）」，全条无 TTL ⇒ 旧版报「无戳·补 TTL 戳」=
            # 要求给一个不存在的铁律补寿命，属仪器把"合法退役"读成"缺件"（N3 假阳性）。
            "placeholder": bool(re.search(r"已合并|占位|已退役|已废止", title + body[:120])),
            "due": min(dates) if dates else None,
            "ttl": len(dates),
            "exec": bool(EXEC_RE.search(body)),
        })
    return laws


def scan_hits(days=90):
    cutoff = time.time() - days * 86400
    counts = {}
    for root in LOG_DIRS:
        if not root.is_dir():
            continue
        for p in root.rglob("*.md"):
            try:
                if p.stat().st_mtime < cutoff:
                    continue
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for lid in re.findall(r"铁律-\d{3}", text):
                counts[lid] = counts.get(lid, 0) + 1
    return counts


def table(laws, today, days, hits):
    rows = []
    for law in laws:
        if law.get("placeholder"):
            continue
        if law["due"] is None:
            left = None
            tag = "无戳"
        else:
            left = (law["due"] - today).days
            tag = "%s" % law["due"]
        if left is not None and left > days:
            continue
        exec_s = "有" if law["exec"] else "无（行为面）"
        h = hits.get(law["id"], 0)
        if left is not None and left < 0:
            advice = "到期复审"
        elif law["due"] is None:
            advice = "补 TTL 戳"
        elif not law["exec"] and h == 0:
            advice = "保留·标无执行位"
        elif not law["exec"] and h > 0:
            advice = "投递面复核"
        elif law["exec"] and h > 0:
            advice = "有执行位·有命中·抽检"
        else:
            advice = "保留"
        rows.append((law["id"], law["title"], tag, left, exec_s, h, advice))
    return rows


def print_table(rows):
    print("| 编号 | 名称 | 到期 | 剩余天数 | 执行位 | 近90天日志命中 | 建议 |")
    print("|:---|:---|:---|:---:|:---|:---:|:---|")
    for lid, title, tag, left, exec_s, h, advice in rows:
        print("| %s | %s | %s | %s | %s | %d | %s |" % (
            lid, title, tag, "" if left is None else left, exec_s, h, advice))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--due", action="store_true", help="列出到期/临期条目")
    ap.add_argument("--all", action="store_true", help="列出全部条目")
    ap.add_argument("--check", action="store_true", help="有已过期则 exit 1")
    ap.add_argument("--days", type=int, default=30, help="临期窗口天数，默认 30")
    ap.add_argument("--scan-logs", action="store_true", help="统计近90天日志命中（较慢）")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if not TIELU.is_file():
        sys.stderr.write("AUDIT:FAIL 判据源缺失 %s\n" % TIELU)
        return 2
    laws = parse_laws()
    if len(laws) < 44:
        sys.stderr.write("AUDIT:FAIL 解析到 %d 条（预期 ≥44）\n" % len(laws))
        return 2
    if a.selftest:
        ok = 0
        no_ttl = [x["id"] for x in laws if x["due"] is None]
        assert len(laws) == 45, len(laws); ok += 1
        assert no_ttl == ["铁律-009"], no_ttl; ok += 1
        due = {x["id"] for x in laws if x["due"] and (x["due"] - date(2026, 11, 30)).days <= 30}
        assert {"铁律-003", "铁律-020", "铁律-021", "铁律-022"} <= due, due; ok += 1
        assert any(x["exec"] for x in laws if x["id"] == "铁律-021"); ok += 1
        print("SELFTEST:OK %d/4" % ok)
        return 0
    today = date.today()
    if a.check:
        ov = [x for x in laws if x["due"] and x["due"] < today]
        if ov:
            print("AUDIT:OVERDUE %d 条：%s" % (len(ov), "、".join(x["id"] for x in ov)))
            return 1
        print("AUDIT:OK 无已过期铁律")
        return 0
    hits = scan_hits() if a.scan_logs else {}
    rows = table(laws, today, a.days if a.due else 9999, hits)
    print_table(rows)
    print("\n口径：空号/已合并占位条（标题或首120字含“已合并/占位/已退役/已废止”）不参与到期判定；到期=该条全部 TTL 戳中最早日期；执行位=条文是否点名脚本/守卫/钩子（启发式）；"
          "近90天日志命中=learnings+系统日志中出现该编号的次数（引用≠违反，需下钻判读）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
