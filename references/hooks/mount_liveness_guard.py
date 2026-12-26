#!/usr/bin/env python3
"""
mount_liveness_guard.py — 挂载活性闸（三明治裁决B·闸2·v1.4）

职责（08 §八·八"注册≠活"假绿型一的机械拦截）：
  对"注册面声明的守卫"做活性体检，输出三分类（对齐 position3 v1.9 _rc_semantics）：
    rc0=健康 / rc1+stderr异常特征=crash（🔴拦截级）/ rc1+stdout有产物=finding（🟡报告级）

两注册面（第三面 launchd 归 position3 判据⑤·不重复——Agent B 缺口①元层分工）：
  A. pre-commit 链：.git/hooks/pre-commit 中的守卫清单 → 逐个【实跑】（无状态·先例）
  B. 端 config 钩子：~/.zcode/cli/config.json 的钩子命令脚本 → 【存在性+可执行位+语法】
     （⛔不实跑有状态钩子：injector/guard 会写台账——诚实边界·语法面用 ast/bash -n）

元层闭环（Agent B 放行要求3）：本守卫以 launchd 作业身份（com.buluotuo.mount-liveness-daily）
  每日跑 → position3 判据⑤自动覆盖其活性 → 四闸纳入对账面·不改 position3 一行。

退出码：crash 类 >0 → exit 1（供 launchd last exit code 对账·Fail-Loud）；否则 0。

v1.1（2026-12-20·ZCode·钩子整份拒载实证）：面B 前置两查——
  B-0 容器形状：ZCode 只认 hooks.{enabled, events, timeoutMs, maxOutputBytes}，事件只能挂 hooks.events.<七事件>。
      实证：hooks 顶层多一个游离子键 Stop（CC 形态 hooks.<Event> 写错层）→ ZCode 判 Unrecognized key →
      整份配置拒载、38 条钩子零在跑 6 天；v1.0 逐个查脚本「存在且语法通过」＝全绿（只查登记项不查容器＝盲区）。
  B-1 装载器判词：~/.zcode/cli/log/zcode-<当日>.jsonl 里 config.file.invalid 出现在配置文件最后修改之后 → crash。
      带外检查是关键：配置被拒载时，挂在配置里的守卫（含 zcode_config_guard 自己）也跑不了，查不了这种死法。
v1.2（2026-12-20·ZCode·UPS 单出口聚合）：config 里挂了 `ups_aggregator.py --profile X` 时，十件 provider 不再出现在 config 里，
  面B 的「存在性+语法」体检会漏掉它们 ⇒ 从聚合器 <X>_PROVIDERS 名册反推脚本路径一并体检（只读源文件·⛔不 import）。
v1.3（2026-12-20·ZCode）：装载器判词的时间基准改用带时区的 fromtimestamp(ts, timezone.utc)——
      utcfromtimestamp 自 Python 3.12 弃用、本机 3.14 实跑告警；本件是钩子全死时的带外那道网，不能带一条「未来版本移除」的调用。
v1.4（2026-12-26·ZCode·Stop 单入口聚合）：config 里挂了 `stop_hook_aggregator.py --profile zcode` 时，十九件收尾成员同样
      不在 config 里显形 ⇒ 同一条名册反推腿一并体检（正则从 ups_aggregator 放宽到 ups|stop_hook 两种聚合器）。
      名册路径是 ~/ 开头的字面量，expanduser 后体检；挂的是别端 profile 或聚合器断链 → 空（不假绿）。
      同轮工具前段（PreToolUse）也收成 `pretool_aggregator.py` 一条（四道守卫在同一解释器里依次跑），同一条腿一并体检；
      它没有 --profile 参数，按 zcode 名册认。
"""
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass

import ast
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

__version__ = "v1.0"
REPO = Path(os.path.expanduser("[记忆共享中心]"))
PRE_COMMIT = REPO / ".git" / "hooks" / "pre-commit"
ZCODE_CONFIG = Path(os.path.expanduser("~/.zcode/cli/config.json"))
LEDGER = REPO / "开发工具" / "logs" / "mount_liveness.ledger.jsonl"
HEARTBEAT = REPO / "开发工具" / "logs" / "mount_liveness.heartbeat"
# 有状态钩子（实跑会写台账/状态——只做语法面，⛔不实跑）
ZCODE_HOOK_TOP_KEYS = {"enabled", "events", "timeoutMs", "maxOutputBytes"}
ZCODE_HOOK_EVENTS = {"SessionStart", "UserPromptSubmit", "PreToolUse", "PermissionRequest",
                     "PostToolUse", "PostToolUseFailure", "Stop"}
