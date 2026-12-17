#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""antigravity_hook_adapter.py v1.5 — Antigravity 端六事件 Hook 统一适配器

定位：按 `布洛陀脚本架构设计哲学/04-跨端接入指南.md`、`守卫编写规范.md` 与
`数字分身设计哲学/06-跨端适配规范.md` 建立的 Antigravity 原生协议（camelCase protojson
+ injectSteps JSON）与布洛陀共享 Hook / 数字分身（童灵）全链之间的统一适配层：
  1. --session-start : 调用 `~/.gemini/config/hooks/crossend_guard.py` + 锚点核查 + 消费未读 Stop 异常摘要
  2. --pre-invocation: invocationNum==0 时，先过 `hook_protocol.is_hook_alert` 过滤告警续轮，
                       并发运行 `doenglingz_inject_prompt(--src antigravity)` /
                       `rule_fragment_inject` / `route_inject_prompt` / `route_miss_feeder` /
                       `kb_inject_prompt` + `antigravity_title_namer`，按「档位→铁律→路由→知识」
                       聚合输出，写 `ups_aggregator_ledger.jsonl`（`bundle_id`）并显形关键降级
  3. --post-tool-use : 监听 `read_file|view_file`，命中 `技能配置/<skill>/SKILL.md` 时
                       转译为 Skill 事件喂给 doenglingz_skill_onduty_tier_promote.py，
                       实现 `requires_twin_on_duty: true` 技能读取自动升档 D3（纯观察返回 {}）
  4. --stop          : 读取 `transcriptPath`（自动兼容 sibling `transcript_full.jsonl`
                       保留 `created_at` 与终态 `last_assistant_message`），幂等转换为
                       CC 式 JSONL，串行喂给 7 件通用 Stop 守卫 + 4 件童灵 Stop 守卫：
                       doenglingz_guard(--check --src antigravity) /
                       doenglingz_level_declare_guard(--check) / tsl_closeout_guard / tsl_tree_hook；
                       绿灯静默、真红落 `agy_stop_findings.jsonl` 并在下次会话提示

纪律（守卫编写规范 §3.4·§3.5）：
  - 共享脚本通过端隔离环境变量（DOENGLINGZ_CONFIG_DIR=~/.gemini）调用，台账绝不串端；
  - 永不阻断对话（fail-open，恒 exit 0），子进程均设超时隔离；
  - 每次派发在 `~/.gemini/antigravity/cache/agy_hook_adapter.jsonl` 留痕。
