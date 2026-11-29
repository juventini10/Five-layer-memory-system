#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""register_antigravity.py — Antigravity hooks.json 与 skills.json 单点原子写入 / 读回验证。

用法：
  register_antigravity.py <cfg_root> <mc> <adapter_path> <plan|apply|check> [python_exec]

说明：
  - <cfg_root> 默认 ~/.gemini（实际配置文件在 <cfg_root>/config/hooks.json 与 skills.json）
  - plan  = 只打印将写入项，零写入（dry-run）
  - apply = 备份 → 合并写 → 原子替换（保留用户已有非布洛陀 hook 组与自定义 skills.json 路径）
  - check = 只读回验 4 组统一适配器入口 + skills.json 指向记忆中心技能配置，缺失则 exit 1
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

import json
import os
import shutil
import sys
import time

MODES = ("plan", "apply", "check")

DEFAULT_CORE_SKILLS = [
    "awaken-memory-system",
    "clock-loop",
    "daily-buddy",
    "good-good-study",
    "growth-box",
    "meta-aletheia",
    "shall-we-talk",
    "skill-lookup",
    "sucair",
    "system-logger",
    "triwich",
]


def _atomic_write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.isfile(path):
        bak = path + ".bak-" + time.strftime("%Y%m%d%H%M%S")
        shutil.copy2(path, bak)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def _ensure_runtime_paths(cfg_root: str, mc: str) -> None:
    """直跑 setup 时补运行期声明；已有完整声明保留并按需自愈 twin_slices / 缺失目录键。"""
    path = os.path.join(cfg_root, "doenglingz", "runtime_paths.json")
    dir_specs = (
        ("devtools", ("脚本中心",)),
        ("script_center", ("脚本中心",)),
        ("worklog", ("工作日志",)),
        ("twin", ("数字分身",)),
        ("blueprint", ("记忆蓝图",)),
        ("skills", ("技能配置",)),
        ("kb_engine", ("脚本中心", "知识联邦引擎")),
        ("knowledge", ("知识库",)),
        ("k2_slices", ("数字分身", "K2切片蒸馏")),
        ("twin_slices", ("数字分身", "K2切片蒸馏", "slices")),
        ("memory_amber", ("记忆琥珀",)),
    )
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            return
        if not isinstance(existing, dict) or existing.get("archive_root") != mc:
            return
        updated = False
        slices_dir = os.path.join(mc, "数字分身", "K2切片蒸馏", "slices")
        cur_ts = existing.get("twin_slices")
        if os.path.isdir(slices_dir) and (
            not cur_ts or os.path.basename(os.path.normpath(str(cur_ts))) != "slices"
        ):
            existing["twin_slices"] = slices_dir
            updated = True
        for key in ("script_center", "memory_amber"):
            rel = "脚本中心" if key == "script_center" else "记忆琥珀"
            cand = os.path.join(mc, rel)
            if not existing.get(key) and os.path.isdir(cand):
                existing[key] = cand
                updated = True
        if updated:
            _atomic_write_json(path, existing)
            print("  runtime_paths.json：已自愈补全字段 → %s" % path)
        return

    data = {"archive_root": mc}
    for key, rel_parts in dir_specs:
        candidate = os.path.join(mc, *rel_parts)
        if os.path.isdir(candidate):
            data[key] = candidate
    for cr_parts in (("自定义层", "待完成工作", "路由家族"), ("自定义层", "路由家族")):
        candidate = os.path.join(mc, *cr_parts)
        if os.path.isdir(candidate):
            data["custom_route"] = candidate
            break
    for key, rel_parts in (
        ("kb_root", ("知识库",)),
        ("diary_root", ("日记", "1-每日计划", "01-日记")),
        ("twin_spec", ("数字分身", "童灵·人格规格书.md")),
    ):
        candidate = os.path.join(mc, *rel_parts)
        if os.path.exists(candidate):
            data[key] = candidate
    _atomic_write_json(path, data)
    print("  runtime_paths.json：已生成声明 → %s" % path)


def _desired_hooks(py_cmd: str, adapter_path: str) -> dict:
    ad = adapter_path.replace("\\", "/")
    py = py_cmd.replace("\\", "/")
    q_py = ('"%s"' % py) if (" " in py) else py
    q_ad = '"%s"' % ad
    return {
        "agy-session-start": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": "%s %s --session-start" % (q_py, q_ad),
                    "timeout": 20,
                }
            ]
        },
        "agy-pre-invocation": {
            "PreInvocation": [
                {
                    "type": "command",
                    "command": "%s %s --pre-invocation" % (q_py, q_ad),
                    "timeout": 60,
                }
            ]
        },
        "agy-post-tool-use": {
            "PostToolUse": [
                {
                    "matcher": "read_file|view_file",
                    "hooks": [
                        {
                            "type": "command",
                            "command": "%s %s --post-tool-use" % (q_py, q_ad),
                            "timeout": 20,
                        }
                    ],
                }
            ]
        },
        "agy-stop-guard": {
            "Stop": [
                {
                    "type": "command",
                    "command": "%s %s --stop" % (q_py, q_ad),
                    "timeout": 120,
                }
            ]
        },
    }


def _load_json_safe(path: str, label: str) -> dict:
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print("🔴 %s 存在但 JSON 解析失败（%s）——⛔不覆盖用户文件，请先人工修复" % (label, e))
        sys.exit(1)
    if not isinstance(data, dict):
        print("🔴 %s 顶层不是 JSON 对象——⛔不覆盖用户文件" % label)
        sys.exit(1)
    return data