ZCODE_CLI_LOG_DIR = Path(os.path.expanduser("~/.zcode/cli/log"))
STATEFUL_HINTS = ("doenglingz_guard", "doenglingz_inject_prompt", "gate_runner",
                  "tsl_closeout", "level_declare", "append_log", "position3_notify")


def classify(rc: int, out: str) -> str:
    if rc == 0:
        return "✅healthy"
    if re.search(r"Traceback|unbound variable|not found|syntax error|No such file", out, re.I):
        return "🔴crash"
    return "🟡finding"


def extract_precommit_guards():
    """从 pre-commit 提取守卫清单 [(path, args, runner)]——对齐链内 GUARD= 赋值与调用形态。"""
    items = []
    try:
        text = PRE_COMMIT.read_text(encoding="utf-8")
    except Exception:
        return items
    # 抓 VAR="$HOME/.../xxx.py|.sh" 赋值
    for m in re.finditer(r'^(\w+)="\$HOME/(个人AI档案/[^"]+)"', text, re.M):
        items.append((m.group(2), m.group(1)))
    return items


def precommit_calls_map(text):
    """变量→(参数, 运行器) 映射：从调用行反查（python3 $VAR ARGS / bash $VAR / $PY $VAR verify）。"""
    calls = {}
    for m in re.finditer(r'^(?:env -u \S+ -u \S+ )?(?:bash|"\$PY"|python3) "?\$(\w+)"?\s*(.*)$', text, re.M):
        calls[m.group(1)] = m.group(2).strip()
    return calls


