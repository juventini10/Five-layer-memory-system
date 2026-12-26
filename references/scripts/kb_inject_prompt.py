#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kb_inject_prompt.py — UserPromptSubmit 钩子：知识库确定性激活（知识库宪法落地·黑鲸第10端首装）。

设计定位（知识库设计哲学 01-通用规范 原则2/3 + 宪法"不依赖 AI 记得"）：
- 按需检索（原则2）：先过轻量意图门（ROUTE_TABLE 5 桶关键词预筛，零检索开销），命中才全量检索。
- 确定性触发（原则3）：机制在 pre-step 固定跑本脚本（由宿主钩子 spawn），不依赖 AI 记得调 search_kb。
- 单一真源：import search_kb（ROUTE_TABLE + search() 共用，路由表改一处，注入/审计跟着走）。
- 输出契约：stdout 注入文本（Top-3 锚点层 title+path+summary+理由）；空=未命中/失败 → 钩子链继续。
- 门命中路径不付精排代价（2026-12-26·ZCode·实测后定）：`_serve_search(task, rerank=False)`。依据＝对常驻引擎做开关对照，
  51 条真实查询（7 个分桶）前三与首条 51/51 全同，而精排开着时中位 8.4 秒、35 条里 22 条超过钩子 8 秒截止，
  关掉后中位 0.42 秒、最慢 1.17 秒。注入只要前三个锚点，精排改变不了它们，却在吃掉三分之一的注入。
  要恢复设环境变量 KB_INJECT_RERANK=1。命令行检索（search_kb）不受影响，仍按它自己的默认。
- 语义兜底不认裸续跑词（同日）：提示去掉首尾空白和标点后，整句等于「继续、继续吧、好的、go、next」这类词
  （词表 KB_GATE_FALLBACK_SKIP）就不做语义兜底。依据＝「继续」两个字也注入了一张内容创作心态卡：查询没有语义内容，
  检索结果纯噪声。证据链用例 T8b 守这条负例。
- 失败默认放行（exit 0），绝不阻断对话（守卫编写规范原则1/2）。
- 与 route_inject_prompt 的分工：Skill 唯一命中=强指令优先（该用什么 Skill）；本脚本=知识补位
  （该用什么知识）——宿主先跑 Skill 注入，未命中才跑本脚本，两者不打架。

双路架构 v2（2026-08-26·治 30s 冷载超时）：
  ① 快通道 _serve_search：UDS socket 问常驻引擎 kb_serve.py（模型/索引驻留，毫秒级返回，
     system python 直连不 execv）。意图门也交给引擎（路由表单一真源仍在 search_kb，
     含外部路由表覆盖一并生效）。
  ② 回退通道：快通道任何异常 → 本脚本自我 re-exec 进 .venv-st（2026-09-10 修复：
     旧架构靠 search_kb 顶层 execv 自动换身，v0.3.6 改 CLI 子进程委托后该路径失效）
     → 进程内 import search_kb 走完整语义检索。kb_serve 不存在时仍零单点。

用法：
  python3 kb_inject_prompt.py --prompt "写视频文案（介绍每日伙伴）"   # argv 模式·测试用
  echo '{"prompt":"..."}' | python3 kb_inject_prompt.py UserPromptSubmit   # 钩子 stdin 模式
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os, re
import json
import time
import signal
import contextlib

BASE = os.path.dirname(os.path.abspath(__file__))
SOCK_PATH = os.path.join(BASE, "kb.sock")

# ── 硬截止看门狗（2026-10-06 根治·修 UserPromptSubmit 60s 超时卡死整轮对话）──
# 病灶：快通道 socket 超时 50s + 回退冷跑（载入句子向量模型/2701 文档索引）可再耗数十秒，
#       两端相加逼近宿主 60s 硬上限 ⇒ 钩子超时 ⇒ 你这一轮提示整条被拦在门外（本会话实证）。
# 判据：注入是「补位」不是「必经」——超预算宁可放行，绝不可阻塞对话
#       （守卫编写规范原则1/2：失败默认放行）。故加一次性 ITIMER_REAL 闹钟，
#        到点抛 _Deadline → 顶层捕获 → 留痕 → exit 0 放行。
# 默认值 8s：> 热态实测（本会话 5.8s）·<< 60s 上限·冷启首跑让位给后台预热。
# 可调：env KB_HOOK_DEADLINE（秒，0=不设限·仅调试用）。
try:
    HOOK_DEADLINE = float(os.environ.get("KB_HOOK_DEADLINE", "8"))
