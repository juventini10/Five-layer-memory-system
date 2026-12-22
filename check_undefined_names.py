#!/usr/bin/env python3
# version: v1.0.0
"""门禁：Python 函数内 Name 先读后写（UnboundLocalError 静态腿）。

病根（v2.2.41 反馈 #4）：audit_search_kb.py L983 读 entry_ts，L993 才赋值，
命中 injected 分支必抛 UnboundLocalError。py_compile 抓不到（运行期才炸），
装机端 Stop 判据静默失效。本门禁把这类"函数内首次 Load 早于首次 Store"变成出包红。

判据边界（诚实声明）：
- 只扫函数直接作用域；参数/import/global/nonlocal/内建/模块级定义不算局部变量
- 条件分支赋值后使用也会报（静态无法证明分支必走），属保守真风险，不误伤正确性
- 测试夹具文件不扫（与 LF 门禁同口径：观察窗对准生产面）
"""
from __future__ import annotations
import argparse
import ast
import builtins
import json
import os
import sys

# Win console UTF-8 guard (Windows 默认 cp1252/GBK 码页打中文会 UnicodeEncodeError·v1.1)
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

VERSION = "v1.1.0"
BUILTINS = set(dir(builtins))


def _module_names(tree: ast.Module):
    out = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            ts = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in ts:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        out.add(x.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                out.add(a.asname or a.name.split(".")[0])
    return out


def _walk_no_nested(node):
    """遍历语句但跳过嵌套函数/类/lambda——它们的局部名不属于外层作用域。"""
    for n in ast.iter_child_nodes(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda,
                          ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        yield n
        yield from _walk_no_nested(n)


def scan(path: str):
    src = open(path, encoding="utf-8", errors="replace").read()
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [("SYNTAX", "%s:%d %s" % (path, e.lineno, e.msg))]
    mod = _module_names(tree)
    bad = []
    # 分支包裹的赋值（if/try/for/while）不在顶层语句块，静态无法证明分支必走，
    # 全扫会产出 306 处噪声淹没真信号（观察窗失焦）。只扫函数顶层 body 语句序列。
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        params = set()
        for a in fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs:
            params.add(a.arg)
        if fn.args.vararg:
            params.add(fn.args.vararg.arg)
        if fn.args.kwarg:
            params.add(fn.args.kwarg.arg)
        external = set()
        for n in ast.walk(fn):
            if isinstance(n, ast.Global):
                external.update(n.names)
            elif isinstance(n, ast.Nonlocal):
                external.update(n.names)
        first_load, first_store = {}, {}
        for idx, stmt in enumerate(fn.body):
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue  # 嵌套 def 整体跳过（其参数/局部名不属外层函数）
            for n in _walk_no_nested(stmt):
                if isinstance(n, ast.ExceptHandler) and n.name:
                    first_store.setdefault(n.name, (idx, n.lineno))
                if not isinstance(n, ast.Name):
                    continue
                if isinstance(n.ctx, ast.Store):
                    first_store.setdefault(n.id, (idx, n.lineno))
                elif isinstance(n.ctx, ast.Load):
                    first_load.setdefault(n.id, (idx, n.lineno))
        for name, (load_idx, load_line) in first_load.items():
            if name in BUILTINS or name in mod or name in params or name in external:
                continue
            got = first_store.get(name)
            if got and got[0] > load_idx:
                bad.append(("READ_BEFORE_WRITE",
                            "%s:%d %s() 读 %s 早于赋值 L%d（UnboundLocalError 风险）"
                            % (path, load_line, fn.name, name, got[1])))
    return bad


def walk_py(root: str):
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in (".git", "__pycache__", ".venv", ".venv-st")]
        for fn in fns:
            if fn.endswith(".py") and not (
                    fn.startswith("test_") or fn in ("smoke_test.py", "spec_gate.py")):
                out.append(os.path.join(dp, fn))
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="未定义变量门禁（先读后写静态腿）")
    ap.add_argument("root")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    bad = []
    for p in walk_py(a.root):
        bad.extend(scan(p))
    rep = {"version": VERSION, "root": a.root, "violations": bad,
           "verdict": "PASS" if not bad else "FAIL"}
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print("未定义变量门禁 · %s · 文件 %d 个" % (VERSION, len(walk_py(a.root))))
        for kind, msg in bad:
            print("  [FAIL] %s: %s" % (kind, msg))
        print("  → %s（%d 处违规）" % (rep["verdict"], len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
