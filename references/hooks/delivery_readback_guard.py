#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""delivery_readback_guard.py v1.1 — Stop 守卫：收工声明的「送达」对账腿（原始提问回读常驻化）

病灶（2026-11-11 实案 QD-20261111-004）：你 11:47 明文「做完之后回答我，qoder cn 和国际版
有何区别」，我在 11:43／12:22 中途各答过一次，此后 22 条任务每条都以「做完了＋落账表」收口，
没有一次在收工时把那条答案重放；你 23:06 才说「好像你还没回答我一开始的问题」。
本端全部既有尺子（changelog_guard / git status / tsl_verify）量的是**落盘**，对「你的提问
送达了没有」零覆盖 ⇒ 0 红与"没答"完全可以并存。本件即那条缺失的尺子。

判据（三件，全部可机械提取）：
  债   = 会话内一则真人提问（记录带 humanInput ∧ 文本≥6字 ∧ 含疑问/作答签名 ∧ 非纯ack「继续/✓」）
  清偿 = 该债之后某条助手正文里存在**一行**同时含：①三态标记（已答/已执行/未答/已交付/违约/答过/可指位）
         ②该提问的专有词元（拉丁词 或 CJK 三元组）——即"逐条回读清单"的动作形态，不是散文答案
  红   = 本回合助手正文出现「做完了／可以收工／全部完成」类完工声明 ∧ 债务集合里有未清项
只在收工声明回合开火（噪声控制：病致命处恰在"宣称完成"那一刻，对齐 §3.2 损失分级）。显形不阻断。

诚实边界（如实声明，⛔宣称杜绝）：
  ①判据测「回读动作是否在交付面成形」，⛔不测「答得对不对」——写「已答+关键词」而内容错答检不出，
    绕过留痕靠人抽检语义（对齐守卫编写规范 §防误层诚实边界）；
  ②专有词元取不到（提问过短/全停用字）落 ⚪不可判，不计红（宁漏不误报，同 guard_doc_consistency 口径）；
  ③取不到 transcript_path／解析为空 ⇒ 记 spin 并自曝真实键集（§3.9g 律四），⛔静默当合规。

取证面：台账 ~/.cache/delivery_readback/state.jsonl（env DELIVERY_READBACK_STATE 覆盖·夹具隔离）
用法：钩子态 stdin JSON（--self-test / --report / --replay <idx> <jsonl> 为人工口）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import datetime
import json
import os
import re
import sys

STATE_DEFAULT = os.path.expanduser("~/.cache/delivery_readback/state.jsonl")

# 完工声明（收工判据的触发面）
CLAIM_RE = re.compile(r"做完了|可以收工|该收工了|收工了|全部做完|全都做完|推进完毕|全部完成"
                      r"|全部推进完|无一条悬空|没有悬空|已交付完毕|工作做完")
# 提问签名
ASK_RE = re.compile(r"[？?]|回答|告诉|答复|说明一下|是不是|是否|如何|怎么|为什么|为何|有何"
                    r"|什么|多少|哪个|哪些|能不能|可不可以|有没有|对不对|靠谱吗|区别")
# 纯口头指令／确认——不建债（否则「继续」也算提问债＝噪音源）
ACK_ONLY = re.compile(r"^(继续|接着|好的?|好|嗯+|收到|行|ok|OK|okay|✓+|对|是的|不是|1、✓；2、✓)\s*$")
# 三态标记（回读清单的动作形态）
MARK_RE = re.compile(r"已答|未答|答过|已执行|已交付|时序违约|违约|可指位|已指到|未回放|已回放")
_STOP_CHARS = set("的了是我你他她它请帮给一下这那个还就都也吗呢啊不很太把被和与及对于在为"
                  "但有没那要会能看做着过得吧哦嗯哈上下个来去说问怎样如些之内对外更被将其")
DEBT_MIN_CHARS = 6
TOPIC_MIN_LEN = 3      # CJK 三元组：短片段专有度高，避开「区别/模型」这类二元组误配


# ── transcript 解析 ────────────────────────────────────────
_FENCE = re.compile(r"```.*?```", re.S)


def _blocks_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content
                         if isinstance(b, dict) and b.get("type") == "text")
    return ""


