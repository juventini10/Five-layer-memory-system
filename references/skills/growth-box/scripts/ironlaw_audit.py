#!/usr/bin/env python3
# version: v1.1
"""ironlaw_audit.py — 铁律到期审计只读清单（成长箱月度蒸馏并行轨）

判据源 = [记忆共享中心]/记忆规则/用户基本规则-铁律版.md（SSOT），只读，不改规则文件。
用法：
  python3 ironlaw_audit.py --due [--days 30] [--scan-logs]
  python3 ironlaw_audit.py --all [--scan-logs]
  python3 ironlaw_audit.py --check          # 有任何已过期 -> exit 1
  python3 ironlaw_audit.py --selftest
退出码：0=查询成功/无过期；1=--check 有已过期；2=判据源缺失或格式异常。

v1.1（2026-12-14·Qoder Desktop）：自测断言由「当日读数快照」改为「判据性质＋确定性夹具」——
  原 L3 用 `date(2026, 11, 30)` 当锚（写死开发日）再断言「铁律-003/020/021/022 ∈ due」，
  而 12 月那四条陆续续期 ⇒ 12-14 实跑 rc=1。时钟每走一天，自测就离真值更远一步，
  这不是回归而是自测自身腐烂（PAT-092 亚型：把一次活体读数当恒真判据写进断言）。
  根治：窗口判据抽成纯函数 in_window() 供夹具与变异钉下钻；活体只断言结构不变量
  （parser≡源·ttl/due 一致·窗口单调·占位识别），确定性判据一律走固定 anchor 夹具。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
__version__ = "v1.1"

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


def in_window(due, anchor, days):
    """到期日是否落在 anchor→anchor+days 窗口内（已过期算在窗内）。v1.1 抽出的纯判据位。

    无戳（due=None）恒在窗内——它是「补 TTL 戳」动作的对象，⛔被天数窗口裁掉；
    窗口只裁「还有多少天」这一维，两语义不混（一字段一语义律）。"""
    if due is None:
        return True
    return (due - anchor).days <= days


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
        if not in_window(law["due"], today, days):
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
        total = 7
        _src = Path(__file__).read_text(encoding="utf-8")

        def chk(name, cond):
            nonlocal ok
            if cond:
                ok += 1
                print("  ✅ %s" % name)
            else:
                print("  ❌ %s" % name)

        today = date.today()
        no_ttl = [x["id"] for x in laws if x["due"] is None]
        # L1 结构不变量：解析条数有下限（新增铁律不该红·解析崩了才该红）
        chk("L1 活体解析 %d 条（≥44 下限·⛔写死条数）" % len(laws), len(laws) >= 44)
        # L2 不变量：ttl 计数与 due 互证（解析器自相矛盾才咬人）
        chk("L2 ttl/due 一致（无戳=%d 条·铁律-009 系占位）" % len(no_ttl),
            all((x["ttl"] == 0) == (x["due"] is None) for x in laws)
            and any(x["placeholder"] for x in laws if x["id"] == "铁律-009"))
        # L3 窗口单调性（活体）：days 越大集合不减——方向性判据，⛔不断言具体成员
        w0 = {x["id"] for x in laws if not x["placeholder"] and in_window(x["due"], today, 0)}
        w30 = {x["id"] for x in laws if not x["placeholder"] and in_window(x["due"], today, 30)}
        wall = {x["id"] for x in laws if not x["placeholder"]}
        chk("L3 窗口单调（过期⊆30天⊆全集·现 %d⊆%d⊆%d）" % (len(w0), len(w30), len(wall)),
            w0 <= w30 <= wall)
        # L4 确定性夹具：固定锚，窗口成员用精确集合判（自测的判据不随日历漂移）
        ax = date(2026, 1, 15)
        fx = {"A": date(2025, 12, 1), "B": date(2026, 1, 30),
              "C": date(2026, 2, 14), "D": date(2026, 6, 1), "E": None}
        got30 = {k for k, d in fx.items() if in_window(d, ax, 30)}
        got0 = {k for k, d in fx.items() if in_window(d, ax, 0)}
        #   C=锚+30 为边界日（<= 收 / < 拒）·D=锚+137 远端应被裁·E 无戳不被天数裁
        chk("L4 夹具精确集合（30天窗={A,B,C,E}·0天窗={A,E}）",
            got30 == {"A", "B", "C", "E"} and got0 == {"A", "E"})
        # L5 判别力：窗口确能区分远近（⛔恒真判据·集合不随日历漂移故可精确断言）
        chk("L5 判别力（D 远端被 30 天窗排除·E 无戳不被裁）",
            "D" not in got30 and "E" in got30)
        # L6 变异钉：把 <= 改 < 后边界日 C 必须翻出窗外（证明 L4 有牙而非恒绿）
        orig = globals()["in_window"]
        globals()["in_window"] = lambda d, an, n: True if d is None else (d - an).days < n
        mut30 = {k for k, d in fx.items() if in_window(d, ax, 30)}
        globals()["in_window"] = orig
        chk("L6 变异<=→< 后边界日 C 翻出窗外（实物=%s 变异=%s）" % (sorted(got30), sorted(mut30)),
            mut30 == got30 - {"C"})
        # L7 判据唯一住所＋历史坏串归零（防本类腐烂回潮）
        #   针须避开说明性散文：v1.0 原串在头注里是被解释的对象，字面针会自撞计数虚高
        _needle1 = "(due - " + "anchor).days <= "
        _bad1 = 'x["due"] - ' + "date("   # v1.0 活体快照断言形态：due 直减硬编码日期
        chk("L7 窗口比较式源内唯一（%d）且硬编码锚形态零命中（%d）"
            % (_src.count(_needle1), _src.count(_bad1)),
            _src.count(_needle1) == 1 and _src.count(_bad1) == 0)
        print("ironlaw_audit --selftest 断言命中数：%d/%d" % (ok, total))
        if ok == total:
            print("SELFTEST:OK %d/%d" % (ok, total))
            return 0
        sys.stderr.write("SELFTEST:FAIL %d/%d\n" % (ok, total))
        return 1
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
