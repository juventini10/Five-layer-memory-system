#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""悬置区候选扫描器（五环节环 P2「干活即清账」· 2026-10-26 立 ／ 2026-11-19 自决化改判据）
职责：比对「当日系统日志工作痕迹」与「悬置区未闭合残差」的强锚，产出候选清单进 待确认候选.md。
判据变更（2026-11-19 皮叔令「不涉底线/红线/价值观的，符合愿景自行决定处理」·真源=铁律-039 三问闸）：
  旧默认「⛔不自判显形·确认权永在你」→ 每条候选都变成你的动作，实测 121 行／58 唯一编号，
  同一批残差跨天重推（state 键含日期），队列只进不出。
  新默认分两档：①条目正文自己写了要人表态（待你/需你/你拍板…）⇒ 真裁决，上抛一次，给即走；
  ②其余 ⇒ 观察档，端 AI 自持有、⛔不再向你提问、永久不重推；闭环判定仍归月报1.6显形回看兜底。
  ⛔本件不自判"已闭环"——实跑抽查 5/5 条"锚＋处置动词同行"命中全是假闭环（日志行多为文件清单/标题，
  处置动词与残差无因果），故接触证据只当抽检入口，不当结案依据（防全绿幻觉·#S006 本尊）。
  实测真裁决面（复现：`python3 suspend_candidate_scan.py --retro` 读 stdout 末段计数）：2026-11-19 上午 495 条未闭合中 28 条含表态词，同日 10:4x 复跑已是 497/30——
  分子分母都随存量每天动，⛔把任一读数当恒定阈值写进判据。其中 2 条（#534/#535）是「待你」作为术语被引用，不是开口项——散文判据的已知偏差，字段落地后由第 8 字段覆盖。
强锚判据（V5实证·弱字符串匹配禁用）：
  A类 构造锚：残差#NNN / FU-NNN / LRN-NNNNNNNN-NNN / PAT-NNN / C-NNN / #SNNN——日志文本点名即算
  B类 技术token：反引号内 ≥7字符 且 含 . _ 数字 的文件/符号名（route_unknown_unknown.py 型）；
     排除词表拦通用噪声（python3/plist/settings 一类短泛词本就进不了≥7+结构判据）
