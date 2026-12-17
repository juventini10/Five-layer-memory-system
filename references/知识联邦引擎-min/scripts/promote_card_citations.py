#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
promote_card_citations.py — 引用台账全自动闭环引擎（愿景①全自动化 · 严格会话级防虚报）

职责：
  1. 自动调用 scan_card_citations.py 补齐「依据链引用」（消除 11-16 起因无定时入口导致的断档）。
  2. 读取 .judgment_shift_events.jsonl（由全端 Stop 钩子 record_card_trigger.py 从
     【📇 本轮真改判断的卡】提取），核验【当前会话真实产出物绑定】（#C0143/#C0087）：
       - 条件 A：本会话 transcript 内有真实非测试/非临时文件写改工具调用（has_write_tool），或
       - 条件 B：当日 系统日志_YYYY-MM-DD.md 存在明确绑定【本会话】的非测试正式条目——
         B1 条目原文显式点名本会话 id 片段（sess8 ≥ 6 位）；或
         B2 条目 `- **seal**：<8位令牌>` 匹配本会话 assistant 实际中继的 `syslog_seals`。
         ⛔ 严禁以「同端同日」「时间窗接近（±Δm）」或「脱离会话的裸卡号」跨会话背书
         （代理信号≠会话因果同一性：实证 qoder-desktop 10:08 零产出轮在 10:31 同端另窗写入日志后
          仍会命中 ±180 分钟窗被误放行）。
     满足 A 或 B 且非测试/探针会话 → 按「使用声明 · 任务执行引用」幂等追加到 引用台账.md。
     A/B 均假 → 追加到 .citation_candidate_events.jsonl（候选账·与事件账同目录·显形可追溯），
     保留在 触发台账.md，⛔不注入 L3/L4、⛔不静默丢弃（守 #076/#C0143 防虚报闸）。
  3. 有新引用入账（或指定 --derive）时，串联运行 derive_reading_status.py + sync_card_frontmatter.py，
     让 L2→L3、机制/方法层 L3→L4、价值层 L3 提名自动派生且写回卡片与 INDEX.md。

用法：
  python3 promote_card_citations.py                     # 全量闭环（依据链 + 改判事件 + 派生）
  python3 promote_card_citations.py --date 2026-12-14     # 仅处理指定日期改判事件（日志监听快通道）
  python3 promote_card_citations.py --dry-run             # 只预览，不写盘
  python3 promote_card_citations.py --self-test           # 隔离沙箱自测（含跨会话/近窗负例与seal强绑定）
