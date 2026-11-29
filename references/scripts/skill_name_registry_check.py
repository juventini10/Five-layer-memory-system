#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Skill 名册一致性守卫 · 唯一名与别名单一事实源

判据（蓝图卡 C-030 单一事实源 allowlist + 蓝图卡 C-0333 声明式名单回指实盘）：

  名册（技能配置/SKILL名册.md 源侧真身 / 包面 references/skills/名册.md 投影件）
  与包内实盘 references/skills/ 必须逐件对得上。

  验三件事：
    ① 集合双等：包内含 SKILL.md 的目录集合 ≡ 名册登记的英文 id 集合
       （漏登记=红·多登记=红——不许静默）
    ② 名义回指：名册登记的中文名（现行名）必须在对应 SKILL.md 正文真实出现
       （改了 SKILL.md 忘改名册 ⇒ 红）
    ③ 落点存在：名册登记的包内落点路径必须真实存在且含 SKILL.md

  失效方向（硬要求）：偏红不偏绿。
    - 名册漏了包内某个 Skill      ⇒ 报红（漏登记可见）
    - 名册登记了包内没有的 Skill  ⇒ 报红（幻想项可见）
    - 中文名与 SKILL.md 不符      ⇒ 报红（改名未同步）
  ⛔ 绝不做成「名册外新增静默不计」——那会让仪器撒谎。

用法：
    python3 skill_name_registry_check.py            # 校验 + 打印读数
    python3 skill_name_registry_check.py --self-test # 变异自测（负例必红）
    python3 skill_name_registry_check.py --json     # 机读输出
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import argparse
import json
import os
import re
import sys
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
REPO = HOME / "[记忆共享中心]"
SKILLS_SRC = REPO / "技能配置"
REGISTRY_SRC = SKILLS_SRC / "SKILL名册.md"
PKG_ROOT = REPO / "发布库" / "五层记忆系统" / "布洛陀-全平台安装包"
PKG_SKILLS = PKG_ROOT / "references" / "skills"
REGISTRY_PKG = PKG_SKILLS / "名册.md"

# 名册表行：| english-id | 中文名 | 别名 | 触发口令保留项 | 包内落点 | 源侧落点 |
ROW_RE = re.compile(
    r"^\|\s*(?P<id>[a-z][a-z0-9-]+)\s*\|\s*(?P<cn>[^|]+?)\s*\|\s*(?P<alias>[^|]*?)\s*\|"
    r"\s*(?P<trigger>[^|]*?)\s*\|\s*`(?P<pkg>[^`]+)`\s*\|\s*`(?P<src>[^`]+)`\s*\|",
    re.M,
)


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def parse_registry(text: str) -> dict:
    """解析名册表 → {id: {cn, alias, trigger, pkg, src}}"""
    out = {}
    for m in ROW_RE.finditer(text):
        rid = m.group("id")
        out[rid] = {
            "cn": m.group("cn").strip(),
            "alias": m.group("alias").strip(),
            "trigger": m.group("trigger").strip(),
            "pkg": m.group("pkg").strip(),
            "src": m.group("src").strip(),
        }
    return out


def disk_skill_ids(pkg_skills: Path) -> set:
    """包内含 SKILL.md 的目录集合（动态枚举·唯一真源）"""
    if not pkg_skills.is_dir():
        return set()
    return {d.name for d in sorted(pkg_skills.iterdir()) if (d / "SKILL.md").is_file()}


def check(pkg_skills: Path = PKG_SKILLS, registry: Path = REGISTRY_PKG) -> dict:
    """返回 {ok, errors, warnings, counts}"""
    errors, warnings = [], []

    if not registry.exists():
        return {"ok": False, "errors": ["名册文件不存在：%s" % registry], "warnings": [], "counts": {}}

    reg = parse_registry(_read(registry))
    if not reg:
        errors.append("名册表解析出 0 行——名册格式或表头被改坏")

    disk = disk_skill_ids(pkg_skills)

    # ① 集合双等
    missing = sorted(disk - set(reg))          # 包内有·名册无 ⇒ 漏登记
    extra = sorted(set(reg) - disk)            # 名册有·包内无 ⇒ 幻想项
    for x in missing:
        errors.append("漏登记：包内存在 Skill「%s」但名册无此行（新增 Skill 必须入册）" % x)
    for x in extra:
        errors.append("幻想项：名册登记「%s」但包内 references/skills/ 下无对应 SKILL.md" % x)

    # ② 名义回指 + ③ 落点存在
    for rid, info in reg.items():
        if rid in missing:
            continue
        sm = pkg_skills / rid / "SKILL.md"
        body = _read(sm)
        if not body:
            errors.append("落点缺失：名册登记「%s」的 SKILL.md 读不出（%s）" % (rid, sm))
            continue
        cn = info["cn"]
        if cn and cn not in body:
            errors.append(
                "名义回指失败：名册登记「%s」中文名「%s」，但 %s 正文里找不到这个名字"
                "（改了 SKILL.md 忘改名册？）" % (rid, cn, rid)
            )
        pkg_path = info["pkg"]
        if pkg_path:
            real = PKG_ROOT / pkg_path
            if not real.exists():
                errors.append("落点路径不存在：名册登记「%s」→ %s（实盘无此路径）" % (rid, pkg_path))
            elif not (real / "SKILL.md").is_file() and real.name == rid:
                errors.append("落点路径无 SKILL.md：名册登记「%s」→ %s" % (rid, pkg_path))
        src_path = info["src"]
        if src_path:
            real_src = REPO / src_path
            if not real_src.exists():
                errors.append("源侧落点不存在：名册登记「%s」→ %s" % (rid, src_path))
            elif not (real_src / "SKILL.md").is_file():
                errors.append("源侧落点无 SKILL.md：名册登记「%s」→ %s" % (rid, src_path))

    counts = {"registry_rows": len(reg), "disk_skills": len(disk)}
    return {"ok": not errors, "errors": errors, "warnings": warnings, "counts": counts}


