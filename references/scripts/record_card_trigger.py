#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
record_card_trigger.py — Stop 钩子：立场卡"触发事件"自动登记（2026-09-22 童灵落地）

v0.2（2026-09-22 童灵 D3 根治）：适配产品 Stop 真实 transcript=`session.execution.jsonl`（顶层 type、role 在 message）——v0.1 误按 conversation-history 顶层 role 判 assistant，真实格式下恒不命中=静默空转假绿（自检拿错格式样例掩盖）。现 read 兼容双格式 + fixture 用真实格式 + 补 thinking/progress 负例。

职责：每轮对话结束(Stop)时，扫 transcript 的 assistant 正文里提及的卡号(立场卡S/技能卡K/概念卡C)，
     按 (卡号,日期,session) 幂等追加到 触发台账.md。
判据边界（锚 知识库设计哲学 原则15 / S1056 / S815）：
     本脚本记的是"AI 回应中提及了这张卡"= 可观测触发事件，⛔不判"采纳"——
     "卡是否真改变了判断"是因果不可观测项(黑盒无 prompt_logprobs)，不得由本脚本冒充。
     采纳判定仍走"人工从触发台账挑依据型→引用台账"。
自反馈污染防护（复用 audit_search_kb.strip_inject 精神）：
     注入块的 Top-3 卡号不得计入触发（否则"注入过"被虚报成"用了"）→ 先 strip_inject 再扫。
设计纪律（Hook 三纪律）：只记录不拦截 / 运行失败默认放行(exit0) / 台账路径未解析时显式失败(exit2)，禁止按占位符建目录 / 保守判定(仅 assistant 正文+strip 注入)。
跨工具中立：公共脚本住 知识联邦引擎/scripts/（顶层·2026-10-12 迁顶层），各端 Stop 钩子接入即生效。

用法：
  echo '{"transcript_path":"..."}' | python3 record_card_trigger.py
  python3 record_card_trigger.py --self-test
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys, os, re, json, subprocess
# 🆕 2026-10-03 跨平台根治：fcntl 是 Unix-only，Windows 无此模块 ⇒ 原
#   `import ..., fcntl` 在 Windows 上 **ImportError 直接崩**（platform_compat
#   「Unix-only导入无守卫」P1 项实锤）。按包内既有范式改可降级导入：
#   Unix 走 fcntl.flock；Windows 走 msvcrt.locking；两者皆无 ⇒ 不加锁。
#   ⛔ 降级代价声明（v2.2.38·#9·remediation P2-4 对齐实现）：台账追加=【整批一次 write】
#   （多卡行内存拼接后单次 f.write）——无互斥时 O_APPEND 单调用原子性仍成立；
#   ⛔改回逐行循环写必须换「临时文件+os.replace」（Windows 并发穿插风险）。
#   ⛔ 无锁不报错（守卫 fail-open 纪律·本脚本是「只记录不拦截」的观测件，
#   锁缺失不影响判据正确性，只留台账并发写的极小风险）。
try:
    import fcntl as _fcntl
except ImportError:              # Windows
    _fcntl = None
    try:
        import msvcrt as _msvcrt
    except ImportError:          # 两无（理论极端）
        _msvcrt = None
else:
    _msvcrt = None
import argparse
from collections import Counter
from datetime import datetime
sys.path.insert(0, os.path.expanduser("[记忆共享中心]/脚本中心"))
import transcript_reader as _tr  # 跨端解析·单一真源（2026-09-23 童灵根治）

LEDGER = os.environ.get("TRIGGER_LEDGER",
    os.path.expanduser("~/[日记仓库]/2-知识库/09-AI学习库/触发台账.md"))  # 2026-10-13 C''波次2迁移后路径同步·旧位 [记忆共享中心]/知识库/AI学习库/ 已退役
