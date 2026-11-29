#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# TRUTH_OF: 脚本中心/守卫/qodercn_rule_visibility_guard.py
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§四|board=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/03-进度看板.md
# version: v1.4.0（2026-11-28·Qoder CN·事后补发根治）：Stop 格式警察退役，`--deliver` 改为静默离线审计；只记 JSONL，不 alert、不 exit2、不要求下一回合补发。生成前汇总由 rule_fragment_inject 确定性产出。
"""qodercn_rule_visibility_guard.py — Qoder CN 命中规则回复可见性离线审计器。

职责：离线复算本轮用户输入命中了哪些铁律，记录末条助手回复的显形状态。
⛔不再作为 Stop 钩子挂载，⛔不产生用户可见告警，⛔不要求下一回合补发。
`--deliver` 仅为兼容旧命令保留，行为等同静默审计；任何异常 exit 0。

判据单一真源：复用 rule_fragment_inject._match_triggers + rule_triggers_loader，
⛔不在本件维护第二份触发词表。

用法：
  python3 qodercn_rule_visibility_guard.py --deliver   # 兼容别名·静默审计
  python3 qodercn_rule_visibility_guard.py --json      # 人工离线查看
  python3 qodercn_rule_visibility_guard.py --self-test
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

SC_ROOT = os.path.expanduser("[记忆共享中心]/脚本中心")
for _p in (SC_ROOT, os.path.join(SC_ROOT, "记忆蒸馏")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import hook_protocol as _hp
except Exception:
    _hp = None
try:
    import transcript_reader as _tr
except Exception:
    _tr = None
try:
    from rule_triggers_loader import load_triggers
    from rule_fragment_inject import _match_triggers, MAX_INJECT
except Exception:
    load_triggers = None
    _match_triggers = None

SECTION_RE = re.compile(
    r"【命中规则】[ \t]*[:：]?[ \t]*\r?\n?(.*?)(?=\r?\n【|\r?\n## |\Z)",
    re.S,
)
AUDIT_PATH = os.path.join(SC_ROOT, "logs", "runtime", "qodercn_rule_visibility_audit.jsonl")


def _read_stdin():
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def _is_meta_user_text(text):
    s = str(text or "").strip()
    return (not s or (_hp and _hp.is_hook_alert(s))
            or s.startswith("Base directory for this skill:")
            or s.startswith("This session is being continued"))


def _last_exchange(messages):
    user_prompt = ""
    assistant_text = ""
    last_assistant_idx = -1
    for i, (role, text) in enumerate(messages):
        if role == "assistant" and text.strip():
            assistant_text = text.strip()
            last_assistant_idx = i
    if last_assistant_idx >= 0:
        for i in range(last_assistant_idx - 1, -1, -1):
            role, text = messages[i]
            if role == "user" and not _is_meta_user_text(text):
                user_prompt = text.strip()
                break
    return user_prompt, assistant_text


def _parse_ts(value):
    if not value:
        return None
    try:
        s = str(value).strip().replace("Z", "+00:00")
        dt = _dt.datetime.fromisoformat(s)
        if dt.tzinfo:
            dt = dt.astimezone().replace(tzinfo=None)
        return dt
    except Exception:
        return None


def _latest_real_user_ts(transcript_path):
    if not transcript_path or not os.path.isfile(transcript_path):
        return None
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return None
    for line in reversed(lines):
        try:
            o = json.loads(line)
        except Exception:
            continue
        m = o.get("message") or o
        if (m.get("role") or o.get("type")) != "user":
            continue
        c = m.get("content", "")
        if isinstance(c, list):
            c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
        if (not str(c).strip() or _is_meta_user_text(c)):
            continue
        return _parse_ts(o.get("timestamp"))
    return None


def _latest_kb_hits(transcript_path):
    """取本轮 kb_inject_prompt 真注入的 Top-3；无回执返回 []。"""
    user_ts = _latest_real_user_ts(transcript_path)
    if user_ts is None:
        return []
    ledger = os.path.join(SC_ROOT, "logs", "runtime", "hook_protocol_ledger.jsonl")
    trail = os.path.join(SC_ROOT, "知识联邦引擎", "logs", "kb_query_trail.jsonl")
    hook_ts = None
    try:
        with open(ledger, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return []
    for line in reversed(lines):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("script") != "kb_inject_prompt.py" or not o.get("bytes"):
            continue
        ts = _parse_ts(o.get("ts"))
        if ts and user_ts - _dt.timedelta(seconds=5) <= ts <= user_ts + _dt.timedelta(minutes=10):
            hook_ts = ts
            break
    if hook_ts is None:
        return []
    try:
        with open(trail, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return []
    for line in reversed(lines):
        try:
            o = json.loads(line)
        except Exception:
            continue
        ts = _parse_ts(o.get("ts"))
        if ts and abs((ts - hook_ts).total_seconds()) <= 10 and o.get("hits"):
            return o.get("hits", [])[:3]
    return []


def _hit_displayed(hit, text):
    raw = (str(hit.get("path", "")) + " " + str(hit.get("title", "")))
    ids = re.findall(r"[SCK]\d{3,}|C-\d{3,}", raw)
    if any(i in text for i in ids):
        return True
    title = str(hit.get("title", "")).strip()
    return bool(title and (title in text or (len(title) >= 12 and title[:12] in text)))


def _triggered_rules(prompt, triggers):
    if not prompt or not triggers or _match_triggers is None:
        return []
    try:
        return _match_triggers(prompt, triggers)[:MAX_INJECT]
    except Exception:
        return []


def _extract_section(text):
    m = SECTION_RE.search(text or "")
    return m.group(1).strip() if m else ""


def check(user_prompt, assistant_text, triggers, kb_hits=None):
    """返回 (ok, reason, triggered)。reason 供告警与台账使用。"""
    if _hp is not None and _hp.is_hook_alert(user_prompt):
        return True, "hook_alert_continuation", []
    if not user_prompt or not assistant_text:
        return False, "input_missing", []
    if not triggers:
        return False, "triggers_empty", []
    if _match_triggers is None:
        return False, "matcher_unavailable", []
    triggered = _triggered_rules(user_prompt, triggers)
    if not triggered:
        return True, "no_rule_triggered", []
    section = _extract_section(assistant_text)
    if not section:
        return False, "missing_section", triggered
    missing = [t for t in triggered
               if ("铁律-%s" % str(t.get("id", "")).zfill(3)) not in section]
    if missing:
        return False, "incomplete_section", triggered
    body = re.sub(r"(?m)^【命中规则】.*(?:\n|$)", "", assistant_text, count=1)
    if len(body) >= 200 and not re.search(r"（铁律-\d{3}）", body):
        return False, "rule_not_displayed_inline", triggered
    if kb_hits and "未采用" not in assistant_text:
        if not any(_hit_displayed(h, assistant_text) for h in kb_hits):
            return False, "knowledge_not_displayed", triggered
    return True, "ok", triggered


def _format_triggered(triggered):
    parts = []
    for t in triggered[:3]:
        parts.append("铁律-%s %s" % (str(t.get("id", "")).zfill(3), t.get("name", "")))
    return "；".join(parts)


def _audit_message(reason, triggered):
    names = _format_triggered(triggered)
    if reason == "input_missing":
        return "无法读取本轮用户输入或末条助手回复，规则可见性审计未执行。"
    if reason == "triggers_empty":
        return "规则触发判据为空，规则可见性审计未执行。"
    if reason == "matcher_unavailable":
        return "规则匹配器不可用，规则可见性审计未执行。"
    if reason == "missing_section":
        return "本轮用户输入命中规则（%s），末条回复缺少 `【命中规则】` 段。" % names
    if reason == "rule_not_displayed_inline":
        return "本轮命中规则（%s），正文未出现 `（铁律-XXX）` 使用点标记。" % names
    if reason == "knowledge_not_displayed":
        return "知识联邦本轮已注入 Top-3 锚点，末条回复未展示锚点或未采用声明。"
    return "本轮用户输入命中规则（%s），末条回复的 `【命中规则】` 段未列全。" % names


def _record_audit(reason, triggered, kb_hits=None, detail=""):
    """append-only 离线审计；失败静默，绝不污染对话通道。"""
    row = {
        "ts": _dt.datetime.now().isoformat(timespec="seconds"),
        "ok": reason == "ok",
        "reason": reason,
        "triggered": [{"id": t.get("id"), "name": t.get("name")} for t in triggered],
        "kb_hits": [h.get("title", "") for h in (kb_hits or [])],
        "detail": detail,
    }
    try:
        os.makedirs(os.path.dirname(AUDIT_PATH), exist_ok=True)
        with open(AUDIT_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _load_real_triggers():
    if load_triggers is None:
        return [], "trigger_loader_unavailable"
    try:
        return load_triggers(), ""
    except Exception as exc:
        return [], "%s: %s" % (type(exc).__name__, exc)


def self_test():
    triggers = [
        {"id": "001", "name": "先看清，再动手", "match": ["修改规则"]},
        {"id": "002", "name": "实事求是", "match": ["数字"]},
    ]
    ok = fail = 0

    def case(name, cond):
        nonlocal ok, fail
        print(("  ✅ " if cond else "  ❌ ") + name)
        ok += 1 if cond else 0
        fail += 0 if cond else 1

    case("T1 未命中规则不要求展示",
         check("你好", "你好", triggers)[:2] == (True, "no_rule_triggered"))
    case("T2 命中且展示完整",
         check("修改规则", "【命中规则】铁律-001 先看清，再动手", triggers)[:2] == (True, "ok"))
    case("T3 命中但缺段必报",
         check("修改规则", "我直接改了", triggers)[:2] == (False, "missing_section"))
    case("T4 命中但段不完整必报",
         check("修改规则并核对数字", "【命中规则】铁律-001 先看清，再动手", triggers)[:2]
         == (False, "incomplete_section"))
    case("T5 多规则全部展示通过",
         check("修改规则并核对数字", "【命中规则】铁律-001 先看清，再动手；铁律-002 实事求是", triggers)[:2]
         == (True, "ok"))
    case("T6 空回复必报",
         check("修改规则", "", triggers)[:2] == (False, "input_missing"))
    case("T7 错误编号不算展示",
         check("修改规则", "【命中规则】铁律-099 其他", triggers)[:2]
         == (False, "incomplete_section"))
    case("T8 标题后换行可识别",
         check("修改规则", "【命中规则】\n铁律-001 先看清，再动手\n正文", triggers)[:2]
         == (True, "ok"))
    case("T9 输入或回复缺失必报",
         check("", "", triggers)[:2] == (False, "input_missing"))
    case("T10 触发判据为空必报",
         check("修改规则", "回复", [])[:2] == (False, "triggers_empty"))
    global _match_triggers
    _saved_matcher = _match_triggers
    try:
        _match_triggers = None
        case("T11 匹配器不可用必报",
             check("修改规则", "回复", triggers)[:2] == (False, "matcher_unavailable"))
    finally:
        _match_triggers = _saved_matcher
    case("T12 失败原因均有可审计说明",
         all(_audit_message(r, triggers) for r in
             ("input_missing", "triggers_empty", "matcher_unavailable", "missing_section", "incomplete_section")))
    case("T13 钩子告警续轮不重复重算规则",
         check("[规则可见性·abc] 漏列规则", "已补齐", triggers)[:2] == (True, "hook_alert_continuation"))
    long_body = "【命中规则】铁律-001 先看清，再动手\n" + "正文" * 120
    case("T14 长回复缺使用点规则标记必报",
         check("修改规则", long_body, triggers)[:2] == (False, "rule_not_displayed_inline"))
    case("T15 长回复有使用点规则标记通过",
         check("修改规则", long_body + "（铁律-001）", triggers)[:2] == (True, "ok"))
    kb = [{"path": "/x/立场卡#S123-测试卡.md", "title": "立场卡#S123-测试卡"}]
    case("T16 知识已注入但未展示必报",
         check("修改规则", long_body + "（铁律-001）", triggers, kb)[:2] == (False, "knowledge_not_displayed"))
    case("T17 知识锚点在使用点展示通过",
         check("修改规则", long_body + "（铁律-001）\n「#S123·测试卡」\n用在本步。", triggers, kb)[:2] == (True, "ok"))
    case("T18 明确未采用知识卡通过",
         check("修改规则", long_body + "（铁律-001）\n未采用本轮知识卡。", triggers, kb)[:2] == (True, "ok"))

    class _FakeHP:
        alerted = False
        def is_hook_alert(self, _text):
            return False
        def alert(self, *args, **kwargs):
            self.alerted = True
            return 2

    global _hp, _load_real_triggers, _latest_kb_hits, _read_stdin, _tr, sys
    _saved = (_hp, _load_real_triggers, _latest_kb_hits, _read_stdin, _tr, sys.argv)
    fake_hp = _FakeHP()
    try:
        _hp = fake_hp
        _load_real_triggers = lambda: (triggers, "")
        _latest_kb_hits = lambda _path: []
        _read_stdin = lambda: {"last_assistant_message": "我直接改了"}
        _tr = None
        sys.argv = ["qodercn_rule_visibility_guard.py", "--deliver"]
        rc = main()
        case("T19 --deliver 只记离线审计不产生跨回合告警", rc == 0 and not fake_hp.alerted)
    finally:
        (_hp, _load_real_triggers, _latest_kb_hits, _read_stdin, _tr, sys.argv) = _saved

    case("T20 上下文压缩摘要不得冒充本轮用户输入",
         _last_exchange([
             ("user", "原始提示：查看安装包状态"),
             ("user", "This session is being continued from a previous conversation that ran out of context."),
             ("assistant", "安装包状态已确认"),
         ])[0] == "原始提示：查看安装包状态")

    print("自测结果：%d 通过 / %d 失败" % (ok, fail))
    return 0 if fail == 0 else 1


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--deliver", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("-h", "--help", action="store_true")
    args = ap.parse_args()
    if args.help:
        print(__doc__)
        return 0
    if args.self_test:
        return self_test()

    payload = _read_stdin()
    assistant_text = str(payload.get("last_assistant_message") or "").strip()
    transcript_path = payload.get("transcript_path") or payload.get("transcript") or ""
    messages = []
    if _tr is not None and transcript_path:
        try:
            messages = _tr.iter_messages(transcript_path)
        except Exception:
            messages = []
    user_prompt, parsed_assistant = _last_exchange(messages)
    if not assistant_text:
        assistant_text = parsed_assistant

    triggers, load_err = _load_real_triggers()
    if load_err:
        _record_audit("trigger_load_failed", [], detail=load_err)
        return 0
    kb_hits = _latest_kb_hits(transcript_path)
    ok, reason, triggered = check(user_prompt, assistant_text, triggers, kb_hits)
    if args.json:
        print(json.dumps({
            "ok": ok,
            "reason": reason,
            "triggered": [{"id": t.get("id"), "name": t.get("name")} for t in triggered],
            "kb_hits": [h.get("title", "") for h in kb_hits],
        }, ensure_ascii=False))
    _record_audit(reason, triggered, kb_hits, _audit_message(reason, triggered))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        _record_audit("exception", [], detail="%s: %s" % (type(exc).__name__, exc))
        sys.exit(0)