def _self_test() -> int:
    """变异自测：每一处负例都必须被逮住（先红后绿）"""
    import tempfile
    import shutil

    fails = []

    def case(name, mutate, expect_red=True):
        tmp = Path(tempfile.mkdtemp(prefix="skillreg-"))
        try:
            shutil.copytree(PKG_SKILLS, tmp / "skills")
            reg = tmp / "名册.md"
            shutil.copy(REGISTRY_PKG if REGISTRY_PKG.exists() else REGISTRY_SRC, reg)
            mutate(tmp / "skills", reg)
            r = check(tmp / "skills", reg)
            got_red = not r["ok"]
            if expect_red and not got_red:
                fails.append("%s：负例未被逮住（应红却绿）" % name)
            elif not expect_red and got_red:
                fails.append("%s：正例误报红（%s）" % (name, r["errors"][:1]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # T1 漏登记：名册删一行
    def t1(skills, reg):
        t = reg.read_text(encoding="utf-8")
        lines = [l for l in t.split("\n") if not l.startswith("| sucair ")]
        reg.write_text("\n".join(lines), encoding="utf-8")
    case("T1 漏登记", t1)

    # T2 幻想项：名册加一行不存在的 Skill
    def t2(skills, reg):
        t = reg.read_text(encoding="utf-8")
        t += "\n| fake-skill-xyz | 假技能 | — | 假技能 | `references/skills/fake-skill-xyz/` | `技能配置/fake-skill-xyz/` |\n"
        reg.write_text(t, encoding="utf-8")
    case("T2 幻想项", t2)

    # T3 名义回指：改名册中文名为 SKILL.md 里没有的名字
    def t3(skills, reg):
        t = reg.read_text(encoding="utf-8")
        t = t.replace("| sucair | 素裁 |", "| sucair | 旧读书名 |")
        reg.write_text(t, encoding="utf-8")
    case("T3 名义回指", t3)

    # T4 落点路径不存在
    def t4(skills, reg):
        t = reg.read_text(encoding="utf-8")
        t = t.replace("`references/skills/triwich/`", "`references/skills/no-such-dir/`")
        reg.write_text(t, encoding="utf-8")
    case("T4 落点路径", t4)

    # T5 包内多出一个未登记的 Skill（模拟新增忘入册）
    def t5(skills, reg):
        d = skills / "brand-new-skill"
        d.mkdir(exist_ok=True)
        (d / "SKILL.md").write_text("# 新技能\nversion: \"1.0.0\"\n", encoding="utf-8")
    case("T5 新增未入册", t5)

    # T6 正例：原样不动应绿
    case("T6 正例", lambda s, r: None, expect_red=False)

    print("=" * 60)
    if fails:
        print("❌ 自测失败 %d 项：" % len(fails))
        for f in fails:
            print("   ·", f)
        return 1
    print("✅ 自测通过：6 例（5 负例先红 + 1 正例不误报）")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Skill 名册一致性守卫")
    ap.add_argument("--self-test", action="store_true", help="变异自测")
    ap.add_argument("--json", action="store_true", help="机读输出")
    args = ap.parse_args()

    if args.self_test:
        return _self_test()

    # 名册取包面投影件（不存在则回落源侧真身）
    registry = REGISTRY_PKG if REGISTRY_PKG.exists() else REGISTRY_SRC
    r = check(PKG_SKILLS, registry)

    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r["ok"] else 1

    c = r["counts"]
    print("=" * 60)
    print("Skill 名册一致性守卫")
    print("  名册落点：%s" % registry)
    print("  名册登记 %d 件 · 包内实盘 %d 件" % (c.get("registry_rows", 0), c.get("disk_skills", 0)))
    if r["ok"]:
        print("✅ 三验全过：集合双等 + 名义回指 + 落点存在")
        print("   （漏登记/幻想项/改名未同步/落点缺失 四类漂移均无）")
        return 0
    print("❌ 报红 %d 项：" % len(r["errors"]))
    for e in r["errors"]:
        print("   ·", e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
