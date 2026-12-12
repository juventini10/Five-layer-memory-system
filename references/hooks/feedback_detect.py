#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
feedback_detect.py — Stop 钩子：召回质量反馈信号自动检测器（检索自进化 P0 落地·2026-08-16）

背景：log_kb_feedback.py（P0 通道）只能手动调——"你说这条没用/漏了X"时靠 AI 记得跑，
     违反知识库宪法"不依赖 AI 记得"。本脚本把它变成机制级自动触发：
     各端 Stop 钩子挂本脚本 → 每轮结束自动扫描最近交互 → 检测反馈信号 → 自动调 log_kb_feedback 记录。

用法（Stop 钩子模式·与 audit_search_kb 同协议）：
  echo '{"transcript_path": "..."}' | python3 feedback_detect.py
  python3 feedback_detect.py --transcript <path>     # 直接传路径
  python3 feedback_detect.py --self-test              # 内置自测

检测信号（当前版本·保守判定）：
  - 用户消息含"这条没用"/"没用"/"不对/不对呀"（对检索结果的否定）→ 类型=这条没用
  - 用户消息含"漏了X"/"漏了"/"少了X"（检索缺了什么）→ 类型=漏了X
  - 用户消息含"采纳"/"用这个"/"就用这个"（采纳某结果）→ 类型=采纳
  - ⛔ 保守判定：宁可漏记不可误记（误记=污染 MAB 训练数据）

设计原则（Hook 三纪律·守卫编写规范 §八）：
  - 只记录不拦截（exit 0 恒放行）
  - 失败默认放行（解析异常/无输入 → exit 0）
  - 保守判定（检测信号用硬信号词，不用泛词）

跨工具中立（脚本架构通用规范 §二·五）：公共脚本住知识联邦引擎/scripts/（顶层·2026-10-12 迁顶层），
  任何端（DSH/WorkBuddy/Qoder/AutoClaw）Stop 钩子接入即生效；⛔ 不绑定任何单端。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=实测本件头部与 docstring 均无自身版本声明（候选 v 串均属被引文档），⛔编历史；
#   本件此前无任何版本声明（实测头部/docstring 均无 v 号），⛔凭空编历史 ⇒ v0.0 为**登记起点**、不代表历史版本。
__version__ = "v0.0"  # 登记于 2026-12-06

import sys as _sys, os as _os; _SCROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _SCROOT in _sys.path or _sys.path.insert(1, _SCROOT)  # sc-rootfix-20261014 域搬补路
import sys
import os
import re
import json
sys.path.insert(0, os.path.expanduser("[记忆共享中心]/脚本中心"))
import transcript_reader as _tr  # 跨端解析·单一真源（2026-09-23 童灵根治）

FEEDBACK_TYPES = {"这条没用", "漏了X", "采纳"}

# 反馈信号硬词（保守·宁可漏记不可误记）
SIGNAL_PATTERNS = [
    # (类型, 用户消息正则, 说明)
    ("这条没用", r"(这条|这个|这些|刚才).{0,6}(没用|不行|不对|不相关|跑偏)", "检索结果被否定"),
    ("这条没用", r"这条(卡|结果|内容).{0,4}(不要|删掉|去掉)", "检索结果被要求移除"),
    ("漏了X", r"(漏了|少了|缺了|还缺).{0,12}", "检索缺内容（用户指出漏了什么）"),
    ("采纳", r"(就|用|选)(这个|这条|这张|这卡)", "结果被采纳"),
]


def read_transcript(path):
    """读 CC 格式 JSONL transcript → [(role, text)]（与 route_audit 同构）"""
    msgs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            role, content = _tr.locate(d)
            msgs.append((role, _tr.flatten_content(content)))
    return msgs


