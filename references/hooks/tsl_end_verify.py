#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.1
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§四|board=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/03-进度看板.md
"""tsl_end_verify.py — 全端 TSL 单生产者接线对账。

检查三件事：共享件在盘、D3 契约走 tsl_emit、Stop 链有 tree_hook/closeout。
只读，不改任何端配置。
"""
from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tsl_round as tr

_MC_PLACEHOLDER = "[记忆共享中心]"
_MC_AUTHOR = _MC_PLACEHOLDER
if not (os.path.isabs(_MC_AUTHOR) and os.path.isdir(os.path.join(_MC_AUTHOR, "脚本中心"))):
    _MC_AUTHOR = os.path.join(os.path.expanduser("~"), "个人" + "AI档案")

CORE = ("tsl_round.py", "tsl_emit.py", "tsl_relay_ready.py", "tsl_verify.py",
        "tsl_tree_hook.py", "tsl_closeout_guard.py", "doenglingz_inject_prompt.py")
CONFIGS = {
    "workbuddy": "~/.workbuddy/settings.json",
    "qodercn": "~/.qoder-cn/settings.json",
    "qoderdesktop": "~/.qoder/settings.json",
    "zcode": "~/.zcode/cli/config.json",
    "traecn": "~/.trae-cn/hooks.json",
    "minimaxcode": "~/.minimax/plugins/bulutuo-guards/hooks/hooks.json",
    "antigravity": "~/.gemini/config/hooks.json",
    "hermes": "~/.hermes/plugins/doenglingz-twin/manifest.json",
}


def _script_dir():
    for cand in (HERE, os.path.join(tr.config_root(), "脚本中心"),
                 os.path.join(_MC_AUTHOR, "脚本中心")):
        if os.path.isfile(os.path.join(cand, "tsl_emit.py")):
            return cand
    return HERE


def verify(src: str, config: str = "") -> dict:
    sd = _script_dir()
    missing = [n for n in CORE if not os.path.isfile(os.path.join(sd, n))]
    inj = os.path.join(sd, "doenglingz_inject_prompt.py")
    contract = False
    try:
        _contract_text = open(inj, encoding="utf-8").read()
        contract = "tsl_emit.py" in _contract_text and "--src" in _contract_text
    except OSError:
        pass
    cfg = os.path.expanduser(config or CONFIGS.get(src, ""))
    cfg_text = ""
    if cfg:
        if os.path.isfile(cfg):
            try:
                cfg_text = open(cfg, encoding="utf-8", errors="replace").read()
            except OSError:
                cfg_text = ""
        # Qoder CN 的 Stop provider 在 settings 同目录 stop_hooks_registry.json 中。
        reg = os.path.join(os.path.dirname(cfg), "stop_hooks_registry.json")
        for extra in (
                os.path.expanduser("~/.hermes/plugins/doenglingz-twin/__init__.py") if src == "hermes" else "",
                os.path.join(_MC_AUTHOR, "脚本中心", "adapters", "antigravity_hook_adapter.py") if src == "antigravity" else ""):
            if extra and os.path.isfile(extra):
                try:
                    cfg_text += "\n" + open(extra, encoding="utf-8", errors="replace").read()
                except OSError:
                    pass
        if src == "workbuddy" and not os.path.isfile(reg):
            # WB 聚合器在独立开发目录：从 Stop 命令路径反推。
            try:
                d = json.loads(cfg_text)
                for g in d.get("hooks", {}).get("Stop", []):
                    for h in g.get("hooks", []):
                        cmd = str(h.get("command", ""))
                        if "stop_hook_aggregator.py" in cmd:
                            agg = cmd.split()[-1]
                            cand = os.path.join(os.path.dirname(agg), "stop_hooks_registry.json")
                            if os.path.isfile(cand):
                                reg = cand
            except Exception:
                pass
        if os.path.isfile(reg):
            try:
                cfg_text += "\n" + open(reg, encoding="utf-8", errors="replace").read()
            except OSError:
                pass
    root = os.path.dirname(cfg) if cfg else tr.config_root()
    art = tr.round_path(root)
    if not os.path.isfile(art):
        # 2026-11-30 Qoder Desktop 并发根治后 round 按 session 分文件：
        # 端级巡检无 session，取最新的会话 round 作为存在性证据。
        import glob as _glob
        _cands = sorted(_glob.glob(os.path.join(root, "tsl_round.*.json")),
                        key=os.path.getmtime, reverse=True)
        if _cands:
            art = _cands[0]
    fresh = False
    try:
        import time
        fresh = os.path.isfile(art) and (time.time() - os.path.getmtime(art)) < 86400
    except Exception:
        pass
    return {
        "src": src, "script_dir": sd, "missing": missing, "contract": contract,
        "config": cfg, "config_exists": bool(cfg_text),
        "stop_tree_hook": "tsl_tree_hook.py" in cfg_text,
        "stop_closeout": "tsl_closeout_guard.py" in cfg_text,
        "round_artifact": art, "artifact_fresh": fresh,
        "ok": not missing and contract,
    }


def main() -> int:
    src = "unknown"
    config = ""
    as_json = "--json" in sys.argv
    for i, a in enumerate(sys.argv):
        if a == "--src" and i + 1 < len(sys.argv):
            src = sys.argv[i + 1]
        if a == "--config" and i + 1 < len(sys.argv):
            config = sys.argv[i + 1]
    r = verify(src, config)
    if as_json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("TSL end verify · %s" % src)
        print("  共享件：%s" % ("✅ 齐" if not r["missing"] else "❌ 缺 " + ",".join(r["missing"])))
        print("  D3 契约走 tsl_emit：%s" % ("✅" if r["contract"] else "❌"))
        print("  配置文件：%s" % (r["config"] or "未声明"))
        print("  Stop tree_hook/closeout：%s / %s" % (
            "✅" if r["stop_tree_hook"] else "❌", "✅" if r["stop_closeout"] else "❌"))
        print("  round artifact：%s" % ("✅ 新鲜" if r["artifact_fresh"] else "⚪ 暂无"))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
