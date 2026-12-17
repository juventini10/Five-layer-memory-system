#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""antigravity_title_namer.py v1.2 — Antigravity 端会话标题自动命名适配器

复用公共原语 `session_title_utils.py`（classify / extract_theme / make_title /
is_hook_title），按 `YYMMDD | 类型 | 主题` 格式在会话首轮（或标题为空时）通过 Antigravity
官方 `ConversationService/GetConversation` + `UpdateConversation` 写入 `annotations.title`。
若运行环境中无 `ANTIGRAVITY_LS_ADDRESS` / `ANTIGRAVITY_CSRF_TOKEN` 或服务不可达，
则 fail-open 静默返回 0（不阻塞对话）。

v1.1（2026-12-17）：用户标题保护闸门（`already-named-hook` / `resumed-skip`）。
v1.2（2026-12-17）：D 命名腿移出阻塞墙——被适配器 detached 拉起，父进程不等结果，
    故本轮结论落 `_write_result()` 结果台账，由下一轮 PreInvocation 认领回显；
    E 形状判据下沉 stu 唯一真源（本端 ⛔ 自带正则副本）。
"""

# Win console & stdin UTF-8 guard (V9 · 跨平台对等)
try:
    import sys as _v9sys
    _v9sys.stdout.reconfigure(encoding="utf-8")
    _v9sys.stderr.reconfigure(encoding="utf-8")
    _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

import glob
import json
import os
import re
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

DEFAULT_STATE = os.environ.get("ANTIGRAVITY_TITLE_STATE") or os.path.expanduser(
    "~/.gemini/antigravity/cache/agy_title_state.json")
_FALLBACK_RESULT_DIR = os.path.join(os.path.dirname(DEFAULT_STATE), "agy_title_results")
_SAFE_CONV_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
OK_REASONS = ("already-named", "already-named-hook", "resumed-skip", "empty-input")


def _result_dir() -> str:
    return os.environ.get("ANTIGRAVITY_TITLE_RESULT_DIR") or _FALLBACK_RESULT_DIR


def _write_result(conv_id: str, ok: bool, reason: str, ms: int) -> None:
    """detached 姿态下父进程已消失，结果只能落台账由下一轮 PreInvocation 认领。"""
    if not _SAFE_CONV_RE.match(conv_id or ""):
        return
    try:
        target = _result_dir()
        os.makedirs(target, exist_ok=True)
        tmp = os.path.join(target, f".{conv_id}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"conv": conv_id, "rc": 0 if (ok or reason in OK_REASONS) else 1,
                       "ok": bool(ok), "reason": reason, "ms": int(ms),
                       "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "pid": os.getpid()},
                      f, ensure_ascii=False)
        os.replace(tmp, os.path.join(target, f"{conv_id}.json"))
    except OSError:
        pass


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


_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _is_pid_alive(pid: int) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if h:
                ctypes.windll.kernel32.CloseHandle(h)
                return True
            return False
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _discover_live_hub() -> tuple[str, str]:
    """扫描 daemon/hub_*.json，返回首个存活 pid 对应的 (localhost:httpPort, csrfToken)。"""
    pattern = os.path.expanduser("~/.gemini/antigravity/daemon/hub_*.json")
    for path in sorted(glob.glob(pattern)):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            pid = data.get("pid")
            http_port = data.get("httpPort")
            csrf = str(data.get("csrfToken") or "")
            if http_port and csrf and _is_pid_alive(int(pid)):
                return f"localhost:{http_port}", csrf
        except Exception:
            continue
    return "", ""


def _is_hook_title(title: str) -> bool:
    # v1.2（2026-12-17·E 项）：形状判据下沉 stu 唯一真源，本端 ⛔ 自带正则副本。
    return bool(stu.is_hook_title(title))


def _is_resumed(summary: str, prompt: str) -> bool:
    """老会话续用判据：宿主 state.summary 是首轮用户原话回显，与本轮 prompt 不同 ⇒ 这不是首轮。"""
    s = re.sub(r"\s+", "", summary or "")
    p = re.sub(r"\s+", "", prompt or "")
    if not s:
        return False
    return not (p[:40] in s or s[:40] in p)


def _ls_post(ls_addr: str, csrf: str, method: str, body: dict, timeout: float = 15.0) -> dict:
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
    with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def maybe_name_conversation(
    conv_id: str,
    prompt: str,
    *,
    ls_addr: str = "",
    csrf: str = "",
    state_path: str = DEFAULT_STATE,
    discover_hub: bool = True,
) -> tuple[bool, str]:
    if not conv_id or not prompt:
        return False, "empty-input"
    state = _load_state(state_path)
    if conv_id in state:
        return False, "already-named"

    title = stu.make_title(prompt, int(time.time() * 1000))
    if (not ls_addr or not csrf) and discover_hub:
        ls_addr, csrf = _discover_live_hub()
    if not ls_addr or not csrf:
        return False, "no-ls-env"

    try:
        conv = _ls_post(ls_addr, csrf, "GetConversation", {"conversationId": conv_id})
        existing = ((conv.get("annotations") or {}).get("title") or "").strip()
        summary = ((conv.get("state") or {}).get("summary") or "").strip()
        if existing and _is_hook_title(existing):
            state[conv_id] = existing
            _save_state(state_path, state)
            return False, "already-named-hook"
        if existing and _is_resumed(summary, prompt):
            state[conv_id] = existing
            _save_state(state_path, state)
            return False, "resumed-skip"

        _ls_post(
            ls_addr,
            csrf,
            "UpdateConversation",
            {"conversationId": conv_id, "annotations": {"title": title}},
        )
        state[conv_id] = title
        _save_state(state_path, state)
        return True, "named"
    except Exception as exc:
        return False, f"ls-err:{type(exc).__name__}"


def _selftest() -> int:
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import threading

    seen = {"title": "", "summary": ""}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_POST(self):
            ln = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(ln).decode("utf-8"))
            if self.path.endswith("/GetConversation"):
                resp = {
                    "id": body.get("conversationId"),
                    "annotations": {"title": seen["title"]},
                    "state": {"summary": seen["summary"]},
                }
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
            ok, reason1 = maybe_name_conversation(
                "conv-1", "帮我设计一个Antigravity脚本架构适配器", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert ok and reason1 == "named" and _is_hook_title(seen["title"]), (ok, reason1, seen)
            ok2, reason2 = maybe_name_conversation(
                "conv-1", "再问一遍", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert not ok2 and reason2 == "already-named"
            seen["title"] = "261217 | 技术 | 已有规范标题"
            ok3, reason3 = maybe_name_conversation(
                "conv-2", "另一个对话", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert not ok3 and reason3 == "already-named-hook" and seen["title"] == "261217 | 技术 | 已有规范标题"
            seen["title"] = "宿主自动生成的摘要标题"
            ok4, reason4 = maybe_name_conversation(
                "conv-4", "帮我排查登录超时的问题", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert ok4 and reason4 == "named" and _is_hook_title(seen["title"]), (ok4, reason4, seen)
            ok5, reason5 = maybe_name_conversation(
                "conv-3", "无env测试", state_path=sp, discover_hub=False
            )
            assert not ok5 and reason5 == "no-ls-env"
            # 第 6 例：老会话续用（宿主 summary 是首轮原话，与本轮 prompt 不同）⇒ 用户标题必须零改动
            seen["title"] = "客户会议纪要（我手改的）"
            seen["summary"] = "把上季度的退款数据按渠道拆一下"
            before6 = seen["title"]
            ok6, reason6 = maybe_name_conversation(
                "conv-6", "新任务是可以了", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert not ok6 and reason6 == "resumed-skip" and seen["title"] == before6, (ok6, reason6, seen)
            # 第 7 例：真首轮（宿主已预填同名 summary）⇒ 仍要正常夺回摘要标题
            seen["title"] = "宿主自动生成的摘要标题"
            seen["summary"] = "帮我核对这份报表的口径"
            ok7, reason7 = maybe_name_conversation(
                "conv-7", "帮我核对这份报表的口径", ls_addr=addr, csrf="tok", state_path=sp
            )
            assert ok7 and reason7 == "named" and _is_hook_title(seen["title"]), (ok7, reason7, seen)
            # 第 8 例：detached 结果台账（目录走 env·夹具零真档案写入）＋conv id 路径注入负例
            rd = os.path.join(td, "results")
            os.environ["ANTIGRAVITY_TITLE_RESULT_DIR"] = rd
            try:
                _write_result("conv-8", True, "named", 123)
                with open(os.path.join(rd, "conv-8.json"), "r", encoding="utf-8") as f:
                    rec8 = json.load(f)
                assert rec8["reason"] == "named" and rec8["rc"] == 0 and rec8["conv"] == "conv-8", rec8
                _write_result("../evil", True, "named", 1)
                assert sorted(os.listdir(rd)) == ["conv-8.json"], os.listdir(rd)
            finally:
                os.environ.pop("ANTIGRAVITY_TITLE_RESULT_DIR", None)
    finally:
        srv.shutdown()
    print("antigravity_title_namer selftest OK (8/8)")
    return 0


def main() -> int:
    if "--selftest" in sys.argv or "--self-test" in sys.argv:
        return _selftest()
    if not callable(getattr(stu, "is_hook_title", None)):
        # stu < 0.6 无形状判据：独立原因令牌显形，⛔让它伪装成 ls-err（版本缺口≠服务故障）
        print(json.dumps({"ok": False, "reason": "stu-missing-predicate"}, ensure_ascii=False))
        return 1
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        return 1
    prompt = (payload.get("lastUserInput") or payload.get("prompt") or "").strip()
    conv_id = str(payload.get("conversationId") or os.environ.get("ANTIGRAVITY_CONVERSATION_ID") or "")
    ls_addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "")
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "")
    t0 = time.time()
    ok, reason = maybe_name_conversation(conv_id, prompt, ls_addr=ls_addr, csrf=csrf)
    ms = int((time.time() - t0) * 1000)
    _write_result(conv_id, ok, reason, ms)
    print(json.dumps({"ok": ok, "reason": reason, "ms": ms}, ensure_ascii=False))
    return 0 if (ok or reason in OK_REASONS) else 1


if __name__ == "__main__":
    sys.exit(main())
