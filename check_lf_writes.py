#!/usr/bin/env python3
# version: v1.0.0
"""门禁：包内 Python 文本写盘必须显式锁 LF（Windows 严格 LF 回归·静态腿）。

病根（v2.2.41 反馈 #1/#6）：Path.write_text(encoding="utf-8") 不传 newline，
Windows 自动把 \n 翻成 \r\n，与严格 LF 门禁打架，作者机/macOS 全绿而装机端恒红。
判据=观察窗覆盖**代码生成面**：所有 write_text 调用必须显式 newline="\\n"
（或用 # lf-write-exempt 注释声明理由，如故意写 CRLF 的 fixtures）。
"""
from __future__ import annotations
import argparse
import ast
import os
import sys

# Win console UTF-8 guard (Windows 默认 cp1252/GBK 码页打中文会 UnicodeEncodeError·v1.1)
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

VERSION = "v1.1.0"
EXEMPT = "lf-write-exempt"


def scan(path: str):
    """返回 (violations, scanned_calls)。"""
    src = open(path, encoding="utf-8", errors="replace").read()
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [("SYNTAX", "%s:%d %s" % (path, e.lineno, e.msg))], 0
    lines = src.splitlines()
    bad, n = [], 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        is_write_text = (isinstance(f, ast.Attribute) and f.attr == "write_text")
        if not is_write_text:
            continue
        n += 1
        kws = {k.arg for k in node.keywords}
        if "newline" in kws:
            continue
        # 行内/上一行豁免声明（故意 CRLF 的夹具等）
        ctx = "\n".join(lines[max(0, node.lineno - 2):node.lineno + 1])
        if EXEMPT in ctx:
            continue
        bad.append(("NO_NEWLINE", "%s:%d write_text 缺 newline=\"\\n\"" % (path, node.lineno)))
    return bad, n


def walk_py(root: str):
    """只扫生产写盘面：测试夹具文件（test_* / smoke_test / spec_gate）写临时文件，
    其 CRLF 不进严格 LF 记忆资产，扫描它们＝459 处噪声淹没真信号（观察窗失焦）。"""
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in (".git", "__pycache__", ".venv", ".venv-st")]
        for fn in fns:
            if fn.endswith(".py") and not (
                    fn.startswith("test_") or fn in ("smoke_test.py", "spec_gate.py")):
                out.append(os.path.join(dp, fn))
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="LF 写盘门禁（静态腿）")
    ap.add_argument("root", help="待扫根目录")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    bad, calls = [], 0
    for p in walk_py(a.root):
        b, n = scan(p)
        bad.extend(b)
        calls += n
    rep = {"version": VERSION, "root": a.root, "write_text_calls": calls,
           "violations": bad, "verdict": "PASS" if not bad else "FAIL"}
    if a.json:
        print(__import__("json").dumps(rep, ensure_ascii=False, indent=2))
    else:
        print("LF 写盘门禁 · %s · write_text 调用 %d 处" % (VERSION, calls))
        for kind, msg in bad:
            print("  [FAIL] %s: %s" % (kind, msg))
        print("  → %s（%d 处违规）" % (rep["verdict"], len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