命中=同一条残差的任一强锚同时出现在当日日志 → 候选一行。老化降序、封顶10。
幂等：已推候选（state json 记 残差号+当日）不重复推；已闭环编号进 DISPOSED 免疫行永久不再重推。
用法：默认扫当日日志；`--retro` 扫全量日志做存量批裁（配 `--apply` 才落盘，先出计数）。
"""
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=实测本件头部与 docstring 均无自身版本声明（标题只有日期）⇒ v0.0 起登；
#   本件此前无任何版本声明（实测头部/docstring 均无 v 号），⛔凭空编历史 ⇒ v0.0 为**登记起点**、不代表历史版本。
__version__ = "v0.0"  # 登记于 2026-12-06

import sys, os, re, json, glob, hashlib, datetime
# Win console UTF-8 guard (clock-loop 惯例)
try:
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass

ZONE = os.path.expanduser("[记忆共享中心]/未知未知/悬置区.md")
LOG_GLOB = os.path.expanduser("[记忆共享中心]/工作日志/系统日志/系统日志_%s.md" % datetime.date.today().strftime("%Y-%m-%d"))
ALL_LOG_GLOB = os.path.expanduser("[记忆共享中心]/工作日志/系统日志/系统日志_*.md")
OUT = os.path.expanduser("[记忆共享中心]/未知未知/待确认候选.md")
STATE = os.path.expanduser("[记忆共享中心]/未知未知/.candidate_state.json")
EXCLUDE_TOKEN = "闭眼执行"

# 真裁决判据＝条目正文自己写了要人表态（机械可检·不猜主题）。存量占比见 --retro 实跑输出，⛔在此冻结读数
HUMAN_DEMAND_RE = re.compile(r"待你|待你|需你|请你|你拍板|你质证|你确认|你授权")
# 禁止面词族＝童灵§四硬红线清单＋open_items_scan NOTAUTO_RE，⛔自造新表（造了就是第二本账）
ESCALATE_RE = re.compile(r"不可逆|删除|发布|花钱|额度|对外|改规则|提测|健康|睡眠|隐私|价值层|红线")
COOLDOWN_DAYS = 14
CAP = 10
AUDIT_CAP = 10   # 矛盾/缺字段清单每日封顶（残差#534 的仪器面）

# 第 8 字段「等谁」（2026-11-19 你签 schema 草案 v0.1·真源=悬置区.md §1.6）
# 分档判据从「猜散文」升级为「查字段」——散文猜测降为无字段时的兜底，且结果要标注。
WAITER_RE = re.compile(r'^-\s*等谁\s*[:：]\s*(\S+)', re.M)
WAITER_REAL = "你"                    # 进你动作面的唯一入口
WAITER_DEFAULT = "月报1.6"            # 缺省方向：缺失⇒月报1.6，⛔绝不因缺字段造出你动作（代价不对称）

CONSTRUCT_RE = re.compile(r'(残差#\d{1,4}|FU-\d{1,4}|LRN-\d{8}-\d{3}|PAT-\d{3}|#S\d{3,4}|#K\d{3,4}|C-\d{3})')
BACKTICK_RE = re.compile(r'`([^`\n]{7,60})`')
TECH_RE = re.compile(r'[._\d]')
NUM_RE = re.compile(r'残差#(\d+)')

def is_strong_token(t):
    t = t.strip()
    if len(t) < 7 or not TECH_RE.search(t):
        return False
    if re.fullmatch(r'[\w\-./]+', t) is None:
        return False  # 含中文/空格的不是仪器token（多为正文引号）
    return True

def load_entries():
    text = open(ZONE, encoding="utf-8").read()
    parts = re.split(r'(### 残差#\d{1,4} · \d{4}-\d{2}-\d{2})', text)
    out = []
    for i in range(1, len(parts) - 1, 2):
        head, body = parts[i], parts[i + 1]
        if "悬置(未闭合)" not in body[:400]:
            continue
        num = NUM_RE.search(head).group(1)
        date = head.split("·")[1].strip()
        anchors = set()
        for m in CONSTRUCT_RE.finditer(body):
            anchors.add(m.group(1))
        for m in BACKTICK_RE.finditer(body):
            if is_strong_token(m.group(1)):
                anchors.add(m.group(1).strip())
        anchors.discard("残差#" + num)  # 自号不算锚
        age = (datetime.date.today() - datetime.date.fromisoformat(date)).days
        out.append({"num": num, "head": head, "date": date, "anchors": anchors,
                    "age": age, "body": body})
    return out


def log_lines(pattern):
    """日志展开成 (文件, 行号, 原文)——承接证据必须能指回具体行，⛔只写结论。（#Z2887 留痕是自决成立的条件）"""
    rows = []
    for f in sorted(glob.glob(pattern)):
        try:
            for n, ln in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
                if len(ln) > 4:
                    rows.append((os.path.basename(f), n, ln.rstrip()))
        except Exception:
            continue
    return rows


def _days(a, b):
    """两个 ISO 日期相差天数（异常给大数=冷却视为已过，不吞新候选）。"""
    try:
        return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days
    except Exception:
        return 9999


def _log_date(name):
    m = re.search(r'\d{4}-\d{2}-\d{2}', name)
    return m.group(0) if m else ""


def first_hit(anchor, rows, since=None):
    """锚首次被日志点名的位置——只当抽检入口，⛔当承接证据（点名≠解决，判闭环归月报1.6）。"""
    for name, n, text in rows:
        if anchor in text and not (since and _log_date(name) < since):
            return name, n, text
    return None


# 过去时裁决记录：那是**已经发生的答案**，不是开口项（实测 8 条真裁决里混进 1 条这种）
_PAST_VERDICT_RE = re.compile(r'已确认|已认可|已拍板|已批|经你|由你裁定|已答复|已定案')
# 请求动词：句子里有「让他做某个动作」的痕迹才算开口项
ASK_VERB_RE = re.compile(r'回「|回一句|回[0-9#]|点头|请你|裁决|定案|拍板|怎么选|哪个|批准|待处理|另行处理|确认')


