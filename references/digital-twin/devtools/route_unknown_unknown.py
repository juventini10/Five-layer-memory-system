#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
未知未知路由钩子（非 LLM 层 · 兜底自动路由）

挂为 WorkBuddy 原生 Stop 钩子（~/.workbuddy/settings.json）。
每次主代理结束响应时，WorkBuddy 通过 stdin 传入 JSON，含 transcript_path
（完整对话 JSONL）。本脚本解析最后一则 assistant 消息：

  - 若含 `【🕳️ 我的未知未知】` 段 → 提取盲区描述，按悬置区.md §1.6 schema
    自动 append 一条 T5 / AI盲区 / 来源对话 的残差条目（兜底路由）。
  - 其余一切情况 → 退出码 0 = 放行（绝不拦截、绝不误写）。

设计原则（失败默认放行，绝不破坏对话）：
  - 解析异常 / 无 transcript_path / 行损坏 → 直接 exit 0
  - 无 🕳️ 段 → exit 0（不写）
  - 去重：同一盲区文本已落盘（AI 当轮手动 Write 或本钩已写）→ 跳过，不重复
  - 任何未捕获异常 → exit 0

来源：悬置区.md §1.6 schema + SOUL.md v3.10 【🕳️】段（T5 路由）

注：本脚本随布洛陀安装包装载。默认路径含 `~/个人AI档案` 占位符，
    由安装步骤（step6-hook-install）在执行机替换为用户真实记忆中心路径。
    也可用环境变量 UU_TARGET / UU_STATE / UU_HEARTBEAT 重定向（便于隔离测试）。
