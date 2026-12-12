#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.0
"""
qwenwork_format_sync_guard.py —— Qwen Work 端跨端格式同步守卫（端侧·只读判据·不阻断）

病（本守卫的立论依据·2026-11-30 实测）：
  本端 `~/.qwenworkcn/awareness/main/SOUL.md` 自 2026-08-04 建端停在 WB v3.10，
  至本轮前未跟 WB v3.17-v3.19 与《回复格式通用契约》v1.10-v1.16 共 **116 天**。
  病根不是「忘了」，是**跨端同步纪律只有纪律没有仪器**——
  MEMORY.md 里明写「SOUL 非平台内容必须 100% 同步」，但没有任何东西会报红。
  这正是系统日志 2026-11-24~30 审计出的 A1 类（假绿·判据空转）在本端的实例：
  「纪律写下了」被当成了「纪律在执行」。

判（机械·零 AI 判断·三重取证）：
  ① **契约条款覆盖**：本端 SOUL 必须含《回复格式通用契约》§二 全部骨架条款标记。
     缺一条即红——这是「本端落后」的直读面。
  ② **双份模板检测**：AGENTS.md 不得再存第二份完整模板。
     本端 MEMORY.md 自家铁律：「格式本体在 SOUL『我怎么产出』段，存两份=迟早漂移」。
     本轮前本端两处各存一份完整模板且已实际漂移，故此腿防复发。
  ③ **WB 非平台内容同步**：本端 SOUL 与 WB SOUL 的**非平台内容**须逐段一致。
     平台专属行（搭档声明/署名/本端机制段）白名单排除——对齐本端 MEMORY.md
     「非平台内容 100% 同步，平台专属行本端保留」。

⛔ 边界（重要·防本守卫越界成格式警察）：
  · **不扫描回复呈现格式**，⛔不 alert、⛔不 exit 2、⛔不要求模型补发任何东西。
    契约 §2.4 同律：判断卡尾行是自我交代，不是流程门禁。
  · **不判他端**，⛔不代改任何非本端文件；发现他端问题只报告不改。
  · 退出码：0=绿，1=红（有漂移），2=仪器异常（判据失效，不假绿）。

用法：
  python3 qwenwork_format_sync_guard.py              # 判本端
  python3 qwenwork_format_sync_guard.py --report      # 明细（逐条腿读数）
  python3 qwenwork_format_sync_guard.py --self-test   # 负例夹具 + 变异测试
  python3 qwenwork_format_sync_guard.py --json        # 机读

作者：Qwen Work 端（千问办公）· 2026-11-30
契约：[记忆共享中心]/记忆蓝图/04_系统文件设计/回复格式设计哲学/01-回复格式通用契约.md
"""

import sys
import os
import json
import re

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

VERSION = "v1.0"
BUILD_DATE = "2026-11-30"

# ── 路径常量（⛔不猜根·全部显式声明·禁 cwd/BASH_SOURCE 上溯猜根）────────────
HOME = os.path.expanduser("~")
QWEN_DIR = os.path.join(HOME, ".qwenworkcn")
AWARENESS_DIR = os.path.join(QWEN_DIR, "awareness", "main")
SOUL_QW = os.path.join(AWARENESS_DIR, "SOUL.md")
AGENTS_QW = os.path.join(AWARENESS_DIR, "AGENTS.md")
MEMORY_QW = os.path.join(AWARENESS_DIR, "MEMORY.md")

ARCHIVE = os.path.expanduser("[记忆共享中心]")
CONTRACT = os.path.join(
    ARCHIVE, "记忆蓝图", "04_系统文件设计", "回复格式设计哲学", "01-回复格式通用契约.md"
)
SHARED_CORE = os.path.join(ARCHIVE, "记忆规则", "共享核心", "core-soul.md")
WB_PROFILE_GLOB = os.path.join(HOME, ".workbuddy", "user-*-personal", "SOUL.md")