def demand_quote(body):
    """摘出那句「仍在等你表态」的原话；返回空串＝该条不是真裁决。
    ⛔直接用「正文出现待你二字」分档——实跑两类污染：
      ①过去时记录（残差#468「最后经你确认…」）被当成开口项；
      ②首个命中句是陈述句（残差#403「待你动作：0 件」），给你看的问句栏成了自相矛盾的话。
    本函数同时是分档判据和呈现来源——⛔两处各写一份判据（第二本账）。
    ⛔拿锚 token 冒充「缺的参数」（上一版实测输出「缺的参数=#S006」：承诺告诉你缺什么，给的是编号）。"""
    cands = []
    for s in re.split(r"[。；;\n]", body or ""):
        s = s.strip().lstrip("-#> ·|*").strip()
        if not s or not HUMAN_DEMAND_RE.search(s) or _PAST_VERDICT_RE.search(s):
            continue
        cands.append(s)
    if not cands:
        return ""
    for s in cands:
        if ASK_VERB_RE.search(s):
            return s[:80]
    return cands[0][:80]


def waiter_of(body):
    """读第 8 字段。返回 (枚举值, 是否已声明)；未声明 ⇒ (None, False)——存量 513 条全部如此。"""
    m = WAITER_RE.search(body or "")
    v = m.group(1).strip().rstrip("，,。)") if m else None
    return (v, True) if v else (None, False)


def classify(e):
    """分档（铁律-039 压缩态的脚本化）——**字段优先，散文只在无字段时兜底**。
    返回 (kind, label)：kind ∈ real|watch；label 只影响呈现，⛔不影响档位（一处判据一处呈现，防双本账）。
      等谁=你   → real（字段声明即入口，不要求散文再证明一遍）
      等谁=其余 → watch（字段说等谁就等谁，⛔不再向你提问）
      无字段    → 回落散文 demand_quote，命中才 real 且标「推断·无字段」
    两种"字段说不用问、散文却要人表态"的情形统一进 audit()——那才是残差#534 要的假阴性仪器。
    """
    w, declared = waiter_of(e["body"] if isinstance(e, dict) else "")
    if declared:
        return ("real", "字段") if w == WAITER_REAL else ("watch", "字段")
    return ("real", "推断·无字段") if demand_quote((e["body"] if isinstance(e, dict) else "") or "") else ("watch", "推断·无字段")


def audit(entries):
    """假阴性仪器（残差#534 本体）：扫全部未闭合条目，⛔只扫"锚被日志点名"的子集——
    那部分本来就是漏判面的补集，扫它等于用仪器测自己已经看得见的东西。
    返回 (矛盾, 缺字段) 两个列表，元素=(entry, 表态词, 字段值)。"""
    contra, missing = [], []
    for e in entries:
        body = e["body"] or ""
        if not HUMAN_DEMAND_RE.search(body):
            continue
        word = HUMAN_DEMAND_RE.search(body).group(0)
        w, declared = waiter_of(body)
        if declared and w != WAITER_REAL:
            contra.append((e, word, w))
        elif not declared:
            missing.append((e, word, None))
    contra.sort(key=lambda x: -x[0]["age"]); missing.sort(key=lambda x: -x[0]["age"])
    return contra, missing

