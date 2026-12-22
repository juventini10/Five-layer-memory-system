#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_search_kb.py v0.4.6 — Stop 钩子审计：观测知识调用场景的 search_kb 漏检率
  v0.4.5（2026-11-12·Qoder Desktop·假红仪器案根治·对象=存在性判据与对象域）：
    ①病根：**本端没有"卡号存在性"指定仪器**，于是拿 `search_kb.py` 的召回结果当存在性
      反证。召回＝相关度排序后的前 N，零命中只证明"没排进前 N"——11-11 23:4x 实录：
      C-066 真实在册（`08-概念层/C-066-同指令跨工具差异…md`），因一次语义检索零命中
      被我判成"凭格式记忆编出来的"并向你认错。这是**假红自诬**（比假绿更贵：它让 AI
      拿着可查的事实认错，且认错本身还会被下游账本当真值引用）。
    ②根治形态=指定仪器 + 唯一真源：`card_lookup()` 三态（in/out/unknown），
      CLI `--exists C066 …` 为人工出口；`_card_file_exists` 降为薄壳委托（⛔两套真源）；
      库全部不可达→unknown，⛔把"查不到库"当"卡不存在"。Z/Y 族补 frontmatter 扫描。
    ③对象域加宽（§3.5「对象域也是窗口」）：旧引用溯源只在 KB 场景内开火
      （`audit()` 的 `if not task: return 0`），而本案发生在**非检索回合的自逮陈述**里
      ⇒ 判据再对也够不着。新增 `existence_leg()` 在 `_main_entry` 里先于场景门禁跑，
      对象=本轮助手正文的存在性断言行（同行共现才构成断言，⛔跨行缝合）。
    ④跨端不动面：miss/real_run/injected/citation_provenance 语义**一字未改**；
      存在性台账另文件（`logs/kb_existence_audit.jsonl`）——混进 audit_log 会污染
      兄弟端 `--stats` 的 miss 率分母。自测 21 例 → 27 例 + MUT 恒假变异腿。
    ⚠️残留边界（如实声明）：更正豁免靠同行标记词，标记离断言超过一行仍会误判；
      "写了对的号但配了否定词以外的错误陈述"不在本腿对象域内。
  v0.4.4（2026-11-06·Qoder Desktop·皮叔令「彻底根治，不能出错」·对象=real_run 判据）：
    ①病根定位在**扫描面**不在词表：旧 `if "search_kb" in json.dumps(tc)` 把工具名/任意参数/
      散文一起纳入——本会话实测返回 True 的命中片段仅为 Skill args 描述与 `grep … search_kb.py`，
      即"提到"即可满足＝假绿（此前三轮补丁各修一个形状：env 前缀/字母面/相对路径，皆未触本质）。
    ②根治=**调用语法位**匹配：执行字段白名单(command/cmd/script/code/shell/stdin) ∧
      解释器 token 在行内 ∧ 行首非只读文本命令（grep/cat/echo 里的示例串是描述≠执行）。
    ③产物面（trail source=cli）降级为**佐证率**读数：trail 是全机共享（并发会话＋兄弟端同写），
      拿它判单回合＝把别端的行算成我的（同一族假绿换壳）⇒ 新增 real_run_corroborated /
      trail_cli_in_window / trail_cli_host 三字段，⛔进回合判定；假绿残留面积由 `--stats` 常驻显形。
    ④跨端不动面：real_run 三态语义、miss 判据、mention_only 保守口径**一字未改**（本件多端共写，
      ⛔降他端判据强度）；新增仅追加字段。老行无佐证字段→比对须分段（派生不回溯·历史是事实）。
    ⑤夹具根治两处：a) 自测此前**不隔离 trail**（直读生产文件）——引入窗口判据后用例将随环境
      数据翻转＝恒真夹具温床，现指临时文件并还原；b) 负例一律同断「旧判据在此确会放行」，
      ⛔拿"匹配不上"当绿（无检出力的负例＝改回旧判据照样全绿）。自测出口此前漏纳 _ok12/_ok13
      （改了也不红）→ 一并补进 all()。自测 13 例 → 20 例。
    ⚠️残留边界（如实声明，⛔宣称杜绝）：把示例命令真·执行与合法嵌套同形，机器不可分；
      包裹脚本（Write probe.py 再 python3 probe.py 内部 import search()）两证皆无＝假红——
      判据作用域明写=「以 search_kb 为进程/模块入口的直接调用」，⛔宣称覆盖全检索出口。
  v0.4.3（2026-11-06·Qoder Desktop·任务卡「卡片系统真消费机制」开口项②·你批"✓"）：
    引用正则字母面 [SCK] → [SCKZY]，并同批补两处配套（单改字母=造新假红）——
    ①`_display_id()` frontmatter 取号补源（知识池卡编号只在 `kb_no: #Z1078`，文件名/
      标题/路径全都没有，旧口径下"真注入+真引用"必落 fabricated＝指控编造卡号）；
    ②Z/Y 族存在性判不到时**保守降级** uncited_real，⛔升级 fabricated。
    自测 11 例 → 13 例全绿（用例12 真 Z 引用不判编造 / 用例13 未注入 Z 号降级）。
    ⚠️历史行仍是 [SCK] 口径（派生字段不回溯重算——历史是事实），跨 11-06 比对时须分段。
    登记缺口：纯编的 #Z/#Y 号本轮检不出（判它需 build_docs 级 id 映射，Stop 钩子不宜背）。
  v0.4.2（2026-11-05·Qoder CN·A机制漏用归因轮）：_TRAIL_PATH 改由 search_kb._ENGINE_DIR
    派生——原两条候选（开发工具/旧家 与 脚本中心/logs/从未存在）皆不存在，致
    _trail_recent_keys() 恒 None、injected 恒 False（30天 2928 行仅 1 行 True=仪器假红）；
    并补 inject_evidence 字段区分 trail_hit / trail_miss / trail_unresolved（可归因）。
  v0.4（2026-10-13·Qoder CN·皮叔令「立场卡检索总是由AI心情执行，那不行」）：新增引用溯源三判据
    cited/fabricated/uncited_real/ran_not_used，把义务⑧从 prose 级升为机械级；self_test 扩至 11 例。
  v0.4.1（同日）：_TRAIL_PATH 改同源解析（原指 脚本中心/logs/ 而真身在 知识联邦引擎/logs/ ⇒
    v0.2「修复①」自写下起一直 fail-open 空转，属「声称已修、实未生效」）。

挂为 Qoder CN 原生 Stop 钩子（~/.qoder-cn/settings.json）。
每次主代理结束响应时，通过 stdin 传入 JSON，含 transcript_path（完整对话 JSONL）。
本脚本解析对话：

  - 判定"知识调用场景"：最后一则 user 任务命中 ROUTE_TABLE 5 桶关键词；
    不含关键词的延续任务（"继续""按建议推进"）向前回溯最多 3 则 user 消息
    找最近的知识场景任务（回溯范围内找不到 → exit 0 不记）。
  - v0.3（P5·2026-10-05）拆两字段：「被推送」injected（trail 命中）与
    「实跑回执」real_run（场景之后宿主记账 tool_call **出现 search_kb 调用语法位**才 True；
    整段无可解析 tool_call → "unknown"⚪ 端形态未识别不假红；有 tool_call 但
    未触碰 → False）。正文提及无回执 → 保守不判 miss 只标 mention_only。
    每场景任务必落 1 条（旧"可能已跑静默不记"使分母残缺）。
  - 其余一切情况 → 退出码 0 = 放行（绝不拦截、绝不误写）。

设计原则（失败默认放行，绝不破坏对话）：
  - 解析异常 / 无 transcript_path / 行损坏 → 直接 exit 0
  - 无知识场景任务 → exit 0（不写）
  - 判定保守：宁可漏记不可误记（误记=审计噪音污染 miss 率）
  - 任何未捕获异常 → exit 0

消费端：--stats 子命令统计 miss 率（月度/千条 TTL 检查点触发第二刀评估）。

用法：
  echo '{"transcript_path": "..."}' | python3 audit_search_kb.py        # Stop 钩子模式
  python3 audit_search_kb.py --stats                                     # 统计 miss 率
  python3 audit_search_kb.py --self-test                                 # 内置自测（20 用例·含 7 条 v0.4.4 负例/正例）