EVENT_LEDGER = os.environ.get("JUDGMENT_SHIFT_EVENTS", "")  # 留空时动态落到 LEDGER 同目录 .judgment_shift_events.jsonl（§二·六十三 不落缓存）
# 2026-10-13 Qoder CN 扩面（皮叔令「凡引用皆引用」·水台缺口修复）：+技能卡K +概念卡C
#   (?<![A-Za-z0-9-]) 防连字符/复合词误抓（TS-123/WS456 不是卡）；Y=蓝图索引卡（2026-10-13你定·编号批已落#Y001-047）；Z族待知识卡路线裁决后接入
CARD_RE = re.compile(r"(?<![A-Za-z0-9-])(?:立场卡#|技能卡#|概念卡#|蓝图索引卡#|#)?(S\d{3,4}|K\d{3,4}|C-?\d{2,4}|Y\d{3}|Z\d{4})")
KEY_RE = re.compile(r"#(?:S\d{3,4}|K\d{3,4}|C-?\d{2,4}|Y\d{3}|Z\d{4})")  # Z须在册否则归一出的#Z行幂等防不住（2026-10-13 self_test 7行实锤）
INJECT_MARK = "【知识库激活·确定性注入】"
_JUDGMENT_HEADER_RE = re.compile(r"【📇\s*本轮真改判断的卡】")
_TAIL_STOP_RE = re.compile(r"^(?:\[|——\s*(?:你的|AI)|```|【(?!📇)|🔖)")
_SYSLOG_SEAL_RE = re.compile(r"🔖\s*流程完成令牌[：:]\s*([0-9a-f]{8})")
_WRITE_TOOLS = frozenset({
    "write_file", "edit_file", "apply_edits",
    "Write", "Edit", "MultiEdit", "NotebookEdit",
    "create_file", "replace_file_content", "multi_replace_file_content",
})
_HOST_ALIASES = {
    "qodercn": "qoder-cn",
    "qoderdesktop": "qoder-desktop",
    "traecn": "trae-cn",
    "trae-cn": "trae-cn",
    "workbuddyai": "workbuddyai",
    "antigravity": "antigravity",
    "qwenwork": "qwenwork",
    "qoder-cn": "qoder-cn",
    "qoder-desktop": "qoder-desktop",
    "workbuddy": "workbuddy",
    "zcode": "zcode",
    "hermes": "hermes",
}
# 任务C打通第一件（2026-10-13 皮叔令「我要打通」）：书名提及→kb_no 归一（Z族入台账）
KB_MAP = os.environ.get("KB_NO_MAP",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "kb_no_map.json"))  # v2.2.38 remediation：本件邻位（端中立·与 kb_no_map.py OUT 同构）
BOOK_RE = re.compile(r"《[^》]{1,40}》-卡片\d+")
_KBMAP_STATE = "ok"  # 最近一次装载态：ok / empty / missing / corrupt（v1.x·WB端反馈#14·remediation P2-12 增 empty）


def _load_kbmap():
    """装载书名→kb_no 映射。返回 dict|None；装载态写 _KBMAP_STATE（消费方据此显形自报）。
    v1.x 改动（WB端2.2.36反馈#14 根治）：旧实现 missing/corrupt 同走静默 fail-open——
    「守卫不报错，只少干活」形态（端机装机后该件必缺：191KB 作者私人书目映射
    ⛔不随包分发·隐私隔离裁定）⇒ 端机 Z 族永久静默空转无人知晓。改：装载态外显，
    由 run() 在有书名提及但映射不可用时打印显式自报（见 _warn_kbmap）。"""
    global _KBMAP_STATE
    try:
        with open(KB_MAP, encoding="utf-8") as f:
            _d = json.load(f)
        if isinstance(_d, dict) and not _d:
            _KBMAP_STATE = "empty"  # P2-12：合法空映射（空知识池生成）——有书名提及时自报补生成
            return _d
        _KBMAP_STATE = "ok"
        return _d
    except FileNotFoundError:
        _KBMAP_STATE = "missing"
        return None   # 缺失=Z族fail-open跳过（⛔不猜号——键位不变式同族纪律）＋ 显式自报见 _warn_kbmap
    except Exception:
        _KBMAP_STATE = "corrupt"
        return None   # 损坏同上：跳过但不静默


def _warn_kbmap():
    """映射不可用时的显式自报（⛔静默——反馈#14「引用悬空但静默」形态根治）。
    仅由 run() 在 body 含《书名》-卡片N 提及时调用：无提及的常规轮不发声（零噪声）。"""
    if _KBMAP_STATE == "missing":
        sys.stderr.write(
            "⚠️ 书名归一映射缺失（%s）——请运行 kb_no_map.py 生成（生成器随包·映射数据未随包）；"
            "本轮降级不归一（Z族跳过·⛔不猜号）\n" % KB_MAP)
    elif _KBMAP_STATE == "empty":
        sys.stderr.write(
            "⚠️ 书名归一映射为空（0 条·%s）——请补生成（python3 kb_no_map.py；知识池有卡后重跑）；"
            "本轮降级不归一（Z族跳过·⛔不猜号）\n" % KB_MAP)
    elif _KBMAP_STATE == "corrupt":
        sys.stderr.write(
            "⚠️ 书名归一映射损坏（%s）——请重跑 kb_no_map.py 重建；本轮降级不归一（Z族跳过·⛔不猜号）\n"
            % KB_MAP)

# 端识别（2026-09-23 童灵·跨端累计诉求）：按 transcript 路径片段判端——
# 端专属路径是唯一可靠来源（session 名格式会漂）。台账因此看得见"哪端贡献"。
HOST_FRAGMENTS = [
    ("workbuddyai", "/.workbuddy-ai/"),
    ("workbuddy", "/.workbuddy/"),
    ("qoder-cn", "/.qoder-cn/"),
    ("qoder-desktop", "/.qoder/"),
    ("antigravity", "/.gemini/"),
    ("trae-cn", "/Trae记忆/"),
    ("trae-cn", "/.trae-cn/"),
    ("qwenwork", "/.qwenworkcn/"),
    ("zcode", "/.zcode/"),
    ("autoclaw", "/.openclaw-autoclaw/"),
    ("lobsterai", "/LobsterAI/"),
    ("dsh", "/five-layer-memory/"),
    ("hermes", "/.hermes/"),
]
# ── 布洛陀发布包·路径覆盖层 ──────────────────────────────────
# 装包时安装器生成本机实况的 path_override.py，把上面这些
# **作者态落点**（"[记忆共享中心]/…"）改成本机值或哨兵路径。
# ⛔ 本块必须留在**所有模块级常量之后**——插早了会被后面的定义覆盖回去。
# 作者侧运行（开发工具/ 下）时 path_overlay 不可达 ⇒ ImportError ⇒ 原样运行。
try:
    from path_overlay import apply_override
    apply_override(globals())