"""

from __future__ import annotations

# Win console & stdin UTF-8 guard (V9 · 跨平台对等)
try:
    import sys as _v9sys
    _v9sys.stdout.reconfigure(encoding="utf-8")
    _v9sys.stderr.reconfigure(encoding="utf-8")
    _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass

import concurrent.futures
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

try:
    import fcntl
except ImportError:
    fcntl = None

HOME = os.path.expanduser("~")
_SELF_DIR = os.path.dirname(os.path.abspath(__file__))
SC_ROOT = os.path.dirname(_SELF_DIR)
CHILD_TIMEOUT = 10

_CORE_ANCHOR_RELS = (
    os.path.join("核心层", "CORE.md"),
    os.path.join("记忆蓝图", "00_系统总览", "五层记忆系统.md"),
    os.path.join("记忆规则", "用户基本规则-铁律版.md"),
    os.path.join("情境层", "动态状态快照.md"),
)


def _config_root() -> str:
    """配置根与 setup 同义：DOENGLINGZ > ANTIGRAVITY > ~/.gemini。"""
    raw = (os.environ.get("DOENGLINGZ_CONFIG_DIR")
           or os.environ.get("ANTIGRAVITY_CONFIG_DIR")
           or os.environ.get("ANTIGRAVITY_HOME"))
    return os.path.abspath(os.path.expanduser(raw)) if raw else os.path.join(HOME, ".gemini")


def _read_archive_root(path_file: str) -> tuple[str, str]:
    """读取单个声明文件；缺文件/缺键/坏 JSON 均返回显形原因。"""
    try:
        with open(path_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return "", "文件不存在"
    except Exception as exc:
        return "", "读取失败：%s" % exc
    if not isinstance(data, dict):
        return "", "顶层不是 JSON 对象"
    value = data.get("archive_root")
    if not isinstance(value, str) or not value.strip():
        return "", "缺少 archive_root"
    return os.path.abspath(os.path.expanduser(value.strip())), ""


def _runtime_path_candidates(cfg_root: str, home: str | None = None) -> list[tuple[str, str]]:
    home = home or HOME
    cands: list[tuple[str, str]] = []
    explicit = os.environ.get("BULUOTUO_RUNTIME_PATHS")
    if explicit:
        cands.append(("BULUOTUO_RUNTIME_PATHS", os.path.abspath(os.path.expanduser(explicit))))
    cands.extend([
        ("<CFG>/doenglingz/runtime_paths.json", os.path.join(cfg_root, "doenglingz", "runtime_paths.json")),
        ("~/.gemini/doenglingz/runtime_paths.json", os.path.join(home, ".gemini", "doenglingz", "runtime_paths.json")),
    ])
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for label, path in cands:
        norm = os.path.normcase(os.path.abspath(path))
        if norm not in seen:
            seen.add(norm)
            out.append((label, path))
    return out


def _resolve_memory_center(cfg_root: str, home: str | None = None) -> tuple[str, str]:
    """MC 只来自显式环境变量或 runtime_paths 声明，绝不猜作者目录。"""
    direct = os.environ.get("BULUOTUO_MEMORY_CENTER")
    if direct and direct.strip():
        return os.path.abspath(os.path.expanduser(direct.strip())), ""

    issues: list[str] = []
    for label, path_file in _runtime_path_candidates(cfg_root, home):
        root, err = _read_archive_root(path_file)
        if root:
            return root, ""
        issues.append("%s：%s" % (label, err))
    detail = "；".join(issues) if issues else "未找到 runtime_paths.json"
    message = (
        "未声明记忆中心（MC）根：已检查 BULUOTUO_MEMORY_CENTER、"
        "BULUOTUO_RUNTIME_PATHS、<CFG>/doenglingz/runtime_paths.json、"
        "~/.gemini/doenglingz/runtime_paths.json。%s。"
        "请设置 BULUOTUO_MEMORY_CENTER，或提供含 archive_root 的声明文件；"
        "⛔不回落作者路径。" % detail
    )
    return "", message


def _resolve_script(filename: str, *author_rel_parts: str) -> str:
    """解析作者嵌套、MC 安装态与端 hooks 压平三种脚本形态。"""
    cands: list[str] = []
    if author_rel_parts:
        cands.append(os.path.join(SC_ROOT, *author_rel_parts, filename))
    if MC_ROOT:
        if author_rel_parts:
            cands.append(os.path.join(MC_ROOT, "脚本中心", *author_rel_parts, filename))
        cands.extend([
            os.path.join(MC_ROOT, "脚本中心", filename),
            os.path.join(MC_ROOT, "数字分身", "devtools", filename),
        ])
    cands.extend([
        os.path.join(_SELF_DIR, filename),
        os.path.join(SC_ROOT, filename),
        os.path.join(AGY_CFG_DIR, "hooks", filename),
        os.path.join(os.path.dirname(SC_ROOT), "数字分身", "devtools", filename),
    ])
    for c in cands:
        if os.path.isfile(c):
            return c
    return cands[0]


def _configure_runtime() -> None:
    """按当前环境重算路径；供导入与 --selftest 临时隔离共用同一入口。"""
    global CFG_ROOT, AGY_CFG_DIR, AGY_CACHE_DIR, TRANSCRIPT_CACHE_DIR
    global PRE_STATE_PATH, ADAPTER_LOG_PATH, UPS_LEDGER_PATH, _DLZ_DIR
    global STOP_FINDINGS_PATH, STOP_FINDINGS_CURSOR_PATH, HOOK_PROTOCOL_PATH, TITLE_RESULT_DIR, TITLE_STATE_PATH
    global MC_ROOT, MC_ROOT_ERROR, CORE_ANCHORS, SESSION_ANCHORS, BULUOTUO_SKILLS_DIR
    global CROSSEND_HOOK, TITLE_NAMER, SKILL_PROMOTE_SCRIPT, PRE_HOOKS, STOP_HOOKS

    CFG_ROOT = _config_root()
    AGY_CFG_DIR = os.path.join(CFG_ROOT, "config")
    cache_env = os.environ.get("ANTIGRAVITY_CACHE_DIR")
    AGY_CACHE_DIR = (os.path.abspath(os.path.expanduser(cache_env)) if cache_env
                     else os.path.join(CFG_ROOT, "antigravity", "cache"))
    TRANSCRIPT_CACHE_DIR = os.path.join(AGY_CACHE_DIR, "transcripts")
    PRE_STATE_PATH = os.path.join(AGY_CACHE_DIR, "agy_pre_invocation_state.json")
    ADAPTER_LOG_PATH = os.path.join(AGY_CACHE_DIR, "agy_hook_adapter.jsonl")
    UPS_LEDGER_PATH = os.path.join(CFG_ROOT, "ups_aggregator_ledger.jsonl")
    STOP_FINDINGS_PATH = os.path.join(AGY_CACHE_DIR, "agy_stop_findings.jsonl")
    STOP_FINDINGS_CURSOR_PATH = os.path.join(AGY_CACHE_DIR, "agy_stop_findings_cursor.json")
    TITLE_RESULT_DIR = os.path.join(AGY_CACHE_DIR, "agy_title_results")
    TITLE_STATE_PATH = os.path.join(AGY_CACHE_DIR, "agy_title_state.json")
    _DLZ_DIR = CFG_ROOT

    MC_ROOT, MC_ROOT_ERROR = _resolve_memory_center(CFG_ROOT)
    CORE_ANCHORS = ([os.path.join(MC_ROOT, rel) for rel in _CORE_ANCHOR_RELS]
                    if MC_ROOT else [])
    SESSION_ANCHORS = CORE_ANCHORS + [os.path.join(AGY_CFG_DIR, "rules", "doenglingz-core.md")]
    BULUOTUO_SKILLS_DIR = os.path.join(MC_ROOT, "技能配置") if MC_ROOT else ""

    crossend_local = os.path.join(AGY_CFG_DIR, "hooks", "crossend_guard.py")
    CROSSEND_HOOK = (crossend_local if os.path.isfile(crossend_local)
                     else _resolve_script("crossend_guard.py", "守卫"))
    HOOK_PROTOCOL_PATH = _resolve_script("hook_protocol.py")
    TITLE_NAMER = _resolve_script("antigravity_title_namer.py", "adapters")
    SKILL_PROMOTE_SCRIPT = _resolve_script("doenglingz_skill_onduty_tier_promote.py", "分身")

    # 按「档位 → 铁律 → 路由 → 知识」排序聚合，保持与 Qoder CN / Desktop 一致。
    PRE_HOOKS = [
        ("doenglingz_inject_prompt", [sys.executable, _resolve_script("doenglingz_inject_prompt.py", "分身"), "--src", "antigravity", "--hook-protocol=text"], None),
        ("rule_fragment_inject", [sys.executable, _resolve_script("rule_fragment_inject.py", "记忆蒸馏"), "UserPromptSubmit", "--hook-protocol=text"], {}),
        ("route_inject_prompt", [sys.executable, _resolve_script("route_inject_prompt.py", "Skill路由引擎", "scripts"), "UserPromptSubmit", "--hook-protocol=text"], {}),
        ("route_miss_feeder", [sys.executable, _resolve_script("route_miss_feeder.py", "路由")], {}),
        ("kb_inject_prompt", [sys.executable, _resolve_script("kb_inject_prompt.py"), "--hook-protocol=text"], {}),
    ]
    STOP_HOOKS = [
        ("route_unknown_unknown", [sys.executable, _resolve_script("route_unknown_unknown.py", "Skill路由引擎", "scripts")], {}),
        ("audit_search_kb", [sys.executable, _resolve_script("audit_search_kb.py")], {}),
        ("route_audit", [sys.executable, _resolve_script("route_audit.py", "Skill路由引擎", "scripts"), "--src", "antigravity"], {}),
        ("route_guard_audit", [sys.executable, _resolve_script("route_guard_audit.py", "路由")], {}),
        ("feedback_detect", [sys.executable, _resolve_script("feedback_detect.py", "记忆蒸馏")], {}),
        ("rule_three_layer_guard", [sys.executable, _resolve_script("rule_three_layer_guard.py", "守卫"), "--deliver"], {}),
        ("card_id_guard", [sys.executable, _resolve_script("card_id_guard.py", "守卫"), "hook"], {"CARD_GUARD_HOST": "antigravity"}),
        ("doenglingz_guard", [sys.executable, _resolve_script("doenglingz_guard.py", "分身"), "--check", "--src", "antigravity"], None),
        ("doenglingz_level_declare_guard", [sys.executable, _resolve_script("doenglingz_level_declare_guard.py", "分身"), "--check"], None),
        ("tsl_closeout_guard", [sys.executable, _resolve_script("tsl_closeout_guard.py", "分身")], None),
        ("tsl_tree_hook", [sys.executable, _resolve_script("tsl_tree_hook.py", "分身")], None),
        ("record_card_trigger", [sys.executable, _resolve_script("record_card_trigger.py")], {
            "TRIGGER_HOST": "antigravity",
            **({"TRIGGER_LEDGER": os.path.join(AGY_CACHE_DIR, "_selftest_trigger_ledger.md")}
               if os.environ.get("HOOK_PROTOCOL_TEST") == "1" else {}),
        }),
    ]


_configure_runtime()


def _dlz_env() -> dict[str, str]:
    """所有子进程统一落入本端配置根，避免台账串端。"""
    return {
        "DOENGLINGZ_CONFIG_DIR": CFG_ROOT,
        "WORKBUDDY_CONFIG_DIR": CFG_ROOT,
        "DOENGLINGZ_SRC": os.environ.get("DOENGLINGZ_SRC") or "antigravity",
    }

_SKILL_MD_RE = re.compile(r"[\\/](?:技能配置|skills)[\\/]([^\\/]+)[\\/]SKILL\.md$")


def _append_log(record: dict) -> None:
    try:
        os.makedirs(os.path.dirname(ADAPTER_LOG_PATH), exist_ok=True)
        record["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with open(ADAPTER_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _log_kb_delivery_failure(child: str, rc: int, nbytes: int, ms: int) -> None:
    """2026-12-14 根治（2.2.38 Win反馈·假绿）：知识钩子（kb_inject_prompt）交付失败
    （rc=124 超时 / rc≠0 / 空输出）时，往 kb_degrade.jsonl 记一条 hook_deadline_exceeded，
    让 Stop 审计能把「trail 有记录但宿主没收到」降级为 computed_not_delivered，而非假绿 injected=True。
    与钩子自身 _log_degrade 同落点（引擎根/logs/kb_degrade.jsonl·MC_ROOT/脚本中心/知识联邦引擎）。"""
    try:
        if not MC_ROOT:
            return
        _log_dir = os.path.join(MC_ROOT, "脚本中心", "知识联邦引擎", "logs")
        os.makedirs(_log_dir, exist_ok=True)
        rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
               "event": "hook_deadline_exceeded",
               "detail": "adapter_delivery_failure child=%s rc=%s bytes=%d ms=%d" % (child, rc, nbytes, ms)}
        with open(os.path.join(_log_dir, "kb_degrade.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _build_child_env(extra_env: dict | None = None) -> dict:
    env = os.environ.copy()
    env.update(_dlz_env())
    env["BULUOTUO_MEMORY_CENTER"] = MC_ROOT
    env["BULUOTUO_SKILLS_DIR"] = BULUOTUO_SKILLS_DIR
    if extra_env:
        env.update(extra_env)
    return env


def _run_child(cmd: list[str], stdin_data: str, extra_env: dict | None = None, timeout: int = CHILD_TIMEOUT) -> tuple[int, str, str, int]:
    t0 = time.time()
    if not MC_ROOT:
        return 1, "", MC_ROOT_ERROR, 0
    env = _build_child_env(extra_env)
    try:
        p = subprocess.run(
            cmd,
            input=stdin_data,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
        ms = int((time.time() - t0) * 1000)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip(), ms
    except subprocess.TimeoutExpired:
        return 124, "", "timeout", int((time.time() - t0) * 1000)
    except Exception as exc:
        return 1, "", str(exc), int((time.time() - t0) * 1000)


# 2026-12-17 v1.53 命名腿移出 PreInvocation 阻塞墙：barrier 收集是 max(子进程)，
# 命名器不产出注入内容（stats 无 bytes）却能在 LS 冷调时把墙拉到 11s+，故改 detached + 台账认领。
_DETACH_KW = ({"creationflags": 0x00000008 | 0x00000200}
              if os.name == "nt" else {"start_new_session": True})
_TITLE_CONV_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _spawn_detached(cmd: list[str], stdin_data: str, extra_env: dict | None = None) -> tuple[int | None, str]:
    if not MC_ROOT:
        return None, "no-mc-root"
    try:
        p = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=_build_child_env(extra_env),
            **_DETACH_KW,
        )
    except Exception as exc:
        return None, f"spawn-err:{type(exc).__name__}"
    try:
        p.stdin.write(stdin_data.encode("utf-8"))
        p.stdin.close()
    except Exception as exc:
        return p.pid, f"stdin-err:{type(exc).__name__}"
    return p.pid, ""


def _drain_title_results() -> list[dict]:
    """上一轮 detached 命名器的结果台账：整目录改名认领，在写者只会重建目录不会抢文件。"""
    if not os.path.isdir(TITLE_RESULT_DIR):
        return []
    claim = TITLE_RESULT_DIR + ".claim"
    shutil.rmtree(claim, ignore_errors=True)
    try:
        os.replace(TITLE_RESULT_DIR, claim)
    except OSError:
        return []
    records = []
    try:
        for name in sorted(os.listdir(claim)):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(claim, name), "r", encoding="utf-8") as f:
                    rec = json.load(f)
            except Exception:
                continue
            if isinstance(rec, dict):
                records.append(rec)
    finally:
        shutil.rmtree(claim, ignore_errors=True)
    return records


def _extract_context_from_child_stdout(out: str) -> str:
    if not out:
        return ""
    if out.startswith("{"):
        try:
            obj = json.loads(out)
            hso = obj.get("hookSpecificOutput")
            if isinstance(hso, dict):
                return str(hso.get("additionalContext") or "").strip()
            return ""
        except Exception:
            pass
    return out


CRITICAL_PRE_HOOKS = ("doenglingz_inject_prompt", "rule_fragment_inject")
_DEFAULT_HOOK_ALERT_PREFIXES = (
    "[规则可见性·", "[配置守卫·", "[档位对账告警", "[落点真值守卫",
    "[doenglingz", "[tsl_", "[systemlog", "[系统日志", "[feeder]",
)
_STOP_ANOMALY_TOKENS = ("🔴", "Traceback", "FAIL", "告警", "拦截", "异常")


def _is_hook_alert(prompt: str) -> bool:
    """复用 hook_protocol.is_hook_alert 过滤告警续轮（加载失败走内置同源前缀回退）。"""
    if not prompt or not prompt.strip():
        return False
    try:
        if HOOK_PROTOCOL_PATH and os.path.isfile(HOOK_PROTOCOL_PATH):
            spec = importlib.util.spec_from_file_location("_agy_hook_protocol", HOOK_PROTOCOL_PATH)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                fn = getattr(mod, "is_hook_alert", None)
                if callable(fn):
                    return bool(fn(prompt))
    except Exception:
        pass
    return prompt.lstrip().startswith(_DEFAULT_HOOK_ALERT_PREFIXES)


def _append_jsonl_capped(path: str, record: dict, max_lines: int = 2000) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lock_path = path + ".lock"
        with open(lock_path, "a", encoding="utf-8") as lf:
            if fcntl:
                fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                lines: list[str] = []
                if os.path.isfile(path):
                    with open(path, "r", encoding="utf-8", errors="replace") as rf:
                        lines = [ln for ln in rf.read().splitlines() if ln.strip()]
                lines.append(json.dumps(record, ensure_ascii=False))
                if len(lines) > max_lines:
                    lines = lines[-max_lines:]
                with open(path, "w", encoding="utf-8") as wf:
                    wf.write("\n".join(lines) + "\n")
            finally:
                if fcntl:
                    fcntl.flock(lf, fcntl.LOCK_UN)
    except Exception:
        pass


def _is_stop_finding(rc: int, out: str, err: str) -> tuple[bool, str]:
    """绿灯静默、真红留痕（绝不对正常绿色输出或呈现格式发告警）。"""
    out_s = (out or "").strip()
    err_s = (err or "").strip()
    if rc != 0:
        detail = err_s or out_s or ("exit_code=%d" % rc)
        return True, detail[:300]
    if err_s:
        return True, err_s[:300]
    if out_s:
        has_token = any(tok in out_s for tok in _STOP_ANOMALY_TOKENS)
        has_red_word = bool(re.search(r"\bRED\b", out_s))
        if has_token or has_red_word:
            return True, out_s[:300]
    return False, ""


def _record_stop_finding(conv_id: str, child: str, rc: int, summary: str) -> None:
    ts_str = time.strftime("%Y-%m-%d %H:%M:%S")
    fid = hashlib.sha1(f"{ts_str}|{conv_id}|{child}|{rc}|{summary}".encode("utf-8")).hexdigest()[:12]
    _append_jsonl_capped(STOP_FINDINGS_PATH, {
        "fid": fid,
        "ts": ts_str,
        "epoch": int(time.time()),
        "conv": conv_id,
        "child": child,
        "rc": rc,
        "summary": summary,
    }, max_lines=500)


def _consume_unread_stop_findings(max_age_sec: int = 86400) -> str:
    """消费最近 24h 内未读 Stop 异常摘要；无异常返回空字符串。"""
    if not os.path.isfile(STOP_FINDINGS_PATH):
        return ""
    try:
        seen: list[str] = []
        if os.path.isfile(STOP_FINDINGS_CURSOR_PATH):
            with open(STOP_FINDINGS_CURSOR_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and isinstance(data.get("seen_fids"), list):
                    seen = [str(x) for x in data["seen_fids"]]
        seen_set = set(seen)
        now_ep = int(time.time())
        unread = []
        all_fids = []
        with open(STOP_FINDINGS_PATH, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    rec = json.loads(ln)
                except Exception:
                    continue
                fid = str(rec.get("fid") or "")
                if not fid:
                    continue
                all_fids.append(fid)
                ep = int(rec.get("epoch") or 0)
                if fid not in seen_set and (ep == 0 or now_ep - ep <= max_age_sec):
                    unread.append(rec)
        if not unread:
            return ""
        new_seen = (seen + [r["fid"] for r in unread])[-500:]
        os.makedirs(os.path.dirname(STOP_FINDINGS_CURSOR_PATH), exist_ok=True)
        with open(STOP_FINDINGS_CURSOR_PATH, "w", encoding="utf-8") as f:
            json.dump({"seen_fids": new_seen}, f, ensure_ascii=False)
        items = "；".join(
            f"{r.get('child')}(rc={r.get('rc')}): {str(r.get('summary') or '').replace(chr(10), ' ')[:80]}"
            for r in unread[-3:]
        )
        return f"⚠️ [Antigravity Stop 离线审计异常摘要（共 {len(unread)} 条）] {items}"
    except Exception:
        return ""


def handle_session_start(payload: dict) -> dict:
    msgs = []
    if os.path.exists(CROSSEND_HOOK):
        rc, out, err, ms = _run_child([sys.executable, CROSSEND_HOOK], "{}")
        if out:
            msgs.append(out)
        if err and "规则源缺失" in err:
            msgs.append(err)
        _append_log({"event": "SessionStart", "child": "crossend_guard", "rc": rc, "ms": ms, "bytes": len(out)})

    if not MC_ROOT:
        msgs.append(MC_ROOT_ERROR)
    else:
        missing = [p for p in SESSION_ANCHORS if not os.path.exists(p)]
        if missing:
            msgs.append("缺失五层记忆核心锚点：" + ", ".join(missing))

    stop_summary = _consume_unread_stop_findings()
    if stop_summary:
        msgs.append(stop_summary)

    if msgs:
        return {"injectSteps": [{"systemMessage": {"systemMessage": "\n".join(msgs)}}]}
    return {}


def _already_injected(conv_id: str, p_hash: str) -> bool:
    try:
        if os.path.isfile(PRE_STATE_PATH):
            with open(PRE_STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get(conv_id) == p_hash
    except Exception:
        pass
    return False


def _mark_injected(conv_id: str, p_hash: str) -> None:
    try:
        os.makedirs(os.path.dirname(PRE_STATE_PATH), exist_ok=True)
        data = {}
        if os.path.isfile(PRE_STATE_PATH):
            with open(PRE_STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        if len(data) > 300:
            data = {}
        data[conv_id] = p_hash
        with open(PRE_STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass


def handle_pre_invocation(payload: dict) -> dict:
    empty = {"injectSteps": [], "terminationBehavior": ""}
    inv_num = payload.get("invocationNum", 0)
    if inv_num not in (0, None):
        return empty
    prompt = (payload.get("lastUserInput") or "").strip()
    if not prompt:
        return empty

    conv_id = str(payload.get("conversationId") or os.environ.get("ANTIGRAVITY_CONVERSATION_ID") or "default")
    if _is_hook_alert(prompt):
        _append_log({"event": "PreInvocation", "conv": conv_id, "skipped": "hook_alert"})
        return empty
    if not MC_ROOT:
        _append_log({"event": "PreInvocation", "conv": conv_id, "error": "memory_center_missing"})
        return {"injectSteps": [{"systemMessage": {"systemMessage": MC_ROOT_ERROR}}],
                "terminationBehavior": ""}
    hash_src = f"{prompt}||{payload.get('initialNumSteps')}" if "initialNumSteps" in payload else prompt
    p_hash = hashlib.sha256(hash_src.encode("utf-8")).hexdigest()[:16]
    if _already_injected(conv_id, p_hash):
        return empty
    _mark_injected(conv_id, p_hash)

    child_stdin = json.dumps({"prompt": prompt, "session_id": conv_id}, ensure_ascii=False)
    runnable = [(name, cmd, env_extra) for name, cmd, env_extra in PRE_HOOKS if os.path.exists(cmd[1])]
    title_exists = os.path.exists(TITLE_NAMER)
    results_map: dict[str, tuple[int, str, str, int]] = {}

    # 并发执行只读注入器；命名器 detached 起跑（与注入腿并行，但不占 barrier）。
    max_workers = max(1, min(6, len(runnable)))
    title_pid, title_spawn_err = (None, "not-mounted")
    if title_exists:
        title_pid, title_spawn_err = _spawn_detached(
            [sys.executable, TITLE_NAMER],
            json.dumps(payload, ensure_ascii=False),
            extra_env={"ANTIGRAVITY_TITLE_RESULT_DIR": TITLE_RESULT_DIR,
                       "ANTIGRAVITY_TITLE_STATE": TITLE_STATE_PATH},
        )
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        fut_map = {
            pool.submit(_run_child, cmd, child_stdin, extra_env=env_extra): name
            for name, cmd, env_extra in runnable
        }
        for fut, name in fut_map.items():
            try:
                results_map[name] = fut.result()
            except Exception as exc:
                results_map[name] = (1, "", str(exc), 0)

    blocks = []
    stats = []
    degraded = []
    ok_cnt = 0
    for name, _cmd, _env_extra in runnable:
        rc, out, _err, ms = results_map.get(name, (1, "", "missing", 0))
        ctx = _extract_context_from_child_stdout(out)
        if rc == 0:
            ok_cnt += 1
        elif name in CRITICAL_PRE_HOOKS:
            degraded.append(name)
        if ctx:
            blocks.append(ctx)
        # 2026-12-14 根治（假绿）：知识钩子未交付（超时/空输出）→ 记 degrade，供 Stop 审计交叉核对
        if name == "kb_inject_prompt" and not ctx:
            _log_kb_delivery_failure(name, rc, len(ctx), ms)
        stats.append({"child": name, "rc": rc, "bytes": len(ctx), "ms": ms})

    if title_exists:
        if title_pid is not None:
            stats.append({"child": "antigravity_title_namer", "spawned": title_pid})
        elif title_spawn_err:
            stats.append({"child": "antigravity_title_namer", "rc": 1, "reason": title_spawn_err})
        # 只回显状态，⛔把标题文本写进日志（标题已住 agy_title_state.json，别造第二本账）
        for rec in _drain_title_results():
            stats.append({"child": "antigravity_title_namer", "rc": rec.get("rc"),
                          "ms": rec.get("ms"), "reason": rec.get("reason"),
                          "conv": rec.get("conv", "")})

    prompt_sha1 = hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:12]
    ts_str = time.strftime("%Y-%m-%d %H:%M:%S")
    bundle_id = hashlib.sha256(f"{conv_id}|{ts_str}|{prompt_sha1}".encode("utf-8")).hexdigest()[:12]
    _append_jsonl_capped(UPS_LEDGER_PATH, {
        "ts": ts_str,
        "version": "v1.5",
        "profile": "antigravity",
        "session_id": conv_id,
        "bundle_id": bundle_id,
        "prompt_sha1": prompt_sha1,
        "providers_total": len(PRE_HOOKS),
        "providers_ran": len(runnable),
        "providers_ok": ok_cnt,
        "critical_degraded": degraded,
    }, max_lines=2000)

    _append_log({"event": "PreInvocation", "conv": conv_id, "bundle_id": bundle_id, "stats": stats})
    deg_str = ",".join(degraded) if degraded else "none"
    header = (
        f"【UPS 元信息·⛔不进回复】bundle_id={bundle_id} | prompt_sha1={prompt_sha1} | "
        f"profile=antigravity | providers={ok_cnt}/{len(runnable)}/{len(PRE_HOOKS)} | critical_degraded={deg_str}"
    )
    parts = [header]
    if degraded:
        parts.append(f"⚠️ [Antigravity PreInvocation critical_degraded]: {','.join(degraded)}")
    stop_summary = _consume_unread_stop_findings()
    if stop_summary:
        parts.append(stop_summary)
    if not blocks and not degraded and not stop_summary:
        return empty
    parts.extend(blocks)
    merged = "\n\n".join(parts)
    return {"injectSteps": [{"systemMessage": {"systemMessage": merged}}], "terminationBehavior": ""}


def handle_post_tool_use(payload: dict) -> dict:
    """监听 read_file/view_file 读取 SKILL.md，转译为 Skill 事件腿触发 D3 自动升档。"""
    if not MC_ROOT:
        return {}
    tc = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else {}
    tname = str(tc.get("name") or payload.get("toolName") or "").lower()
    if tname not in ("read_file", "view_file"):
        return {}
    args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
    fpath = str(args.get("Path") or args.get("AbsolutePath") or args.get("path") or "")
    m = _SKILL_MD_RE.search(fpath)
    if not m or not os.path.exists(SKILL_PROMOTE_SCRIPT):
        return {}
    skill_name = m.group(1)
    conv_id = str(payload.get("conversationId") or os.environ.get("ANTIGRAVITY_CONVERSATION_ID") or "")
    if not conv_id:
        return {}
    # 节流（v1.2·2026-11-26）：仅读前35行以内（YAML frontmatter/头部元数据审计）不误判为 Skill 执行升 D3；
    # 全文读取或读取正文（>35行）才触发事件腿升档。
    end_line = args.get("EndLine") or args.get("end_line")
    if isinstance(end_line, int) and 0 < end_line <= 35:
        _append_log({"event": "PostToolUse", "conv": conv_id, "skill": skill_name, "skipped": "header_audit_only", "end_line": end_line})
        return {}
    promote_stdin = json.dumps({"sessionId": conv_id, "toolName": "Skill", "input": {"skill": skill_name}}, ensure_ascii=False)
    rc, out, _err, ms = _run_child([sys.executable, SKILL_PROMOTE_SCRIPT], promote_stdin, extra_env=None, timeout=5)
    _append_log({"event": "PostToolUse", "conv": conv_id, "skill": skill_name, "rc": rc, "bytes": len(out), "ms": ms})
    return {}


def _resolve_transcript_source(tp: str) -> str:
    if not tp:
        return ""
    parent = os.path.dirname(tp)
    full_tp = os.path.join(parent, "transcript_full.jsonl")
    if os.path.isfile(full_tp):
        return full_tp
    return tp if os.path.isfile(tp) else ""


def _coerce_text(val) -> str:
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        parts = []
        for item in val:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "\n".join(parts)
    return ""


def _strip_user_request_tags(text: str) -> str:
    s = text.strip()
    if s.startswith("<USER_REQUEST>") and s.endswith("</USER_REQUEST>"):
        return s[len("<USER_REQUEST>"):-len("</USER_REQUEST>")].strip()
    return text


def _extract_agy_message(obj: dict) -> tuple[str | None, str]:
    t = str(obj.get("type") or "").upper()
    role = str(obj.get("role") or "").lower()
    if t == "USER_INPUT" or role == "user":
        c = _coerce_text(obj.get("content")) or (
            json.dumps(obj.get("content"), ensure_ascii=False) if obj.get("content") else ""
        )
        c = _strip_user_request_tags(c)
        return ("user", c) if c.strip() else (None, "")
    if t == "PLANNER_RESPONSE" or role == "assistant":
        for k in ("content", "response", "text", "output"):
            s = _coerce_text(obj.get(k))
            if s.strip():
                return "assistant", s
        if isinstance(obj.get("message"), dict):
            ms = _coerce_text(obj["message"].get("content"))
            if ms.strip():
                return "assistant", ms
    return None, ""


def convert_transcript_to_cc(src_path: str, conv_id: str) -> tuple[str, int, str]:
    safe_cid = re.sub(r"[^A-Za-z0-9_-]", "_", conv_id or "unknown")[:80]
    os.makedirs(TRANSCRIPT_CACHE_DIR, exist_ok=True)
    dst_path = os.path.join(TRANSCRIPT_CACHE_DIR, f"{safe_cid}.jsonl")
    lock_path = dst_path + ".lock"

    records = []
    last_asst = ""
    with open(src_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            role, text = _extract_agy_message(obj)
            if role and text:
                rec = {"role": role, "content": text}
                ts_val = obj.get("created_at") or obj.get("timestamp") or obj.get("ts")
                if isinstance(ts_val, str) and ts_val.strip():
                    rec["created_at"] = ts_val.strip()
                records.append(rec)
                if role == "assistant":
                    last_asst = text
            if isinstance(obj.get("tool_calls"), list):
                for tc in obj["tool_calls"]:
                    if isinstance(tc, dict) and tc.get("name"):
                        args_val = tc.get("args") if "args" in tc else tc.get("arguments")
                        records.append({
                            "type": "function_call",
                            "name": str(tc["name"]),
                            "arguments": json.dumps(args_val, ensure_ascii=False)
                            if isinstance(args_val, (dict, list)) else str(args_val or "{}"),
                        })

    with open(lock_path, "a", encoding="utf-8") as lf:
        if fcntl:
            fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            with open(dst_path, "w", encoding="utf-8") as out_f:
                for rec in records:
                    out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        finally:
            if fcntl:
                fcntl.flock(lf, fcntl.LOCK_UN)
    return dst_path, len(records), last_asst


def handle_stop(payload: dict) -> dict:
    src_tp = _resolve_transcript_source(payload.get("transcriptPath") or "")
    conv_id = str(payload.get("conversationId") or os.environ.get("ANTIGRAVITY_CONVERSATION_ID") or "unknown")
    cc_path = ""
    rec_count = 0
    last_asst = ""
    if src_tp:
        try:
            cc_path, rec_count, last_asst = convert_transcript_to_cc(src_tp, conv_id)
        except Exception:
            cc_path, rec_count, last_asst = "", 0, ""
    if not last_asst:
        last_asst = _coerce_text(payload.get("lastAssistantMessage") or payload.get("last_assistant_message")).strip()
    if src_tp and rec_count == 0:
        _append_log({"event": "Stop", "conv": conv_id, "warn": "parsed_0_records", "src": src_tp})

    child_stdin_obj = {"transcript_path": cc_path, "session_id": conv_id}
    if last_asst:
        child_stdin_obj["last_assistant_message"] = last_asst
    child_stdin = json.dumps(child_stdin_obj, ensure_ascii=False)
    stats = []
    for name, cmd, env_extra in STOP_HOOKS:
        if not os.path.exists(cmd[1]):
            continue
        if name != "rule_three_layer_guard" and not (cc_path and rec_count > 0):
            continue
        rc, out, err, ms = _run_child(cmd, child_stdin, extra_env=env_extra)
        is_bad, summary = _is_stop_finding(rc, out, err)
        if is_bad:
            _record_stop_finding(conv_id, name, rc, summary)
        stats.append({"child": name, "rc": rc, "bytes": len(out), "ms": ms, "finding": is_bad})

    _append_log({"event": "Stop", "conv": conv_id, "has_transcript": bool(cc_path), "records": rec_count, "stats": stats})
    return {}


def _selftest() -> int:
    env_backup = {
        k: os.environ.get(k)
        for k in (
            "HOME", "USERPROFILE", "ANTIGRAVITY_CONFIG_DIR", "ANTIGRAVITY_HOME", "ANTIGRAVITY_CACHE_DIR",
            "DOENGLINGZ_CONFIG_DIR", "WORKBUDDY_CONFIG_DIR", "BULUOTUO_MEMORY_CENTER",
            "BULUOTUO_RUNTIME_PATHS", "BULUOTUO_SKILLS_DIR", "DONGLINGZ_SLICES_DIR",
            "SKILL_ROOTS_EXTRA", "DOENGLINGZ_SRC", "DOENGLINGZ_LEVEL_SRC",
            "TSL_VERIFY_CACHE", "TRANSCRIPT_EVENT_LOG", "UU_TARGET", "UU_STATE",
            "UU_HEARTBEAT", "HOOK_PROTOCOL_TEST",
        )
    }
    try:
        with tempfile.TemporaryDirectory() as td:
            mc = os.path.join(td, "MyVault")
            cfg = os.path.join(td, "agy-root")
            wrong_cfg = os.path.join(td, "wrong-root")
            cache = os.path.join(td, "cache")
            home = os.path.join(td, "home")
            for d in (mc, cfg, wrong_cfg, cache, home):
                os.makedirs(d, exist_ok=True)

            def put(path: str, text: str) -> None:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)

            # 包内布局没有作者侧脚本中心回退；自测必须把真实共享脚本拷进隔离 MC，
            # 否则 PRE_HOOKS 指向不存在的位置，源码目录能过、安装包布局必假红。
            pkg_root = ""
            if os.path.basename(os.path.dirname(_SELF_DIR)) == "antigravity":
                pkg_root = os.path.dirname(os.path.dirname(os.path.dirname(_SELF_DIR)))
            if pkg_root:
                for src_rel, dst_rel in (
                    ("references/scripts", "脚本中心"),
                    ("references/digital-twin/devtools", "数字分身/devtools"),
                    ("references/digital-twin/scripts", "数字分身/scripts"),
                ):
                    src_dir = os.path.join(pkg_root, src_rel)
                    if os.path.isdir(src_dir):
                        shutil.copytree(
                            src_dir, os.path.join(mc, dst_rel), dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
                        )

            # 最小 MC：只造适配器断言与子进程真正读取的夹具件。
            for rel in _CORE_ANCHOR_RELS:
                put(os.path.join(mc, rel), "# fixture\n")
            put(os.path.join(mc, "技能配置", "growth-box", "SKILL.md"),
                "---\nrequires_twin_on_duty: true\n---\n# growth-box fixture\n")
            put(os.path.join(mc, "数字分身", "童灵·人格规格书.md"),
                "# 童灵\n\n> 上岗身份声明全文：童灵上岗——我是你的数字分身\n")
            slices_dir = os.path.join(mc, "数字分身", "K2切片蒸馏", "slices")
            os.makedirs(slices_dir, exist_ok=True)
            put(os.path.join(slices_dir, "人格基座切片-童灵-端上纯净.md"),
                "# 童灵人格基座夹具\n")
            lvl_tpl = os.path.join(
                mc, "记忆蓝图", "04_系统文件设计", "数字分身设计哲学",
                "08-会话级L7验证清单-骨架模板.md",
            )
            put(lvl_tpl, "# L7 fixture\n\n`OUTPUT_LEVEL` 当前为 **`tree`**\n")
            put(os.path.join(cfg, "config", "rules", "doenglingz-core.md"), "# fixture\n")

            runtime_file = os.path.join(cfg, "doenglingz", "runtime_paths.json")
            runtime_data = {
                "archive_root": mc,
                "devtools": os.path.join(mc, "脚本中心"),
                "worklog": os.path.join(mc, "工作日志"),
                "twin": os.path.join(mc, "数字分身"),
                "blueprint": os.path.join(mc, "记忆蓝图"),
                "skills": os.path.join(mc, "技能配置"),
                "kb_engine": os.path.join(mc, "脚本中心", "知识联邦引擎"),
                "knowledge": os.path.join(mc, "知识库"),
                "k2_slices": os.path.join(mc, "数字分身", "K2切片蒸馏"),
                "custom_route": os.path.join(mc, "自定义层", "路由家族"),
                "twin_slices": slices_dir,
                "twin_spec": os.path.join(mc, "数字分身", "童灵·人格规格书.md"),
            }
            put(runtime_file, json.dumps(runtime_data, ensure_ascii=False, indent=2) + "\n")

            os.environ["HOME"] = home
            os.environ["USERPROFILE"] = home
            os.environ["DOENGLINGZ_CONFIG_DIR"] = cfg
            os.environ["ANTIGRAVITY_CONFIG_DIR"] = wrong_cfg
            os.environ["ANTIGRAVITY_CACHE_DIR"] = cache
            os.environ["WORKBUDDY_CONFIG_DIR"] = cfg
            os.environ.pop("BULUOTUO_MEMORY_CENTER", None)
            os.environ["BULUOTUO_RUNTIME_PATHS"] = runtime_file
            os.environ["DOENGLINGZ_SRC"] = "antigravity"
            os.environ["DOENGLINGZ_LEVEL_SRC"] = lvl_tpl
            os.environ["DONGLINGZ_SLICES_DIR"] = slices_dir
            os.environ["SKILL_ROOTS_EXTRA"] = os.path.join(mc, "技能配置")
            os.environ["TSL_VERIFY_CACHE"] = os.path.join(td, "tsl_cache")
            os.environ["TRANSCRIPT_EVENT_LOG"] = os.path.join(td, "tx_events.jsonl")
            os.environ["HOOK_PROTOCOL_TEST"] = "1"
            _configure_runtime()

            # 配置根优先级、MC 声明解析、派生路径与新增脚本候选。
            assert CFG_ROOT == cfg and AGY_CFG_DIR == os.path.join(cfg, "config")
            saved_dlz = os.environ.pop("DOENGLINGZ_CONFIG_DIR", None)
            saved_cfg = os.environ.pop("ANTIGRAVITY_CONFIG_DIR", None)
            os.environ["ANTIGRAVITY_HOME"] = wrong_cfg
            assert _config_root() == wrong_cfg
            if saved_dlz is not None:
                os.environ["DOENGLINGZ_CONFIG_DIR"] = saved_dlz
            if saved_cfg is not None:
                os.environ["ANTIGRAVITY_CONFIG_DIR"] = saved_cfg
            assert AGY_CACHE_DIR == cache
            assert MC_ROOT == mc and not MC_ROOT_ERROR
            assert CORE_ANCHORS and all(
                os.path.commonpath([p, mc]) == mc for p in CORE_ANCHORS
            )
            assert BULUOTUO_SKILLS_DIR == os.path.join(mc, "技能配置")
            sc_probe = os.path.join(mc, "脚本中心", "__agy_adapter_probe__.py")
            dev_probe = os.path.join(mc, "数字分身", "devtools", "__agy_adapter_probe__.py")
            sub_probe = os.path.join(mc, "脚本中心", "分身", "__agy_adapter_sub__.py")
            flat_probe = os.path.join(mc, "脚本中心", "__agy_adapter_sub__.py")
            put(sc_probe, "")
            put(dev_probe, "")
            put(sub_probe, "")
            put(flat_probe, "")
            assert _resolve_script("__agy_adapter_probe__.py") == sc_probe
            assert _resolve_script("__agy_adapter_sub__.py", "分身") == sub_probe
            os.unlink(sub_probe)
            assert _resolve_script("__agy_adapter_sub__.py", "分身") == flat_probe
            os.unlink(flat_probe)
            os.unlink(sc_probe)
            assert _resolve_script("__agy_adapter_probe__.py") == dev_probe

            # MC 四档来源优先级：直给根 > 显式声明 > CFG 声明 > 默认 .gemini 声明。
            direct_mc = os.path.join(td, "DirectVault")
            os.environ["BULUOTUO_MEMORY_CENTER"] = direct_mc
            assert _resolve_memory_center(cfg)[0] == direct_mc
            os.environ.pop("BULUOTUO_MEMORY_CENTER", None)

            explicit_mc = os.path.join(td, "ExplicitVault")
            explicit_file = os.path.join(td, "explicit-runtime.json")
            put(explicit_file, json.dumps({"archive_root": explicit_mc}) + "\n")
            saved_rp = os.environ.get("BULUOTUO_RUNTIME_PATHS")
            os.environ["BULUOTUO_RUNTIME_PATHS"] = explicit_file
            assert _resolve_memory_center(cfg)[0] == explicit_mc
            os.environ.pop("BULUOTUO_RUNTIME_PATHS", None)
            assert _resolve_memory_center(cfg)[0] == mc
            if saved_rp is not None:
                os.environ["BULUOTUO_RUNTIME_PATHS"] = saved_rp

            default_home = os.path.join(td, "default-home")
            default_mc = os.path.join(td, "DefaultVault")
            default_file = os.path.join(default_home, ".gemini", "doenglingz", "runtime_paths.json")
            put(default_file, json.dumps({"archive_root": default_mc}) + "\n")
            saved_rp = os.environ.pop("BULUOTUO_RUNTIME_PATHS", None)
            try:
                assert _resolve_memory_center(os.path.join(td, "empty-cfg"), home=default_home)[0] == default_mc
            finally:
                if saved_rp is not None:
                    os.environ["BULUOTUO_RUNTIME_PATHS"] = saved_rp

            # 无任何声明时必须显形缺失，且不猜作者路径。
            saved_rp = os.environ.pop("BULUOTUO_RUNTIME_PATHS", None)
            try:
                missing_root, missing_err = _resolve_memory_center(
                    os.path.join(td, "empty-cfg"), home=os.path.join(td, "empty-home")
                )
            finally:
                if saved_rp is not None:
                    os.environ["BULUOTUO_RUNTIME_PATHS"] = saved_rp
            assert missing_root == "" and "archive_root" in missing_err and "作者路径" in missing_err

            # 1. SessionStart
            s_res = handle_session_start({"conversationId": "t1", "workspacePaths": []})
            assert isinstance(s_res, dict)
            assert "未声明记忆中心" not in json.dumps(s_res, ensure_ascii=False)

            # 2. PreInvocation (hook_alert skip + invocationNum=0 ordering/bundle + invocationNum=1 skip + critical_degraded)
            alert_res = handle_pre_invocation({"conversationId": "t-alert", "invocationNum": 0, "lastUserInput": "[档位对账告警] test"})
            assert alert_res["injectSteps"] == [], "告警续轮应跳过 PreInvocation 注入"
            assert not os.path.isfile(UPS_LEDGER_PATH), "告警续轮不应写入 ups_aggregator_ledger"

            p_res = handle_pre_invocation({"conversationId": "t-pre-1", "invocationNum": 0, "lastUserInput": "帮我修改配置文件并核对行数"})
            assert "injectSteps" in p_res and len(p_res["injectSteps"]) == 1
            injected_text = p_res["injectSteps"][0]["systemMessage"]["systemMessage"]
            assert injected_text.startswith("【UPS 元信息·⛔不进回复】bundle_id="), "PreInvocation 应带 UPS bundle_id 头"
            assert "童灵·D1" in injected_text, "PreInvocation 应包含 doenglingz_inject_prompt D1 注入"
            if "位置" in injected_text or "检索" in injected_text:
                assert injected_text.index("童灵·D1") >= 0
            assert os.path.isfile(UPS_LEDGER_PATH), "应写入 ups_aggregator_ledger.jsonl"
            ledger_rows = [json.loads(x) for x in open(UPS_LEDGER_PATH, encoding="utf-8").read().splitlines() if x.strip()]
            assert any(r.get("session_id") == "t-pre-1" and r.get("bundle_id") for r in ledger_rows)
            p_skip = handle_pre_invocation({"conversationId": "t-pre-1", "invocationNum": 1, "lastUserInput": "帮我修改配置文件并核对行数"})
            assert p_skip["injectSteps"] == []

            # critical_degraded + Stop findings surfacing & cursor deduplication
            saved_pre_hooks = list(PRE_HOOKS)
            try:
                bad_script = os.path.join(td, "bad_critical.py")
                put(bad_script, "import sys\nsys.exit(2)\n")
                PRE_HOOKS[:] = [("rule_fragment_inject", [sys.executable, bad_script], {})]
                deg_res = handle_pre_invocation({"conversationId": "t-deg", "invocationNum": 0, "lastUserInput": "触发关键降级测试"})
                deg_text = deg_res["injectSteps"][0]["systemMessage"]["systemMessage"]
                assert "critical_degraded" in deg_text and "rule_fragment_inject" in deg_text
            finally:
                PRE_HOOKS[:] = saved_pre_hooks

            _record_stop_finding("t-stop-f", "doenglingz_guard", 1, "🔴 模拟守护异常")
            assert os.path.isfile(STOP_FINDINGS_PATH)
            s_find_1 = handle_session_start({"conversationId": "t-find-1", "workspacePaths": []})
            assert "Stop 离线审计异常摘要" in json.dumps(s_find_1, ensure_ascii=False)
            s_find_2 = handle_session_start({"conversationId": "t-find-2", "workspacePaths": []})
            assert "Stop 离线审计异常摘要" not in json.dumps(s_find_2, ensure_ascii=False), "同一异常不应重复刷屏"

            # 3. PostToolUse (reading requires_twin_on_duty skill promotes to D3)
            gb_skill = os.path.join(BULUOTUO_SKILLS_DIR, "growth-box", "SKILL.md")
            pt_neg = handle_post_tool_use({
                "conversationId": "t-post-neg",
                "toolCall": {"name": "read_file", "args": {"Path": gb_skill, "StartLine": 1, "EndLine": 25}},
            })
            assert pt_neg == {}
            inj_state = os.path.join(cfg, "doenglingz_inject_state.json")
            pre_txt = open(inj_state, encoding="utf-8").read() if os.path.isfile(inj_state) else ""
            assert "t-post-neg" not in pre_txt, "仅读前25行头部审计不应触发 D3 升档"

            pt_res = handle_post_tool_use({
                "conversationId": "t-post-1",
                "toolCall": {"name": "read_file", "args": {"Path": gb_skill}},
            })
            assert pt_res == {}
            assert os.path.isfile(inj_state), "PostToolUse 读 growth-box 应写入 inject_state"
            assert "skill_start:growth-box" in open(inj_state, encoding="utf-8").read()

            # 4. Transcript conversion + Stop routing (7 shared + 3 twin Stop hooks)
            tp = os.path.join(td, "transcript_full.jsonl")
            with open(tp, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "USER_INPUT", "content": "测试问题", "created_at": "2026-11-26T07:00:00Z"}, ensure_ascii=False) + "\n")
                f.write(json.dumps({"type": "PLANNER_RESPONSE", "content": "【童灵·D1 常驻模式（非全量，仅人格基底）】\n\n我在。\n\n回答\n\n【🕳️ 我的未知未知】\n适配器测试盲区", "created_at": "2026-11-26T07:00:05Z"}, ensure_ascii=False) + "\n")
            cc, n_rec, last_a = convert_transcript_to_cc(tp, "t-stop-1")
            assert os.path.isfile(cc) and n_rec == 2 and "适配器测试盲区" in last_a
            with open(cc, "r", encoding="utf-8") as f:
                lines = [json.loads(x) for x in f.read().splitlines() if x.strip()]
            assert len(lines) == 2 and lines[1]["role"] == "assistant" and lines[1].get("created_at") == "2026-11-26T07:00:05Z"

            uu_target = os.path.join(td, "悬置区.md")
            with open(uu_target, "w", encoding="utf-8") as f:
                f.write("# 悬置区\n\n---\n\n---\n\n## 三、被动诱捕状态\n")
            os.environ["UU_TARGET"] = uu_target
            os.environ["UU_STATE"] = os.path.join(td, "uu_state.json")
            os.environ["UU_HEARTBEAT"] = os.path.join(td, "uu_hb.json")
            stop_res = handle_stop({"conversationId": "t-stop-1", "transcriptPath": os.path.join(td, "transcript.jsonl")})
            assert stop_res == {}
            assert "适配器测试盲区" in open(uu_target, "r", encoding="utf-8").read()
            assert os.path.isfile(os.path.join(cfg, "doenglingz_guard_state_antigravity.json"))
            assert os.path.isfile(os.path.join(cfg, "doenglingz_level_declare_state.json"))

        print("antigravity_hook_adapter selftest OK (isolated runtime_paths + SessionStart + PreInvocation[concurrent/bundle/alert/degraded] + PostToolUse + Stop 11-hook chain[findings])")
        return 0
    finally:
        for k, v in env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        _configure_runtime()


def main() -> int:
    if "--selftest" in sys.argv or "--self-test" in sys.argv:
        return _selftest()

    mode = ""
    if "--session-start" in sys.argv:
        mode = "session-start"
    elif "--pre-invocation" in sys.argv:
        mode = "pre-invocation"
    elif "--post-tool-use" in sys.argv:
        mode = "post-tool-use"
    elif "--stop" in sys.argv:
        mode = "stop"

    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    try:
        if mode == "session-start":
            out = handle_session_start(payload)
        elif mode == "pre-invocation":
            out = handle_pre_invocation(payload)
        elif mode == "post-tool-use":
            out = handle_post_tool_use(payload)
        elif mode == "stop":
            out = handle_stop(payload)
        else:
            out = {}
    except Exception:
        out = {"injectSteps": [], "terminationBehavior": ""} if mode == "pre-invocation" else {}

    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
