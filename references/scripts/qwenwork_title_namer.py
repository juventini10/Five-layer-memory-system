#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/内容创作/qwenwork_title_namer.py   # 真源声明·派生面须软链指向本件
# -*- coding: utf-8 -*-
"""qwenwork_title_namer.py — 对话标题命名（Qwen Work / 千问办公端适配器）

落库目标（Qwen Work 端·2026-11-30 实测）：
    ~/.qwenworkcn/projects/<cwd_slug>/<session_id>.jsonl 追加一行
    记录形态与宿主 `recordCustomTitle` **逐字同构**（宿主 runtime 源码实证）：
        {"type":"custom-title","sessionId":...,"customTitle":...,"timestamp":"<ISO Z>"}
    ⇒ 宿主 UI 与本钩子写出的标题可互相识别（不产生第二种标题记录形态）。

契约（UserPromptSubmit 钩子 stdin JSON）：
    stdin JSON {session_id, prompt, cwd, ...}
    → 定位 transcript（cwd → slug → projects/<slug>/<session_id>.jsonl）
    → 用端中立原语 `session_title_utils.make_title(prompt, created_ms)` 算标题
    → 追加 custom-title 记录（fcntl.flock 排它锁：产品与钩子并发 append 活 JSONL 的原子性兜底）

端中立性（对齐 qodercn_title_namer / wbai_title_namer / traecode_title_namer 范式）：
    - 标题**算法**用公共原语 `session_title_utils`（SSOT·接入＝调用不＝改写）
    - 标题**落点**按端差异收口在本件（projects 根 + slug 形态 + 状态目录）
    - ⛔本件不复制 make_title 实现（复制＝第二本账＝混合态根因）

诚实边界：
    - transcript 不存在（首轮 UPS 竞态）→ 本轮跳过，下轮 prompt 重试（不写状态文件）
    - transcript 已有任何 custom-title → 跳过（"已有即尊重"：手动命名/产品命名都不碰）
    - 本件是**观察/落库**层：⛔不阻断会话、⛔不改宿主状态、退出码恒 0

用法（宿主钩子形态）：
    echo '{"session_id":"<uuid>","prompt":"...","cwd":"/path"}' \
      | python3 qwenwork_title_namer.py UserPromptSubmit
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from session_title_utils import make_title  # noqa: E402

QWK_HOME = Path.home() / ".qwenworkcn"
PROJECTS_DIR = QWK_HOME / "projects"
STATE_DIR = QWK_HOME / "cache" / "title-namer"
RUNTIME_LOG = STATE_DIR / "runtime.log"

# 状态文件写入不能依赖 log() 顺带建目录的副作用（目录不存在时首跑状态落盘会失败）
try:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass  # 建不了目录时各写入点自带 try/except 兜底·钩子永不阻塞主流程


def log(msg: str) -> None:
    try:
        with open(RUNTIME_LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (datetime.now(timezone.utc).isoformat(), msg))
    except Exception:
        pass


def clean_prompt(prompt: str) -> str:
    """去前导序号（"1、xxx" / "2. xxx"）——utils.extract_theme 在首个顿号截断，
    带序号 prompt 的主题会退化成纯序号。清洗放本端调用侧（⛔不改公共原语）。
    """
    return re.sub(r"^\s*\d+\s*[、.．,)）]\s*", "", prompt)


def cwd_to_slug(cwd: str) -> str:
    """workspace cwd → projects 目录 slug（path.replace('/', '-')·本端实测同构）。"""
    return str(cwd).replace("/", "-")


def find_transcript(session_id: str, cwd: str):
    """定位 transcript：<projects>/<slug>/<sid>.jsonl（新旧双形态）。
    ⛔只认老形态会导致首轮 skip（注册态≠派发态）——两种形态都试。"""
    root = PROJECTS_DIR / cwd_to_slug(cwd)
    for cand in (root / f"{session_id}.jsonl", root / "transcript" / f"{session_id}.jsonl"):
        if cand.is_file():
            return cand
    return None


def transcript_created_ms(p: Path) -> int:
    """transcript ��建时间（ms）——取文件 mtime（⛔无产品级创建时间字段时的等效近似）。"""
    try:
        return int(p.stat().st_mtime * 1000)
    except Exception:
        return int(datetime.now(timezone.utc).timestamp() * 1000)


def existing_title(p: Path) -> str:
    """transcript 中最后一条 custom-title 的标题（无则空串）·逐行流式扫描防大文件。"""
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                if '"type":"custom-title"' in line or '"type": "custom-title"' in line:
                    try:
                        d = json.loads(line)
                    except Exception:
                        continue
                    if d.get("type") == "custom-title":
                        t = d.get("customTitle") or ""
                        if t:
                            return t
    except Exception:
        pass
    return ""


def append_title(p: Path, session_id: str, title: str) -> None:
    """追加 custom-title 记录（形态与宿主 recordCustomTitle 逐字同构）。"""
    record = {
        "type": "custom-title",
        "sessionId": session_id,
        "customTitle": title,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
    try:
        import fcntl
        with open(p, "a", encoding="utf-8") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except Exception:
        # ⛔无 flock 时退回普通 append（Windows 路径同款兜底）
        with open(p, "a", encoding="utf-8") as f:
            f.write(line)


def write_state(session_id: str, status: str, title: str = "") -> None:
    try:
        (STATE_DIR / f"{session_id}.json").write_text(
            json.dumps({"status": status, "title": title}, ensure_ascii=False),
            encoding="utf-8")
    except Exception:
        pass


def main() -> None:
    raw = ""
    try:
        raw = sys.stdin.read()
    except Exception:
        pass
    try:
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        payload = {}
    session_id = str(payload.get("session_id") or payload.get("sessionId") or "").strip()
    prompt = str(payload.get("prompt") or payload.get("text") or "").strip()
    cwd = str(payload.get("cwd") or "").strip()
    if not session_id or not prompt:
        log("skip: missing session_id/prompt")
        return
    p = find_transcript(session_id, cwd)
    if p is None:
        # 首轮竞态（transcript 还没落盘）→ 不写状态文件·下轮 prompt 重试
        log("skip: transcript not found yet sid=%s" % session_id[:12])
        return
    prev = existing_title(p)
    if prev:
        write_state(session_id, "existing_title", prev)
        log("existing_title sid=%s title=%r" % (session_id[:12], prev[:40]))
        return
    try:
        title = make_title(clean_prompt(prompt), transcript_created_ms(p))
    except Exception as e:
        log("error: make_title failed %s" % type(e).__name__)
        return
    try:
        append_title(p, session_id, title)
        write_state(session_id, "named", title)
        log("named sid=%s title=%r" % (session_id[:12], title[:40]))
    except Exception as e:
        log("error: append failed %s" % type(e).__name__)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # ⛔退出码恒 0·钩子永不阻塞主流程
    sys.exit(0)
