#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hook_args_validity_guard.py — 钩子注册面**参数合法性 + 运行态可跑**双腿守卫。

═══ 为什么有这个件（2026-12-01·Qwen Work 端自曝事故）═══
上轮注册本端 14 个钩子时，**只写了 env + args，没验各件 CLI 是否真吃这些参数**：
  · `rule_three_layer_guard.py --src qwenwork` → 该件 argparse 无 `--src`
    ⇒ **argparse 硬拒 ⇒ rc=2 + stdout 空 ⇒ 铁律三层守卫每轮 Stop 都在崩**
    ⇒ 症状是「守卫哑火」而非报错（Stop 的 stderr 不进上下文 ⇒ 无人看见）
  · `tsl_closeout_guard.py` / `tsl_tree_hook.py` / `crossend_guard.py --src qwenwork`
    → 三件**无** `--src` 处理（argv 被忽略）⇒ 自造参数·装上≠跑通
病根 = 「装上 ≠ 生效」的同族病：**注册面写了什么 ≠ 宿主传得进去 ≠ 件真吃得下**。
本件把这条纪律变成**机械判据**，⛔不再靠人记。

═══ 两腿 ═══
腿A（静态·参数合法性）：逐条注册命令 ⇒ 取该件**真实接受的选项**为权威：
  ① argparse 件：跑 `--help` 取 usage 里的选项集；
  ② 手工读 argv 的件：源码含 `argv[1] == "--xxx"` ⇒ 该 flag 合法；
  ③ `parse_known_args` 件：设计上吞未知参数 ⇒ 报「设计性容忍」不判红。
腿B（运行态·真能跑）：用**合成载荷**（不指向真实 transcript ⇒ ⛔不污染端状态）
  实跑每条注册命令 ⇒ 判 rc 与 stderr：
  · stderr 含 `unrecognized arguments` / `usage:` / `Traceback` ⇒ 🔴 红（件哑火）
  · rc ≠ 0 且非该件设计内退出码 ⇒ 🟡 黄（显形，不猜）
  · 全部干净 ⇒ ✅ 绿

═══ 退出码 ═══
  0 = 绿（本端注册面全部参数合法且实跑无哑火）
  1 = 有红项（参数非法 / 件哑火）
  2 = 用法错

用法：
  hook_args_validity_guard.py                # 体检本端（默认 ~/.qwenworkcn/settings.json）
  hook_args_validity_guard.py --settings <路径>
  hook_args_validity_guard.py --all          # 顺带体检其他端（只报不改）
  hook_args_validity_guard.py --self-test    # 自测（负例夹具：造非法参数 ⇒ 必须报红）
  hook_args_validity_guard.py --json
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

__version__ = "v1.0"

# 已知端配置根（--all 时顺带体检；⛔只报不改·他端面归他端）
OTHER_ENDS = [
    ("WorkBuddy", "~/.workbuddy/settings.json"),
    ("Qoder CN", "~/.qoder-cn/settings.json"),
    ("Qoder Desktop", "~/.qoder/settings.json"),
    ("MiniMax Code", "~/.minimax/settings.json"),
    ("Trae CN", "~/.trae-cn/settings.json"),
    ("Antigravity", "~/.gemini/config/hooks.json"),
]

# 合成载荷（⛔不指真实 transcript ⇒ 不污染端状态）
SYNTH_PAYLOAD = {
    "Stop": {
        "hook_event_name": "Stop",
        "session_id": "hookargs-probe-synth",
        "transcript_path": "",      # 运行态腿运行时填合成 transcript
        "cwd": "/tmp",
        "last_assistant_message": "hook_args_validity_guard 合成探测载荷",
    },
    "UserPromptSubmit": {
        "hook_event_name": "UserPromptSubmit",
        "session_id": "hookargs-probe-synth",
        "transcript_path": "",
        "cwd": "/tmp",
        "prompt": "hook_args_validity_guard 合成探测载荷",
    },
    "SessionStart": {
        "hook_event_name": "SessionStart",
        "session_id": "hookargs-probe-synth",
        "transcript_path": "",
        "cwd": "/tmp",
        "source": "startup",
    },
}