def read_turns(path):
    """transcript jsonl → [(idx, kind, text)]。真人轮判据=记录带 humanInput（工具回执轮为 None）。"""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                t = r.get("type")
                if t not in ("user", "assistant"):
                    continue
                txt = _blocks_text((r.get("message") or {}).get("content"))
                if not txt.strip():
                    continue
                if t == "user" and not r.get("humanInput"):
                    continue
                out.append((i, t, txt))
    except Exception:
        return []
    return out


# ── 词元 ───────────────────────────────────────────────────
def latin_tokens(s):
    return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9_\-]{1,}", s)}


def cjk_ngrams(s, n=TOPIC_MIN_LEN):
    out = set()
    for run in re.findall(r"[一-鿿]{%d,}" % n, _FENCE.sub(" ", s or "")):
        for j in range(len(run) - n + 1):
            g = run[j:j + n]
            if all(ch in _STOP_CHARS for ch in g):
                continue
            out.add(g)
    return out


def topic_tokens(s):
    return latin_tokens(s) | cjk_ngrams(s)


# ── 判据 ───────────────────────────────────────────────────
def build_debts(turns):
    debts = []
    for idx, kind, txt in turns:
        if kind != "user":
            continue
        t = txt.strip()
        if len(t) < DEBT_MIN_CHARS or ACK_ONLY.match(t) or not ASK_RE.search(t):
            continue
        debts.append({"idx": idx, "text": t, "tokens": topic_tokens(t)})
    return debts


def _paid_line(txt, toks):
    """正文里是否存在「三态标记 ∧ 该提问专有词元」同行——回读清单的动作形态。"""
    for ln in txt.splitlines():
        if not MARK_RE.search(ln):
            continue
        if any(tk in ln for tk in toks):
            return True
    return False


def unpaid_debts(turns):
    """逐债给三态：paid / 不可判（词元为空）。"""
    asst = [(i, x) for i, k, x in turns if k == "assistant"]
    out = []
    for d in build_debts(turns):
        rec = {"idx": d["idx"], "head": d["text"][:70].replace("\n", "⏎"),
               "decidable": bool(d["tokens"]), "paid": False}
        if d["tokens"]:
            for i, x in asst:
                if i > d["idx"] and _paid_line(x, d["tokens"]):
                    rec["paid"] = True
                    break
        out.append(rec)
    return out


def build_alarm(turns, claim):
    rows = unpaid_debts(turns)
    undec = [r for r in rows if not r["decidable"]]
    unpaid = [r for r in rows if r["decidable"] and not r["paid"]]
    v = {"ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
         "claim": claim, "debts": len(rows), "unpaid": len(unpaid),
         "undecidable": len(undec), "unpaid_rows": unpaid}
    if not unpaid:
        return v, None
    lines = ["⚠️ delivery_readback_guard：本轮是**收工声明（%s）**，但会话里有 %d 条原始提问"
             "在交付面上查不到「逐条回读」形态（落盘全绿≠已送达 QD-20261111-004）："
             % (claim, len(unpaid))]
    for r in unpaid:
        lines.append("   · idx %d｜原文：%s" % (r["idx"], r["head"]))
    lines.append("   → 收工前实读本会话 jsonl 提问清单，逐条给三态「已答·在第几轮·现在能不能指到位」"
                 "（同行须带关键词＋已答/已执行/违约类标记），未达即把答案重放进末段再声明收工。"
                 "⛔凭记忆答「有印象」。判据测回读动作在场，不测答对与否。")
    return v, "\n".join(lines)


# ── 台账 ───────────────────────────────────────────────────
def _state_path():
    return os.environ.get("DELIVERY_READBACK_STATE") or STATE_DEFAULT


def _ledger(rec):
    p = _state_path()
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _ledger_rows():
    p = _state_path()
    if not os.path.isfile(p):
        return []
    out = []
    for ln in open(p, encoding="utf-8", errors="replace"):
        try:
            out.append(json.loads(ln))
        except Exception:
            continue
    return out


def _ledger_count():
    return len(_ledger_rows())