"""
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 docstring 首行自声明「audit_search_kb.py v0.4.5」；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v0.4.6"

# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import re
import json
try:
    import fcntl          # Unix/macOS：文件锁防并发撕裂
except ImportError:
    # Windows 无 fcntl——本件属对外发布包，必须能在 Win 导入并运行。
    # 降级守设计律②「降级不阻塞」：锁变 no-op，jsonl 追加仍可写，
    # 行级去重由各件自身判据兜（撕裂风险如实承认，不假装锁还在）。
    # ⚠️ 同型守卫共三处（build_kb_vectors / audit_search_kb / transcript_reader）。
    class _NoFcntl:
        LOCK_EX = LOCK_UN = LOCK_NB = 0

        @staticmethod
        def flock(fh, op):
            return None
    fcntl = _NoFcntl()

# B埋点(v2.0·2026-09-03·童灵·补exit码埋点): 从"脚本开头Popen后台写日志(无exit码)"
# 改为"包装入口点在退出时写日志(含exit码)"——原设计在脚本开头写日志，无法知道最终exit码;
# v2.0用try/finally包装入口逻辑，捕获sys.exit的code，在所有退出点统一写日志(含exit码)。
# 手动侧自埋点·fail-open不阻塞。
def _guard_log_exit(rc):
    try:
        import subprocess as _sp
        _sp.Popen(["python3", os.path.expanduser("[记忆共享中心]/脚本中心/guard_invocation_logger.py"),
                   "--guard", "audit_search_kb",
                   "--source", os.environ.get("GUARD_TRIGGER_SOURCE", "hook_auto"),
                   "--exit", str(rc),
                   "--detail", "self-instrumented"],
                  stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    except Exception:
        pass
from datetime import datetime, timedelta   # timedelta: v0.4.4 佐证窗口（⛔只 import datetime 会让窗口计算 NameError→被 except 吞成"永不佐证"＝仪器静默假红）

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("[记忆共享中心]/脚本中心"))
from search_kb import ROUTE_TABLE  # 单一真源：路由表改一处，审计跟着走
import transcript_reader as _tr  # 跨端解析·单一真源（2026-09-23 童灵根治·WB端0/304实证）

DEFAULT_LOG = os.path.expanduser("[记忆共享中心]/脚本中心/logs/audit_log.jsonl")
LOG_PATH = os.environ.get("AUDIT_LOG", DEFAULT_LOG)  # 测试可重定向
MAX_BACKTRACK = 3  # 延续任务回溯深度

BUCKET_NAMES = [b["name"] for b in ROUTE_TABLE]

# ── v0.2 判据修复（2026-10-01·童灵裁决·WB 端补位）────────────────────────────
# 依据：开发/KB漏用miss诊断-真漏vs审计噪声-20261001.md（近30天 682 条全量分层）
#   59.2% = A 门禁已注入却记 miss（证据面错）｜18.9% = 非用户任务混入（对象面污染）
# 与 07:40 另一端改的「注入标记扩面 + 摘要剥离」正交：那段修的是"注入块混入 task"，
# 本段修的是"已注入却找不到证据词"和"元内容仍混入"。全部 fail-open，异常一律吞掉。
#
# 修复① 证据面：miss 前先查 kb_query_trail.jsonl（A 门禁注入留痕 = 已注入的真源）。
#        旧判据在 transcript 文本搜 "search_kb" 字样——注入走 hookSpecificOutput
#        .additionalContext，不进 transcript，故注入成功也必然判 miss。
# 修复② 对象面：剥离 system-reminder / task-notification / Local Time Context /
#        他端 system instructions / Base directory / file:// URI；剥完为空则不判场景。
# 修复③ 可归因：补 host（由 transcript 路径推断端）+ route_ver（路由表指纹）。
# 修复④ 分母：记 miss=False 的"已注入"记录（旧版只记 miss ⇒ "率"从来算不出来）。

_META_BLOCKS = [
    re.compile(r"<system-reminder>.*?</system-reminder>", re.S),
    re.compile(r"<task-notification>.*?</task-notification>", re.S),
]
_META_SEGS = [
    re.compile(r"^##\s*Local Time Context\s*\n(?:[-*].*\n?)*", re.M),
    re.compile(r"^\[[^\]]*system instructions\].*?(?=\n\s*\n|\Z)", re.S | re.M | re.I),
    re.compile(r"^Base directory for this skill:.*$", re.M),
    re.compile(r"file://\S+"),
]
# 剥完仍以元内容前缀开头（无闭合标签）→ 判空，宁可漏记不可误记
_META_HEAD = re.compile(
    r"^\s*(?:<system-reminder|<conversation_history_summary|<task-notification"
    r"|\[[^\]]*system instructions|##\s*Local Time Context|Base directory for this skill"
    r"|<[a-zA-Z_-]+[ >])", re.I)

# v0.4.1 路径同源修复（2026-10-13·Qoder CN）：原 `_TRAIL_PATH` = DEFAULT_LOG 同目录，
#   而写方 kb_query_trail.py 的真源是 ENGINE_ROOT/logs/（由 __file__ 派生）——两处不同目录，
#   实测 脚本中心/logs/kb_query_trail.jsonl 不存在 ⇒ v0.2「修复①」的 trail 判据自写下起
#   一直返回 None 走 fail-open 旧口径（=声称已修、实未生效）。修法=优先 import 写方取其常量，
#   取不到再按候选列表探测，⛔不在读侧另抄一条会漂的硬路径。
def _resolve_trail_path():
    cands = []
    _env = os.environ.get("KB_TRAIL_PATH")
    if _env:
        cands.append(os.path.expanduser(_env))
    try:
        import kb_query_trail as _kt
        _tl = getattr(_kt, "TRAIL_LOG", "")
        if _tl:
            cands.append(_tl)
    except Exception:
        pass
    # 2026-11-05 根治：真身在 引擎根/logs/——优先复用写方的 _ENGINE_DIR（单一真源），
    #   ⛔不在读侧另抄一条会漂的硬路径；原两条候选皆不存在是本次仪器假红的病根。
    try:
        import search_kb as _SKm
        _ed = getattr(_SKm, "_ENGINE_DIR", "")
        if _ed:
            cands.insert(0, os.path.join(_ed, "logs", "kb_query_trail.jsonl"))
    except Exception:
        pass
    _home = os.path.expanduser("~")
    cands += [
        os.path.join(_home, "[记忆共享中心]/脚本中心/知识联邦引擎/logs/kb_query_trail.jsonl"),
        os.path.join(os.path.dirname(DEFAULT_LOG), "kb_query_trail.jsonl"),
    ]
    for _c in cands:
        if _c and os.path.isfile(_c):
            return _c
    return cands[-1]


_TRAIL_PATH = _resolve_trail_path()


def _resolve_degrade_path():
    """kb_degrade.jsonl 路径（与 _TRAIL_PATH 同源：引擎根/logs/）。
    2026-12-14 根治（2.2.38 Win反馈·假绿）：Stop 审计需读钩子的 hook_deadline_exceeded
    标记，区分「检索算出了结果(trail 有记录)」与「钩子超预算未交付(rc=124)」。读不到 → None（fail-open）。"""
    try:
        import search_kb as _SKd
        _ed = getattr(_SKd, "_ENGINE_DIR", "")
        if _ed:
            _p = os.path.join(_ed, "logs", "kb_degrade.jsonl")
            if os.path.isfile(_p):
                return _p
    except Exception:
        pass
    for _c in [_resolve_trail_path()]:
        if _c:
            _p = os.path.join(os.path.dirname(_c), "kb_degrade.jsonl")
            if os.path.isfile(_p):
                return _p
    return None


_DEGRADE_PATH = _resolve_degrade_path()


def _deadline_tasks_since(since_ts, limit=800):
    """近段 kb_degrade.jsonl 里 event==hook_deadline_exceeded 的 task 归一键集合。
    since_ts: "%Y-%m-%d %H:%M" 或 None（None→取末尾 limit 行全部）。读不到 → None（fail-open）。
    注：钩子 _log_degrade 记录仅含 ts/event/detail（无 task 字段），故 deadline 事件按「窗口内有无」判定，
        不逐 task 归因——保守口径：窗口内有 deadline 即视为存在未交付风险，injected 降级为 computed_not_delivered。"""
    try:
        if not _DEGRADE_PATH or not os.path.isfile(_DEGRADE_PATH):
            return None
        with open(_DEGRADE_PATH, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-limit:]
        found = False
        for line in lines:
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("event") != "hook_deadline_exceeded":
                continue
            if since_ts is None:
                found = True
                break
            ts = d.get("ts", "")
            if ts[:16] >= since_ts:  # 粗粒度窗口比对（分钟级）
                found = True
                break
        return found
    except Exception:
        return None


def strip_meta(text):
    """剥离元内容——与 strip_inject 分工：它剥注入块，我剥系统/工具注入的伪任务"""
    if not text:
        return text
    for pat in _META_BLOCKS:
        text = pat.sub("", text)
    for pat in _META_SEGS:
        text = pat.sub("", text)
    if _META_HEAD.match(text):
        return ""
    return text


def norm_task(s, n=40):
    """任务归一键（去空白·前 n 字符），用于 trail 比对"""
    return re.sub(r"\s+", "", s or "")[:n]


def _trail_recent_keys(limit=800):
    """trail 末尾 limit 行的 task 归一键集合；读不到 → None（fail-open 走旧判据）"""
    try:
        if not os.path.isfile(_TRAIL_PATH):
            return None
        with open(_TRAIL_PATH, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-limit:]
        keys = set()
        for line in lines:
            try:
                d = json.loads(line)
            except Exception:
                continue
            t = d.get("task", "")
            if t:
                keys.add(norm_task(t))
        return keys
    except Exception:
        return None


def _host_of(transcript_path):
    """由 transcript 路径推断端——旧记录无端字段，无法按端归因"""
    p = str(transcript_path or "")
    for k in ("qoder-cn", "workbuddy-ai", "workbuddy", "claude", "qoder",
              "trae", "hermes", "codebuddy", "qwen"):
        if "." + k in p or "/" + k + "/" in p:
            return k
    return "?"


def _route_ver():
    """路由表指纹（桶数b+关键词数k）——跨版本可比性"""
    try:
        return "%db%dk" % (len(ROUTE_TABLE),
                           sum(len(b.get("keywords", [])) for b in ROUTE_TABLE))
    except Exception:
        return "?"

# 知识注入块标记（kb_inject_prompt.py 输出前缀·2026-08-16 自反馈污染修复）：
# 注入文本进入 transcript 后不得参与场景判定/证据词扫描——否则注入块含桶词
# （如"写作/文案"）会把任意 user 消息误判为知识场景，或把"注入过"误判为"用过"。
INJECT_MARK = "【知识库激活·确定性注入】"

# 注入标记全集（2026-10-01 扩面·miss 台账聚类实证：1541 条中 377 条为注入/恢复噪音——
# triwich 路由契约、童灵 D 档注入、铁律预注入块、会话压缩摘要均混入 task 致假 miss 污染闭环数据）
INJECT_MARKS = [
    INJECT_MARK,                 # kb_inject 知识激活块
    "【路由引擎硬匹配】",         # route_inject Skill 路由块
    "【SSOT 格式契约",           # triwich 契约实时拉取块
    "【铁律自动预注入",           # rule_fragment_inject 铁律块
    "【童灵·D1 常驻模式", "【童灵·D2 域模式", "【童灵·D3 上岗模式",  # doenglingz D 档注入
    "【童灵人格基座", "【童灵域切片", "【童灵显示义务", "【童灵降级留痕", "【童灵档位不变量",
]
_SUMMARY_RE = re.compile(r"<conversation_history_summary>.*?</conversation_history_summary>", re.S)


def strip_inject(text):
    """剥离注入块+会话压缩摘要——自反馈污染防护。
    块界=标记到下一个任意注入标记（标记本身即块头，不依赖"下一个【"启发）；
    无后续标记则剥到结尾——尾块连真实任务一起剥属漏记方向，对齐"宁可漏记不可误记"。"""
    text = _SUMMARY_RE.sub("", text)
    for mark in INJECT_MARKS:
        while mark in text:
            i = text.index(mark)
            ends = [text.find(m, i + len(mark)) for m in INJECT_MARKS if m != mark]
            ends = [e for e in ends if e != -1]
            end = min(ends) if ends else len(text)
            text = text[:i] + text[end:]
    return text


def task_of(msg_text):
    """提取 user 消息中的任务描述（<user_query> 标签优先，无标签用全文）·剥离注入块"""
    m = re.search(r"<user_query>(.*?)</user_query>", msg_text, re.S)
    return strip_meta(strip_inject((m.group(1) if m else msg_text).strip()))


def is_kb_scene(task):
    """任务命中 5 桶关键词 = 知识调用场景。返回 [(桶名, 命中关键词)] 或 []"""
    hits = []
    for b in ROUTE_TABLE:
        kw = [k for k in b["keywords"] if k in task]
        if kw:
            hits.append((b["name"], kw))
    return hits


def read_transcript(path):
    """读 JSONL transcript → 返回 [(role, text)]，行损坏跳过"""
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


def find_last_kb_scene(msgs):
    """找最后一则知识场景任务。返回 (任务, 桶命中) 或 (None, None)"""
    user_tasks = []
    for role, text in msgs:
        if role == "user":
            task = task_of(text)
            if task:
                user_tasks.append(task)
    if not user_tasks:
        return None, None
    # 从最后一则 user 任务向前回溯（含自身），最多 MAX_BACKTRACK 则
    for task in reversed(user_tasks[-MAX_BACKTRACK:]):
        hits = is_kb_scene(task)
        if hits:
            return task, hits
    return None, None


def log_path():
    """动态取审计日志路径（环境变量可重定向，便于隔离测试）"""
    return os.environ.get("AUDIT_LOG", DEFAULT_LOG)


def append_log(entry):
    path = log_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        fcntl.flock(f, fcntl.LOCK_UN)


# ── v0.4.4 实跑判据根治（2026-11-06·Qoder Desktop·皮叔令「彻底根治，不能出错」）────────
# 【病根·实测，⛔推测】旧判据对**本会话 transcript** 直调返回 True，命中片段只有两处：
#   ① Skill 工具 args 的散文（"…跑 search_kb 验证…"是我描述要做什么）
#   ② `grep -n "real_run" … audit_search_kb.py`（我在读自己的仪器）
#   ——两者都没跑过检索。病根不在"少匹配了几个调用形状"，在**扫描面**：
#   `if "search_kb" in json.dumps(tc)` 把工具名/任意参数/散文一并纳入，
#   于是「提到」与「做了」在该判据下不可区分 ⇒ 该判据的真值不携带"动作发生"的信息（假绿）。
#   此前三轮补丁各修一个形状（env 前缀 / 字母面 / 相对路径），皆未触本质＝同一病复发。
# 【主要矛盾·锚点两列对立面（⛔因果链）】
#   A 命令/文本面：会话内可归因、覆盖任何调用形状 —— 失效侧＝可被"提及"零成本满足 → 假绿
#   B 产物真源面（trail source=cli）：提及产生不出行（成本=真起进程）—— 失效侧＝trail 是**全机
#      共享文件**（并发会话＋兄弟端同写一列），行无法归因到本回合 → 拿它判单回合＝把别端的行
#      算成我的 → 同一族假绿换壳复活
#   判定：结构性冲突成立——把判据推向任一面，都把另一面的失效变成主失效；两面皆不可弃
#   （弃 A→--drill/异常退出等不落账的真跑被诬为没跑；弃 B→"提一句"即骗过仪器）。
# 【根治形态（不是扩词表）】主判据＝**调用语法位**匹配（解释器 token 在命令位 ∧ 行首非只读
#   文本命令 ∧ search_kb 引用 token 同行），产物面降为**佐证率**读数（常驻测量主判据的假绿残留，
#   ⛔靠人记得抽检——愿景①③），二者分字段落账，⛔合成一个布尔冒充"完备取证"。
# 【诚实边界（三条，⛔宣称杜绝）】
#   ①残留假绿面＝把示例命令真·执行（`bash -c "python3 search_kb.py"` 与合法嵌套同形，机器不可分）；
#     伪造成本从"提一句"升到"本回合跑一条含该串的 shell 命令"，且佐证率异常时可被读数抓到。
#   ②残留假红面＝包裹脚本（先写 probe.py 再 `python3 probe.py`，内部 import search()）两证皆无；
#     判据作用域明写＝「以 search_kb 为进程/模块入口的直接调用」，⛔宣称覆盖全检索出口。
#   ③跨端兼容：real_run 三态语义与 miss 判据**一字不动**（兄弟端读数口径不降不升，
#     本件多端共写），新增字段仅追加；11-06 前老行无佐证字段，比对须分段（派生不回溯·历史是事实）。
_EXEC_KEYS = ("command", "cmd", "script", "code", "shell", "stdin")   # ⛔扫 json.dumps(tc) 全包
# 只读文本命令：行首命中即整行不参与判定——"描述命令"≠"执行命令"（用例15/16 钉负例）。
# ⛔不列 bash/sh/env：它们后面的串是真执行（嵌套形态见 `_line_is_invocation` ③）。
_NONEXEC_HEADS = frozenset(("grep", "rg", "cat", "head", "tail", "less", "more", "sed", "awk",
                            "ls", "find", "fd", "echo", "printf", "man", "tree", "wc", "sort",
                            "uniq", "git", "diff", "vi", "vim", "nano", "jq", "open", "cp",
                            "mv", "rm", "md5", "shasum"))
# 引用 token：`search_kb.py` 或以它为模块的 -m/import/from 形态。
# ⚠️边界纪律（v0.4.4 实测补刀）：字面前置排除 [\w.-]——否则 **audit_search_kb.py /
#   eval_search_kb.py / test_search_kb.py** 这些"文件名里含着 search_kb.py"的同族件会被
#   当成检索调用（本端最常见的编辑动作 `python3 - <<PY … p="audit_search_kb.py" …` 当场假绿）。
#   真调用形态的前置字符恒为 空格/斜杠/引号/行首，不受此约束影响。
_KB_REF_PTN = re.compile(r"(?<![\w.-])(?:search_kb\.py|(?:-m\s+|import\s+|from\s+)search_kb\b)")
# 解释器 token：允许 venv 绝对路径/相对路径/带版本号；前缀含引号位是为放行 bash -c "python3 …"
_INTERP_PTN = re.compile(r"""(?:^|[\s;&|(`'"])(?:[\w./$~+-]*python[\d.]*)\b""")
_SPLIT_HEAD = re.compile(r"""[\s;&|(`'"]""")
_TIME_KEYS = ("timestamp", "ts", "created_at", "time", "datetime")   # 端字段名不统一，逐个探


def _raw_lines(transcript_path):
    """transcript JSONL → 原始条目列表（与 read_transcript 同过滤口径：跳空行/坏行，
    ⛔不额外过滤——两处索引必须 1:1 对齐，否则 scene_start 错位＝跨索引取证失真）。"""
    raws = []
    with open(transcript_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                raws.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return raws


_SEG_SPLIT = re.compile(r"\|\||&&|[;\n|]")   # shell 段分隔（复合命令逐段判，⛔整行判）


def _segment_is_invocation(seg):
    """单个 shell 段是否为「以 search_kb 为入口的调用」——三条同时成立（⛔只认名字出现）：
    ①出现 search_kb 引用 token ②出现解释器 token（含 .venv-st/bin/python、绝对/相对路径形态）
    ③段首命令不在只读文本命令表（`grep -rn "python3 search_kb.py"` 里的示例串是**描述**非执行）"""
    stripped = (seg or "").strip()
    if not stripped or stripped.startswith("#") or not _KB_REF_PTN.search(stripped):
        return False
    head = _SPLIT_HEAD.split(stripped, 1)[0]
    if os.path.basename(head).lower() in _NONEXEC_HEADS:
        return False
    return bool(_INTERP_PTN.search(stripped))


def _line_is_invocation(line):
    """逐**段**判定。v0.4.4 实测补刀（影响面扫描逮出的假红，用例21 钉死）：
    真实调用常见形态是带横幅的复合命令——`echo "=== ⑧ 立场卡实跑 ==="; python3 …/search_kb.py "…" | head -8`
    整行判 ⇒ 段首=echo ⇒ 被只读表误杀 ⇒ **真跑被诬为没跑**（假红，与本轮根治的假绿同族反向）。
    改逐段后：echo 段仍被排除，python3 段命中 ⇒ 两态都能区分（⛔整行首 token 一票否决）。"""
    return any(_segment_is_invocation(seg) for seg in _SEG_SPLIT.split(line or ""))


def _tc_is_search_kb_call(tc):
    """工具调用 → 是否为 search_kb 调用。**字段级收窄**：只看执行类字段
    （command/cmd/script/code/shell/stdin），⛔散文型 args（Skill/Task/Agent 描述、
    Read 的 path、Write 的 content）永不参与——实测假绿两处正从这条路进来。"""
    inp = tc.get("input") if isinstance(tc, dict) else None
    if not isinstance(inp, dict):
        return False
    for key in _EXEC_KEYS:
        val = inp.get(key)
        if isinstance(val, str):
            for line in val.splitlines():
                if _line_is_invocation(line):
                    return True
    return False


def _entry_local_dt(raw):
    """条目时间 → 本地 naive datetime；不可得/不可信 → None（fail-open，佐证面不判）。
    带 Z/偏移 → 按 UTC 瞬转换（不依赖 tz 库，Win 可用）；无时区 → 按本地。
    合理性闸：落点须在 [now-12h, now+2h] 之外一律不采信——把"naive-本地被当 UTC 解析"
    这类时区误读当场拦住（它给出的锚点是未来的，用例19 端到端钉这条转换）。"""
    now = datetime.now()
    if not isinstance(raw, dict):
        return None
    for k in _TIME_KEYS:
        v = raw.get(k)
        if not isinstance(v, str) or not v.strip():
            continue
        s = v.strip()
        try:
            body = s[:-1] if s[-1] in ("Z", "z") else s
            body = re.split(r"[+-]\d{2}:?\d{2}$", body)[0]
            fmt = ("%Y-%m-%dT%H:%M:%S.%f" if "." in body
                   else "%Y-%m-%dT%H:%M:%S" if "T" in body else "%Y-%m-%d %H:%M:%S")
            dt = datetime.strptime(body.rstrip("Zz"), fmt)
            if s[-1] in ("Z", "z") or re.search(r"[+-]\d{2}:?\d{2}$", s):
                dt = _dt_from_utc_naive(dt)
        except Exception:
            continue
        if now - timedelta(hours=12) <= dt <= now + timedelta(hours=2):
            return dt
    return None


def _dt_from_utc_naive(dt_naive):
    """无时区的 UTC naive → 本地 naive（stdlib，跨平台）。"""
    import calendar
    import time as _time
    try:
        return datetime.fromtimestamp(calendar.timegm(dt_naive.timetuple()))
    except Exception:
        return dt_naive


def _corroboration(transcript_path, scene_start):
    """产物面佐证（v0.4.4 新增·只读数不判回合）：窗口 [场景条目时间, now+120s] 内
    trail 里 source=cli 的行数与端归因分布。⛔参与 real_run——锚点 B 的失效侧
    （全机共享·并发会话/兄弟端同写）决定的，用例19 钉住"有行但未调用 ⇒ 仍 False"。
    时间锚取不到（老端无时间字段/格式不认）→ None＝不判，⛔不猜成"无佐证"（假红）。
    返回 {"cli_rows","host_matched","host_unattributed","corroborated"} 或 None。"""
    try:
        raws = _raw_lines(transcript_path)
        anchor = None
        for i in range(scene_start, min(scene_start + 6, len(raws))):
            anchor = _entry_local_dt(raws[i])
            if anchor is not None:
                break
        if anchor is None:
            return None
        now = datetime.now() + timedelta(seconds=120)
        mine = _host_of(transcript_path)
        if not os.path.isfile(_TRAIL_PATH):
            return None
        with open(_TRAIL_PATH, encoding="utf-8", errors="replace") as f:
            tail = f.readlines()[-400:]
        n_all = n_mine = n_unattr = 0
        for line in tail:
            try:
                d = json.loads(line)
            except Exception:
                continue
            if not isinstance(d, dict) or d.get("source") != "cli":
                continue
            try:
                ts = datetime.strptime(str(d.get("ts", "")), "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            if not (anchor <= ts <= now):
                continue
            n_all += 1
            h = d.get("host")
            if h == mine:
                n_mine += 1
            elif h in (None, "", "?"):      # 端未挂 KB_HOST（旧行/未升级端）＝未归因，如实分桶
                n_unattr += 1
        return {"cli_rows": n_all, "host_matched": n_mine, "host_unattributed": n_unattr,
                "corroborated": bool(n_mine or n_unattr)}
    except Exception:
        return None


def _real_run(transcript_path, scene_start):
    """实跑回执判据（v0.4.4·根治版）：只认**调用语法位**命中，不认名字出现。
    True=本会话内确有以 search_kb 为入口的调用；False=段内有工具调用但无调用形；
    "unknown"=整段零 tool_call 结构（端形态未识别·如实⚪不猜——判据未绑对象=假红/假绿双风险）。
    判据结构与失效边界见上方 v0.4.4 根治注；产物面佐证另见 `_corroboration()`（⛔合进本函数）。"""
    try:
        raws = _raw_lines(transcript_path)
        if scene_start >= len(raws):
            return "unknown"
        saw_tool_call = False
        for d in raws[scene_start:]:
            for tc in _tr.extract_tool_calls(d):
                saw_tool_call = True
                if _tc_is_search_kb_call(tc):
                    return True
        return "unknown" if not saw_tool_call else False
    except Exception:
        return "unknown"



# ── v0.4 引用溯源判据（2026-10-13·Qoder CN·皮叔令「既然是启动D3标榜火力全开，
#     立场卡检索总是由AI心情执行，那不行」）──────────────────────────────
# 补的缺口：本件原判「注入送达 vs 使用」，card_id_guard 判「新卡编号防撞」，
#   「回复里引用的卡号是否出自当次实跑 hits」此前**无任何机械消费者**（C-072 同型病）。
# 三条判据（全部 fail-open，读不到即不判，⛔不阻断 Stop 链）：
#   cited      = 回复文本中出现的卡号集合（S/C/K 前缀，3-4 位）
#   fabricated = 卡号既不在当日 trail hits、KB 里也无实体卡文件 → 🔴 疑似编造
#   uncited_real = 卡文件真实存在但本会话无实跑来源 → 🟡 凭记忆引用（未检索）
#   ran_not_used = 本回合确有实跑(real_run=True) 而 cited 为空 → ⚠️ 跑而未用
# 诚实边界（机械判不了的两件事，⛔不假装覆盖）：
#   ①语义相关性——引了 A 卡但真正对症的是 B 卡（S917 漏引案）不报，
#     机器只能管「可追溯 + 必须有」，不能管「用得对不对」（对齐 triwich §机械化边界）。
#   ②引用形式不受控——AI 用自然语言转述卡义而不写卡号，判据会误报 ran_not_used，
#     故此态只作 ⚠️ 显形，不进 miss 硬判、不改 exit 码。
# (?<![\w-]) 排除 QCN-20261013/LRN- 等错误编号被误抓成卡号（假阳性源）；
# \d{3,} 不设上限，使 S99991 这类超长编造号也能进校验（原 {3,4} 会静默放过）。
# v0.4.3（2026-11-06·Qoder Desktop·任务卡「卡片系统真消费机制」开口项②·你批"✓"）：
#   字母面 [SCK] → [SCKZY]。病根不是"少抓了几个号"，是**方向性假红**——知识池读书卡(#Z…)
#   与 Y 族卡的编号只存在于 frontmatter `kb_no`（实测 认知升级-卡片2 → kb_no: #Z1078，
#   文件名/标题/路径里一个 Z 号都没有），旧口径下 AI 依注入老实引用 #Z1078 时：
#   ①永不可能进 cited ⇒ 消费率被系统性低估（本端实测对照口径比主口径低 ~10pp）；
#   ②更坏的一侧：真引用会落进 fabricated＝判你/AI"编造卡号"。⇒ 扩字母面必须与
#   取号补源(_display_id)+Z/Y 存在性保守降级同批改，单改正则=造新假红（用例12/13 钉）。
#   数字下界仍 {3,}：实测 S/C/Z/Y 全局号 ≥3 位，放到 1 位会把 CPU9/T20 类型号误抓成卡号。
_CARD_PTN = re.compile(r"(?<![\w-])([SCKZY]-?\d{3,})")
# 编号只在 frontmatter 的族（文件名抠不到）——存在性判据对这两族保守降级，见上
_FM_ONLY_LETTERS = ("Z", "Y")
_KB_LIB_DIRS = [os.path.expanduser(u) for u in (
    "~/[日记仓库]/2-知识库/09-AI学习库",
    "~/[日记仓库]/2-知识库/08-概念层",
    "~/[日记仓库]/2-知识库/05-知识池",
)]


def norm_card(c):
    """卡号规范化：大写 + 去内部横线（C-153 == C153）"""
    return (c or "").upper().replace("-", "")


_DISPLAY_ID_CACHE = {}


def _display_id(path):
    """卡文件 → frontmatter 全局编号（Z1078/Y408…）；取不到返 ""。
       与 search_kb._card_id 同一字段链 kb_no→concept_id→card_id（⛔另起一套真源），
       ⛔不 import search_kb：Stop 钩子不得为取号背上引擎 import/换身成本——此处只
       解析文件头，失败即空串（fail-open·宁可少判不误判）。进程内 memo 防同日重读。"""
    if path in _DISPLAY_ID_CACHE:
        return _DISPLAY_ID_CACHE[path]
    out = ""
    try:
        with open(os.path.expanduser(path), encoding="utf-8", errors="replace") as f:
            if f.readline().strip() != "---":
                raise ValueError("no fm")
            fm = {}
            for line in f:
                if line.strip() == "---":
                    break
                m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line.rstrip("\n"))
                if m:
                    fm.setdefault(m.group(1), m.group(2).strip().strip('"\''))
        for k in ("kb_no", "concept_id", "card_id"):
            v = fm.get(k)
            if not v:
                continue
            raw = v.lstrip("[").split(",")[0].strip().strip('"\'')
            m = re.search(r"([A-Z])-?(\d{1,5})", raw)
            if m:
                out = m.group(1) + m.group(2)
                break
    except Exception:
        out = ""
    _DISPLAY_ID_CACHE[path] = out
    return out


def _trail_ids_of_day(day=None, limit=3000):
    """当日 trail 全部 hits 的卡号集合；读不到/无当日行 → None（fail-open 不判溯源）"""
    try:
        if not os.path.isfile(_TRAIL_PATH):
            return None
        day = day or datetime.now().strftime("%Y-%m-%d")
        with open(_TRAIL_PATH, encoding="utf-8", errors="replace") as f:
            rows = [json.loads(l) for l in f.readlines()[-limit:] if l.strip()]
        ids = set()
        hit_today = False
        for d in rows:
            if not str(d.get("ts", "")).startswith(day):
                continue
            hit_today = True
            for h in d.get("hits", []) or []:
                blob = str(h.get("title", "")) + " " + str(h.get("path", ""))
                found = _CARD_PTN.findall(blob)
                for m in found:
                    ids.add(norm_card(m))
                # v0.4.3 取号补源：文件名/标题里没有编号的族（知识池 #Z…）改从
                #   frontmatter 取——只给"本行一个号都没抓到"的 hit 补，成本有界。
                if not found:
                    cid = _display_id(h.get("path", ""))
                    if cid:
                        ids.add(norm_card(cid))
        return ids if hit_today else None
    except Exception:
        return None


def _card_file_exists(nc):
    """KB 里是否有该卡的实体文件。v0.4.5 起薄壳委托 card_lookup（⛔两套存在性真源）；
    语义与原实现一致：库不可达→False（调用方 citation_provenance 对 Z/Y 已保守降级，
    行为面未变·兄弟端读数口径不升不降）。"""
    return card_lookup(nc)[0] == "in"


def _walk_md(limit=20000):
    """三库递归遍历 .md 文件（v0.4.5 实测补刀：旧实现用 os.listdir **不递归**，
    而 05-知识池 有 89 个子目录（实测 3069 篇 md 全在子目录里）——真在册的卡被扫不到
    就返 'out' ⇒ 本件会亲手再造一条它自己要治的假红。改为 walk，并如实回报是否触顶。
    返回 (paths, truncated)。"""
    out = []
    trunc = False
    for d in _KB_LIB_DIRS:
        if not os.path.isdir(d):
            continue
        try:
            for root, _dirs, files in os.walk(d):
                for fn in files:
                    if fn.endswith(".md"):
                        out.append(os.path.join(root, fn))
                        if len(out) >= limit:
                            return (out, True)
        except Exception:
            continue
    return (out, trunc)


def card_lookup(nc):
    """卡号 → 存在性三态 ('in'|'out'|'unknown', [paths])。**全系统存在性唯一真源**。
    v0.4.5 立（2026-11-11 假红仪器案）：本端此前没有存在性指定仪器，于是拿
      `search_kb.py` 的**召回结果**当存在性反证——召回是"排序后的相关度前 N"，
      零命中只证明"没排进前 N"，不证明"库里没有"。实案：C-066 真实在册
      （`08-概念层/C-066-同指令跨工具差异须做对照实验而非默认归己.md`），
      因一次语义检索零命中被我判成"我凭格式记忆编出来的"并向你认错——
      仪器用错方向，造出一条**假红自诬**（比假绿更贵：它让 AI 用可查的事实认错）。
    判据：库全部不可达 / 遍历触顶 ⇒ 'unknown'（⛔把"查不到库""扫不完"当"卡不存在"）；
      文件名 glob 命中 ⇒ 'in'；Z/Y 族 glob 不到时补 frontmatter 取号扫描。"""
    nc = norm_card(nc)
    if not nc:
        return ("out", [])
    files, truncated = _walk_md()
    if not files:
        return ("unknown", [])          # 三库全部不可达/为空——不可判，⛔当"不存在"
    ptn = re.compile(r"(?:^|[^0-9])" + re.escape(nc) + r"(?:[^0-9]|$)")
    hits = [p for p in files if ptn.search(norm_card(os.path.basename(p)))]
    if hits:
        return ("in", hits)
    if nc[:1] in _FM_ONLY_LETTERS:
        if truncated:
            return ("unknown", [])      # 需逐篇取号但遍历已触顶：扫不全≠不存在
        # 全等比对（⛔子串：nc=Z107 会命中真号 Z1078＝反向假绿"这号在册"）
        fm_hits = [p for p in files if norm_card(_display_id(p)) == nc]
        return ("in", fm_hits) if fm_hits else ("out", [])
    return ("out", [])


# ── v0.4.5 存在性断言腿（对象域加宽：不依赖 KB 场景·2026-11-11 假红仪器案）───────
# 【为什么另起一条腿】citation_provenance 量的是「引用了当日检索之外的号」，
#   且只在 KB 场景内开火（audit() 的 `if not task: return 0`）——本案的错误方向
#   相反（指控真卡不存在），且发生在一个非检索回合的自逮陈述里 ⇒ 旧腿结构上不可能逮到。
#   按守卫编写规范 §3.5「对象域也是窗口」：判据正确但对象域开错窗口＝该窗内恒绿＝假绿。
# 【判据】同一行内同时出现 ①卡号 ②存在性断言词，才构成可判断言（⛔跨行缝合＝
#   把不相干的两句拼成一条指控）。再与 card_lookup 三态对照：
#   断言「无」而实有 → 红（假红自诬）；断言「有」而实无 → 红（凭空指认）。
# 【撤回豁免】同行带更正/认错标记（RETRACTION_RE）→ 不判——本条腿上线当晚的第一句
#   合法更正「#C066 并非不存在，上轮说法是我错了」若被自己的仪器逮成红，
#   就是拿新尺子重演同一族错（负例用例23 钉死）。残留：更正标记离断言词超过一行时
#   仍会误判（假红残留面，留痕可抽检，⛔宣称杜绝）。
_NEG_CLAIM_RE = re.compile(r"不存在|没找到|未找到|查无|无此卡|没有这张|并无此|不存在的卡"
                           r"|凭空|我编的|是我编|编出来的|编造|虚构|幻觉出来的|不存在的")
_POS_CLAIM_RE = re.compile(r"确实存在|真存在|确实在册|就在库里|这张卡是真的|卡是真的|文件确在")
_RETRACTION_RE = re.compile(r"更正|纠正|我说错|我错|判错|误判|错了|不实|冤枉|假红|收回|致歉|道歉|冤枉")
_CARD_TOKEN_RE = re.compile(r"#?([SCKZY]-?\d{3,})")


def existence_claims(text):
    """正文 → [(line, card, dirn)]。dirn='neg'|'pos'|'amb'；同行共现才算。
    ⚠️用例24 实测教训：一行里同时出现「不存在」与「确实存在」时（多卡同行很常见），
    方向不可归给任一张卡——猜哪边都会造新假红/假绿，故判 'amb' 不判（保守）。"""
    out = []
    for ln in (text or "").splitlines():
        cards = {norm_card(m) for m in _CARD_TOKEN_RE.findall(ln)}
        if not cards:
            continue
        neg, pos = bool(_NEG_CLAIM_RE.search(ln)), bool(_POS_CLAIM_RE.search(ln))
        if not (neg or pos):
            continue
        dirn = "amb" if (neg and pos) else ("neg" if neg else "pos")
        for c in sorted(cards):
            out.append((ln.strip()[:160], c, dirn))
    return out


def existence_verdicts(claims):
    """断言 ↔ 库真态对照 → (rows, alarm_lines)。库不可达 / 方向歧义 ⇒ 不判红。"""
    rows, bad = [], []
    for ln, card, dirn in claims:
        st, paths = card_lookup(card)
        wrong = (dirn == "neg" and st == "in") or (dirn == "pos" and st == "out")
        retracted = dirn == "neg" and bool(_RETRACTION_RE.search(ln))
        rows.append({"card": card, "asserted": dirn, "lookup": st,
                     "wrong": bool(wrong and not retracted),
                     "retraction_exempt": bool(retracted),
                     "path": (paths[0] if paths else "")[:200], "line": ln})
        if wrong and not retracted:
            bad.append(rows[-1])
    return rows, bad


def existence_log_path():
    """独立台账：⛔混进 audit_log——那边 total 是 miss 率分母，加条目＝污染兄弟端口径。"""
    return os.environ.get("AUDIT_EXISTENCE_LOG") or os.path.expanduser(
        "[记忆共享中心]/脚本中心/logs/kb_existence_audit.jsonl")


def existence_leg(payload, msgs=None):
    """Stop 钩子腿：取本轮助手正文做存在性对账。显形不阻断，异常一律吞（fail-open）。"""
    text = payload.get("last_assistant_message") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip():
        for role, t in (msgs or []):
            if role == "assistant":
                text = t
    if not isinstance(text, str) or not text.strip():
        return 0
    claims = existence_claims(strip_inject(text))
    if not claims:
        return 0
    rows, bad = existence_verdicts(claims)
    entry = {"ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
             "src": "stop-existence", "claims": len(rows),
             "wrong": len(bad),
             "unknown_lib": sum(1 for r in rows if r["lookup"] == "unknown"),
             "cards": [r["card"] for r in rows],
             "host": _host_of((payload or {}).get("transcript_path") if isinstance(payload, dict) else None)}
    try:
        p = existence_log_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            fcntl.flock(f, fcntl.LOCK_UN)
    except Exception:
        pass
    for r in bad:
        if os.environ.get("AUDIT_SELFTEST"):   # 夹具静音：自测文本天然命中判据，⛔混进真报警
            break
        if r["asserted"] == "neg":
            print("⚠️ kb_existence_audit：正文断言 #%s 不存在/系编造，但它**在库里**——%s\n"
                  "   → 假红自诬（QD-20261111-005）。存在性只认 `audit_search_kb.py --exists %s`，"
                  "⛔拿 search_kb 召回零命中当「不存在」（召回＝相关度前 N，不是库的补集）。"
                  % (r["card"], os.path.basename(r["path"]), r["card"]))
        else:
            print("⚠️ kb_existence_audit：正文断言 #%s 确实在册，但三个库目录里查不到实体——凭空指认。\n"
                  "   → 复核 `audit_search_kb.py --exists %s`（unknown=库不可达时本条不判）。" % (r["card"], r["card"]))
    return 0


def cli_exists(tokens):
    """人工口：`--exists C066 S1053 …` → 每个号给三态 + 可指位路径（存在性唯一出口）。
    退出码：0=全在册 / 1=有不在册 / 2=库不可达（⛔把不可达回成"不存在"）。"""
    print("KB 存在性对账（真源=card_lookup·库目录 %d/%d 可达）"
          % (sum(1 for d in _KB_LIB_DIRS if os.path.isdir(d)), len(_KB_LIB_DIRS)))
    rc = 0
    if not tokens:
        print("  用法: --exists C066 [S1053 …]")
        return 0
    for tk in tokens:
        st, paths = card_lookup(tk)
        mark = {"in": "✅在册", "out": "🔴不在册", "unknown": "⚪库不可达"}[st]
        where = ("｜" + " ｜".join(p.replace(os.path.expanduser("~"), "~") for p in paths[:3])) if paths else ""
        print("  %s %-8s %s" % (mark, norm_card(tk), where))
        if st == "out":
            rc = 1
        if st == "unknown":
            rc = max(rc, 2)
    return rc


def existence_report(limit=15):
    p = existence_log_path()
    if not os.path.isfile(p):
        print("（存在性台账为空·%s）" % p)
        return 0
    rows = []
    with open(p, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    n_w = sum(1 for r in rows if r.get("wrong"))
    print("存在性断言回合 %d · 断言 %d 条 · 误判 %d · 库不可达 ⚪ %d"
          % (len(rows), sum(r.get("claims", 0) for r in rows), n_w,
             sum(r.get("unknown_lib", 0) for r in rows)))
    for r in rows[-limit:]:
        print("  %s %s 断言%s 误判%s | %s" % (
            "⛔" if r.get("wrong") else "✅", r.get("ts"),
            r.get("claims"), r.get("wrong"), ",".join(r.get("cards", [])[:6])))
    return 0


def citation_provenance(after_text, day_ids, real_run):
    """回复引用卡号 ↔ 当日实跑 hits 一致性。day_ids 为 None 时整体不判（fail-open）。"""
    if day_ids is None:
        return None
    cited = {norm_card(m) for m in _CARD_PTN.findall(after_text or "")}
    fabricated, uncited_real = [], []
    for c in sorted(cited):
        if c in day_ids:
            continue
        if c[:1] in _FM_ONLY_LETTERS:
            # 存在性判据 `_card_file_exists` 靠文件名 glob，Z/Y 族编号不住在文件名里
            #   ⇒ 判不到实体 ≠ 编造。保守降级：记 uncited_real（未检索引用），
            #   ⛔升级成 fabricated（指控编造卡号）。已知残留：纯编的 #Z 号本轮不判编造
            #   ——要判需 build_docs 级 id 映射（Stop 钩子不宜背），留作登记缺口。
            uncited_real.append(c)
            continue
        (uncited_real if _card_file_exists(c) else fabricated).append(c)
    ran_not_used = bool(real_run is True) and not cited
    if not cited and not ran_not_used:
        return None
    return {"cited": sorted(cited), "fabricated": fabricated,
            "uncited_real": uncited_real, "ran_not_used": ran_not_used}


def audit(transcript_path):
    if not transcript_path or not os.path.isfile(transcript_path):
        return 0
    msgs = read_transcript(transcript_path)
    if not msgs:
        return 0
    task, hits = find_last_kb_scene(msgs)
    if not task:
        return 0
    # 场景任务之后全部文本（含工具调用渲染）搜 search_kb 字样
    scene_start = None
    for i, (role, text) in enumerate(msgs):
        if role == "user" and task_of(text) == task:
            scene_start = i
            break
    if scene_start is None:
        return 0
    after_text = " ".join(strip_inject(t) for _, t in msgs[scene_start:])
    # 修复①：trail 才是"已注入"的真源（注入走 additionalContext，不进 transcript）
    tkeys = _trail_recent_keys()
    injected = bool(tkeys) and norm_task(task) in tkeys
    # 2026-12-14 根治（2.2.38 Win反馈·假绿）：trail 有记录≠宿主真收到注入。
    #   Windows 上钩子 os.execv 换身+10s 超时→rc=124/bytes=0（算力花了、结果算了、stdout 被丢），
    #   但 kb_query_trail 已落 3 条候选 → 旧判据仍记 injected=True（假绿掩盖真实漏推）。
    #   交叉 kb_degrade 的 hook_deadline_exceeded：窗口内有超预算事件即降级为 computed_not_delivered。
    entry_ts = datetime.now().strftime("%Y-%m-%d %H:%M")  # v2.2.42根治:引用前定义
    _deadline_hit = _deadline_tasks_since(entry_ts) if injected else False
    if injected and _deadline_hit:
        injected = False
    # 可归因字段（验收线"miss 率可解释"）：⛔再不让"判据自身失效"与"确实没注入"
    #   共用一个 False——本次病灶正是二者不可分，导致 53% 这个数字本身不可信。
    inject_evidence = ("trail_hit" if injected else
                       ("computed_not_delivered" if _deadline_hit else
                        ("trail_unresolved" if tkeys is None else "trail_miss")))
    real = _real_run(transcript_path, scene_start)   # v0.3(P5)：被推送≠实跑，分字段独立取证
    corr = _corroboration(transcript_path, scene_start)   # v0.4.4：产物面只作读数，不进回合判定
    entry = {
        "ts": entry_ts,
        "task": task[:100],
        "type": " / ".join(b for b, _ in hits),
        "buckets": [b for b, _ in hits],
        "miss": False, "injected": injected, "inject_evidence": inject_evidence,
        "real_run": real,
        "src": "stop-audit",
        "host": _host_of(transcript_path),
        "route_ver": _route_ver(),
    }
    if corr is not None:   # 时间锚/trail 不可得 → 不加字段（⛔写 False 冒充"查过没佐证"）
        entry["real_run_corroborated"] = corr["corroborated"]
        entry["trail_cli_in_window"] = corr["cli_rows"]
        entry["trail_cli_host"] = "%d/%d" % (corr["host_matched"], corr["host_unattributed"])
    if not injected and real is not True:
        if "search_kb" in after_text:
            entry["mention_only"] = True   # 正文提及无宿主回执：保守不判miss（沿用旧口径），但落条目进分母
        else:
            entry["miss"] = True
    # v0.4 引用溯源（fail-open：异常/无当日 trail 则不加字段、不报警）
    try:
        _quiet = bool(os.environ.get("AUDIT_SELFTEST"))   # 夹具静音：自测文本天然触发判据，⛔不混进真报警
        prov = citation_provenance(after_text, _trail_ids_of_day(), real)
        if prov and not _quiet:
            entry["cited"] = prov["cited"]
            entry["fabricated"] = prov["fabricated"]
            entry["uncited_real"] = prov["uncited_real"]
            entry["ran_not_used"] = prov["ran_not_used"]
            if prov["fabricated"]:
                sys.stderr.write("ALERT:CITATION-FABRICATED 回复引用了当日检索与KB均无的卡号: %s\n"
                                 % ",".join(prov["fabricated"]))
            if prov["uncited_real"]:
                sys.stderr.write("ALERT:CITATION-UNTRACED 卡真实存在但本会话无实跑来源(凭记忆引用): %s\n"
                                 % ",".join(prov["uncited_real"]))
            if prov["ran_not_used"]:
                sys.stderr.write("ALERT:CITATION-RAN-NOT-USED 本回合实跑了检索但回复零卡号引用(跑而未用)\n")
    except Exception:
        pass
    append_log(entry)
    return 0


def stats():
    path = log_path()
    if not os.path.isfile(path):
        print("审计日志为空"); return 0
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    total = len(rows)
    miss_rows = [r for r in rows if r.get("miss") is True]
    by_type = {}
    for r in miss_rows:
        t = r.get("type", "未知")
        by_type[t] = by_type.get(t, 0) + 1
    # 修复④：旧版把 miss 条数当"率"输出（无分母）；v0.2 起记录含 miss=False，
    #         miss 率 = miss 条数 / 场景记录总数，口径可算。
    rate = (100.0 * len(miss_rows) / total) if total else 0.0
    print(f"审计日志共 {total} 条场景记录，其中 miss {len(miss_rows)} 条（miss 率 {rate:.1f}%）")
    print(f"  已注入不算 miss（injected=True）: {sum(1 for r in rows if r.get('injected') is True)} 条")
    known = [r for r in rows if r.get("real_run") in (True, False)]
    n_rr = sum(1 for r in known if r.get("real_run") is True)
    n_unk = sum(1 for r in rows if r.get("real_run") == "unknown")
    print(f"  实跑回执 real_run（v0.4.4·调用语法位取证）: {n_rr}/{len(known)} ｜ 端形态未识unknown⚪: {n_unk} ｜ mention_only未计: {sum(1 for r in rows if r.get('mention_only'))}")
    # v0.4.4 佐证率：命令面声称(真跑) 与 产物面(trail source=cli 行) 的对照读数——
    # 假绿残留的常驻测量器（⛔靠人记得抽检）。无该字段的老行不进分母（11-06 前口径）。
    _cc = [r for r in rows if r.get("real_run") is True and "real_run_corroborated" in r]
    if _cc:
        _ok = sum(1 for r in _cc if r.get("real_run_corroborated") is True)
        print(f"  产物面佐证率（仅新口径行）: {_ok}/{len(_cc)}"
              f"（{100.0 * _ok / len(_cc):.1f}%）｜ 未佐证=命令面独占证据，须人工抽检")
    else:
        print("  产物面佐证率: 无新口径样本（v0.4.4 前老行无该字段·⛔当 0% 读）")
    by_host = {}
    for r in known:
        h = r.get("host", "?")
        a, b = by_host.get(h, (0, 0))
        by_host[h] = (a + (1 if r.get("real_run") is True else 0), b + 1)
    for h, (a, b) in sorted(by_host.items(), key=lambda x: -x[1][1]):
        print(f"    host={h} 真跑率 {100.0 * a / b:.1f}%（{a}/{b}）")
    for t, n in sorted(by_type.items(), key=lambda x: -x[1]):
        print(f"  {t}: {n}")
    print("提示：miss 率 = 审计 miss 条数 / 知识场景任务总数（场景总数需人工/后续统计口径）")
    return 0


def self_test():
    os.environ["AUDIT_SELFTEST"] = "1"   # 夹具静音开关（详见 audit() 内 _quiet）
    # 自测埋点隔离（2026-12-06 统一机制·承 guard_invocation_logger v1.2）：本件 __main__ 的 finally
    #   调 _guard_log_exit() 写 guard_invocations 台账（缺省 hook_auto），消费侧
    #   记忆蒸馏/evolution_deviation.py L779-780 以 trigger_source=="hook_auto" 计愿景①分子、
    #   _total 计所有行 ⇒ 自测每跑一次分子分母同增＝读数偏乐观。此处把埋点台账重定向到临时目录：
    #   ⛔碰真台账、⛔不靠 --source 取值域拒绝（不产生 logger 失败）。不设该 env 时生产落点逐字不变；
    #   自测内子进程 env 由 os.environ 派生 ⇒ 一处顶置覆盖全部再起进程。
    import tempfile as _tf_inj
    os.environ["GUARD_INVOCATION_DIR"] = os.path.join(_tf_inj.gettempdir(), "guard_invocations_selftest")
    """4 用例：回溯命中不记 / 场景无 search_kb 记 miss / 场景有 search_kb 不记 / 坏输入 exit 0"""
    import tempfile
    cases = []
    # 用例1：延续任务回溯命中评估场景，其后文本含 search_kb → 不记
    t1 = tempfile.mktemp(suffix=".jsonl")
    with open(t1, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "<user_query>最严苛且科学的评估这个方案</user_query>"}]}}) + "\n")
        f.write(json.dumps({"role": "assistant", "message": {"content": [{"type": "text", "text": "跑了 python3 search_kb.py 验证"}]}}) + "\n")
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "<user_query>按建议推进</user_query>"}]}}) + "\n")
        f.write(json.dumps({"role": "assistant", "message": {"content": [{"type": "text", "text": "好的，继续执行"}]}}) + "\n")
    # 用例2：场景无 search_kb → 记 miss
    t2 = tempfile.mktemp(suffix=".jsonl")
    with open(t2, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "<user_query>写一篇视频文案</user_query>"}]}}) + "\n")
        f.write(json.dumps({"role": "assistant", "message": {"content": [{"type": "text", "text": "文案如下：……"}]}}) + "\n")
    # 用例3：场景有 search_kb → 不记
    t3 = tempfile.mktemp(suffix=".jsonl")
    with open(t3, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "<user_query>写一篇视频文案</user_query>"}]}}) + "\n")
        f.write(json.dumps({"role": "assistant", "message": {"content": [{"type": "text", "text": "先跑 search_kb.py 再写：……"}]}}) + "\n")

    os.environ["AUDIT_LOG"] = tempfile.mktemp(suffix=".jsonl")

    # 直接测模块级函数（当前模块即被测试对象）
    msgs1 = read_transcript(t1)
    task1, hits1 = find_last_kb_scene(msgs1)
    ok1 = task1 == "最严苛且科学的评估这个方案" and any("评估" in b for b, _ in hits1)
    msgs2 = read_transcript(t2)
    task2, hits2 = find_last_kb_scene(msgs2)
    ok2 = task2 == "写一篇视频文案" and any("写作" in b for b, _ in hits2)
    msgs3 = read_transcript(t3)
    task3, hits3 = find_last_kb_scene(msgs3)
    ok3 = task3 == "写一篇视频文案"
    # 记日志行为：用例2 记、用例3 不记（用独立日志文件）
    LOG_SAVE = os.environ["AUDIT_LOG"]
    os.environ["AUDIT_LOG"] = LOG_SAVE + ".c2"
    n_before = 0
    if os.path.isfile(os.environ["AUDIT_LOG"]):
        n_before = sum(1 for _ in open(os.environ["AUDIT_LOG"]))
    append_log({"ts": "t", "task": task2, "type": "t", "buckets": [], "miss": True, "src": "selftest"})
    n_after = sum(1 for _ in open(os.environ["AUDIT_LOG"]))
    ok4 = n_after == n_before + 1
    # 坏输入
    import subprocess
    p = subprocess.run([sys.executable, __file__], input="not json", capture_output=True, text=True)
    ok5 = p.returncode == 0
    # 用例6（v0.3·P5）：场景+宿主 tool_call 回执含 search_kb → 条目 real_run=True, miss=False
    t6 = tempfile.mktemp(suffix=".jsonl")
    with open(t6, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "<user_query>最严苛评估这个方案</user_query>"}]}}) + "\n")
        f.write(json.dumps({"type": "function_call", "name": "Bash",
                            "arguments": json.dumps({"command": "python3 [记忆共享中心]/脚本中心/search_kb.py 评估"}, ensure_ascii=False)}) + "\n")
    os.environ["AUDIT_LOG"] = LOG_SAVE + ".c6"
    audit(t6)
    rows6 = [json.loads(l) for l in open(os.environ["AUDIT_LOG"], encoding="utf-8")]
    ok6 = len(rows6) == 1 and rows6[0].get("real_run") is True and rows6[0].get("miss") is False
    # 用例7：段内有工具调用但未触碰 search_kb 且正文无提及 → miss=True + real_run=False
    t7 = tempfile.mktemp(suffix=".jsonl")
    with open(t7, "w", encoding="utf-8") as f:
        f.write(json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "<user_query>最严苛评估这个方案</user_query>"}]}}) + "\n")
        f.write(json.dumps({"type": "function_call", "name": "Bash",
                            "arguments": json.dumps({"command": "ls -la"})}) + "\n")
    os.environ["AUDIT_LOG"] = LOG_SAVE + ".c7"
    audit(t7)
    rows7 = [json.loads(l) for l in open(os.environ["AUDIT_LOG"], encoding="utf-8")]
    ok7 = len(rows7) == 1 and rows7[0].get("real_run") is False and rows7[0].get("miss") is True

    # ── 用例14-20：v0.4.4 实跑判据根治（2026-11-06·Qoder Desktop·皮叔令「彻底根治，不能出错」）──
    # 夹具隔离纪律（⛔省）：_corroboration/_trail_recent_keys 读 `_TRAIL_PATH`——不隔离则
    #   用例结论随**生产 trail 当下有没有行**翻转＝恒真夹具温床（正是本轮根治的病族）。
    # 负例设计纪律：每条负例同时断言「被复现的旧错误在此为真」——⛔拿"匹配不上"当绿：
    #   旧判据在负例上若也给 False，该负例毫无检出力，改回旧判据照样全绿（假绿夹具）。
    _TRAIL_SAVE = globals()["_TRAIL_PATH"]
    _tmp_trail = tempfile.mktemp(suffix=".jsonl")
    globals()["_TRAIL_PATH"] = _tmp_trail
    import time as _time
    _now_iso = _time.strftime("%Y-%m-%dT%H:%M:%S", _time.gmtime()) + "Z"

    def _bash(cmd):
        return {"type": "function_call", "name": "Bash",
                "arguments": json.dumps({"command": cmd}, ensure_ascii=False)}

    _TMPROOT = tempfile.mkdtemp()   # 路径必须含 ".qoder"——_host_of 靠它端归因，
                                    # 裸 tmp 路径归因成 "?" ⇒ 用例20 的 host 判据测不到（夹具失真）

    def _run_case(tag, tcs):
        d = os.path.join(_TMPROOT, ".qoder", "projects", "s")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, tag + ".jsonl")
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps({"role": "user", "timestamp": _now_iso, "message": {"content": [
                {"type": "text", "text": "<user_query>最严苛评估这个方案</user_query>"}]}},
                ensure_ascii=False) + "\n")
            for tc in tcs:
                f.write(json.dumps(tc, ensure_ascii=False) + "\n")
        os.environ["AUDIT_LOG"] = LOG_SAVE + "." + tag
        audit(p)
        rs = [json.loads(l) for l in open(os.environ["AUDIT_LOG"], encoding="utf-8")]
        return rs[0] if len(rs) == 1 else {}

    def _old_would_say_true(tcs):
        """旧判据复现（`"search_kb" in json.dumps(tc)`＝名字出现即真）→ 负例检出力的尺。"""
        return any("search_kb" in json.dumps(t, ensure_ascii=False) for t in tcs)

    # 用例14 散文入 args（本轮实测病根原样复现：Skill args 描述"要跑 search_kb"）
    _tc14 = [{"type": "function_call", "name": "Skill",
              "arguments": json.dumps({"skill": "triwich",
                                       "args": "对象=audit_search_kb.py 的 real_run 判据（形如 python3 search_kb.py \"…\"）"},
                                      ensure_ascii=False)}, _bash("ls -la")]
    _r14 = _run_case("c14", _tc14)
    _ok14 = _r14.get("real_run") is False and _old_would_say_true(_tc14)
    # 用例15 读源码/检索该文件名的命令（grep 里出现完整调用串＝描述命令，不是执行）
    _tc15 = [_bash('grep -rn "python3 search_kb.py" [记忆共享中心]/脚本中心 | head -5')]
    _r15 = _run_case("c15", _tc15)
    _ok15 = _r15.get("real_run") is False and _old_would_say_true(_tc15)
    # 用例16 把示例命令写进文档（echo/cat 头部命中只读表 → 整行不参与判定）
    _tc16 = [_bash('echo "用法：python3 search_kb.py --drill <#编号>" >> notes.md')]
    _r16 = _run_case("c16", _tc16)
    _ok16 = _r16.get("real_run") is False and _old_would_say_true(_tc16)
    # 用例17 真调用·venv+env 前缀+--drill（你点名的两态之一；drill 不落账⇒只能由命令面取证）
    _tc17 = [_bash('KB_HOST=qoder [记忆共享中心]/脚本中心/知识联邦引擎/.venv-st/bin/python search_kb.py --drill "#S812"')]
    _r17 = _run_case("c17", _tc17)
    _ok17 = _r17.get("real_run") is True
    # 用例18 真调用·嵌套 shell（bash -c "python3 …"：包装器后的串是真执行）
    _tc18 = [_bash('bash -lc "cd [记忆共享中心]/脚本中心 && python3 search_kb.py 评估"')]
    _r18 = _run_case("c18", _tc18)
    _ok18 = _r18.get("real_run") is True
    # 用例19 真调用·模块入口形态（-m / import 也是以 search_kb 为入口的直接调用）
    _tc19 = [_bash('python3 -c "import search_kb; print(len(search_kb.search(chr(120))))"')]
    _r19 = _run_case("c19", _tc19)
    _ok19 = _r19.get("real_run") is True
    # 用例20 产物面不归因（锚点 B 的失效侧被钉死）：窗口内有别端/别会话的 cli 行，
    #   本回合只跑了 ls ⇒ real_run 一律 False，佐证字段仍如实记 1 行。
    #   本例兼作**时区/窗口换算的端到端正例**：换算若错，corroborated 不会是 True。
    with open(_tmp_trail, "w", encoding="utf-8") as f:
        f.write(json.dumps({"ts": _time.strftime("%Y-%m-%d %H:%M:%S"),
                            "task": "别的并发会话的查询串", "source": "cli",
                            "host": "qoder", "hits": []}, ensure_ascii=False) + "\n")
    _r20 = _run_case("c20", [_bash("ls -la")])
    _ok20 = (_r20.get("real_run") is False
             and _r20.get("real_run_corroborated") is True
             and _r20.get("trail_cli_in_window") == 1
             and _r20.get("trail_cli_host") == "1/0")
    # 用例21 真跑被诬负例（v0.4.4 影响面扫描实测逮出的假红·同族反向）：
    #   带横幅的复合命令 `echo "…"; python3 …/search_kb.py "…" | head -8` ——整行首 token=echo
    #   会被只读表误杀 ⇒ 真跑判成没跑。逐段判定后必须 True（与用例16 成对：同一张只读表，
    #   ⛔一头放宽一头收紧——差别在"该段自己是否执行"，不是"行首是什么"）。
    _tc21 = [_bash('echo "=== 立场卡实跑 ==="; python3 [记忆共享中心]/脚本中心/search_kb.py "端专属 真源唯一" 2>/dev/null | head -8')]
    _r21 = _run_case("c21", _tc21)
    _ok21 = _r21.get("real_run") is True
    globals()["_TRAIL_PATH"] = _TRAIL_SAVE
    try:
        os.remove(_tmp_trail)
    except OSError:
        pass
    os.environ["AUDIT_LOG"] = LOG_SAVE

    # ── 用例8-10：v0.4 引用溯源判据在册负例（2026-10-13·Qoder CN）──
    _ids = {"C153", "S828", "S917"}          # 模拟当日 hits 集合
    _r8 = citation_provenance("依据取自 C-153 与 立场卡#S828", _ids, True)
    _ok8 = (_r8 is not None and _r8["cited"] == ["C153", "S828"]
            and _r8["fabricated"] == [] and _r8["uncited_real"] == []
            and _r8["ran_not_used"] is False)
    _r9 = citation_provenance("依 S9999 与 S99991 判定", _ids, True)
    _ok9 = _r9 is not None and set(_r9["fabricated"]) == {"S9999", "S99991"}
    _r10 = citation_provenance("本轮结论全靠门禁 rc", _ids, True)
    _ok10 = _r10 is not None and _r10["ran_not_used"] is True and _r10["fabricated"] == []
    # 用例11 防误伤：错误编号 QCN-20261013-004 不得被当卡号；trail=None 时整体不判
    _r11a = citation_provenance("见 QCN-20261013-004 与 内部记录", _ids, None)
    _ok11 = (_r11a is None) and (citation_provenance("引用 C-153", None, True) is None)
    # 用例12-13：v0.4.3 知识池 #Z 族——真注入被引用不得判编造 / 未注入保守降级（2026-11-06·QD）
    _pool = ("~/[日记仓库]/2-知识库/05-知识池/认知升级/"
             "认知升级-卡片2-注意力是认知基础.md")
    _zid = norm_card(_display_id(_pool))              # 期望 Z1078（文件名抠不到，只在 fm）
    _r12 = citation_provenance("依据「#Z1078·《认知升级》·卡片2·注意力是认知基础」",
                               {_zid} if _zid else set(), True)
    _ok12 = (bool(_zid) and _r12 is not None and _r12["cited"] == [_zid]
             and _r12["fabricated"] == [] and _r12["uncited_real"] == [])
    _r13 = citation_provenance("依 #Z9999 判定", _ids, True)
    _ok13 = (_r13 is not None and _r13["fabricated"] == []
             and _r13["uncited_real"] == ["Z9999"])   # ⛔升级指控，降级为未检索引用
    # ── 用例22-26：v0.4.5 存在性断言腿（2026-11-11 假红仪器案 QD-20261111-005）──
    # 夹具隔离：临时库 + 临时台账，⛔直读生产库（否则自测结论随全库文件漂移翻转）
    import tempfile as _tf
    _lib = _tf.mkdtemp(prefix="kbfx_")
    for _fn in ("C-066-同指令跨工具差异须做对照实验而非默认归己.md", "S-1053-临时夹具.md"):
        with open(os.path.join(_lib, _fn), "w", encoding="utf-8") as _f:
            _f.write("---\nkb_no: C066\n---\n正文\n")
    _LIB_SAVE, _EX_SAVE = list(_KB_LIB_DIRS), os.environ.get("AUDIT_EXISTENCE_LOG")
    globals()["_KB_LIB_DIRS"] = [_lib]
    os.environ["AUDIT_EXISTENCE_LOG"] = os.path.join(_lib, "ex.jsonl")

    def _ex(text):
        rows, bad = existence_verdicts(existence_claims(text))
        return rows, bad

    # 22 正例：真在册卡被断言"不存在/我编的" → 必须红（本案病发形态，逐字取自 23:4x 实录）
    _r22, _b22 = _ex("顺带自逮：#C066 这条在库里不存在，是我凭格式记忆编出来的。")
    _ok22 = (len(_b22) == 1 and _b22[0]["card"] == "C066"
             and _b22[0]["asserted"] == "neg" and _b22[0]["lookup"] == "in")
    # 23 负例（本腿上线当晚第一句合法更正不得被自家尺子逮红）：带撤回标记 → 豁免
    _r23, _b23 = _ex("更正：#C066 并非不存在——上一轮那句「是我编的」是我错了，卡真在册。")
    _ok23 = (_b23 == [] and any(x["retraction_exempt"] for x in _r23))
    # 24a 负例：断言真不在册的卡不存在＝判对，⛔红；24b：断言"确实在册"而库无 → 红；
    # 24c：一句之内两个方向共存（'amb'）→ 不判（猜方向＝造新错）
    _r24, _b24 = _ex("#S9998 在库里不存在。\n另一条 #S9997 确实存在，可以直接引用。")
    _ok24 = ([x["card"] for x in _b24] == ["S9997"] and _b24[0]["asserted"] == "pos")
    _r24c, _b24c = _ex("#S9998 不存在，而 #S9997 确实存在。")
    _ok24c = (_b24c == [] and all(x["asserted"] == "amb" for x in _r24c) and len(_r24c) == 2)
    # 25 降级：库全部不可达 → unknown，⛔把"查不到库"当"卡不存在"去报警
    globals()["_KB_LIB_DIRS"] = [os.path.join(_lib, "没有这个目录")]
    _r25, _b25 = _ex("#C066 在库里不存在。")
    _ok25 = (_b25 == [] and _r25 and _r25[0]["lookup"] == "unknown")
    globals()["_KB_LIB_DIRS"] = [_lib]
    # 26 同行共现才算：卡号与断言词分处两段散文 → 不构成为可判断言（防跨行缝合误伤）
    _r26, _b26 = _ex("我引用了 #C066 这张卡。\n\n另外，缓存目录不存在，已重建。")
    _ok26 = (_r26 == [] and _b26 == [])
    # 钩子态端到端：existence_leg 落账 + 显形（⛔只测纯函数不测挂载形态）
    _leg_rc = existence_leg({"last_assistant_message": "顺带自逮：#C066 不存在。",
                             "transcript_path": ""})
    _leg_rows = [json.loads(l) for l in
                 open(os.environ["AUDIT_EXISTENCE_LOG"], encoding="utf-8")] if \
        os.path.isfile(os.environ["AUDIT_EXISTENCE_LOG"]) else []
    _ok27 = (_leg_rc == 0 and len(_leg_rows) == 1 and _leg_rows[0]["wrong"] == 1)
    # 28 递归遍历回归（v0.4.5 实测补刀的钉子）：卡住在子目录里必须判 in——
    #   旧 os.listdir 不递归，05-知识池 3069 篇全在 89 个子目录下 ⇒ 真卡被判"不存在"，
    #   本件会亲手再造它自己要治的那条假红。Z 族走 frontmatter 全等取号一并覆盖。
    os.makedirs(os.path.join(_lib, "子目录", "再下层"), exist_ok=True)
    for _fn, _dir, _no in (("C-077-嵌套夹具卡.md", "子目录", "C077"),
                           ("认知升级-卡片3-无号文件名.md", "子目录/再下层", "Z1078")):
        with open(os.path.join(_lib, _dir, _fn), "w", encoding="utf-8") as _f:
            _f.write("---\nkb_no: %s\n---\n正文\n" % _no)
    _ok28 = (card_lookup("C077")[0] == "in" and card_lookup("Z1078")[0] == "in"
             and card_lookup("Z107")[0] == "out")     # 前缀不得冒充全等

    # MUT 恒假变异腿（§3.9）：置假存在性真源 → 用例22 必失去红（红来自库对照，不来自词面）
    _look_save = card_lookup
    globals()["card_lookup"] = lambda nc: ("out", [])
    try:
        _mrows, _mbad = _ex("顺带自逮：#C066 这条在库里不存在，是我凭格式记忆编出来的。")
    finally:
        globals()["card_lookup"] = _look_save
    _mut_ok = (_mbad == [] and _b22 != [])
    globals()["_KB_LIB_DIRS"] = _LIB_SAVE
    if _EX_SAVE is None:
        os.environ.pop("AUDIT_EXISTENCE_LOG", None)
    else:
        os.environ["AUDIT_EXISTENCE_LOG"] = _EX_SAVE

    print(f"用例8 引用在当日hits→fabricated/uncited均空: {'✅' if _ok8 else '❌'}")
    print(f"用例9 编造号(含超5位)→fabricated 命中: {'✅' if _ok9 else '❌'}")
    print(f"用例10 实跑零引用→ran_not_used=True: {'✅' if _ok10 else '❌'}")
    print(f"用例11 错误编号不误抓+无trail不判(fail-open): {'✅' if _ok11 else '❌'}")
    print(f"用例12 #Z真注入(frontmatter取号)→不判编造: {'✅' if _ok12 else '❌'}"
          f"[fm号={_zid or '取不到'}]")
    print(f"用例13 #Z未注入→保守降级uncited_real(⛔fabricated): {'✅' if _ok13 else '❌'}")
    print(f"用例1 回溯命中+已跑search_kb→不记: {'✅' if ok1 else '❌'}")
    print(f"用例2 场景判定（写作）: {'✅' if ok2 else '❌'}")
    print(f"用例3 场景判定: {'✅' if ok3 else '❌'}")
    print(f"用例4 日志追加: {'✅' if ok4 else '❌'}")
    print(f"用例5 坏输入 exit 0: {'✅' if ok5 else '❌'}")
    print(f"用例6 宿主回执含search_kb→real_run=True: {'✅' if ok6 else '❌'}")
    print(f"用例7 有工具调用未跑search_kb→miss=True: {'✅' if ok7 else '❌'}")
    print(f"用例14 散文入args(实测病根)→⛔True 且旧判据确会放行: {'✅' if _ok14 else '❌'}")
    print(f"用例15 grep该文件名→不判实跑(旧判据⚠️放行): {'✅' if _ok15 else '❌'}")
    print(f"用例16 echo示例命令→不判实跑(旧判据⚠️放行): {'✅' if _ok16 else '❌'}")
    print(f"用例17 venv+env前缀+--drill 真调用→True: {'✅' if _ok17 else '❌'}")
    print(f"用例18 bash -c 嵌套真调用→True: {'✅' if _ok18 else '❌'}")
    print(f"用例19 python3 -c import search_kb→True: {'✅' if _ok19 else '❌'}")
    print(f"用例20 产物行在窗口但未调用→real_run False＋佐证字段在场(时区换算端到端): "
          f"{'✅' if _ok20 else '❌'}")
    print(f"用例21 echo横幅+真调用复合命令→True(假红已修): {'✅' if _ok21 else '❌'}")
    print(f"用例22 真在册卡被断言不存在→红(假红自诬被逮): {'✅' if _ok22 else '❌'}"
          f"[bad={[x['card'] for x in _b22]}]")
    print(f"用例23 更正句(撤回标记)→⛔自家尺子不逮合法更正: {'✅' if _ok23 else '❌'}")
    print(f"用例24 判对的「不存在」不红 + 凭空指认「在册」红: {'✅' if _ok24 else '❌'}"
          f"[bad={[x['card'] for x in _b24]}]")
    print(f"用例24c 同行双向共存(amb)→不判(⛔猜方向): {'✅' if _ok24c else '❌'}")
    print(f"用例25 库不可达→unknown⚪不判红(⛔当不存在报警): {'✅' if _ok25 else '❌'}")
    print(f"用例26 卡号与断言词跨行→不构成为断言(防误伤): {'✅' if _ok26 else '❌'}")
    print(f"用例27 钩子端到端→独立台账落账 wrong=1: {'✅' if _ok27 else '❌'}"
          f"[rows={len(_leg_rows)}]")
    print(f"用例28 子目录卡递归可见(C077/Z1078 in·Z107 out): {'✅' if _ok28 else '❌'}")
    print(f"MUT 恒假变异：置假存在性真源后用例22失去红 ⇒ 检出力在库对照: "
          f"{'✅' if _mut_ok else '❌'}")
    print("MUT:OK" if _mut_ok else "MUT:FAIL")
    _entry_ok = True
    _entry_saved = (_TRAIL_PATH, _DEGRADE_PATH, os.environ.get("AUDIT_LOG"))
    try:
        with tempfile.TemporaryDirectory(prefix="audit_entry_ts_") as _entry_dir:
            _entry_task = "评估 entry_ts 回归"
            _entry_tp = os.path.join(_entry_dir, "transcript.jsonl")
            with open(_entry_tp, "w", encoding="utf-8") as _f:
                for _role, _text in (("user", _entry_task), ("assistant", "fixture")):
                    _f.write(json.dumps({"role": _role, "content": _text}, ensure_ascii=False) + "\n")
            globals()["_TRAIL_PATH"] = os.path.join(_entry_dir, "trail.jsonl")
            globals()["_DEGRADE_PATH"] = os.path.join(_entry_dir, "degrade.jsonl")
            for _tag, _hit, _deadline, _expected in (
                    ("injected", True, False, "trail_hit"),
                    ("deadline", True, True, "computed_not_delivered"),
                    ("miss", False, False, "trail_miss")):
                _entry_log = os.path.join(_entry_dir, _tag + ".jsonl")
                os.environ["AUDIT_LOG"] = _entry_log
                with open(_TRAIL_PATH, "w", encoding="utf-8") as _f:
                    if _hit:
                        _f.write(json.dumps({"task": _entry_task}) + "\n")
                with open(_DEGRADE_PATH, "w", encoding="utf-8") as _f:
                    if _deadline:
                        _f.write(json.dumps({"ts": "2099-01-01 00:00:00",
                                             "event": "hook_deadline_exceeded"}) + "\n")
                _case_ok = False
                try:
                    audit(_entry_tp)
                    with open(_entry_log, encoding="utf-8") as _f:
                        _rows = [json.loads(_ln) for _ln in _f if _ln.strip()]
                    _case_ok = (len(_rows) == 1 and _rows[0]["inject_evidence"] == _expected
                                and _rows[0]["injected"] is (_hit and not _deadline)
                                and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", _rows[0]["ts"])))
                except Exception as _exc:
                    print("entry_ts %s 异常: %s" % (_tag, type(_exc).__name__))
                _entry_ok = _entry_ok and _case_ok
                print("entry_ts %s: %s" % (_tag, "PASS" if _case_ok else "FAIL"))
    finally:
        globals()["_TRAIL_PATH"], globals()["_DEGRADE_PATH"] = _entry_saved[:2]
        if _entry_saved[2] is None:
            os.environ.pop("AUDIT_LOG", None)
        else:
            os.environ["AUDIT_LOG"] = _entry_saved[2]
    return 0 if all([ok1, ok2, ok3, ok4, ok5, ok6, ok7, _ok8, _ok9, _ok10, _ok11,
                     _ok12, _ok13, _ok14, _ok15, _ok16, _ok17, _ok18, _ok19, _ok20,
                     _ok21, _ok22, _ok23, _ok24, _ok24c, _ok25, _ok26, _ok27, _ok28,
                     _mut_ok, _entry_ok]) else 1


def _main_entry():
    if len(sys.argv) > 1 and sys.argv[1] == "--stats":
        return stats()
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        return self_test()
    # v0.4.5 存在性指定仪器（人工口·⛔钩子态走此分支）
    if len(sys.argv) > 1 and sys.argv[1] == "--exists":
        return cli_exists(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] in ("--existence-stats", "--existence-report"):
        return existence_report()
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, ValueError):
        return 0
    # 存在性腿先跑：对象域=任何回合（KB 场景外的自逮陈述正是 2026-11-11 案发现场，
    # ⛔放在 audit() 之后会被 `if not task: return 0` 挡在门外）；异常吞掉不影响主审计。
    try:
        existence_leg(payload)
    except Exception:
        pass
    try:
        return audit(payload.get("transcript_path"))
    except Exception:
        return 0