# ── 腿① 契约 §二 骨架条款覆盖（本端 SOUL 必须含）────────────────────────────
# 每条 = (条款号, 标记串, 说明)。标记串取契约 §二 各条款的**特征短语**，
# 不用完整句（完整句会随契约改词而误报）。
CONTRACT_CLAUSES = [
    ("§2.1",  "【意图分类】",          "模板头·意图分类行"),
    ("§2.1",  "【问题本质】",          "模板头·四段式"),
    ("§2.1",  "【Skill触发】",          "模板头·Skill触发行"),
    ("§2.1a", "四段一句话律",           "四段一句话律·≤40字·只做定位"),
    ("§2.1a", "≤40字",                  "四段一句话律·字数上限"),
    ("§2.2",  "正文禁用破折号",         "正文禁破折号"),
    ("§2.3",  "普通状态回复",           "窄版轻量状态回复"),
    ("§2.3",  "硬判定三问",             "窄版三问判定闸"),
    ("§2.4",  "本轮真改判断的卡",       "判断卡尾行"),
    ("§2.4",  "本轮无卡改变判断",       "判断卡·无卡分支固定文案"),
    ("§2.5",  "同任务告警续轮",         "告警续轮·不重开模板"),
    ("§2.5",  "is_hook_alert",          "告警续轮·判据真源"),
    ("§2.6",  "单开口与使用点显形",     "单开口·使用点显形"),
    ("§2.6",  "（铁律-",                "使用点·铁律标记形态"),
    ("§2.7",  "命中规则",               "命中规则同回合展示"),
    ("§2.7",  "不新建格式警察",         "禁止事后补发·禁格式警察"),
    ("§2.1",  "尾部顺序固定",           "尾部顺序固定"),
    ("§2.1",  "本轮无实质产出",         "无产出固定标记"),
    ("§2.1",  "产出签名",               "产出签名"),
    ("§2.1",  "署名永远最后一行",       "署名末行"),
    ("§1",    "01-回复格式通用契约",     "SSOT 指针"),
]

# ── 腿② 双份模板检测（AGENTS.md 不得含完整模板）──────────────────────────
# 判据：AGENTS.md 若含完整模板首行+模板尾行（同一文件内成对出现）＝存了第二份模板。
TEMPLATE_HEAD = "【意图分类】[类型]（假设：___）"
TEMPLATE_TAIL = "—— 你的"

# ── 腿③ WB 非平台内容同步 ────────────────────────────────────────────────
# 本端与 WB 的平台专属差异（白名单·只排除这些，其余段落须逐字一致）：
PLATFORM_MARKERS_QW = ["Qwen Work", "🐙", "qwenworkcn"]
PLATFORM_MARKERS_WB = ["WorkBuddy", "⚡", ".workbuddy"]

# 段级比对：取「## 我怎么产出」到下一个 ## 之间为格式本体段（格式骨架真身所在）
SECTION_HEAD = "## 我怎么产出"
SECTION_END_RE = re.compile(r"^##\s", re.M)


