#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_annual.py — 布洛陀「年度总结 (yearring)」通用离线全量数据抽取引擎 v1.0.0

职责：
  1. 从任意布洛陀用户的记忆共享中心（日记/系统日志/成就/SHADOW/成长箱/知识池/台账/最伟大的我/Git）
     与本机多端原生会话目录中，按 --year 离线实算全年真相数据。
  2. 输出结构化 JSON（annual_<year>_data.json）与透明审计摘要（annual_<year>_audit.md）。
  3. 对缺失模块优雅降级为 honest zero / empty（不编造、不崩溃），所有口径差异如实披露。
  4. 内置 --self-test（临时夹具正负例自验证，跨平台零依赖本机个人档案）。

用法：
  python3 scripts/extract_annual.py --year 2026
  python3 scripts/extract_annual.py --year 2026 --memory-root [记忆共享中心] --diary-root ~/Obsidian --diary-subdir 1-每日计划/01-日记
  python3 scripts/extract_annual.py --self-test
"""
try:
    import sys as _sys
    _sys.stdout.reconfigure(encoding="utf-8")
    _sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import json
import math
import os
import re
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ_LOCAL = timezone(timedelta(hours=8))

# 默认占位符（安装到用户端时由安装包占位符替换；若未替换则自动回落常见目录）
DEFAULT_MEMORY_ROOT = "[记忆共享中心]"
DEFAULT_DIARY_ROOT = "[日记仓库]"
DEFAULT_DIARY_SUBDIR = "[日记子目录]"
DEFAULT_KNOWLEDGE_ROOT = "[知识库]"

TOOL_CANON_RULES = [
    (r"antigravity|反重力|agy", "Antigravity"),
    (r"qoder\s*desktop|qoderdesktop", "Qoder Desktop"),
    (r"qoder\s*cn|qodercn", "Qoder CN"),
    (r"qoderwork|qoder\s*work", "QoderWork"),
    (r"^qoder$", "Qoder"),
    (r"workbuddy\s*ai", "WorkBuddy AI"),
    (r"workbuddy|\bwb\b", "WorkBuddy"),
    (r"豆包办公|doubaowork", "豆包办公"),
    (r"trae\s*work", "Trae Work"),
    (r"trae\s*cn", "Trae CN"),
    (r"trae", "Trae"),
    (r"qwen\s*work|千问办公|qwenwork", "Qwen Work"),
    (r"minimax", "MiniMax Code"),
    (r"hermes", "Hermes"),
    (r"zcode|zwork", "ZCode"),
    (r"autoclaw", "AutoClaw"),
    (r"qclaw", "QClaw"),
    (r"lobster", "LobsterAI"),
    (r"teleagent", "TeleAgent"),
    (r"deepseek|\bdsh\b", "DeepSeek Harness"),
    (r"wukong|悟空", "悟空"),
    (r"catpaw", "CatPaw"),
    (r"童灵", "童灵"),
    (r"系统守护|launchd|cron|脚本|awaken", "系统自动化"),
]

CATCHPHRASE_PATTERNS = [
    ("继续 / 推进 / 动手", r"继续推进|继续做|动手|开跑|开始吧|继续"),
    ("为什么", r"为什么|为啥"),
    ("不对 / 有问题 / 别编", r"不对|有问题|瞎编|胡编|虚报|杜撰|搞错了"),
    ("检查 / 审计 / 体检", r"检查一下|全面检查|审计|体检|自检"),
    ("第一性原理 / 本质", r"第一性原理|本质|底层逻辑|根因"),
    ("符合愿景 / 最优解", r"愿景|最优解"),
    ("记住 / 沉淀 / 写进规则", r"记住|沉淀|写进规则|记到成长箱|铁律"),
    ("实测 / 验证一下", r"实测|验证一下|跑一下|测一下|核实|核对"),
    ("先看清 / 讨论一下", r"先看|讨论一下|讨论：|先别动|先分析"),
    ("收口 / 闭环", r"收口|闭环"),
    ("睡眠 / 熬夜 / 休息", r"睡眠|熬夜|早睡|休息|太累"),
    ("创作 / 写作 / 输出", r"视频|文案|选题|写作|文章|输出|发布"),
]

BOOK_DOMAIN_RULES = [
    (r"写作|故事|文案|语言|表达|修辞|叙事", "表达与叙事结构"),
    (r"设计|排版|视觉|美学|色彩|界面", "视觉与排版规范"),
    (r"思考|决策|原则|模型|系统|控制|失控|认知|逻辑|哲学|传|心理", "判断与思维校准"),
]


def _find_memory_root(home: Path) -> Path:
    """占位符未被安装包替换时的记忆中心回落：按结构指纹探测，⛔写死某台机器的目录名。

    2026-12-23 根治：原回落硬编码 `home / "[记忆共享中心]"`，被发布内容门禁
    `personal_path_new_file` 判为白名单外个人路径（新件不得带作者侧目录名进发布面）。
    定性＝该字面量只是"作者机恰好这么叫"，不是判据——真判据是记忆中心自己的结构指纹。
    指纹取 L4 件 `情境层/动态状态快照.md`（五层系统各端同名·append_log_entry 同族探测法）。
    """
    try:
        for cand in sorted(x for x in home.iterdir() if x.is_dir()):
            if (cand / "情境层" / "动态状态快照.md").is_file():
                return cand
    except OSError:
        pass
    return home / DEFAULT_MEMORY_ROOT.strip("[]")


def resolve_path(raw: str, fallback: Path) -> Path:
    if not raw or raw.startswith("[") and raw.endswith("]"):
        return fallback
    return Path(raw).expanduser()


def canon_tool(raw: str) -> str:
    s = re.sub(r"[`*_\[\]()（）]", "", str(raw or "")).strip()
    if not s:
        return "未标注"
    low = s.lower()
    for pat, name in TOOL_CANON_RULES:
        if re.search(pat, low):
            return name
    head = re.split(r"[·/|｜,，(（]", s)[0].strip()
    return head[:20] if head else "其他"


def classify_book_domain(book_name: str) -> str:
    for pat, dom in BOOK_DOMAIN_RULES:
        if re.search(pat, book_name):
            return dom
    return "认知与方法底座"


def parse_clock_to_hour(t_str: str):
    if not t_str:
        return None
    m = re.search(r"(\d{1,2}):(\d{2})", str(t_str))
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if h > 23 or mi > 59:
        return None
    val = h + mi / 60.0
    if val < 12.0:
        val += 24.0
    return val


def fmt_hour_clock(val):
    if val is None:
        return "-"
    v = val % 24.0
    h = int(v)
    mi = int(round((v - h) * 60))
    if mi == 60:
        h = (h + 1) % 24
        mi = 0
    return f"{h:02d}:{mi:02d}"


def parse_frontmatter_kv(text: str) -> dict:
    out = {}
    if not text.startswith("---"):
        return out
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return out
    for line in m.group(1).splitlines():
        kv = re.match(r"^\s*([A-Za-z0-9_\-]+)\s*:\s*(.*)$", line)
        if kv:
            k = kv.group(1).strip()
            v = kv.group(2).strip().strip('"').strip("'")
            out[k] = v
    return out


def safe_float(val, lo=None, hi=None):
    if val is None or val == "":
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(val))
    if not m:
        return None
    num = float(m.group(0))
    if lo is not None and num < lo:
        return None
    if hi is not None and num > hi:
        return None
    return num


def extract_diary_dynamics(diary_dir: Path, year: int) -> dict:
    date_pat = re.compile(rf"^{year}-\d{{2}}-\d{{2}}\.md$")
    excluded = []
    valid_files = []
    if diary_dir.is_dir():
        for p in sorted(diary_dir.rglob(f"{year}-*.md")):
            if date_pat.match(p.name):
                valid_files.append(p)
            else:
                excluded.append(p.name)

    daily = []
    monthly_map = defaultdict(lambda: {"days": 0, "sleep": [], "tomato": [], "sat": []})
    weekday_map = defaultdict(lambda: {"sleep": [], "tomato": [], "days": 0})
    weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

    energy_pairs = []
    calm_pairs = []
    books_counter = Counter()

    for f in valid_files:
        date_str = f.stem
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        fm = parse_frontmatter_kv(text)
        sleep = safe_float(fm.get("sleep_duration") or fm.get("sleep_hours"), 0.5, 16.0)
        tomato = safe_float(fm.get("tomato") or fm.get("tomato_count") or fm.get("pomodoro") or fm.get("tomatoes"), 0.0, 60.0) or 0.0
        sat = safe_float(fm.get("satisfaction") or fm.get("mood_score") or fm.get("day_score"), 1.0, 5.0)
        rating = (fm.get("rating") or fm.get("grade") or "").strip().upper()[:1]
        if rating not in {"S", "A", "B", "C", "D"}:
            rating = "B"
        bedtime = fm.get("bedtime") or fm.get("sleep_start") or ""
        if not bedtime:
            bm = re.search(r"入睡[：:\s]*(\d{1,2}:\d{2})", text)
            if bm:
                bedtime = bm.group(1)

        ep_pred = safe_float(fm.get("energy_pred") or fm.get("morning_energy"), 1.0, 5.0)
        ep_real = safe_float(fm.get("energy_actual") or fm.get("evening_energy"), 1.0, 5.0)
        if ep_pred is not None and ep_real is not None:
            energy_pairs.append((ep_pred, ep_real))

        cm_pred = safe_float(fm.get("calm_pred") or fm.get("morning_calm"), 1.0, 5.0)
        cm_real = safe_float(fm.get("calm_actual") or fm.get("evening_calm"), 1.0, 5.0)
        if cm_pred is not None and cm_real is not None:
            calm_pairs.append((cm_pred, cm_real))

        for bmatch in re.finditer(r"(?:读完|读了|正在读|阅读)[^。\n]{0,12}《([^《》\n]{1,24})》", text):
            books_counter[bmatch.group(1).strip()] += 1

        rec = {
            "date": date_str,
            "sleep": round(sleep, 2) if sleep is not None else None,
            "tomato": round(tomato, 1),
            "sat": round(sat, 2) if sat is not None else None,
            "rating": rating,
            "bedtime": bedtime,
        }
        daily.append(rec)

        ym = date_str[:7]
        monthly_map[ym]["days"] += 1
        monthly_map[ym]["tomato"].append(tomato)
        if sleep is not None:
            monthly_map[ym]["sleep"].append(sleep)
        if sat is not None:
            monthly_map[ym]["sat"].append(sat)

        try:
            wd = datetime.strptime(date_str, "%Y-%m-%d").weekday()
            weekday_map[wd]["days"] += 1
            weekday_map[wd]["tomato"].append(tomato)
            if sleep is not None:
                weekday_map[wd]["sleep"].append(sleep)
        except ValueError:
            pass

    sleep_vals = [d["sleep"] for d in daily if d["sleep"] is not None]
    bed_vals = [parse_clock_to_hour(d["bedtime"]) for d in daily]
    bed_vals = [b for b in bed_vals if b is not None]
    tomato_total = round(sum(d["tomato"] for d in daily), 1)
    sat_vals = [d["sat"] for d in daily if d["sat"] is not None]

    # Sleep buckets
    bucket_specs = [
        ("<5h 缺觉档", lambda s: s < 5.0),
        ("5~6h 偏短档", lambda s: 5.0 <= s < 6.0),
        ("6~7h 清醒档", lambda s: 6.0 <= s < 7.0),
        ("≥7h 充足档", lambda s: s >= 7.0),
    ]
    sleep_buckets = []
    for label, pred in bucket_specs:
        sub = [d for d in daily if d["sleep"] is not None and pred(d["sleep"])]
        n = len(sub)
        sa = sum(1 for d in sub if d["rating"] in {"S", "A"})
        avg_tom = round(sum(d["tomato"] for d in sub) / n, 1) if n else 0.0
        sats = [d["sat"] for d in sub if d["sat"] is not None]
        avg_sat = round(sum(sats) / len(sats), 2) if sats else 0.0
        sleep_buckets.append({
            "bucket": label,
            "days": n,
            "sa_days": sa,
            "sa_rating_pct": round(sa * 100.0 / n, 1) if n else 0.0,
            "avg_tomato": avg_tom,
            "avg_sat": avg_sat,
        })

    def summarize_pairs(pairs):
        n = len(pairs)
        if not n:
            return {"sample_days": 0, "underestimate_pct": 0.0, "exact_pct": 0.0, "overestimate_pct": 0.0}
        under = sum(1 for p, r in pairs if r > p)
        exact = sum(1 for p, r in pairs if abs(r - p) < 1e-6)
        over = sum(1 for p, r in pairs if r < p)
        return {
            "sample_days": n,
            "underestimate_pct": round(under * 100.0 / n, 1),
            "exact_pct": round(exact * 100.0 / n, 1),
            "overestimate_pct": round(over * 100.0 / n, 1),
        }

    # Pre-72h analysis (3 days prior to S/A vs C days)
    sa_pre_t, c_pre_t = [], []
    for idx, d in enumerate(daily):
        if idx < 3:
            continue
        prev3 = daily[idx - 3:idx]
        avg3 = sum(x["tomato"] for x in prev3) / 3.0
        if d["rating"] in {"S", "A"}:
            sa_pre_t.append(avg3)
        elif d["rating"] == "C":
            c_pre_t.append(avg3)

    monthly = []
    for ym in sorted(monthly_map.keys()):
        m = monthly_map[ym]
        monthly.append({
            "month": ym,
            "days": m["days"],
            "sleep_avg": round(sum(m["sleep"]) / len(m["sleep"]), 2) if m["sleep"] else None,
            "tomato_avg": round(sum(m["tomato"]) / len(m["tomato"]), 1) if m["tomato"] else 0.0,
            "sat_avg": round(sum(m["sat"]) / len(m["sat"]), 2) if m["sat"] else None,
        })

    weekday = []
    for i, name in enumerate(weekday_names):
        w = weekday_map[i]
        weekday.append({
            "weekday": name,
            "days": w["days"],
            "avg_sleep": round(sum(w["sleep"]) / len(w["sleep"]), 2) if w["sleep"] else 0.0,
            "avg_tomato": round(sum(w["tomato"]) / len(w["tomato"]), 1) if w["tomato"] else 0.0,
        })

    sa_total = sum(1 for d in daily if d["rating"] in {"S", "A"})
    c_total = sum(1 for d in daily if d["rating"] == "C")

    return {
        "summary": {
            "diary_days": len(daily),
            "date_range": [daily[0]["date"], daily[-1]["date"]] if daily else ["-", "-"],
            "excluded_non_diary_files": excluded[:20],
            "sleep_valid_nights": len(sleep_vals),
            "sleep_avg_h": round(sum(sleep_vals) / len(sleep_vals), 2) if sleep_vals else 0.0,
            "sleep_ge7_nights": sum(1 for s in sleep_vals if s >= 7.0),
            "sleep_lt6_nights": sum(1 for s in sleep_vals if s < 6.0),
            "sleep_lt4_nights": sum(1 for s in sleep_vals if s < 4.0),
            "avg_bedtime": fmt_hour_clock(sum(bed_vals) / len(bed_vals)) if bed_vals else "-",
            "tomato_total_yaml": tomato_total,
            "sat_avg": round(sum(sat_vals) / len(sat_vals), 2) if sat_vals else 0.0,
            "sa_days_total": sa_total,
            "c_days_total": c_total,
        },
        "daily_points": [d for d in daily if d["sleep"] is not None],
        "sleep_buckets": sleep_buckets,
        "monthly": monthly,
        "weekday": weekday,
        "metacognition": {
            "energy": summarize_pairs(energy_pairs),
            "calm": summarize_pairs(calm_pairs),
        },
        "pre72": {
            "sa_days": {"count": len(sa_pre_t), "pre72_avg_tomato": round(sum(sa_pre_t) / len(sa_pre_t), 1) if sa_pre_t else 0.0},
            "c_days": {"count": len(c_pre_t), "pre72_avg_tomato": round(sum(c_pre_t) / len(c_pre_t), 1) if c_pre_t else 0.0},
        },
        "diary_recorded_books": books_counter.most_common(20),
    }


def _load_harness_catalog() -> dict:
    """harness 目录台账：优先 assets/harness_catalog.json（可扩展），缺失时回退内置最小集。"""
    default = {
        "app_scan_dirs": ["/Applications"],
        "harness_apps": {"Antigravity": ["Antigravity.app"], "WorkBuddy": ["WorkBuddy.app"], "Qoder": ["Qoder.app"],
                         "Qoder CN": ["Qoder CN.app"], "Trae CN": ["Trae CN.app"], "ZCode": ["ZCode.app"],
                         "MiniMax Code": ["MiniMax Code.app"], "Hermes": ["Hermes.app"], "QwenWorkCN": ["QwenWorkCN.app"],
                         "LobsterAI": ["LobsterAI.app"], "AutoClaw2": ["AutoClaw2.app"], "TeleAgent": ["TeleAgent.app"],
                         "Orca": ["Orca.app"], "DoubaoWork": ["DoubaoWork.app"], "WorkBuddy AI": ["WorkBuddy AI.app"]},
        "harness_browsers": [], "harness_aliases": {}, "harness_known_tools": [],
    }
    try:
        cp = Path(__file__).resolve().parent.parent / "assets" / "harness_catalog.json"
        if cp.is_file():
            cat = json.loads(cp.read_text(encoding="utf-8"))
            if isinstance(cat, dict) and cat.get("harness_apps"):
                return cat
    except Exception:
        pass
    return default


def extract_syslog_and_tools(memory_root: Path, year: int, scan_apps: bool = True) -> dict:
    syslog_dir = memory_root / "工作日志" / "系统日志"
    days = 0
    total_entries = 0
    tool_counter = Counter()
    monthly_totals = defaultdict(int)
    monthly_by_tool = defaultdict(lambda: defaultdict(int))
    monthly_type_mix = defaultdict(lambda: defaultdict(int))

    if syslog_dir.is_dir():
        for f in sorted(syslog_dir.glob(f"系统日志_{year}-*.md")):
            mdate = re.search(rf"({year}-\d{{2}})-\d{{2}}", f.name)
            if not mdate:
                continue
            ym = mdate.group(1)
            text = f.read_text(encoding="utf-8", errors="ignore")
            blocks = re.split(r"(?m)^###\s+", text)[1:]
            if blocks:
                days += 1
            for blk in blocks:
                total_entries += 1
                monthly_totals[ym] += 1
                mt = re.search(r"-\s*\*\*工具\*\*[：:]\s*(.+)", blk)
                tname = canon_tool(mt.group(1)) if mt else "未标注"
                tool_counter[tname] += 1
                monthly_by_tool[ym][tname] += 1

                mk = re.search(r"-\s*\*\*类型\*\*[：:]\s*(.+)", blk)
                raw_type = mk.group(1).strip() if mk else ""
                if re.search(r"创建|新建|构建|创作|开发|生成", raw_type):
                    cat = "创建与构建"
                elif re.search(r"修复|修bug|排障|调试", raw_type):
                    cat = "修复与排障"
                else:
                    cat = "修改与维护"
                monthly_type_mix[ym][cat] += 1

    # Agent harness scan (macOS /Applications): 用 harness 目录而非宽松关键词，浏览器单列不混入
    _cat = _load_harness_catalog()
    HARNESS_APPS = _cat.get("harness_apps") or {}
    HARNESS_BROWSERS = _cat.get("harness_browsers") or []
    HARNESS_ALIASES = {k: set(v) for k, v in (_cat.get("harness_aliases") or {}).items()}
    HARNESS_KNOWN_TOOLS = set(_cat.get("harness_known_tools") or []) | set(HARNESS_APPS)
    active_apps, ai_browsers = [], []
    if scan_apps:
        scan_dirs = [Path(d).expanduser() for d in (_cat.get("app_scan_dirs") or ["/Applications"])]
        for app_root in scan_dirs:
            if not app_root.is_dir():
                continue
            for name, app_names in HARNESS_APPS.items():
                if any(a.get("name") == name for a in active_apps):
                    continue
                for app_name in (app_names if isinstance(app_names, list) else [app_names]):
                    ap = app_root / app_name
                    if ap.exists():
                        active_apps.append({"name": name, "mtime": datetime.fromtimestamp(ap.stat().st_mtime).strftime("%Y-%m-%d")})
                        break
            for b in HARNESS_BROWSERS:
                if (app_root / b).exists() and b.replace(".app", "") not in ai_browsers:
                    ai_browsers.append(b.replace(".app", ""))

    # 曾用 harness：系统日志工具字段里出现过、本机 /Applications 已无对应应用的（不扫盘、只对账）
    active_aliases = set()
    for nm in [a["name"] for a in active_apps]:
        active_aliases.add(nm)
        active_aliases |= HARNESS_ALIASES.get(nm, set())
    retired_harnesses = sorted([k for k in tool_counter if k in HARNESS_KNOWN_TOOLS and k not in active_aliases])

    # ---- Native clean user-message fingerprint（多端真实对话·只读）----
    hourly_all = [0] * 24
    catch_counts = Counter()
    by_tool = {}
    total_clean_msgs = 0
    test_path_markers = ("-var-folders-", "/tmp/", "selftest", "guardtest", "probe", "demo-repo", "sandbox")

    def clean_user_text(s: str) -> str:
        s = re.sub(r"<system-reminder\b[^>]*>.*?</system-reminder>", "", s, flags=re.S | re.I)
        s = re.sub(r"<conversation_history_summary\b[^>]*>.*?</conversation_history_summary>", "", s, flags=re.S | re.I)
        s = re.sub(r"<SYSTEM_MESSAGE\b[^>]*>.*?</SYSTEM_MESSAGE>", "", s, flags=re.S | re.I)
        s = re.sub(r"<ide_[^>]+>.*?</ide_[^>]+>", "", s, flags=re.S | re.I)
        s = re.sub(r"<command-[^>]+>.*?</command-[^>]+>", "", s, flags=re.S | re.I)
        s = re.sub(r"<user_info>.*?</user_info>", "", s, flags=re.S | re.I)
        s = re.sub(r"<local-command[^>]*>.*?</local-command[^>]*>", "", s, flags=re.S | re.I)
        s = re.sub(r"</?USER_REQUEST>", "", s)
        s = re.sub(r"【UPS 元信息.*?$", "", s, flags=re.S)
        return s.strip()

    def is_clean_user_text(s: str) -> bool:
        if not s or len(s) < 2:
            return False
        if len(s) > 4000:
            return False
        bad_prefixes = ("<", "The following is a <SYSTEM_MESSAGE>", "[Request interrupted",
                        "ping", "测试中文标题", "Summary:", "This session is being continued",
                        "You are now in ", "Base directory for this skill:", "# ", "## ", "---\n", "```")
        return not any(s.startswith(bp) for bp in bad_prefixes)

    tool_stats = {}

    def record_msg(end_name, dt_cn, text):
        nonlocal total_clean_msgs
        if dt_cn is not None and dt_cn.year != year:
            return
        t = clean_user_text(text)
        if not is_clean_user_text(t):
            return
        st = tool_stats.setdefault(end_name, {"lens": [], "hours": [0] * 24, "late": 0, "msgs": 0})
        st["msgs"] += 1
        st["lens"].append(len(t))
        if dt_cn is not None:
            h = dt_cn.hour
            st["hours"][h] += 1
            hourly_all[h] += 1
            if h in (23, 0, 1, 2, 3, 4, 5):
                st["late"] += 1
        for label, pat in CATCHPHRASE_PATTERNS:
            if re.search(pat, t):
                catch_counts[label] += 1

    if scan_apps:
        # 1) Antigravity: transcript.jsonl 用 type=="USER_INPUT" & source=="USER_EXPLICIT"（非 role 字段）
        ag_brain = Path.home() / ".gemini" / "antigravity" / "brain"
        if ag_brain.is_dir():
            for tf in sorted(ag_brain.glob("*/.system_generated/logs/transcript.jsonl")):
                try:
                    for line in tf.read_text(encoding="utf-8", errors="ignore").splitlines():
                        if '"USER_INPUT"' not in line:
                            continue
                        try:
                            o = json.loads(line)
                        except Exception:
                            continue
                        if o.get("type") == "USER_INPUT" and o.get("source") == "USER_EXPLICIT":
                            dt = None
                            ts = o.get("created_at", "")
                            if ts:
                                try:
                                    dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone(TZ_LOCAL)
                                except Exception:
                                    pass
                            record_msg("Antigravity", dt, str(o.get("content", "")))
                except Exception:
                    continue

        # 2) WorkBuddy: ~/.workbuddy/projects/**/*.jsonl  type=message role=user
        wb_proj = Path.home() / ".workbuddy" / "projects"
        if wb_proj.is_dir():
            for f in sorted(wb_proj.rglob("*.jsonl")):
                if any(m in str(f).lower() for m in test_path_markers):
                    continue
                try:
                    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
                        if '"role":"user"' not in line and '"role": "user"' not in line:
                            continue
                        try:
                            o = json.loads(line)
                        except Exception:
                            continue
                        if o.get("type") == "message" and o.get("role") == "user":
                            dt = None
                            ts = o.get("timestamp")
                            if isinstance(ts, (int, float)) and ts > 1e11:
                                dt = datetime.fromtimestamp(ts / 1000.0, tz=TZ_LOCAL)
                            c = o.get("content", "")
                            if isinstance(c, str):
                                text = c
                            elif isinstance(c, list):
                                text = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") in ("input_text", "text"))
                            else:
                                text = ""
                            record_msg("WorkBuddy", dt, text)
                except Exception:
                    continue

        # 3) Qoder Desktop & Qoder CN: ~/.qoder/projects、~/.qoder-cn/projects  type=user
        for end_name, base_dir in (("Qoder Desktop", Path.home() / ".qoder" / "projects"),
                                   ("Qoder CN", Path.home() / ".qoder-cn" / "projects")):
            if not base_dir.is_dir():
                continue
            for f in sorted(base_dir.rglob("*.jsonl")):
                if any(m in str(f).lower() for m in test_path_markers):
                    continue
                try:
                    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
                        if '"type":"user"' not in line and '"type": "user"' not in line:
                            continue
                        if '"tool_result"' in line and '"type":"text"' not in line and '"type": "text"' not in line:
                            continue
                        try:
                            o = json.loads(line)
                        except Exception:
                            continue
                        if o.get("type") == "user":
                            dt = None
                            ts = o.get("timestamp")
                            if isinstance(ts, str) and "T" in ts:
                                try:
                                    dt = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ_LOCAL)
                                except Exception:
                                    pass
                            elif isinstance(ts, (int, float)) and ts > 1e11:
                                dt = datetime.fromtimestamp(ts / 1000.0, tz=TZ_LOCAL)
                            msg = o.get("message", {})
                            c = msg.get("content", "") if isinstance(msg, dict) else ""
                            if isinstance(c, str):
                                text = c
                            elif isinstance(c, list):
                                text = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                            else:
                                text = ""
                            record_msg(end_name, dt, text)
                except Exception:
                    continue

    for name, st in tool_stats.items():
        if st["msgs"] == 0:
            continue
        lens = sorted(st["lens"])
        by_tool[name] = {
            "user_messages": st["msgs"],
            "median_chars": int(lens[len(lens) // 2]) if lens else 0,
            "avg_chars": round(sum(lens) / len(lens), 1) if lens else 0,
            "late_night_pct": round(st["late"] * 100.0 / st["msgs"], 1),
            "hourly_24": st["hours"],
        }
        total_clean_msgs += st["msgs"]

    local_source = "native_transcript"
    # 原生对话为零时才回落系统日志摘要（并显式标记，不得冒充真实对话）
    if total_clean_msgs == 0 and syslog_dir.is_dir():
        local_source = "syslog_summary_fallback"
        for f in sorted(syslog_dir.glob(f"系统日志_{year}-*.md")):
            text = f.read_text(encoding="utf-8", errors="ignore")
            for hm in re.finditer(r"-\s*\*\*完成\*\*[：:]\s*(\d{1,2}):\d{2}", text):
                h = int(hm.group(1))
                if 0 <= h < 24:
                    hourly_all[h] += 1
            for line in text.splitlines():
                if "**对话摘要**" in line:
                    for label, pat in CATCHPHRASE_PATTERNS:
                        if re.search(pat, line):
                            catch_counts[label] += 1

    catchphrases = [
        {"label": lbl, "matched_messages": cnt}
        for lbl, cnt in catch_counts.most_common(12)
    ]

    return {
        "installed_active_app_count": len(active_apps),
        "active_apps": active_apps,
        "installed_ai_browsers": ai_browsers,
        "retired_harnesses": retired_harnesses,
        "syslog_summary": {
            "days": days,
            "total_entries": total_entries,
            "top_tools": tool_counter.most_common(10),
            "monthly_totals": dict(monthly_totals),
            "monthly_by_tool": {k: dict(v) for k, v in monthly_by_tool.items()},
            "monthly_type_mix": {k: dict(v) for k, v in monthly_type_mix.items()},
        },
        "local_sessions_fingerprint": {
            "source": local_source,
            "total_clean_user_messages": total_clean_msgs,
            "by_tool": by_tool,
            "hourly_24_distribution": [{"hour": h, "messages": hourly_all[h]} for h in range(24)],
            "catchphrases": catchphrases,
        },
    }


def extract_user_profile(salutation_arg: str = "") -> dict:
    """称呼只从【当前端自己的系统文件】或显式 --salutation 读；⛔不读共享核心 记忆规则/共享核心/core-user.md。"""
    if salutation_arg and salutation_arg.strip():
        return {"salutation": salutation_arg.strip(), "source": "--salutation"}
    # 当前端可辨识环境（例：Qoder Desktop 注入 QODER_CONFIG_DIR）→ 只读该端自己的规则目录
    for env_key in ("YEARING_END_CONFIG_DIR", "QODER_CONFIG_DIR", "QODERCN_CONFIG_DIR"):
        cfg = os.environ.get(env_key, "").strip()
        if cfg:
            for rel in ("rules/core-user.md", "rules/core-identity.md"):
                fp = Path(cfg) / rel
                if fp.is_file():
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                    m = re.search(r"称呼[：:][*\s]*([^\n*]+)", txt)
                    if m:
                        val = m.group(1).strip().strip("*`").strip()
                        if val:
                            return {"salutation": val, "source": f"${env_key}/{rel}"}
    skill_path = str(Path(__file__).resolve())
    candidates = []
    for token, rels in (
        ("/.qoder-cn/", [".qoder-cn/rules/core-user.md", ".qoder-cn/rules/core-identity.md"]),
        ("/.qoder/", [".qoder/rules/core-user.md", ".qoder/rules/core-identity.md"]),
        ("/.workbuddy/", [".workbuddy/rules/core-user.md", ".workbuddy/rules/core-user.mdc", ".workbuddy/rules/00_core-user.mdc"]),
        ("/.trae-cn/", [".trae-cn/user_rules/core-user.md", ".trae-cn/user_rules/IDENTITY.md"]),
        ("/.trae/", [".trae/rules/core-user.md", ".trae/user_rules/core-user.md"]),
    ):
        if token in skill_path:
            candidates = rels
            break
    for rel in candidates:
        fp = Path.home() / rel
        if fp.is_file():
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"称呼[：:][*\s]*([^\n*]+)", txt)
            if m:
                val = m.group(1).strip().strip("*`").strip()
                if val:
                    return {"salutation": val, "source": "~/" + rel}
    return {"salutation": "", "source": ""}


def extract_reading_and_knowledge(memory_root: Path, knowledge_root: Path, diary_books: list, year: int) -> dict:
    # Distilled books & cards in knowledge pool
    pool_book_dirs = 0
    pool_cards_count = 0
    if knowledge_root.is_dir():
        for d in knowledge_root.iterdir():
            if d.is_dir() and not d.name.startswith((".", "_")):
                mds = list(d.glob("*.md"))
                if mds:
                    pool_book_dirs += 1
                    pool_cards_count += len(mds)

    # Stance cards
    stance_dir = memory_root / "AI学习库"
    stance_cards = len(list(stance_dir.rglob("*.md"))) if stance_dir.is_dir() else 0

    # Judgment shift events ledger (.judgment_shift_events.jsonl)
    jse_events = 0
    jse_cards = set()
    jse_by_book = Counter()
    jse_cases = []
    jse_dates = []
    jse_candidates = [
        memory_root / "开发工具" / "logs" / ".judgment_shift_events.jsonl",
        memory_root / "AI学习库" / ".judgment_shift_events.jsonl",
        memory_root / "脚本中心" / ".judgment_shift_events.jsonl",
    ]
    for jp in jse_candidates:
        if jp.is_file():
            for line in jp.read_text(encoding="utf-8", errors="ignore").splitlines():
                if not line.strip():
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                dt = str(ev.get("date") or ev.get("ts") or "")[:10]
                if dt and not dt.startswith(str(year)):
                    continue
                card = str(ev.get("card_id") or ev.get("card") or "")
                book = str(ev.get("book") or "")
                if not book:
                    bm = re.search(r"《([^》]+)》", str(ev.get("title") or ev.get("reason") or ""))
                    if bm:
                        book = bm.group(1)
                if card.startswith("#Z") or card.startswith("Z") or book:
                    jse_events += 1
                    if card:
                        jse_cards.add(card)
                    if dt:
                        jse_dates.append(dt)
                    if book:
                        jse_by_book[book] += 1
                    if len(jse_cases) < 12 and ev.get("reason"):
                        jse_cases.append({
                            "date": dt or str(year),
                            "host": str(ev.get("host") or ev.get("tool") or "AI"),
                            "card": card or "#Z",
                            "book": book or "知识池",
                            "written_files_count": int(ev.get("written_files_count") or 1),
                            "reason": str(ev.get("reason"))[:180],
                        })
            break

    top_books = []
    for bk, cnt in jse_by_book.most_common(7):
        top_books.append({
            "book": bk,
            "domain": classify_book_domain(bk),
            "cite": cnt,
            "jse": cnt,
        })

    return {
        "real_reading": {
            "diary_recorded_books": diary_books,
            "books_count": len(diary_books),
        },
        "distilled_supply": {
            "pool_book_dirs": pool_book_dirs,
            "pool_cards_count": pool_cards_count,
            "stance_cards_count": stance_cards,
        },
        "real_usage_and_judgment_shift": {
            "jse_events": jse_events,
            "jse_unique_cards": len(jse_cards),
            "jse_date_range": [min(jse_dates), max(jse_dates)] if jse_dates else ["-", "-"],
            "top_books": top_books,
            "z_cases": jse_cases,
        },
    }


def extract_achievements_and_system(memory_root: Path, year: int) -> dict:
    # Achievements JSON
    ach_data = {
        "tomato_total_json": None,
        "exercise_total": 0,
        "total_late_nights": 0,
        "badges_total": 0,
        "late_night_badges_count": 0,
        "reading_total_json": None,
        "diary_streak_current": None,
        "diary_streak_max": None,
    }
    ach_candidates = list((memory_root / "成就系统").rglob("*achievements*.json")) if (memory_root / "成就系统").is_dir() else []
    for ap in ach_candidates:
        try:
            obj = json.loads(ap.read_text(encoding="utf-8", errors="ignore"))
            stats = obj.get("stats") or obj
            ach_data["tomato_total_json"] = stats.get("tomato_total") or stats.get("total_tomatoes")
            ach_data["exercise_total"] = int(stats.get("exercise_total") or 0)
            ach_data["total_late_nights"] = int(stats.get("total_late_nights") or stats.get("late_nights") or 0)
            ach_data["reading_total_json"] = stats.get("reading_total") or stats.get("books_read")
            ach_data["diary_streak_current"] = stats.get("diary_streak_current")
            ach_data["diary_streak_max"] = stats.get("diary_streak_max")
            unlocked = obj.get("unlocked") or obj.get("badges") or []
            if isinstance(unlocked, dict):
                unlocked = list(unlocked.keys())
            ach_data["badges_total"] = len(unlocked)
            ach_data["late_night_badges_count"] = sum(
                1 for b in unlocked if re.search(r"夜|熬|late|owl|wolf|狼", str(b), re.I)
            )
            break
        except Exception:
            continue

    # Iron rules count
    iron_path = memory_root / "记忆规则" / "用户基本规则-铁律版.md"
    iron_rules = 0
    if iron_path.is_file():
        iron_rules = len(re.findall(r"(?m)^###\s+铁律-\d+", iron_path.read_text(encoding="utf-8", errors="ignore")))

    # Learnings count
    lrn_path = memory_root / "成长箱" / "learnings" / "LEARNINGS.md"
    learnings = 0
    if lrn_path.is_file():
        learnings = len(re.findall(r"(?m)^##\s+\[?LRN-", lrn_path.read_text(encoding="utf-8", errors="ignore")))

    # Skills count
    skills_dir = memory_root / "技能配置"
    skills_count = len([d for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()]) if skills_dir.is_dir() else 0

    # Git commits in target year
    git_commits = 0
    if (memory_root / ".git").exists():
        try:
            r = subprocess.run(
                ["git", "-C", str(memory_root), "rev-list", "--count", f"--since={year}-01-01", f"--until={year}-12-31 23:59:59", "HEAD"],
                capture_output=True, text=True, timeout=10,
            )
            if r.returncode == 0 and r.stdout.strip().isdigit():
                git_commits = int(r.stdout.strip())
        except Exception:
            pass

    # HEXACO summary (if present — pure numeric facets, never fabricates)
    hexaco = None
    vec_path = memory_root / "数字分身" / "童灵·人格向量.json"
    if vec_path.is_file():
        try:
            v = json.loads(vec_path.read_text(encoding="utf-8", errors="ignore"))
            bv = v.get("本体向量")
            if isinstance(bv, dict):
                facets = {}
                for dom, vals in bv.items():
                    if isinstance(vals, dict):
                        for fk, fv in vals.items():
                            if fk != "__domain__" and isinstance(fv, (int, float)):
                                facets[fk] = fv
                if facets:
                    top_f = sorted(facets.items(), key=lambda kv: kv[1], reverse=True)[:5]
                    low_f = sorted(facets.items(), key=lambda kv: kv[1])[:3]
                    hexaco = {"top_facets": top_f, "low_facets": low_f}
        except Exception:
            pass

    return {
        "achievements": ach_data,
        "engineering": {
            "git_commits_year": git_commits,
            "iron_rules_count": iron_rules,
            "learnings_total": learnings,
            "skills_count": skills_count,
        },
        "hexaco_summary": hexaco,
    }


def extract_timeline(memory_root: Path, year: int) -> dict:
    # S-epiphanies
    epiphanies = []
    ep_path = memory_root / "最伟大的我" / "S级顿悟总记录.md"
    if ep_path.is_file():
        for line in ep_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(rf"^\|\s*(\d+)\s*\|\s*({year}-\d{{2}}-\d{{2}})\s*\|\s*([^|]+)\|\s*([^|]+)\|", line)
            if m:
                epiphanies.append({
                    "id": int(m.group(1)),
                    "date": m.group(2).strip(),
                    "title": m.group(3).strip(),
                    "law": m.group(4).strip()[:120],
                })

    # Belief transitions across months
    transitions = []
    tr_dir = memory_root / "最伟大的我" / "变化轨迹"
    if tr_dir.is_dir():
        for tf in sorted(tr_dir.glob(f"{year}-*.md")):
            ym_m = re.search(rf"({year}-\d{{2}})", tf.name)
            tag = f"{int(ym_m.group(1).split('-')[1])}月" if ym_m else tf.stem[:7]
            text = tf.read_text(encoding="utf-8", errors="ignore")
            for blk in re.split(r"(?m)^###\s+", text)[1:]:
                lines = blk.strip().splitlines()
                if not lines:
                    continue
                title = lines[0].strip()
                old_m = re.search(r"\*\*旧认知\*\*[：:]\s*(.+)", blk)
                new_m = re.search(r"\*\*新认知\*\*[：:]\s*(.+)", blk)
                if old_m and new_m:
                    transitions.append({
                        "tag": tag,
                        "short": re.sub(r"^转折\d+\s*[·:：]\s*", "", title)[:12],
                        "title": title[:40],
                        "old_cognition": old_m.group(1).strip()[:160],
                        "new_cognition": new_m.group(1).strip()[:160],
                    })
                    break

    return {
        "s_epiphanies_count": len(epiphanies),
        "epiphanies": epiphanies,
        "cognition_transitions_count": len(transitions),
        "transitions": transitions,
    }


def write_audit_md(data: dict, out_path: Path):
    yr = data["meta"]["year"]
    ds = data["diary_dynamics"]["summary"]
    ai = data["ai_tools_universe"]
    rk = data["reading_and_knowledge"]
    ach = data["achievements_shadow_system"]["achievements"]
    eng = data["achievements_shadow_system"]["engineering"]
    tl = data["timeline_and_quotes"]

    lines = [
        f"# 布洛陀 · {yr} 年度数据透明审计报告（yearring 自动实算）",
        "",
        f"> 生成时间：{data['meta']['generated_at']} ｜ 引擎：{data['meta']['generator']}",
        "",
        "## 一、日记、睡眠与番茄账本",
        f"- 有效日记：`{ds['diary_days']}` 天（{ds['date_range'][0]} ~ {ds['date_range'][1]}），已排除非日记文件：`{len(ds['excluded_non_diary_files'])}` 个",
        f"- 睡眠实测：`{ds['sleep_valid_nights']}` 晚，均值 `{ds['sleep_avg_h']}h`（≥7h `{ds['sleep_ge7_nights']}` 晚 / <6h `{ds['sleep_lt6_nights']}` 晚 / <4h `{ds['sleep_lt4_nights']}` 晚），平均入睡 `{ds['avg_bedtime']}`",
        f"- 番茄总数：日记 YAML 加总 `{ds['tomato_total_yaml']}` vs 成就 JSON `{ach['tomato_total_json']}`",
        f"- 运动与熬夜：运动 `{ach['exercise_total']}` 次 ｜ 熬夜 `{ach['total_late_nights']}` 晚（熬夜勋章 `{ach['late_night_badges_count']}` / `{ach['badges_total']}`）",
        "",
        "## 二、AI 协作与工程资产",
        f"- 系统日志：`{ai['syslog_summary']['days']}` 天，`{ai['syslog_summary']['total_entries']}` 条",
        f"- 本机纯净用户消息：`{ai['local_sessions_fingerprint']['total_clean_user_messages']}` 条",
        f"- Git {yr} 提交：`{eng['git_commits_year']}` 次 ｜ 铁律：`{eng['iron_rules_count']}` 条 ｜ LRN：`{eng['learnings_total']}` 条 ｜ Skill：`{eng['skills_count']}` 个",
        "",
        "## 三、阅读、知识与认知演化",
        f"- 本人日记书目：`{rk['real_reading']['books_count']}` 本 ｜ AI 蒸馏书目：`{rk['distilled_supply']['pool_book_dirs']}` 目录 / `{rk['distilled_supply']['pool_cards_count']}` 卡 ｜ 立场卡：`{rk['distilled_supply']['stance_cards_count']}` 张",
        f"- 真改判断事件：`{rk['real_usage_and_judgment_shift']['jse_events']}` 次（`{rk['real_usage_and_judgment_shift']['jse_unique_cards']}` 唯一卡）",
        f"- S 级顿悟：`{tl['s_epiphanies_count']}` 条 ｜ 认知迁徙：`{tl['cognition_transitions_count']}` 组",
    ]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_synthetic_selftest() -> int:
    """跨平台零依赖合成夹具自测：验证正例提取精度 + 负例排除（reminder 不混入、空源不崩溃、U+FFFD=0）"""
    tmp = Path(tempfile.mkdtemp(prefix="yearring-extract-test-"))
    try:
        mc = tmp / "mc"
        diary = tmp / "diary"
        kb = tmp / "kb"
        (mc / "工作日志" / "系统日志").mkdir(parents=True)
        (mc / "记忆规则").mkdir(parents=True)
        (mc / "最伟大的我" / "变化轨迹").mkdir(parents=True)
        (mc / "技能配置" / "demo-skill").mkdir(parents=True)
        (mc / "技能配置" / "demo-skill" / "SKILL.md").write_text("---\nname: demo\n---\n", encoding="utf-8")
        diary.mkdir(parents=True)
        (kb / "示例书目").mkdir(parents=True)
        (kb / "示例书目" / "card1.md").write_text("# card\n", encoding="utf-8")

        # 2 valid diaries + 1 negative reminder file
        (diary / "2026-06-01.md").write_text(
            "---\nsleep_duration: 5.0\ntomato_count: 14\nsatisfaction: 3\nrating: B\nbedtime: 00:40\nenergy_pred: 3\nenergy_actual: 4\n---\n读完《测试小说》。\n",
            encoding="utf-8",
        )
        (diary / "2026-06-02.md").write_text(
            "---\nsleep_duration: 7.2\ntomato_count: 12\nsatisfaction: 4\nrating: A\nbedtime: 23:10\nenergy_pred: 3\nenergy_actual: 3\n---\n正常推进。\n",
            encoding="utf-8",
        )
        (diary / "2026-06-02-reminder.md").write_text("reminder should be excluded", encoding="utf-8")

        (mc / "工作日志" / "系统日志" / "系统日志_2026-06-02.md").write_text(
            "### 测试构建任务\n- **工具**：Antigravity\n- **完成**：11:20\n- **类型**：创建\n- **对话摘要**：实测通过\n",
            encoding="utf-8",
        )
        (mc / "记忆规则" / "用户基本规则-铁律版.md").write_text("### 铁律-001\n### 铁律-002\n", encoding="utf-8")
        (mc / "最伟大的我" / "S级顿悟总记录.md").write_text(
            "| 1 | 2026-06-02 | 测试顿悟 | 规律一句 | 场景 | 复用 | 产出 | 0% | 申报S |\n",
            encoding="utf-8",
        )
        (mc / "最伟大的我" / "变化轨迹" / "2026-06-月报提炼.md").write_text(
            "### 转折1 · 测试转折\n- **旧认知**：旧想法\n- **新认知**：新想法\n",
            encoding="utf-8",
        )

        dd = extract_diary_dynamics(diary, 2026)
        ai = extract_syslog_and_tools(mc, 2026, scan_apps=False)
        rk = extract_reading_and_knowledge(mc, kb, dd["diary_recorded_books"], 2026)
        sys_info = extract_achievements_and_system(mc, 2026)
        tl = extract_timeline(mc, 2026)

        checks = [
            ("S1 有效日记精准=2", dd["summary"]["diary_days"] == 2),
            ("S2 负例 reminder 已排除", "2026-06-02-reminder.md" in dd["summary"]["excluded_non_diary_files"]),
            ("S3 睡眠均值精确=6.1", dd["summary"]["sleep_avg_h"] == 6.1),
            ("S4 系统日志提取=1", ai["syslog_summary"]["total_entries"] == 1),
            ("S5 铁律与技能计数正确", sys_info["engineering"]["iron_rules_count"] == 2 and sys_info["engineering"]["skills_count"] == 1),
            ("S6 顿悟与认知迁徙提取正确", tl["s_epiphanies_count"] == 1 and tl["cognition_transitions_count"] == 1),
            ("S7 知识池目录提取=1", rk["distilled_supply"]["pool_book_dirs"] == 1),
        ]
        bad = 0
        for name, ok in checks:
            print(("  ✅ " if ok else "  🔴 ") + name)
            if not ok:
                bad += 1
        print(f"SELFTEST: {'OK' if bad == 0 else 'FAIL'} ({len(checks) - bad}/{len(checks)})")
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="布洛陀年度总结 (yearring) 通用离线数据抽取引擎")
    ap.add_argument("--year", type=int, default=datetime.now(TZ_LOCAL).year, help="目标年份，如 2026")
    ap.add_argument("--memory-root", default=DEFAULT_MEMORY_ROOT, help="记忆共享中心根目录")
    ap.add_argument("--diary-root", default=DEFAULT_DIARY_ROOT, help="日记仓库根目录")
    ap.add_argument("--diary-subdir", default=DEFAULT_DIARY_SUBDIR, help="日记相对子目录")
    ap.add_argument("--knowledge-root", default=DEFAULT_KNOWLEDGE_ROOT, help="知识库目录")
    ap.add_argument("--output-dir", default="", help="输出目录（默认 <memory-root>/可视化呈现/yearring_<year>）")
    ap.add_argument("--no-app-scan", action="store_true", help="跳过本机客户端与原生会话扫描")
    ap.add_argument("--salutation", default="", help="用户称呼（由当前端 AI 从自己端的系统文件读到后传入；缺省时脚本按本端安装路径找本端系统文件）")
    ap.add_argument("--self-test", action="store_true", help="运行合成夹具正负例自验证（不触碰真实档案）")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(run_synthetic_selftest())

    home = Path.home()
    memory_root = resolve_path(args.memory_root, _find_memory_root(home))
    diary_root = resolve_path(args.diary_root, home / "[日记仓库]")
    diary_subdir = "" if (args.diary_subdir.startswith("[") and args.diary_subdir.endswith("]")) else args.diary_subdir
    diary_dir = (diary_root / diary_subdir) if diary_subdir else diary_root
    knowledge_root = resolve_path(args.knowledge_root, diary_root / "2-知识库")
    out_dir = Path(args.output_dir).expanduser() if args.output_dir else (memory_root / "可视化呈现" / f"yearring_{args.year}")
    out_dir.mkdir(parents=True, exist_ok=True)

    diary_dyn = extract_diary_dynamics(diary_dir, args.year)
    ai_univ = extract_syslog_and_tools(memory_root, args.year, scan_apps=not args.no_app_scan)
    read_kb = extract_reading_and_knowledge(memory_root, knowledge_root, diary_dyn["diary_recorded_books"], args.year)
    ach_sys = extract_achievements_and_system(memory_root, args.year)
    timeline = extract_timeline(memory_root, args.year)
    user_profile = extract_user_profile(args.salutation)

    now_str = datetime.now(TZ_LOCAL).strftime("%Y-%m-%d %H:%M:%S %z")
    data = {
        "meta": {
            "year": args.year,
            "next_year": args.year + 1,
            "generated_at": now_str,
            "generator": "yearring/extract_annual.py v1.2.0",
        },
        "user_profile": user_profile,
        "diary_dynamics": diary_dyn,
        "ai_tools_universe": ai_univ,
        "reading_and_knowledge": read_kb,
        "achievements_shadow_system": ach_sys,
        "timeline_and_quotes": timeline,
    }

    json_path = out_dir / f"annual_{args.year}_data.json"
    audit_path = out_dir / f"annual_{args.year}_audit.md"
    raw_json = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if chr(0xFFFD) in raw_json:
        print("ERROR: 检测到 U+FFFD 编码损坏字符", file=sys.stderr)
        sys.exit(1)

    json_path.write_text(raw_json, encoding="utf-8")
    write_audit_md(data, audit_path)
    print(f"WROTE_JSON: {json_path} ({json_path.stat().st_size}B)")
    print(f"WROTE_AUDIT: {audit_path} ({audit_path.stat().st_size}B)")


if __name__ == "__main__":
    main()