def _skills_entry(mc: str) -> dict:
    skills_dir = os.path.join(mc, "技能配置").replace("\\", "/")
    present = [s for s in DEFAULT_CORE_SKILLS if os.path.isfile(os.path.join(mc, "技能配置", s, "SKILL.md"))]
    return {
        "path": skills_dir,
        "include_only": present if present else list(DEFAULT_CORE_SKILLS),
    }


def main() -> int:
    if len(sys.argv) not in (5, 6) or sys.argv[4] not in MODES:
        print("用法：register_antigravity.py <cfg_root> <mc> <adapter_path> <plan|apply|check> [python_exec]")
        return 2
    cfg_root = os.path.abspath(os.path.expanduser(sys.argv[1]))
    mc = os.path.abspath(os.path.expanduser(sys.argv[2]))
    adapter_path = os.path.abspath(os.path.expanduser(sys.argv[3]))
    mode = sys.argv[4]
    py_cmd = sys.argv[5] if len(sys.argv) == 6 and sys.argv[5].strip() else ("python" if os.name == "nt" else "python3")

    cfg_dir = os.path.join(cfg_root, "config")
    hooks_json = os.path.join(cfg_dir, "hooks.json")
    skills_json = os.path.join(cfg_dir, "skills.json")
    desired = _desired_hooks(py_cmd, adapter_path)
    skills_dir_norm = os.path.join(mc, "技能配置").replace("\\", "/")

    hooks_data = _load_json_safe(hooks_json, hooks_json)
    skills_data = _load_json_safe(skills_json, skills_json)

    if mode == "plan":
        print("  [runtime_paths.json] 缺失时将生成完整路径声明（已有声明保留并自愈 twin_slices）")
        for k, v in desired.items():
            ev = next(iter(v.keys()))
            state = "（已存在·保留/刷新）" if k in hooks_data else "（将新增）"
            print("  [hooks.json] %s (%s) %s" % (k, ev, state))
        print("  [skills.json] 挂载路径: %s（白名单 %d 项核心技能）" % (skills_dir_norm, len(DEFAULT_CORE_SKILLS)))
        return 0

    if mode == "check":
        miss = []
        runtime_file = os.path.join(cfg_root, "doenglingz", "runtime_paths.json")
        try:
            with open(runtime_file, encoding="utf-8") as f:
                runtime_data = json.load(f)
            if runtime_data.get("archive_root") != mc:
                miss.append("runtime_paths.json archive_root 与 MC 不一致")
            ts = runtime_data.get("twin_slices")
            if ts and os.path.basename(os.path.normpath(str(ts))) != "slices":
                miss.append("runtime_paths.json twin_slices 应指向 slices 子目录")
        except Exception:
            miss.append("runtime_paths.json 缺失或不可读")
        expected_events = {
            "agy-session-start": ("SessionStart", "--session-start"),
            "agy-pre-invocation": ("PreInvocation", "--pre-invocation"),
            "agy-post-tool-use": ("PostToolUse", "--post-tool-use"),
            "agy-stop-guard": ("Stop", "--stop"),
        }
        adapter_norm = adapter_path.replace("\\", "/")
        for key, (event, flag) in expected_events.items():
            group = hooks_data.get(key)
            event_text = json.dumps(group.get(event, {}), ensure_ascii=False) if isinstance(group, dict) else ""
            if adapter_norm not in event_text.replace("\\", "/") or flag not in event_text:
                miss.append("hooks.json %s/%s 入口不一致" % (key, event))
        if not os.path.isfile(adapter_path):
            miss.append("适配器不存在: %s" % adapter_path)
        dirs = skills_data.get("directories") if isinstance(skills_data.get("directories"), list) else []
        if not any(isinstance(d, dict) and str(d.get("path", "")).replace("\\", "/").rstrip("/") == skills_dir_norm.rstrip("/") for d in dirs):
            miss.append("skills.json 未挂载 %s" % skills_dir_norm)
        if miss:
            print("🔴 Antigravity 注册面读回失败（缺 %d 项）：%s" % (len(miss), "; ".join(miss)))
            return 1
        print("✅ hooks.json 4/4 事件入口 + skills.json 白名单挂载全部读回一致")
        return 0

    # apply
    _ensure_runtime_paths(cfg_root, mc)
    if not os.path.isfile(adapter_path):
        print("🔴 适配器脚本不可达：%s——⛔拒绝写入残缺注册面" % adapter_path)
        return 1

    changed_hooks = 0
    for k, v in desired.items():
        if hooks_data.get(k) != v:
            hooks_data[k] = v
            changed_hooks += 1
    if changed_hooks > 0 or not os.path.isfile(hooks_json):
        _atomic_write_json(hooks_json, hooks_data)
    print("  hooks.json：更新/新增 %d 组 · 4 事件入口就绪 → %s" % (changed_hooks, hooks_json))

    dirs = skills_data.get("directories")
    if not isinstance(dirs, list):
        dirs = []
    found = False
    for d in dirs:
        if isinstance(d, dict) and str(d.get("path", "")).replace("\\", "/").rstrip("/") == skills_dir_norm.rstrip("/"):
            found = True
            break
    if not found:
        dirs.append(_skills_entry(mc))
        skills_data["directories"] = dirs
        _atomic_write_json(skills_json, skills_data)
        print("  skills.json：已新增白名单挂载 → %s" % skills_json)
    else:
        print("  skills.json：[=] 已挂载记忆中心技能目录，保留既有白名单（不覆盖用户自定义）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
