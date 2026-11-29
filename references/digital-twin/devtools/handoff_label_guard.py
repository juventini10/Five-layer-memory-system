#!/usr/bin/env python3
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
# handoff_label_guard.py v1.1 — Stop守卫：待你块「裁决类」标签输入锁（2026-11-03 issue#9三件套③·皮叔令「符合愿景继续推进」）
# 判据真源=growth-box SKILL v4.17.0 呈现骨架硬规则7；本件=其机械探测器（显形档·exit恒0不阻断·Hook三纪律）。
# 病根=铁律-039 已晋升仍第5犯（PAT-100）：三问闸在收尾瞬间不被检索→把标签做成填空前锁，写不出标签=非真裁决项=不该进块。
# 台账=~/.cache/handoff_label/state.jsonl；空文本/无块=静默过（不误伤短应答）。
# 自测=--self-test（6输入夹具+§3.9恒假变异腿MUT:OK·v1.1 合规审计批补：v1.0 出厂漏了「判据置假自测必红」的物理承接标记）。
import datetime, json, os, re, sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
STATE = os.path.expanduser("~/.cache/handoff_label/state.jsonl")
BLOCK = re.compile(r"待(?:你|用户|你)（(\d+)件）")
ENTRY = re.compile(r"^[①-⑳]")
KEYS = ("裁决类:", "裁决类：")
def scan(text):
    """返回缺「裁决类」标签的条目行摘要清单（空=合规或无块）。"""
    lines = text.splitlines(); bad = []
    for i, l in enumerate(lines):
        m = BLOCK.search(l)
        if not m:
            continue
        n = int(m.group(1))
        if n == 0:
            continue
        seen = 0
        for j in range(i, min(i + 4 + 2 * n, len(lines))):
            s = lines[j].lstrip("> ").strip()
            if ENTRY.match(s):
                seen += 1
                if not any(k in s for k in KEYS):
                    bad.append(s[:40])
        if seen < n:  # 条目行数<N=块本身残缺，也显形
            bad.append("<块声明%d件·实际条目%d行>" % (n, seen))
    return bad
def main():
    if "--self-test" in sys.argv:
        return self_test()
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}
    text = payload.get("last_assistant_message") or ""
    bad = scan(text)
    if bad:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        with open(STATE, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.datetime.now().isoformat(timespec="seconds"),
                                "missing": bad}, ensure_ascii=False) + "\n")
        print("⚠️ handoff_label_guard：待你块 %d 处缺「裁决类:」标签（039三问闸输入锁·显形不阻断·真源=growth-box SKILL规则7）→ %s"
              % (len(bad), STATE), file=sys.stderr)
    return 0
def self_test():
    P = "📌 待你（2件）\n> ①开修复窗｜不回=挂账｜回「✓」裁决类:挂账\n> ②删日志｜不回=占位｜回「✓」裁决类:不可逆\n"
    ok, total = 0, 0
    def ck(name, cond, extra=""):
        nonlocal ok, total
        total += 1
        print(("✅ " if cond else "❌ ") + name + (" " + str(extra) if not cond else ""))
        ok += 1 if cond else 0
    ck("V1 全标签合规=0红", scan(P) == [])
    ck("V2 摘标签必红(变异)", len(scan(P.replace("裁决类:", ""))) == 2)
    ck("V3 全角冒号宽容绿", scan(P.replace("裁决类:", "裁决类：")) == [])
    ck("V4 N=0不误报", scan("📌 待你（0件）\n> ①残留文本无标签") == [])
    ck("V5 块残缺显形", any("实际条目" in x for x in scan("📌 待用户（2件）\n> ①只有这条裁决类:红线")))
    ck("V6 无块静默", scan("普通回复没有任何待你块") == [])
    # §3.9 恒假变异腿（出厂顺序不可反·2026-09-18 红线）：把判据 KEYS 置恒不命中
    # → V1 合规正例输入必须转红；不红=scan 没在检任何东西。⛔以 self-test PASS 当判据有效证据。
    global KEYS
    _k_save = KEYS
    KEYS = ("__never_matches__ZQ__",)
    try:
        mut_red = len(scan(P)) == 2  # 置假后合规样本报2条缺失=判据确会响
    finally:
        KEYS = _k_save
    total += 1
    ok += 1 if mut_red else 0
    print(("✅ MUT 恒假变异：判据确会响（合规样本置假后转红）" if mut_red else "❌ MUT:FAIL 判据空转——置假后自测不变红"))
    print("MUT:OK" if mut_red else "MUT:FAIL")
    print(("🟢 handoff_label 自测 %d/%d" % (ok, total)) if ok == total else ("🔴 自测失败 %d/%d" % (total - ok, total)))
    return 0 if (ok == total and mut_red) else 1
if __name__ == "__main__":
    sys.exit(main())