except ImportError:
    pass


class LedgerPathError(RuntimeError):
    pass


_DIARY_PLACEHOLDER = "[" + "日记仓库" + "]"


def _ledger_path():
    path = os.path.expanduser(os.path.expandvars(str(LEDGER)))
    if not path:
        raise LedgerPathError("TRIGGER_LEDGER 为空")
    if _DIARY_PLACEHOLDER in path:
        raise LedgerPathError("触发台账路径仍含未解析占位符: %s" % path)
    return path


def _event_ledger_path():
    raw = os.environ.get("JUDGMENT_SHIFT_EVENTS") or EVENT_LEDGER
    if raw:
        return os.path.expanduser(os.path.expandvars(str(raw)))
    return os.path.join(os.path.dirname(_ledger_path()), ".judgment_shift_events.jsonl")


def _normalize_host(raw):
    key = (raw or "").strip().lower()
    if not key:
        return ""
    return _HOST_ALIASES.get(key, key)


def detect_host(transcript_path):
    p = str(transcript_path or "").replace("\\", "/")
    for host, frag in HOST_FRAGMENTS:
        if frag in p:
            return host
    return "unknown"


def _resolve_host(transcript_path, host_hint=""):
    explicit = _normalize_host(host_hint or os.environ.get("TRIGGER_HOST") or "")
    if explicit:
        return explicit
    detected = detect_host(transcript_path)
    if detected != "unknown":
        return detected
    fallback = _normalize_host(os.environ.get("DOENGLINGZ_SRC") or "")
    return fallback or "unknown"


def _locked_append_text(path, text):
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


_LEAD_CARD_RE = re.compile(r"^\s*(?:[-*•]\s*)?(?:[「『【\[]\s*)?(?:立场卡#|技能卡#|概念卡#|蓝图索引卡#|#)(S\d{3,4}|K\d{3,4}|C-?\d{2,4}|Y\d{3}|Z\d{4})")


def extract_judgment_shifts(messages):
    """从 assistant 回复列表提取【📇 本轮真改判断的卡】真实改判卡号与说明。
    返回 {card_id: reason}，自动跳过「本轮无卡改变判断」、占位模板、「未采用」与说明句中顺带提及的对比卡。
    """
    shifts = {}
    for msg in messages:
        clean = strip_inject(msg or "")
        lines = clean.splitlines()
        i = 0
        while i < len(lines):
            if not _JUDGMENT_HEADER_RE.search(lines[i]):
                i += 1
                continue
            block_lines = []
            # 同一行冒号后若有内容也保留
            after = _JUDGMENT_HEADER_RE.split(lines[i], maxsplit=1)[-1].strip(" ：:")
            if after:
                block_lines.append(after)
            i += 1
            while i < len(lines):
                ln = lines[i].strip()
                if not ln:
                    if block_lines:
                        break
                    i += 1
                    continue
                if _TAIL_STOP_RE.match(ln):
                    break
                block_lines.append(ln)
                i += 1
            block_text = "\n".join(block_lines)
            if not block_text or "本轮无卡改变判断" in block_text:
                continue
            for idx_b, ln in enumerate(block_lines):
                if any(skip in ln for skip in ("未采用", "#编号", "模板", "占位")):
                    continue
                nxt = block_lines[idx_b + 1] if idx_b + 1 < len(block_lines) else ""
                if nxt and "未采用" in nxt:
                    continue
                m_lead = _LEAD_CARD_RE.match(ln)
                if not m_lead:
                    continue
                cid = "#" + m_lead.group(1)
                # 若本行只有「#编号·标题」，拼接紧邻下一行非卡号说明
                reason = ln
                if nxt and not _LEAD_CARD_RE.match(nxt) and "本轮无卡改变判断" not in nxt:
                    reason = f"{ln} {nxt}"
                reason = re.sub(r"\s+", " ", reason).strip()[:160]
                shifts[cid] = reason
    return shifts


def _detect_deliverables(transcript_path):
    """基于 transcript_reader.tool_calls() 检测真实写/改文件产出物（排除临时/探针/自检路径）。"""
    written = []
    try:
        calls = _tr.tool_calls(transcript_path)
    except Exception:
        calls = []
    for call in calls:
        name = str(call.get("tool") or "")
        if name not in _WRITE_TOOLS:
            continue
        inp = call.get("input") or {}
        if not isinstance(inp, dict):
            continue
        candidates = []
        for key in ("Path", "path", "file_path", "TargetFile", "target_file"):
            v = inp.get(key)
            if isinstance(v, str) and v.strip():
                candidates.append(v.strip().strip('"'))
        if isinstance(inp.get("edits"), list):
            for ed in inp["edits"]:
                if isinstance(ed, dict) and isinstance(ed.get("path"), str) and ed["path"].strip():
                    candidates.append(ed["path"].strip().strip('"'))
        if not candidates and name in _WRITE_TOOLS:
            written.append(f"<{name}>")
            continue
        for p in candidates:
            low = p.lower()
            if any(skip in low for skip in ("/tmp/", "/var/folders/", "selftest", "hookargs-probe", "probe")):
                continue
            if p not in written:
                written.append(p)
    return written[:10]


