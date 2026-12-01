#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kb_query_trail.py — 单次查询完整命中路径观测器（C1·OpenViking 借鉴落地·2026-09-07）

OpenViking 借鉴 L3 深评（键 20260907_203041）唯一过闸项 C1 的落地组件：
「单次查询完整命中路径审计/回放」——每次知识激活记录：任务 → 意图桶 → 召回卡
（src/title/score/matched 命中词，含 ⚡语义#N 纯向量标记）→ 候选总数 → 时间。

设计约束：
- ⛔ 不修改 search_kb.py 一行（单一真源零回归——eval 24/24 由 eval_search_kb 直调 search 保障）。
- 观测点 = kb_inject_prompt.py 的 _inject() 成功路径（真实 UserPromptSubmit 流量汇聚：
  快通道 kb_serve 或回退本地冷跑，两者都产出 (scores, buckets)）。
- 消费端（Agent B 修正①·防"并入即消解"）：v1.6 语义路由质变立项时读本 jsonl 做
  路由质量分析（哪桶召回差/纯向量占比/matched 词分布），驱动 route_table 关键词调优
  + MAB 自进化。本文件=观测层实体，消费对接在 v1.6。
- 仅 stdlib 依赖（json/os/time/datetime）——kb_inject_prompt 快通道 import 零开销。

用法:
  python3 kb_query_trail.py --tail N        # 看最近 N 条查询链路
  python3 kb_query_trail.py --replay "串"    # 回放含该串 task/ts 的查询链路
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import json
import os
import sys
import time
from datetime import datetime

# Windows 控制台守卫（V9·包内判据）：cp1252/cp936 控制台下中文/emoji print 必崩
try:
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
# logs 目录在引擎根（知识联邦引擎/logs/），非 scripts/logs/——与 kb_degrade.jsonl 同位
ENGINE_ROOT = os.path.dirname(BASE)
TRAIL_LOG = os.path.join(ENGINE_ROOT, "logs", "kb_query_trail.jsonl")


def _host():
    """写入端归因（2026-11-06 任务卡「卡片系统真消费机制」开口项③·你批"✓"）。

    病根：本库多端共写且**无端字段** ⇒ 任何"本端真实场景"统计只能靠 task 文本+时刻
    反推 join（本端实测：精确键 join 仅覆盖本端真实轮的 8.9%），端归因不可靠=
    M1 基线分母不可闭合。
    判据：唯一真源=宿主钩子行的 `KB_HOST` 环境变量；⛔不猜（不查 cwd/父进程/配置目录，
    那会把兄弟端的行冒充成本端的）。未设 → "?"（与 audit_search_kb._host_of 同一
    unknown 记号，⛔另造一套）。老行无该字段=修复前存量，读方按缺失即未归因处理。
    各端要可归因就在自己的 hook 行加 `env KB_HOST=<端名>`（本端已于
    ~/.qoder/settings.json 的 kb_inject_prompt 行加 `KB_HOST=qoder`）。
    """
    return (os.environ.get("KB_HOST") or "?").strip() or "?"


def _session_key():
    """稳定会话键：宿主 session_id 优先，IPC UUID 兜底；双空返回空串。"""
    for key in ("CODEBUDDY_SESSION_ID", "BULUOTUO_SESSION_ID", "TSL_ROUND_SESSION",
                "SESSION_ID", "CONVERSATION_ID", "ANTIGRAVITY_CONVERSATION_ID"):
        value = (os.environ.get(key) or "").strip()
        if value:
            return value
    seg = os.path.basename(os.environ.get("SANDBOX_CENTER_IPC_ADDRESS", "").split(".sock")[0]).split("-")
    return seg[-2] if len(seg) >= 2 and len(seg[-2]) >= 16 else ""


def _serialize_hit(item):
    """统一快通道/本地冷跑的 scores 元素 → dict。元素形态:
    - 本地冷跑: (s, p, d, matched)  d 含 src/title/summary
    - 快通道:   (score, path, {src,title,summary}, matched)
    两者结构同构（score/path/doc/summary/matched），兼容处理。"""
    try:
        s, p, d, matched = item
    except Exception:
        return None
    if isinstance(d, dict):
        src = d.get("src", "")
        title = d.get("title", "")
        summary = d.get("summary", "")[:60]
    else:
        src = title = summary = ""
    return {"score": round(float(s), 4), "path": p,
            "src": src, "title": title, "summary": summary,
            "matched": (matched or [])[:8]}