except Exception:
    HOOK_DEADLINE = 8.0
_T0 = time.time()


class _Deadline(Exception):
    pass


def _elapsed_ms():
    return int((time.time() - _T0) * 1000)


def _arm_deadline():
    """装一次性闹钟（须在 venv re-exec 之后调用——execve 会重置 interval timer）。
    失败静默（平台不支持 → 退化为无保护，⛔不阻断）。"""
    if HOOK_DEADLINE <= 0:
        return

    def _h(_sig, _frm):
        raise _Deadline()
    try:
        signal.signal(signal.SIGALRM, _h)
        signal.setitimer(signal.ITIMER_REAL, HOOK_DEADLINE)
        return
    except Exception:
        pass
    # 2026-12-14 根治（2.2.38 Win反馈）：Windows 无 SIGALRM/setitimer（Unix-only），
    #   上方 except 静默 → 8s 软截止失效，冷加载进 search() 后无法中途熔断。
    #   改用可移植看门狗线程：到点 set 标志，阶段边界 _tick() 检标志抛 _Deadline。
    #   ⚠️ 无法中断已进入的 search()（Python 线程无法强杀），但能在冷跑前后阶段边界熔断，
    #      把「白等 12-15s 再超时」收敛为「超预算即放行」，配合适配器超时回收避免丢结果。
    try:
        import threading
        def _watchdog():
            time.sleep(HOOK_DEADLINE)
            _DEADLINE_FLAG["set"] = True
        _t = threading.Thread(target=_watchdog, daemon=True)
        _t.start()
        _DEADLINE_FLAG["timer"] = _t
    except Exception:
        pass


_DEADLINE_FLAG = {"set": False, "timer": None}


def _disarm_deadline():
    _DEADLINE_FLAG["set"] = False
    try:
        signal.setitimer(signal.ITIMER_REAL, 0)
    except Exception:
        pass


def _tick(stage=""):
    """阶段边界显式复检（补一次性闹钟的窟窿）：闹钟是 one-shot，
    若在 socket recv 里被打断，后续阶段将裸奔——故每进下一阶段先验预算。"""
    if HOOK_DEADLINE > 0 and (_DEADLINE_FLAG["set"] or (time.time() - _T0) > HOOK_DEADLINE):
        raise _Deadline(stage)

# ── 2026-09-10 修复：回退通道自我 re-exec 进 .venv-st（保证回退=完整语义检索而非纯 BM25）──
# 背景：旧架构依赖 search_kb 模块顶层 execv 自动换身；v0.3.6 改子进程委托+__main__守卫后，
# import 场景不再换身 → 回退会退化为纯 BM25。此处由钩子自身换身（单发进程·execv 合法）。
def _venv_py_probe():
    # 2026-10-19 Win反馈 A-2：原落点(脚本中心/.venv-st)+形态(bin/python)双错，
    #   两错叠加 exists 恒 False→永不 execv 换身。改引擎根候选×平台形态双探，单点不中续探。
    _rel = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    for _c in (os.path.expanduser("[记忆共享中心]/脚本中心/知识联邦引擎"),
               os.path.expanduser("[记忆共享中心]/脚本中心")):  # 2026-10-20 批E拆链：档案根候选=死位已删
        _p = os.path.join(_c, ".venv-st", *_rel)
        if os.path.isfile(_p):
            return _p
    return ""
_VENV_PY = _venv_py_probe()
if (os.environ.get("KB_HOOK_VENV") != "1"
        and os.path.exists(_VENV_PY)
        and os.path.realpath(sys.executable) != os.path.realpath(_VENV_PY)):
    import importlib.util as _ilu
    if _ilu.find_spec("sentence_transformers") is None:
        os.environ["KB_HOOK_VENV"] = "1"
        os.execv(_VENV_PY, [_VENV_PY, os.path.abspath(__file__)] + sys.argv[1:])

