#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""antigravity_title_namer.py v1.3 — Antigravity 端会话标题自动命名适配器

复用公共原语 `session_title_utils.py`（classify / extract_theme / make_title /
is_hook_title），按 `YYMMDD | 类型 | 主题` 格式在会话首轮（或标题为空时）通过 Antigravity
官方 `ConversationService/GetConversation` + `UpdateConversation` 写入 `annotations.title`。
若运行环境中无 `ANTIGRAVITY_LS_ADDRESS` / `ANTIGRAVITY_CSRF_TOKEN` 或服务不可达，
则 fail-open 静默返回 0（不阻塞对话）。

v1.1（2026-12-17）：用户标题保护闸门（`already-named-hook` / `resumed-skip`）。
v1.2（2026-12-17）：D 命名腿移出阻塞墙——被适配器 detached 拉起，父进程不等结果，
    故本轮结论落 `_write_result()` 结果台账，由下一轮 PreInvocation 认领回显；
    E 形状判据下沉 stu 唯一真源（本端 ⛔ 自带正则副本）。
v1.3（2026-12-24·P0 抽签式失效根治）:
    根因（反馈件 20261224 实锤）：Antigravity 退出不清理 daemon/hub_*.json（残骸
    110 个），Windows PID 复用频繁（残骸 PID 被微信等复用仍判存活），原
    `_discover_live_hub` 按文件名字典序首中即返、不探测端口、失败不重试 ⇒
    真实 hub 端口排在残骸之后时必挂（约 58% 概率），且「昨晚连挂 4 次、今天
    碰巧好」的假自愈假象全由此而来。
    修复＝①候选列表化：`_discover_live_hubs()` 按 mtime 倒序返回全部存活候选；
    ②命名主流程候选遍历：连接级失败（OSError 族·URLError⊂OSError）自动换下一
    候选；③env 候选优先但失败仍回退候选列表（原实现 env 直通短路发现腿，env
    过期即全挂）；④hub 目录 env 可覆盖（测试隔离·同 TITLE_STATE/RESULT_DIR 惯例）。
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