def append_trail(task, scores, buckets, source="inject", nat=None):
    """记录一次查询的完整命中路径。失败静默（观测层不阻断检索主流程·对齐 _log_degrade）。
    buckets 形态兼容: kb_inject 本地冷跑传 [桶名,...] 列表; 快通道传 resp.get('buckets') 同列表。"""
    try:
        # v0.3.15 配套（批4-W2①·conv 按工具调用轮换过细的补主键）：SANDBOX_CENTER_IPC_ADDRESS
        #   内嵌会话级 UUID（实测 08:38→09:09 同值=跨 Bash 调用稳定）→ sbx=会话归属主键。
        _sbx_seg = os.path.basename(os.environ.get("SANDBOX_CENTER_IPC_ADDRESS", "").split(".sock")[0]).split("-")
        rec = {
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "task": task[:200],
            "buckets": list(buckets) if buckets else [],
            "n_candidates": len(scores),
            "source": source,
            "host": _host(),   # 端归因（2026-11-06 开口项③·见 _host() docstring·未设="?"）
            # v0.3.15 会话归属（批4-W2①·2026-11-10）：conv=回合键（按调用轮换）＋sbx=会话键（稳定），
            #   tsl_verify L7-3 据此分「本回合/他方」，治「台账有行≠本回合实跑」假绿。缺省空串=老行兼容。
            "conv": os.environ.get("CODEBUDDY_CONVERSATION_MESSAGE_ID", ""),
            "sbx": (_sbx_seg[-2] if len(_sbx_seg) >= 2 and len(_sbx_seg[-2]) >= 16 else ""),
            "session": _session_key(),
            "hits": [h for h in (_serialize_hit(x) for x in scores[:10]) if h],
            **({"nat_rank": nat} if nat else {}),  # A4 2026-10-17 强插卡自然名次(缺省=无插位,老行格式兼容)
        }
        with open(TRAIL_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return True
    except Exception:
        return False


def _tail(n=5):
    if not os.path.isfile(TRAIL_LOG):
        print("trail 日志尚不存在（尚无查询被记录）")
        return
    lines = open(TRAIL_LOG, encoding="utf-8").read().splitlines()
    for line in lines[-n:]:
        try:
            d = json.loads(line)
        except Exception:
            continue
        print("─" * 60)
        print(f"[{d.get('ts')}] 桶={','.join(d.get('buckets') or [])} | 候选={d.get('n_candidates')} | 源={d.get('source')}")
        print(f"任务: {d.get('task')}")
        for h in (d.get("hits") or [])[:3]:
            print(f"  · {h.get('score')} | {h.get('src')} | {h.get('title')}")
            print(f"    命中: {', '.join(h.get('matched') or [])[:80]}")


def _replay(needle):
    if not os.path.isfile(TRAIL_LOG):
        print("trail 日志尚不存在")
        return
    found = 0
    for line in open(TRAIL_LOG, encoding="utf-8"):
        if needle not in line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        found += 1
        print("═" * 60)
        print(f"任务: {d.get('task')}")
        print(f"时间: {d.get('ts')} | 意图桶: {', '.join(d.get('buckets') or [])} | 候选: {d.get('n_candidates')} | 源: {d.get('source')}")
        for h in (d.get("hits") or []):
            print(f"[{h.get('score')}] {h.get('src')} | {h.get('title')}")
            print(f"    命中词: {', '.join(h.get('matched') or [])[:100]}")
    print(f"\n共回放 {found} 条")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--tail":
        _tail(int(args[1]) if len(args) > 1 else 5)
    elif args and args[0] == "--replay" and len(args) > 1:
        _replay(args[1])
    else:
        print(__doc__)
        print("用法见上。观测自动生效于 kb_inject_prompt 知识激活路径。")


if __name__ == "__main__":
    main()