RED, YELLOW, GREEN, CYAN, NC = "\033[0;31m", "\033[1;33m", "\033[0;32m", "\033[0;36m", "\033[0m"


def die(msg, code=1):
    print("🔴 %s" % msg)
    sys.exit(code)


def parse_settings(path):
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except Exception as e:  # noqa: BLE001
        return ("__PARSE_ERROR__", str(e)[:120])
    hooks = d.get("hooks")
    if not isinstance(hooks, dict):
        return ("__NO_HOOKS__", "")
    out = []
    for evt, groups in hooks.items():
        if not isinstance(groups, list):
            continue
        for g in groups:
            if not isinstance(g, dict):
                continue
            for h in (g.get("hooks") or []):
                if isinstance(h, dict) and isinstance(h.get("command"), str):
                    out.append((evt, h["command"]))
    return out


def script_of(cmd):
    for p in cmd.split():
        if p.endswith(".py") or p.endswith(".sh"):
            return p
    return ""


def flags_of(cmd):
    return [t.split("=")[0] for t in cmd.split() if t.startswith("--") and t != "--"]


def static_flags(path, _cache={}):
    """返回 (accepted:set|None, manual:set, tolerant:bool, src_text:str)"""
    if path in _cache:
        return _cache[path]
    manual = set()
    tolerant = False
    accepted = None
    src = ""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            src = f.read()
    except Exception:  # noqa: BLE001
        src = ""
    if src:
        manual = set(re.findall(r"""argv\[\d+\]\s*==\s*['"](--[\w-]+)['"]""", src))
        manual |= set(re.findall(r"""['"](--[\w-]+)['"]\s*in\s*(?:sys\.)?argv""", src))
        tolerant = "parse_known_args" in src
    if path.endswith(".py"):
        try:
            r = subprocess.run([sys.executable, path, "--help"],
                               capture_output=True, text=True, timeout=25)
            out = (r.stdout or "") + (r.stderr or "")
            if "usage:" in out:
                accepted = set(re.findall(r"(--[a-zA-Z][\w-]*)", out))
        except Exception:  # noqa: BLE001
            accepted = None
    _cache[path] = (accepted, manual, tolerant, src)
    return _cache[path]


def synth_transcript(tmpdir):
    p = os.path.join(tmpdir, "synth.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        f.write(json.dumps({
            "type": "assistant",
            "message": {"role": "assistant",
                        "content": [{"type": "text", "text": "合成探测回复（⛔非真实会话）"}]},
        }, ensure_ascii=False) + "\n")
    return p


def run_one(cmd, evt, payload, timeout=45):
    """实跑一条注册命令 ⇒ (rc, stderr_head, kind)"""
    try:
        r = subprocess.run(cmd, shell=True, input=payload,
                           capture_output=True, timeout=timeout,
                           text=True, errors="replace",
                           cwd=os.path.expanduser("~"))
        return r.returncode, (r.stderr or "")[:400], (r.stdout or "")[:120]
    except subprocess.TimeoutExpired:
        return -9, "TIMEOUT（%ds）" % timeout, ""
    except Exception as e:  # noqa: BLE001
        return -1, str(e)[:200], ""