def _extract_syslog_seals(body):
    """提取本会话 assistant 正文中继的 append_log_entry.py 流程完成令牌（跳过引用块行）。"""
    seals = []
    for ln in (body or "").splitlines():
        if ln.lstrip().startswith(">"):
            continue
        for tok in _SYSLOG_SEAL_RE.findall(ln):
            if tok not in seals:
                seals.append(tok)
    return seals[:10]


def _load_event_keys(path):
    """返回 {(card, date, session): bool(已具产出物背书)}，支持同会话后续轮次从无证补升有证。"""
    keys = {}
    if not os.path.isfile(path):
        return keys
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    k = (str(d.get("card") or ""), str(d.get("date") or ""), str(d.get("session") or ""))
                    proven = bool(d.get("has_write_tool") and d.get("written_files")) or bool(d.get("syslog_seals"))
                    keys[k] = keys.get(k, False) or proven
                except Exception:
                    continue
    except Exception:
        pass
    return keys


def strip_inject(text):
    """剥离知识注入块（含标记的整段到下一个【标记/结尾）——自反馈污染防护"""
    if INJECT_MARK not in text:
        return text
    parts = text.split(INJECT_MARK)
    out = [parts[0]]
    for p in parts[1:]:
        cut = p.find("【")
        out.append(p if cut == -1 else p[cut:])
    return "".join(out)


def read_assistant_text(path):
    """读 transcript → 拼接全部 assistant 正文（行损坏跳过）。

    2026-09-23 童灵根治：原实现把 content 路径写死 `d["message"]["content"]`，
    而 WorkBuddy 端 transcript 为**顶层** role/content → WB 端解析 0 条、
    fail-open 静默空转（实测 3 个真实会话均 0 段）。端差异已收口到
    `transcript_reader.locate()`，本函数退化为一行调用。
    """
    return "\n".join(_tr.assistant_texts(path))


def load_keys(path=None):
    """读台账已有 (卡号,日期,session) 键集，用于幂等"""
    path = _ledger_path() if path is None else path
    keys = set()
    if not os.path.exists(path):
        return keys
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("|") and KEY_RE.search(line):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 3 and KEY_RE.match(cells[0]):
                    keys.add((cells[0], cells[1], cells[2]))
    return keys


def run(transcript_path, session_hint="", host_hint=""):
    if not transcript_path or not os.path.isfile(transcript_path):
        return 0
    raw_text = read_assistant_text(transcript_path)
    body = strip_inject(raw_text)
    if not body:
        return 0
    date = datetime.now().strftime("%Y-%m-%d")
    session = session_hint or os.path.splitext(os.path.basename(transcript_path))[0][:16]
    cnt = Counter("#" + c for c in CARD_RE.findall(body))
    judgment_shifts = extract_judgment_shifts([body])
    for jc in judgment_shifts:
        cnt.setdefault(jc, 1)
    _kb = _load_kbmap()
    if _kb is None and BOOK_RE.search(body):
        _warn_kbmap()  # v1.x·WB端反馈#14：有书名提及但映射不可用 → 显式自报+本轮降级不归一（⛔静默）
    elif _kb is not None and not _kb and BOOK_RE.search(body):
        _warn_kbmap()  # P2-12：合法空映射（空知识池生成）→ 同样自报补生成（⛔静默空转）
    if _kb:
        for _mt in BOOK_RE.findall(body):
            _z = _kb.get(_mt)
            if _z:
                cnt[_z] += 1
    if not cnt:
        return 0
    ledger = _ledger_path()
    keys = load_keys(ledger)
    new = [(card, n) for card, n in cnt.items() if (card, date, session) not in keys]
    host = _resolve_host(transcript_path, host_hint=host_hint)
    if new:
        # v2.2.38 remediation P2-4：多卡行内存拼成单字符串一次 write（与 #9 声明对齐——
        #   fcntl/msvcrt 皆缺的平台下【单次 write】原子性成立；多行循环写=穿插风险）。
        rows_text = "".join(
            "| {} | {} | {} | {} | {} | {} |\n".format(
                card, date, session, n,
                "判断卡改判" if card in judgment_shifts else "输出提及",
                host,
            )
            for card, n in new
        )
        _locked_append_text(ledger, rows_text)
    if judgment_shifts:
        ev_path = _event_ledger_path()
        ev_keys = _load_event_keys(ev_path)
        written = _detect_deliverables(transcript_path)
        seals = _extract_syslog_seals(body)
        has_proof_now = bool(written) or bool(seals)
        ev_new = [
            (c, r) for c, r in judgment_shifts.items()
            if (c, date, session) not in ev_keys or (not ev_keys[(c, date, session)] and has_proof_now)
        ]
        if ev_new:
            ts = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
            lines = "".join(
                json.dumps({
                    "ts": ts,
                    "date": date,
                    "session": session,
                    "host": host,
                    "card": c,
                    "reason": r,
                    "has_write_tool": bool(written),
                    "written_files": written,
                    "syslog_seals": seals,
                    "transcript_path": str(transcript_path),
                }, ensure_ascii=False) + "\n"
                for c, r in ev_new
            )
            _locked_append_text(ev_path, lines)
            _maybe_promote(date, ev_path, session)
    return 0


