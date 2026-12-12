#!/usr/bin/env python3
# version: v1.0.0
"""hook_cmd_path.py — 从宿主钩子命令串提取脚本路径的唯一共享实现。

## 病根（2026-12-06 端机反馈 N-01/N-08 族·用户实锤）

各守卫自写正则提取路径。Windows 注册命令的路径带双引号（含空格路径必被包住），
`([^\\s]+\\.py)` 会把**前导引号**吃进捕获组 → `os.path.isfile` 恒 False →
全体钩子误报 script_missing 假红。同一坑在两个守卫各踩一次
（workbuddy_inject_chain_guard v1.0.0 / guard_heartbeat_check 2026-10-21 前版本），
证明这是共性盲区，不是单文件笔误。

## 契约

- 第一步：优先匹配**引号内整路径**（双引号或单引号，容空格）
- 第二步：回退**裸 token**（不含引号起头，一次成型不 strip 二次匹配）
- 只认钩子可执行面：.py / .sh / .ps1（ps1 = Windows 孪生件承载）
- 解析不到返回 None，⛔ 不猜、⛔ 不造路径

## 用法

    from hook_cmd_path import script_path_of, script_stem
    script_path_of('"C:\\Program Files\\python.exe" "C:\\MC\\hooks\\x.py"')
    # → 'C:\\MC\\hooks\\x.py'

新增任何"从钩子命令提取脚本路径"的守卫，✅DO 用本件，⛔ 不再各文件各写正则。
"""

from __future__ import annotations
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import os
import re

VERSION = "v1.0.0"

# 引号分支优先（容路径内空格）；裸 token 分支排除引号起头（防前导引号入捕获）
_PATH_RE = re.compile(
    r"""["']([^"']+\.(?:py|sh|ps1))["']|([^\s"']+\.(?:py|sh|ps1))""")


def script_path_of(cmd: str):
    """命令串 → 脚本路径（首个命中）。解析不到返回 None。"""
    if not cmd:
        return None
    m = _PATH_RE.search(str(cmd))
    if not m:
        return None
    return os.path.expanduser(m.group(1) or m.group(2))


def script_stem(cmd: str):
    """命令串 → 脚本主名（如 route_inject_prompt.py → route_inject_prompt）。

    注意：须在 macOS/Linux 上解析 Windows 命令串（CI 台账回放）——
    ⛔ 直接用 os.path.basename，反斜杠只有 Windows 认，先归一为正斜杠。
    """
    p = script_path_of(cmd)
    return os.path.splitext(os.path.basename(p.replace("\\", "/")))[0] if p else None


def _self_test() -> int:
    cases = [
        # (命令串, 期望路径, 期望主名)
        ("python3 /home/u/.wb/hooks/route.py", "/home/u/.wb/hooks/route.py", "route"),
        ('"/usr/bin/python3" /mc/hooks/vgate.py', "/mc/hooks/vgate.py", "vgate"),
        ('"C:\\Program Files\\python.exe" "C:\\MC\\hooks\\vgate.py"',
         "C:\\MC\\hooks\\vgate.py", "vgate"),
        ('python3 "C:\\Users\\me\\My App\\route.py"',
         "C:\\Users\\me\\My App\\route.py", "route"),
        ("'python3' '/mc/x/run_registry_guards.sh'",
         "/mc/x/run_registry_guards.sh", "run_registry_guards"),
        # 安装器 Windows -c 包装形态：argv 尾部带引号路径
        ('python.exe -c "import os,runpy,sys;_s=sys.argv[1]" "C:/rp.json" "C:/MC/hooks/x.py"',
         "C:/MC/hooks/x.py", "x"),
        # 纯解释器路径（.exe）不得被误认
        ('"C:\\Python311\\python.exe" --version', None, None),
        ("", None, None),
    ]
    bad = []
    for cmd, want_p, want_s in cases:
        got_p, got_s = script_path_of(cmd), script_stem(cmd)
        if got_p != want_p:
            bad.append("path_of %r -> %r != %r" % (cmd, got_p, want_p))
        if got_s != want_s:
            bad.append("stem %r -> %r != %r" % (cmd, got_s, want_s))
    if bad:
        print("SELF-TEST RED: %d/%d" % (len(bad), len(cases)))
        for b in bad:
            print("  -", b)
        return 1
    print("SELF-TEST GREEN: hook_cmd_path 多平台形态 %d 例全对" % len(cases))
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_test())