INJECT_TOPN = 3        # 注入锚点条数（渐进式加载锚点层·原则4：不给全文，按需 --drill 下钻）
CHAR_BUDGET = 1200     # 注入字符预算（超预算截断低分条目·防上下文溢出·对齐 search_kb 预算思想）

INJECT_MARK = "【知识库激活·确定性注入】"

# ── C1 观测接入（2026-09-07·OpenViking 借鉴唯一过闸项）：查询命中路径留痕 ──
# 2026-11-05 根治（本端实测）：kb_query_trail 实住 知识联邦引擎/scripts/，与本件不同目录，
#   原顶部 `from kb_query_trail import append_trail` 恒 ModuleNotFoundError 被 try/except
#   静默吞 → _append_trail=None → 钩子每次成功注入都不写 trail；而审计 injected 判据
#   唯一读该 trail（近30天 2928 行台账 injected=True 仅 1 行 = 注入面从未被测到）。
#   改为候选目录探测 + 定位失败必留痕（⛔不再静默）；取回动作见 _log_degrade 之后。
_TRAIL_SOURCE = "serve"

# ── #1 可观测性（2026-09-03·落地）：钩子回退事件写计数日志（与 search_kb 同文件）──
# 2026-09-10 根治：原写 BASE(=scripts/)/logs/，与 search_kb._log_degrade() 的引擎根
# logs/ 分叉成两本账（只看一份=判断残缺）→ 统一上溯一级到引擎根。
_DEGRADE_LOG = os.path.join(os.path.dirname(BASE), "logs", "kb_degrade.jsonl")

# ── 输出协议单一真源（2026-09-04 根治·Qoder CN 裸文本被产品判 "winner=none" 整轮丢弃）──
sys.path.insert(0, os.path.expanduser("[记忆共享中心]/脚本中心"))
try:
    import hook_protocol as _hp
except Exception:
    _hp = None

_PAYLOAD = {}
def _log_degrade(event, detail=""):
    """钩子回退（daemon 不可达→进进程检索）事件追加到 logs/kb_degrade.jsonl。
    失败静默吞掉。不放 search_kb 顶层 import（保快通道零 execv 开销）。"""
    try:
        from datetime import datetime as _dt
        ts = _dt.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(_DEGRADE_LOG, "a", encoding="utf-8") as _f:
            _f.write(json.dumps({"ts": ts, "event": event, "detail": detail},
                                 ensure_ascii=False) + "\n")
    except Exception:
        pass


# 候选表独立成函数：端内副本（如 ~/.hermes/hooks/）的 BASE 派生不到引擎根，
#   末位兜底复用本件既有惯例——它已用 [记忆共享中心]/脚本中心 作 sys.path 源（见下 _hp 段），
#   同一条记忆中心路径不算新造耦合。测试可打桩本函数隔离兜底腿。
_MC = os.path.expanduser("[记忆共享中心]/脚本中心")


def _trail_writer_cands():
    """kb_query_trail 候选目录（作者态→装机包态→端内副本兜底记忆中心）。"""
    _up = os.path.dirname(BASE)
    return (os.path.join(BASE, "知识联邦引擎", "scripts"), BASE,
            os.path.join(_up, "知识联邦引擎", "scripts"),
            os.path.join(_up, "知识联邦引擎-min", "scripts"),
            os.path.join(_MC, "知识联邦引擎", "scripts"))


def _find_trail_writer():
    """定位 kb_query_trail 取回 append_trail（2026-11-05 根治·只定位不做检索）。
    该件不在本件同目录，故按 BASE 相对候选探测（引擎根随本件走，⛔不写作者绝对路径——
    装机端那条必失效）；命中即入 sys.path 再 import。
    任何失败 → 先写 degrade 留痕再返回 None（⛔静默复发——原病根就是静默吞掉）。
    对齐失败默认放行：返回 None 只让观测层缺席，不阻断注入本体。"""
    for _d in _trail_writer_cands():
        if not os.path.isfile(os.path.join(_d, "kb_query_trail.py")):
            continue
        if _d not in sys.path:
            sys.path.insert(0, _d)
        try:
            from kb_query_trail import append_trail as _at
            return _at
        except Exception as _e:
            _log_degrade("trail_writer_import_error", "%s: %s" % (type(_e).__name__, _e))
            return None
    _log_degrade("trail_writer_unresolved",
                 "候选目录均未命中 kb_query_trail.py（BASE=%s，已试%d个）" % (BASE, len(_trail_writer_cands())))
    return None


