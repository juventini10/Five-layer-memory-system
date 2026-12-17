#!/usr/bin/env python3
# version: v0.6.3（2026-12-13·Qoder Desktop·正门自锁根治＋格式盲区显形＋CLI 接线反向根治；逐版沿革见下方注释块）
# v0.6.3（2026-12-13 23:4x·Qoder Desktop·正门自锁根治）：写后回读复验原拿 `TTL_CLASS_DAYS[k]`
#   （分档默认）当基准，与同版引入的「件内自声明优先」互斥——`> TTL: 90d｜复审节拍90d` 的件
#   （铁律版）expected_days=90≠spec 默认 365 ⇒ 断言恒假 ⇒ 先写后滚，正门对该件永久不可用，
#   临期戳只剩「⛔手改」一条路（§十四 律三·有提醒无出口的第三实例）。改判基准为**本轮实际节拍**
#   decl_map[ln]==days；夹具补 T15（件内声明 90d 的 spec 戳必须真写成功·旧版此处必 rc=6 回滚）。
#   v0.6.2（2026-12-13 23:4x·Qoder Desktop·正门格式盲区显形）：实测 `--renew` 对「三明智设计通用规范:157」这类
#   合并式括号戳打「无匹配戳（0 改）」，而 `--check` 同一刻把它报成临期——读侧松尺 ⊃ 写侧正门（§十四 律三·
#   同族第二实例）。本版不改 STAMP_RE（收编 123 条戳会牵动分档/漂移读数与多端 hook，属独立批次），
#   只补显形腿：正门遇到格式外的到期/临期戳时打出行号＋两条合法出口，⛔让「我改不了」冒充「没东西要改」。
#   夹具补 T13/T14（有盲区必显形·无盲区不误显形）。原 v0.6.1（2026-12-13·Qoder Desktop·自逮接线缺陷）：CLI 原写 `due_only="--due-only" in argv`——函数签名默认 True（安全）而命令行默认 False（整档迁移），即「危险档才是默认」，与件头/规范承诺的「默认只碰到期/临期面」相反；且规范里宣称的 `--all` 旗标根本不存在。本版改为 `due_only="--all" not in argv`，用法串与 docstring 同步；夹具补 T11/T12（子进程走真实入口）＋变异钉 MUT-WIRING——原因是原夹具直调函数，测不到 CLI 接线层（§十五 律四延伸：尺的命中面须含生产入口）。
# v0.6（2026-12-13·Qoder Desktop·皮叔令「规范正文 TTL 按符合愿景的最优解根治」）：节拍值原先逐条手抄且零消费者（`TTL: 90d` 字面全库无人读，机器只认日期）⇒ 改日期＝把同一颗雷推迟 90 天。本版把节拍收敛为脚本内唯一住所 `TTL_CLASS_DAYS`（正文类/实证类分档），并补正门 `--renew`：日期与字面同源机械改写＋复审依据必填＋改前备份＋写后回读复验；`--check` 增分档读数与「字面≠分档」漂移显形（原 90d 字面自此有消费者）。原 v0.5（2026-12-13·Qoder Desktop·读窗普查根治）：记忆规则面取消 800 字节头窗——TTL 戳实测密集分布在正文（详解存档版 11 条中 10 条在 800 窗外，最远 byte 34933），旧实现扫到 61/71 即静默漏 10 条到期；且 read_text 本就整档读入，800 窗未省任何 IO。守卫编写规范 §十五 律一①全量读。原 v0.4（2026-11-30·铁律审计接线）：铁律版正文 TTL 入扫描域（whole=True·仅收行内含 TTL 的匹配，避免描述性「过期」误报）；原 v0.3（2026-10-22·皮叔问「90天谁记得」）：扫描域扩到 记忆蓝图/**（正文内 TTL，含 2026-10-22 转正条文）+ 到期前 7 天预警 + --check 人工/CI 校验口；原 v0.2：输出协议委托 hook_protocol
"""ttl_expiry_guard.py — UserPromptSubmit 钩子：规则文件 TTL 过期/临期自动提醒（每会话首prompt一次）。
扫描 记忆规则/*.md + 记忆蓝图/**/*.md 全文（匹配「过期：YYYY-MM-DD」）→ 已过期或 7 天内到期则注入提醒；否则静默。
--check：人工/CI 校验口（列出全部 TTL + 分档读数，有已过期 exit 1）。
--renew PATH [--kind spec|evidence|all] [--all] --note 依据 [--dry-run]：到期复审正门（⛔手改日期）。默认只重签到期/临期面，加 --all 才整档迁移。
防重入：cache/ttl-expiry/<sid>.json。异常 exit 0。"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys as _sys, os as _os; _SCROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _SCROOT in _sys.path or _sys.path.insert(1, _SCROOT)  # sc-rootfix-20261014 域搬补路
import json, os, re, sys
from datetime import datetime, timedelta
from pathlib import Path

RULES_DIR = Path(os.path.expanduser("[记忆共享中心]/记忆规则"))
BLUEPRINT_DIR = Path(os.path.expanduser("[记忆共享中心]/记忆蓝图"))
SOON_DAYS = int(os.environ.get("TTL_SOON_DAYS", "7"))
STATE_DIR = Path(os.environ.get("WORKBUDDY_CONFIG_DIR") or (Path.home() / ".workbuddy")) / "cache/ttl-expiry"

# ── v0.6 节拍分档：数值唯一住所＝本常量（规范文件只写指针，复述数字＝第二本账）
# spec＝规范正文条款（改一次管长期，365d）；evidence＝[来源: 成长箱反哺] 实证戳（经验会随实践褪色，90d）。
TTL_CLASS_DAYS = {
    "spec": int(os.environ.get("TTL_SPEC_DAYS", "365")),
    "evidence": int(os.environ.get("TTL_EVID_DAYS", "90")),
}
# 权威方括号戳形态：[TTL: 90d | 过期: 2026-12-17]；规则文件头的自声明形态（`> TTL: 90d 🔥 | …`）
# 件内自带「复审节拍」声明，不归本分档管——故只认方括号，避免把件内声明判成漂移。
STAMP_RE = re.compile(r"\[TTL:\s*(\d+)d(\s*\|\s*过期[:：]\s*)(\d{4}-\d{2}-\d{2})")
DUE_RE = re.compile(r"过期[:：]\s*(\d{4}-\d{2}-\d{2})")
FORBIDDEN_DIR_WORDS = ("安装发布", "发布包", "记忆琥珀", "/归档", "_archive", "Trash", "__pycache__")
# 件内自声明节拍优先级高于分档（实证：铁律版/摘要版/详解版头部 `> TTL: 90d …  复审节拍90d
# 写入日=内容最后改动日·不随复审刷新·防假戳`——把 25 条正文类戳一律判成"漂移"是假红风暴，
# 分档只补「件内没声明」的空白，⛔覆盖件内已声明的规则。
FILE_CADENCE_RE = re.compile(r"^\s*>.*?(?:TTL[:：]\s*|复审节拍)\s*(\d+)\s*d", re.M)
_CADENCE_CACHE = {}
AMBER_DIR = Path(os.environ.get("TTL_AMBER_DIR") or os.path.expanduser("[记忆共享中心]/记忆琥珀"))  # 备份落保险库，⛔原地 .bak（v1.2.327 律）


def file_cadence(path):
    """件内头部自声明的复审节拍（天）；无声明 → None（回落分档）。"""
    key = str(path)
    if key in _CADENCE_CACHE:
        return _CADENCE_CACHE[key]
    try:
        head = "\n".join(Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[:40])
    except Exception:
        head = ""
    m = FILE_CADENCE_RE.search(head)
    val = int(m.group(1)) if m else None
    _CADENCE_CACHE[key] = val
    return val


def expected_days(path, kind):
    return file_cadence(path) or TTL_CLASS_DAYS[kind]


def stamp_kind(line):
    return "evidence" if "来源" in line else "spec"


def scan_stamps(path):
    """→ [(lineno, declared_days, due_date, kind, line)]，仅方括号权威格式。"""
    out = []
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return out
    for ln, line in enumerate(lines, 1):
        for m in STAMP_RE.finditer(line):
            out.append((ln, int(m.group(1)), m.group(3), stamp_kind(line), line))
    return out


def iter_md_files():
    if RULES_DIR.is_dir():
        for p in sorted(RULES_DIR.glob("*.md")):
            yield p
    if BLUEPRINT_DIR.is_dir():
        for dp, dns, fns in os.walk(BLUEPRINT_DIR):
            dns[:] = [d for d in dns if d not in ("归档", "_archive", "__pycache__") and ("备份" not in d) and ("bak" not in d.lower())]
            if "/归档" in dp or "Trash" in dp:
                continue
            for fn in sorted(fns):
                if fn.endswith(".md"):
                    yield Path(dp) / fn


def drift_for_file(path, today=None):
    """字面漂移＝戳内 `TTL: Nd` 声明 ≠ 该分类节拍（本函数＝90d 字面量的第一个消费者）。"""
    out = []
    for ln, declared, due, kind, _line in scan_stamps(path):
        exp = file_cadence(path) or TTL_CLASS_DAYS[kind]
        if declared != exp:
            out.append((str(path), ln, kind, declared, exp, due))
    return out


def class_report(today=None):
    """分档读数 + 全库字面漂移清单。"""
    today = today or datetime.now().date()
    stat = {k: {"n": 0, "ov": 0, "soon": 0} for k in TTL_CLASS_DAYS}
    drift = []
    for p in iter_md_files():
        for ln, declared, due, kind, _ in scan_stamps(p):
            try:
                d = datetime.strptime(due, "%Y-%m-%d").date()
            except ValueError:
                continue
            left = (d - today).days
            stat[kind]["n"] += 1
            if left < 0:
                stat[kind]["ov"] += 1
            elif left <= SOON_DAYS:
                stat[kind]["soon"] += 1
            if declared != (file_cadence(p) or TTL_CLASS_DAYS[kind]):
                drift.append((str(p), ln, kind, declared, file_cadence(p) or TTL_CLASS_DAYS[kind], due))
    return stat, drift


def _renew_line(line, kind, note, today, due_only, days):
    """→ (新行, 变更元组|None, 跳过原因|None)。变更元组＝(旧日期, 新日期, 旧字面, 新字面)。"""
    ms = list(STAMP_RE.finditer(line))
    if len(ms) > 1:
        return line, None, "同行多戳，保守不写（显形不静默）"
    m = ms[0]
    declared, sep, due = int(m.group(1)), m.group(2), m.group(3)
    try:
        d = datetime.strptime(due, "%Y-%m-%d").date()
    except ValueError:
        return line, None, "日期不可解析"
    new_due = (today + timedelta(days=days)).strftime("%Y-%m-%d")
    if due_only and (d - today).days > SOON_DAYS:
        return line, None, "未到期/未临期（默认只碰到期面，加 --all 才整档迁移）"
    if declared == days and due == new_due:
        return line, None, None  # 已合规且同日⇒空转，⛔重复追加复审注（幂等）
    head = line[:m.start()] + "[TTL: %dd%s%s" % (days, sep, new_due)
    tail = line[m.end():]
    ch = (due, new_due, declared, days)
    if note:
        ann = "复审 %s %s·节拍%d天·依据=%s" % (today.strftime("%Y-%m-%d"),
                                            datetime.now().strftime("%H:%M"), days, note)
        close = tail.find("]")
        inner = tail[:close].rstrip() if close >= 0 else ""
        if close >= 0 and inner.endswith("）"):
            pos = inner.rindex("）")
            return head + tail[:pos] + "·" + ann + tail[pos:], ch, None
        if close >= 0:
            return head + tail[:close] + "（%s）" % ann + tail[close:], ch, None
        return head + tail + " " + ann, ch, "戳后未闭合，依据附于行尾"
    return head + tail, ch, None


def renew(path, kind="all", due_only=True, note="", dry=False, today=None):
    """到期复审正门：日期与 TTL 字面同源改写（⛔两者分别手改＝一戳两本账）。
    → (rc, 日志行, 变更清单)。rc=0 正常；2..5 各类拒写；6 复验失败已回滚。"""
    today = today or datetime.now().date()
    p = Path(os.path.expanduser(str(path))).resolve()
    if not p.is_file():
        return 2, ["✗ 文件不存在：%s" % p], []
    if any(w in str(p) for w in FORBIDDEN_DIR_WORDS):
        return 3, ["✗ 落点在归档/备份/发布面，--renew 拒写：%s" % p], []
    note = (note or "").strip()
    if not dry:
        if not note:
            return 4, ["✗ 无复审依据不落戳（--note 必填）——防「为清红批量刷戳」假动作"], []
        if DUE_RE.search(note):
            return 5, ["✗ 依据文本内含「过期: 日期」字面，会自建幻影到期记录，拒收"], []
    src = p.read_text(encoding="utf-8", errors="replace")
    lines = src.split("\n")
    n_before = len(STAMP_RE.findall(src))
    log, changes = [], []
    for i, line in enumerate(lines):
        if not STAMP_RE.search(line):
            continue
        k = stamp_kind(line)
        if kind != "all" and kind != k:
            continue
        new_line, ch, skip = _renew_line(line, k, note, today, due_only, expected_days(p, k))
        if ch is None:
            if skip:
                log.append("  ⏭️ L%d [%s类] %s" % (i + 1, k, skip))
            continue
        lines[i] = new_line
        changes.append((i + 1, k) + ch)
        log.append("  %s L%d [%s] TTL %dd→%dd ｜ %s → %s" % (
            "DRY" if dry else "✅", i + 1, k, ch[2], ch[3], ch[0], ch[1]))
    # v0.6.2 盲区显形腿：读侧（--check 松尺）与写侧（本正门 STAMP_RE）不同形——
    #   `[来源: … | TTL: 90d | 过期: …]` 这类合并式括号戳会被提醒成「临期」却不被正门认，
    #   旧行为是直接打「无匹配戳（0 改）」＝把「我改不了」说成「没东西要改」（假绿同族）。
    blind = []
    for i, line in enumerate(lines):
        if STAMP_RE.search(line):
            continue
        dm = DUE_RE.search(line)
        if not dm:
            continue
        try:
            d = datetime.strptime(dm.group(1), "%Y-%m-%d").date()
        except ValueError:
            continue
        if (d - today).days <= SOON_DAYS:
            blind.append(i + 1)
    if blind:
        log.append("  ⚠️ 盲区显形：%d 条到期/临期戳在正门格式外（合并式括号如 [来源: … | TTL: 90d | 过期: …]），"
                   "行号 L%s%s" % (len(blind), ",".join(str(x) for x in blind[:8]),
                                  "…" if len(blind) > 8 else ""))
        log.append("     ⇒ 合法出口二选一：①把该戳改写为方括号权威格式 `[TTL: Nd | 过期: YYYY-MM-DD]` 再跑 --renew；"
                   "②人工复审并在中央账留痕。⛔直接手改日期（§十六 律三）｜STAMP_RE 收编进度见跨端交接单")
    if not changes:
        return 0, log + ["无匹配戳（0 改·见上盲区行，⛔读作「没有到期面」）"] if blind else log + ["无匹配戳（0 改）"], []
    if dry:
        return 0, log + ["--dry-run：未写盘（%d 处待改）" % len(changes)], changes
    amber = AMBER_DIR
    amber.mkdir(parents=True, exist_ok=True)
    bak = amber / ("ttl-renew-%s-%s.md" % (p.stem, datetime.now().strftime("%Y%m%d-%H%M%S")))
    bak.write_text(src, encoding="utf-8")
    p.write_text("\n".join(lines), encoding="utf-8")
    # 写后回读复验（工具面教训「Edit 成功≠落盘」同源）：戳数不减、行数不变、新日期确等于 今天+节拍
    back = p.read_text(encoding="utf-8", errors="replace")
    bad = []
    if len(STAMP_RE.findall(back)) != n_before:
        bad.append("戳数变化 %d→%d" % (n_before, len(STAMP_RE.findall(back))))
    if len(back.split("\n")) != len(lines):
        bad.append("行数变化")
    due_map = {ln: due for ln, _d, due, _k, _l in scan_stamps(p)}
    decl_map = {ln: d for ln, d, _due, _k, _l in scan_stamps(p)}
    for ln, k, _old, new_due, _a, days in changes:
        # v0.6.3 复验判据归真：比对基准必须是**本轮实际采用的节拍** days（= expected_days，
        #   件内自声明优先），⛔拿 TTL_CLASS_DAYS[k]（分档默认）当基准——铁律版 `> TTL: 90d｜
        #   复审节拍90d` 使 expected_days=90≠spec 默认 365，旧断言 365!=90 恒成立 ⇒ 正门对
        #   「有件内自声明」的件先写后滚＝永久不可用且每次留一份冗余备份（实测 L145/161/167/182 四戳）。
        if due_map.get(ln) != new_due or decl_map.get(ln) != days:
            bad.append("L%d 回读不符（期望 %s）" % (ln, new_due))
    if bad:
        p.write_text(src, encoding="utf-8")
        return 6, log + ["✗ 复验失败已回滚：" + "；".join(bad) + "｜备份 %s" % bak.name], changes
    return 0, log + ["备份 %s ｜ 回读复验通过（%d 处）" % (bak.name, len(changes))], changes


def _self_test():
    """夹具＋变异钉：每条腿自带「必红」负例，⛔拿「夹具存在过」当持续证据。"""
    import importlib.util
    import tempfile
    global AMBER_DIR
    real_amber = AMBER_DIR
    today = datetime(2026, 12, 13).date()
    logs = Path(__file__).resolve().parent.parent / "logs"
    base = Path(tempfile.mkdtemp(prefix="ttl-selftest-", dir=str(logs) if logs.is_dir() else None))
    # 夹具备份⛔进真·记忆琥珀（测试产物污染保险库＝留存账失真）
    AMBER_DIR = base / "amber"
    os.environ["TTL_AMBER_DIR"] = str(AMBER_DIR)
    spec365 = (today + timedelta(days=TTL_CLASS_DAYS["spec"])).strftime("%Y-%m-%d")
    evid90 = (today + timedelta(days=TTL_CLASS_DAYS["evidence"])).strftime("%Y-%m-%d")
    results = []

    def mk(name, body):
        f = base / name
        f.write_text(body, encoding="utf-8")
        return f

    def chk(tid, desc, ok, detail=""):
        results.append((tid, desc, "PASS" if ok else "FAIL", detail))

    # T1 正文类戳迁移到 spec 节拍：日期与字面必须同源变
    f = mk("t1.md", "- 规范正文条款 [TTL: 90d | 过期: 2026-12-17]\n")
    rc, lg, ch = renew(f, note="条文仍有效", today=today)
    txt = f.read_text(encoding="utf-8")
    chk("T1", "正文类 90d→365d 且日期同步", rc == 0 and "[TTL: 365d" in txt and spec365 in txt, txt.strip())

    # T2 实证类戳在 --kind spec 下必须零改动（分档误伤＝把经验戳也拖成一年＝假安心）
    f = mk("t2.md", "- [来源: 成长箱反哺 | 日期: 2026-09-09] [TTL: 90d | 过期: 2026-12-17]\n")
    before = f.read_text(encoding="utf-8")
    rc, lg, ch = renew(f, kind="spec", note="x", today=today)
    chk("T2", "kind=spec 不碰实证戳", rc == 0 and not ch and f.read_text(encoding="utf-8") == before, lg[-1])

    # T3 默认只碰到期/临期，远期戳不动（⛔每次跑都把日期往前推＝无界续期）
    far = (today + timedelta(days=200)).strftime("%Y-%m-%d")
    f = mk("t3.md", "- 条款A [TTL: 90d | 过期: 2026-12-01]\n- 条款B [TTL: 90d | 过期: %s]\n" % far)
    rc, lg, ch = renew(f, note="复审通过", today=today)
    txt = f.read_text(encoding="utf-8")
    chk("T3", "默认（due_only）碰过期不碰远期", len(ch) == 1 and spec365 in txt and far in txt, txt.strip().replace("\n", " ⧸ "))

    # T4 无依据不落戳（假动作闸）
    f = mk("t4.md", "- 条款 [TTL: 90d | 过期: 2026-12-17]\n")
    keep = f.read_text(encoding="utf-8")
    rc, lg, ch = renew(f, today=today)
    chk("T4", "缺 --note 必拒且零改动", rc == 4 and f.read_text(encoding="utf-8") == keep, lg[0])

    # T5 归档/发布面拒写
    d = base / "安装发布"
    d.mkdir()
    f = d / "t5.md"
    f.write_text("- 条款 [TTL: 90d | 过期: 2026-12-17]\n", encoding="utf-8")
    rc, lg, ch = renew(f, note="x", today=today)
    chk("T5", "发布面拒写", rc == 3 and "过期: 2026-12-17" in f.read_text(encoding="utf-8"), lg[0])

    # T6 依据内含「过期: 日期」→ 自建幻影到期，必拦（2026-12-13 自踩实证）
    f = mk("t6.md", "- 条款 [TTL: 90d | 过期: 2026-12-17]\n")
    keep = f.read_text(encoding="utf-8")
    rc, lg, ch = renew(f, note="原到期日 过期: 2026-12-08", today=today)
    chk("T6", "依据含过期字面必拦", rc == 5 and f.read_text(encoding="utf-8") == keep, lg[0])

    # T7 幂等：同参数二次跑应 0 改（否则每次跑都推日期＝无界续期）
    f = mk("t7.md", "- 条款 [TTL: 90d | 过期: 2026-12-17]\n")
    renew(f, note="首次", today=today)
    after1 = f.read_text(encoding="utf-8")
    rc, lg, ch = renew(f, note="二次", today=today)
    chk("T7", "同日二次复跑零改动（幂等）", not ch and f.read_text(encoding="utf-8") == after1, lg[-1])
    # T7b 隔日再跑：默认仍不动远期已合规戳（无界续期牙）
    nxt = today + timedelta(days=1)
    rc, lg, ch = renew(f, note="次日", today=nxt)
    chk("T7b", "次日重跑不推已合规戳", not ch, lg[-1] if lg else "")
    # T7c 显式 --all 才整档迁移
    rc, lg, ch = renew(f, note="政策迁移", due_only=False, today=nxt)
    chk("T7c", "--all 显式整档迁移生效", len(ch) == 1, str(ch))

    # T7d 已有括注的戳：依据并进括注内，⛔甩到方括号外破坏权威格式
    f = mk("t7d.md", "- [来源: 成长箱反哺 | 日期: 2026-09-09] [TTL: 90d | 过期: 2026-12-17（2026-12-01 复审·依据=旧案）]\n")
    rc, lg, ch = renew(f, note="新案", today=today)
    txt = f.read_text(encoding="utf-8")
    chk("T7d", "依据并入既有括注内", "]（" not in txt and "依据=旧案·复审" in txt and txt.rstrip().endswith("）]"), txt.strip())

    # T8 漂移显形：字面 180d ≠ 分档默认 → 必红；合规戳 → 不误报
    f = mk("t8.md", "- 条款 [TTL: 180d | 过期: 2027-01-01]\n- [来源: 成长箱反哺 | 日期: 2026-09-09] [TTL: 90d | 过期: 2027-01-01]\n")
    dr = drift_for_file(f, today=today)
    chk("T8", "漂移显形 1 处＋合规不误报", len(dr) == 1 and dr[0][2] == "spec" and dr[0][3] == 180, str(dr))

    # T9/T10 实证类走 90d（⛔跟着拖成 365d）
    f = mk("t9.md", "- [来源: 成长箱反哺 | 日期: 2026-09-09] [TTL: 365d | 过期: 2026-12-17]\n")
    rc, lg, ch = renew(f, note="条文仍有效", today=today)
    txt = f.read_text(encoding="utf-8")
    chk("T9", "实证类回归 90d 节拍", rc == 0 and "[TTL: 90d" in txt and evid90 in txt, txt.strip())

    # T11/T12 CLI 接线腿（v0.6.1 补）：✅DO 走真实入口子进程，⛔直调函数——
    #   自逮实证：函数签名 due_only=True（安全）而 CLI 原传 `"--due-only" in argv`（默认 False＝整档迁移），
    #   T3/T7b 全绿也逮不到，因为「接线层反转」只存在于 argv→参数 这一段。
    import subprocess
    now = datetime.now().date()
    cli_far = (now + timedelta(days=170)).strftime("%Y-%m-%d")
    cli_due = (now - timedelta(days=10)).strftime("%Y-%m-%d")
    spec_now = (now + timedelta(days=TTL_CLASS_DAYS["spec"])).strftime("%Y-%m-%d")
    cli_body = "- 条款甲 [TTL: 90d | 过期: %s]\n- 条款乙 [TTL: 90d | 过期: %s]\n" % (cli_due, cli_far)

    def cli(script, extra, tag):
        f = mk("cli-%s.md" % tag, cli_body)
        p = subprocess.run([sys.executable, str(script), "--renew", str(f), "--note", "复审通过"] + extra,
                           capture_output=True, text=True, env=os.environ.copy())
        return p.returncode, p.stdout + p.stderr, f.read_text(encoding="utf-8")

    rc, out, txt = cli(Path(__file__).resolve(), [], "t11")
    chk("T11", "CLI 默认不碰远期戳（整档迁移须显式 --all）",
        rc == 0 and cli_far in txt and cli_due not in txt and spec_now in txt and "未到期/未临期" in out,
        "rc=%s ｜ %s" % (rc, txt.strip().replace("\n", " ⧸ ")))
    rc, out, txt = cli(Path(__file__).resolve(), ["--all"], "t12")
    chk("T12", "CLI --all 整档迁移生效", rc == 0 and cli_far not in txt and txt.count(spec_now) == 2,
        "rc=%s ｜ %s" % (rc, txt.strip().replace("\n", " ⧸ ")))

    # 变异钉 MUT-WIRING：把接线反向（--all 才 due_only）→ T11 同例必须变成整档迁移（证明 T11 有牙）
    WIRE = 'due_only="--all" not in argv'
    src_w = Path(__file__).read_text(encoding="utf-8")
    if WIRE not in src_w:
        chk("MUT-WIRING", "接线锚串在生产源码中失配（判据漂移）", False, "锚串未命中")
    else:
        mw = base / "ttl_mut_cli.py"
        mw.write_text(src_w.replace(WIRE, 'due_only="--all" in argv'), encoding="utf-8")
        rc, out, txt = cli(mw, [], "mutw")
        chk("MUT-WIRING", "反接线后远期戳被整档迁移＝T11 有牙", rc == 0 and cli_far not in txt,
            "rc=%s ｜ %s" % (rc, txt.strip().replace("\n", " ⧸ ")))

    # 变异钉 MUT：摘掉「无依据不落戳」闸 → T4 同例必须变成写盘（证明 T4 有牙）
    mut = (base / "ttl_mut.py").with_suffix(".py")
    src_txt = Path(__file__).read_text(encoding="utf-8")
    real = "if not note:\n            return 4,"
    if real not in src_txt:
        chk("MUT-NOTE", "变异锚串在生产源码中失配（判据漂移）", False, "锚串未命中")
    else:
        mut.write_text(src_txt.replace(real, "if not note and False:\n            return 4,"), encoding="utf-8")
        spec = importlib.util.spec_from_file_location("ttl_mut", str(mut))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        f = mk("t10.md", "- 条款 [TTL: 90d | 过期: 2026-12-17]\n")
        rc, lg, ch = mod.renew(f, today=today)
        chk("MUT-NOTE", "摘闸后同例变写盘＝T4 有牙", rc == 0 and len(ch) == 1, lg[-1])
    AMBER_DIR = real_amber
    os.environ.pop("TTL_AMBER_DIR", None)
    # T13/T14 正门格式盲区显形（v0.6.2）：合并式括号戳须显形并报行号，权威格式件不得误显形
    f = mk("t13.md", "- 立卡自检一问 [来源: 成长箱反哺 | 日期: 2026-09-18 | TTL: 90d | 过期: 2026-12-17]\n")
    keep = f.read_text(encoding="utf-8")
    rc, lg, ch = renew(f, note="复审通过", dry=True, today=today)
    chk("T13", "合并式括号戳 → 盲区显形含行号且零写盘",
        "盲区显形" in "\n".join(lg) and "L1" in "\n".join(lg) and not ch and f.read_text(encoding="utf-8") == keep,
        (lg[-2] if len(lg) > 1 else lg[-1]).strip())
    f = mk("t14.md", "- 条款 [TTL: 90d | 过期: %s]\n" % (today + timedelta(days=200)).strftime("%Y-%m-%d"))
    rc, lg, ch = renew(f, note="复审通过", dry=True, today=today)
    chk("T14", "权威格式远期戳件 → 不误报盲区（⛔把正常件染红）",
        "盲区显形" not in "\n".join(lg), lg[-1])

    # T15 件内自声明件必须真写得成（v0.6.3 自锁根治·旧版此例先写后滚 rc=6）
    f = mk("t15.md", "> TTL: 90d ｜ 复审节拍90d\n\n- 铁律条款甲 [TTL: 90d | 过期: 2026-12-17]\n")
    rc, lg, ch = renew(f, note="条文仍有效", today=today)
    txt = f.read_text(encoding="utf-8")
    chk("T15", "件内声明90d 的 spec 戳 → 正门真写成功（⛔回滚自锁）",
        rc == 0 and "回读复验通过" in lg[-1] and "2027-03-13" in txt, lg[-1].strip())

    print("夹具目录保留可复跑：%s" % base)
    bad = [r for r in results if r[2] == "FAIL"]
    for tid, desc, st, detail in results:
        print("  [%s] %s ｜ %s ｜ %s" % (st, tid, desc, detail[:150]))
    print("自测 %d/%d 通过" % (len(results) - len(bad), len(results)))
    return 1 if bad else 0

def _scan_file(p):
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    out, today = [], datetime.now().date()
    cur_law = ""
    for ln, line in enumerate(text.splitlines(), 1):
        if p.name == "用户基本规则-铁律版.md":
            mh = re.match(r"### (铁律-\d+)", line)
            if mh:
                cur_law = mh.group(1)
            if "TTL" not in line:
                continue
        for m in re.finditer(r"过期[:：]\s*(\d{4}-\d{2}-\d{2})", line):
            try:
                d = datetime.strptime(m.group(1), "%Y-%m-%d").date()
            except ValueError:
                continue
            out.append((p.name, m.group(1), (d - today).days, ln, str(p), cur_law or p.name))
    return out


def collect_ttls():
    """返回 (overdue, soon, all)：均按剩余天数升序。"""
    items = []
    if RULES_DIR.is_dir():
        for p in sorted(RULES_DIR.glob("*.md")):
            items += _scan_file(p)
    if BLUEPRINT_DIR.is_dir():
        for dp, dns, fns in os.walk(BLUEPRINT_DIR):
            dns[:] = [d for d in dns if d not in ("归档", "_archive", "__pycache__") and ("备份" not in d) and ("bak" not in d.lower())]
            if "/归档" in dp or "Trash" in dp:
                continue
            for fn in fns:
                if not fn.endswith(".md"):
                    continue
                items += _scan_file(Path(dp) / fn)
    seen, uniq = set(), []
    for it in items:
        k = (it[4], it[3], it[1])
        if k in seen:
            continue
        seen.add(k); uniq.append(it)
    uniq.sort(key=lambda x: x[2])
    overdue = [x for x in uniq if x[2] < 0]
    soon = [x for x in uniq if 0 <= x[2] <= SOON_DAYS]
    return overdue, soon, uniq


def main():
    argv = sys.argv[1:]
    if "--self-test" in argv:
        return _self_test()
    if "--renew" in argv:
        i = argv.index("--renew")
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            print("用法：--renew <路径> [--kind spec|evidence|all] [--all] --note 复审依据 [--dry-run]")
            return 2

        def _opt(name, default=""):
            j = argv.index(name) if name in argv else -1
            return argv[j + 1] if 0 <= j and j + 1 < len(argv) and not argv[j + 1].startswith("--") else default
        # v0.6.1：默认只碰到期/临期面，整档迁移须显式 --all（原接线把危险档当默认，与件头承诺相反）
        rc, log, _ch = renew(argv[i + 1], kind=_opt("--kind", "all"), due_only="--all" not in argv,
                             note=_opt("--note"), dry="--dry-run" in argv)
        for line in log:
            print(line)
        return rc
    if "--check" in argv:
        ov, soon, all_ = collect_ttls()
        print("TTL 扫描：共 %d 条（已过期 %d · %d 天内到期 %d）" % (len(all_), len(ov), SOON_DAYS, len(soon)))
        for name, date, left, ln, path, label in all_:
            tag = "已过期" if left < 0 else ("临期" if left <= SOON_DAYS else "有效")
            print("  [%s] %s ｜ 过期 %s ｜ 剩 %d 天 ｜ %s:%d" % (tag, label, date, left, path.replace(os.path.expanduser("~"), "~"), ln))
        stat, drift = class_report()
        print("分档（方括号权威格式 %d 条）：正文类 spec=%d（过期 %d·临期 %d·节拍 %dd）｜ 实证类 evidence=%d（过期 %d·临期 %d·节拍 %dd）" % (
            sum(stat[k]["n"] for k in stat), stat["spec"]["n"], stat["spec"]["ov"], stat["spec"]["soon"], TTL_CLASS_DAYS["spec"],
            stat["evidence"]["n"], stat["evidence"]["ov"], stat["evidence"]["soon"], TTL_CLASS_DAYS["evidence"]))
        print("🟡 字面漂移（戳内 TTL 声明 ≠ 分档默认）：%d 处" % len(drift))
        for path, ln, kind, declared, want, due in drift[:20]:
            print("  [漂移] %s:%d ｜ %s类 声明 %dd ≠ 分档 %dd ｜ 过期 %s" % (
                path.replace(os.path.expanduser("~"), "~"), ln, kind, declared, want, due))
        # 到期口径不变（分档/漂移为 🟡  advisory，不擅自把 CI 变红）
        return 1 if ov else 0
    try:
        raw = sys.stdin.buffer.read().decode('utf-8', errors='replace')
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
        sid = str(payload.get("session_id", "")).strip()
    except Exception:
        sys.exit(0)
    if not sid:
        sys.exit(0)
    state = STATE_DIR / f"{sid}.json"
    if state.exists():
        sys.exit(0)  # 本会话已查过
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        ov, soon, _all = collect_ttls()
        state.write_text(json.dumps({"checked": True, "overdue": len(ov), "soon": len(soon)}, ensure_ascii=False))
        if ov or soon:
            parts = []
            if ov:
                parts.append("已过期：" + "；".join(f"{label}({-left}天)" for _, _, left, _, _, label in ov[:4]))
            if soon:
                parts.append("临期(≤%d天)：" % SOON_DAYS + "；".join(f"{label}余{left}天" for _, _, left, _, _, label in soon[:4]))
            msg = "【⏰ TTL 提醒】" + " ｜ ".join(parts) + "——引用其内容前先声明状态或更新（铁律-010）"
            # 输出协议委托 hook_protocol 单一真源（2026-09-18 Qoder CN 挂载轮·对齐 secret_key_guard）：
            #   本端裸 stdout 判 winner=none 整轮丢弃；text 端由真源维持裸文本，零回归。
            try:
                import hook_protocol as _hp
                _hp.emit(msg, payload=payload, argv=sys.argv[1:],
                         event="UserPromptSubmit", script="ttl_expiry_guard.py")
            except Exception:
                sys.stdout.write(msg)
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    sys.exit(main() or 0)  # v0.6 修：原 `main()` 丢弃返回值⇒"--check 有已过期 exit 1"的文档承诺恒不成立（rc 永 0）
