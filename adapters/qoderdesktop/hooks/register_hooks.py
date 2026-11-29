#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""register_hooks.py — Qoder Desktop 端 settings.json hooks 单点写入 / 读回验证。

为什么存在（而不是走安装器标准分支）：
  本端实挂命令体带 env+args（--src / --hook-protocol / KB_HOST / CARD_GUARD_HOST / WORKBUDDY_CONFIG_DIR），
  而 install_scripts._hook_command() 只拼「解释器 + 路径」，参数面唯一能带的是 env，
  且 DOENGLINGZ_SRC 全包只有 2 件读 ⇒ 标准分支装机时分身守卫按 _SRC 默认 qodercn 回落他端配置根
  ＝「签名串端」同型（2026-09-09 用户红线）。故 capability.yaml 声明 hooks_registration: setup，
  安装器 ③ 跳过，注册面由本件单点写（⛔双写点）。

单一数据源：
  名单只认 `adapters/qoderdesktop/capability.yaml` 的 `hooks_surface.delivered`
  （event / script / src / loc / matcher / env / args 逐行消费）。
  ⛔不在 bash 或本文件里另抄一份 ENTRIES——两份名单=双本账必漂移（minimaxcode 硬编码形态是反例）。

命令形态取**本端实盘已验证**写法（`env K=V python3 <path>`，本端 settings.json 现存条目即此形，
  且实挂命令体里有管道 ⇒ 本端 hook 经 shell 执行），另按 E2E⑤ 补 `BULUOTUO_RUNTIME_PATHS`：
  hooks 副本无同邻声明 json，声明唯一住所=<配置根>/doenglingz/runtime_paths.json，走解析链第 1 档 env 注入。

用法：register_hooks.py <pkg> <cfg_root> <mc> <capability.yaml> <plan|apply|check>
  plan  = 只打印将写入的命令，零写入（dry-run）
  apply = 备份 → 合并写 → 原子替换（UPS provider 旧直挂按 capability 迁移，其余只增不删；⛔不动 hooks 之外的任何键）
  check = 只读回验（声明面=期望集），stdout 一行摘要，缺失则 exit 1
