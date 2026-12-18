#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/内容创作/qoderdesktop_title_namer.py
# version: v0.3
# v0.3（2026-12-18）：取词前先剥宿主注入包装块（`strip_injected_prelude`）——
#   MCP 委派会话首条 user 消息是 `<qoder_delegated_input_sources>` 说明块，
#   不剥则标题取到标签名（实证脏值 `261218 | 功能 | <qoder_delegated_inp`）。
"""qoderdesktop_title_namer.py — Qoder Desktop 专属适配器：UserPromptSubmit 钩子新会话首轮自动命名对话标题。

为什么 Qoder CN 能、Qoder Desktop 也能（2026-10-23 实证）:
    两端共用同一套会话存储契约——`projects/<slug>/<session_id>.jsonl`（或
    `projects/<slug>/transcript/<session_id>.jsonl`）追加一条
    `{"type":"custom-title","sessionId":...,"customTitle":...,"timestamp":...}`。
    Qoder CN 只是先有适配器，不是 Desktop 缺能力。本件补的就是那层适配器。

与 qodercn_title_namer.py 的三处端差异（接入=调用公共原语，不=改写）:
    ① 根目录 ~/.qoder（CN 为 ~/.qoder-cn）
    ② slug 三形态：Qoder Desktop 对空格/中文的目录名变换与 CN 的单字符替换不同，
       故 candidates 三式 + 按 session_id 全 projects 扫描兜底。
    ③ UPS payload 可能不带 cwd：无 cwd 时按 session_id 扫描定位 transcript。
       （route_inject_prompt.py 只读 prompt/session_id，实证 2026-10-23）

安全设计:
    - stdout 零输出（UPS stdout 会被产品解析）
    - 任何异常 exit 0 静默降级；失败留痕 runtime.log
    - 已有任何 custom-title → 尊重不覆盖
    - append 时 fcntl.flock 排它锁（Windows 无 fcntl → no-op·降级代价=失去互斥；本件为【单次 write】行追加——O_APPEND 单调用原子性成立，穿插上限=该原子性·⛔改分段多 write 须换临时文件+os.replace）
    - QODER_DESKTOP_HOME 环境变量可指向临时根，供隔离测试（默认 ~/.qoder）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import json
import os
import re
import sys
import uuid
try:
    import fcntl
except ImportError:
    class _NoFcntl:
        LOCK_EX = LOCK_UN = LOCK_NB = 0

        @staticmethod
        def flock(fh, op):
            return None
    fcntl = _NoFcntl()
from datetime import datetime, timezone
from pathlib import Path

from session_title_utils import make_title

QD_HOME = Path(os.environ.get("QODER_DESKTOP_HOME", str(Path.home() / ".qoder")))
PROJECTS_DIR = QD_HOME / "projects"
STATE_DIR = QD_HOME / ".cache" / "title-namer"
RUNTIME_LOG = STATE_DIR / "runtime.log"

try:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass


def log(msg: str) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with open(RUNTIME_LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:
        pass


_WRAPPER_BLOCK = re.compile(r"\s*<([A-Za-z][\w:.-]*)\b[^>]*>.*?</\1>", re.S)
_WRAPPER_INPUT_LIMIT = 20000   # 超长首条（含附件/大段注入）⛔跑正则，退回原文


def strip_injected_prelude(text: str) -> str:
    """剥掉开头成对的宿主注入包装块（如 <qoder_delegated_input_sources>），露出用户那句话。

    2026-12-18 实证：MCP 委派的会话，transcript 首条 user 消息是宿主写的
    `<qoder_delegated_input_sources>…</…>` 说明块，用户原话在其后 ⇒ 不剥就会产出
    `261218 | 功能 | <qoder_delegated_inp` 这种拿标签当主题的脏标题。
    只从**开头**连续剥（最多 3 层）；剥空则回退原文（⛔返回空标题）。
    """
    if not text or len(text) > _WRAPPER_INPUT_LIMIT:
        return text.strip()
    out = text
    for _ in range(3):
        m = _WRAPPER_BLOCK.match(out)
        if not m:
            break
        out = out[m.end():]
    return out.strip() or text.strip()


def clean_prompt(prompt: str) -> str:
    p = strip_injected_prelude(prompt)
    return re.sub(r"^\s*\d+\s*[、.．,)）]\s*", "", p)


def slug_candidates(cwd: str):
    """Qoder Desktop 的 slug 形态随路径字符集而变，三式全试 + 去重保序。"""
    if not cwd:
        return []
    cwd = str(cwd)
    return list(dict.fromkeys([
        cwd.replace("/", "-"),
        re.sub(r"[^A-Za-z0-9]", "-", cwd),
        re.sub(r"[/ ]", "-", cwd),
    ]))


def find_transcript(session_id: str, cwd: str = ""):
    for slug in slug_candidates(cwd):
        root = PROJECTS_DIR / slug
        for cand in (root / f"{session_id}.jsonl", root / "transcript" / f"{session_id}.jsonl"):
            if cand.is_file():
                return cand
    # 无 cwd / slug 不匹配 → 按 session_id 全 projects 扫描（UUID 唯一）
    for cand in PROJECTS_DIR.glob(f"*/{session_id}.jsonl"):
        if cand.is_file():
            return cand
    for cand in PROJECTS_DIR.glob(f"*/transcript/{session_id}.jsonl"):
        if cand.is_file():
            return cand
    return None



def first_user_prompt(p: Path) -> str:
    """取 transcript 首条 user 消息文本（标题的主题必须来自会话首轮，不是当前轮）。"""
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                if '"type":"user"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("type") != "user":
                    continue
                msg = d.get("message") or {}
                content = msg.get("content")
                if isinstance(content, str) and content.strip():
                    return content.strip()
                if isinstance(content, list):
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "text" \
                                and isinstance(c.get("text"), str) and c["text"].strip():
                            return c["text"].strip()
    except Exception:
        pass
    return ""


def transcript_created_ms(p: Path) -> int:
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                ts = d.get("timestamp")
                if isinstance(ts, (int, float)) and ts > 10 ** 12:
                    return int(ts)
    except Exception:
        pass
    return 0


def existing_title(p: Path) -> str:
    found = ""
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                if '"type":"custom-title"' in line:
                    try:
                        d = json.loads(line)
                        if d.get("type") == "custom-title":
                            found = str(d.get("customTitle", "")).strip()
                    except Exception:
                        continue
    except Exception:
        pass
    return found


def append_title(p: Path, session_id: str, title: str) -> None:
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"
    record = {
        "type": "custom-title",
        "sessionId": session_id,
        "customTitle": title,
        "uuid": str(uuid.uuid4()),
        "timestamp": ts,
    }
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def hook_mode() -> None:
    try:
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        payload = {}
    session_id = str(payload.get("session_id") or payload.get("sessionId") or "").strip()
    prompt = str(payload.get("prompt") or "").strip()
    cwd = str(payload.get("cwd") or payload.get("working_directory")
              or payload.get("workspace") or "").strip()
    if not session_id or not prompt:
        log(f"skip: missing sid/prompt (sid={session_id!r})")
        return
    if "subagent" in session_id:
        return
    prompt = clean_prompt(prompt)

    state_file = STATE_DIR / f"{session_id}.json"
    if state_file.exists():
        return

    try:
        transcript = find_transcript(session_id, cwd)
        if transcript is None:
            log(f"skip: transcript not found yet sid={session_id} cwd={cwd!r}")
            return
        prev = existing_title(transcript)
        if prev:
            state_file.write_text(json.dumps({"status": "existing_title", "title": prev},
                                             ensure_ascii=False), encoding="utf-8")
            log(f"skip: existing custom title {prev!r} sid={session_id}")
            return
        created_ms = transcript_created_ms(transcript) or int(datetime.now().timestamp() * 1000)
        source_prompt = first_user_prompt(transcript) or prompt
        title = make_title(clean_prompt(source_prompt), created_ms)
        append_title(transcript, session_id, title)
        state_file.write_text(json.dumps({"status": "named", "title": title},
                                         ensure_ascii=False), encoding="utf-8")
        log(f"named sid={session_id} title={title!r}")
    except Exception as e:
        log(f"error sid={session_id}: {type(e).__name__}: {e}")
    sys.exit(0)


def _next(args, i):
    return args[i + 1], i + 2


def manual_mode(args) -> None:
    prompt, session_id, cwd = "", "", ""
    created_ms = int(datetime.now().timestamp() * 1000)
    force = False
    use_first = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--prompt":
            prompt, i = _next(args, i)
        elif a == "--created-at-ms":
            v, i = _next(args, i)
            created_ms = int(v)
        elif a == "--session-id":
            session_id, i = _next(args, i)
        elif a == "--cwd":
            cwd, i = _next(args, i)
        elif a == "--force":
            force = True
            i += 1
        elif a == "--use-first":
            use_first = True
            i += 1
        else:
            i += 1
    if not prompt and not (force and use_first):
        print("ERROR: --prompt required (or --force --use-first)", file=sys.stderr)
        sys.exit(2)
    title = make_title(clean_prompt(prompt), created_ms) if prompt else ""
    if not force:
        print(title)
        return
    if not session_id:
        print("ERROR: --force requires --session-id", file=sys.stderr)
        sys.exit(2)
    transcript = find_transcript(session_id, cwd)
    if transcript is None:
        print(f"ERROR: transcript not found for session {session_id}", file=sys.stderr)
        sys.exit(2)
    if use_first:
        first = first_user_prompt(transcript)
        if first:
            prompt = first
            created_ms = transcript_created_ms(transcript) or created_ms
            title = make_title(clean_prompt(prompt), created_ms)
    append_title(transcript, session_id, title)
    log(f"forced sid={session_id} title={title!r}")
    print(title)


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] in ("--dry-run", "--force"):
        manual_mode(args)
        return
    hook_mode()


if __name__ == "__main__":
    main()