def _maybe_promote(date_str, ev_path, session):
    """Stop 落盘改判事件后即时尝试一次轻量闭环（只扫当日+跳过全库依据链，fail-open <1s）。"""
    if os.environ.get("PROMOTE_ON_TRIGGER") == "0" or os.environ.get("HOOK_PROTOCOL_TEST") == "1":
        return
    if "selftest" in (session or "").lower():
        return
    low_ev = (ev_path or "").lower()
    if any(t in low_ev for t in ("/tmp/", "/var/folders/", "selftest")):
        return
    _cands = [os.path.join(os.path.dirname(os.path.abspath(__file__)),
               "知识联邦引擎", "scripts", "promote_card_citations.py")]
    _rp = os.environ.get("BULUOTUO_RUNTIME_PATHS")
    if _rp and os.path.isfile(_rp):
        try:
            import json as _json
            _kb = (_json.load(open(_rp, encoding="utf-8")) or {}).get("kb_engine")
            if _kb:
                _cands.append(os.path.join(_kb, "scripts", "promote_card_citations.py"))
        except Exception:
            pass
    promote_script = next((p for p in _cands if os.path.isfile(p)), None)
    if not promote_script:
        print("[PROMOTE:SKIP] promote_card_citations.py 两处候选均不可达", file=sys.stderr)
        return
    try:
        env = os.environ.copy()
        env["JUDGMENT_SHIFT_EVENTS"] = ev_path
        cmd = [sys.executable, promote_script, "--skip-scan-citations", "--date", date_str]
        if os.environ.get("PROMOTE_SYNC") == "1":
            subprocess.run(
                cmd,
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=30, env=env,
            )
        else:
            # 2026-12-25 P1 活体防腐：有新改判引用时 promote 会串联 derive+sync 扫 1385+ 卡，
            # 耗时常超 8s 导致 Stop 钩子（adapter 10s 墙）反复报 TimeoutExpired。改为独立会话后台拉起
            # （promote 内自带 fcntl/msvcrt 写锁幂等），Stop 钩子毫秒级返回零阻塞。
            detach_kw = ({"creationflags": 0x00000008 | 0x00000200}
                         if os.name == "nt" else {"start_new_session": True})
            subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
                **detach_kw,
            )
    except Exception as _e:
        print("[PROMOTE:WARN] 改判卡晋升回调失败(%s): %s" % (type(_e).__name__, _e),
              file=sys.stderr)