"""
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
import shutil
import sys
import time

MODES = ("plan", "apply", "check")


def die(msg, code=1):
    print("🔴 %s" % msg)
    sys.exit(code)


def load_rows(pkg, cap_path, mc):
    sys.path.insert(0, pkg)
    try:
        import install_scripts as I
    except Exception as e:  # noqa: BLE001
        die("无法导入包内 install_scripts（%s）——名单解析依赖包内唯一 YAML 读取器，⛔不自行猜名单" % e)
    cap = I.load_capability(cap_path, mc) or {}
    rows = (cap.get("hooks_surface") or {}).get("delivered") or []
    if not rows:
        die("capability.yaml 的 hooks_surface.delivered 为空——声明面空=无法注册（⛔不落空壳）")
    bad = [r for r in rows if not isinstance(r, dict)]
    if bad:
        # 2026-10-06 家族病：行内 dict 在无 PyYAML 环境降级成 str ⇒ 下游 .get 直接崩或静默少注册
        die("delivered 有 %d 行未解析成 dict（解析器降级·声明面形态问题）：%s"
            % (len(bad), " | ".join(str(x)[:80] for x in bad[:2])))
    return rows, cap


def resolve_script(cfg, mc, name, loc):
    """路径择优：① 装机器 <cfg>/hooks/<loc>/<name>（② 部署件）② <cfg>/hooks/<name>
    ③ 记忆中心 <mc>/脚本中心/**/<name>（归拢面）④ <mc>/**/<name>。⛔不猜、找不到就报。"""
    cands = []
    if loc:
        cands.append(os.path.join(cfg, "hooks", loc, name))
    cands.append(os.path.join(cfg, "hooks", name))
    for c in cands:
        if os.path.isfile(c):
            return c, "hooks副本"
    roots = [os.path.join(mc, "脚本中心"), mc] if mc else []
    for root in roots:
        if not os.path.isdir(root):
            continue
        hits = sorted(glob.glob(os.path.join(root, "**", name), recursive=True))
        if hits:
            return hits[0], "记忆中心"
    return None, ""


def build_command(cfg, path, row, interp):
    parts = ['BULUOTUO_RUNTIME_PATHS="%s"' % os.path.join(cfg, "doenglingz", "runtime_paths.json")]
    env = (row.get("env") or "").replace("<CFG>", cfg).strip()
    if env:
        parts.append("env %s" % env)
    parts.append('%s "%s"' % (interp, path))
    args = (row.get("args") or "").strip()
    if args:
        parts.append(args)
    return " ".join(parts)


def existing_commands(hooks, event):
    out = []
    for grp in (hooks.get(event) or []):
        if not isinstance(grp, dict):
            continue
        for h in (grp.get("hooks") or []):
            if isinstance(h, dict) and isinstance(h.get("command"), str):
                out.append(h["command"])
    return out


def stale_ups_commands(hooks, cap):
    ups = (cap.get("hooks_surface") or {}).get("ups") or {}
    names = ups.get("remove_providers") or []
    if not ups.get("entry") or not names:
        return []
    stale = []
    for grp in hooks.get("UserPromptSubmit") or []:
        if not isinstance(grp, dict):
            continue
        for h in grp.get("hooks") or []:
            if not isinstance(h, dict):
                continue
            cmd = h.get("command", "")
            if any(name in cmd for name in names):
                stale.append(cmd)
    return stale


def append_group(hooks, event, matcher, cmd):
    grp = {"hooks": [{"type": "command", "command": cmd}]}
    if matcher:
        grp["matcher"] = matcher
    hooks.setdefault(event, [])
    # 同 event+matcher 的组内追加，避免把同一 matcher 劈成多组（形态漂移=下次读回更难判）
    for g in hooks[event]:
        if isinstance(g, dict) and (g.get("matcher") or "") == (matcher or ""):
            g["hooks"] = (g.get("hooks") or []) + [{"type": "command", "command": cmd}]
            return
    hooks[event].append(grp)


def main():
    if len(sys.argv) != 6 or sys.argv[5] not in MODES:
        print("用法：register_hooks.py <pkg> <cfg_root> <mc> <capability.yaml> <%s>" % "|".join(MODES))
        sys.exit(2)
    pkg, cfg, mc, cap_path, mode = sys.argv[1:6]
    cfg = os.path.expanduser(cfg)
    mc = os.path.expanduser(mc) if mc else ""
    rows, cap = load_rows(pkg, cap_path, mc)
    interp = "python" if os.name == "nt" else "python3"
    settings = os.path.join(cfg, "settings.json")

    data, hooks = {}, {}
    if os.path.isfile(settings):
        try:
            with open(settings, encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:  # noqa: BLE001
            die("settings.json 存在但不可解析（%s）——⛔不猜、不覆盖用户文件，请人工修复后重跑" % e)
        if not isinstance(data, dict):
            die("settings.json 顶层不是对象——形态异常，⛔不动用户文件")
        hooks = data.get("hooks")
        if not isinstance(hooks, dict):
            hooks = {}
    stale = stale_ups_commands(hooks, cap)

    plan, notfound = [], []
    for row in rows:
        name = row.get("script") or ""
        event = row.get("event") or ""
        if not name or not event:
            notfound.append("(缺 script/event 的声明行) %s" % json.dumps(row, ensure_ascii=False)[:70])
            continue
        path, _via = resolve_script(cfg, mc, name, row.get("loc") or "")
        if not path:
            notfound.append("%s(%s)：hooks/ 与记忆中心均不可达" % (name, event))
            continue
        row_interp = interp
        if name.lower().endswith(".sh"):
            ps1 = os.path.splitext(path)[0] + ".ps1"
            if os.name == "nt" and os.path.isfile(ps1):
                path = ps1
                row_interp = "powershell -NoProfile -ExecutionPolicy Bypass -File"
            else:
                row_interp = "bash"
        elif name.lower().endswith(".ps1"):
            row_interp = "powershell -NoProfile -ExecutionPolicy Bypass -File"
        cmd = build_command(cfg, path.replace("\\", "/"), row, row_interp)
        dup = any(os.path.basename(path) in c for c in existing_commands(hooks, event))
        plan.append((event, row.get("matcher") or "", cmd, name, dup))

    if mode == "plan":
        for ev, mt, cmd, name, dup in plan:
            print("  [%s] %s%s%s" % (ev, ("matcher=%s " % mt) if mt else "", name, "（已在注册面·跳过）" if dup else ""))
            print("        %s" % cmd)
        print("  plan：%d 条声明 · %d 条已在注册面 · 不可达 %d · UPS 旧直挂待移除 %d"
              % (len(plan), sum(1 for p in plan if p[4]), len(notfound), len(stale)))
        if stale:
            print("  !! UserPromptSubmit 旧 provider 直挂将被移除，UPS 单入口保留：%d 条" % len(stale))
        if notfound:
            print("  !! 不可达（应报缺陷或先跑安装器 ② 部署）：%s" % "; ".join(notfound[:6]))
        return 0

    if mode == "check":
        miss = []
        for ev, mt, cmd, name, dup in plan:
            if not dup:
                miss.append("%s(%s)" % (name, ev))
        tot = len(rows)
        if stale:
            miss.append("UserPromptSubmit 旧 provider 直挂残留 %d 条（应为 UPS 单入口）" % len(stale))
        if notfound:
            miss += notfound
        if miss:
            print("hooks 读回：%d/%d 在位，缺 %d → %s" % (tot - len(miss), tot, len(miss), "; ".join(miss[:8])))
            return 1
        print("hooks 读回：%d/%d 声明条目全部在注册面（settings.json 已核）" % (tot, tot))
        return 0

    # apply
    todo = [(ev, mt, cmd) for ev, mt, cmd, _n, dup in plan if not dup]
    skipped = len(plan) - len(todo)
    if notfound:
        print("🔴 %d 条声明件不可达——⛔不写残缺名单（少件注册=装残却喊绿）：%s"
              % (len(notfound), "; ".join(notfound[:8])))
        return 1
    if stale:
        ups = (cap.get("hooks_surface") or {}).get("ups") or {}
        names = ups.get("remove_providers") or []
        for grp in hooks.get("UserPromptSubmit") or []:
            if not isinstance(grp, dict):
                continue
            grp["hooks"] = [h for h in (grp.get("hooks") or [])
                            if not (isinstance(h, dict)
                                    and any(name in h.get("command", "") for name in names))]
        hooks["UserPromptSubmit"] = [g for g in (hooks.get("UserPromptSubmit") or [])
                                     if isinstance(g, dict) and g.get("hooks")]
    if todo or stale:
        for ev, mt, cmd in todo:
            append_group(hooks, ev, mt, cmd)
        data["hooks"] = hooks
        os.makedirs(cfg, exist_ok=True)
        if os.path.isfile(settings):
            shutil.copy2(settings, settings + ".bak-" + time.strftime("%Y%m%d%H%M%S"))
        tmp = settings + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, settings)   # 原子替换：⛔不半截文件（写崩=整端 hooks 哑）
    print("  hooks 注册：新增 %d · 已存在跳过 %d · UPS 旧直挂移除 %d · 声明共 %d → %s"
          % (len(todo), skipped, len(stale), len(rows), settings))
    print("  ✅ 用户自建条目保留；UPS provider 旧直挂按 capability 迁移；hooks 之外的顶层键原样保留")
    return 0


if __name__ == "__main__":
    sys.exit(main())
