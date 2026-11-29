#!/usr/bin/env python3
# version: v0.5
"""zcode_title_namer.py — ZCode 专属适配器：UserPromptSubmit 钩子新会话首轮自动命名对话标题。

规则（你立 2026-09-09，SSOT=~/.workbuddy/MEMORY.md「对话标题命名规则」）:
    标题格式 = YYMMDD | 类型 | 主题（原语来自 session_title_utils.py·跨工具中立·与 WB/DSH 同源）

落库目标（ZCode 有真会话库·对齐 WB 直写形态而非 DSH 索引文件）:
    ~/.zcode/cli/db/db.sqlite session 表 title 列 + title_source='custom' + time_title_updated。
    ⚠️ v0.2 根治（2026-09-12）：必须写 'custom' 而非 'generated'——ZCode 客户端自带标题自动
    生成（title_source='generated' 同名同源），钩子先写 generated 后客户端 ~4min 后生成即覆盖
    （双会话实锤：sess_fb5ed250 钩子 05:57:44 写→客户端 06:01:26 覆盖）；客户端对 'custom'
    永不覆盖（实证：sess_72d307ad 'Loop4' custom 一周未被客户端动过）→ 写 custom=终态不可逆覆盖。
    代价：'custom=手动命名' 语义被自动命名共用——你手动改名仍写 custom，不冲突。
    ⚠️ v0.4 根治（2026-09-27）：UI 库须同时写 tasks.title 列与 meta_json.$.title 嵌套键——
    客户端渲染读 meta_json 嵌套键而非 title 列（实证：钩子写列成功后新会话 UI 仍显原始
    prompt 截断，meta_json 未同步；老会话靠客户端 completed 时回写才变格式化=存在窗口期）。
    只写列 = 格式化标题对你不可见。
    ⚠️ v0.5 根治（2026-11-15·皮叔拍板「彻底根治」）：automation fire 会话标题覆盖根治——
    客户端每次 fire 把 automations.title 回写进关联会话（automations.target_task_id 关联），
    title_source='custom' 与 title_overridden=1 双守卫双双失效（毛选/毛传两个 Cron 长任务实锤：
    钩子首轮 06:15/17:56 named 成功，runtime.log 可查；后被回写为 automation 原始标题）；
    防重入设计（每会话只命名一次）使钩子永不二写 = 回写成终态。v0.5 非首轮触发新增覆盖检测：
    当前标题 == 状态文件 my title → 正常；== automation.title → 强制重写（守卫=回写特征本身，
    防并发误伤）；其余 → 你手动改名，记 manual_respected 永久尊重（铁律3）。附 --fix-session
    <sid> 存量修复入口。

数据链路:
    ZCode UserPromptSubmit 钩子 stdin JSON {session_id, prompt, ...}
    → 首次观察到该 session_id（状态文件判断）→ 写 session.title
    → 状态文件 ~/.zcode/cache/title-namer/<session_id>.json 防重入
    → 非首轮：v0.5 覆盖检测（回写抢回 / 手动尊重）

安全设计:
    - 任何异常 exit 0 静默降级——钩子绝不允许阻塞主流程（失败留痕 runtime.log）
    - 会话不在库中 → 跳过且**不写状态文件**（下轮 prompt 重试——ZCode 首轮 UPS 可能早于
      session 行落库，与 WB 的 not_in_db 永久跳过不同，这里失败可重试）
    - 子代理会话（sess_subagent_*）跳过——标题命名只管主会话
    - sqlite busy_timeout=5000 + WAL 并发安全
    - UPDATE 带 AND title_source != 'custom' 守卫——不覆盖手动命名（首轮路径）
    - v0.5 重写守卫 = 「当前标题 == automation.title」——只抢回被 automation 回写的标题，
      你手动改的名（≠automation.title）永不触碰

用法:
    echo '{"session_id":"<id>","prompt":"..."}' | python3 zcode_title_namer.py UserPromptSubmit   # 钩子模式
    python3 zcode_title_namer.py --dry-run --prompt "修复搜索超时问题" [--created-at-ms ...]      # 只看标题不写库
    python3 zcode_title_namer.py --fix-session <session_id>                                       # 存量修复（v0.5）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from session_title_utils import make_title

DB_PATH = Path.home() / ".zcode" / "cli" / "db" / "db.sqlite"
UI_DB_PATH = Path.home() / ".zcode" / "v2" / "tasks-index.sqlite"  # v0.3 双写：桌面端会话列表标题源
STATE_DIR = Path.home() / ".zcode" / "cache" / "title-namer"
RUNTIME_LOG = STATE_DIR / "runtime.log"


def log(msg: str) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with open(RUNTIME_LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:
        pass


def get_session(session_id: str):
    con = sqlite3.connect(str(DB_PATH), timeout=5)
    try:
        con.execute("PRAGMA busy_timeout=5000")
        row = con.execute(
            "SELECT title_source, time_created, title FROM session WHERE id=?", (session_id,)
        ).fetchone()
    finally:
        con.close()
    return row


def get_automation_title(session_id: str):
    """v0.5 覆盖检测真源：automations 表按 target_task_id 关联会话。
    客户端 fire 把 automation.title 回写进关联会话——标题==automation.title 即回写特征。"""
    con = sqlite3.connect(str(UI_DB_PATH), timeout=5)
    try:
        con.execute("PRAGMA busy_timeout=5000")
        row = con.execute(
            "SELECT title FROM automations WHERE target_task_id=?", (session_id,)
        ).fetchone()
    finally:
        con.close()
    return row[0] if row else None


def rewrite_overwritten(session_id: str, title: str, expect: str) -> bool:
    """v0.5：抢回被 automation 回写的标题。守卫 = 「当前标题 == automation.title」
    （回写特征本身，防并发误伤）——title_source != 'custom' 与 title_overridden=0
    两守卫在此场景双双失效（实测回写后全为 custom/1），故以特征守卫替代。
    UI 库连带写 cli_title/cli_title_source 镜像列保持三处一致。"""
    now_ms = int(datetime.now().timestamp() * 1000)
    con = sqlite3.connect(str(DB_PATH), timeout=5)
    try:
        con.execute("PRAGMA busy_timeout=5000")
        cur = con.execute(
            "UPDATE session SET title=?, title_source='custom', time_title_updated=? "
            "WHERE id=? AND title=?",
            (title, now_ms, session_id, expect),
        )
        con.commit()
    finally:
        con.close()
    try:  # UI 库三处同写（title 列 + meta_json 嵌套键 + cli 镜像列）·失败静默
        ui = sqlite3.connect(str(UI_DB_PATH), timeout=5)
        try:
            ui.execute("PRAGMA busy_timeout=5000")
            ui.execute(
                "UPDATE tasks SET title=?, cli_title=?, cli_title_source='custom', "
                "meta_json=json_set(meta_json,'$.title',?) WHERE task_id=? AND title=?",
                (title, title, title, session_id, expect),
            )
            ui.commit()
        finally:
            ui.close()
    except Exception:
        pass
    return cur.rowcount == 1


def set_title(session_id: str, title: str, created_ms: int) -> bool:
    """写 title。v0.2：title_source 写 'custom'——客户端对 custom 永不覆盖（竞争写者根治）；
    v0.3：双写 UI 索引库 ~/.zcode/v2/tasks-index.sqlite tasks.title——桌面端会话列表读 UI 库
    而非 cli 逻辑库（只写 cli 库=界面永不显示，存量 14 条实锤）；title_overridden=0 才写
    （=1 系你手动命名·不碰）。带 title_source != 'custom' SQL 守卫——不覆盖你的手动命名。
    v0.4：UI 库同步写 meta_json.$.title——客户端渲染源是嵌套键不是列（v0.4 docstring 实证）。"""
    con = sqlite3.connect(str(DB_PATH), timeout=5)
    try:
        con.execute("PRAGMA busy_timeout=5000")
        cur = con.execute(
            "UPDATE session SET title=?, title_source='custom', time_title_updated=? "
            "WHERE id=? AND title_source != 'custom'",
            (title, created_ms, session_id),
        )
        con.commit()
    finally:
        con.close()
    try:  # UI 索引库双写·失败静默（v0.4 前靠客户端回同步兜底，有窗口期——已根治）
        ui = sqlite3.connect(UI_DB_PATH, timeout=5)
        try:
            ui.execute("PRAGMA busy_timeout=5000")
            ui.execute(
                "UPDATE tasks SET title=?, meta_json=json_set(meta_json,'$.title',?) "
                "WHERE task_id=? AND title_overridden=0 AND deleted=0",
                (title, title, session_id),
            )
            ui.commit()
        finally:
            ui.close()
    except Exception:
        pass
    return cur.rowcount == 1


def hook_mode() -> None:
    try:
        if hasattr(sys.stdin, "reconfigure"): sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        payload = {}
    session_id = str(payload.get("session_id", "")).strip()
    prompt = str(payload.get("prompt", "")).strip()
    if not session_id or not prompt:
        log(f"skip: no session_id/prompt (sid={session_id!r})")
        return
    if "subagent" in session_id:
        return  # 子代理会话不命名

    state_file = STATE_DIR / f"{session_id}.json"
    if state_file.exists():
        # v0.5 覆盖检测：首轮已命名过。当前标题被 automation 回写 → 抢回；
        # 其余变化 = 你手动改名 → 记 manual_respected 永久尊重（铁律3）
        try:
            state = json.loads(state_file.read_text() or "{}")
        except Exception:
            state = {}
        our_title = state.get("title")
        if not our_title or state.get("manual_respected"):
            return  # 旧态 manual_named/lost_race（无 title 键）或已尊重 · 防重入
        try:
            row = get_session(session_id)
            cur_title = row[2] if row else None
            if cur_title == our_title:
                return  # 还是我们的标题 · 正常
            auto_title = get_automation_title(session_id)
            if auto_title and cur_title == auto_title:
                if rewrite_overwritten(session_id, our_title, auto_title):
                    log(f"overwrite_fixed sid={session_id} title={our_title!r}")
                else:
                    log(f"skip: overwrite race (title changed concurrently) sid={session_id}")
            else:
                state["manual_respected"] = True
                state_file.write_text(json.dumps(state, ensure_ascii=False))
                log(f"skip: manual/external rename respected sid={session_id} cur={cur_title!r}")
        except Exception as e:
            log(f"error sid={session_id}: {type(e).__name__}: {e}")
        return

    try:
        row = get_session(session_id)
        if row is None:
            # 会话行尚未落库（首轮 UPS 竞态）→ 不写状态文件，下轮 prompt 重试
            log(f"skip: session not in db yet sid={session_id}")
            return
        title_source, created_ms, _ = row
        if title_source == "custom":
            log(f"skip: custom title (manual) sid={session_id}")
            state_file.write_text(json.dumps({"status": "manual_named"}, ensure_ascii=False))
            return
        ts = int(created_ms or 0) or int(datetime.now().timestamp() * 1000)
        title = make_title(prompt, ts)
        if set_title(session_id, title, ts):
            state_file.write_text(
                json.dumps({"status": "named", "title": title}, ensure_ascii=False)
            )
            log(f"named sid={session_id} title={title!r}")
        else:
            # 并发窗口：title 刚被你手动改名（custom）→ 尊重现状
            state_file.write_text(json.dumps({"status": "lost_race"}, ensure_ascii=False))
            log(f"skip: lost race (title set concurrently) sid={session_id}")
    except Exception as e:  # 钩子永不阻塞主流程
        log(f"error sid={session_id}: {type(e).__name__}: {e}")
    sys.exit(0)


def fix_session(session_id: str, force: bool = False) -> None:
    """v0.5 存量修复：对已被 automation 回写的会话执行一次抢回（不进对话路径）。
    --force：人工判定后绕守卫强制写——用于「automation 改名后 task 残留旧名化石」
    （守卫特征 cur==automation.title 不命中）等非标场景，判定责任在跑命令的人。"""
    state_file = STATE_DIR / f"{session_id}.json"
    try:
        state = json.loads(state_file.read_text()) if state_file.exists() else {}
    except Exception:
        state = {}
    our_title = state.get("title")
    if not our_title:
        print(f"no title in state for {session_id} (status={state.get('status')!r}) — 不动")
        return
    row = get_session(session_id)
    if row is None:
        print(f"session not in db: {session_id}")
        return
    cur_title = row[2]
    auto_title = get_automation_title(session_id)
    if force or (auto_title and cur_title == auto_title):
        ok = rewrite_overwritten(session_id, our_title, cur_title if force else auto_title)
        mode = "FORCE" if force else "GUARD"
        print(f"fix {'OK' if ok else 'RACE'} [{mode}]: {session_id} -> {our_title!r}")
        log(f"fix_session sid={session_id} title={our_title!r} result={'OK' if ok else 'RACE'} mode={mode}")
    else:
        print(f"no overwrite signature (cur={cur_title!r}, auto={auto_title!r}) — 不动")


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "--fix-session":
        if len(args) < 2:
            print("usage: zcode_title_namer.py --fix-session <session_id> [--force]")
            sys.exit(2)
        fix_session(args[1], force="--force" in args[2:])
        return
    if args and args[0] == "--dry-run":
        prompt, created_ms = "", int(datetime.now().timestamp() * 1000)
        i = 1
        while i < len(args):
            if args[i] == "--prompt":
                prompt = args[i + 1]
                i += 2
            elif args[i] == "--created-at-ms":
                created_ms = int(args[i + 1])
                i += 2
            else:
                i += 1
        print(make_title(prompt, created_ms))
        return
    hook_mode()


if __name__ == "__main__":
    main()
