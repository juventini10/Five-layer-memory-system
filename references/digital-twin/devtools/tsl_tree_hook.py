#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/分身/tsl_tree_hook.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
# -*- coding: utf-8 -*-
"""
tsl_tree_hook.py — TSL 树强制产出件（WB 端 Stop 链·v1.4）
第一性原理：TSL 树的产出从「AI 手动跑」变为「Stop 钩子机械产出」——AI 只剩 relay 义务。
机制（v1.4·2026-10-09 Qoder CN 任务卡六改点根治·时相错根治）：
  读 stamps.log 尾行 window=（上次 since 锚）→ tsl_verify --since <锚> --full
  → 树写 ~/.workbuddy/tsl_last_tree.md（OUT）。
  ★ v1.4 时相根治（病根=原 v1.0 写文件等下回合 UPS 注入→当回合 AI 永远只有上轮树=「延迟/下次补」根因·非 AI 偷懒）：
    产树后**先查当回合回复是否已含带 stamp 树块**（复用 level_declare_guard v1.1 的
    last_assistant_message 读法 + stamps.log 尾行比对）→ 已贴→exit 0 静默；
    未贴→**exit 2 + stderr 注入「补贴指令 + 树全文」踢回**，AI 同回合末段 relay 后方可停。
    ⛔ 树全篇只出现在被踢回的那一回合末段（§3.9d 呈现点唯一性）；下回合 UPS 仅注缺账提醒（见 tsl_echo_hook）。
  ★ 防死循环：同 (sid,近期) 已 fire 过一次仍无树→降级 exit 0 放行（最坏=回现状·⛔卡死对话）。
  ★ 档位感知：仅 D3 回合产树+查贴（非 D3 不产树=物理不可越界）。
  ★ change6 联动证据：hook 真跑即写 tsl_tree_hook_ran.json（closeout 认「hook 当回合真跑」·⛔假红）。
stdout：JSON 单行（宿主兼容·不阻断）；exit 2 = 阻止停止+stderr 注入对话。
LRN-20260929-01 根治件。
v1.6（2026-10-30·Qoder CN·端根取数面归一）：INJECT_STATE/FIRE_STATE/HOOK_RAN 的默认根由写死
  ~/.workbuddy 改吃 declare_guard 同款三段式（DOENGLINGZ_CONFIG_DIR > WORKBUDDY_CONFIG_DIR > WB 根），
  TSL_* env 仍优先＝夹具隔离缝零损失。病根实证：本端 tsl_closeout_guard 只带 DOENGLINGZ_CONFIG_DIR
  不带 TSL_*，import 本件后读 WB 根台账 → 本会话 D3 查成 "" → 假红「tier=无档位」；
  正确性原挂在"每条钩子命令都记得写三个 env"＝靠人记得（违愿景①），本次收进脚本。
v1.3（2026-10-06·WB 童灵·L5 MISS 根治配套）：--session 透传给 tsl_verify v0.11.5
      （L5 对账口径=守卫台账当轮行·会话锚由本件传入·缺省降级零回归）。
v1.4（2026-10-09·Qoder CN WB端TSL树时相根治任务卡·六改点全落地）：见上机制段。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys as _sys, os as _os; _SCROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _SCROOT in _sys.path or _sys.path.insert(1, _SCROOT)  # sc-rootfix-20261014 域搬补路
import os, re, sys, json, subprocess
_MC_PLACEHOLDER = "[记忆共享中心]"
_MC_AUTHOR = _MC_PLACEHOLDER
if not (os.path.isabs(_MC_AUTHOR) and os.path.isdir(os.path.join(_MC_AUTHOR, "脚本中心"))):
    _MC_AUTHOR = os.path.join(os.path.expanduser("~"), "个人" + "AI档案")
# 2026-11-30 Qoder Desktop：根目录以软链接指向本件时，abspath(__file__) 仍是软链路径，
# 同目录的 tsl_round 不在 sys.path → ImportError。真源目录按 realpath 解析后再补路。
_HERE = os.path.dirname(os.path.realpath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import tsl_round as _tr
from datetime import datetime, timedelta

__version__ = "v1.8"  # v1.8（2026-11-29·全端单生产者）：所有端 Stop 只验 round artifact，不再产树；生产统一交给 tsl_emit。

# v1.2（2026-09-30 by ZCode·皮叔令「遗留3项按ZCode端特性做最优适配」）：跨端适配三改——
#   ① OUT env 化（TSL_TREE_OUT·ZCode 独立树槽 ~/.zcode/tsl_last_tree.md·根除 WB/ZCode 共槽互相覆盖；
#      对齐 session_tail_inject 的 env 前缀端适配先例·默认路径不变=WB 零回归）
#   ② 门控升级 session_d_tier：优先按 stdin payload 的 session_id 过滤台账本会话最新行
#      （台账行自带 session_id/src 字段）——根除「全局最新行」跨端/跨会话串台；
#      无 session_id 的宿主退回全局最新行（向后兼容）
#   ③ VERIFY try 链：同目录自推导 → 作者侧 → 包部署面（用户侧 devtools 与本件同落点）
HOME = os.path.expanduser("~")
# v1.9（2026-12-05·Qoder Desktop·皮叔令「符合愿景去根治」·§二·六十三 认账台账不得落缓存）：
#   stamps.log 承担认账职责——tsl_emit 的窗口连续化读它算 since（_last_run_ts），
#   清缓存即丢窗口锚 ⇒ 窗口计算错 ⇒ L5/L7 判据整体失真。改落被操作对象同目录（本端配置根），
#   env TSL_STAMPS 覆盖仍优先（判据2）。⛔不用 _END_ROOT（定义在下方·顺序依赖会 NameError）。
STAMPS = os.environ.get("TSL_STAMPS") or os.path.join(
    os.environ.get("DOENGLINGZ_CONFIG_DIR") or os.path.join(HOME, ".qoder"), "tsl_stamps.log")
    # 2026-11-03 补测试缝（对齐 TSL_VERIFY_CACHE 先例·守卫规范 §3.9 自测须可整根重定向）：TSL_VERIFY_CACHE 先例·守卫规范 §3.9「自测须可整根重定向缓存根」）：原硬编码致 --self-te
OUT = os.environ.get("TSL_TREE_OUT") or os.path.join(HOME, ".workbuddy", "tsl_last_tree.md")
VERIFY_CANDIDATES = (
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "tsl_verify.py"),
    os.path.join(_MC_AUTHOR, "开发工具", "tsl_verify.py"),
)
VERIFY = next((c for c in VERIFY_CANDIDATES if os.path.exists(c)), VERIFY_CANDIDATES[1])

# ── 端根取数面归一（v1.6·2026-10-30·Qoder CN 假红根治）────────────────────────
# 病根（A/B 实跑，⛔非推测）：本件三处状态路径把默认根**写死在 ~/.workbuddy**，端根只能靠
#   `TSL_*` 逐个显式声明。同端 `tsl_closeout_guard.py` 走 `from tsl_tree_hook import session_d_tier`
#   时**没有**任何 TSL_* env（settings 只给 DOENGLINGZ_CONFIG_DIR），于是它读 WB 根的台账找本端
#   session → 命中 0 行 → 返回 "" → 打印「🔴 TSL 收尾违规：本会话非 D3（tier=无档位）」。
#   本端真台账里该 session 是 D3，红是假的（PAT-081「读写不同根」同族·PAT-058「仪器假绿」反向）。
# 更深一层：⛔把正确性挂在"每条钩子命令都记得写三个 env"上=靠人记得（违愿景①）。
#   修法＝默认根吃 declare_guard 同一套三段式（DOENGLINGZ > WORKBUDDY > ~/.workbuddy），
#   `TSL_*` 仍优先＝测试隔离缝保留（守卫规范 §3.9 夹具能力零损失）。
_END_ROOT = (os.environ.get("DOENGLINGZ_CONFIG_DIR")
             or os.environ.get("WORKBUDDY_CONFIG_DIR")
             or os.path.join(HOME, ".workbuddy"))

INJECT_STATE = os.environ.get("TSL_INJECT_STATE") or os.path.join(_END_ROOT, "doenglingz_inject_state.json")  # env=测试隔离缝（对齐 TSL_VERIFY_CACHE 先例·守卫规范 §3.9 夹具可指向空目录）

# v1.4（2026-10-09）：fire 状态文件——记录「本轮是否已 kick 过 / 是否降级缺树」
#   env 可重定向（夹具隔离·⛔污染真状态）
FIRE_STATE = os.environ.get("TSL_FIRE_STATE") or os.path.join(_END_ROOT, "tsl_tree_fire_state.json")
# v1.4（2026-10-09·change6 联动）：hook 当回合真跑证据（closeout 认「hook 代跑」·⛔假红）
HOOK_RAN = os.environ.get("TSL_HOOK_RAN") or os.path.join(_END_ROOT, "tsl_tree_hook_ran.json")


def hook_ran_path(sid: str) -> str:
    """2026-11-30 Qoder Desktop 并发根治：hook 运行证据按 session 分文件，
    防止 A 窗口的 Stop 拿 B 窗口的新鲜证据冒充本回合已跑（假绿）。"""
    explicit = os.environ.get("TSL_HOOK_RAN")
    if explicit:
        return explicit
    if sid:
        return os.path.join(_END_ROOT, "tsl_tree_hook_ran.%s.json" % _tr._safe_sid(sid))
    return HOOK_RAN

# v1.4（2026-10-09）：last_assistant_message 读法——与 level_declare_guard v1.1 同源（⛔另起炉灶=双尺子）
# 教训：同域已有能跑的件，新建件必须先对齐它的接口（见 level_declare_guard v1.1 注释）。
KEYS = ("last_assistant_message", "responseText", "text", "prompt", "content",
        "response", "message", "last_message", "responsePreview",
        "output", "assistant_message")


def _read_payload():
    """读 Stop stdin 全量一次（⛔不得多次 read·否则后续读为空）。"""
    try:
        if hasattr(sys.stdin, "reconfigure"): sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        return json.loads(sys.stdin.read() or "{}")
    except Exception:
        return {}


def _stdin_session_id(payload):
    return payload.get("session_id", "") if isinstance(payload, dict) else ""


def _get_assistant_text(payload):
    """复用 level_declare_guard v1.1 的 last_assistant_message 读法；transcript 回退仅 best-effort。"""
    if not isinstance(payload, dict):
        return ""
    for k in KEYS:
        v = payload.get(k)
        if isinstance(v, str) and v.strip():
            return v
    # 回退：transcript（同 level_declare_guard v1.9 位置性假红根治的读本回合 assistant 正文）
    tp = payload.get("transcript_path")
    if tp and os.path.isfile(tp):
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import transcript_reader as _tr
            return "\n".join(_tr.assistant_texts(tp))
        except Exception:
            return ""
    return ""


_TREE_MARKERS = ("TSL-stamp", "🧾 TSL 机械核验", "├─ L0", "├─ L7-", "TSL会话评级")  # 2026-11-03 提为常量：pasted 与 why 两函数共用·防各写一份分叉


def _stamp_verifiable(stamps):
    """stamp 是否有机械凭证（脚本产出证据）：stamps.log 命中 或 trees/<stamp>.txt 落盘。
    判据语义与 v1.4②/v1.5③ 逐字等价（仅抽公共函数，⛔不放宽不收紧）。"""
    if not stamps:
        return False
    if os.path.isfile(STAMPS):
        try:
            blob = open(STAMPS, encoding="utf-8", errors="replace").read()
            if any(s in blob for s in stamps):
                return True
        except Exception:
            pass
    trees_dir = os.path.join(os.path.dirname(STAMPS), "trees")
    return any(os.path.isfile(os.path.join(trees_dir, s + ".txt")) for s in stamps)


def _relay_why(text, stamp):
    """2026-11-03 观测插桩（真因定位用·⛔不参与判定）：判缺时给出失败分支名。
    病根：本件历史上只把「树全文」吐给 AI，从不吐「为什么判缺」⇒ AI 只能反推机制
    （2026-11-03 实测连提 5 假设全被自测否证·见 内部记录）。把推理对象变成读数字段。"""
    if not text:
        return "empty-text(payload 无消息键且 transcript 回退为空)"
    if not any(mk in text for mk in _TREE_MARKERS):
        return "no-tree-marker"
    stamps = re.findall(r"TSL-stamp\s+([0-9a-f]{8})", text)
    if not stamps:
        return "no-stamp-token"
    if stamp and stamp in stamps:
        return ""
    return "" if _stamp_verifiable(stamps) else "stamp-unverifiable:" + ",".join(stamps[:3])


def _assistant_pasted_tree(text, stamp):
    """v1.4 change①：本回合回复是否已含合法 TSL 树（已 relay）。
    判据：含 TSL 形态标记 + 至少一个真实 stamp（在 stamps.log 中·非手绘）。
    优先比对本回合产出的 stamp；回退到「任一 stamp 真实存在于 stamps.log」（=脚本产出）。"""
    if not text:
        return False
    if not any(_mk in text for _mk in _TREE_MARKERS):
        return False
    stamps = re.findall(r"TSL-stamp\s+([0-9a-f]{8})", text)
    if stamp and stamp in stamps:
        return True
    if _stamp_verifiable(stamps):
        return True
    # v1.5 判据③（2026-10-14 你「彻底解决双树」）：AI 自跑树的 stamp 接受 trees/ 落盘文件为机械证据
    # 根因：tsl_verify 被管道消费致 SIGKILL 时 stamps.log 可缺写，但 trees/{stamp}.txt 先写后打印仍可存在；
    #       原判据只认本回合钩子 stamp+stamps.log，同窗自跑树 stamp 必与钩子后跑树不同→死性双树。
    # 防伪造：手填假 stamp 无对应 trees 文件（文件由 tsl_verify 产出·非 AI 可写路径约定）→ 仍拒。
    trees_dir = os.path.join(os.path.dirname(STAMPS), "trees")
    for s in stamps:
        if os.path.isfile(os.path.join(trees_dir, s + ".txt")):
            return True
    return False


def _fire_state_get():
    try:
        with open(FIRE_STATE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _fire_state_set(sid, since, stamp, status, diag=None):
    try:
        os.makedirs(os.path.dirname(FIRE_STATE), exist_ok=True)
        _rec = {"sid": sid, "since": since, "stamp": stamp,
                "status": status,
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        if diag:
            _rec["diag"] = diag   # 2026-11-03 观测面：判缺现场读数（它当时看到了什么）
        with open(FIRE_STATE, "w", encoding="utf-8") as f:
            json.dump(_rec, f)
    except Exception:
        pass


def _fire_state_clear():
    try:
        os.remove(FIRE_STATE)
    except Exception:
        pass


def _fire_recent(fs, window=600):
    """FIRE_STATE 是否近期（同 round 判据·⛔用时间窗而非 since·防 since 漂移致失配）。"""
    if not isinstance(fs, dict) or fs.get("sid") is None:
        return False
    try:
        _ts = datetime.strptime(fs.get("ts", ""), "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - _ts).total_seconds() <= window
    except Exception:
        return False


def _mark_hook_ran(sid, stamp):
    """v1.4 change⑥：hook 真跑即留证据（closeout 认「hook 当回合代跑」·⛔假红）。
    2026-11-30 起按 session 分文件，避免双窗口共槽。"""
    try:
        path = hook_ran_path(sid)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                       "stamp": stamp, "sid": sid}, f)
    except Exception:
        pass


# 取档口径真源=分身/doenglingz_tier_read.py（2026-10-28 方案B）。本处=TSL专用变体：空sid→非D3·60min新鲜窗；与 tier_gate 的「空sid→全局兜底」版语义不同，⛔不可硬并（硬并会改门控语义/碰TSL关键路径）。改取档先改共享件并回归。
def session_d_tier(sid):
    """v1.2：本会话最新档位（按 session_id 过滤台账）——sid 为空退全局最新行（WB 兼容）。
    TSL 树义务仅 D3（08 §七·与 tsl_echo_hook 门控同源）。

    2026-09-30 你质证根治：本件原为 Stop 链**无条件产树**——文件一直躺在
    ~/.workbuddy/tsl_last_tree.md，即使注入侧门控正确（非 D3 不注入），
    AI 仍可能**自行 cat 并 relay**（你看到的「没启动 D3 怎么还有 TSL」＝AI 越界产树）。
    修法＝把「AI 不该 relay」从**判据**（事后报警·靠自觉）升级为**物理不可达**（文件不存在）。
    """
    try:
        with open(INJECT_STATE, encoding="utf-8") as f:
            lines = [l for l in f if l.strip()]
        # v1.5-b（2026-10-27 实测补刀）：无 sid 必须在进循环前短路。
        #   循环首句 `if sid and d.get('session_id') != sid: continue` 在 sid 为空时恒假
        #   => 第一行档位直接返回，后面那个 return '' 永远走不到（自测实证：sid='' 仍得 D3）。
        if not sid:
            return ""
        for line in reversed(lines):
            d = json.loads(line)
            # 🔴 2026-10-08 空值漏洞根治（Hermes 端实证·与 tsl_echo_hook 同源同修）：
            #   病灶：原式 `if sid and d.get("session_id") and d.get("session_id") != sid: continue`
            #     —— 第三个条件 `d.get("session_id")` 在**空 session_id** 时为假 ⇒ 整条 if 不成立
            #     ⇒ 空 sid 行**绕过本会话过滤** ⇒ 下一句 `if d.get("d_tier")` 直接把它的档位返回。
            #   实测：本机台账 161 行「空 sid + d_tier=D3」（探针噪声行）⇒ 非 D3 回合被回判 D3
            #     ⇒ 树在 D1/D2 回合照样产出（tsl_hook.log 13:56 / 14:31 两次 `written` 铁证）。
            #   修法（判据**收窄**·⛔非放宽）：有 sid 时只认 session_id **精确等于** sid 的行，
            #     空 sid / 他会话行一律 continue。无 sid（旧宿主兼容）行为逐字不变。
            if sid and d.get("session_id") != sid:
                continue  # v1.3：只认本会话的注入行（空 sid 行不再放行·根除档位误判）
            if d.get("d_tier"):
                # ── v1.5-c（2026-10-27 根治·皮叔令「彻底根治」）──────────────────
                # 病灶二：档位取「该会话历史最新」且**无时间窗** ⇒ 会话曾 D3 过，
                #   之后所有回合都被判 D3（今日实证：本窗 13:44 升过 D3，15:0x 按 D1
                #   回复的回合仍被判 D3 并产树）。会话内档位本就逐回合变化，
                #   「历史最新」不等于「本回合」。
                # 修法：给档位证据加**新鲜期**——超期视为「本回合无档位证据」，不产树。
                #   阈值 60min 依据：单回合 UPS→Stop 通常 <30min，取一倍余量；
                #   属判据参数，⛔不是拍数——改它须同步本注释与自测。
                try:
                    _t = datetime.strptime(str(d.get("ts"))[:19], "%Y-%m-%dT%H:%M:%S")
                    if (datetime.now() - _t).total_seconds() > 60 * 60:
                        return ""   # 档位证据过期 → 本回合无证据（保守：不产树）
                except Exception:
                    pass            # ts 不可解析 → 保持旧行为（不因解析失败改判）
                return d.get("d_tier")
        if sid:  # 本会话无注入行 → 本会话非 D3（⛔不退全局——那正是串台源）
            return ""
        # ── v1.5（2026-10-27 根治·皮叔令「符合愿景根治」）─────────────────────
        # 病灶：原文此处「无 sid → 遍历全部行取最新档位」＝向后兼容条款，
        #   在多窗并行下就是串台源。今日实测：本窗 session=task-e3e4c64f 的注入行
        #   全是 D1（23 笔），却在 Stop 时被判 D3 并产树、exit 2 逼 AI relay；
        #   而该树文件头写着 session=task-0d93ec7d（第三个窗口）。
        # 判据改保守（对齐三纪律3·保守判定）：拿不到 sid ⇒ 无法确认档位 ⇒ 返回空，
        #   不产树。代价=少一棵对账树（留痕可补），收益=不再逼 AI 贴别会话的树（误导不可补）。
        #   ⛔ 不再「退全局最新行」——那条兼容正是串台源。
        return ""
    except Exception:
        pass
    return ""


def last_window():
    """stamps.log 尾行 window=<since>（上次跑的 since=本回合要 relay 的窗口）

    2026-10-02 未来窗口防御（Hermes 端实证）：stamps.log 尾 3 行 window=2026-10-02 10:00，
    而写入时刻是 09:27/09:39 —— **锚点晚于当前时间 20 分钟**。该值被原样当 since 传给
    `tsl_verify --since` ⇒ 所有当日产出（系统日志 92KB/24 条 [童灵思考] 等）都判在
    "窗口外" ⇒ L7 五项全红「本回合未写（他方 N 条不顶账）」＝**假红比不判更坏**。
    病灶：window 值无来源校验，谁写错就永久传染（last_window 读尾行·尾行是错值）。
    修法：读到 window 后与 now 比对，**晚于当前时间即视为污染值**→回退到「尾行时间戳 -1 分钟」
    （时间戳是脚本自己写的 datetime.now()·可信），全表无合法 window 时才落 -1 小时兜底。
    ⛔ 早于窗口是合法的（跨零点回看），⛔ 只挡未来值。
    """
    try:
        with open(STAMPS, encoding="utf-8") as f:
            lines = [l for l in f if l.strip()]
        now = datetime.now()
        for line in reversed(lines):
            m = re.search(r"window=([\d\- :]+)", line)
            if m:
                raw = m.group(1).strip()
                try:
                    if datetime.strptime(raw, "%Y-%m-%d %H:%M") > now:
                        # 未来窗口＝污染 → 改用本行首字段时间戳（脚本自写·可信）-1分钟
                        t = re.findall(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
                        if t:
                            return (datetime.strptime(t[0], "%Y-%m-%d %H:%M:%S")
                                    - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
                except ValueError:
                    pass
                return raw
        # 老格式无 window=：取尾行首字段时刻-1分钟兜底
        if lines:
            t = re.findall(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", lines[-1])
            if t:
                dt = datetime.strptime(t[0], "%Y-%m-%d %H:%M:%S") - timedelta(minutes=1)
                return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        pass
    return (datetime.now() - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")


def _self_test():
    """2026-11-03 新增（守卫规范 §3.9·5/§3.0·5）：改守卫必带自测·含 E2E 真跑 main() 子进程。
    病根自指：本件此前无 --self-test，判缺逻辑退化只能靠你追问发现（§3.9 点名 tsl_closeout_guard
    「self-test 10/10 而每次 Stop 都崩」同族）。夹具全 env 隔离临时目录，退出即删（幂等自清理）。"""
    import tempfile, shutil, subprocess, sys as _s
    tmp = tempfile.mkdtemp(prefix="tslhook_selftest_")
    ok = fail = skip = 0
    def ck(name, cond, note=""):
        nonlocal ok, fail
        if cond:
            ok += 1; print("  \u2705 %s %s" % (name, note))
        else:
            fail += 1; print("  \U0001f534 %s %s" % (name, note))
    try:
        # —— 内部函数 4 例：判缺原因四分支 ——
        ck("U1 空文本→empty-text", _relay_why("", "deadbeef").startswith("empty-text"))
        ck("U2 无标记→no-tree-marker", _relay_why("今天没贴树", "deadbeef") == "no-tree-marker")
        ck("U3 有标记无章→no-stamp-token",
           _relay_why("\U0001f9fe TSL 机械核验 但没有章", "deadbeef") == "no-stamp-token")
        ghost = "00000000"
        if _stamp_verifiable([ghost]):
            skip += 1; print("  \u23ed U4 幽灵章例跳过（碰撞真存档·不静默）")
        else:
            ck("U4 幽灵章→stamp-unverifiable",
               _relay_why("├─ L0 x\nTSL-stamp " + ghost, "deadbeef").startswith("stamp-unverifiable"))
        # —— U5 同源锁：pasted 与 why 不得分叉（判据改一侧必被此例逮）——
        samples = [("", "deadbeef"), ("没树", "deadbeef"), ("├─ L0 无章", "deadbeef"),
                   ("├─ L0\nTSL-stamp " + ghost, "deadbeef"),
                   ("├─ L0\nTSL-stamp deadbeef", "deadbeef")]
        div = [(a, b) for a, b in samples if _assistant_pasted_tree(a, b) != (_relay_why(a, b) == "")]
        ck("U5 同源锁 pasted\u2261(why空)", not div, "分叉=%s" % div[:2])
        # —— E2E：真跑 main() 子进程（§3.9 硬条款·只调内部函数=守卫死了也全绿）——
        env = dict(os.environ)
        env.update({"TSL_TREE_OUT": os.path.join(tmp, "tree.md"),
                    "TSL_FIRE_STATE": os.path.join(tmp, "fire.json"),
                    "TSL_INJECT_STATE": os.path.join(tmp, "inject.json"),
                    "TSL_HOOK_RAN": os.path.join(tmp, "ran.json"),
                    "TSL_VERIFY_CACHE": os.path.join(tmp, "cache"),
                    "TSL_STAMPS": os.path.join(tmp, "cache", "stamps.log")})
        os.makedirs(env["TSL_VERIFY_CACHE"], exist_ok=True)
        with open(env["TSL_INJECT_STATE"], "w", encoding="utf-8") as f:
            f.write(json.dumps({"session_id": "probe-sid", "d_tier": "D3"}) + "\n")
        me = os.path.abspath(__file__)

        def _mk_transcript(body, tag):
            fp = os.path.join(tmp, tag + ".jsonl")
            with open(fp, "w", encoding="utf-8") as f:
                # 载荷形态按本端真结构构造（message.content[].text·2026-11-03 实测 task-f62.jsonl）
                #   ——夹具格式错≠被测件坏：首版用 message=字符串 致 assistant_texts 读空，
                #   E1/E2 双双走「回退为空」分支，测不到 relay 正路（本条即那次自曝的留痕）。
                f.write(json.dumps({"role": "assistant",
                                     "message": {"content": [{"type": "text", "text": body}]}},
                                    ensure_ascii=False) + "\n")
            return fp

        # E1 无 round artifact → rc0 + alarm true（只验不产）
        tp = _mk_transcript("这回合我没贴任何树", "notree")
        r = subprocess.run([_s.executable, me], input=json.dumps({"session_id": "probe-sid", "transcript_path": tp}),
                           capture_output=True, text=True, timeout=180, env=env, cwd=tmp)
        ck("E1 无 round→alarm true", r.returncode == 0 and '"alarm": true' in (r.stdout or ""),
           "rc=%d out=%s" % (r.returncode, (r.stdout or "")[:120]))
        # E2 旧 Stop 产树模式已退役：此例改为显形跳过，不冒充覆盖
        skip += 1; print("  \u23ed E2 旧 Stop 产树模式已退役（由 E4 单生产者覆盖）")
        # E3 why 非恒空（有牙哨兵）
        ck("E3 why 非恒空（有牙哨兵）", _relay_why("随便一段没有树的文本", "deadbeef") != "")
        # E4 Qoder CN：Stop 只验不产，错端/错 bundle 不生成新 stamp。
        qroot = os.path.join(tmp, ".qoder-cn")
        os.makedirs(qroot)
        now_s = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(os.path.join(qroot, "ups_aggregator_ledger.jsonl"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"ts": now_s, "session_id": "qcn-sid", "bundle_id": "qcn-b1"}) + "\n")
        with open(os.path.join(qroot, "doenglingz_inject_state.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"),
                                "session_id": "qcn-sid", "d_tier": "D3"}) + "\n")
        qbody = "🧾 TSL 机械核验 v0.11.16\n├─ L0 接入态 ✅做到\n🔏 TSL-stamp deadbeef\n"
        qart = {"round_id": "qcn-b1", "session_id": "qcn-sid", "bundle_id": "qcn-b1",
                "since": "2026-11-29 13:00", "stamp": "deadbeef",
                "stdout_sha256": _tr.sha256_text(qbody), "tree_sha256": "cafebabe",
                "full_stdout": qbody, "created_at": now_s}
        qrp = os.path.join(qroot, "tsl_round.json")
        _tr.atomic_write_json(qrp, qart)
        qtp = _mk_transcript(_tr.fenced_block(qbody), "qcn-pasted")
        qenv = dict(env)
        qenv.update({"DOENGLINGZ_CONFIG_DIR": qroot, "WORKBUDDY_CONFIG_DIR": qroot,
                     "TSL_CONFIG_ROOT": qroot, "TSL_ROUND_PATH": qrp,
                     "TSL_INJECT_STATE": os.path.join(qroot, "doenglingz_inject_state.json"),
                     "TSL_HOOK_RAN": os.path.join(qroot, "tsl_tree_hook_ran.json"),
                     "TSL_FIRE_STATE": os.path.join(qroot, "tsl_tree_fire_state.json")})
        qr = subprocess.run([_s.executable, me], input=json.dumps({"session_id": "qcn-sid", "transcript_path": qtp}),
                            capture_output=True, text=True, timeout=60, env=qenv, cwd=tmp)
        ck("E4 Qoder CN 只验不产", qr.returncode == 0 and '"verify-only"' in (qr.stdout or "")
           and json.load(open(qrp, encoding="utf-8"))["stamp"] == "deadbeef")
        badtp = _mk_transcript("没有 TSL block", "qcn-missing")
        qr2 = subprocess.run([_s.executable, me], input=json.dumps({"session_id": "qcn-sid", "transcript_path": badtp}),
                             capture_output=True, text=True, timeout=60, env=qenv, cwd=tmp)
        ck("E5 Qoder CN 缺树只告警不产新树", qr2.returncode == 0 and '"alarm": true' in (qr2.stdout or "")
           and json.load(open(qrp, encoding="utf-8"))["stamp"] == "deadbeef")
        # —— E6 链上形态 E2E（2026-12-06 批 A·§3.0·5）：只喂 manifest #16 的三个 env，
        #    ⛔不用 TSL_* 内部隔离缝 ⇒ 路径全走活体推导（_END_ROOT / config_root / hook_ran_path），
        #    并断言**副作用认账件** tsl_tree_hook_ran.<sid>.json 落盘（E1/E4/E5 只断 stdout）。
        croot = os.path.join(tmp, "chain_root")
        os.makedirs(croot, exist_ok=True)
        csid = "chain-e2e-sid"
        cstamp = "cafe1234"
        with open(os.path.join(croot, "doenglingz_inject_state.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"),
                                "session_id": csid, "d_tier": "D3"}) + "\n")
        _tr.atomic_write_json(os.path.join(croot, "tsl_round.%s.json" % _tr._safe_sid(csid)),
                              {"round_id": "chain-b1", "session_id": csid, "bundle_id": "chain-b1",
                               "since": "2026-12-06 00:00", "stamp": cstamp,
                               "full_stdout": "🧾 TSL 机械核验 chain\n├─ L0 链上形态\n",
                               "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        cenv = dict(os.environ, DOENGLINGZ_CONFIG_DIR=croot, WORKBUDDY_CONFIG_DIR=croot,
                    TSL_CONFIG_ROOT=croot)   # 独立构造：⛔复用 env/qenv（会带进 TSL_* 隔离缝＝测不到推导腿）
        cran = os.path.join(croot, "tsl_tree_hook_ran.%s.json" % _tr._safe_sid(csid))
        ctp = _mk_transcript("🧾 TSL 机械核验 chain\n├─ L0 链上形态\n🔏 TSL-stamp " + cstamp, "chain-body")
        cr = subprocess.run([_s.executable, me],
                            input=json.dumps({"session_id": csid, "transcript_path": ctp,
                                              "last_assistant_message": "链上形态回合"}, ensure_ascii=False),
                            capture_output=True, text=True, timeout=120, env=cenv, cwd=tmp)
        ran = {}
        if os.path.isfile(cran):
            try:
                ran = json.load(open(cran, encoding="utf-8"))
            except Exception:
                ran = {}
        ck("E6 链上三env形态·载荷被读+sid解析+ran落账",
           cr.returncode == 0 and ran.get("sid") == csid and ran.get("stamp") == cstamp,
           "rc=%d ran_sid=%s ran_stamp=%s out=%s" % (
               cr.returncode, ran.get("sid"), ran.get("stamp"), (cr.stdout or "")[:90]))
        # —— M1 入口突变验牙（§3.9 出厂红线）：把 _read_payload 的 stdin 读取腿改坏，
        #    现取活体源码写临时突变副本，用 E6 同一把尺子跑，断言必红（锚点未命中亦判红）。
        _src = open(me, encoding="utf-8").read()
        _anchor = "return json.loads(sys.stdin.read" + "() or \"{}\")"
        if _src.count(_anchor) != 1:
            ck("M1 入口突变验牙(stdin读取腿改坏→E6必红)", False,
               "锚点未命中(count=%d)" % _src.count(_anchor))
            print("MUT:FAIL")
        else:
            _mmp = os.path.join(tmp, "mutant_entry.py")
            with open(_mmp, "w", encoding="utf-8") as f:
                f.write(_src.replace(_anchor, "return " + "{}"))
            mroot = os.path.join(tmp, "chain_root_mut")
            os.makedirs(mroot, exist_ok=True)
            with open(os.path.join(mroot, "doenglingz_inject_state.json"), "w", encoding="utf-8") as f:
                f.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"),
                                    "session_id": csid, "d_tier": "D3"}) + "\n")
            mran = os.path.join(mroot, "tsl_tree_hook_ran.%s.json" % _tr._safe_sid(csid))
            # 突变副本住临时目录 ⇒ 本件 _HERE 自补路够不到同目录的 tsl_round，
            #   实测突变体 ModuleNotFoundError rc=1（红错原因＝假牙）。补 PYTHONPATH 让
            #   突变体与正例的唯一差异只剩被改坏那行。
            _mpp = os.path.dirname(os.path.realpath(me))
            mr = subprocess.run([_s.executable, _mmp],
                                input=json.dumps({"session_id": csid, "transcript_path": ctp}, ensure_ascii=False),
                                capture_output=True, text=True, timeout=120,
                                env=dict(os.environ, DOENGLINGZ_CONFIG_DIR=mroot,
                                         WORKBUDDY_CONFIG_DIR=mroot, TSL_CONFIG_ROOT=mroot,
                                         PYTHONPATH=_mpp + (os.pathsep + os.environ["PYTHONPATH"]
                                                             if os.environ.get("PYTHONPATH") else "")),
                                cwd=tmp)
            _mred = (not (mr.returncode == 0 and os.path.isfile(mran))
                     and "ModuleNotFoundError" not in (mr.stderr or ""))
            ck("M1 入口突变验牙(stdin读取腿改坏→E6必红)", _mred,
               "突变体 rc=%d ran落账=%s err=%s out=%s" % (
                   mr.returncode, os.path.isfile(mran),
                   (mr.stderr or "")[-60:].replace("\n", " "), (mr.stdout or "")[:60]))
            print("MUT:OK" if _mred else "MUT:FAIL")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[tsl_tree_hook self-test] %d/%d 通过（跳过 %d）" % (ok, ok + fail, skip))
    return 0 if fail == 0 else 1


def main():
    if "--self-test" in sys.argv:      # 2026-11-03 补：先于 stdin 读（否则自测会阻塞等载荷）
        sys.exit(_self_test())
    payload = _read_payload()
    sid = _stdin_session_id(payload)
    tier = session_d_tier(sid)
    if tier != "D3":
        # 档位门控：非 D3 **不产树**（08 §七·D1/D2 ⛔无树）。
        _fire_state_clear()   # v1.4：清残留（防跨回合误触发·非 D3 无树义务）
        print(json.dumps({"tsl_tree": "skip",
                          "reason": "non-D3 (%s): TSL tree only for D3" % (tier or "no-tier")}))
        return
    if not sid:
        print(json.dumps({"tsl_tree": "skip", "reason": "no session_id"}))
        return
    # v1.8 全端单生产者：Stop 只读 round artifact 做对账，⛔不再调用 tsl_verify。
    if _END_ROOT:
        art = _tr.load_round(_tr.round_path(session_id=sid))
        latest = _tr.latest_bundle(sid, _END_ROOT)
        bid = str((latest or art or {}).get("bundle_id", ""))
        text = _get_assistant_text(payload)
        tp = payload.get("transcript_path") if isinstance(payload, dict) else ""
        if tp:
            text = _tr.round_text_from_transcript(tp) or text
        ok, why = _tr.validate_reply(text, art, sid, bid)
        stamp = str((art or {}).get("stamp", ""))
        _mark_hook_ran(sid, stamp)
        if ok:
            print(json.dumps({"tsl_tree": "verify-only", "pasted": True,
                              "stamp": stamp, "bundle": bid, "alarm": False}))
        else:
            print(json.dumps({"tsl_tree": "missing", "pasted": False,
                              "stamp": stamp, "bundle": bid, "alarm": True,
                              "reason": why}))
        return
    if not os.path.exists(VERIFY):
        print(json.dumps({"tsl_tree": "skip", "reason": "tsl_verify.py not found"}))
        return
    since = last_window()
    # v1.3（2026-10-06·L5 MISS 根治配套）：--session 透传——tsl_verify v0.11.5 的 L5
    # 对账口径=守卫台账当轮行（本会话+ts>=since），会话锚由本件从 Stop 载荷取得后传入；
    # 缺省（无 sid）verify 自动降级痕账本旧口径，零回归。
    cmd = [sys.executable, VERIFY, "--since", since, "--full"]
    if sid:
        cmd += ["--session", sid]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    tree = (r.stdout or "").strip()
    if not tree:
        print(json.dumps({"tsl_tree": "skip", "reason": "empty verify output"}))
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    stamp = ""
    m = re.search(r"TSL-stamp (\w+)", tree)
    if m:
        stamp = m.group(1)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(f"<!-- tsl_tree since={since} stamp={stamp} session={sid or 'legacy'} written={datetime.now().strftime('%Y-%m-%d %H:%M:%S')} -->\n"
                f"【TSL 上回合核验树 · ⛔必须在回复中逐行 relay·本块由 Stop 钩子机械产出·AI 无省略权】\n\n"
                f"{tree}\n")
    _mark_hook_ran(sid, stamp)   # v1.4 change⑥：留 hook 当回合真跑证据（closeout 联动·⛔假红）

    # ── 六改点①：查贴（复用 level_declare_guard v1.1 的 last_assistant_message 读法）──
    text = _get_assistant_text(payload)
    if _assistant_pasted_tree(text, stamp):
        # 已贴→静默 exit 0（⛔ 不再等下回合 UPS 注入·时相错根治）
        _fire_state_clear()
        print(json.dumps({"tsl_tree": "written", "pasted": True,
                          "out": OUT, "since": since, "stamp": stamp}))
        return

    # ── 六改点③：防死循环（同 round 已 fire 过仍无树→降级 exit 0 放行·⛔卡死对话）──
    fs = _fire_state_get()
    if fs.get("status") == "missing" and _fire_recent(fs):
        # 本轮已判降级（仍无树）→ 不再 exit 2（防死循环）·直接放行
        print(json.dumps({"tsl_tree": "degrade",
                          "reason": "already degraded this round (tree still missing)",
                          "out": OUT, "since": since, "stamp": stamp}))
        return
    if fs.get("sid") == sid and fs.get("status") == "kicked" and _fire_recent(fs):
        # 同 round 第二次 Stop 仍无树→降级（留 status=missing 供下回合 echo 提醒）
        _fire_state_set(sid, since, stamp, "missing")
        print(json.dumps({"tsl_tree": "degrade",
                          "reason": "re-fire same round without tree -> fail-open (keep missing for echo reminder)",
                          "out": OUT, "since": since, "stamp": stamp}))
        return

    # ── 六改点②：未贴→exit 2 + stderr 注入「补贴指令 + 树全文」踢回 ──
    _why = _relay_why(text, stamp)
    _fire_state_set(sid, since, stamp, "kicked", diag={
        "why": _why, "text_len": len(text or ""), "payload_keys": sorted(payload.keys())[:14]})
    sys.stderr.write(
        "\n【TSL 树缺失·必须补贴·Stop 钩子拦截】本轮为 D3 上岗回合，TSL 核验树已由 Stop 钩子机械产出，"
        "但你的回复末段未逐行 relay。"
        "判缺原因=%s｜钩子看到的回复长度=%d｜载荷键=%s（本行为观测读数·便于区分「贴了但不可验」与「根本没贴」）\n"
        "请在本轮回复末段**原样粘贴**以下 TSL 核验树"
        "（⛔省略/改写/压缩＝违反义务⑨·relay保真律），然后方可停止：\n\n"
        % (_why or "unknown", len(text or ""), ",".join(sorted(payload.keys())[:8]))
        + tree + "\n")
    sys.exit(2)


if __name__ == "__main__":
    main()
