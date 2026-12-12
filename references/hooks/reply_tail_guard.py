#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.1
"""
reply_tail_guard.py —— 回复「留尾巴」对账（Stop·公共·advisory 不阻断）

病（皮叔反复强调「不要留尾巴」「有风险就解决，不然我今晚不用睡了」）：
  AI 收尾时把未收口的事**抛回给皮叔**（"需你拍板/待你定/下轮再/待确认"）——
  把决策与焦虑转嫁给皮叔，而非自己收口。= "交付自主化"（童灵 W1④）的反向违约。

判（机械·零 AI 判断）：Stop 读回复文本 → 命中尾巴模式 → 台账留痕 + alarm。
真相所有权（守卫规范§二）：尾巴模式 = TAIL_PATTERNS 常量（唯一住所）。
端中立（公共件）：不绑端；各端 settings.json Stop 接入即可用。
契约：exit 0 恒定（advisory·不阻断）；失败放行。
台账：$WORKBUDDY_CONFIG_DIR（缺省 ~/.workbuddy）/reply_tail_state.json（append-only·单行 JSON）。
用法：--check(stdin JSON) / --report(明细) / --self-test

v1.1（2026-11-11 Qoder Desktop 装载时实跑发现的两处空转，律四取证面自曝的第二实证）：
  ① 读法键集不含本端 Stop 实测键 `last_assistant_message` → 装载后仍会 100% 扫空文本
     （同构病灶 doenglingz_guard v1.0「305 次调用 305 次 text_len=0」/level_declare_guard v1.0）。
     修法=KEYS 与 tsl_tree_hook v1.4 同源（⛔另起炉灶=双尺子），并新增**空转显形**：
     文本取不到时在台账记 `spin=true`＋真实键集，不再静默 return 0——
     原因：静默空转把「守卫失效」伪装成「没有尾巴」，是假阴性里最坏的一类（不可观测）。
  ② TAIL_PATTERNS 不含「待你」——本端实际使用的抛回形态正是 `📌 待你（N件）/回「✓」即`，
     即判据窄于错误形态，装上等于没装。
"""
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 L3 既有声明 version: v1.1；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v1.1"  # 登记于 2026-12-06

# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import json
import re
from datetime import datetime

STATE = os.path.join(os.environ.get("WORKBUDDY_CONFIG_DIR") or os.path.expanduser("~/.workbuddy"),
                     "reply_tail_state.json")

# 尾巴模式（窄集·防误报）：把球踢回给皮叔的表述
# v1.1 变更（记 CHANGELOG，⛔静默改判据）：
#   + 结构性抛回形态（本端 2026-11 实际使用的块式待办与按键即办话术——原集只收口语短语，
#     结果"📌 待你（4件）…回「✓」即办"整块穿网）
#   - 裸 `pending`：该词在技术语境指队列/台账状态（pending_review/待处理天数），非抛回动作，
#     实测污染告警→告警疲劳→守卫被无视（Goodhart 防御）。中文抛回义已由上面各模式覆盖。
TAIL_PATTERNS = [
    r"需你拍板", r"待你拍板", r"待你定", r"等你确认", r"待你确认", r"待确认",
    r"下轮再", r"下轮做", r"下轮处理", r"下轮补", r"下次再", r"留到下次",
    r"待你裁决", r"等你定", r"留待.*拍板",
    r"待你", r"需你点头", r"待你点头", r"请你拍板", r"等你拍板",
    r"回「[✓xX]」即", r"回「跳过」即", r"待裁[决定]项?", r"抛回",
]
TAIL_RE = re.compile("|".join(TAIL_PATTERNS))

# Stop 载荷取文键集——与 tsl_tree_hook.py v1.4 / level_declare_guard v1.1 同源
# （⛔另起炉灶=双尺子：同域已有能跑的件，新建件必须先对齐它的接口）。
# 本端 2026-09-04 取证：Stop payload_keys 实含 last_assistant_message，不含 text/prompt/content。
KEYS = ("last_assistant_message", "responseText", "text", "prompt", "content",
        "response", "message", "last_message", "responsePreview",
        "output", "assistant_message")


def _text(obj):
    """返回 (回复文本, 载荷真实键集)——键集随台账落盘=取证面自曝（律四）。"""
    if not isinstance(obj, dict):
        return "", []
    for k in KEYS:
        v = obj.get(k)
        if isinstance(v, str) and v.strip():
            return v, sorted(obj.keys())
    return "", sorted(obj.keys())