_append_trail = _find_trail_writer()


def is_kb_scene(task):
    """轻量意图门（与 audit_search_kb 同口径·单一真源 ROUTE_TABLE·惰性加载）。
    命中任意桶任一关键词 = 知识场景 → 才检索；未命中 → 空输出（零检索开销）。"""
    # 诊断行不得进 prompt（hook 契约：未命中=空输出）——import 期 stdout 转 stderr
    with contextlib.redirect_stdout(sys.stderr):
        from search_kb import ROUTE_TABLE
    hits = []
    for b in ROUTE_TABLE:
        kw = [k for k in b["keywords"] if k in task]
        if kw:
            hits.append((b["name"], kw))
    return hits


def _serve_search(task, rerank=None):
    """快通道：问常驻引擎 kb_serve.py（含意图门+检索）。成功返回 (scores元组列表, 桶名列表)；
    未命中知识场景返回 ([], [])；引擎不可达/任何异常返回 None → 回退本地冷跑。"""
    try:
        import socket
        # 2026-12-14 根治（2.2.38 Win反馈）：Windows 无 AF_UNIX（且未随包分发 kb_serve daemon），
        #   直建 AF_UNIX socket 触发 AttributeError→回退冷跑。此处显式早退，避免每次快通道徒劳试错。
        if not hasattr(socket, "AF_UNIX"):
            return None
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        # 服务端单次检索实测 7~21s（2701 文档全库 + bge 向量 RRF），5s 超时必触发回退冷跑→偶发破 60s 钩子上限。
        # 拉到 50s：> P100 实测响应且 < WorkBuddy 60s 钩子硬上限，快通道稳定命中不再回退。
        s.settimeout(50.0)
        _sock = SOCK_PATH
        try:
            with contextlib.redirect_stdout(sys.stderr):
                import search_kb as _SK
            _es = os.path.join(_SK._ENGINE_DIR, "scripts", "kb.sock")
            if os.path.exists(_es):
                _sock = _es
        except Exception:
            pass
        s.connect(_sock)
        s.sendall((json.dumps({"task": task, "k": INJECT_TOPN, "rerank": rerank}) + "\n").encode("utf-8"))
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
        s.close()
        resp = json.loads(buf.decode("utf-8"))
        if not (isinstance(resp, dict) and resp.get("ok")):
            return None
        # 命中透传：⛔重拼精简 dict（原只留 src/title/summary/usage——2026-11-02 实测
        #   因此丢了 id/dtitle，同一张卡在 CLI 正常、在注入返 «—» 且标题带着类型词）。
        #   除 score/path/matched 外全量带上，新字段自动流通，不依赖三处同步。
        scores = [(h["score"], h["path"],
                   {k: v for k, v in h.items() if k not in ("score", "path", "matched")},
                   h.get("matched", []))
                  for h in resp.get("hits", [])]
        # P2-15（remediation 2026-12-12）：sem_ok 随 nat 透传（消费方按 hits<3 ∧ not sem_ok 注入低置信标注·
        #   与 search_kb CLI 快通道同口径；旧 daemon 无字段=True 不误标）
        return scores, resp.get("buckets", []), resp.get("nat"), bool(resp.get("sem_ok", True))  # A4b inject通道补录(2026-10-17 漏检审计)
    except Exception:
        return None


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--prompt":
        task = sys.argv[2]
        _inject(task)
        return
    # 无 --prompt：读 stdin（v1.4.1 协议统一：优先解析 JSON payload 取 prompt 字段；解析失败回退全文）
    raw = ""
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
    except Exception:
        raw = ""
    global _PAYLOAD
    task = raw
    if raw:
        try:
            _pp = json.loads(raw)
            if isinstance(_pp, dict):
                _PAYLOAD = _pp
                _sid = str(_pp.get("session_id") or "").strip()
                if _sid:
                    os.environ["BULUOTUO_SESSION_ID"] = _sid
            if isinstance(_pp, dict) and _pp.get("prompt"):
                task = _pp["prompt"]
        except Exception:
            pass
    _inject(task)