def self_test():
    import tempfile
    d = tempfile.mkdtemp()
    tp = os.path.join(d, "sess_selftest.jsonl")
    with open(tp, "w", encoding="utf-8") as f:
        # 真实 session.execution.jsonl 格式：role 在 message、type 在顶层
        f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "这也印证了 S922 的正向应用和 #S815 的边界，技能卡#K007 的三源闭环与概念卡C-048 的同步文档闸，蓝图索引卡#Y001 的格式规范，还引用了《借势》-卡片1 的借定势。不涉及 TS-123 或 WS456。"}]}}) + "\n")
        # thinking 元素（无 text）不算对外输出 → S888 不得计入
        f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "thinking", "thinking": "内部想到 S888"}]}}) + "\n")
        # progress 行非 assistant → 跳过
        f.write(json.dumps({"type": "progress", "data": {"note": "S999"}}) + "\n")
        # user 注入块含 S777 → strip_inject 后不得计入
        f.write(json.dumps({"type": "user", "message": {"role": "user", "content": [
            {"type": "text", "text": "【知识库激活·确定性注入】命中 立场卡#S777 \n实际正文"}]}}) + "\n")
    globals()["LEDGER"] = os.path.join(d, "t.md")
    _mapfix = os.path.join(d, "kbmap.json")
    json.dump({"《借势》-卡片1": "#Z0001"}, open(_mapfix, "w", encoding="utf-8"))
    globals()["KB_MAP"] = _mapfix
    run(tp, "selftest")
    run(tp, "selftest")  # 第二次应幂等·不重复追加
    txt = open(LEDGER, encoding="utf-8").read()
    assert "#S922" in txt and "#S815" in txt, "应记录正文提及的卡"
    assert "#K007" in txt and "#C-048" in txt, "扩面：技能卡/概念卡应记录（你口径2026-10-13）"
    assert "#Y001" in txt, "蓝图索引卡Y族应记录（编号批2026-10-13）"
    assert "#Z0001" in txt, "书名提及应归一为kb_no入账（任务C遗留①2026-10-13）"
    assert "#S123" not in txt and "#S456" not in txt and "#C-123" not in txt, "TS-123/WS456 类连字符词不得误记"
    assert "#S777" not in txt, "注入块卡号不得计入触发(strip_inject)"
    assert "#S888" not in txt, "thinking 内部思考不得计入对外提及"
    assert "#S999" not in txt, "progress/非assistant 行不得计入"
    assert txt.count("#S922") == 1, "重跑须幂等不重复"
    # 端识别 + 端列（2026-09-23 跨端累计诉求）
    assert detect_host("/x/.workbuddy/projects/a.jsonl") == "workbuddy"
    assert detect_host("/x/.qoder-cn/sess.jsonl") == "qoder-cn"
    assert detect_host("/tmp/none.jsonl") == "unknown"
    assert txt.count("输出提及") == 6, "六张卡应各写一行"
    assert "| unknown |" in txt, "端列应落盘（tempfile 路径非端专属）"
    # ── §3.9 变异自检（守卫编写规范·出厂第一个跑的是变异测试）──────────────────────
    #   可置假对象=strip_inject（自反馈污染防护的唯一执行位）。置哑后注入块里的 #S777
    #   必然混进台账 ⇒ 说明上面那条「注入块卡号不得计入」断言真的有检出力，不是恒真。
    #   ⚠️ 承接标记 MUT:OK 由本结果派生（2026-10-01 补·此前本件长期 🔴「新守卫缺变异自检」：
    #   断言写得齐、变异没跑过 ⇒ 聚合器看不见"变异跑过"的痕迹，该红按设计正确）。
    #   ⚠️ 探针对象选址（2026-10-01 实测后改判·原方案被自己的变异测试否掉）：
    #     第一版置哑的是 strip_inject，结果 S777 并没有混入 ⇒ 说明"注入块卡号不入账"这条断言
    #     实际由 **role 过滤**（read_assistant_text）承重，strip_inject 在该形态下不承重＝探针没牙。
    #     另立实测（不在本件内改判据）：strip_inject 对"标记后无下一个【"的单块形态**不剥离**
    #     （cut==-1 分支保留整段）⇒ 其有效性依赖注入块的排列顺序，已立案观察，⛔不顺手改匹配
    #     （铁律-020：改匹配须先 dry-run 量化命中面，跨端顺序样本未测齐）。
    #     现置哑对象＝本件自己的文本读取位 `read_assistant_text`（本件符号·⛔不动跨端原语
    #     transcript_reader.assistant_texts），让它把非 assistant 行也读进来。
    _real_rat = globals()["read_assistant_text"]
    def _blind(path):
        out = []
        for line in open(path, encoding="utf-8"):
            try:
                out.append(json.dumps(json.loads(line), ensure_ascii=False))
            except Exception:
                continue
        return "\n".join(out)
    globals()["read_assistant_text"] = _blind
    globals()["LEDGER"] = os.path.join(d, "t_mut.md")
    try:
        run(tp, "selftest-mut")
        _mtxt = open(LEDGER, encoding="utf-8").read()
    finally:
        globals()["read_assistant_text"] = _real_rat
        globals()["LEDGER"] = os.path.join(d, "t.md")
    _caught = "#S777" in _mtxt or "#S888" in _mtxt or "#S999" in _mtxt
    print("  %s MUT:%s 文本读取位置哑 → 注入/thinking/progress 卡号混入（混入=%s/%s/%s）"
          % ("✅" if _caught else "❌", "OK" if _caught else "FAIL",
             "#S777" in _mtxt, "#S888" in _mtxt, "#S999" in _mtxt))
    _bad = os.path.join(d, _DIARY_PLACEHOLDER, "触发台账.md")
    globals()["LEDGER"] = _bad
    try:
        try:
            run(tp, "selftest-badpath")
        except LedgerPathError:
            pass
        else:
            raise AssertionError("未解析占位符必须抛 LedgerPathError")
        if os.path.exists(os.path.dirname(_bad)):
            raise AssertionError("未解析占位符不得创建目录")
    finally:
        globals()["LEDGER"] = os.path.join(d, "t.md")
    print("  ✅ PATH:GUARD 未解析占位符→报错且不建目录")
    # ── v1.x 映射缺失/损坏显形自报（WB端2.2.36反馈#14 第二项·双向夹具）──────────
    import io as _io
    _real_map = globals()["KB_MAP"]
    try:
        globals()["KB_MAP"] = os.path.join(d, "不存在_kb_no_map.json")
        globals()["_KBMAP_STATE"] = "ok"
        _err = _io.StringIO()
        _old_err = sys.stderr
        sys.stderr = _err
        try:
            run(tp, "selftest-nomap")
        finally:
            sys.stderr = _old_err
        _e1 = _err.getvalue()
        print("  %s MAP:缺失态→显式自报且有书名提及才发声（命中=%s）"
              % ("✅" if ("书名归一映射缺失" in _e1 and "kb_no_map.py" in _e1) else "❌",
                 "书名归一映射缺失" in _e1))
        # 无书名提及的常规轮不发声（零噪声判据）
        _tp2 = os.path.join(d, "sess_nobook.jsonl")
        with open(_tp2, "w", encoding="utf-8") as _f2:
            _f2.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "text", "text": "普通轮无书名提及，仅 S001"}]}}) + "\n")
        globals()["LEDGER"] = os.path.join(d, "t2.md")
        _err2 = _io.StringIO()
        sys.stderr = _err2
        try:
            run(_tp2, "selftest-nobook")
        finally:
            sys.stderr = _old_err
        _e2 = _err2.getvalue()
        print("  %s MAP:无书名提及轮→零噪声不发声"
              % ("✅" if "书名归一映射缺失" not in _e2 else "❌"))
        # 损坏态
        _bad_map = os.path.join(d, "bad_kbm.json")
        open(_bad_map, "w", encoding="utf-8").write("{not-json")
        globals()["KB_MAP"] = _bad_map
        globals()["_KBMAP_STATE"] = "ok"
        _err3 = _io.StringIO()
        sys.stderr = _err3
        try:
            run(tp, "selftest-badmap")
        finally:
            sys.stderr = _old_err
        _e3 = _err3.getvalue()
        print("  %s MAP:损坏态→显式自报（命中=%s）"
              % ("✅" if "书名归一映射损坏" in _e3 else "❌", "书名归一映射损坏" in _e3))
    finally:
        globals()["KB_MAP"] = _real_map
        globals()["LEDGER"] = os.path.join(d, "t.md")
    print("[PASS] self-test OK\n" + txt)
    # ── v1.1 扩展断言：【📇 本轮真改判断的卡】提取 + 新端 host 识别 + 产出物检测 ──
    assert detect_host("/x/.gemini/cache/a.jsonl") == "antigravity"
    assert detect_host("/x/Trae记忆/transcripts/a.jsonl") == "trae-cn"
    assert detect_host("/x/.qwenworkcn/s.jsonl") == "qwenwork"
    _tp_js = os.path.join(d, "sess_judgment.jsonl")
    with open(_tp_js, "w", encoding="utf-8") as _fj:
        _fj.write(json.dumps({"role": "assistant", "content": [
            {"type": "tool_use", "name": "edit_file", "input": {"Path": "/work/project/demo.md"}},
            {"type": "text", "text": "正文提到 S001。\n\n【📇 本轮真改判断的卡】\n#S1122·时间陌生化与隔夜复核（2026-12-13 · 实践）\n在定稿前强制拉长隔夜复核窗口，推翻当天直接发布。\n#S002\n未采用\n\n[🔧 | 测试 | 2026-12-14 09:00]\n"}
        ]}, ensure_ascii=False) + "\n")
        _fj.write(json.dumps({"role": "assistant", "content": "第二轮补充\n\n【📇 本轮真改判断的卡】\n本轮无卡改变判断\n"}, ensure_ascii=False) + "\n")
    _js_ledger = os.path.join(d, "t_js.md")
    _js_events = os.path.join(d, "ev_js.jsonl")
    _real_ev = globals()["EVENT_LEDGER"]
    _real_prom = os.environ.get("PROMOTE_ON_TRIGGER")
    globals()["LEDGER"] = _js_ledger
    globals()["EVENT_LEDGER"] = _js_events
    os.environ["PROMOTE_ON_TRIGGER"] = "0"
    try:
        run(_tp_js, "selftest-js", host_hint="antigravity")
        run(_tp_js, "selftest-js", host_hint="antigravity")  # 幂等
        _jtxt = open(_js_ledger, encoding="utf-8").read()
        _evlines = [json.loads(x) for x in open(_js_events, encoding="utf-8").read().splitlines() if x.strip()]
        assert "| #S1122 |" in _jtxt and "判断卡改判" in _jtxt and "| antigravity |" in _jtxt
        assert "| #S001 |" in _jtxt and "输出提及" in _jtxt
        assert len(_evlines) == 1 and _evlines[0]["card"] == "#S1122" and _evlines[0]["has_write_tool"] is True
        # 多轮升级与 syslog_seals 提取（跳过引用行 >）
        _tp_seal = os.path.join(d, "sess_seal.jsonl")
        with open(_tp_seal, "w", encoding="utf-8") as _fs:
            _fs.write(json.dumps({"role": "assistant", "content": "> 🔖 流程完成令牌：00000000\n\n【📇 本轮真改判断的卡】\n#S999·先论后做\n首轮纯讨论改判。\n"}, ensure_ascii=False) + "\n")
        run(_tp_seal, "selftest-seal", host_hint="qoder-desktop")
        with open(_tp_seal, "a", encoding="utf-8") as _fs:
            _fs.write(json.dumps({"role": "assistant", "content": "已补系统日志。\n```diff\n🔖 流程完成令牌：abcd1234\n```\n"}, ensure_ascii=False) + "\n")
        run(_tp_seal, "selftest-seal", host_hint="qoder-desktop")
        run(_tp_seal, "selftest-seal", host_hint="qoder-desktop")  # 已具 seal 证后重跑必须幂等
        _seal_evs = [json.loads(x) for x in open(_js_events, encoding="utf-8").read().splitlines() if "selftest-seal" in x]
        assert len(_seal_evs) == 2 and _seal_evs[0]["syslog_seals"] == [] and _seal_evs[1]["syslog_seals"] == ["abcd1234"]
    finally:
        if _real_prom is None:
            os.environ.pop("PROMOTE_ON_TRIGGER", None)
        else:
            os.environ["PROMOTE_ON_TRIGGER"] = _real_prom
        globals()["EVENT_LEDGER"] = _real_ev
        globals()["LEDGER"] = os.path.join(d, "t.md")
    print("  ✅ JUDGMENT:【📇 本轮真改判断的卡】提取 + 幂等 + 产出物绑定通过")
    return 0 if _caught else 1