def check_settings(path, label, run_runtime=True, verbose=True):
    rows = parse_settings(path)
    if rows is None:
        return {"label": label, "ok": None, "msg": "注册面文件不在位：%s" % path, "rows": []}
    if isinstance(rows, tuple):
        return {"label": label, "ok": False, "msg": "注册面不可用：%s" % rows[1], "rows": []}
    red, yellow = [], []
    detail = []
    tmpdir = tempfile.mkdtemp(prefix="hookargs_probe_")
    tp = synth_transcript(tmpdir)
    for evt, cmd in rows:
        sp = script_of(cmd)
        if not sp:
            continue
        flags = flags_of(cmd)
        accepted, manual, tolerant, src_text = static_flags(sp)
        unknown = []
        if flags and accepted is not None:
            unknown = [f for f in flags
                       if f not in accepted and f not in manual]
            if unknown and tolerant:
                # ⛔parse_known_args 件**设计上吞未知参数**（ups_aggregator v1.0.1：
                #   宿主按 `script EVENT --flag` 传参，用 parse_args 会整条抛 usage 退出）
                #   ⇒ 不判红，但显形标注「设计性容忍」——⛔不静默放过。
                detail.append((evt, os.path.basename(sp),
                               "🟡 设计性容忍未知参数 %s（parse_known_args·非哑火）" % unknown))
                unknown = []
                _tolerant_noted = True
        elif flags:
            # ⛔无 argparse 的件（手工读 argv）：判据＝**该 flag 是否出现在件源码里**
            #   出现 ⇒ 件认得它（是否真生效由运行态腿判哑火）
            #   不出现 ⇒ 传了也没用 = 无效参数 ⇒ 红（自造参数·装上≠跑通）
            missing = [f for f in flags
                       if f not in manual and ("%s" % f) not in src_text]
            if missing:
                unknown = missing
        if unknown:
            red.append((evt, os.path.basename(sp), "静态：未知参数 %s" % unknown))
            detail.append((evt, os.path.basename(sp), "🔴 静态未知参数 %s" % unknown))
            continue
        if run_runtime:
            payload = json.dumps(SYNTH_PAYLOAD.get(evt, SYNTH_PAYLOAD["Stop"]), ensure_ascii=False)
            payload = payload.replace('"transcript_path": ""', '"transcript_path": "%s"' % tp)
            rc, err, out = run_one(cmd, evt, payload)
            bad = ""
            if "unrecognized arguments" in err:
                bad = "运行态：argparse 硬拒（件哑火）"
            elif "Traceback (most recent call last)" in err:
                bad = "运行态：抛异常"
            elif "usage:" in err and "error:" in err:
                bad = "运行态：usage 错"
            elif rc == -9:
                bad = "运行态：超时"
            elif any(k in err for k in ("❌", "读不到", "未找到", "不存在", "Traceback")):
                # ⛔「件自己报❌」= 哑火（守卫没跑起来）⇒ 红·⛔不降级为黄
                #   （2026-12-01 自曝：doenglingz_guard.sh 因端声明缺失 rc=1，
                #    原判据只记黄 ⇒ 漏报·本条补上）
                bad = "运行态：件自报❌（哑火·未真正执行）"
            if bad:
                red.append((evt, os.path.basename(sp), bad))
                detail.append((evt, os.path.basename(sp), "🔴 " + bad))
                continue
            if rc != 0:
                yellow.append((evt, os.path.basename(sp), "运行态 rc=%d（显形·不猜）" % rc))
                detail.append((evt, os.path.basename(sp), "🟡 运行态 rc=%d" % rc))
                continue
        if not locals().get("_tolerant_noted"):
            detail.append((evt, os.path.basename(sp),
                           "✅ 参数合法%s" % ("（手工 argv 支持）" if flags and accepted is None else "")))
        _tolerant_noted = False
    return {"label": label, "ok": (not red), "red": red, "yellow": yellow,
            "detail": detail, "n": len(rows)}


def _proc_start_epoch(pid):
    """跨平台取进程启动时刻（epoch 秒）；取不到返回 None。
    macOS 无 `etimes` 关键字 ⇒ 先试 `etimes`（Linux），再试 `lstart`（macOS/BSD）。"""
    try:
        r = subprocess.run(["ps", "-p", str(pid), "-o", "etimes="],
                           capture_output=True, text=True, timeout=10)
        v = (r.stdout or "").strip()
        if r.returncode == 0 and v.isdigit() and int(v) > 0:
            import time as _t
            return _t.time() - int(v)
    except Exception:  # noqa: BLE001
        pass
    try:
        r = subprocess.run(["ps", "-p", str(pid), "-o", "lstart="],
                           capture_output=True, text=True, timeout=10)
        v = (r.stdout or "").strip()
        if r.returncode == 0 and v:
            import datetime as _dt
            for fmt in ("%a %b %d %H:%M:%S %Y", "%a %b %d %H:%M:%S"):
                try:
                    return _dt.datetime.strptime(v, fmt).timestamp()
                except ValueError:
                    continue
    except Exception:  # noqa: BLE001
        pass
    return None