def _selftest():
    """六断言：分档正确 / 观察档不提问 / WATCHED 只含观察档 / seam 契约 / 问句非 token / 幂等。

    seam 契约是本件存在的理由——2026-11-19 实跑发现生产侧写「原文要求=「待你」」，
    消费侧 open_items_scan.PENDING_RE 不认，8 条真裁决全落灰：生产侧自认为问了，
    实际没问到任何人（铁律-040「义务在位未被消费」的脚本形态）。⛔碰生产文件。
    """
    import tempfile, shutil, io, contextlib
    tmp = tempfile.mkdtemp(prefix="suspend-selftest-")
    ok = fail = 0
    def chk(name, cond):
        nonlocal ok, fail
        if cond:
            ok += 1; print("  ✅", name)
        else:
            fail += 1; print("  ❌", name)

    @contextlib.contextmanager
    def _redirect(zone, out, st, logglob):
        saved_env, saved_argv = dict(os.environ), list(sys.argv)
        os.environ.update({"UU_SCAN_TARGET": zone, "UU_SCAN_OUT": out,
                           "UU_SCAN_STATE": st, "UU_SCAN_LOG": logglob})
        sys.argv = ["suspend_candidate_scan.py"]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                yield
        finally:
            sys.argv = saved_argv
            for k in list(os.environ):
                if k not in saved_env:
                    del os.environ[k]
            os.environ.update(saved_env)

    try:
        zone = os.path.join(tmp, "zone.md")
        open(zone, "w", encoding="utf-8").write(
            "# 悬置区\n\n"
            "### 残差#901 · %s\n- 状态：悬置(未闭合)\n- 事实：`platform_adaptation_check.py` 三端映射未跑，待你质证后完全显形\n\n"
            "### 残差#902 · %s\n- 状态：悬置(未闭合)\n- 事实：`route_unknown_unknown.py` 命中记录待复核\n"
            "### 残差#903 · %s\n- 状态：悬置(未闭合)\n- 等谁: 你\n- 事实：`kb_field_wiring.py` 口径未定，字段说你定\n"
            "### 残差#904 · %s\n- 状态：悬置(未闭合)\n- 等谁: 端AI\n- 事实：`open_items_scan.py` 移面分支待补，需你点头才走\n"
            % ((datetime.date.today() - datetime.timedelta(days=10)).isoformat(),
               (datetime.date.today() - datetime.timedelta(days=5)).isoformat(),
               (datetime.date.today() - datetime.timedelta(days=3)).isoformat(),
               (datetime.date.today() - datetime.timedelta(days=2)).isoformat()))
        logd = os.path.join(tmp, "logs")
        os.makedirs(logd)
        open(os.path.join(logd, "系统日志_%s.md" % datetime.date.today().strftime("%Y-%m-%d")),
             "w", encoding="utf-8").write(
                 "- 修 platform_adaptation_check.py 映射\n- 复核 route_unknown_unknown.py 路由\n"
                 "- 接线 kb_field_wiring.py 字段优先分档\n- 补 open_items_scan.py 移面分支\n")
        out, st = os.path.join(tmp, "cand.md"), os.path.join(tmp, "state.json")
        logglob = os.path.join(logd, "系统日志_*.md")
        with _redirect(zone, out, st, logglob):
            main()
        text = open(out, encoding="utf-8").read()
        real_line = next((l for l in text.splitlines() if "待你裁决" in l), "")
        import open_items_scan as oi
        chk("T1 分档正确：正文要人表态的进真裁决档", "残差#901" in text and "### 真裁决" in text)
        chk("T2 观察档不向你提问", "残差#902" in text and "无需你回复" in text)
        chk("T3 WATCHED 只含观察档编号（真裁决⛔移出）",
            "#902" in text and "#901" not in re.search(r"WATCHED: ([^>]*)", text).group(1))
        chk("T4 seam 契约：真裁决行被消费侧 PENDING_RE 认得（改措辞即静默落灰）",
            bool(real_line) and bool(oi.PENDING_RE.search(real_line)))
        chk("T5 真裁决行给出原话问句，⛔拿锚 token 冒充缺的参数",
            "待你质证" in real_line and "缺的参数" not in real_line)
        text2 = open(out, encoding="utf-8").read()
        real_sec = text2.split("### 真裁决")[1].split("###")[0] if "### 真裁决" in text2 else ""
        chk("T7 G3 字段=你 且散文无表态词 → 真裁决档（你动作面唯一入口靠字段，不靠散文猜）",
            "残差#903" in real_sec)
        chk("T8 G2 字段=端AI 但散文要人表态 → ⛔真裁决档，改进矛盾清单",
            "残差#904" not in (text2.split("### 真裁决")[1] if "### 真裁决" in text2 else "")
            and "字段=「端AI」" in text2)
        chk("T9 缺省方向：无字段＋散文要表态 → 按散文推断上抛一次，同时进缺字段清单（两者不互斥）",
            "残差#901" in text2 and "无 `等谁` 字段" in text2)
        m = re.search(r"CONTRADICTIONS: (\d+)", text2)
        chk("T10 G5 仪器可计数：CONTRADICTIONS 标记=矛盾1＋缺字段1", bool(m) and m.group(1) == "2")
        with _redirect(zone, out, st, logglob):
            main()
        text3 = open(out, encoding="utf-8").read()
        chk("T6 幂等：同一天重跑不追加候选（队列只进不出的根因之一）",
            text3.count("### 观察") == 1)
        chk("T11 仪器面同样只进一次：重跑不重复铺行，但计数标记每次都在（G5 趋势不断档）",
            text3.count("字段=「端AI」") == text2.count("字段=「端AI」")
            and re.findall(r"CONTRADICTIONS: (\d+)", text3) == ["2", "2"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest: %d/%d 绿" % (ok, ok + fail))
    return 0 if fail == 0 else 1

def main():
    global RETRO, APPLY
    if "--selftest" in sys.argv:
        return _selftest()
    RETRO = "--retro" in sys.argv
    APPLY = "--apply" in sys.argv
    if os.environ.get("UU_SCAN_TARGET"):  # 测试重定向（负例夹具用·不碰生产）
        globals()["ZONE"] = os.environ["UU_SCAN_TARGET"]
        globals()["OUT"] = os.environ.get("UU_SCAN_OUT", OUT)
        globals()["STATE"] = os.environ.get("UU_SCAN_STATE", STATE)
        globals()["LOG_GLOB"] = os.environ.get("UU_SCAN_LOG", LOG_GLOB)
    if EXCLUDE_TOKEN in os.environ.get("CLOSED_LOOP_EXCLUDE", ""):
        return 0
    state = {}
    if os.path.isfile(STATE):
        try: state = json.load(open(STATE, encoding="utf-8"))
        except Exception: state = {}
    today = datetime.date.today().isoformat()
    # 处置免疫（2026-10-26 代宣确认轮暴露的洞：state键=残差+日期，跨天必重推）：
    # 候选清单里 DISPOSED 注释行点名的残差不再重推；真被后续工作答了由月报1.6显形兜底。
    disposed = set()
    if os.path.isfile(OUT):
        m = re.findall(r'<!-- DISPOSED: ([^>]*)-->', open(OUT, encoding="utf-8").read())
        for grp in m:
            for tok in grp.split():
                d = re.sub(r'^#', '', tok)
                disposed.add(d)
    rows = log_lines(ALL_LOG_GLOB if RETRO else LOG_GLOB)
    if not rows:
        print("无日志可读，跳过")
        return 0
    cands = []
    for e in load_entries():
        if not e["anchors"] or e["num"] in disposed:
            continue
        hits = sorted([a for a in e["anchors"] if any(a in t for _, _, t in rows)])
        if not hits:
            continue
        num = e["num"]
        if not RETRO:
            key = hashlib.sha256(("%s|%s" % (num, today)).encode()).hexdigest()[:12]
            if key in state.get("pushed", {}):
                continue
            if num in state.get("watch", {}):
                continue  # 观察档永久不重推（跨天重推是队列只进不出的根因）
            if num in state.get("escalated", {}) and _days(state["escalated"][num], today) < COOLDOWN_DAYS:
                continue
        real_kind, _lbl = classify(e)
        real_kind = (real_kind == "real")
        anchor = hits[0]
        ev = first_hit(anchor, rows, None if RETRO else e["date"])
        cands.append((e, anchor, ev, real_kind))
    cands.sort(key=lambda x: -x[0]["age"])
    watch = [c for c in cands if not c[3]]
    real = [c for c in cands if c[3]][:CAP]
    contra, missing = audit(load_entries())
    n_audit = len(contra) + len(missing)
    # 仪器面同样⛔「只进不出」：同一残差的缺字段/矛盾只留名一次（state.audited），计数仍报全量。
    audited = state.get("audited", {})
    new_contra = [x for x in contra if x[0]["num"] not in audited]
    new_missing = [x for x in missing if x[0]["num"] not in audited]
    print("候选 %d ｜ 观察（不需你动作）%d ｜ 真裁决 %d ｜ 矛盾 %d 条·缺字段 %d 条（G5·明细见候选件 CONTRADICTIONS 标记）%s"
          % (len(cands), len(watch), len(real), len(contra), len(missing),
             "｜⚠️dry-run 未落盘（加 --apply 才写）" if RETRO and not APPLY else ""))
    if RETRO and not APPLY:
        for e, anchor, ev, rk in cands[:20]:
            print("  %s 残差#%s 锚=%s 首点名=%s" % ("真裁决" if rk else "观察", e["num"], anchor,
                                                   "%s:%s" % ev[:2] if ev else "-"))
        return 0
    if not (watch or real) and not n_audit:
        return 0   # 候选与仪器全空才不写——仪器计数每次落盘，⛔无候选日断档
    lines = ["", "## %s 分诊（机械生成·判据=铁律-039 压缩态·字段优先·⛔要你动作=%d）" % (today, len(real))]
    if n_audit:
        # ⛔本小节不写 PENDING_RE 词族（待确认/待裁决/一类）——消费侧 open_items_scan 扫本文件，
        # 写进去就变成你的新动作，仪器反噬成噪音税。只给编号＋表态词＋字段值，明细回看 悬置区.md。
        lines.append("### 矛盾/缺字段清单（假阴性仪器·残差#534·此段⛔不需要你动作）")
        for e, word, w in new_contra[:AUDIT_CAP]:
            lines.append("- 残差#%s（%s·老化%d天）字段=「%s」但正文出现表态词「%s」→ 按字段走观察档；若确需你表态，把该条字段改成 你"
                         % (e["num"], e["date"], e["age"], w, word))
        for e, word, _w in new_missing[:AUDIT_CAP]:
            lines.append("- 残差#%s（%s·老化%d天）无 `等谁` 字段·正文出现表态词「%s」→ 已按散文推断处理；补字段即消警"
                         % (e["num"], e["date"], e["age"], word))
        shown = len(new_contra[:AUDIT_CAP]) + len(new_missing[:AUDIT_CAP])
        if shown == 0:
            lines.append("- （本轮 %d 条早前已逐条留名，不重复铺行；计数含全量）" % n_audit)
        elif n_audit > shown:
            lines.append("- （另有 %d 条早前已留名，不重复铺行）" % (n_audit - shown))
        lines.append("<!-- CONTRADICTIONS: %d -->" % n_audit)
    if watch:
        lines.append("### 观察（锚已被工作点名，闭环与否归月报1.6兜底·端 AI 自持有·不再向你提问）")
        for e, anchor, ev, _ in watch[:CAP]:
            src = "%s:%d" % ev[:2] if ev else "-"
            tag = "｜禁止面词=%s（抽检优先）" % ESCALATE_RE.search(e["body"]).group(0) if ESCALATE_RE.search(e["body"] or "") else ""
            lines.append("- 残差#%s（%s · 老化%d天）锚=%s 首点名=%s%s｜此条无需你回复，明细回看 悬置区.md 残差#%s"
                         % (e["num"], e["date"], e["age"], anchor, src, tag, e["num"]))
        if len(watch) > CAP:
            lines.append("- （另有 %d 条同档观察，已计入 state 不再逐条铺行）" % (len(watch) - CAP))
    if real:
        lines.append("### 真裁决（条目正文自己写了要人表态·这一档才要你一句话）")
        for e, anchor, ev, _ in real:
            # 「待你裁决」四字是消费侧 open_items_scan.PENDING_RE 的抓手——本件写、彼件读，
            # 措辞一改另一边就看不见（实测 2026-11-19：原写法「原文要求=「待你」」消费侧不命中，
            # 8 条真裁决全落了灰）。耦合显形在此注释＋消费侧 T34 夹具，不靠口头约定。
            q = demand_quote(e["body"])
            lines.append("- 残差#%s（老化%d天）待你裁决：原文问句=「%s」｜ 锚=%s ｜ 给即走：回「#%s 按你建议做」，不给则保持悬置不阻塞"
                         % (e["num"], e["age"], q, anchor, e["num"]))
    # 观察档逐条留名（⛔静默删）：open_items_scan 据此把这些编号从「待你」账移到「端AI持有」账，
    # 编号可检索可捞回——移出的是你的动作面，不是数据本身。
    lines.append("<!-- WATCHED: %s -->" % " ".join("#" + c[0]["num"] for c in watch))
    try:
        with open(OUT, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        return 0
    st = state.setdefault("pushed", {})
    st.update({hashlib.sha256(("%s|%s" % (c[0]["num"], today)).encode()).hexdigest()[:12]: today for c in cands})
    w = state.setdefault("watch", {})
    w.update({c[0]["num"]: w.get(c[0]["num"], today) for c in watch})  # 观察=永久免疫重推，⛔冷却后再铺（队列零增长的根）
    es = state.setdefault("escalated", {})
    es.update({c[0]["num"]: today for c in real})
    ad = state.setdefault("audited", {})
    ad.update({x[0]["num"]: today for x in new_contra[:AUDIT_CAP] + new_missing[:AUDIT_CAP]})
    try: json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception: pass
    return 0

if __name__ == "__main__":
    sys.exit(main())