def _host_mounted(host, cfg_path, cfg_txt):
    """检查宿主配置及其间接聚合器/适配器是否实挂 record_card_trigger。"""
    if "record_card_trigger" in cfg_txt:
        return True
    extra_probes = {
        # 作者布局路径仅作「兼容探测」：os.path.isfile 缺失即跳过，doctor() 对该端按未挂载如实显形
        # （⛔不作为唯一真源，端用户机布局不同也不会误报挂载）。
        "qoder-cn": [os.path.expanduser("~/.qoder-cn/stop_hooks_registry.json")],
        "workbuddy": [os.path.expanduser("~/WorkBuddy/开发/p2_hook_aggregator/stop_hooks_registry.json")],  # ratchet:allow-sibling
        "qoder-desktop": [os.path.expanduser("~/.qoder/stop_chain_manifest.json")],
        "antigravity": [os.path.expanduser("[记忆共享中心]/脚本中心/antigravity_hook_adapter.py")],
        "hermes": [
            os.path.expanduser("~/.hermes/plugins/route-audit-hook/__init__.py"),
            os.path.expanduser("[记忆共享中心]/脚本中心/知识联邦引擎/scripts/_hermes_transcript_adapter.py"),
        ],
    }
    for ep in extra_probes.get(host, []):
        if os.path.isfile(ep):
            try:
                if "record_card_trigger" in open(ep, encoding="utf-8", errors="ignore").read():
                    return True
            except Exception:
                pass
    return False