# ── 运行腿 ─────────────────────────────────────────────────
def check(payload, unused=None):
    keys = sorted(payload.keys()) if isinstance(payload, dict) else []
    text = payload.get("last_assistant_message") if isinstance(payload, dict) else None
    text = text if isinstance(text, str) else ""
    claim = CLAIM_RE.search(text)
    if not claim:
        return 0  # 非收工回合：不检查、不落账（分母只算声明收工的回合）
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tp = payload.get("transcript_path") if isinstance(payload, dict) else None
    if not tp or not os.path.isfile(str(tp)):
        # 空转显形（律四）：取不到 transcript ≠ 没有欠账
        _ledger({"ts": ts, "spin": True, "claim": claim.group(0), "debts": 0,
                 "unpaid": 0, "undecidable": 0, "payload_keys": keys,
                 "transcript_path": str(tp)[:160]})
        print("⚠️ delivery_readback_guard：本轮有收工声明「%s」但取不到 transcript_path（键集=%s）"
              "——送达对账本轮**未执行**，⛔不得据此认为无欠账。"
              % (claim.group(0), ",".join(keys)))
        return 0
    turns = read_turns(str(tp))
    if not turns:
        _ledger({"ts": ts, "spin": True, "claim": claim.group(0), "unparsable": str(tp)[:160],
                 "debts": 0, "unpaid": 0, "undecidable": 0, "payload_keys": keys})
        print("⚠️ delivery_readback_guard：transcript 解析为空（%s）——送达对账未执行，显形不落绿。"
              % os.path.basename(str(tp)))
        return 0
    # v1.1 在飞轮补全：Stop 钩子触发时本轮正文尚未落盘 transcript，只读旧档 ⇒ 正在交付的
    # 回读清单永远看不见（收工腿自己不自证）。把在飞正文作为 max(idx)+1 的助手轮并入判据集。
    if text:
        mx = max((i for i, _k, _x in turns), default=0)
        turns = turns + [(mx + 1, "assistant", text)]
    v, msg = build_alarm(turns, claim.group(0))
    v.update({"spin": False, "payload_keys": keys, "transcript": os.path.basename(str(tp))})
    _ledger(v)
    if msg:
        print(msg)
    return 0


def report(limit=12):
    p = _state_path()
    if not os.path.isfile(p):
        print("（台账为空·%s）" % p)
        return 0
    rows = _ledger_rows()
    claims = [r for r in rows if not r.get("spin")]
    spins = [r for r in rows if r.get("spin")]
    al = sum(1 for r in claims if r.get("unpaid"))
    if claims:
        print("送达对账（分母=收工声明回合）：回合 %d · 命中 %d · 合规率 %.1f%%"
              % (len(claims), al, (len(claims) - al) * 100.0 / len(claims)))
    else:
        print("送达对账：暂无收工声明回合入账")
    if spins:
        print("  ⚠️ 空转 %d 回合（取不到 transcript／解析为空·键集见台账）——空转≠合规" % len(spins))
    for r in rows[-limit:]:
        flag = "  ⚪ " if r.get("spin") else ("  ⛔ " if r.get("unpaid") else "  ✅ ")
        print(flag + "%s 债%s 未清%s 不可判%s | %s" % (
            r.get("ts"), r.get("debts"), r.get("unpaid"), r.get("undecidable"),
            r.get("claim", "")))
    return 0


# ── 夹具与自测 ─────────────────────────────────────────────
def _u(txt):
    return {"type": "user", "humanInput": {"text": txt, "mode": "prompt"},
            "message": {"role": "user", "content": [{"type": "text", "text": txt}]}}


def _a(txt):
    return {"type": "assistant",
            "message": {"role": "assistant", "content": [{"type": "text", "text": txt}]}}


def _tr(txt):
    return {"type": "user", "humanInput": None,
            "message": {"role": "user",
                        "content": [{"type": "tool_result", "content": txt}]}}