def detect(msgs):
    """检测最近一轮交互的反馈信号。返回 (task, 类型, 补充词) 或 None。
    取最后一个 user 消息为任务，在其后的 assistant 回复中找信号（回复否定=这条没用）。"""
    if not msgs:
        return None
    # 找最后一则 user 消息（排除系统提醒）
    last_user_idx = None
    for i in range(len(msgs) - 1, -1, -1):
        role, text = msgs[i]
        if role == "user" and text.strip() and not text.startswith("<system-reminder"):
            last_user_idx = i
            break
    if last_user_idx is None:
        return None
    user_text = msgs[last_user_idx][1]
    # 信号检测：优先看用户消息本身（含"漏了X"类），再看其后的 assistant 回复前 500 字（含"这条没用"类）
    after_text = " ".join(t for role, t in msgs[last_user_idx + 1:] if role == "assistant")[:500]
    for ftype, pat, desc in SIGNAL_PATTERNS:
        if re.search(pat, user_text):
            # 漏了X 类需语境确认（防日常误报如"漏了打卡"）：本消息或前一条 user 消息含检索/知识语境
            if ftype == "漏了X":
                prev_task = ""
                for j in range(last_user_idx - 1, -1, -1):
                    if msgs[j][0] == "user" and msgs[j][1].strip() and not msgs[j][1].startswith("<system-reminder"):
                        prev_task = msgs[j][1]
                        break
                ctx = user_text + " " + prev_task
                if not re.search(r"(卡|书|知识|内容|方法|文案|角度|视角|检索|搜索|参考|资料|素材|信息|提示|借势|主角|写作|读书)", ctx):
                    continue
            # task = 最近的非反馈任务（回溯：反馈消息往前找真正的任务）
            task = prev_task if ftype == "漏了X" and prev_task else user_text
            return task[:100], ftype, desc
    # "这条没用"通常出现在下一轮用户消息（看到注入结果后否定）——若本 user 消息是否定反馈，捕获
    if re.search(r"(这条|这个|这些).{0,6}(没用|不行|不对)", user_text):
        return user_text[:100], "这条没用", "检索结果被否定（用户消息内）"
    return None


def record(task, ftype, desc):
    """调 log_kb_feedback.py 记录（复用 P0 通道·单一真源）
    🔴 2026-10-15 sc-companion-fix：原实现只在本件同目录找 log_kb_feedback.py（兄弟文件假设）。
       阶段3 把本件归入 记忆蒸馏/ 域、被委派件仍住引擎域 ⇒ 假设失效：钩子照常打印"已自动记录"
       而委派根本没发生（假绿·stderr 一行警告无人读）。修法＝候选目录逐个探（首个存在者胜），
       全落空则⛔静默、显形报错并回 False；调用方据真值出词，⛔未跑成不说跑成。"""
    _here = os.path.dirname(os.path.abspath(__file__))
    _cands = [_here,
              os.path.join(os.path.expanduser("[记忆共享中心]/脚本中心"), "知识联邦引擎", "scripts"),
              os.path.join(os.path.expanduser("[记忆共享中心]/脚本中心"))]
    script = next((os.path.join(d, "log_kb_feedback.py") for d in _cands
                   if os.path.isfile(os.path.join(d, "log_kb_feedback.py"))), None)
    if script is None:
        print("⛔ log_kb_feedback.py 在三个候选域均不存在：%s ⇒ 本次反馈未落账" % _cands,
              file=sys.stderr)
        return False
    import subprocess
    p = subprocess.run([sys.executable, script, task, "自动检测", ftype],
                       capture_output=True, timeout=15, text=True)
    if p.returncode != 0:
        print("⛔ log_kb_feedback.py rc=%d（反馈未落账）：%s"
              % (p.returncode, (p.stderr or p.stdout).strip()[:160]), file=sys.stderr)
        return False
    return True