def check_precommit():
    """面A：pre-commit 链守卫实跑（无状态）。返回 [(name, rc, cls, head)]。"""
    results = []
    try:
        text = PRE_COMMIT.read_text(encoding="utf-8")
    except Exception:
        return results
    calls = precommit_calls_map(text)
    for var, rel in extract_precommit_guards():
        if var not in calls:
            continue  # 定义了但链上未调用（如 shadow_sleep_gate 刻意不进链）——不体检
        args = calls[var]
        p = REPO / rel
        if not p.exists():
            results.append((rel, 127, "🔴crash", "注册面声明但文件不存在"))
            continue
        if rel.endswith(".sh"):
            r = subprocess.run(["bash", str(p)] + args.split(), capture_output=True, text=True, timeout=60)
        else:
            r = subprocess.run([sys.executable, str(p)] + args.split(),
                               capture_output=True, text=True, timeout=60,
                               env={k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")})
        out = (r.stdout or "") + (r.stderr or "")
        name = rel
        if any(h in rel for h in STATEFUL_HINTS):
            # 有状态件跳过实跑——改做语法面（不在此分支，理论上不会进来）
            continue
        results.append((name, r.returncode, classify(r.returncode, out), out.strip().splitlines()[0][:70] if out.strip() else ""))
    return results


def _aggregator_providers(command):
    """v1.2：命令若挂了 `ups_aggregator.py --profile X`，返回 X 名册里的 provider 脚本路径（只读源文件·⛔不 import）。
    v1.4：也认 `stop_hook_aggregator.py --profile zcode`（名册同样是 <X>_PROVIDERS 块·路径为 ~/ 字面量）。"""
    m = re.search(r"([^\s'\";|&]*(?:ups|stop_hook|pretool)_aggregator\.py)", command or "")
    pm = re.search(r"--profile[= ](\w+)", command or "")
    # 工具前段聚合器（pretool_aggregator.py）只有 zcode 一个档位、不带 --profile 参数
    profile = pm.group(1) if pm else ("zcode" if (m and "pretool_aggregator.py" in m.group(1)) else None)
    if not (m and profile):
        return []
    block = "PROVIDERS" if profile == "workbuddy" else profile.upper() + "_PROVIDERS"
    try:
        text = open(os.path.expanduser(m.group(1)), encoding="utf-8", errors="replace").read()
        b = re.search(r"%s\s*=\s*\[(.*?)\n\]" % re.escape(block), text, re.S)
        if not b:
            return []
        return [os.path.expanduser(p) for p in re.findall(r"""["']([^"']+\.py)["']""", b.group(1))]
    except Exception:
        return []


def _commands(o):
    """遍历 config，收集含聚合器（ups_aggregator.py / stop_hook_aggregator.py）的命令串。"""
    out = []
    if isinstance(o, dict):
        for v in o.values():
            out.extend(_commands(v))
    elif isinstance(o, list):
        for v in o:
            out.extend(_commands(v))
    elif isinstance(o, str) and ("ups_aggregator.py" in o or "stop_hook_aggregator.py" in o or "pretool_aggregator.py" in o):
        out.append(o)
    return out


def _zcode_loader_rejections(log_text, since_iso):
    """B-1：ZCode CLI 日志里，配置最后修改之后仍出现的 config.file.invalid（装载器自己的判词）。"""
    rows, n, msgs = [], 0, set()
    for line in log_text.splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("event") != "config.file.invalid":
            continue
        if str(r.get("timestamp", "")) < since_iso:
            continue
        n += 1
        msgs.add(str((r.get("context") or {}).get("diagnosticMessage", ""))[:80])
    if n:
        msg = "；".join(sorted(msgs))[:90]
        rows.append(("ZCode 装载器拒载 config.json", 1, "🔴crash", f"配置最后修改后仍拒载 {n} 次：{msg}"))
    return rows


def _zcode_config_shape(cfg, log_text=None, since_iso=None):
    """B-0/B-1：ZCode 装载器视角。没配钩子时只做 B-1（拒载记录与有没有配钩子无关）。"""
    rows = []
    hooks = cfg.get("hooks")
    if isinstance(hooks, dict):
        for k in sorted(x for x in hooks if x not in ZCODE_HOOK_TOP_KEYS):
            rows.append((f"config.json hooks.{k}", 1, "🔴crash",
                         "ZCode 不认 hooks 下这一层（事件只能挂 hooks.events.<Event>）→ 整份配置拒载、全部钩子不跑"))
        ev = hooks.get("events")
        if ev is not None and not isinstance(ev, dict):
            rows.append(("config.json hooks.events", 1, "🔴crash", "events 必须是对象"))
        elif isinstance(ev, dict):
            for e in sorted(x for x in ev if x not in ZCODE_HOOK_EVENTS):
                rows.append((f"config.json hooks.events.{e}", 1, "🔴crash", "ZCode 不支持的事件名（七事件之外）"))
    try:
        if log_text is None:
            p = ZCODE_CLI_LOG_DIR / f"zcode-{datetime.now().strftime('%Y-%m-%d')}.jsonl"
            log_text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        if since_iso is None:
            since_iso = datetime.fromtimestamp(ZCODE_CONFIG.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        rows.extend(_zcode_loader_rejections(log_text, since_iso))
    except Exception as e:
        rows.append(("ZCode 装载器日志读取", 1, "🟡finding", str(e)[:70]))
    return rows


def check_zcode_hooks():
    """面B：先问装载器收不收（容器形状＋拒载记录），再查钩子脚本存在性+可执行位+语法（不实跑有状态件）。"""
    results = []
    try:
        cfg = json.loads(ZCODE_CONFIG.read_text(encoding="utf-8"))
    except Exception as e:
        return [("config.json解析", 1, "🔴crash", str(e)[:70])]
    results.extend(_zcode_config_shape(cfg))
    scripts = set()
    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and (".py" in o or ".sh" in o):
            for m in re.finditer(r'[/~][^\s"\']*?\.(?:py|sh)', o):
                scripts.add(os.path.expanduser(m.group(0)))
    walk(cfg)
    # v1.2：聚合器名册里的 provider 不在 config 里显形，补进体检集合（缺件在循环里按 127 报）
    for c in _commands(cfg):
        for p in _aggregator_providers(c):
            scripts.add(p)
    for s in sorted(scripts):
        rel = s.replace(str(REPO) + "/", "") if s.startswith(str(REPO)) else s
        if not os.path.exists(s):
            results.append((rel, 127, "🔴crash", "config声明但文件不存在"))
            continue
        if s.endswith(".py"):
            try:
                ast.parse(open(s, encoding="utf-8").read())
                results.append((rel, 0, "✅语法", ""))
            except SyntaxError as e:
                results.append((rel, 1, "🔴crash", f"syntax L{e.lineno}: {e.msg[:50]}"))
        elif s.endswith(".sh"):
            r = subprocess.run(["bash", "-n", s], capture_output=True, text=True)
            results.append((rel, r.returncode, "✅语法" if r.returncode == 0 else "🔴crash",
                            (r.stderr or "").strip()[:70]))
    return results


def run_check():
    rows = check_precommit() + check_zcode_hooks()
    crashes = [r for r in rows if r[2] == "🔴crash"]
    findings = [r for r in rows if r[2] == "🟡finding"]
    healthy = len(rows) - len(crashes) - len(findings)
    ts = datetime.now().isoformat(timespec="seconds")
    try:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            for name, rc, cls, head in rows:
                f.write(json.dumps({"ts": ts, "item": name, "rc": rc, "class": cls, "head": head},
                                   ensure_ascii=False) + "\n")
        HEARTBEAT.write_text(json.dumps({"ts": ts, "checked": len(rows), "crashes": len(crashes)},
                                        ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    print(f"[mount-liveness] 体检 {len(rows)} 项：健康/语法 {healthy} · finding {len(findings)} · crash {len(crashes)}")
    for name, rc, cls, head in crashes:
        print(f"  {cls} rc={rc} {name} — {head}")
    for name, rc, cls, head in findings:
        print(f"  {cls} rc={rc} {name} — {head}")
    if crashes:
        print("修法：crash 项按 head 定位（unbound/缺失/语法）——还原 HEAD 已知好形态或修复后复跑。")
        return 1
    return 0


def refresh_manifest():
    """闸4本端最小闭环（12-端适配协议§〇"到货回执"）：部署面快照 manifest。
    作者侧无"包版本"——package_version 用 git HEAD 短哈希（诚实锚）。
    落点=协议格式 <配置根>/doenglingz/installed_manifest.json → ~/.zcode/doenglingz/。
    产出来源=闸2体检的注册面清单（机械可再生·非手工维护——D-F1 派生数据纪律）。"""
    import hashlib
    try:
        head = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"],
                              cwd=REPO, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        head = "unavailable"
    comps = []
    seen = set()
    for name, rc, cls, head_txt in (check_precommit() + check_zcode_hooks()):
        p = REPO / name if not os.path.isabs(name) else Path(name)
        if str(p) in seen:
            continue
        seen.add(str(p))
        try:
            sha = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
        except Exception:
            sha = "ERR"
        comps.append({"name": os.path.basename(str(p)), "path": str(p), "sha12": sha,
                      "state": cls})
    out_dir = Path(os.path.expanduser("~/.zcode/doenglingz"))
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"generated_at": datetime.now().isoformat(timespec="seconds"),
                "package_version": f"author-side@{head}",
                "component_count": len(comps), "components": comps}
    out = out_dir / "installed_manifest.json"
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return out, len(comps)


def run_self_test():
    """夹具：好脚本+坏脚本（unbound）判类验证。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        good = Path(td) / "good.py"; good.write_text("print('ok')\n", encoding="utf-8")
        bad = Path(td) / "bad.sh"; bad.write_text("#!/bin/bash\nset -u\necho \"$UNBOUND_VAR_XYZ\"\n", encoding="utf-8")
        r1 = subprocess.run([sys.executable, str(good)], capture_output=True, text=True)
        r2 = subprocess.run(["bash", str(bad)], capture_output=True, text=True)
        c1 = classify(r1.returncode, r1.stdout + r1.stderr)
        c2 = classify(r2.returncode, r2.stdout + r2.stderr)
        ok = c1 == "✅healthy" and c2 == "🔴crash"
        # v1.2 夹具：聚合器名册反推（正例·负例）
        agg = Path(td) / "ups_aggregator.py"
        agg.write_text("ZCODE_PROVIDERS = [\n    (\"a\", \"%s\", 10, 5),\n]\nQODERDESKTOP_PROVIDERS = [\n]\n" % good, encoding="utf-8")
        t1 = _aggregator_providers("python3 %s UserPromptSubmit --profile zcode --hook-protocol=json" % agg) == [str(good)]
        t2 = _aggregator_providers("python3 %s UserPromptSubmit --profile qodercn" % agg) == []
        t3 = _aggregator_providers("python3 /nonexistent/ups_aggregator.py UserPromptSubmit --profile zcode") == []
        # v1.4 夹具：收尾聚合器名册反推（正例·断链负例·config 遍历能收到它）
        sagg = Path(td) / "stop_hook_aggregator.py"
        sagg.write_text('ZCODE_PROVIDERS = [\n    ("%s", ("--src", "zcode"), "g", {}),\n]\n' % good, encoding="utf-8")
        scmd = "python3 %s --profile zcode" % sagg
        t8 = _aggregator_providers(scmd) == [str(good)]
        t9 = _aggregator_providers("python3 /nonexistent/stop_hook_aggregator.py --profile zcode") == []
        t10 = _commands({"events": {"Stop": [{"hooks": [{"command": scmd}]}]}}) == [scmd]
        # v1.4 夹具：工具前段聚合器（无 --profile·默认 zcode 名册）
        pagg = Path(td) / "pretool_aggregator.py"
        pagg.write_text('ZCODE_PROVIDERS = [\n    ("%s", ("--hook",), "Edit", {}),\n]\n' % good, encoding="utf-8")
        t11 = _aggregator_providers("python3 %s" % pagg) == [str(good)]
        t12 = _commands({"events": {"PreToolUse": [{"hooks": [{"command": "python3 %s" % pagg}]}]}}) == ["python3 %s" % pagg]
        for name, passed in (("名册·zcode 反推一件", t1), ("名册·无此 profile 块为空", t2), ("名册·聚合器断链为空", t3),
                             ("收尾名册·反推一件", t8), ("收尾名册·断链为空", t9), ("收尾聚合器·config 遍历收到", t10),
                             ("工具前名册·无 profile 也认 zcode 块", t11), ("工具前聚合器·config 遍历收到", t12)):
            print(f"{'✅' if passed else '❌'} [mount-liveness·自检] {name}")
            ok = ok and passed
        print(f"{'✅' if ok else '❌'} [mount-liveness·自检] good={c1} bad={c2}（期待 ✅/🔴）")
        # v1.1 夹具：容器形状三例＋拒载记录两例
        good_cfg = {"hooks": {"enabled": True, "events": {"Stop": [{"hooks": [{"type": "command", "command": "python3 /bin/false.py"}]}]}}}
        stray_cfg = {"hooks": {"enabled": True, "events": {"Stop": []}, "Stop": [{"hooks": [{"type": "command", "command": "python3 /bin/false.py"}]}]}}
        badev_cfg = {"hooks": {"enabled": True, "events": {"Notification": []}}}
        rej = json.dumps({"timestamp": "2026-12-20T04:16:18.997Z", "event": "config.file.invalid", "context": {"diagnosticMessage": "hooks: Unrecognized key: \"Stop\""}})
        t3 = _zcode_config_shape(good_cfg, log_text="") == []
        t4 = [r[0] for r in _zcode_config_shape(stray_cfg, log_text="")] == ["config.json hooks.Stop"]
        t5 = [r[2] for r in _zcode_config_shape(badev_cfg, log_text="")] == ["🔴crash"]
        t6 = _zcode_config_shape(good_cfg, log_text=rej, since_iso="2026-12-20T04:30:00Z") == []   # 拒载早于修复：不报
        t7 = [r[2] for r in _zcode_config_shape(good_cfg, log_text=rej, since_iso="2026-12-20T04:00:00Z")] == ["🔴crash"]  # 修后仍拒载：必红
        for name, passed in (("形状·合规", t3), ("形状·游离子键", t4), ("形状·非法事件名", t5), ("判词·修复前不报", t6), ("判词·修后仍拒载必红", t7)):
            print(f"{'✅' if passed else '❌'} [mount-liveness·自检] {name}")
            ok = ok and passed
        return 0 if ok else 1


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if mode == "--self-test":
        return run_self_test()
    rc = run_check()
    try:
        out, n = refresh_manifest()
        print(f"[mount-liveness] 到货回执已刷新: {out}（{n} 组件·闸4本端快照）")
    except Exception as e:
        print(f"⚠️ [mount-liveness] manifest 刷新失败（不影响体检判定）: {e}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
