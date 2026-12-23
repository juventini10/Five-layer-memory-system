#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
year_reading_manifest.py — yearring「年度必读全量清单」生成器 v1.0.0

职责：
  1. 扫描记忆共享中心，列出当年「年度总结」Phase 2 必须逐件读完的全部原始档案。
  2. 清单覆盖：核心层 CORE、潜意识层 SHADOW、数字分身人格向量、最伟大的我/ 全量、
     未知未知 台账、铁律版、LEARNINGS。
  3. 输出 annual_<year>_reading_manifest.json，供 slots.reading_manifest 填 total/read 对账，
     由 compile_report.py 的 G1-reading_manifest 门禁强制 read ≥ total 且 not_read 为空。

用法：
  python3 scripts/year_reading_manifest.py --year 2026 --memory-root "[记忆共享中心]"
  python3 scripts/year_reading_manifest.py --year 2026 --memory-root ... --output-dir <out_dir>
"""
try:
    import sys as _sys
    _sys.stdout.reconfigure(encoding="utf-8")
    _sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 记忆中心定位复用 extract_annual 的同一把尺（⛔另写一份回落＝两套判据必漂移）
from extract_annual import DEFAULT_MEMORY_ROOT, _find_memory_root, resolve_path

TZ_LOCAL = timezone(timedelta(hours=8))

FIXED_FILES = [
    ("核心层/CORE.md", "核心层"),
    ("潜意识层/SHADOW.md", "潜意识层"),
    ("数字分身/童灵·人格向量.json", "数字分身"),
    ("记忆规则/用户基本规则-铁律版.md", "规则"),
    ("成长箱/learnings/LEARNINGS.md", "成长箱"),
    ("未知未知/显形台账.md", "未知未知台账"),
    ("未知未知/断言台账.md", "未知未知台账"),
]


def collect(memory_root: Path) -> list:
    items = []
    seen = set()

    def add(p: Path, cat: str):
        try:
            rp = p.resolve()
        except Exception:
            return
        if rp in seen or not p.is_file():
            return
        seen.add(rp)
        try:
            rel = str(p.relative_to(memory_root))
        except Exception:
            rel = str(p)
        try:
            size = p.stat().st_size
        except OSError:
            size = 0
        items.append({"path": rel, "category": cat, "size": size})

    for rel, cat in FIXED_FILES:
        add(memory_root / rel, cat)

    wgo = memory_root / "最伟大的我"
    if wgo.is_dir():
        for p in sorted(wgo.rglob("*.md")):
            if p.name.startswith("_") or ".bak" in p.name or p.name.upper() == "README.MD":
                continue
            parts = p.relative_to(wgo).parts
            top = parts[0] if len(parts) > 1 else "根"
            add(p, f"最伟大的我/{top}")

    return items


def main():
    ap = argparse.ArgumentParser(description="yearring 年度必读全量清单生成器")
    ap.add_argument("--year", type=int, default=datetime.now(TZ_LOCAL).year, help="目标年份，如 2026")
    ap.add_argument("--memory-root", default=DEFAULT_MEMORY_ROOT, help="记忆共享中心根目录（省略时按结构指纹自动探测）")
    ap.add_argument("--output-dir", default="", help="输出目录（默认 <memory-root>/可视化呈现/yearring_<year>）")
    args = ap.parse_args()

    memory_root = resolve_path(args.memory_root, _find_memory_root(Path.home()))
    if not memory_root.is_dir():
        print(f"ERROR: memory-root 不存在：{memory_root}", file=sys.stderr)
        sys.exit(2)
    out_dir = Path(args.output_dir).expanduser() if args.output_dir else (memory_root / "可视化呈现" / f"yearring_{args.year}")
    out_dir.mkdir(parents=True, exist_ok=True)

    items = collect(memory_root)
    by_cat = {}
    for it in items:
        by_cat[it["category"]] = by_cat.get(it["category"], 0) + 1

    payload = {
        "year": args.year,
        "generated_at": datetime.now(TZ_LOCAL).strftime("%Y-%m-%d %H:%M:%S %z"),
        "generator": "yearring/year_reading_manifest.py v1.0.0",
        "total": len(items),
        "by_category": by_cat,
        "files": items,
    }
    out_path = out_dir / f"annual_{args.year}_reading_manifest.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE_MANIFEST: {out_path} ({len(items)} files)")
    for cat, n in sorted(by_cat.items()):
        print(f"  {cat}: {n}")


if __name__ == "__main__":
    main()