_FB_STAT = {}


def _log_gate_miss(task, reason="gate_miss"):
    """无注入轮留痕：只写哈希/长度/时间，⛔不落原文（隐私）。

    reason 三态（v0.4.3 同源扩展·2026-11-06 任务卡开口项①·你批"✓"）：
      gate_miss      = 关键词意图门未命中（fb 字段另给语义兜底分，≥0.09 视为已隐形注入）
      zero_recall    = 门命中但引擎零召回 ⇒ 旧实现直接 return 不留痕＝与"钩子没响"
                       不可分（本端实测 10 月 163 轮双不中，正因这两态混在一起判不死）
      其它           = 预留
    读方判据：本文件同 h(sha1(task)[:12]) 可与宿主 transcript 原文精确对账，
    ⛔依赖 task 文本前缀 join（trail 的 40 字键实测只覆盖本端真实轮 8.9%）。
    """
    try:
        import hashlib, json as _j, os as _o, datetime as _d
        rec = {"ts": _d.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               "h": hashlib.sha1(task.encode("utf-8")).hexdigest()[:12],
               "len": len(task),
               "reason": reason,
               "fb": _FB_STAT.get("score")}
        _p = _o.path.expanduser("[记忆共享中心]/脚本中心/知识联邦引擎/logs/kb_gate.jsonl")
        with open(_p, "a", encoding="utf-8") as f:
            f.write(_j.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _inject(task):
    if not task or not task.strip():
        return
    task = task.strip()
    # ── 硬截止：整段注入（快通道 + 回退冷跑）一笔账，到点即放行 ──
    _arm_deadline()
    try:
        # ① 意图门先行（2026-10-23 修·寒暄误注入根治）：快通道与回退同口径，
        #    未命中知识场景直接放行——引擎语义兜底不得越过本地关键词门。
        hits = is_kb_scene(task)
        if not hits:
            # 2026-10-29（任务卡§五十/FU-234）：门未命中留痕（只记哈希，不存原文）+ 可选保底
            # 2026-12-26（ZCode）：裸续跑词不做语义兜底。「继续」两个字去检索，查询本身没有语义内容，
            #   检索结果纯噪声（实测注入了一张无关的内容创作卡）。按词表精确匹配，⛔不用字数门（会误伤短真问题）。
            #   词表可用 KB_GATE_FALLBACK_SKIP 覆盖（逗号分隔）；设 KB_GATE_FALLBACK=0 关掉整条兜底。
            _skip = {w.strip().casefold() for w in os.environ.get(
                "KB_GATE_FALLBACK_SKIP",
                "继续,继续吧,接着,接着来,接着干,好的,好,嗯,可以,行,go,next,ok,okay").split(",") if w.strip()}
            if (os.environ.get("KB_GATE_FALLBACK", "1") == "1"
                    and task.strip(" 　。.!！?？~～").casefold() not in _skip):
                _sv = _serve_search(task, rerank=False)   # 门未命中的 fallback：语义兜底，⛔不付 CE 慢代价（§九十七）
                if _sv is not None and _sv[0]:
                    _top = _sv[0][0]
                    _sc = _top[0] if isinstance(_top, tuple) else 0
                    _FB_STAT["score"] = round(float(_sc), 4)
                    if _sc >= float(os.environ.get("KB_GATE_MIN_SCORE", "0.09")):
                        # 证据链同步（2026-11-05 根治）：语义兜底的注入也是注入，⛔不落 trail
                        #   就等于审计永远看不见它——本端 2026-11-05 实测「继续」一轮即由此漏计。
                        if _append_trail:
                            _append_trail(task, _sv[0][:1], [], source="serve", nat=_sv[2])
                        _emit(_sv[0][:1], [])   # 只给 1 张，防噪声
                        _log_gate_miss(task)
                        return
            _log_gate_miss(task)
            return
        # ② 快通道：常驻引擎检索（毫秒级）；not None 即采纳
        served = _serve_search(task, rerank=(os.environ.get("KB_INJECT_RERANK", "0") == "1"))  # 2026-12-26：门命中不付精排代价，见头注
        _tick("after_serve")   # 闹钟若已在 recv 内触发，这里补刀，⛔不让回退冷跑裸奔
        if served is not None:
            scores, _bucket_names, _nat_served = served[0], served[1], served[2]
            _sem_ok_served = served[3] if len(served) > 3 else True  # P2-15：旧 daemon 无字段=True 不误标
            if scores and not _sem_ok_served and len(scores) < 3:
                print("⚠️ 低置信·勿据此决策：语义层降级（纯 BM25 兜底）且候选仅 %d 条——⛔据此下结论" % len(scores))  # P2-15：注入面同口径低置信标注
            if not scores:
                # 引擎零召回 → 放行。留痕（2026-11-06 开口项①·你批"✓"）：旧实现裸 return，
                # 与"钩子根本没响"在观测面上同形——本端 10 月 163 轮双不中因此判不死。
                _log_gate_miss(task, reason="zero_recall")
                return
            bucket_names = [b for b, _ in hits]
            if _append_trail:
                _append_trail(task, scores, bucket_names, source="serve", nat=_nat_served)
            _emit(scores, bucket_names)
            return
        # ③ 回退：本地冷跑（本进程已在 .venv-st 内·import search_kb 即完整语义检索）
        _log_degrade("hook_fallback_inprocess")  # daemon 不可达→进进程检索（向量/BM25 由 search_kb 决定）
        _tick("before_cold_import")  # 冷跑前最后一道闸：模型载入不可中断，只能提前挡
        try:
            from search_kb import search
            scores, buckets = search(task, k=INJECT_TOPN)
        except Exception:
            return  # 检索失败默认放行
        if not scores:
            return
        # hits 元组 = (桶名字符串, 关键词列表)，首位即桶名
        if _append_trail:
            try:
                import search_kb as _SKf
                _natf = getattr(_SKf._NAT, "d", None)
            except Exception:
                _natf = None
            _append_trail(task, scores, [b for b, _ in hits], source="fallback", nat=_natf)
        _emit(scores, [b for b, _ in hits])
    except _Deadline:
        # 到点未出结果 → 留痕 + 放行（⛔不阻塞对话）。冷启首跑属预期，
        # 常驻引擎在后台继续预热，下一轮提示即走热态快通道。
        _log_degrade("hook_deadline_exceeded",
                     "budget=%ss elapsed=%sms" % (HOOK_DEADLINE, _elapsed_ms()))
    except Exception:
        pass
    finally:
        _disarm_deadline()


def _hp_emit(ctx):
    """输出协议委托 hook_protocol 单一真源（2026-09-04 根治·同 route_inject 口径）。"""
    if _hp is not None:
        return _hp.emit(ctx, payload=_PAYLOAD, argv=sys.argv[1:],
                        event="UserPromptSubmit", script=os.path.basename(__file__))
    try:  # 真源缺失 → 降级裸文本并留痕（⛔不静默）
        with open(_DEGRADE_LOG, "a", encoding="utf-8") as f:
            f.write('{"reason":"hook_protocol import failed","script":"kb_inject_prompt.py"}\n')
    except Exception:
        pass
    sys.stdout.write(ctx)
    return "text"


def _card_source_files(path, limit=3):
    """读蓝图/索引卡 frontmatter 的 source_files（下钻指针·2026-10-29 任务卡§八十三）。
    只认卡自己登记的源文件清单；读不到返回 []，⛔不影响主注入。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            head = f.read(4000)
    except Exception:
        return []
    if not head.startswith("---"):
        return []
    m = re.search(r"(?ms)^source_files:\s*\n((?:\s*-\s*.+\n)+)", head)
    if not m:
        # 概念卡分支（2026-10-29 阶段二）：source_cards 形如「系统日志 YYYY-MM-DD/小节」「日记感悟 YYYY-MM-DD」
        # → 解析成真实文件路径（实测 505 条源 0 缺失）；解析不到就⛔不给，防指空。
        m2 = re.findall(r'^\s*-\s*"?(系统日志|日记感悟)\s+(\d{4}-\d{2}-\d{2})', head, re.M)
        if not m2:
            return []
        _logs = os.path.expanduser("[记忆共享中心]/工作日志/系统日志")
        _diary = os.path.expanduser("~/[日记仓库]/1-每日计划/01-日记")
        _out = []
        for _kind, _dt in m2[:limit]:
            _p = (os.path.join(_logs, "系统日志_%s.md" % _dt) if _kind == "系统日志"
                  else os.path.join(_diary, _dt[:7], "%s.md" % _dt))
            if os.path.exists(_p):
                _rel = os.path.relpath(_p, os.path.expanduser("~"))
                if _rel not in _out:   # 同一天源可能被多条 source_cards 重复指向 → 去重（保持原序）
                    _out.append(_rel)
        return _out
    out = []
    for ln in m.group(1).splitlines():
        v = ln.strip().lstrip("-").strip().strip('"').strip("'")
        # 只收真文件指针（.md / 路径 / 锚），滤掉正则顺带抓到的下一字段名
        if v and (".md" in v or ("/" in v and not v.startswith("#"))):
            out.append(v)
    return out[:limit]


def _emit(scores, bucket_names):
    """格式化注入文本：统一走 search_kb.card_line 渲染器（与 CLI 同一形态，⛔两本账），
       另贴注入特有的「源文件」尾行（#S384：代号统一是标记字段的前置契约——两边形态不一致就是双账）。"""
    try:
        import search_kb as _K
    except Exception as _e:
        sys.stderr.write("[kb_inject] 渲染器不可用，降级为标题行: %s\n" % _e)
        _K = None
    used = 0
    lines = []
    lines.append("%s任务命中知识场景（%s），自动召回 Top-%d 锚点（渐进式加载·可 --drill 下钻全文）："
                 % (INJECT_MARK, "/".join(bucket_names), min(len(scores), INJECT_TOPN)))
    for i, (s, p, d, matched) in enumerate(scores, 1):
        if _K is not None:
            entry = _K.card_line(i, dict(d, path=p, score=s, matched=matched))
            # Markdown 代码块触发器拆除（2026-11-04 用户令「把字放大」·实测锚点行显小）：
            #   card_line 续行 4 空格缩进会被聊天端渲染成等宽代码块（显小）并连带上下行，
            # 2026-11-04 用户令「└去掉」：续行改全角空格缩进（U+3000·视觉保留·非 ASCII 4 空格，
            #   ⛔不触发 Markdown 代码块；⛔不回退 4 空格旧形态）
            entry = entry.replace("\n    ", "\n　")
        else:
            entry = "[%d] %s" % (i, d.get("dtitle") or d.get("title", ""))
        _srcs = _card_source_files(p)
        if _srcs:
            entry += "\n　源文件: " + ", ".join(_srcs) + "（可直读或 --drill 下钻）"
        if used + len(entry) > CHAR_BUDGET:
            break
        used += len(entry)
        lines.append(entry)
    # ── 主动检索提示行（2026-10-01·你裁决落地·修"能搜不搜"行为留白）：把工具从藏着变递到手边──
    # 路径统一用 D3 契约⑧权威路径（全机惯例·脚本中心适配副本亦写此路径不写自身）。
    lines.append("📌 主动检索（锚点不够/需更多证据时必跑）：python3 [记忆共享中心]/脚本中心/search_kb.py \"关键词\"")
    lines.append("📌 下钻全卡正文：python3 [记忆共享中心]/脚本中心/search_kb.py --drill <上列编号>")
    lines.append("⛔ 这条没用 → 回写路由表/关键词（反馈闭环）")
    # 锚点引用保真行（2026-11-04 用户令「加」·实测病灶：他窗 AI 复述锚点自行缩写成「#Z1345 分析—综合工作」，
    #   丢《书名》·卡片N 与 · 分隔＝读方两本账；检索出口无病，病在读方复述层）
    lines.append("📌 引用锚点给用户看时保持上面原行（如「#S069·存量开采前先过单一事实源闸」），⛔自行缩写、⛔包反引号/代码块、⛔塞进表格——否则字号会显小")
    ctx = "\n".join(lines)
    _hp_emit(ctx)


if __name__ == "__main__":
    main()