"""
# 版本：v1.2 (2026-12-14·Antigravity)——第一性原理根治防虚报闸代理信号漏洞：
#   废除 v1.1 的 ±JUDGMENT_WINDOW_MIN 时间窗代理与 B1 裸卡号匹配（实测 10:08 零产出轮因另窗 10:31 落日志
#   仍落入 23m<=180m 窗被放行）；收紧为严格会话同一性证明（has_write_tool / sess8 / 本会话中继 seal8），
#   并用 (card, date, sess8) 合并多轮事件支持先论后做跨轮升级。保留 v1.1 候选账显形机制。
# 前版：v1.1 (2026-12-14·Qoder Desktop)——commit e631c895f。
#   ⚠ 随动待补：引擎编写规范.md §四 仍记 v1.0，安装包 references/知识联邦引擎-min 镜像未同步
#     （二者由 Antigravity 在批，不代改）。
# Win console UTF-8 guard
try:
    import sys as _v9sys
    _v9sys.stdout.reconfigure(encoding="utf-8")
    _v9sys.stderr.reconfigure(encoding="utf-8")
    _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    import fcntl as _fcntl
except ImportError:
    _fcntl = None
    try:
        import msvcrt as _msvcrt
    except ImportError:
        _msvcrt = None
else:
    _msvcrt = None

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _paths import INSTALLED, AILIB_DIR, SYSLOG_DIR

_TEST_SESSION_MARKERS = ("selftest", "hookargs-probe", "e2e-sid", "test-session", "probe")
_CARD_RE = re.compile(r"^#(?:S\d{3,4}|K\d{3,4}|C-?\d{2,4}|Y\d{3,4}|Z\d{4})$")
_SESS_TAG_RE = re.compile(r"\[[^\]]*?\s·\s([A-Za-z0-9_-]{6,16})\]")


def _ailib_dir():
    return os.environ.get("KB_AILIB_ROOT") or AILIB_DIR


def _syslog_dir():
    return os.environ.get("SYSLOG_DIR_OVERRIDE") or SYSLOG_DIR


def _events_path(ailib):
    return os.environ.get("JUDGMENT_SHIFT_EVENTS") or os.path.join(ailib, ".judgment_shift_events.jsonl")


def _ledger_path(ailib):
    return os.environ.get("CITATION_LEDGER") or os.path.join(ailib, "引用台账.md")


def _candidate_path(ailib):
    return os.environ.get("CITATION_CANDIDATES") or os.path.join(ailib, ".citation_candidate_events.jsonl")


def _parse_syslog_entries(log_dir, date_str):
    """解析系统日志_YYYY-MM-DD.md 为条目列表 [{header, tool, files, conclusion, seal, raw}]。"""
    if not log_dir or not date_str:
        return []
    p = os.path.join(log_dir, f"系统日志_{date_str}.md")
    if not os.path.isfile(p):
        return []
    try:
        text = open(p, encoding="utf-8", errors="replace").read()
    except Exception:
        return []
    blocks = re.split(r"(?=^###\s+)", text, flags=re.M)
    entries = []
    for blk in blocks:
        blk = blk.strip()
        if not blk.startswith("### "):
            continue
        lines = blk.splitlines()
        header = lines[0]
        if any(x in header.lower() for x in ("selftest", "自测探针", "测试条目")):
            continue
        tool, files, conclusion, seal = "", "", "", ""
        for ln in lines[1:]:
            if ln.startswith("- **工具**："):
                tool = ln.split("：", 1)[-1].strip()
            elif ln.startswith("- **涉及文件**："):
                files = ln.split("：", 1)[-1].strip()
            elif ln.startswith("- **结论**："):
                conclusion = ln.split("：", 1)[-1].strip()
            elif ln.startswith("- **seal**："):
                cand_seal = ln.split("：", 1)[-1].strip().lower()
                if re.fullmatch(r"[0-9a-f]{8}", cand_seal):
                    seal = cand_seal
        if not files and not conclusion:
            continue
        # 仅涉及系统日志自身且无具体结论的纯心跳不作产出物背书
        low_files = files.lower()
        if low_files and all(s in low_files for s in ("系统日志_",)) and not conclusion:
            continue
        entries.append({
            "header": header,
            "tool": tool.lower(),
            "files": files,
            "conclusion": conclusion,
            "seal": seal,
            "raw": blk,
        })
    return entries


def _match_syslog_deliverable(ev, syslog_entries):
    """严格核验当日系统日志中是否存在绑定【本会话】的真实产出物条目（#C0143/#C0087）。

    只认可两条严格会话同一性证明：
      B1：条目原文显式包含本会话 sess8（>=6 位）标识；
      B2：条目 `- **seal**：<8位>` 匹配本会话 assistant 实际中继的流程完成令牌 `syslog_seals`。
    ⛔ 禁止以时间窗、同端同日或脱离会话的裸卡号跨会话背书。
    """
    if not syslog_entries:
        return ""
    sess8 = str(ev.get("session") or "")[:8]
    ev_seals = {
        str(s).strip().lower()
        for s in (ev.get("syslog_seals") or [])
        if re.fullmatch(r"[0-9a-f]{8}", str(s).strip().lower())
    }
    for ent in syslog_entries:
        raw = ent["raw"]
        if sess8 and len(sess8) >= 6 and sess8 in raw:
            return f"系统日志:{ent['header'][:40]}"
        ent_seal = str(ent.get("seal") or "").lower()
        if ent_seal and ent_seal in ev_seals:
            return f"系统日志seal:{ent_seal}"
    return ""


def _load_existing_citation_keys(ledger_file):
    """加载 引用台账.md 已有幂等键：(card, sess8) 与 (card, date, cat_prefix)。"""
    sess_keys = set()
    date_use_keys = set()
    if not os.path.isfile(ledger_file):
        return sess_keys, date_use_keys
    with open(ledger_file, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith("|") or "卡号" in line or "---" in line:
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 4:
                continue
            card = cells[0]
            dt = cells[1]
            summary = cells[2]
            cat = cells[3]
            if not _CARD_RE.match(card):
                continue
            m = _SESS_TAG_RE.search(summary)
            if m:
                sess_keys.add((card, m.group(1)[:8]))
            if cat.startswith(("使用声明", "你决策引用", "用户决策引用")):
                date_use_keys.add((card, dt))
    return sess_keys, date_use_keys


def _locked_append(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        if _fcntl is not None:
            _fcntl.flock(f, _fcntl.LOCK_EX)
        elif _msvcrt is not None:
            try:
                _msvcrt.locking(f.fileno(), _msvcrt.LK_LOCK, 1)
            except OSError:
                pass
        f.write(text)
        f.flush()
        if _fcntl is not None:
            _fcntl.flock(f, _fcntl.LOCK_UN)
        elif _msvcrt is not None:
            try:
                _msvcrt.locking(f.fileno(), _msvcrt.LK_UNLCK, 1)
            except OSError:
                pass


def _load_candidate_keys(cand_path):
    """候选账已有幂等键 (card, sess8, date)，避免每轮重复挂账。"""
    keys = set()
    if not os.path.isfile(cand_path):
        return keys
    with open(cand_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                c = json.loads(line)
            except Exception:
                continue
            keys.add((str(c.get("card") or ""), str(c.get("session") or "")[:8], str(c.get("date") or "")))
    return keys


def promote_judgment_shifts(ailib, syslog_dir, target_date="", dry_run=False):
    """筛选有产出物绑定的真改判断事件 → 幂等追加 引用台账.md；无绑定的 → 候选账。

    返回 (added_count, skipped_unproven, candidate_rows)。
    """
    ev_path = _events_path(ailib)
    ledger_file = _ledger_path(ailib)
    cand_path = _candidate_path(ailib)
    if not os.path.isfile(ev_path):
        return 0, 0, []

    sess_keys, date_use_keys = _load_existing_citation_keys(ledger_file)
    cand_keys = _load_candidate_keys(cand_path)
    syslog_cache = {}
    new_rows = []
    candidates = []
    skipped_unproven = 0
    today = date.today().isoformat()

    merged_events = {}
    with open(ev_path, encoding="utf-8", errors="replace") as f:
        for raw_line in f:
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                ev = json.loads(raw_line)
            except Exception:
                continue
            ev_date = str(ev.get("date") or "")
            if target_date and ev_date != target_date:
                continue
            card = str(ev.get("card") or "")
            if not _CARD_RE.match(card):
                continue
            session = str(ev.get("session") or "")
            if not session or any(m in session.lower() for m in _TEST_SESSION_MARKERS):
                continue
            reason = re.sub(r"\s+", " ", str(ev.get("reason") or "")).strip()
            if not reason:
                continue
            sess8 = session[:8]
            k = (card, ev_date, sess8)
            if k not in merged_events:
                merged_events[k] = {
                    "ts": str(ev.get("ts") or ""),
                    "card": card,
                    "date": ev_date,
                    "session": session,
                    "sess8": sess8,
                    "host": str(ev.get("host") or "unknown"),
                    "reason": reason,
                    "has_write_tool": bool(ev.get("has_write_tool")),
                    "written_files": list(ev.get("written_files") or []),
                    "syslog_seals": list(ev.get("syslog_seals") or []),
                }
            else:
                cur = merged_events[k]
                cur["has_write_tool"] = cur["has_write_tool"] or bool(ev.get("has_write_tool"))
                for wf in (ev.get("written_files") or []):
                    if wf not in cur["written_files"]:
                        cur["written_files"].append(wf)
                for sl in (ev.get("syslog_seals") or []):
                    if sl not in cur["syslog_seals"]:
                        cur["syslog_seals"].append(sl)
                if len(reason) > len(cur["reason"]):
                    cur["reason"] = reason

    for (card, ev_date, sess8), ev in merged_events.items():
        if (card, sess8) in sess_keys or (card, ev_date) in date_use_keys:
            continue

        # 核验产出物绑定
        deliv = ""
        files = ev.get("written_files") or []
        if ev.get("has_write_tool") and files:
            deliv = "工具改写:" + os.path.basename(str(files[0]))
        else:
            if ev_date not in syslog_cache:
                syslog_cache[ev_date] = _parse_syslog_entries(syslog_dir, ev_date)
            deliv = _match_syslog_deliverable(ev, syslog_cache[ev_date])

        if not deliv:
            skipped_unproven += 1
            key = (card, sess8, ev_date)
            if key not in cand_keys:
                cand_keys.add(key)
                candidates.append({
                    "parked_at": datetime.now().isoformat(timespec="seconds"),
                    "date": ev_date,
                    "session": ev["session"],
                    "host": ev["host"],
                    "card": card,
                    "reason": ev["reason"][:120],
                    "why": "无写工具调用，且系统日志无本会话 sess8 或本会话中继 seal 绑定",
                })
            continue

        host = ev["host"]
        reason_clean = ev["reason"].replace("|", "｜").replace('"', "'")[:85]
        deliv_clean = deliv.replace("|", "｜").replace('"', "'")[:32]
        summary = f"[{host} · {sess8}] {reason_clean}（产出:{deliv_clean}）"
        row = f"| {card} | {ev_date} | {summary} | 使用声明 | {today} | 闭环自动核验（真改判断+产出物绑定） | 任务执行引用 |"
        new_rows.append(row)
        sess_keys.add((card, sess8))
        date_use_keys.add((card, ev_date))

    if new_rows and not dry_run:
        if not os.path.isfile(ledger_file):
            header = (
                "---\ntitle: 引用台账\ntype: ledger\n---\n\n"
                "| 卡号 | 日期 | 上下文摘要 | 分类 | 确认日期 | 确认人 | 引用场景 |\n"
                "|:-----|:-----|:-----------|:-----|:---------|:-------|:---------|\n"
            )
            _locked_append(ledger_file, header + "\n".join(new_rows) + "\n")
        else:
            _locked_append(ledger_file, "\n".join(new_rows) + "\n")
    if candidates and not dry_run:
        _locked_append(cand_path, "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in candidates))
    return len(new_rows), skipped_unproven, candidates


def _run_py(script_name, args=None, env=None):
    p = os.path.join(_THIS_DIR, script_name)
    if not os.path.isfile(p):
        return 0, "", f"missing:{p}"
    cmd = [sys.executable, p] + (args or [])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
    return r.returncode, r.stdout, r.stderr


def run_pipeline(target_date="", dry_run=False, skip_scan_citations=False, force_derive=False):
    ailib = _ailib_dir()
    syslog_dir = _syslog_dir()
    if not ailib or not os.path.isdir(ailib):
        print("未安装态或 AI学习库 目录不存在——跳过")
        return 0

    env = os.environ.copy()
    env["KB_AILIB_ROOT"] = ailib

    chain_added = 0
    if not skip_scan_citations and not target_date:
        scan_args = ["--dry-run"] if dry_run else []
        rc, out, err = _run_py("scan_card_citations.py", scan_args, env=env)
        if rc == 0:
            m = re.search(r"已登记\s+(\d+)\s+条新引用", out)
            if m:
                chain_added = int(m.group(1))
        else:
            sys.stderr.write(f"[promote_card_citations] scan_card_citations rc={rc}: {err[:160]}\n")

    use_added, unproven, candidates = promote_judgment_shifts(
        ailib, syslog_dir, target_date=target_date, dry_run=dry_run)
    print(f"[promote_card_citations] 依据链新增={chain_added} | 真改判断使用声明新增={use_added} "
          f"| 无产出物挂候选={unproven}(本轮新写{len(candidates)}条→.citation_candidate_events.jsonl) "
          f"| dry_run={dry_run}")

    if not dry_run and (chain_added > 0 or use_added > 0 or force_derive):
        rc_d, out_d, err_d = _run_py("derive_reading_status.py", [], env=env)
        if rc_d != 0:
            sys.stderr.write(f"[promote_card_citations] derive_reading_status rc={rc_d}: {err_d[:160]}\n")
        else:
            for line in out_d.splitlines():
                if line.startswith(("🔧 派生变更", "✅ INDEX", "✅ 无变更", "   立场卡", "   技能卡")):
                    print(" ", line)
        rc_s, out_s, err_s = _run_py("sync_card_frontmatter.py", [], env=env)
        if rc_s != 0:
            sys.stderr.write(f"[promote_card_citations] sync_card_frontmatter rc={rc_s}: {err_s[:160]}\n")
        else:
            for line in out_s.splitlines():
                if "同步" in line or "变更" in line or "完成" in line:
                    print(" ", line)
    return 0


def self_test():
    d = tempfile.mkdtemp(prefix="promote_cit_")
    ailib = os.path.join(d, "ailib")
    sysdir = os.path.join(d, "syslog")
    os.makedirs(ailib, exist_ok=True)
    os.makedirs(sysdir, exist_ok=True)

    # 造 2 张 L2 卡（1 张方法层，1 张价值层）+ INDEX + 空引用台账
    with open(os.path.join(ailib, "立场卡#S901-测试方法卡.md"), "w", encoding="utf-8") as f:
        f.write("---\ncard_id: 立场卡#S901\nreading_status: L2（你已质证）\nlevel: 方法层\n---\n你宣告通过\n")
    with open(os.path.join(ailib, "立场卡#S902-测试价值卡.md"), "w", encoding="utf-8") as f:
        f.write("---\ncard_id: 立场卡#S902\nreading_status: L2（你已质证）\nlevel: 价值层\n---\n你宣告通过\n")
    with open(os.path.join(ailib, "INDEX.md"), "w", encoding="utf-8") as f:
        f.write(
            "| 卡号 | 主题 | 类型 | 领域 | reading_status | 日期 | 来源 |\n"
            "|---|---|---|---|---|---|---|\n"
            "| 立场卡#S901 | 测试方法卡 | 认知 | 测试 | L2（你已质证） | 2026-12-14 | 自测 |\n"
            "| 立场卡#S902 | 测试价值卡 | 认知 | 测试 | L2（你已质证） | 2026-12-14 | 自测 |\n"
        )
    ledger = os.path.join(ailib, "引用台账.md")
    with open(ledger, "w", encoding="utf-8") as f:
        f.write("| 卡号 | 日期 | 上下文摘要 | 分类 | 确认日期 | 确认人 | 引用场景 |\n|:---|:---|:---|:---|:---|:---|:---|\n")

    ev_file = os.path.join(ailib, ".judgment_shift_events.jsonl")
    events = [
        # 1) S901 × 3 个不同 session：全部有写文件工具产出物 → 应升 L4（已内化）
        {"date": "2026-12-12", "session": "sessaaaa", "host": "antigravity", "card": "#S901", "reason": "第一步改判", "has_write_tool": True, "written_files": ["/a/f1.py"]},
        {"date": "2026-12-13", "session": "sessbbbb", "host": "qoder-desktop", "card": "#S901", "reason": "第二步改判", "has_write_tool": True, "written_files": ["/a/f2.py"]},
        {"date": "2026-12-14", "session": "sesscccc", "host": "workbuddy", "card": "#S901", "reason": "第三步改判", "has_write_tool": False, "written_files": []},
        # 2) S902（价值层）× 3 → 仅 cap L3 提名，不得自动 L4
        {"date": "2026-12-12", "session": "valaaaaa", "host": "antigravity", "card": "#S902", "reason": "价值改判1", "has_write_tool": True, "written_files": ["/a/v1.md"]},
        {"date": "2026-12-13", "session": "valbbbbb", "host": "qoder-desktop", "card": "#S902", "reason": "价值改判2", "has_write_tool": True, "written_files": ["/a/v2.md"]},
        {"date": "2026-12-14", "session": "valccccc", "host": "qwenwork", "card": "#S902", "reason": "价值改判3", "has_write_tool": True, "written_files": ["/a/v3.md"]},
        # 2b) 蓝图/概念卡 #C0143（绑产出物）→ 也应进 引用台账.md 且不破坏 derive_reading_status
        {"date": "2026-12-14", "session": "conccccc", "host": "antigravity", "card": "#C0143", "reason": "强制产出物绑定", "has_write_tool": True, "written_files": ["/a/p1.py"]},
        # 3) 负例：纯闲聊无工具写且无系统日志（S902 假 session）→ 不得入台账
        {"date": "2026-12-11", "session": "chatonly", "host": "antigravity", "card": "#S902", "reason": "纯聊天顺带声明", "has_write_tool": False, "written_files": []},
        # 4) 负例·跨会话旧时间窗陷阱：同端 qoder-desktop 在 5 分钟内另窗刚写了系统日志并甚至提到裸卡号 C100，
        #    但本会话无写工具且无 sess8/seal 绑定 → 必须拦截并挂入候选账
        {"ts": "2026-12-14T09:57:11", "date": "2026-12-14", "session": "sessbad0", "host": "qoder-desktop",
         "card": "#C100", "reason": "改动闭环律（近窗他会话零产出伪装）", "has_write_tool": False, "written_files": []},
        # 5) 正例·本会话无写工具但中继了唯一系统日志 seal（cafe1234）→ 加密级会话绑定通过
        {"ts": "2026-12-14T09:57:11", "date": "2026-12-14", "session": "sessseal", "host": "qoder-cn",
         "card": "#C0320", "reason": "纯命令行脚本交付并中继系统日志seal", "has_write_tool": False, "written_files": [], "syslog_seals": ["cafe1234"]},
        # 6) 负例·同端跨日/缺ts/无seal无sess8 → 挂候选不放行
        {"date": "2026-12-14", "session": "sesstsno", "host": "qoder-desktop",
         "card": "#C0147", "reason": "无写工具且无会话绑定事件", "has_write_tool": False, "written_files": []},
    ]
    with open(ev_file, "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    # 给 2026-12-14 的 sesscccc 写 sess 绑定日志；给 qoder-desktop 写同日近窗(09:52·仅差5m且带裸卡号C100)的他会话日志；给 sessseal 写 seal=cafe1234 日志
    with open(os.path.join(sysdir, "系统日志_2026-12-14.md"), "w", encoding="utf-8") as f:
        f.write("### 修复日志 sesscccc\n- **工具**：workbuddy\n- **涉及文件**：foo.py\n- **结论**：完成闭环\n")
        f.write("### 近窗他会话施工落地\n- **工具**：Qoder Desktop\n- **完成**：09:52\n"
                "- **涉及文件**：89 件 references\n- **结论**：提及 C100 收口完成\n- **seal**：deadbeef\n")
        f.write("### 纯命令调度脚本并落日志\n- **工具**：Qoder CN\n- **完成**：09:56\n"
                "- **涉及文件**：gate.py\n- **结论**：执行完成\n- **seal**：cafe1234\n")

    saved = {k: os.environ.get(k) for k in
             ("KB_AILIB_ROOT", "SYSLOG_DIR_OVERRIDE", "JUDGMENT_SHIFT_EVENTS", "CITATION_LEDGER",
              "CITATION_CANDIDATES")}
    cand_file = os.path.join(ailib, ".citation_candidate_events.jsonl")
    try:
        os.environ["KB_AILIB_ROOT"] = ailib
        os.environ["SYSLOG_DIR_OVERRIDE"] = sysdir
        os.environ["JUDGMENT_SHIFT_EVENTS"] = ev_file
        os.environ["CITATION_LEDGER"] = ledger
        os.environ["CITATION_CANDIDATES"] = cand_file
        run_pipeline(skip_scan_citations=True)
        run_pipeline(skip_scan_citations=True)  # 幂等二跑
        ltxt = open(ledger, encoding="utf-8").read()
        itxt = open(os.path.join(ailib, "INDEX.md"), encoding="utf-8").read()
        c901 = open(os.path.join(ailib, "立场卡#S901-测试方法卡.md"), encoding="utf-8").read()
        c902 = open(os.path.join(ailib, "立场卡#S902-测试价值卡.md"), encoding="utf-8").read()
        assert ltxt.count("sessaaaa") == 1, "同会话重跑必须幂等"
        assert "chatonly" not in ltxt, "无产出物纯闲聊改判不得入引用台账(#076防虚报)"
        assert "sesscccc" in ltxt, "系统日志 sess8 绑定的改判应成功入账"
        assert "sessbad0" not in ltxt and "| #C100 |" not in ltxt, "同端近窗他会话日志+裸卡号不得跨会话背书(#C0143/#C0087)"
        assert "sessseal" in ltxt and "系统日志seal:cafe1234" in ltxt, "本会话真实中继的系统日志 seal 必须完成加密级绑定"
        cands = [json.loads(x) for x in open(cand_file, encoding="utf-8") if x.strip()]
        parked = {c["card"]: c for c in cands}
        assert "#C100" in parked and "#C0147" in parked, "无会话绑定事件须显形于候选账"
        assert len(cands) == len({(c["card"], c["session"], c["date"]) for c in cands}), "候选账二跑不得重复挂账"
        assert "| #C0143 |" in ltxt and "conccccc" in ltxt, "概念/蓝图卡真改判断绑产出物应入引用台账"
        assert "L4（已内化）" in itxt and "L4（已内化）" in c901, "方法层 S901 使用×3 应自动升 L4"
        assert "L3（已应用·价值层童灵提名待你终审）" in itxt and "L4" not in c902, "价值层 S902 必须停在 L3 提名"
        print("  ✅ PROMOTE: 自测全过（防虚报负例 + 近窗跨会话裸卡号负例 + seal强绑定 + 候选账显形幂等 + "
              "方法层L4 + 价值层L3封顶）")
        return 0
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="引用台账全自动闭环引擎（依据链 + 真改判断产出绑定 + L3/L4派生）")
    ap.add_argument("--date", default="", help="仅处理指定日期（YYYY-MM-DD）的改判事件")
    ap.add_argument("--dry-run", action="store_true", help="只预览不写盘")
    ap.add_argument("--skip-scan-citations", action="store_true", help="跳过扫描全库依据链（日志快通道用）")
    ap.add_argument("--derive", action="store_true", help="即使本轮零新增也强制跑一次状态派生")
    ap.add_argument("--self-test", action="store_true", help="隔离沙箱自测")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    sys.exit(run_pipeline(
        target_date=args.date,
        dry_run=args.dry_run,
        skip_scan_citations=args.skip_scan_citations,
        force_derive=args.derive,
    ))
