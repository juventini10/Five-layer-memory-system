#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sync_card_frontmatter.py — 卡文件 frontmatter reading_status 与 INDEX.md 同步脚本
职责: 从 INDEX.md status 列读取权威 status，回写到对应卡文件 frontmatter 的 reading_status 字段。
      根治双本账漂移：derive_reading_status.py 只写 INDEX 不写卡 frontmatter → 本脚本补同步。
设计: 只读 INDEX + 只写卡文件 frontmatter（不动正文）；幂等可重复跑；只升不降（rank 校验）。
用法:
  python3 sync_card_frontmatter.py             # 全量同步
  python3 sync_card_frontmatter.py --dry-run   # 只报告不写
  python3 sync_card_frontmatter.py --card S821 # 单卡同步

v1.2（2026-10-24·GGS 沙箱修复批）：AILIB 解析改 import _paths 单源（条文47 SSOT·
KB_AILIB_ROOT env 沙箱重定向随之生效）——原硬编码 ~/个人AI档案/AI学习库 旧位软链
违反 _paths「⛔DO NOT 硬编码——一律 import 本模块」铁律；解析对等（旧位软链与
_paths 实位同指真库·2026-10-24 实测），行为零变更。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys, os, re, glob

from _paths import AILIB_DIR  # 条文47路径SSOT·v1.2 单源统一（2026-10-24）
INDEX_FILE = os.path.join(AILIB_DIR, "INDEX.md")

DRY_RUN = "--dry-run" in sys.argv
SINGLE_CARD = None
for arg in sys.argv:
    if arg.startswith("--card="):
        SINGLE_CARD = arg.split("=", 1)[1]
    elif arg == "--card" and sys.argv.index(arg) + 1 < len(sys.argv):
        SINGLE_CARD = sys.argv[sys.argv.index(arg) + 1]

STATUS_RANK = {"L1": 1, "L2": 2, "L3": 3, "L4": 4}

# v1.1（2026-10-11·判词即接口律·status枚举闸·成长箱QCN-20261011-004）
# 合法形态=档位前缀L1-L4+可选括号注语；非前缀/倒装/越界=违例→fail-loud显形
STATUS_RE = re.compile(r"^L[1-4](?:\s*[（(][^）)]*[）)])?$")


def is_valid_status(s):
    return bool(STATUS_RE.match(s))



def status_rank(s):
    for k, v in STATUS_RANK.items():
        if s.startswith(k):
            return v
    return 0


def parse_index():
    """解析 INDEX.md，返回 ({card_id: status}, violations)——v1.1 枚举闸：违例卡不进 result（不认形态拒入场·normalize_tool 参照件同构），⛔不写入卡 frontmatter"""
    result = {}
    violations = []
    with open(INDEX_FILE, encoding="utf-8") as f:
        for line in f:
            if not (line.startswith("| 立场卡") or line.startswith("| 技能卡")):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 5:
                continue
            cid = cells[0]  # e.g. "立场卡#S821"
            status = cells[4]
            if not is_valid_status(status):
                violations.append((cid, status))
                continue
            result[cid] = status
    return result, violations


def find_card_file(cid):
    """根据 card_id 找卡文件路径"""
    # cid 格式: "立场卡#S821" 或 "技能卡#K001"
    for p in glob.glob(os.path.join(AILIB_DIR, f"{cid}-*.md")):
        return p
    # 兼容带 # 的文件名
    safe_cid = cid.replace("#", "")
    for p in glob.glob(os.path.join(AILIB_DIR, f"{safe_cid}-*.md")):
        return p
    return None