def stale_registry_check(settings_path, label="本端"):
    """腿C·注册面**新鲜度**检测：宿主 worker 进程启动时间 vs settings.json mtime。

    病根（2026-12-01 实测）：bare worker 进程**启动时载入**钩子注册面，且 bare 路由
      **不热重载**（`reloadHooks` 只在桌面 App 的 watcher 里）⇒ 改 settings.json 后
      **当前会话仍在跑旧命令**（实测：worker 19:27 启动、settings.json 00:45 才改
      ⇒ 缓存注册面陈旧 5 小时 ⇒ 旧命令持续报错）。
    ⇒ 本腿把「改了配置但没生效」变成机械判据（⛔不等重启才发现）。
    """
    runs = os.path.expanduser("~/.qwenworkcn/logs/runs")
    if not os.path.isdir(runs) or not os.path.isfile(settings_path):
        return None
    newest, newest_mtime = None, 0
    for d in os.listdir(runs):
        mp = os.path.join(runs, d, "manifest.json")
        if not os.path.isfile(mp):
            continue
        mt = os.path.getmtime(mp)
        if mt > newest_mtime:
            newest_mtime, newest = mt, mp
    if not newest:
        return None
    try:
        import json as _json
        with open(newest, encoding="utf-8") as f:
            pid = _json.load(f).get("pid")
    except Exception:  # noqa: BLE001
        pid = None
    if not pid:
        return None
    started = _proc_start_epoch(pid)
    if not started:
        return None
    import time as _time
    changed = os.path.getmtime(settings_path)
    if changed <= started:
        return {"label": label, "stale": False,
                "detail": "注册面新鲜（settings.json 早于 worker 启动 %d s）" % int(started - changed)}
    return {"label": label, "stale": True,
            "detail": "🔴 注册面**未热重载**：settings.json 比 worker 启动晚 %d s"
                      "（pid=%s·bare 路由不重载⇒当前会话仍在跑旧命令·⛔改配置不即时生效）"
                      % (int(changed - started), pid)}


def main():
    ap = argparse.ArgumentParser(description="钩子注册面参数合法性 + 运行态可跑 双腿守卫")
    ap.add_argument("--settings", default=os.path.expanduser("~/.qwenworkcn/settings.json"))
    ap.add_argument("--all", action="store_true", help="顺带体检其他端（只报不改）")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-runtime", action="store_true", help="只跑静态腿（不实跑）")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    results = [check_settings(args.settings, "本端 Qwen Work", run_runtime=not args.no_runtime)]
    if args.all:
        for name, p in OTHER_ENDS:
            if os.path.expanduser(p) == args.settings:
                continue
            results.append(check_settings(os.path.expanduser(p), name, run_runtime=not args.no_runtime))

    if args.json:
        print(json.dumps([{k: v for k, v in r.items() if k != "detail"} for r in results],
                         ensure_ascii=False, indent=2, default=str))
        return 0 if all(r.get("ok") in (True, None) for r in results) else 1

    for r in results:
        if r["ok"] is None:
            print("%s[跳过] %s：%s%s" % (CYAN, r["label"], r["msg"], NC))
            continue
        print("%s=== %s（注册面 %d 条）===" % (CYAN, r["label"], r.get("n", 0)), NC)
        for evt, s, msg in r.get("detail", []):
            print("  %-10s %-34s %s" % (evt, s, msg))
        for evt, s, msg in r.get("red", []):
            print("  %s🔴 %-10s %-30s %s%s" % (RED, evt, s, msg, NC))
        for evt, s, msg in r.get("yellow", []):
            print("  %s🟡 %-10s %-30s %s%s" % (YELLOW, evt, s, msg, NC))
    nred = sum(len(r.get("red", [])) for r in results)
    nyel = sum(len(r.get("yellow", [])) for r in results)
    # 腿C·注册面新鲜度（陈旧 ⇒ 当前会话仍跑旧命令）
    stale = stale_registry_check(args.settings)
    if stale:
        print("  %s" % stale["detail"])
        if stale.get("stale"):
            print("  %s  ⇒ ⛔改 settings.json 不会即时生效：要么重启宿主，要么让**被调用的件**"
                  "接受旧参数（文件每次从盘上读⇒立即生效）%s" % (RED, NC))
    if nred:
        print("%s结论：🔴 %d 项红（注册面有哑火件/非法参数）%s" % (RED, nred, NC))
        return 1
    print("%s结论：✅ 本端注册面参数全合法且运行态无哑火（黄 %d 项已显形）%s" % (GREEN, nyel, NC))
    return 0


