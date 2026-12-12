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
import sys, os, re, json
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
from collections import Counter
from datetime import datetime
sys.path.insert(0, os.path.expanduser("[记忆共享中心]/脚本中心"))
import transcript_reader as _tr  # 跨端解析·单一真源（2026-09-23 童灵根治）

LEDGER = os.environ.get("TRIGGER_LEDGER",
    os.path.expanduser("~/[日记仓库]/2-知识库/09-AI学习库/触发台账.md"))  # 2026-10-13 C''波次2迁移后路径同步·旧位 [记忆共享中心]/知识库/AI学习库/ 已退役
# 2026-10-13 Qoder CN 扩面（皮叔令「凡引用皆引用」·水台缺口修复）：+技能卡K +概念卡C
#   (?<![A-Za-z0-9-]) 防连字符/复合词误抓（TS-123/WS456 不是卡）；Y=蓝图索引卡（2026-10-13你定·编号批已落#Y001-047）；Z族待知识卡路线裁决后接入
CARD_RE = re.compile(r"(?<![A-Za-z0-9-])(?:立场卡#|技能卡#|概念卡#|蓝图索引卡#|#)?(S\d{3,4}|K\d{3,4}|C-?\d{2,4}|Y\d{3})")
KEY_RE = re.compile(r"#(?:S\d{3,4}|K\d{3,4}|C-?\d{2,4}|Y\d{3}|Z\d{4})")  # Z须在册否则归一出的#Z行幂等防不住（2026-10-13 self_test 7行实锤）
INJECT_MARK = "【知识库激活·确定性注入】"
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
    ("workbuddy", "/.workbuddy/"),
    ("qoder-cn", "/.qoder-cn/"),
    ("qoder-desktop", "/.qoder/"),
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


def detect_host(transcript_path):
    p = str(transcript_path or "")
    for host, frag in HOST_FRAGMENTS:
        if frag in p:
            return host
    return "unknown"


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


def run(transcript_path, session_hint=""):
    if not transcript_path or not os.path.isfile(transcript_path):
        return 0
    body = strip_inject(read_assistant_text(transcript_path))
    if not body:
        return 0
    date = datetime.now().strftime("%Y-%m-%d")
    session = session_hint or os.path.splitext(os.path.basename(transcript_path))[0][:16]
    cnt = Counter("#" + c for c in CARD_RE.findall(body))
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
    if not new:
        return 0
    host = detect_host(transcript_path)
    os.makedirs(os.path.dirname(ledger), exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as f:
        if _fcntl is not None:
            _fcntl.flock(f, _fcntl.LOCK_EX)
        elif _msvcrt is not None:                 # Windows 等价锁
            try:
                _msvcrt.locking(f.fileno(), _msvcrt.LK_LOCK, 1)
            except OSError:
                pass                              # ⛔ 锁失败不阻断（fail-open）
        # v2.2.38 remediation P2-4：多卡行内存拼成单字符串一次 write（与 #9 声明对齐——
        #   fcntl/msvcrt 皆缺的平台下【单次 write】原子性成立；多行循环写=穿插风险）。
        f.write("".join(
            "| {} | {} | {} | {} | 输出提及 | {} |\n".format(card, date, session, n, host)
            for card, n in new))
        f.flush()
        if _fcntl is not None:
            _fcntl.flock(f, _fcntl.LOCK_UN)
        elif _msvcrt is not None:
            try:
                _msvcrt.locking(f.fileno(), _msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
    return 0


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
    return 0 if _caught else 1


def doctor():
    """端覆盖度自检（2026-09-23 童灵根治·防「挂着却空转」复发）。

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
        (mounted if "record_card_trigger" in txt else absent).append(host)
    print("  已挂本钩子:", ", ".join(mounted) or "(无)")
    print("  已装未挂:", ", ".join(absent) or "(无)")
    print("  本机无此端:", ", ".join(missing_file) or "(无)")

    dist = Counter()
    ledger = _ledger_path()
    if os.path.exists(ledger):
        with open(ledger, encoding="utf-8") as f:
            for line in f:
                if line.startswith("|") and "#S" in line:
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
    try:
        if "--self-test" in sys.argv:
            sys.exit(self_test())
        if "--doctor" in sys.argv:
            sys.exit(doctor())
        if hasattr(sys.stdin, "reconfigure"): sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            payload = {}
        tp = payload.get("transcript_path") or payload.get("transcriptPath") or ""
        sid = str(payload.get("session_id") or "")
        sys.exit(run(tp, sid[:16]))
    except LedgerPathError as e:
        sys.stderr.write("record_card_trigger path-error: %s\n" % e)
        sys.exit(2)
    except Exception as e:
        sys.stderr.write("record_card_trigger fail-open: %s\n" % e)
        sys.exit(0)