def sync_one(cid, target_status, dry_run=False):
    """同步单卡 frontmatter reading_status。返回 (changed, old, new, path)"""
    path = find_card_file(cid)
    if not path:
        return False, "", "", f"未找到文件: {cid}"

    with open(path, encoding="utf-8") as f:
        content = f.read()

    # 匹配 frontmatter 中的 reading_status 行
    pattern = re.compile(r'^(reading_status:\s*)(.+)$', re.MULTILINE)
    m = pattern.search(content)
    if not m:
        # frontmatter 中没有 reading_status 字段，在 date 行后插入
        date_pattern = re.compile(r'^(date:\s*.+)$', re.MULTILINE)
        dm = date_pattern.search(content)
        if dm:
            new_content = content[:dm.end()] + f"\nreading_status: {target_status}" + content[dm.end():]
            if not dry_run:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_content)
            return True, "(无字段)", target_status, path
        return False, "", "", f"frontmatter 无 date 行: {cid}"

    old_status = m.group(2).strip()
    old_rank = status_rank(old_status)
    new_rank = status_rank(target_status)

    # 只升不降：同 rank 不同标签也纠正（如分身质通过 vs 你已质证）
    if old_status == target_status:
        return False, old_status, target_status, path
    if new_rank < old_rank:
        return False, old_status, target_status, f"降级被阻止（只升不降）: {cid} {old_status}→{target_status}"

    new_content = pattern.sub(rf'\g<1>{target_status}', content, count=1)
    if not dry_run:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
    return True, old_status, target_status, path


def main():
    index, violations = parse_index()
    print(f"📚 INDEX 解析: {len(index)} 张卡")
    if violations:
        print(f"🔴 status 违例形态 {len(violations)} 行（枚举闸·判词即接口律 QCN-20261011-004·已拒入场不写入卡）：")
        for cid, st in violations:
            print(f"   {cid} | status={st!r}")

    if SINGLE_CARD:
        # 单卡模式
        cid = SINGLE_CARD if SINGLE_CARD.startswith("立场卡#") or SINGLE_CARD.startswith("技能卡#") else f"立场卡#{SINGLE_CARD}"
        if cid not in index:
            print(f"❌ INDEX 中未找到或状态违例被闸拒入场: {cid}（violations: {violations}）")
            return 1
        changed, old, new, info = sync_one(cid, index[cid], DRY_RUN)
        if changed:
            print(f"✅ {cid}: {old} → {new}")
            if DRY_RUN:
                print("   (dry-run 未写入)")
        else:
            print(f"⏭️  {cid}: 无需变更 ({old})")
        return 0

    # 全量模式
    changes = []
    skipped = 0
    for cid, status in sorted(index.items()):
        changed, old, new, info = sync_one(cid, status, DRY_RUN)
        if changed:
            changes.append((cid, old, new, info))
        elif "无需变更" in info or old == new:
            skipped += 1
        else:
            print(f"⚠️  {info}")

    print(f"\n🔧 同步变更: {len(changes)} 张")
    for cid, old, new, path in changes:
        print(f"   {cid}: {old} → {new}")
    print(f"⏭️  无需变更: {skipped} 张")

    if DRY_RUN:
        print("\nℹ️  dry-run 模式：未写入任何文件")
    elif changes:
        print(f"\n✅ 已同步 {len(changes)} 张卡的 frontmatter reading_status")
    else:
        print("\n✅ 所有卡 frontmatter 已与 INDEX 一致")
    return 2 if violations else 0


def _selftest():
    """枚举闸双向夹具（sync 侧·正例必放行/负例必拒入场）。"""
    ok = total = 0

    def chk(s, want):
        nonlocal ok, total
        total += 1
        got = is_valid_status(s)
        if got == want:
            ok += 1
        else:
            print(f"  FAIL {s!r} want={want} got={got}")

    for s in ["L1", "L2（分身已质证·待你抽检）", "L3（已应用）", "L4（已内化）"]:
        chk(s, True)
    for s in ["已质证L2", "l2（小写）", "", "L5（越界）"]:
        chk(s, False)
    import tempfile
    body = ("| 卡号 | 主题 | 类型 | 领域 | reading_status | 日期 |\n"
            "| 立场卡#S900 | t | x | y | 倒装L2 | d |\n"
            "| 立场卡#S901 | t | x | y | L1 | d |\n")
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "INDEX.md")
        open(p, "w", encoding="utf-8").write(body)
        global INDEX_FILE
        old, INDEX_FILE = INDEX_FILE, str(p)
        try:
            result, vios = parse_index()
        finally:
            INDEX_FILE = old
        total += 2
        ok += 1 if list(result) == ["立场卡#S901"] else 0
        ok += 1 if [c for c, _ in vios] == ["立场卡#S900"] else 0
    print(f"sync self-test {ok}/{total} " + ("PASS" if ok == total else "FAIL"))
    return 0 if ok == total else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(_selftest())
    sys.exit(main())