def _discover_live_hubs() -> list[tuple[str, str]]:
    """v1.3（P0）：扫描 daemon/hub_*.json，返回全部存活候选 [(addr, csrf), …]。

    按 mtime 倒序（最新启动的 hub 排最前）；调用方遇连接级失败逐个回退。
    ⛔ 不在此处做端口连通性探测（ discoveries 每次只该做零网络 IO 的静态筛），
    探测/重试由 maybe_name_conversation 的调用循环负责。
    """
    hub_dir = os.environ.get("ANTIGRAVITY_HUB_DIR") or os.path.expanduser(
        "~/.gemini/antigravity/daemon")
    paths = glob.glob(os.path.join(glob.escape(hub_dir), "hub_*.json"))
    try:
        paths.sort(key=os.path.getmtime, reverse=True)
    except OSError:
        paths.sort()  # mtime 不可得（竞态窗内被删）→ 退回字典序，宁保守不崩
    out: list[tuple[str, str]] = []
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            pid = data.get("pid")
            http_port = data.get("httpPort")
            csrf = str(data.get("csrfToken") or "")
            if http_port and csrf and _is_pid_alive(int(pid)):
                out.append((f"localhost:{http_port}", csrf))
        except Exception:
            continue
    return out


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
    # v1.3（P0）：候选遍历取代首中即返。env 候选优先（宿主注入最可信），
    # 但失败仍回退发现候选——原实现 env 直通短路发现腿，env 过期即全挂。
    candidates: list[tuple[str, str]] = []
    if ls_addr and csrf:
        candidates.append((ls_addr, csrf))
    if discover_hub:
        for cand in _discover_live_hubs():
            if cand not in candidates:
                candidates.append(cand)
    if not candidates:
        return False, "no-ls-env"

    last_exc: Exception | None = None
    for cand_addr, cand_csrf in candidates:
        try:
            conv = _ls_post(cand_addr, cand_csrf, "GetConversation", {"conversationId": conv_id})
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
                cand_addr,
                cand_csrf,
                "UpdateConversation",
                {"conversationId": conv_id, "annotations": {"title": title}},
            )
            state[conv_id] = title
            _save_state(state_path, state)
            return True, "named"
        except Exception as exc:
            # 连接级失败（URLError/拒连/超时，URLError⊂OSError）或撞上残骸端口上
            # 的非协议服务（残骸 PID 被他进程复用·反馈件实测微信进程撞车）→ 换
            # 下一候选；全候选尽 → 带最后异常类型落账（v1.2 语义不变）。
            last_exc = exc
            continue
    return False, f"ls-err:{type(last_exc).__name__}"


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
            # 第 9 例（v1.3·P0）：残骸 hub 排最前（最新 mtime·PID 存活但端口死）→
            #   发现腿不再首中即返，重试落到真 hub ⇒ named（抽签式失效根治闭环）
            hub_dir = os.path.join(td, "daemon")
            os.makedirs(hub_dir, exist_ok=True)
            hub_dead = os.path.join(hub_dir, "hub_65500.json")
            hub_real = os.path.join(hub_dir, "hub_49837.json")
            with open(hub_dead, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "httpPort": 1, "csrfToken": "tok-dead"}, f)
            with open(hub_real, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "httpPort": srv.server_port, "csrfToken": "tok"}, f)
            os.utime(hub_dead, (time.time() + 10, time.time() + 10))  # 残骸=最新 → 排最前
            os.utime(hub_real, (time.time() - 10, time.time() - 10))
            seen["title"] = ""
            seen["summary"] = ""
            os.environ["ANTIGRAVITY_HUB_DIR"] = hub_dir
            try:
                # 先钉死排序腿：mtime 倒序 ⇒ 死残骸（最新）排最前＝旧字典序必挂的抽签位
                hubs9 = _discover_live_hubs()
                assert hubs9[0][0].endswith(":1") and len(hubs9) == 2, hubs9
                ok9, reason9 = maybe_name_conversation(
                    "conv-9", "抽签失效复现场景", state_path=sp, discover_hub=True
                )
                assert ok9 and reason9 == "named" and _is_hook_title(seen["title"]), (ok9, reason9, seen)
                # 第 10 例（v1.3·P0）：env 指向死端口 → 候选回退仍能命名
                #   （原实现 env 直通短路发现腿 ⇒ env 过期即全挂）
                seen["title"] = ""  # 重置夹具：否则第 9 例产物会触发 already-named-hook 拦截
                ok10, reason10 = maybe_name_conversation(
                    "conv-10", "env过期回退场景",
                    ls_addr="127.0.0.1:1", csrf="tok-env", state_path=sp, discover_hub=True
                )
                assert ok10 and reason10 == "named" and _is_hook_title(seen["title"]), (ok10, reason10, seen)
                # 第 11 例：全候选尽 → 带最后异常类型落账（不吞异常不假绿）
                hub_only_dead = os.path.join(td, "daemon-dead-only")
                os.makedirs(hub_only_dead, exist_ok=True)
                with open(os.path.join(hub_only_dead, "hub_1.json"), "w", encoding="utf-8") as f:
                    json.dump({"pid": os.getpid(), "httpPort": 1, "csrfToken": "tok-dead"}, f)
                os.environ["ANTIGRAVITY_HUB_DIR"] = hub_only_dead
                ok11, reason11 = maybe_name_conversation(
                    "conv-11", "全残骸场景", state_path=sp, discover_hub=True
                )
                assert not ok11 and reason11.startswith("ls-err:"), (ok11, reason11)
            finally:
                os.environ.pop("ANTIGRAVITY_HUB_DIR", None)
    finally:
        srv.shutdown()
    print("antigravity_title_namer selftest OK (11/11)")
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