if __name__ == "__main__":
    _rc = 0
    # 自测口识别（2026-12-06 B-2 同族·照 card_id_guard 先例）：本件 __main__ 无「检红 rc 归 0」抹平，
    #   判红已能回真 rc；缺的是**真崩**那一态——原 except Exception 一律退 0，自测崩了会被读成绿。
    #   钩子口 fail-open（异常退 0）逐字保留，仅自测口改为显形＋非 0。
    _SELFTEST_RUN = len(sys.argv) > 1 and sys.argv[1] == "--self-test"
    if _SELFTEST_RUN:  # 2026-12-06 补漏（Stop 家族体检·B-2 同族接线）：埋点重定向原先只在自测函数
        #   内部设，实测「自测口 + main 早崩」仍向真台账灌 1 行 hook_auto（跑前/跑后计数差=1，
        #   跑通版差=0）——把顶置提到 __main__ 的自测判定处，覆盖整条自测路径含早崩；
        #   ⛔钩子口不设（无自测旗时 env 不出现，缺省落点表达式逐字不变＝生产零变化）。
        import tempfile as _tf_inj2
        os.environ.setdefault("GUARD_INVOCATION_DIR", os.path.join(
            _tf_inj2.gettempdir(), "guard_invocations_selftest"))
    try:
        _rc = _main_entry()
    except SystemExit as _e:
        _rc = _e.code if isinstance(_e.code, int) else 0
    except Exception as _e_crash:
        _rc = 0
        if _SELFTEST_RUN:
            print("\u26d4 audit_search_kb 自测异常退出（非判红·是真崩）：%r" % (_e_crash,))
            _rc = 1
    finally:
        _guard_log_exit(_rc)
    sys.exit(_rc)
