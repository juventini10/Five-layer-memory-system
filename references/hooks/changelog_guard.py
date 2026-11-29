#!/usr/bin/env python3
"""
变更日志写入前机械校验 v1.3
检查待写入条目是否属于 excluded_types（规则2的机械实现）

v1.3修正（2026-11-11·Qoder Desktop·童灵广授权轮·假红根治）：
  - 病：`check_entry` 把关键词子串打在**整段文本**上，于是"条目**属于**某排除类型"与
    "条目**提到**某排除词"两件事共用一个判定——规则2✅明列「动态状态快照」该记，而快照条目
    正文天然带「明日目标/睡眠质量」这些词 ⇒ 该记的被拒、只能走"手动确认覆盖"逃生门；
    逃生门一旦被证明好用，闸门就退化成装饰（S257「检测机制靠纪律会衰减」的镜像形态）。
  - 修：新增 `--field` 结构模式——按 5 列行格式只判**「文件」列（变更对象）**是否属排除类型，
    说明列的命中降级为**影子读数**（打印、⛔不参与判定）。⛔不改 excluded_types 词表、
    ⛔不改默认整段模式的行为（其他端调用零影响），只加一条更准的判据通道。
  - 自证：`--self-test` 正例 P1/P2 + 负例 N1/N2/N3 + MUT1（把字段模式退回整段文本 ⇒ P1 必翻转）
    ＋MUT2（字段置空径行拒写·防"无对象=自动通过"假绿）。夹具形状全部取自规则2原文与实盘行，
    ⛔不自造形状（§3.0·5）。
v1.2修正（2026-11-11·Qoder Desktop·drafts 补丁一落地）：
  - ✅ 文案自带**测量面**——本件只判「条目是否属 excluded_types」，对任何输入恒打同一句
    "校验通过"，读者无从知道它没核对账对齐、没检 candidates、没判条目完整性；
    实证病：同名不同物 `守卫/changelog-guard/changelog_guard.sh`（真报表器）与本件曾被同一人
    指错，拿本件当报表器报全绿（内部记录 实例①）。
  - ⛔ 不改判据、不改退出码（零消费者解析该文案·已 grep 实测）——只补作用域自曝。
v1.1修正：
  - 匹配逻辑从"核心词完整子串"改为"关键词组分匹配"
  - 每个excluded_type拆成多个关键词，任一匹配即判定属于该类型
  - 增加同义词扩展（如"安装包"≈"发布包"≈"布洛陀包"）
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import re

def _probe_mc_root():
    """记忆中心根探测：按结构指纹在家目录下扫一层目录，⛔不认目录名。

    判据源=platform_compat 检查⑫「共享中心目录名硬编码」＋条文47「运行期根决定权唯一源」：
    不同用户的记忆中心根目录叫法各不相同（本端 / 端用户机 / 记忆中心 等），写死任一个
    ＝其他用户直接错根。结构指纹取「记忆规则/用户基本规则-铁律版.md」——布洛陀实装机的
    必要产物，缺它就不是布洛陀环境，探测自然返回 None 走家目录兜底。
    （⛔本文不引门禁扫描词字面量·条文18⑥「门禁词自伤」）
    """
    _home = os.path.expanduser("~")
    _mark = os.path.join("记忆规则", "用户基本规则-铁律版.md")
    try:
        for _e in os.scandir(_home):
            if _e.is_dir() and os.path.isfile(os.path.join(_e.path, _mark)):
                return _e.path
    except OSError:
        pass
    return None


def _changelog_path():
    """变更日志落点 = <记忆中心根>/变更日志.md（B4 根治·2026-10-10 刚叔 V2.1.0 提请单）。

    病根：原 `expanduser("~/变更日志.md")` 把"记忆中心根"当"家目录"——作者机 mac 解析到
    ~/变更日志.md（不存在）、端用户 Windows 解析到 C:/Users/<user>/变更日志.md（也不存在），
    两端都指空文件；真身在 <记忆中心根>/变更日志.md（本端实测 1.3MB 在盘·每日在写）。
    根解析序：env 声明（BULUOTUO_MC/MEMORY_CENTER）→ 结构指纹探测（家目录扫一层）→ HOME。
    ⛔不写死单一目录名（条文47 运行期根唯一源 + platform_compat 检查⑫ 同源）。
    """
    for _k in ("BULUOTUO_MC", "MEMORY_CENTER", "DOENGLINGZ_MC"):
        _v = os.environ.get(_k)
        if _v:
            _p = os.path.expanduser(_v)
            if os.path.isdir(_p):
                return os.path.join(_p, "变更日志.md")
    _ar = _probe_mc_root()
    if _ar:
        return os.path.join(_ar, "变更日志.md")
    return os.path.join(os.path.expanduser("~"), "变更日志.md")


CHANGELOG_PATH = _changelog_path()

# excluded_types 的关键词组定义
# 每个类型含多个关键词，任一匹配即判定属于该类型
EXCLUDED_KEYWORDS = {
    "安装包自身改动": [
        "安装包", "发布包", "布洛陀安装包", "包侧", "脱敏", "version.md",
        "INSTALL.md", "conffiles", "mirror-sync", "mirror-manifest",
        "deident_rules", "包版本", "install-audit", "sync-check",
        "smoke-test",
    ],
    "开发工具/构建脚本": [
        "manifest", "rules-strip", "fswatch", "launchd", "LaunchAgents",
        "mirror-", "release-sync", "开发工具", "构建脚本", "build",
        "rules-curation", "whitelist", "amber-backup", "amber-watch",
        "sync-systemlog", "consistency_check", "growth_box_check",
        "changelog_guard",
    ],
    "私人日记正文内容": [
        "每日日记", "灵感闪现", "睡眠质量", "心情", "感悟", "伙伴建议",
        "今日工作", "明日目标", "晨间规划", "晚间复盘",
    ],
    "测试产出物批量修复": [
        "评估报告", "progress文件", "test_results", "审查报告",
        "skill_tests", "批量补YAML", "批量修复",
    ],
}


def check_entry(entry_text):
    """
    检查条目说明文本是否属于excluded_types
    返回 (allowed: bool, matched_types: list of (type, keyword))
    """
    entry_lower = entry_text.lower()
    matched = []
    
    for excluded_type, keywords in EXCLUDED_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in entry_lower:
                matched.append((excluded_type, kw))
                break  # 每个类型只需一个关键词匹配
    
    return len(matched) == 0, matched


ROW_COLS = 5  # 日期|工具|文件|变更|说明 —— 列序真源在 变更日志.md「## 格式」表头，本件只对齐不另立


def split_row(text):
    """把一行表格式条目拆成 5 列；列数≠5 → None（⛔不猜列——结构未知时冒充字段判定＝假绿）。"""
    s = text.strip()
    if not s.startswith("|"):
        return None
    cells = [c.strip() for c in s.strip("|").split("|")]
    return cells if len(cells) == ROW_COLS else None


def _hits(text):
    out, low = [], text.lower()
    for excluded_type, keywords in EXCLUDED_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in low:
                out.append((excluded_type, kw))
                break
    return out


def check_field(entry_text):
    """字段模式（v1.3）：只判「文件」列（变更对象）是否属排除类型；变更/说明列命中降级为影子读数。

    返回 (allowed, object_hits, shadow_hits)：
      allowed=None → 输入不是 5 列行，字段模式不适用（调用方须显形退回整段模式）
      allowed=False 且对象列为空 → 保守拒写（⛔"没写对象"自动通过＝给绕过留门）
    """
    cells = split_row(entry_text)
    if cells is None:
        return None, [], []
    obj = cells[2]
    if not obj:
        return False, [("对象列缺失（⛔无对象不得自动通过）", "")], _hits(" ".join(cells[3:]))
    return len(_hits(obj)) == 0, _hits(obj), _hits(" ".join(cells[3:]))


def self_test():
    """正/负例＋变异自证（v1.3）。夹具形状取自 变更日志.md 规则2原文与实盘行形态，⛔自造形状。"""
    P1 = "| 2026-11-11 | Qoder Desktop | 规则/动态状态快照.md | v4.18 | 刷新睡眠段与明日目标、睡眠质量读数 |"
    P2 = "| 2026-11-11 | Qoder Desktop | 成长箱/learnings/LEARNINGS.md | +1 卡 | 立卡一枚 |"
    N1 = "| 2026-11-11 | Qoder Desktop | 开发工具/rules-strip.py | v1.2 | 调整剥离规则 |"
    N2 = "| 2026-11-11 | Qoder Desktop | 发布库/version.md | v2.1.1 | 包版本号抬升 |"
    N3 = "| 2026-11-11 | Qoder Desktop |  | v1 | 随手记一条机制演进 |"
    S1 = "| 2026-11-11 | Qoder Desktop | a.md | b |"          # 4 列：不适用，⛔不猜
    cases = [
        ("P1 快照条目该记·说明带排除词（规则2✅明列「动态状态快照」）", P1, True),
        ("P2 成长箱条目该记（规则2✅明列「成长箱」）", P2, True),
        ("N1 构建机制对象该拒（规则2🚫②）", N1, False),
        ("N2 包侧对象该拒（规则2🚫①）", N2, False),
        ("N3 对象列空保守拒（防绕过留门）", N3, False),
        ("S1 非5列行不适用（allowed=None）", S1, None),
    ]
    failed = 0
    for name, text, want in cases:
        allowed, obj_hits, shadow = check_field(text)
        ok = allowed is want if want is None else allowed == want
        print(f"  {'✅' if ok else '❌'} {name} → allowed={allowed} 对象命中={obj_hits} 影子={len(shadow)}")
        if not ok:
            failed += 1
    # 影子读数真在算（P1 的对象放行后，说明列的排除词必须仍被读出＝信息不丢）。
    # 尺子对齐仪器本有设计：_hits 每型只报一个代表词（源码 break·"每个类型只需一个关键词匹配"），
    # 故断言命中的**型**，⛔不断言具体哪个词——原写 k=="明日目标" 是自造尺，实盘代表词按词表序
    # 取「睡眠质量」：仪器没错、尺子错（改尺不改仪器·§3.0·5 夹具自造形状防复发）。
    a1, _, sh1 = check_field(P1)
    if not sh1 or sh1[0][0] != "私人日记正文内容":
        print(f"  ❌ 影子读数丢失/错型（P1 说明列应落「私人日记正文内容」型，实得 {sh1}）"); failed += 1
    else:
        print(f"  ✅ 影子读数在场（P1 说明列代表词 {sh1[0][1]}·仅提示⛔不参与判定）")
    # MUT1：把字段模式退回整段文本 → P1 必翻转为拒（未翻转＝字段模式恒真·作废）
    mut1 = check_entry(P1)[0]
    print(f"  {'✅' if mut1 is False else '❌'} MUT1: 整段模式对 P1 判 {mut1}（False=字段模式真在救回该记项）")
    if mut1 is not False:
        failed += 1
    # MUT2：对象列换成排除词 → 必拒（放行＝字段判据本身恒真）
    a2 = check_field("| 2026-11-11 | Qoder Desktop | 开发工具/manifest.py | v1 | x |")[0]
    print(f"  {'✅' if a2 is False else '❌'} MUT2: 对象含 manifest 时判 {a2}（False=对象判据真在检东西）")
    if a2 is not False:
        failed += 1
    total = len(cases) + 3
    print(f"合计 {total-failed}/{total} 过（分母由 len(cases)+3 实算）＋变异两腿均翻转")
    print("判定：" + ("✅ 全过" if failed == 0 else f"❌ {failed} 处失败"))
    return 0 if failed == 0 else 1


def main():
    args = sys.argv[1:]
    usage = ('用法: python3 changelog_guard.py "本次记录的说明文本"          # 整段模式（v1.0 起行为不变）\n'
             '      python3 changelog_guard.py --field "| 日期 | 工具 | 文件 | 变更 | 说明 |"   # v1.3 字段模式：只判「文件」列\n'
             '      python3 changelog_guard.py --self-test')
    if not args:
        print(usage)
        sys.exit(2)
    if args[0] == "--self-test":
        sys.exit(self_test())
    field_mode = args[0] == "--field"
    entry_text = " ".join(args[1:]) if field_mode else " ".join(args)
    if not entry_text.strip():
        print(usage)
        sys.exit(2)

    if field_mode:
        allowed, obj_hits, shadow = check_field(entry_text)
        if allowed is None:
            print("❌ --field 不适用——输入不是 5 列表格行（日期|工具|文件|变更|说明）。"
                  "本模式⛔不猜列，请改用整段模式或按表头补齐列")
            sys.exit(2)
        if allowed:
            print("✅ 校验通过（字段模式）——判定面=「文件」列（变更对象）是否属 excluded_types；"
                  "本件不核对账对齐/不检 candidates/不判条目完整性（那些是 守卫/changelog-guard/changelog_guard.sh 的测量面）")
            print(f"   变更对象: {split_row(entry_text)[2][:90]}")
            if shadow:
                print(f"   ⚠️ 影子读数（变更/说明列提到排除词·仅提示，⛔不据此拒写）: "
                      + "、".join(f"{t}/{kw}" for t, kw in shadow))
            sys.exit(0)
        print("❌ 校验失败（字段模式）——变更对象本身属 excluded_types，禁止写入变更日志")
        print(f"   变更对象: {split_row(entry_text)[2][:90]}")
        for t, kw in obj_hits:
            print(f"     • {t} (关键词: \"{kw}\")")
        print("   依据: 变更日志规则2（🚫 不记）+ frontmatter excluded_types 字段")
        print("   如果确实属于LIVE系统演进，请手动确认后写入（覆盖机械校验）")
        sys.exit(1)

    allowed, matched = check_entry(entry_text)

    if allowed:
        print("✅ 校验通过——本件测量面仅『条目是否属 excluded_types（不该进变更日志的类型）』；"
              "它不核对账对齐/不检 candidates/不判条目完整性（那些是 守卫/changelog-guard/changelog_guard.sh 的测量面）")
        print(f"   说明: {entry_text[:100]}")
        sys.exit(0)
    else:
        print(f"❌ 校验失败——本条目属于 excluded_types，禁止写入变更日志")
        print(f"   说明: {entry_text[:100]}")
        print(f"   匹配的排除类型:")
        for t, kw in matched:
            print(f"     • {t} (关键词: \"{kw}\")")
        print(f"   依据: 变更日志规则2（🚫 不记）+ frontmatter excluded_types 字段")
        print(f"   如果确实属于LIVE系统演进，请手动确认后写入（覆盖机械校验）")
        sys.exit(1)


if __name__ == "__main__":
    main()