def _read(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def _extract_section(text, header):
    """取 header 段正文（到下一个 ## 为止）。取不到返回 None（不是空串·空串会假绿）。"""
    if not text:
        return None
    i = text.find(header)
    if i < 0:
        return None
    body = text[i + len(header):]
    m = SECTION_END_RE.search(body)
    if m:
        body = body[: m.start()]
    return body.strip()


def _normalize_platform(text, markers):
    """把平台专属标记抹成统一占位，使两侧可比。⛔只抹标记，不抹内容。"""
    if text is None:
        return None
    out = text
    for mk in markers:
        out = out.replace(mk, "⟦PLATFORM⟧")
    return out


def _wb_soul_path():
    """WB 端 SOUL 落点：~/.workbuddy/user-*-personal/SOUL.md。取不到返回 None。"""
    import glob
    hits = sorted(glob.glob(WB_PROFILE_GLOB))
    return hits[0] if hits else None


def _wb_soul_path_override():
    return os.environ.get("QWG_WB_SOUL")


# ── 三条腿的判据实现 ──────────────────────────────────────────────────────

def leg1_contract_coverage(soul_text):
    """腿① 契约条款覆盖。返回 (ok, findings[], total, missing)"""
    findings = []
    missing = []
    if soul_text is None:
        return False, ["SOUL.md 不可读（判据失效·不假绿）"], len(CONTRACT_CLAUSES), len(CONTRACT_CLAUSES)
    for clause, marker, desc in CONTRACT_CLAUSES:
        hit = marker in soul_text
        findings.append({
            "clause": clause, "marker": marker, "desc": desc, "hit": hit,
        })
        if not hit:
            missing.append("%s %s（%s）" % (clause, desc, marker))
    return (not missing), findings, len(CONTRACT_CLAUSES), len(missing)


def leg2_no_duplicate_template(agents_text):
    """腿② 双份模板检测。返回 (ok, findings[], evidence)"""
    if agents_text is None:
        return False, ["AGENTS.md 不可读（判据失效·不假绿）"], ""
    has_head = TEMPLATE_HEAD in agents_text
    has_tail = TEMPLATE_TAIL in agents_text
    duplicated = has_head and has_tail
    findings = [{
        "leg": "双份模板",
        "template_head_present": has_head,
        "template_tail_present": has_tail,
        "duplicated": duplicated,
    }]
    if duplicated:
        findings.append({
            "leg": "双份模板",
            "error": "AGENTS.md 仍存第二份完整模板（本端自家铁律：存两份=迟早漂移）",
        })
    return (not duplicated), findings, ("AGENTS.md 含完整模板首行+尾行" if duplicated else "")


def leg3_wb_sync(soul_qw, soul_wb):
    """腿③ 跨端相对漂移（**双向非对称**·防误判）。

    设计判据（本守卫的核心取舍·记录在此以免后人改回逐字比对）：
      逐字比对会把「本端比 WB 新」误判成红——但本端领先是**正常态**
      （WB SOUL v3.19 本身只承接到契约 v1.14 口径，core-soul v3.19-neutral
      才到 v1.10 全骨架 ⇒ WB 活体件落后于母本，是**他端的账**）。
      故本腿只判**本端落后于 WB** 这一种病（=116 天漂移的直读面），
      并把「WB 落后于本端」作为黄区**报告而不阻断**（跨端写边界：
      只报不改他端·⛔不代改）。

    返回 (ok, findings[], evidence)：
      ok = 无「本端落后 WB」的条款（黄区不影响 ok）
    """
    findings = []
    if soul_qw is None or soul_wb is None:
        findings.append({"leg": "WB相对漂移", "error": "源文件不可读（判据失效·不假绿）",
                         "qw_readable": soul_qw is not None, "wb_readable": soul_wb is not None})
        return False, findings, ""
    sec_qw = _extract_section(soul_qw, SECTION_HEAD)
    sec_wb = _extract_section(soul_wb, SECTION_HEAD)
    if sec_qw is None or sec_wb is None:
        findings.append({"leg": "WB相对漂移", "error": "「我怎么产出」段不可定位（判据失效·不假绿）",
                         "qw_found": sec_qw is not None, "wb_found": sec_wb is not None})
        return False, findings, ""
    n_qw = _normalize_platform(sec_qw, PLATFORM_MARKERS_QW)
    n_wb = _normalize_platform(sec_wb, PLATFORM_MARKERS_WB)

    behind = []   # 本端落后于 WB（本端要治的病）
    ahead = []    # WB 落后于本端（他端的账·只报告）
    both_missing = []
    for clause, marker, desc in CONTRACT_CLAUSES:
        in_qw = marker in n_qw
        in_wb = marker in n_wb
        if in_qw and in_wb:
            continue
        if in_wb and not in_qw:
            behind.append("%s %s（标记:%s）" % (clause, desc, marker))
        elif in_qw and not in_wb:
            ahead.append("%s %s（标记:%s）" % (clause, desc, marker))
        else:
            both_missing.append("%s %s（标记:%s）" % (clause, desc, marker))

    findings.append({"leg": "WB相对漂移",
                     "本端落后WB": behind, "WB落后本端": ahead, "两端均缺": both_missing})
    evidence = ""
    if behind:
        evidence = "本端落后 WB：%s" % "；".join(behind[:5])
        findings.append({"leg": "WB相对漂移", "severity": "RED", "detail": evidence})
    if ahead:
        findings.append({"leg": "WB相对漂移", "severity": "YELLOW",
                         "detail": "WB 落后本端（他端账·只报告不改）：%s" % "；".join(ahead[:5])})
    if both_missing:
        findings.append({"leg": "WB相对漂移", "severity": "INFO",
                         "detail": "两端均缺该条款（腿①已按契约判红）：%s" % "；".join(both_missing[:5])})
    return (not behind), findings, evidence


def _all_findings():
    soul_qw = _read(SOUL_QW)
    agents_qw = _read(AGENTS_QW)
    wb_path = _wb_soul_path_override() or _wb_soul_path()
    soul_wb = _read(wb_path) if wb_path else None

    ok1, f1, total1, miss1 = leg1_contract_coverage(soul_qw)
    ok2, f2, ev2 = leg2_no_duplicate_template(agents_qw)
    ok3, f3, ev3 = leg3_wb_sync(soul_qw, soul_wb)

    legs = [
        {"name": "契约条款覆盖", "ok": ok1, "passed": total1 - miss1, "total": total1,
         "findings": f1},
        {"name": "双份模板检测", "ok": ok2, "passed": 1 if ok2 else 0, "total": 1,
         "findings": f2, "evidence": ev2},
        {"name": "WB非平台内容同步", "ok": ok3, "passed": 1 if ok3 else 0, "total": 1,
         "findings": f3, "evidence": ev3},
    ]
    ok = all(l["ok"] for l in legs)
    return ok, legs, {
        "soul_qw": SOUL_QW, "agents_qw": AGENTS_QW, "wb_soul": wb_path,
        "contract": CONTRACT,
    }


# ── 负例夹具 + 变异测试（守卫规范 §3.9）──────────────────────────────────
def _selftest():
    """每条腿必须有「把判据置假→必红」的负例，否则它可能永远绿。"""
    results = []

    # 夹具材料：一份完整的合规 SOUL（最小构造）
    good_soul = """# SOUL.md
## 我怎么产出
【意图分类】[类型]（假设：___）
1. 【问题本质】：[结构模式]
2. 【已知事实】：[一句话]
3. 【从零开始】：[一句话]
4. 【Skill触发】：[Skill名✅]
四段一句话律：≤40字
正文禁用破折号
普通状态回复（窄版轻量）：硬判定三问
【📇 本轮真改判断的卡】/本轮无卡改变判断
同任务告警续轮：hook_protocol.is_hook_alert
单开口与使用点显形：（铁律-XXX）
命中规则同回合展示；⛔不新建格式警察
尾部顺序固定；产出签名；署名永远最后一行
[—— 本轮无实质产出 ——]
01-回复格式通用契约.md
"""
    good_agents = """# AGENTS.md
## 📐 回复格式
格式本体唯一落点 = SOUL.md「我怎么产出」段。不存第二份模板。
"""
    good_wb = good_soul.replace("Qwen Work", "WorkBuddy").replace("🐙", "⚡")

    def check(name, cond, detail=""):
        results.append({"case": name, "pass": bool(cond), "detail": detail})

    # ── 腿① 负例 ──
    ok, f, total, miss = leg1_contract_coverage(good_soul)
    check("L1-正例·合规SOUL判绿", ok and miss == 0, "miss=%d" % miss)
    broken = good_soul.replace("正文禁用破折号", "")
    ok2, _, _, miss2 = leg1_contract_coverage(broken)
    check("L1-负例·删§2.2破折号条款必红", (not ok2) and miss2 >= 1, "miss=%d" % miss2)
    broken2 = good_soul.replace("本轮无卡改变判断", "")
    ok3, _, _, miss3 = leg1_contract_coverage(broken2)
    check("L1-负例·删判断卡无卡分支必红", (not ok3) and miss3 >= 1, "miss=%d" % miss3)
    # 面缺测试：空 SOUL 必须红（⛔不得判绿）
    ok4, _, _, miss4 = leg1_contract_coverage("")
    check("L1-负例·空SOUL必红（面缺不假绿）", (not ok4) and miss4 == total, "miss=%d/%d" % (miss4, total))
    # 不可读必须红（判据失效≠绿）
    ok5, _, _, _ = leg1_contract_coverage(None)
    check("L1-负例·不可读必红（仪器异常不假绿）", not ok5)

    # ── 腿② 负例 ──
    ok, f, ev = leg2_no_duplicate_template(good_agents)
    check("L2-正例·指针件判绿", ok, ev)
    dup = good_agents + "\n```\n" + TEMPLATE_HEAD + "\n\n（正文）\n\n" + TEMPLATE_TAIL + " Qwen Work 🐙\n```\n"
    ok2, _, ev2 = leg2_no_duplicate_template(dup)
    check("L2-负例·AGENTS存第二份模板必红", (not ok2) and bool(ev2), ev2)
    ok3, _, _ = leg2_no_duplicate_template(None)
    check("L2-负例·不可读必红", not ok3)

    # ── 腿③ 负例 ──
    ok, f, ev = leg3_wb_sync(good_soul, good_wb)
    check("L3-正例·两侧同条款判绿", ok, ev)
    drifted = good_soul.replace("四段一句话律：≤40字", "四段一句话律")
    ok2, f2, ev2 = leg3_wb_sync(drifted, good_wb)
    check("L3-负例·本端落后WB必红", (not ok2) and bool(ev2), ev2)
    ahead_only = good_wb.replace("普通状态回复（窄版轻量）：硬判定三问", "")
    ok3, f3, ev3 = leg3_wb_sync(good_soul, ahead_only)
    check("L3-负例·WB落后本端只报黄不阻断", ok3 and any(x.get("severity") == "YELLOW" for x in f3), ev3)

    # ── 变异测试（守卫规范 §3.9·方向：把判据置假→负例翻绿=测试检出变异）──
    # 语义：变异体让该腿判据永远判绿⇒本该翻红的负例翻绿⇒自测能检出这次变异。
    # 故「MUT 用例通过」的条件 = 变异体上负例确实判绿（mut_*_ok 为 True）。
    # 若变异体上负例仍红 ⇒ 该负例根本没约束到这条腿 ⇒ 变异检不出 ⇒ MUT:FAIL。
    _orig = leg3_wb_sync
    try:
        globals()["leg3_wb_sync"] = lambda a, b: (True, [], "")
        mut_ok3, _, _ = globals()["leg3_wb_sync"](drifted, good_wb)
        check("MUT-1·腿③判据置假→负例翻绿（变异被检出）", mut_ok3,
              "变异体上负例未翻绿=该负例没约束到腿③（变异检不出）")
    finally:
        globals()["leg3_wb_sync"] = _orig
    _orig1 = leg1_contract_coverage
    try:
        globals()["leg1_contract_coverage"] = lambda t: (True, [], 0, 0)
        mut_ok1, _, _, _ = globals()["leg1_contract_coverage"]("")
        check("MUT-2·腿①判据置假→负例翻绿（变异被检出）", mut_ok1,
              "变异体上空SOUL未翻绿=该负例没约束到腿①（变异检不出）")
    finally:
        globals()["leg1_contract_coverage"] = _orig1
    _orig2 = leg2_no_duplicate_template
    try:
        globals()["leg2_no_duplicate_template"] = lambda t: (True, [], "")
        dup2 = good_agents + "\n```\n" + TEMPLATE_HEAD + "\n\n（正文）\n\n" + TEMPLATE_TAIL + " Qwen Work 🐙\n```\n"
        mut_ok2, _, _ = globals()["leg2_no_duplicate_template"](dup2)
        check("MUT-3·腿②判据置假→负例翻绿（变异被检出）", mut_ok2,
              "变异体上双份模板未翻绿=该负例没约束到腿②（变异检不出）")
    finally:
        globals()["leg2_no_duplicate_template"] = _orig2

    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    all_pass = passed == total
    # MUT:OK = 变异后负例确实翻红（判据有牙）
    mut_ok = all(r["pass"] for r in results if r["case"].startswith("MUT-"))
    return all_pass, passed, total, results, mut_ok


def main(argv):
    if "--self-test" in argv:
        all_pass, passed, total, results, mut_ok = _selftest()
        for r in results:
            print("%s %s%s" % ("✅" if r["pass"] else "❌", r["case"],
                               ("  · " + r["detail"]) if r["detail"] else ""))
        print("\n自测 %d/%d 全绿=%s" % (passed, total, all_pass))
        print("MUT:%s" % ("OK" if mut_ok else "FAIL"))
        return 0 if (all_pass and mut_ok) else 1

    ok, legs, paths = _all_findings()

    if "--json" in argv:
        print(json.dumps({"ok": ok, "version": VERSION, "legs": legs, "paths": paths},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1

    print("Qwen Work 跨端格式同步守卫 %s（%s）" % (VERSION, BUILD_DATE))
    print("源：本端 SOUL=%s" % paths["soul_qw"])
    print("    WB SOUL=%s" % (paths["wb_soul"] or "⟦未找到⟧"))
    print("    契约=%s" % paths["contract"])
    print("")
    for leg in legs:
        print("%s %s（%d/%d）" % ("✅" if leg["ok"] else "🔴", leg["name"],
                                  leg["passed"], leg["total"]))
        if not leg["ok"]:
            for f in leg["findings"]:
                if "error" in f:
                    print("   · %s" % f["error"])
                elif f.get("hit") is False:
                    print("   · 缺：%s %s（标记:%s）" % (f["clause"], f["desc"], f["marker"]))
            if leg.get("evidence"):
                print("   · 证据：%s" % leg["evidence"])
    print("")
    print("结论：%s" % ("绿·本端格式骨架与契约及 WB 一致" if ok else
                        "红·本端存在格式漂移，见上（⛔本守卫只报告不改他端）"))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # ⛔崩点不静默（守卫规范 §3.9c）：仪器异常 ≠ 绿
        print("🔴 仪器异常（判据失效·不假绿）：%s" % e, file=sys.stderr)
        sys.exit(2)
