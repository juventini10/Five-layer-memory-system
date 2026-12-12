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
# 自测 E7（2026-12-06 批A·§3.0·5）：E2E 真跑本件入口（链上形态 env WORKBUDDY_CONFIG_DIR=… python3 本件 + stdin 载荷），
#   台账经本件既有 HANDOFF_LABEL_STATE env 重定向到临时目录·⛔不写真实认账台账。
# 自测 E8（同日·§3.9）：入口突变腿——把 __main__ 的 stdin 读取改坏现取现做突变副本，E7 必红否则 MUT:FAIL。
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 L2 头部自声明 handoff_label_guard.py v1.1；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v1.1"  # 登记于 2026-12-06

import datetime, json, os, re, sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
# v0.x（2026-12-05·§二·六十三 认账台账不得落缓存）：state.jsonl 承担认账职责（跨轮去重/债务集合），
#   清缓存即丢 ⇒ 守卫失忆 ⇒ 债务清零＝假绿。改落被操作对象同目录（本端配置根），env 覆盖仍优先。
STATE = os.environ.get("HANDOFF_LABEL_STATE") or os.path.join(
    os.environ.get("DOENGLINGZ_CONFIG_DIR") or os.path.expanduser("~/.qoder"), "handoff_label_state.jsonl")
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
    # E7 E2E 真跑入口（2026-12-06 批 A 补·守卫编写规范 §3.0·5「⛔只调内部函数=守卫死了也全绿」）：
    #   V1–V6 与 MUT 全在调 scan() 内部函数，测不到 stdin 读取 / last_assistant_message 取键 /
    #   台账落盘 / stderr 显形这四条腿——本用例按链上真实形态起子进程：
    #   env WORKBUDDY_CONFIG_DIR=… python3 本件 + stdin Stop 载荷。
    #   台账用本件既有的 HANDOFF_LABEL_STATE env 覆盖到临时目录（⛔不写真实认账台账）。
    # E8 入口突变验牙（§3.9 出厂红线）：把入口的 stdin 读取腿改坏、写成临时突变副本，
    #   用同一把尺子跑它，断言必红（锚点每轮从活体现取·⛔不存陈旧副本·未命中即判红）。
    _e7 = _e8 = False
    _e7m = _e8m = "未执行"
    try:
        import subprocess as _sp
        import tempfile as _tf

        def _entry_run(entry, stt_path):
            _pl = json.dumps({"hook_event_name": "Stop", "session_id": "hlg-e2e",
                              "last_assistant_message":
                                  "📌 待你（2件）\n> ①开修复窗｜不回=挂账｜回「✓」即办\n"
                                  "> ②删日志｜不回=占位｜回「跳过」即搁\n"}, ensure_ascii=False)
            _r = _sp.run([sys.executable, entry], input=_pl,
                         capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, WORKBUDDY_CONFIG_DIR=os.path.dirname(stt_path),
                                  HANDOFF_LABEL_STATE=stt_path))
            _recs = []
            if os.path.isfile(stt_path):
                _recs = [json.loads(x) for x in open(stt_path, encoding="utf-8").read().splitlines() if x.strip()]
            _miss = (_recs[-1].get("missing") or []) if _recs else []
            return dict(rc=_r.returncode, miss=len(_miss),
                        hit=("缺「裁决类:」标签" in (_r.stderr or "")
                             and "handoff_label_guard" in (_r.stderr or "")))

        def _green(d):
            return bool(d["rc"] == 0 and d["miss"] == 2 and d["hit"])
        with _tf.TemporaryDirectory(prefix="hlg_e2e_") as _d:
            g = _entry_run(os.path.abspath(__file__), os.path.join(_d, "handoff_label_state.jsonl"))
            _e7, _e7m = _green(g), "rc=%s missing=%s stderr_hit=%s" % (g["rc"], g["miss"], g["hit"])
            _src = open(os.path.abspath(__file__), encoding="utf-8").read()
            _anchor = "payload = " + "json.load(sys.stdin)"
            if _src.count(_anchor) != 1:
                _e8, _e8m = False, "锚点未命中(count=%d)" % _src.count(_anchor)
            else:
                _mp = os.path.join(_d, "mutant_entry.py")
                open(_mp, "w", encoding="utf-8").write(
                    _src.replace(_anchor, "payload = " + "{}"))
                gm = _entry_run(_mp, os.path.join(_d, "mut_state.jsonl"))
                _e8 = not _green(gm)
                _e8m = "突变体 rc=%s missing=%s stderr_hit=%s → %s" % (
                    gm["rc"], gm["miss"], gm["hit"],
                    "红（有牙）" if _e8 else "绿（无牙·断言空转）")
    except Exception as _e:
        _e7m = _e8m = "异常 %r" % (_e,)
    ck("E7 E2E 真跑入口(stdin→台账→stderr显形)", _e7, _e7m)
    ck("E8 入口突变验牙(stdin读取腿改坏→E7必红)", _e8, _e8m)
    # ↑ 施工事故留痕（2026-12-06）：本段曾被一次错误替换写成嵌套 if/else，
    #   py_compile 当场抓回——工具回执成功不等于落盘正确，改完必回读。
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
    # MUT 标记同时覆盖 E8 入口突变腿：任一变异未转红即 MUT:FAIL（⛔只报判据变异、漏报入口变异=半截证据）
    print("MUT:OK" if (mut_red and _e8) else "MUT:FAIL")
    print(("🟢 handoff_label 自测 %d/%d" % (ok, total)) if ok == total else ("🔴 自测失败 %d/%d" % (total - ok, total)))
    return 0 if (ok == total and mut_red) else 1
if __name__ == "__main__":
    sys.exit(main())
