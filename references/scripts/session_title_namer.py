#!/usr/bin/env python3
# version: v0.7.1
"""session_title_namer.py — WorkBuddy 专属适配器：UserPromptSubmit 钩子新会话首轮自动命名对话标题。

规则（你立 2026-09-09，SSOT=~/.workbuddy/MEMORY.md「对话标题命名规则」）:
    标题格式 = YYMMDD | 类型 | 主题
    日期 = 北京时区实际创建日期（取 sessions.created_at）
    类型 ∈ {功能,设计,修复,优化,发布,探索,文档,研究}（关键词启发式，默认=探索）
    主题 = 首条 prompt 简洁概括
    已有手动命名（custom_title 非本钩子格式）→ 永不覆盖。

v0.5（2026-09-29·你死命令「新任务对话后标题即按设定格式呈现，不重启」）:
    实锤：WB 新版 UI 标题读 sessions.title 列（宿主 AI 起名接管），
    custom_title 写了不上屏。修复=钩子接管 title 列+每轮守卫改回。

v0.6（2026-09-29·真机实锤补充）：宿主 AI 起名发生在钩子首轮写入之后
    几秒（实证 7b5abc5f：22:30:12 钩子写→宿主覆盖'关于小美的对话'），
    且宿主一个会话只起名一次、之后不再动 title（实证 61a2175a/990e342b
    守卫改回后长期稳住）。结论：UserPromptSubmit 同步写入必输（宿主后写赢）。
    修复=**后台夺回守卫**：钩子写完 title 后 spawn 脱离进程，每 3s 轮询
    title，被宿主覆盖→改回；连续 3 次检查（9s）稳定为钩子格式→胜利退出。
    窗口 2 分钟（覆盖宿主起名最慢情形）。期间你手动改名（custom_title
    非钩子格式）→ 立即停火。

原语来源（2026-09-10 抽公共）:
    classify / extract_theme / make_title / bj_date_from_ms 已抽至
    `<脚本中心>/session_title_utils.py`（跨工具中立·各端适配器共用·由 runtime_paths 的 script_center 键解析）。

数据链路:
    UserPromptSubmit 钩子 stdin JSON {session_id, prompt, ...}
    → 写 sessions.title + custom_title（NULL 守卫）→ 状态文件存首轮标题
    → spawn --guard-reclaim 后台进程（2 分钟窗口轮询夺回）

安全设计:
    - 任何异常 exit 0 静默降级——钩子绝不允许阻塞主流程（失败留痕 runtime.log）
    - 后台进程 start_new_session=True 脱离钩子父进程（钩子退出不牵连）
    - reclaim 窗口内二次触发不重复 spawn（状态文件 reclaim_until 时间戳）
    - custom_title UPDATE 带 `AND custom_title IS NULL` 守卫——不覆盖已有
    - title UPDATE 无守卫（显示位·本钩子职责即守卫它）但以格式签名自证
    - sqlite busy_timeout=5000 + WAL 并发安全

v0.7（2026-11-17·「有时候准有时候不准」根治·结构问题非补丁）:
    根因：WB 宿主 UI 最近列表标题来自 `extractSessionInfoFromJsonl` 重建链
    （read app.asar 实证）：读转录 JSONL 前 64KB+尾 32KB，优先级
    `custom-title > ai-title > topic`，写入 sessions.title；该链完全不读
    hook 写的 DB 列。宿主 AI 每会话写 1 条 ai-title 到转录（340 会话/1103
    条实测），一旦 WB 触发会话重建（切窗/重启/迁移），ai-title 就把 hook
    标题冲掉 ⇒「有时准有时不准」的开关＝最近有没有发生重建。v0.6 夺回守卫
    只守 DB 列，守不到转录链 ⇒ 修不到根。
    根治＝**同一标题双写两个真相源**：DB 两列 + 转录 `custom-title` 事件
    （优先级高于 ai-title），二者消费同一个 make_title 产物（单一变换函数）。
    移植 Qoder 端 `append_title` 现成实现（先查可复用），按 WB 真实事件
    格式写（epoch ms + id UUID，非 Qoder 的 ISO+uuid）。
    幂等：转录已有 custom-title → 尊重不覆盖（手动命名/他端命名优先）。

v0.7.1（2026-12-24·Windows 装机端静默失效根治）:
    根因：Windows 注册走 `python -c … runpy.run_path(...)` wrapper，
    sys.path[0]=cwd 而非 hooks 目录 → 模块级 `from session_title_utils
    import make_title` 直接 ModuleNotFoundError，进程死于 STATE_DIR.mkdir
    之前 → 零日志零留痕（反馈件 20261224 实锤：cache/title-namer 从未创建）。
    修复=import 前自守 sys.path（与兄弟钩子 doenglingz_inject_prompt.py:95
    同款）；install_scripts.py Windows wrapper 同轮补防（治一类·WB-B）。
    直跑分支（macOS/Linux `python script.py`）不受影响。

用法:
    echo '{"session_id":"<id>","prompt":"..."}' | python3 session_title_namer.py UserPromptSubmit   # 钩子模式
    python3 session_title_namer.py --dry-run --prompt "修复搜索超时问题" [--created-at-ms 1788952825816]  # 只看生成的标题不写库
    python3 session_title_namer.py --name-only --prompt "修复搜索超时问题" [--created-at-ms ...]   # 纯输出标题
    python3 session_title_namer.py --set <session_id> --title "260909 | 功能 | 对话标题命名"        # 手动/历史改名（同步写双列）
    python3 session_title_namer.py --guard-reclaim --session <id>   # 后台夺回（钩子自动 spawn·一般不手动跑）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import json
import os
import re
import subprocess
import sys
import sqlite3
import time
import uuid
from datetime import datetime
from pathlib import Path

# v0.7.1（2026-12-24）：Windows wrapper（python -c + runpy.run_path）下
# sys.path[0]=cwd 非 hooks 目录，同目录件 import 必炸且静默（死于建日志前）。
# 自守 sys.path＝兄弟钩子（doenglingz_inject_prompt.py:95 等）同款；直跑不受影响。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from session_title_utils import make_title

try:
    import fcntl  # Windows 无此模块 → 下方 append 时 no-op 降级（如实留痕）
except ImportError:
    fcntl = None

DB_PATH = Path.home() / ".workbuddy" / "workbuddy.db"
STATE_DIR = Path.home() / ".workbuddy" / "cache" / "title-namer"
RUNTIME_LOG = STATE_DIR / "runtime.log"
# 环境变量覆盖：测试隔离 + 宿主自定义 WORKBUDDY_USER_DATA_DIR 时适配
PROJECTS_DIR = Path(os.environ.get("WORKBUDDY_PROJECTS_DIR") or (
    Path.home() / ".workbuddy" / "projects"))

# v0.5：本钩子产物的格式签名——title/custom_title 命中=钩子写的（守卫），
# 不命中=宿主/手动命名。宿主覆盖 title 后签名消失→守卫改回。
HOOK_TITLE_RE = re.compile(r"^\d{6} \| ")

# v0.6 后台夺回参数
RECLAIM_INTERVAL_S = 3      # 轮询间隔
RECLAIM_MAX_TICKS = 40      # 40×3s = 2 分钟窗口
RECLAIM_STABLE_TICKS = 3    # 连续 3 次稳定=胜利退出（9s）

# v0.2 修（2026-09-21，端实证）：模块级建目录——原实现中状态文件写入依赖
# log() 的 mkdir 副作用，但 named 分支 write_text 先于 log 执行 → STATE_DIR
# 不存在的新机器首跑必抛 FileNotFoundError → 防重入状态晚一轮才生效。
# 教训：初始化不可依赖他函数副作用（写入与建目录同层负责）。
try:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass  # 建不了目录时各写入点自带 try/except 兜底，钩子永不阻塞主流程


def log(msg: str) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with open(RUNTIME_LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:
        pass


def _connect():
    """统一连接入口（v0.3 修·260921 用户反馈排查）：docstring 原声称
    "busy_timeout=5000 + WAL 并发安全"但代码从未设 WAL——你本机库恰好
    由宿主建成 WAL 才即时可见；非 WAL 库跨进程写完宿主长连接可能读旧
    快照=用户端「每任务都需重启才见标题」的头号嫌疑。显式设 WAL（幂等：
    已 WAL 则 no-op；宿主忙导致设失败则静默降级，不阻塞钩子）。"""
    con = sqlite3.connect(str(DB_PATH), timeout=5)
    try:
        con.execute("PRAGMA busy_timeout=5000")
        try:
            con.execute("PRAGMA journal_mode=WAL")
        except Exception:
            pass  # 设不了 WAL 不影响写入本身（守卫列仍在），可见性回退宿主行为
    except Exception:
        pass
    return con


def _to_ms(v) -> int:
    """created_at 跨版本归一化（v0.4 修·对抗审查发现）：本机 created_at=int 毫秒，
    但其他版本 WB 可能存秒级整数（→标题日期变 1970）或 ISO 字符串（→int() 抛
    异常→标题静默不写）。统一转 epoch ms；解析失败→0（上层回退当前时间）。"""
    try:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            n = float(v)
        else:
            s = str(v).strip()
            if not s:
                return 0
            try:
                n = float(s)
            except ValueError:
                from datetime import datetime as _dt
                n = _dt.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000
        return int(n if n > 1e11 else n * 1000)  # 秒级(<1e11)→毫秒
    except Exception:
        return 0


def get_session(session_id: str):
    con = _connect()
    try:
        row = con.execute(
            "SELECT custom_title, created_at, title FROM sessions WHERE id=?", (session_id,)
        ).fetchone()
    finally:
        con.close()
    return row


def set_custom_title(session_id: str, title: str, force: bool = False) -> bool:
    """写 custom_title。force=False（钩子自动命名）=带 `custom_title IS NULL` 守卫，
    永不覆盖已有；force=True（--set 手动/历史改名通道）=允许覆盖。"""
    con = _connect()
    try:
        sql = ("UPDATE sessions SET custom_title=? WHERE id=?" if force
               else "UPDATE sessions SET custom_title=? WHERE id=? AND custom_title IS NULL")
        cur = con.execute(sql, (title, session_id))
        con.commit()
        return cur.rowcount == 1
    finally:
        con.close()


def set_title(session_id: str, title: str) -> bool:
    """v0.5：写 title 列（UI 消费位·无条件）。这是显示位不是存档位，
    宿主 AI 起名覆盖后由下一轮钩子守卫改回——显示权争夺的最终裁判=格式签名。"""
    con = _connect()
    try:
        cur = con.execute("UPDATE sessions SET title=? WHERE id=?", (title, session_id))
        con.commit()
        return cur.rowcount == 1
    finally:
        con.close()


def _slug_candidates(cwd: str) -> list:
    """复刻宿主 projects 目录名生成（Qoder 端同款·多候选容错）。"""
    if not cwd:
        return []
    return list(dict.fromkeys([
        cwd.replace("/", "-"),
        re.sub(r"[^A-Za-z0-9]", "-", cwd),
        re.sub(r"[/ ]", "-", cwd),
    ]))


def find_transcript(session_id: str, cwd: str = "") -> Path | None:
    """定位 WB 会话转录 JSONL：先按 cwd slug 猜，再按 session_id 全 projects 扫。"""
    try:
        for slug in _slug_candidates(cwd):
            root = PROJECTS_DIR / slug
            for cand in (root / f"{session_id}.jsonl",
                         root / "transcript" / f"{session_id}.jsonl"):
                if cand.is_file():
                    return cand
        for cand in PROJECTS_DIR.glob(f"*/{session_id}.jsonl"):
            if cand.is_file():
                return cand
        for cand in PROJECTS_DIR.glob(f"*/transcript/{session_id}.jsonl"):
            if cand.is_file():
                return cand
    except Exception:
        pass
    return None


def existing_custom_title(p: Path) -> str:
    """读转录中已有的 custom-title（尊重手动/他端命名，不覆盖）。"""
    found = ""
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"custom-title"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("type") == "custom-title":
                    found = str(d.get("customTitle", "")).strip()
    except Exception:
        pass
    return found


def append_custom_title(p: Path, session_id: str, title: str) -> bool:
    """追加 WB 原生格式 custom-title 事件（epoch ms + id UUID）到转录。

    WB 宿主 extractSessionInfoFromJsonl 优先级 custom-title > ai-title > topic，
    写此事件即让重建链与 DB 显示链消费同一标题（v0.7 根治落点）。
    """
    try:
        record = {
            "id": str(uuid.uuid4()),
            "timestamp": int(datetime.now().timestamp() * 1000),
            "type": "custom-title",
            "customTitle": title,
            "sessionId": session_id,
        }
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            if fcntl is not None:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                f.write(line)
                f.flush()
                import os as _os
                _os.fsync(f.fileno())
            finally:
                if fcntl is not None:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return True
    except Exception as e:
        log(f"append_custom_title failed sid={session_id}: {type(e).__name__}: {e}")
        return False


def sync_transcript_title(session_id: str, title: str, cwd: str = "") -> str:
    """双写转录链：已有 custom-title→尊重返回 'existing'；写入→'written'；失败→'skip'。"""
    p = find_transcript(session_id, cwd)
    if p is None:
        log(f"transcript not found sid={session_id} (cwd={cwd!r})")
        return "skip"
    prev = existing_custom_title(p)
    if prev:
        return "existing"
    return "written" if append_custom_title(p, session_id, title) else "skip"


def _read_state(session_id: str) -> dict:
    try:
        return json.loads((STATE_DIR / f"{session_id}.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_state(session_id: str, data: dict) -> None:
    try:
        (STATE_DIR / f"{session_id}.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8"
        )
    except Exception:
        pass  # 状态文件写失败不影响本轮命名，下一轮重试


def _set_transcript_pending(session_id: str, title: str, cwd: str, pending: bool) -> None:
    state = _read_state(session_id)
    state.update({"status": "named", "title": title, "cwd": cwd,
                  "transcript_pending": bool(pending)})
    _write_state(session_id, state)


def spawn_reclaim(session_id: str) -> None:
    """v0.6：spawn 脱离父进程的后台夺回守卫。窗口内已有守卫（reclaim_until
    未过期）则跳过——防止同会话多实例重复轮询。"""
    state = _read_state(session_id)
    now = time.time()
    if state.get("reclaim_until", 0) > now:
        log(f"reclaim skip: already guarding sid={session_id}")
        return
    _write_state(session_id, {
        **state,
        "reclaim_until": now + RECLAIM_MAX_TICKS * RECLAIM_INTERVAL_S + 10,
    })
    try:
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()),
             "--guard-reclaim", "--session", session_id],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
        log(f"reclaim spawned sid={session_id}")
    except Exception as e:
        log(f"reclaim spawn failed sid={session_id}: {type(e).__name__}: {e}")


def guard_reclaim(session_id: str) -> None:
    """后台夺回标题，并对延迟落盘的转录持续重试，直到 written/existing。"""
    state = _read_state(session_id)
    title_wanted = state.get("title")
    if not title_wanted:
        log(f"reclaim abort: no stored title sid={session_id}")
        return
    stable = 0
    for _ in range(RECLAIM_MAX_TICKS):
        time.sleep(RECLAIM_INTERVAL_S)
        try:
            row = get_session(session_id)
            if row is None:
                return
            custom_title, _, db_title = row
            if state.get("transcript_pending"):
                tx = sync_transcript_title(session_id, title_wanted, state.get("cwd", ""))
                if tx in ("written", "existing"):
                    state["transcript_pending"] = False
                    _write_state(session_id, state)
                    log(f"reclaim-transcript-sync sid={session_id} result={tx}")
                else:
                    log(f"reclaim-transcript-retry sid={session_id} result={tx}")
            if db_title and HOOK_TITLE_RE.match(db_title):
                stable += 1
                if stable >= RECLAIM_STABLE_TICKS and not state.get("transcript_pending"):
                    log(f"reclaim stable sid={session_id} title={db_title!r}")
                    return
                continue
            stable = 0
            if custom_title and not HOOK_TITLE_RE.match(custom_title):
                log(f"reclaim stop: manual naming detected sid={session_id}")
                return
            if set_title(session_id, title_wanted):
                log(f"reclaimed sid={session_id} title={title_wanted!r}")
                tx = sync_transcript_title(session_id, title_wanted, state.get("cwd", ""))
                _set_transcript_pending(session_id, title_wanted, state.get("cwd", ""), tx == "skip")
                state = _read_state(session_id)
                log(f"reclaim-transcript-sync sid={session_id} result={tx}")
        except Exception as e:
            log(f"reclaim error sid={session_id}: {type(e).__name__}: {e}")
    log(f"reclaim window closed sid={session_id}")


def hook_mode() -> None:
    try:
        # 跨端稳健解码：直接读字节再解 UTF-8，规避 Windows 上 sys.stdin 默认
        # 按 GBK 解 UTF-8 字节导致中文主题乱码（不依赖 reconfigure，与 Python
        # 版本/构建链无关）。失败时回退 reconfigure+read。
        try:
            raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        except Exception:
            try:
                if hasattr(sys.stdin, "reconfigure"):
                    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
                raw = sys.stdin.read()
            except Exception:
                raw = ""
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        payload = {}
    session_id = str(payload.get("session_id", "")).strip()
    prompt = str(payload.get("prompt", "")).strip()
    cwd = str(payload.get("cwd") or payload.get("workspace") or "").strip()
    if not session_id or not prompt:
        log(f"skip: no session_id/prompt (sid={session_id!r})")
        return

    try:
        row = get_session(session_id)
        if row is None:
            # v0.5：不在库中不再写 not_in_db 状态文件——旧版写了状态文件导致
            # 宿主延迟入库时永久放弃（首轮 not_in_db → 防重入短路全部后续轮）。
            log(f"skip: session not in db sid={session_id}")
            return
        custom_title, created_ms, db_title = row

        # 手动命名判定（v0.5）：custom_title 存在且非本钩子格式 → 你手动命名，
        # title 一起放手。
        if custom_title and not HOOK_TITLE_RE.match(custom_title):
            log(f"skip: manual custom_title sid={session_id}")
            return

        # 守卫判定：title 已是本钩子格式 → 合规，只补漏并维护转录 pending
        state = _read_state(session_id)
        if db_title and HOOK_TITLE_RE.match(db_title):
            title = state.get("title") or db_title
            if not custom_title and state.get("title"):
                set_custom_title(session_id, state["title"])
            tx = sync_transcript_title(session_id, title, cwd or state.get("cwd", ""))
            _set_transcript_pending(session_id, title, cwd or state.get("cwd", ""), tx == "skip")
            if tx != "existing":
                log(f"backfill-transcript sid={session_id} result={tx} title={title!r}")
            return

        # 需要写：优先用状态文件里存的首轮标题（生成一次·格式稳定不漂），
        # 无存档才用本条 prompt 生成（fallback：宿主延迟入库等场景）
        title = state.get("title") or make_title(
            prompt, _to_ms(created_ms) or int(datetime.now().timestamp() * 1000)
        )
        set_custom_title(session_id, title)  # NULL 守卫·覆盖已有=no-op
        ok = set_title(session_id, title)
        if ok:
            log(f"guarded sid={session_id} title={title!r} (state={'reused' if state.get('title') else 'fresh'})")
            tx = sync_transcript_title(session_id, title, cwd)
            _set_transcript_pending(session_id, title, cwd, tx == "skip")
            log(f"transcript-sync sid={session_id} result={tx} title={title!r}")
            spawn_reclaim(session_id)
        else:
            log(f"skip: title update no-op sid={session_id}")
    except Exception as e:  # 钩子永不阻塞主流程
        log(f"error sid={session_id}: {type(e).__name__}: {e}")
    sys.exit(0)


def _selftest() -> int:
    import tempfile
    global STATE_DIR, RECLAIM_INTERVAL_S, RECLAIM_MAX_TICKS, RECLAIM_STABLE_TICKS
    global get_session, sync_transcript_title
    td = tempfile.mkdtemp(prefix="title-namer-st-")
    old = (STATE_DIR, RECLAIM_INTERVAL_S, RECLAIM_MAX_TICKS, RECLAIM_STABLE_TICKS,
           get_session, sync_transcript_title)
    ok = bad = 0
    try:
        STATE_DIR = Path(td)
        RECLAIM_INTERVAL_S = 0
        RECLAIM_MAX_TICKS = 2
        RECLAIM_STABLE_TICKS = 1
        title = make_title("测试", int(datetime.now().timestamp() * 1000))
        get_session = lambda sid: (None, None, title)
        _write_state("s1", {"title": title, "cwd": "/tmp", "transcript_pending": True})
        sync_transcript_title = lambda *a, **k: "written"
        guard_reclaim("s1")
        passed = not _read_state("s1").get("transcript_pending")
        print("  %s T1 转录延迟出现→后台重试并清 pending" % ("✅" if passed else "❌"))
        ok += int(passed); bad += int(not passed)
        _write_state("s1", {"title": title, "cwd": "/tmp", "transcript_pending": True})
        sync_transcript_title = lambda *a, **k: "skip"
        guard_reclaim("s1")
        passed = bool(_read_state("s1").get("transcript_pending"))
        print("  %s T2 转录仍缺→保留 pending 交下一轮重试" % ("✅" if passed else "❌"))
        ok += int(passed); bad += int(not passed)
    finally:
        (STATE_DIR, RECLAIM_INTERVAL_S, RECLAIM_MAX_TICKS, RECLAIM_STABLE_TICKS,
         get_session, sync_transcript_title) = old
        import shutil
        shutil.rmtree(td, ignore_errors=True)
    print("自测 %d/%d" % (ok, ok + bad))
    return 0 if bad == 0 else 1


def main() -> None:
    # v0.4 修（对抗审查）：Windows 管道默认 GBK——print 中文标题会
    # UnicodeEncodeError。强制 UTF-8 输出（旧 Python 无此方法则忽略）。
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = sys.argv[1:]
    if args and args[0] == "--self-test":
        raise SystemExit(_selftest())
    if args and args[0] == "--guard-reclaim":
        # v0.6 后台夺回守卫（钩子自动 spawn·独立进程）
        sid = ""
        i = 1
        while i < len(args):
            if args[i] == "--session":
                sid = args[i + 1]
                i += 2
            else:
                i += 1
        if sid:
            guard_reclaim(sid)
        return
    if args and args[0] == "--dry-run":
        prompt, created_ms = "", int(datetime.now().timestamp() * 1000)
        i = 1
        while i < len(args):
            if args[i] == "--prompt":
                prompt = args[i + 1]
                i += 2
            elif args[i] == "--created-at-ms":
                created_ms = _to_ms(args[i + 1])
                i += 2
            else:
                i += 1
        print(make_title(prompt, created_ms))
        return
    if args and args[0] == "--name-only":
        # 纯输出模式（2026-09-10 新增·供其他端适配器调用·不写 WB 库）：
        #   --prompt <首条消息> [--created-at-ms <epoch ms>] → stdout 打印 "YYMMDD | 类型 | 主题"
        prompt, created_ms = "", int(datetime.now().timestamp() * 1000)
        i = 1
        while i < len(args):
            if args[i] == "--prompt":
                prompt = args[i + 1]
                i += 2
            elif args[i] == "--created-at-ms":
                created_ms = _to_ms(args[i + 1])
                i += 2
            else:
                i += 1
        print(make_title(prompt, created_ms))
        return
    if args and args[0] == "--set":
        # 手动/历史改名通道：--set <session_id> --title "..."（force 覆盖 custom_title）
        # v0.5：同步写 title 列——UI 读 title，只写 custom_title 不上屏。
        sid, title = args[1], ""
        i = 2
        while i < len(args):
            if args[i] == "--title":
                title = args[i + 1]
                i += 2
            else:
                i += 1
        ok = set_custom_title(sid, title, force=True)
        ok_title = set_title(sid, title)
        # v0.7：手动改名同步转录链。转录已有 custom-title 时 force 覆盖它——
        # 手动改名是显式意图，必须赢过 Transcript 里任何旧标题（含 ai-title）。
        p = find_transcript(sid)
        tx = "skip"
        if p is not None:
            tx = ("replaced" if existing_custom_title(p) else "written") \
                if append_custom_title(p, sid, title) else "skip"
        print(f"{'OK' if ok else 'SKIP(会话不存在)'}: {sid} -> {title!r} (title_col={'OK' if ok_title else 'FAIL'}, transcript={tx})")
        log(f"manual-set sid={sid} ok={ok} title_col={ok_title} title={title!r}")
        return
    hook_mode()


if __name__ == "__main__":
    main()