def self_test():
    """自测：① 合成非法参数注册面 ⇒ 必须报红 ② 干净注册面 ⇒ 必须不报红
    ⛔只跑静态腿（自测不实跑端钩子）"""
    checks = []

    def ck(name, cond):
        checks.append((name, bool(cond)))

    tmp = tempfile.mkdtemp(prefix="hookargs_selftest_")
    # 负例夹具：argparse 件 + 非法参数
    bad_script = os.path.join(tmp, "bad_guard.py")
    with open(bad_script, "w", encoding="utf-8") as f:
        f.write("import argparse\nap=argparse.ArgumentParser()\n"
                "ap.add_argument('--json',action='store_true')\n"
                "ap.parse_args()\n")
    bad_set = os.path.join(tmp, "settings_bad.json")
    with open(bad_set, "w", encoding="utf-8") as f:
        json.dump({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "python3 %s --src qwenwork" % bad_script}]}]}},
            f)
    r_bad = check_settings(bad_set, "负例", run_runtime=False)
    ck("负例：非法参数必须报红", r_bad["red"])

    # 负例夹具：手工 argv 支持件（--src 合法 ⇒ 不报红）
    man_script = os.path.join(tmp, "manual_guard.py")
    with open(man_script, "w", encoding="utf-8") as f:
        f.write("import sys\nif len(sys.argv)>1 and sys.argv[1]=='--src':\n    pass\n")
    man_set = os.path.join(tmp, "settings_manual.json")
    with open(man_set, "w", encoding="utf-8") as f:
        json.dump({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "python3 %s --src qwenwork" % man_script}]}]}},
            f)
    r_man = check_settings(man_set, "手工 argv", run_runtime=False)
    ck("正例：手工 argv 支持的 --src 不报红", not r_man["red"])

    # 负例夹具：parse_known_args 件（设计上吞未知参数 ⇒ 不报红）
    pka_script = os.path.join(tmp, "pka_guard.py")
    with open(pka_script, "w", encoding="utf-8") as f:
        f.write("import argparse\nap=argparse.ArgumentParser()\n"
                "ap.add_argument('--json',action='store_true')\n"
                "ap.parse_known_args()\n")
    pka_set = os.path.join(tmp, "settings_pka.json")
    with open(pka_set, "w", encoding="utf-8") as f:
        json.dump({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "python3 %s --hook-protocol=text" % pka_script}]}]}},
            f)
    r_pka = check_settings(pka_set, "parse_known_args", run_runtime=False)
    ck("正例：parse_known_args 件吞未知参数不报红", not r_pka["red"])

    # 负例夹具：注册面不可解析 ⇒ 必须报红（不静默跳过）
    bad_json = os.path.join(tmp, "settings_broken.json")
    with open(bad_json, "w", encoding="utf-8") as f:
        f.write("{ this is not json")
    r_broken = check_settings(bad_json, "坏 JSON", run_runtime=False)
    ck("负例：注册面不可解析必须报红（⛔不静默跳过）", r_broken["ok"] is False)

    # 正例：本端真注册面静态腿必须绿
    real = check_settings(os.path.expanduser("~/.qwenworkcn/settings.json"), "本端", run_runtime=False)
    ck("正例：本端真注册面静态腿全绿", real["ok"])

    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print("  %s %s%s" % ("✅" if ok else "❌", n, NC))
    if bad:
        print("%s自测：%d/%d 失败 ⇒ 判据无效，⛔不报绿%s" % (RED, len(bad), len(checks), NC))
        return 1
    print("%s自测：%d/%d 全绿 · MUT:OK%s" % (GREEN, len(checks), len(checks), NC))
    return 0


if __name__ == "__main__":
    sys.exit(main())
