#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""antigravity_title_namer.py v1.1 — Antigravity 端会话标题自动命名适配器

复用公共原语 `session_title_utils.py`（classify / extract_theme / make_title），
按 `YYMMDD | 类型 | 主题` 格式在会话首轮（或标题为空时）通过 Antigravity 官方
`ConversationService/GetConversation` + `UpdateConversation` 写入 `annotations.title`。
若运行环境中无 `ANTIGRAVITY_LS_ADDRESS` / `ANTIGRAVITY_CSRF_TOKEN` 或服务不可达，
则 fail-open 静默返回 0（不阻塞对话）。
"""

# Win console & stdin UTF-8 guard (V9 · 跨平台对等)
try:
    import sys as _v9sys
    _v9sys.stdout.reconfigure(encoding="utf-8")
    _v9sys.stderr.reconfigure(encoding="utf-8")
    _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

import json
import os
import sys
import tempfile
import time
import urllib.request

_SELF_DIR = os.path.dirname(os.path.abspath(__file__))
_SC_ROOT = os.path.dirname(_SELF_DIR)
for _d in (_SELF_DIR, _SC_ROOT, os.path.join(_SC_ROOT, "内容创作")):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import session_title_utils as stu

DEFAULT_STATE = os.path.expanduser("~/.gemini/antigravity/cache/agy_title_state.json")


def _load_state(state_path: str) -> dict:
    try:
        if os.path.isfile(state_path):
            with open(state_path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_state(state_path: str, state: dict) -> None:
    try:
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
        if len(state) > 500:
            state = dict(list(state.items())[-250:])
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _ls_post(ls_addr: str, csrf: str, method: str, body: dict, timeout: float = 2.0) -> dict:
    url = f"http://{ls_addr}/product.v1.ConversationService/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def maybe_name_conversation(
    conv_id: str,
    prompt: str,
    *,
    ls_addr: str = "",
    csrf: str = "",
    state_path: str = DEFAULT_STATE,
) -> tuple[bool, str]:
    if not conv_id or not prompt:
        return False, "empty-input"
    state = _load_state(state_path)
    if conv_id in state:
        return False, "already-named"

    title = stu.make_title(prompt, int(time.time() * 1000))
    if not ls_addr or not csrf:
        return False, "no-ls-env"

    try:
        conv = _ls_post(ls_addr, csrf, "GetConversation", {"conversationId": conv_id})
        existing = ((conv.get("annotations") or {}).get("title") or "").strip()
        if existing:
            state[conv_id] = existing
            _save_state(state_path, state)
            return False, "user-title-exists"

        _ls_post(
            ls_addr,
            csrf,
            "UpdateConversation",
            {"conversationId": conv_id, "annotations": {"title": title}},
        )
        state[conv_id] = title
        _save_state(state_path, state)
        return True, title
    except Exception as exc:
        return False, f"ls-err:{type(exc).__name__}"


def _selftest() -> int:
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading

    seen = {"title": ""}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_POST(self):
            ln = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(ln).decode("utf-8"))
            if self.path.endswith("/GetConversation"):
                resp = {"id": body.get("conversationId"), "annotations": {"title": seen["title"]}}
            elif self.path.endswith("/UpdateConversation"):
                seen["title"] = body.get("annotations", {}).get("title", "")
                resp = {"id": body.get("conversationId"), "annotations": {"title": seen["title"]}}
            else:
                resp = {}
            out = json.dumps(resp, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        addr = f"127.0.0.1:{srv.server_port}"
        with tempfile.TemporaryDirectory() as td:
            sp = os.path.join(td, "state.json")
            ok, title = maybe_name_conversation(
                "conv-1", "帮我设计一个Antigravity脚本架构适配器", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert ok and "|" in title and seen["title"] == title, (ok, title, seen)
            ok2, reason2 = maybe_name_conversation(
                "conv-1", "再问一遍", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert not ok2 and reason2 == "already-named"
            seen["title"] = "用户手改标题"
            ok3, reason3 = maybe_name_conversation(
                "conv-2", "另一个对话", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert not ok3 and reason3 == "user-title-exists" and seen["title"] == "用户手改标题"
            ok4, reason4 = maybe_name_conversation("conv-3", "无env测试", state_path=sp)
            assert not ok4 and reason4 == "no-ls-env"
    finally:
        srv.shutdown()
    print("antigravity_title_namer selftest OK (4/4)")
    return 0


def main() -> int:
    if "--selftest" in sys.argv or "--self-test" in sys.argv:
        return _selftest()
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        return 0
    prompt = (payload.get("lastUserInput") or payload.get("prompt") or "").strip()
    conv_id = str(payload.get("conversationId") or os.environ.get("ANTIGRAVITY_CONVERSATION_ID") or "")
    ls_addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "")
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "")
    maybe_name_conversation(conv_id, prompt, ls_addr=ls_addr, csrf=csrf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