def doctor():
    """端覆盖度自检（2026-09-23 童灵根治·防「挂着却空转」复发·v1.1 支持聚合器/适配器穿透识别）。

    ① 各端运行时配置是否挂了本钩子 ② 台账里各端贡献行数
    ③ 已挂但零贡献 → 显形提示（advisory·不阻断）
    动机：本机制的第一次失效（WB 端解析 0/304）**没有任何告警**——fail-open 是
    对话安全的正确设计，但必须补一个"显形"出口，否则同类失效永远靠人偶然发现。
    """
    try:
        from guard_doc_consistency import HOST_CONFIGS   # 跨端宿主 SSOT·不造第二套
    except Exception:
        HOST_CONFIGS = {
            "workbuddy": os.path.expanduser("~/.workbuddy/settings.json"),
            "qoder-cn": os.path.expanduser("~/.qoder-cn/settings.json"),
        }
    print("== 立场卡触发台账 · 端覆盖度自检 ==")
    mounted, absent, missing_file = [], [], []
    for host, path in sorted(HOST_CONFIGS.items()):
        try:
            txt = open(path, encoding="utf-8").read()
        except Exception:
            missing_file.append(host)      # 本机未装该端 → 非缺陷，如实分类
            continue
        (mounted if _host_mounted(host, path, txt) else absent).append(host)
    print("  已挂本钩子:", ", ".join(mounted) or "(无)")
    print("  已装未挂:", ", ".join(absent) or "(无)")
    print("  本机无此端:", ", ".join(missing_file) or "(无)")

    dist = Counter()
    ledger = _ledger_path()
    if os.path.exists(ledger):
        with open(ledger, encoding="utf-8") as f:
            for line in f:
                if line.startswith("|") and ("#S" in line or "#K" in line or "#C" in line or "#Y" in line):
                    cells = [c.strip() for c in line.strip().strip("|").split("|")]
                    dist[cells[5] if len(cells) > 5 else "未标注端(QCN旧行)"] += 1
    # 旧行（本列引入前的历史行）无端列 → 按 session 命名推断（task-* 为 Qoder CN 会话名）
    legacy = dist.pop("未标注端(QCN旧行)", 0)
    if legacy:
        dist["qoder-cn(旧行推断)"] = legacy
    print("  台账端分布:", dict(dist) or "(空)")

    silent = [h for h in mounted if not any(k.startswith(h) for k in dist)]
    if silent:
        print("  ⚠️ 已挂但台账零贡献:", ", ".join(silent),
              "→ 长期为零须查 Stop payload 是否含 transcript_path（防静默空转）")
    else:
        print("  ✅ 已挂各端均有台账贡献")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Stop 钩子：立场卡/技能卡/概念卡触发事件与改判声明自动采集")
    ap.add_argument("--self-test", action="store_true", help="运行隔离自测与变异测试")
    ap.add_argument("--doctor", action="store_true", help="跨端覆盖度与台账贡献自检")
    ap.add_argument("--host", default="", help="显式指定端名（覆盖路径探测）")
    args, _ = ap.parse_known_args()
    if args.self_test:
        sys.exit(self_test())
    if args.doctor:
        sys.exit(doctor())
    try:
        if hasattr(sys.stdin, "reconfigure"): sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = "" if sys.stdin.isatty() else sys.stdin.read()
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            payload = {}
        tp = payload.get("transcript_path") or payload.get("transcriptPath") or ""
        sid = str(payload.get("session_id") or payload.get("conversationId") or "")
        sys.exit(run(tp, sid[:16], host_hint=args.host))
    except LedgerPathError as e:
        sys.stderr.write("record_card_trigger path-error: %s\n" % e)
        sys.exit(2)
    except Exception as e:
        sys.stderr.write("record_card_trigger fail-open: %s\n" % e)
        sys.exit(0)