def self_test():
    import tempfile
    chk = []  # 分母由实跑计数派生（守卫编写规范 §3.0·5 配套纪律·⛔写死数字）
    # 用例1：用户说"这条没用" → 检测命中 这条没用
    t1 = tempfile.mktemp(suffix=".jsonl")
    with open(t1, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "写碎碎念文案"}]}}) + "\n")
        f.write(json.dumps({"role": "assistant", "message": {"content": [{"type": "text", "text": "这是三张卡..."}]}}) + "\n")
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "这条没用，换别的"}]}}) + "\n")
    r1 = detect(read_transcript(t1))
    ok1 = r1 and r1[1] == "这条没用"
    # 用例2：用户说"漏了借势" → 检测命中 漏了X
    t2 = tempfile.mktemp(suffix=".jsonl")
    with open(t2, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "写碎碎念文案"}]}}) + "\n")
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "漏了借势和主角"}]}}) + "\n")
    r2 = detect(read_transcript(t2))
    ok2 = r2 and r2[1] == "漏了X"
    # 用例3：普通对话（无反馈信号）→ 不检测
    t3 = tempfile.mktemp(suffix=".jsonl")
    with open(t3, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "今天天气不错"}]}}) + "\n")
        f.write(json.dumps({"role": "assistant", "message": {"content": [{"type": "text", "text": "是的，天气很好"}]}}) + "\n")
    r3 = detect(read_transcript(t3))
    ok3 = r3 is None
    print(f"用例1 这条没用检测: {'✅' if ok1 else '❌'} {r1}")
    print(f"用例2 漏了X检测: {'✅' if ok2 else '❌'} {r2}")
    print(f"用例3 普通对话不误报: {'✅' if ok3 else '❌'} {r3}")
    chk.append(("用例1 这条没用检测", bool(ok1)))
    chk.append(("用例2 漏了X检测", bool(ok2)))
    chk.append(("用例3 普通对话不误报", bool(ok3)))
    # 用例4 E2E 真跑入口（2026-12-06 批 A 补·守卫编写规范 §3.0·5）：
    #   用例1–3 直调 detect(read_transcript(...)) 内部函数，测不到 __main__ 的四条腿：
    #   stdin 读取 → transcript_path 取键 → 命中后 record() 委派 → exit 0 恒放行。
    #   本用例按链上真实形态起子进程（stop_chain_manifest #5：python3 本件 + stdin Stop 载荷），
    #   造真 transcript（含 assistant 正文，§六 P1 教训：假载荷会把"没落账"误判成"落点改错"）。
    #   落账隔离用 log_kb_feedback.py 自带的 KB_FEEDBACK_LOG env（该件文档明写的隔离通道），
    #   ⛔不污染真实 feedback_log.jsonl（MAB 训练数据）。
    # 用例5 MUT 突变验牙（§3.9 出厂红线）：把入口的 stdin 读取腿改坏、现取活体源码写成
    #   临时突变副本（⛔不改本体·⛔不存陈旧副本），用同一把尺子跑它，断言必红；
    #   锚点未命中同样判红（⛔静默跳过=假绿）。
    e4 = e5 = False
    m4 = m5 = "未执行"
    try:
        import subprocess as _sp

        def _entry_run(entry, tp_path, fblog_path):
            _pl = json.dumps({"hook_event_name": "Stop", "session_id": "fd-e2e",
                              "transcript_path": tp_path}, ensure_ascii=False)
            _r = _sp.run([sys.executable, entry], input=_pl,
                         capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, KB_FEEDBACK_LOG=fblog_path,
                                  TRANSCRIPT_EVENT_LOG=fblog_path + ".events.jsonl"))
            _rows = []
            if os.path.isfile(fblog_path):
                _rows = [json.loads(x) for x in open(fblog_path, encoding="utf-8").read().splitlines() if x.strip()]
            return dict(rc=_r.returncode, out=_r.stdout or "", rows=_rows)

        def _hit(d):
            return bool(d["rc"] == 0
                        and "📝 反馈信号已自动记录" in d["out"]
                        and "type=这条没用" in d["out"]
                        and len(d["rows"]) == 1 and d["rows"][0].get("type") == "这条没用"
                        and d["rows"][0].get("result") == "自动检测"
                        and "#C207" in (d["rows"][0].get("task") or ""))
        with tempfile.TemporaryDirectory(prefix="fd_e2e_") as d:
            tp = os.path.join(d, "transcript.jsonl")
            with open(tp, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "user", "message": {"content": [
                    {"type": "text", "text": "写碎碎念文案，要有画面感"}]}}, ensure_ascii=False) + "\n")
                f.write(json.dumps({"type": "assistant", "message": {"content": [
                    {"type": "text", "text": "给你三张卡：#C101 时间块 / #C207 精力潮汐 / #C330 微习惯"}]}},
                    ensure_ascii=False) + "\n")
                f.write(json.dumps({"type": "user", "message": {"content": [
                    {"type": "text", "text": "#C207 这条没用，换别的"}]}}, ensure_ascii=False) + "\n")
            g = _entry_run(os.path.abspath(__file__), tp, os.path.join(d, "feedback_log.jsonl"))
            e4 = _hit(g)
            m4 = "rc=%s 上屏=%s 落账=%d行 %s" % (
                g["rc"], "📝 反馈信号已自动记录" in g["out"], len(g["rows"]),
                [(x.get("type"), x.get("result")) for x in g["rows"]])
            _src = open(os.path.abspath(__file__), encoding="utf-8").read()
            _anchor = "raw = sys.stdin.read" + "()"
            if _src.count(_anchor) != 1:
                m5 = "锚点未命中(count=%d)" % _src.count(_anchor)
            else:
                _mp = os.path.join(d, "mutant_entry.py")
                open(_mp, "w", encoding="utf-8").write(_src.replace(_anchor, "raw = " + '""'))
                gm = _entry_run(_mp, tp, os.path.join(d, "feedback_log_mut.jsonl"))
                e5 = not _hit(gm)
                m5 = "突变体 rc=%s 上屏=%s 落账=%d行 → %s" % (
                    gm["rc"], "📝 反馈信号已自动记录" in gm["out"], len(gm["rows"]),
                    "红（有牙）" if e5 else "绿（无牙·断言空转）")
    except Exception as e:
        m4 = m5 = "异常 %r" % (e,)
    print(f"用例4 E2E 真跑入口(stdin→transcript→委派落账): {'✅' if e4 else '❌'} {m4}")
    chk.append(("用例4 E2E 真跑入口(stdin→transcript→委派落账)", e4))
    print(f"用例5 MUT 突变验牙(stdin读取腿改坏→用例4必红): {'✅' if e5 else '❌'} {m5}")
    chk.append(("用例5 MUT 突变验牙(stdin读取腿改坏→用例4必红)", e5))
    print("MUT:OK" if e5 else "MUT:FAIL")
    n_total = len(chk)
    n_ok = sum(1 for _, p in chk if p)
    print("SELFTEST:%s %d/%d" % ("OK" if n_ok == n_total else "FAIL", n_ok, n_total))
    return 0 if n_ok == n_total else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        tp = payload.get("transcript_path")
    except (json.JSONDecodeError, ValueError):
        tp = None
    if not tp and len(sys.argv) > 2 and sys.argv[1] == "--transcript":
        tp = sys.argv[2]
    if not tp or not os.path.isfile(tp):
        sys.exit(0)  # 失败放行
    try:
        msgs = read_transcript(tp)
        hit = detect(msgs)
        if hit:
            task, ftype, desc = hit
            _ok = record(task, ftype, desc)
            print(f"📝 反馈信号已自动记录: task={task[:30]}... type={ftype} ({desc})" if _ok
                  else f"🔴 反馈信号已检出但**未落账**（见 stderr）: task={task[:30]}... type={ftype}")
        sys.exit(0)
    except Exception:
        sys.exit(0)  # 任何异常放行