"""
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=本件头部与 docstring 均无 v 号（文中 SOUL v3.10／schema v0.1 是他物版本），实测无自身声明；
#   本件此前无任何版本声明（实测头部/docstring 均无 v 号），⛔凭空编历史 ⇒ v0.0 为**登记起点**、不代表历史版本。
__version__ = "v0.0"  # 登记于 2026-12-06

# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys
import os
import re
import json
import hashlib
import time
from datetime import datetime

# 跨平台文件锁:Unix 原生有 fcntl;Windows 无此模块→用原子锁文件(无第三方依赖)。
# 根因:原顶层 `import fcntl` 在 Win 直接 ImportError 崩脚本。改为按平台选锁实现,
# 临界区互斥在两端都生效(不让 Win 端退化成无锁竞态)。
try:
    import fcntl
    _HAVE_FCNTL = True
except ImportError:
    _HAVE_FCNTL = False


def with_lock(lock_path, func):
    """跨平台互斥执行 func。失败默认放行(绝不阻塞对话)。
    - Unix: fcntl.flock 整文件排他锁(行为与原实现一致)。
    - Windows: 原子创建 O_EXCL 锁文件做互斥,带超时重试兜底。
    """
    if _HAVE_FCNTL:
        lf = open(lock_path, "w")
        try:
            fcntl.flock(lf, fcntl.LOCK_EX)
            return func()
        finally:
            try:
                fcntl.flock(lf, fcntl.LOCK_UN)
            except Exception:
                pass
            lf.close()
    else:
        deadline = time.time() + 10
        while True:
            try:
                fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
                break
            except FileExistsError:
                if time.time() > deadline:
                    return func()  # 超时放行,不阻塞对话
                time.sleep(0.1)
        try:
            return func()
        finally:
            try:
                os.close(fd)
            except Exception:
                pass
            try:
                os.remove(lock_path)
            except Exception:
                pass


DEFAULT_TARGET = os.path.expanduser("[记忆共享中心]/未知未知/悬置区.md")
TARGET = os.environ.get("UU_TARGET", DEFAULT_TARGET)  # 测试可重定向
DEFAULT_STATE = os.path.expanduser("[记忆共享中心]/未知未知/.route_state.json")
STATE_PATH = os.environ.get("UU_STATE", DEFAULT_STATE)  # 测试可重定向
DEFAULT_HEARTBEAT = os.path.expanduser("[记忆共享中心]/未知未知/.route_heartbeat.json")
HEARTBEAT_PATH = os.environ.get("UU_HEARTBEAT", DEFAULT_HEARTBEAT)  # 调度心跳·测试可重定向

MARKER_RE = re.compile(r'【🕳️\s*我的未知未知】\s*\n?([\s\S]*?)(?=\n【|\n\[|$)')
RESIDUE_RE = re.compile(r'###\s*残差#(\d+)')


def normalize(text: str) -> str:
    """归一化：去首尾空白 + 合并内部所有空白为单空格。
    用于去重比较，使「手动 Write 文本」与「钩子从 transcript 提取文本」
    即使换行/全半角空格有微差也能判为同一条，杜绝重复污染。"""
    return re.sub(r'\s+', ' ', text.strip())


def extract_text(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if isinstance(block.get("text"), str):
                    parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts)
    return str(content)


def parse_transcript(path):
    msgs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            role = obj.get("role")
            content = obj.get("content")
            if content is None and isinstance(obj.get("message"), dict):
                m = obj["message"]
                if role is None:
                    role = m.get("role")
                content = m.get("content")
            if role is None and obj.get("type") in ("user", "assistant"):
                role = obj["type"]
                content = obj.get("content")
            if role is None:
                continue
            text = extract_text(content)
            if text:
                msgs.append((role, text))
    return msgs


def _real_residue_nums(target_text: str):
    """只数「真实残差」的编号（#4 悬置撞锚根治·2026-10-20）。

    病形：出厂模板 `references/未知未知/悬置区.md` 带一条 `### 残差#000（示例…）`
    演示条目——整文件 max() 计数会把示例当真实条目（号位/统计被模板锚污染）。
    判据（只数 ###残差# 后行）：标题后紧随的字段块里 `- 状态:` 含「示例-非残差」
    或标题含「（示例」⇒ 非真实残差，跳过；其余按号位计。
    """
    nums = []
    for m in RESIDUE_RE.finditer(target_text):
        # 只判本条：标题行 + 到下一个残差标题为止的整块（2026-10-20 审查吸收：
        # 旧实现把「（示例」判到标题之前的正文、且用 400 字窗口会越界/漏检）
        head_line = target_text[m.start():target_text.find("\n", m.start()) if target_text.find("\n", m.start()) != -1 else len(target_text)]
        nxt = RESIDUE_RE.search(target_text, m.end())
        block = target_text[m.end(): nxt.start() if nxt else len(target_text)]
        if "示例-非残差" in block or "（示例" in head_line or "（示例" in block[:60]:
            continue
        nums.append(int(m.group(1)))
    return nums


def next_index(target_text: str) -> int:
    # 号位地板=1（与出厂模板「从 #001 开始追加」一致；示例 #000 被 _real_residue_nums 跳过）
    nums = _real_residue_nums(target_text)
    return (max(nums) + 1) if nums else 1


def already_routed(text: str, target_text: str) -> bool:
    n = normalize(text)
    # 1) 文本已落盘（覆盖 AI 当轮手动 Write 的情况，归一化比较抗微差）
    if n and n in normalize(target_text):
        return True
    # 2) 本钩状态表（覆盖同轮多次 Stop）
    h = hashlib.sha256(n.encode("utf-8")).hexdigest()[:16]
    try:
        if os.path.isfile(STATE_PATH):
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                state = json.load(f)
            if h in state:
                return True
    except Exception:
        pass
    return False


def mark_routed(text: str):
    # 加锁未验锁同型案收口（2026-10-26·五环节环P0负例N6实证）：原实现 hash(text.strip())
    # 与查重侧 hash(normalize(text)) 口径不一——污染毛坯被净化写盘后，重跑本钩
    # 「文本已落盘」比对失败（净化版≠原文）、hash 比对也失败（两种 hash），去重整链失效。
    # 修法=双方统一走 normalize 口径（读侧 already_routed 不动，写侧对齐）。
    h = hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()[:16]
    state = {}
    try:
        if os.path.isfile(STATE_PATH):
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                state = json.load(f)
    except Exception:
        state = {}
    state[h] = datetime.now().isoformat(timespec="seconds")
    try:
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# 写侧止漏·第二阶段（2026-10-26 五环节环 P0）：过滤「执行痕迹混入毛坯」新污染形态。
# 病形实证：残差#395（签名行+令牌）、#419/#424（整棵TSL树+待你块灌进毛坯区）——
# 均为 AI 手动 Write 当轮照抄所致，钩子路轮同走本函数即同闸（单一执法面）。
# 判据保守（宁漏不误伤）：强形态=行首锚定即删（树符/围栏/🔖/📐/签名——/【童灵·/待你）；
# 弱形态=须带运行时专有 token（TSL-stamp / TSL 机械核验），通用词「seal」不误删。
# 丢弃量进「写侧滤痕」注记——可观测不可吞（毛坯语义正文永不触碰）。
_TREE_LINE_RE = re.compile(r'^\s*(├|│|└)')
_STAMP_LINE_RE = re.compile(r'(TSL-stamp|TSL 机械核验)')
_SIG_LINE_RE = re.compile(r'^\s*——\s*你的')
_TOKEN_LINE_RE = re.compile(r'^\s*(🔖|📐)')
_PLACARD_LINE_RE = re.compile(r'^\s*【童灵·|^\s*📌\s*\*{0,2}待你')


def sanitize_blind(text):
    """返回 (纯净正文, 丢弃行数)。代码围栏整块丢弃；单行痕迹按锚删。
    保守判据（N1负例实证教训）：待你/档位行只删标记行本身，⛔不吞后续行——
    无围栏的待你块若跟正文，宁可漏删污染，不可误删毛坯（漏=可观测·误删=不可逆）。"""
    kept, dropped, in_fence = [], 0, False
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith('```'):
            in_fence = not in_fence
            dropped += 1
            continue
        if in_fence:
            dropped += 1
            continue
        if (_PLACARD_LINE_RE.match(s) or _TREE_LINE_RE.match(ln)
                or _STAMP_LINE_RE.search(s) or _SIG_LINE_RE.match(ln)
                or _TOKEN_LINE_RE.match(s)):
            dropped += 1
            continue
        kept.append(s)
    return "\n".join(kept), dropped


_SELFRESOLVED_RX = re.compile(r"(已修复|已解决|根因已定位|根因是|当轮已自解|已闭环|已定位)")
_SELFRESOLVED_VETO_RX = re.compile(r"(不确定|说不清|无法|未验证|不知道|没验证|仍未|还没|存疑)")
QUARANTINE_PATH = os.path.join(os.path.dirname(TARGET), "写侧自解拦截台账.md")


def quarantine_blind(text, kw):
    """§1.3 边界自检的落点：当场已归因的信号不是残差，但机器不删——隔离成一行台账。
    依据：悬置区.md §1.3「只要你当场能归因，它就不是残差」；漏=可观测，误删=不可逆。"""
    line = "- %s ｜ 命中词=%s ｜ 原文=%s\n" % (
        datetime.now().strftime("%Y-%m-%d %H:%M"), kw, text.strip().replace("\n", " ")[:160])
    try:
        if not os.path.isfile(QUARANTINE_PATH):
            with open(QUARANTINE_PATH, "w", encoding="utf-8") as f:
                f.write("# 写侧自解拦截台账（机械派生·⛔手改）\n\n"
                        "> 判据源=route_unknown_unknown.py §1.3 边界自检。"
                        "被拦信号未入悬置区，供月报1.6抽检；误拦可在此逐条捞回。\n\n")
        with open(QUARANTINE_PATH, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass  # 台账写失败不阻塞主链（钩子失败静默是本件既有契约）


def build_entry(index: int, date: str, description: str) -> str:
    # 写侧止漏（2026-10-10·悬置清账专项§待推进2）：多行 description 曾直接内插单行
    # f-string，首个换行即击穿 `- 毛坯描述:` 字段契约——10-06 六条 `**` 占位条目实证
    # （正文溢出到字段外，分诊工具报「形态违规」，见 悬置区分诊报告-2026-10-10.md §四）。
    # 修法=首行后各非空行缩进 2 空格续行（markdown 同列表项，§1.6 冻结 schema 字段名零改动；
    # 读侧配对=suspend_zone_triage.field() 折叠续行）。空行丢弃防块断裂。
    clean, dropped = sanitize_blind(description)
    lines = [ln for ln in clean.splitlines() if ln.strip()]
    if dropped:
        lines.append("（写侧滤痕：本条路由时丢弃 %d 行执行痕迹，毛坯语义正文未触碰）" % dropped)
    desc_block = "\n  ".join(lines) if lines else "(空)"
    return (
        f"### 残差#{index:03d} · {date}\n"
        f"- 触发: T5\n"
        f"- 归属: AI盲区\n"
        f"- 来源: 对话\n"
        f"- 记录者: AI\n"
        f"- 状态: 悬置(未闭合)\n"
        # 等谁=第 8 字段（2026-11-19 你签 schema 草案 v0.1·真源=悬置区.md §1.6）。
        # 兜底路由只知「有这么个盲区」，不知要不要你表态 ⇒ 恒填缺省值 月报1.6。
        # 若正文其实要人表态，读侧 suspend_candidate_scan 会把它逮进矛盾清单，⛔在此自判。
        f"- 等谁: 月报1.6\n"
        f"- 毛坯描述: {desc_block}\n"
        f"- 显形: R0 (未判定·待月报1.6逐条表态)"
    )


def insert_entry(target_text: str, entry: str) -> str:
    sep = "\n---\n\n---\n\n## 三、被动诱捕状态"
    if sep in target_text:
        return target_text.replace(sep, "\n\n" + entry + sep, 1)
    # 兜底：直接追加到文件末尾
    return target_text.rstrip() + "\n\n" + entry + "\n"


def mark_heartbeat():
    """钩子每次被 Stop 调度即写时间戳——与是否写入残差解耦的「调度证明」信号。
    放在 main 最前调用，确保只要被调度就记录，不被后续去重/无🕳️/异常吞掉。
    职责分离：heartbeat=是否被调度；state=已落盘 hash（去重用）；悬置区=实际残差条目。"""
    try:
        data = {"last_run": "", "count": 0}
        if os.path.isfile(HEARTBEAT_PATH):
            try:
                with open(HEARTBEAT_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                pass
        data["count"] = int(data.get("count", 0)) + 1
        data["last_run"] = datetime.now().isoformat(timespec="seconds")
        with open(HEARTBEAT_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _selftest() -> int:
    """G1（验收闸·2026-11-19）：写方产物必带 §1.6 八字段，缺任一即判红。
    病形：字段清单曾只散落在本函数与读侧正则里，§1.6 定义体是空的——写方漂移无人报警。
    纯函数断言，⛔不碰生产文件、⛔不落盘。"""
    fields = ["- 触发:", "- 归属:", "- 来源:", "- 记录者:", "- 状态:", "- 等谁:", "- 毛坯描述:", "- 显形:"]
    e = build_entry(999, "2026-11-19", "测试盲区一行\n第二行须缩进")
    miss = [f for f in fields if f not in e]
    if miss:
        print("G1 ❌ 写方条目缺字段: %s" % miss); return 1
    if "\n- 等谁: 月报1.6\n" not in e:
        print("G1 ❌ 等谁 缺省值非 月报1.6"); return 1
    if not re.search(r"\n- 毛坯描述: 测试盲区一行\n  第二行须缩进\n", e):
        print("G1 ❌ 多行续行契约（缩进2空格）被破坏"); return 1
    print("G1 ✅ 写方产物八字段齐（含 等谁=月报1.6）·续行契约在位")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return _selftest()
    mark_heartbeat()  # 调度即记心跳（与任何结果解耦）
    try:
        raw = sys.stdin.buffer.read().decode('utf-8', errors='replace')
        if not raw.strip():
            return 0
        payload = json.loads(raw)
    except Exception:
        return 0

    transcript_path = payload.get("transcript_path")
    if not transcript_path or not os.path.isfile(transcript_path):
        return 0

    try:
        msgs = parse_transcript(transcript_path)
    except Exception:
        return 0

    if not msgs:
        return 0

    last_assistant = None
    for role, text in reversed(msgs):
        if role == "assistant":
            last_assistant = text
            break
    if not last_assistant:
        return 0

    m = MARKER_RE.search(last_assistant)
    if not m:
        return 0  # 无 🕳️ 段

    blind = m.group(1).strip()
    if not blind:
        return 0

    # §1.3 边界自检（写侧止掺·2026-12-02 六件套件4）：当场已归因的信号不是残差。
    # 机器不判语义，只做隔离+留痕；带未验证/说不清类否决词时保守放行入悬置区（漏<误删）。
    hit = _SELFRESOLVED_RX.search(blind)
    if hit and not _SELFRESOLVED_VETO_RX.search(blind):
        quarantine_blind(blind, hit.group(0))
        return 0

    # 去重检查 + 写入（跨平台互斥临界区 · 防多端并发覆盖/编号撞车）
    lock_path = TARGET + ".lock"

    def _route_critical():
        try:
            with open(TARGET, "r", encoding="utf-8") as f:
                target_text = f.read()
        except Exception:
            return 0
        if already_routed(blind, target_text):
            return 0
        idx = next_index(target_text)
        date = datetime.now().strftime("%Y-%m-%d")
        entry = build_entry(idx, date, blind)
        new_text = insert_entry(target_text, entry)
        try:
            with open(TARGET, "w", encoding="utf-8") as f:
                f.write(new_text)
        except Exception:
            return 0
        mark_routed(blind)
        return 0

    return with_lock(lock_path, _route_critical)


if __name__ == "__main__":
    sys.exit(main())
