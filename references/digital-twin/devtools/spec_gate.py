#!/usr/bin/env python3
"""spec_gate.py — Skill 架构规范 的页表 / 链接 / 版本机检 v1.0.0

用法：
  python3 spec_gate.py --check              # 只检查
  python3 spec_gate.py --write-manifest     # 重算 pages/manifest.json
  python3 spec_gate.py --selftest           # 负例自测（正例必绿、负例必红）

设计：文档即数据。页表（kernel 的 registry 块）、实际文件、manifest 三方互锁；
任何一方漂移都判红。历史账（CHANGELOG.md）不追链接，活文档照判。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

DEFAULT_ROOT = Path(os.environ.get("BULUOTUO_MEMORY_CENTER")
                    or os.environ.get("MEMORY_CENTER")
                    or os.path.expanduser("[记忆共享中心]")) / "记忆蓝图/03_开发规范/Skill架构规范"
KERNEL = "Skill架构规范.md"
SIBLINGS = ["Skill标准规范.md", "Skill设计模式.md", "Skill模板与来源.md"]
MAX_KERNEL_LINES = 500
REGISTRY_START = "<!-- spec-gate:pages:start -->"
REGISTRY_END = "<!-- spec-gate:pages:end -->"
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
LINE_ANCHOR_RE = re.compile(r"(?<![A-Za-z0-9])L\d{2,4}(?![A-Za-z0-9])")
VERSION_RE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s).lstrip("§").strip()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def frontmatter(path: Path) -> dict:
    text = read(path)
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    data = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if v.startswith("[") and v.endswith("]"):
            try:
                v = json.loads(v)
            except Exception:
                pass
        elif len(v) >= 2 and v[0] == v[-1] == '"':
            v = v[1:-1]
        data[k] = v
    return data


def scan_lines(path: Path):
    """Yield (line_no, line, in_fence)."""
    fence = None
    for i, line in enumerate(read(path).splitlines(), 1):
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            marker = s[:3]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            yield i, line, True
            continue
        yield i, line, fence is not None


def headings(path: Path) -> list:
    out = []
    for _, line, in_fence in scan_lines(path):
        if in_fence:
            continue
        m = HEAD_RE.match(line)
        if m:
            out.append(m.group(2).strip())
    return out


def links(path: Path) -> list:
    out = []
    for _, line, in_fence in scan_lines(path):
        if in_fence:
            continue
        line = re.sub(r"`[^`]*`", "", line)  # ignore inline code
        for m in LINK_RE.finditer(line):
            out.append(m.group(1).strip())
    return out


def live_files(root: Path) -> list:
    files = [root / KERNEL] + [root / name for name in SIBLINGS]
    files += sorted((root / "pages").glob("*.md"))
    return [p for p in files if p.exists()]


def registry_pages(root: Path):
    text = read(root / KERNEL)
    m = re.search(re.escape(REGISTRY_START) + r"(.*?)" + re.escape(REGISTRY_END), text, re.S)
    if not m:
        return None
    return sorted(set(re.findall(r"`(pages/[^`]+\.md)`", m.group(1))))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(root: Path) -> dict:
    pages = []
    for p in sorted((root / "pages").glob("*.md")):
        fm = frontmatter(p)
        pages.append({
            "file": f"pages/{p.name}",
            "title": fm.get("title", ""),
            "purpose": fm.get("purpose", ""),
            "read_when": fm.get("read_when", []),
            "not_for": fm.get("not_for", []),
            "source_sections": fm.get("source_sections", []),
            "bytes": p.stat().st_size,
            "sha256": sha256(p),
        })
    return {
        "spec_version": frontmatter(root / KERNEL).get("version", ""),
        "kernel": {
            "file": KERNEL,
            "lines": len(read(root / KERNEL).splitlines()),
            "bytes": (root / KERNEL).stat().st_size,
            "sha256": sha256(root / KERNEL),
        },
        "pages": pages,
    }


def write_manifest(root: Path) -> Path:
    path = root / "pages" / "manifest.json"
    path.write_text(json.dumps(build_manifest(root), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return path


def check_all(root: Path, skip_external: bool = False) -> list:
    errors = []
    kernel = root / KERNEL
    if not kernel.exists():
        return [f"内核不存在：{kernel}"]

    # 1) 内核体量
    n = len(read(kernel).splitlines())
    if n > MAX_KERNEL_LINES:
        errors.append(f"内核超行：{n} > {MAX_KERNEL_LINES}")

    # 2) 页表 registry ≡ 实际文件
    registered = registry_pages(root)
    if registered is None:
        errors.append("内核缺少 spec-gate:pages 注册块")
        registered = []
    actual = sorted(f"pages/{p.name}" for p in (root / "pages").glob("*.md"))
    for p in sorted(set(registered) - set(actual)):
        errors.append(f"页表登记但文件不存在：{p}")
    for p in sorted(set(actual) - set(registered)):
        errors.append(f"页面未登记到内核页表：{p}")

    # 3) 每页 frontmatter
    required = ["title", "purpose", "read_when", "not_for", "source_sections", "version", "up"]
    for p in sorted((root / "pages").glob("*.md")):
        fm = frontmatter(p)
        for k in required:
            if k not in fm or fm[k] in ("", [], None):
                errors.append(f"{p.name} 缺 frontmatter 字段：{k}")
        hs = headings(p)
        if not any(h for h in hs if h):
            errors.append(f"{p.name} 缺 H1/标题")
        seen = {}
        for h in hs:
            key = norm(h)
            if key in seen:
                errors.append(f"{p.name} 重复标题：{h}")
            seen[key] = 1

    # 3b) 任务页表必须覆盖每个登记页
    m = re.search(r"## 任务 → 最小读取集.*?(?=\n---\n|\n## )", read(kernel), re.S)
    task_area = m.group(0) if m else ""
    for rel in registered:
        if not re.search(r"\]\(" + re.escape(rel) + r"(?:#|\))", task_area):
            errors.append(f"任务页表未覆盖：{rel}（页面存在但没有任何任务行指向它）")

    # 4) 链接与锚点
    for f in live_files(root):
        hs = {norm(h) for h in headings(f)}
        for target in links(f):
            if re.match(r"^(https?|mailto|file):", target):
                continue
            if target.startswith("#"):
                if norm(target[1:]) not in hs:
                    errors.append(f"{f.name} 死锚：{target}")
                continue
            path_part, _, anchor = target.partition("#")
            if not path_part:
                continue
            tp = (f.parent / path_part).resolve()
            try:
                tp.relative_to(root.resolve())
            except ValueError:
                if skip_external:
                    continue
            if not tp.exists():
                errors.append(f"{f.name} 死链：{target}")
                continue
            if anchor and tp.suffix == ".md":
                ths = {norm(h) for h in headings(tp)}
                if norm(anchor) not in ths:
                    errors.append(f"{f.name} 死锚：{target}")

    # 5) 无行号锚
    for f in live_files(root):
        for i, line, in_fence in scan_lines(f):
            if in_fence:
                continue
            if LINE_ANCHOR_RE.search(line):
                errors.append(f"{f.name}:{i} 行号锚：{LINE_ANCHOR_RE.search(line).group(0)}")

    # 6) 无内嵌历史（活文件不出现 ## vX.Y 标题）
    for f in live_files(root):
        for h in headings(f):
            if re.match(r"^v\d+\.\d+", h):
                errors.append(f"{f.name} 内嵌历史标题：## {h}")

    # 7) 版本单一源
    kv = frontmatter(kernel).get("version", "")
    if not kv:
        errors.append("内核 frontmatter 缺 version")
    for name in SIBLINGS:
        p = root / name
        if p.exists():
            sv = frontmatter(p).get("version", "")
            if sv != kv:
                errors.append(f"{name} 版本 {sv} ≠ 内核 {kv}")
    for p in sorted((root / "pages").glob("*.md")):
        pv = frontmatter(p).get("version", "")
        if pv != kv:
            errors.append(f"{p.name} 版本 {pv} ≠ 内核 {kv}")
    if re.search(r"^#\s+.*v\d+\.\d+", read(kernel), re.M):
        errors.append("内核 H1 含版本号（应只住 frontmatter）")

    # 8) manifest 三方对账
    mpath = root / "pages" / "manifest.json"
    if not mpath.exists():
        errors.append("pages/manifest.json 不存在（先跑 --write-manifest）")
    else:
        try:
            mf = json.loads(read(mpath))
        except Exception as e:
            errors.append(f"manifest 解析失败：{e}")
            mf = {}
        if mf.get("spec_version") != kv:
            errors.append(f"manifest 版本 {mf.get('spec_version')} ≠ 内核 {kv}")
        mpages = {p.get("file"): p for p in mf.get("pages", [])}
        if sorted(mpages) != actual:
            errors.append("manifest 页面集 ≠ 实际页面集")
        for rel in actual:
            p = root / rel
            if rel in mpages and mpages[rel].get("sha256") != sha256(p):
                errors.append(f"manifest 指纹漂移：{rel}（改页后未重算 manifest）")

    # 9) 单一账本：活目录不得再有 references/CHANGELOG.md
    if (root / "references" / "CHANGELOG.md").exists():
        errors.append("存在第二本账：references/CHANGELOG.md（应已归档）")

    # 10) CHANGELOG 最新版本 ≡ 内核
    cl = root / "CHANGELOG.md"
    if cl.exists():
        first = None
        for h in headings(cl):
            m = VERSION_RE.search(h)
            if m and h.startswith("v"):
                first = h
                break
        if first:
            mv = VERSION_RE.search(first).group(0)
            if mv != kv:
                errors.append(f"CHANGELOG 最新版本 {mv} ≠ 内核 {kv}")
        else:
            errors.append("CHANGELOG 缺版本条目")
    else:
        errors.append("CHANGELOG.md 不存在")

    return errors


def selftest(root: Path) -> int:
    faults = [
        ("kernel_oversize", lambda d: (d / KERNEL).write_text(
            read(d / KERNEL) + "\n" * (MAX_KERNEL_LINES + 10), encoding="utf-8")),
        ("orphan_page", lambda d: (d / "pages" / "99-orphan.md").write_text(
            '---\ntitle: "orphan"\ntype: spec-page\nstatus: active\nversion: "v6.0.0"\n'
            'purpose: "x"\nread_when: ["x"]\nnot_for: ["x"]\nsource_sections: ["x"]\n'
            'up: "../Skill架构规范.md"\n---\n\n# orphan\n', encoding="utf-8")),
        ("dead_link", lambda d: (d / KERNEL).write_text(
            read(d / KERNEL) + "\n[dead](pages/nope.md)\n", encoding="utf-8")),
        ("dead_anchor", lambda d: (d / KERNEL).write_text(
            read(d / KERNEL) + "\n[bad](pages/01-poka-yoke.md#§不存在的节)\n", encoding="utf-8")),
        ("line_anchor", lambda d: (d / "pages" / "01-poka-yoke.md").write_text(
            read(d / "pages" / "01-poka-yoke.md") + "\nL999\n", encoding="utf-8")),
        ("embedded_history", lambda d: (d / "pages" / "01-poka-yoke.md").write_text(
            read(d / "pages" / "01-poka-yoke.md") + "\n## v9.9 — 2099-01-01\n\nx\n", encoding="utf-8")),
        ("version_mismatch", lambda d: (d / "pages" / "01-poka-yoke.md").write_text(
            __import__("re").sub(r'version:\s*"[^"]+"', 'version: "v0.0.0"',
                                 read(d / "pages" / "01-poka-yoke.md")),
            encoding="utf-8")),
    ]
    ok = True
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        pristine = td / "pristine"
        shutil.copytree(root, pristine, ignore=shutil.ignore_patterns("_archive", "__pycache__", ".git"))
        write_manifest(pristine)
        errs = check_all(pristine, skip_external=True)
        if errs:
            ok = False
            print("[FAIL] 正例未通过：")
            for e in errs:
                print("  -", e)
        else:
            print("[PASS] 正例全绿")
        for name, fn in faults:
            dest = td / name
            shutil.copytree(pristine, dest)
            fn(dest)
            write_manifest(dest)
            errs = check_all(dest, skip_external=True)
            caught = bool(errs)
            print(("[PASS] " if caught else "[FAIL] ") + f"负例 {name}：" +
                  ("已判红" if caught else "未判红（闸没牙）"))
            if caught:
                print("        →", errs[0])
            else:
                ok = False
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write-manifest", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    root = args.root.expanduser().resolve()
    if args.selftest:
        sys.exit(selftest(root))
    if args.write_manifest:
        p = write_manifest(root)
        print(f"[OK] manifest 已重算：{p}")
        if not args.check:
            return
    errors = check_all(root)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
        sys.exit(1)
    print(json.dumps({"ok": True, "kernel_lines": len(read(root / KERNEL).splitlines()),
                      "pages": len(list((root / 'pages').glob('*.md')))},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