def _ledger(rec):
    try:
        with open(STATE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def check():
    try:
        obj = json.load(sys.stdin)
    except Exception:
        return 0
    txt, keys = _text(obj)
    if not txt.strip():
        # 空转显形（v1.1）：取不到回复文本≠没有尾巴。台账记 spin + 真实键集，
        # 让"守卫在跑但扫空气"从静默变成可抽检的账（假阴性不可观测是本件最大的坏）。
        _ledger({"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                 "tail": [], "alarm": False, "spin": True,
                 "payload_keys": keys, "head": ""})
        return 0
    hits = sorted(set(m.group(0) for m in TAIL_RE.finditer(txt)))
    alarm = bool(hits)
    _ledger({"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "tail": hits, "alarm": alarm, "spin": False, "head": txt[:70]})
    if alarm:
        print(json.dumps({"alarm": True,
                          "reason": f"回复留尾巴（{'/'.join(hits)}）——交付自主化要求：能收口的当场收口，"
                                    f"只有真需你拍板的才抛（童灵 W1④）"},
                         ensure_ascii=False))
    return 0


def report():
    if not os.path.exists(STATE):
        print("（台账为空）")
        return 0
    rows = []
    for ln in open(STATE, encoding="utf-8"):
        try:
            rows.append(json.loads(ln))
        except Exception:
            continue
    tot = len(rows)
    al = sum(1 for r in rows if r.get("alarm"))
    sp = sum(1 for r in rows if r.get("spin"))
    print(f"留尾巴对账：回合 {tot} · 命中 {al} · 合规率 {(tot-al)/tot*100:.1f}%" if tot else "（无数据）")
    if sp:
        print(f"  ⚠️ 空转 {sp} 回合（取不到回复文本·键集见台账）——空转≠合规，先修读法再谈合规率")
    for r in rows[-8:]:
        flag = "  ⚪ " if r.get("spin") else ("  ⛔ " if r.get("alarm") else "  ✅ ")
        print(flag + f"{r['ts']} {r.get('tail')} | {r.get('head','')[:46]}")
    return 0


def self_test():
    """正/负例双向断言（v1.1·接触法产出物锁）。

    负例两类：①有尾巴必命中（含 v1.0 穿网的块式形态）②无尾巴不误报（含裸 pending）。
    空转类：③本端实测键 last_assistant_message 必须取到文（v1.0 在此 100% 扫空）。
    入口类：④E2E 真跑本件 CLI（链上形态 env WORKBUDDY_CONFIG_DIR=<临时> python3 本件），
            断言 rc / alarm stdout / 台账落点三件——②③只调 TAIL_RE 与 _text 内部函数，
            测不到 stdin 读取·台账写入·env 取径这三条腿（§3.0·5「⛔只调内部函数=守卫死了也全绿」）。
    """
    cases = [
        ("正-块式抛回", "> 📌 **待你（4件）**\n> ①…｜回「✓」即办", True),
        ("正-按键即办", "以上两件回「跳过」即搁置。", True),
        ("正-口语抛回", "这一步需要需你点头才动。", True),
        ("正-下轮再", "剩下的下轮再处理。", True),
        ("负-纯陈述", "四件已全部推进完毕，实测读数见上表。", False),
        ("负-技术语境pending", "drafts 目录 pending_review 共 38 项，已登记限期。", False),
        ("负-引用他端", "WorkBuddy 侧 reply_tail_state.json 有历史账。", False),
    ]
    n_ok = 0
    n_total = 0
    for name, txt, want in cases:
        got = bool(TAIL_RE.search(txt))
        ok = got == want
        n_ok += ok
        n_total += 1
        print(f"{'OK' if ok else 'FAIL'} {name}: 命中={got} 期望={want}")
    # ③ 键集腿：本端 Stop 载荷只有 last_assistant_message
    t, _k = _text({"hook_event_name": "Stop", "session_id": "s",
                   "last_assistant_message": "📌 待你（1件）"})
    key_ok = bool(t.strip())
    n_ok += key_ok
    n_total += 1
    print(f"{'OK' if key_ok else 'FAIL'} 键集-本端Stop实测键可取文: len={len(t)}")
    # ④ E2E 真跑入口（2026-12-06 批 A 补·守卫编写规范 §3.0·5）：
    #    链上形态＝env WORKBUDDY_CONFIG_DIR=<临时目录> python3 本件 + stdin Stop 载荷。
    #    临时目录兼作隔离闸：台账若仍写真实 ~/.workbuddy／~/.qoder 说明 env 取径坏，本用例当场红。
    # ⑤ MUT 突变验牙（§3.9 出厂红线）：把入口的 stdin 读取腿改坏、写成临时突变副本，
    #    用同一把尺子跑它，断言必红（锚点每轮从活体现取·⛔不存陈旧副本·未命中即判红）。
    import subprocess as _sp
    import tempfile as _tf

    def _entry_run(entry, cfgdir):
        """按链上形态跑一次入口，回读 stdout+台账（正例与突变体共用同一把尺子）。"""
        _pl = json.dumps({"hook_event_name": "Stop", "session_id": "rtg-e2e",
                          "last_assistant_message":
                              "> 📌 **待你（2件）**\n> ①删不删慢运镜｜不回=挂账｜回「✓」即办"},
                         ensure_ascii=False)
        _r = _sp.run([sys.executable, entry], input=_pl, capture_output=True,
                     text=True, timeout=60, env=dict(os.environ, WORKBUDDY_CONFIG_DIR=cfgdir))
        _alarm = {}
        try:
            _alarm = json.loads((_r.stdout or "").strip() or "{}")
        except Exception:
            _alarm = {}
        _rec = {}
        _st = os.path.join(cfgdir, "reply_tail_state.json")
        if os.path.isfile(_st):
            try:
                _rec = json.loads(open(_st, encoding="utf-8").read().strip().splitlines()[-1])
            except Exception:
                _rec = {}
        return dict(rc=_r.returncode, alarm=_alarm.get("alarm"),
                    reason=(_alarm.get("reason") or ""), tail=_rec.get("tail"),
                    spin=_rec.get("spin"))

    def _hit(d):
        return bool(d["rc"] == 0 and d["alarm"] is True and "待你" in d["reason"]
                    and d["tail"] and "待你" in d["tail"] and d["spin"] is False)

    e2e_ok, e2e_msg = False, "未执行"
    mut_ok, mut_msg = False, "未执行"
    try:
        with _tf.TemporaryDirectory(prefix="rtg_e2e_") as _d:
            g = _entry_run(os.path.abspath(__file__), _d)
            e2e_ok = _hit(g)
            e2e_msg = "rc=%s alarm=%s 台账tail=%s spin=%s" % (
                g["rc"], g["alarm"], g["tail"], g["spin"])
            _src = open(os.path.abspath(__file__), encoding="utf-8").read()
            _anchor = "obj = " + "json.load(sys.stdin)"
            if _src.count(_anchor) != 1:
                mut_msg = "锚点未命中(count=%d)" % _src.count(_anchor)
            else:
                _mutd = os.path.join(_d, "mut")
                os.makedirs(_mutd, exist_ok=True)  # 先建目录：让突变体只差在 stdin 腿，不混入写盘失败
                _mp = os.path.join(_d, "mutant_entry.py")
                open(_mp, "w", encoding="utf-8").write(_src.replace(_anchor, "obj = " + "{}"))
                gm = _entry_run(_mp, _mutd)
                mut_ok = not _hit(gm)
                mut_msg = "突变体 alarm=%s tail=%s spin=%s → %s" % (
                    gm["alarm"], gm["tail"], gm["spin"],
                    "红（有牙）" if mut_ok else "绿（无牙·断言空转）")
    except Exception as _e:
        e2e_msg = mut_msg = "异常 %r" % (_e,)
    n_ok += 1 if e2e_ok else 0
    n_total += 1
    print(f"{'OK' if e2e_ok else 'FAIL'} E2E-真跑入口(stdin→alarm→台账): {e2e_msg}")
    n_ok += 1 if mut_ok else 0
    n_total += 1
    print(f"{'OK' if mut_ok else 'FAIL'} MUT-突变验牙(stdin读取腿改坏→E2E必红): {mut_msg}")
    print("MUT:OK" if mut_ok else "MUT:FAIL")
    print(f"SELFTEST:{'OK' if n_ok == n_total else 'FAIL'} {n_ok}/{n_total}")
    return 0 if n_ok == n_total else 1


if __name__ == "__main__":
    try:
        if "--self-test" in sys.argv:
            sys.exit(self_test())
        elif "--report" in sys.argv:
            report()
        else:
            check()
    except Exception:
        pass
    sys.exit(0)