def _tmp(rows):
    import tempfile
    d = tempfile.mkdtemp(prefix="drb_fx_")
    p = os.path.join(d, "t.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            r = dict(r)
            r.setdefault("timestamp", "2026-11-11T03:00:00.000Z")
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return p


Q1 = "我记忆蓝图里有两个哲学文件，你查看下，qoder cn 和国际版有何区别，机制是什么？"
# 只答内容、不带「关键词＋三态」同行 → 按判据仍是未送达（这正是本案要拦的形态）
A_CONTENT = ("已核对官网文档：档位阶梯 4 档 vs 2 档，内置模型池同名同代，BYOK 预置九家 vs 六家，"
             "手填兼容端点两站同构，合规口径单侧声明。以上对照完毕，四件全部推进，实测读数见上表。")
A_READBACK = ("## 三、收工凭据：原始提问逐条回读\n"
              "| 你的原话 | 三态 |\n|---|---|\n"
              "| idx 2 · 11:36「qoder cn 和国际版有何区别，机制是什么」 | ✅ 已答·本轮第二节，可直接指到位 |")


def self_test():
    checks = []
    # P1 正例：只有散文答案、无回读行 + 收工声明 → 红
    p1 = _tmp([_u(Q1), _a("先看两份哲学文件。" * 20), _a(A_CONTENT)])
    t1 = read_turns(p1)
    v1, m1 = build_alarm(t1, "做完了")
    b = _ledger_count()
    check({"last_assistant_message": "工作做完了，可以收工。", "transcript_path": p1})
    rows = _ledger_rows()
    checks.append(("P1 正例·无回读行+收工声明→红（且落账 spin=False·unpaid≥1）",
                   bool(m1) and v1["unpaid"] >= 1 and _ledger_count() == b + 1
                   and rows[-1].get("spin") is False and rows[-1].get("unpaid") >= 1
                   and bool(rows[-1].get("payload_keys"))))

    # N2 负例：同一债有「关键词＋三态」回读行 → 不报
    p2 = _tmp([_u(Q1), _a(A_CONTENT), _a(A_READBACK)])
    v2, m2 = build_alarm(read_turns(p2), "做完了")
    checks.append(("N2 负例·回读行在位→不报", m2 is None and v2["unpaid"] == 0))

    # N3 负例：非收工声明回合 → 不检查不入分母
    b = _ledger_count()
    check({"last_assistant_message": "我先把守卫装上，稍后继续。", "transcript_path": p1})
    checks.append(("N3 负例·无完工声明→分母不涨", _ledger_count() == b))

    # N4 负例：纯 ack／继续／✓ 不建债
    p4 = _tmp([_u("继续"), _u("1、✓；2、✓"), _u("好的"),
               _u("按符合愿景推进，别给我选择题"), _a("收到，推进中。" * 40)])
    v4, m4 = build_alarm(read_turns(p4), "做完了")
    checks.append(("N4 负例·ack/无疑问签名不建债", v4["debts"] == 0 and m4 is None))

    # N5 负例：tool_result 轮不建债（否则每轮几百条假债）
    p5 = _tmp([_tr("为什么这个命令会失败？错误如上"), _a("执行完成。" * 60)])
    v5, _m5 = build_alarm(read_turns(p5), "做完了")
    checks.append(("N5 负例·工具回执不建债", v5["debts"] == 0))

    # D6 降级：提问过短且无专有词元 → ⚪ 不计红
    p6 = _tmp([_u("这。那。呢？"), _a("在处理。" * 80)])
    v6, m6 = build_alarm(read_turns(p6), "做完了")
    checks.append(("D6 降级·无专有词元判⚪不判红",
                   v6["undecidable"] >= 1 and v6["unpaid"] == 0 and m6 is None))

    # S7 空转：有完工声明但无 transcript → 显形 + spin 入账
    b = _ledger_count()
    check({"last_assistant_message": "全部完成，可以收工。", "transcript_path": None})
    rows = _ledger_rows()
    checks.append(("S7 空转·取不到transcript→显形+spin入账（⛔静默当合规）",
                   _ledger_count() == b + 1 and bool(rows) and rows[-1].get("spin") is True
                   and bool(rows[-1].get("payload_keys"))))

    # V8 在飞清偿腿（v1.1 根治·收工腿自证）：旧档未清 + 本轮正文自带回读行 → check() 判未清 0
    p8 = _tmp([_u(Q1), _a(A_CONTENT)])
    b = _ledger_count()
    check({"last_assistant_message": A_READBACK + "\n逐条回读完毕，工作做完了，可以收工。",
           "transcript_path": p8})
    rows8 = _ledger_rows()
    # V8b 对偶：同一份旧档、拿掉在飞腿后的旧读数必须仍为红——证明 V8 的绿来自在飞腿，非数据自带
    v8b, m8b = build_alarm(read_turns(p8), "做完了")
    checks.append(("V8 在飞清偿·本轮正文带回读行→check()未清0（收工腿自证）",
                   _ledger_count() == b + 1 and bool(rows8) and rows8[-1].get("spin") is False
                   and rows8[-1].get("unpaid") == 0 and rows8[-1].get("debts") >= 1))
    checks.append(("V8b 对偶·同一旧档去掉在飞腿仍红（绿非数据自带·⛔空转夹具）",
                   bool(m8b) and v8b["unpaid"] >= 1))

    ok = all(c[1] for c in checks)
    for name, passed in checks:
        print(("  ✅ " if passed else "  ❌ ") + name)

    # §3.9 恒假变异腿：置假「三态标记」判据 → N2 必转红；不变红＝判据空转（检出力为假）
    global MARK_RE
    keep = MARK_RE
    MARK_RE = re.compile(r"(?!x)x")
    try:
        _v, mut = build_alarm(read_turns(p2), "做完了")
        # MUT2：同判据下走 check() 在飞腿 → 必重新转红（证 V8 的绿挂在判据上，非恒真注入）
        b2 = _ledger_count()
        check({"last_assistant_message": A_READBACK + "\n逐条回读完毕，工作做完了，可以收工。",
               "transcript_path": p8})
        r2 = _ledger_rows()
        mut2 = (_ledger_count() == b2 + 1 and bool(r2) and r2[-1].get("unpaid") >= 1)
    finally:
        MARK_RE = keep
    mut_red = bool(mut)
    print(("  ✅ MUT 恒假变异：置假标记判据后 N2 转红（检出力在判据上）"
           if mut_red else "  ❌ MUT:FAIL 判据空转——置假后仍不红"))
    print(("  ✅ MUT2 恒假变异：置假标记判据后在飞清偿腿转红（在飞轮非恒真注入）"
           if mut2 else "  ❌ MUT2:FAIL 在飞腿检出力为假——置假后仍不红"))
    print("SELFTEST %s (%d/%d)" % ("PASS" if (ok and mut_red and mut2) else "FAIL",
                                   sum(1 for c in checks if c[1]) + int(mut_red) + int(mut2),
                                   len(checks) + 2))
    print("MUT:OK" if (mut_red and mut2) else "MUT:FAIL")
    return 0 if (ok and mut_red and mut2) else 1


def replay(path, upto):
    """真数据回放：截断到 idx≤upto，报当时的未清债（＝事故现场重跑，比合成夹具更硬的真尺）。"""
    turns = [t for t in read_turns(path) if t[0] <= int(upto)]
    rows = unpaid_debts(turns)
    print("回放 idx≤%s ｜ 真人提问债 %d 条" % (upto, len(rows)))
    for r in rows:
        mark = "⚪不可判" if not r["decidable"] else ("✅已清" if r["paid"] else "🔴未清")
        print("  %s idx %-6s %s" % (mark, r["idx"], r["head"][:52]))
    print("计 %d 债 · 未清 %d · 不可判 %d"
          % (len(rows), sum(1 for r in rows if r["decidable"] and not r["paid"]),
             sum(1 for r in rows if not r["decidable"])))
    return 0


def main():
    argv = sys.argv[1:]
    if "--self-test" in argv:
        import tempfile
        os.environ["DELIVERY_READBACK_STATE"] = os.path.join(
            tempfile.mkdtemp(prefix="drb_st_"), "state.jsonl")
        return self_test()
    if "--replay" in argv:
        pos = [a for a in argv[argv.index("--replay") + 1:] if not a.startswith("--")]
        if len(pos) < 2 or not any(p.isdigit() for p in pos):
            print("用法: --replay <截止idx> <transcript.jsonl>")
            return 0
        upto = next(p for p in pos if p.isdigit())
        path = next(p for p in pos if not p.isdigit())
        return replay(path, upto)
    if "--report" in argv:
        return report()
    try:
        obj = json.load(sys.stdin)
    except Exception:
        obj = {}
    return check(obj)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    _manual = any(a in sys.argv[1:] for a in ("--self-test", "--replay", "--report"))
    try:
        rc = main()
    except Exception as e:
        print("delivery_readback_guard 异常放行（不阻断对话）：%s" % e)
        rc = 0
    # Hook 三纪律：钩子态恒 exit 0（显形不阻断）；人工/门禁态回传真 rc，⛔把自测失败吞成 0＝自造假绿
    sys.exit(rc if _manual else 0)
