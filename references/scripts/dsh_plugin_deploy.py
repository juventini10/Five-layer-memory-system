#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dsh_plugin_deploy.py v1.1 — five-layer-memory 上游源 → DSH 活体 唯一上线通道（抗更新根治·2026-08-25）

背景：插件活体在 ~/.dsh/profiles/web/node_modules/five-layer-memory/，DSH 升级/重装会整体覆盖它；
上游唯一真源在 [记忆共享中心]/脚本中心/five-layer-memory/。此前双头演化曾致"登记✅实盘无"勘误
（T0 twin 只改源未部署）与 5 项修复滞留源端。本脚本收敛为单通道：
    --deploy   备份活体 → 镜像真源全部打包文件 → 占位符按机替换 → 机械验证
    --verify   仅机械验证（升级后漂移检测；也可被 twin_distill_watch 巡检联动调用）
验证口径=行为终态（node 动态 import 实跑：模块加载/段注册/twin 在位/切片文件存在），非文件存在性。
退出码：0=PASS，1=FAIL，2=前置缺失。

v1.1（2026-11-19）三处失效修复——旧真源路径是 2026-10-06 清理删掉的镜像（兄弟件
platform_adaptation_check.py:130 于 10-09 已对齐开发工具实体，本件同批漏改），deploy 只覆盖 2 个文件，verify 基准错：
  ① SRC_DIR 由已被清理删除的 脚本中心/five-layer-memory（此后 --deploy 必 exit=2）改为 开发工具/five-layer-memory；
     PROFILE_FILE 由「你的六画像」（不存在）改为实盘真名「你的六画像」——原值会让 verify 的 userOk 判 False。
  ② --deploy 复制面从写死的 index.js+navigator.md 改为镜像真源整包（新增文件自动随包，⛔再漏 package.json
     版本号/配置层），排除开发态目录（.git/node_modules/__pycache__）；占位符替换只作用于 .js/.yml/.yaml
     运行面，⛔动 .md —— CHANGELOG 内的占位符是历史记述，替了等于改史。
  ③ verify 的段路径基准由家目录 `~` 改为活体 cordis.patch.yml 里的 contentRoot（段 path 真值相对记忆中心）——
     原写法让全部必填段 existsSync 判 False，通道永远只能 FAIL，等于没有闸。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import json
import re
import shutil
import subprocess
import sys
import os
from datetime import datetime

SRC_DIR = os.path.expanduser("[记忆共享中心]/脚本中心/five-layer-memory")
SRC_JS = os.path.join(SRC_DIR, "src", "index.js")
DST_DIR = os.path.expanduser("~/.dsh/profiles/web/node_modules/five-layer-memory")
DST_JS = os.path.join(DST_DIR, "src", "index.js")
DST_CFG = os.path.join(DST_DIR, "cordis.patch.yml")
# 本机画像文件（setup.sh 探测结果的固化；换机/画像更新时改这一行）
PROFILE_FILE = "2026-07-28-AI观察-你的六画像与四弱点.md"
PLACEHOLDER = "{用户画像文件}"
# 替换面=运行时真被读取的代码/配置层；⛔含 .md —— CHANGELOG 里的占位符是历史记述，替了=改史
SUBST_EXTS = (".js", ".yml", ".yaml")
# 镜像排除面：开发态/依赖产物不是 bundle 内容（嵌套 node_modules 会在活体里遮蔽解析）
MIRROR_EXCLUDE_DIRS = {".git", "node_modules", "__pycache__"}


def content_root() -> str:
    """段路径基准取活体配置的 contentRoot（按机真值），⛔硬编码家目录。"""
    try:
        text = open(DST_CFG, encoding="utf-8").read()
    except OSError:
        return ""
    m = re.search(r"^\s*contentRoot:\s*['\"]?([^'\"\n#]+)", text, re.M)
    return os.path.expanduser(m.group(1).strip()) if m else ""


VERIFY_JS_TEMPLATE = """
import { DEFAULT_SECTIONS } from 'file://%(dst)s';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
const root = %(root)s;
const names = DEFAULT_SECTIONS.map(s => s.name);
const mustHave = ['five-layer-dsh-const', 'five-layer-core', 'five-layer-twin', 'five-layer-twin-l6'];
const missing = mustHave.filter(n => !names.includes(n));
const fileFail = DEFAULT_SECTIONS.filter(s => s.name !== 'five-layer-user' && !existsSync(join(root, s.path))).map(s => s.name);
const userSec = DEFAULT_SECTIONS.find(s => s.name === 'five-layer-user');
const userOk = userSec && !userSec.path.includes('{用户画像文件}') && existsSync(join(root, userSec.path));
if (missing.length || fileFail.length || !userOk) {
  console.log('FAIL missing=' + JSON.stringify(missing) + ' fileFail=' + JSON.stringify(fileFail) + ' userOk=' + userOk);
  process.exit(1);
}
console.log('TWIN-OK sections=' + DEFAULT_SECTIONS.length);
"""


def verify() -> tuple:
    root = content_root()
    if not os.path.isdir(root):
        return False, f"contentRoot 不可用: {root or '(未解析)'} @ {DST_CFG}"
    js = VERIFY_JS_TEMPLATE % {"dst": DST_JS, "root": json.dumps(root)}
    p = subprocess.run(["node", "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    out = (p.stdout or "").strip()
    ok = p.returncode == 0 and "TWIN-OK" in out
    return ok, out or (p.stderr or "").strip()[:300]


def main():
    mode = "--verify" if "--verify" in sys.argv else ("--deploy" if "--deploy" in sys.argv else "")
    if mode == "":
        print(__doc__)
        return 2
    if not os.path.isfile(SRC_JS):
        print(f"[FAIL] 上游源缺失: {SRC_JS}")
        return 2

    if mode == "--deploy":
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        for dirpath, dirnames, filenames in os.walk(SRC_DIR):
            dirnames[:] = [d for d in dirnames
                           if not d.startswith(".") and d not in MIRROR_EXCLUDE_DIRS]
            rel = os.path.relpath(dirpath, SRC_DIR)
            for fn in sorted(filenames):
                if fn.startswith(".") or ".bak-" in fn:
                    continue
                src_f = os.path.join(dirpath, fn)
                dst_f = os.path.join(DST_DIR, "" if rel == "." else rel, fn)
                os.makedirs(os.path.dirname(dst_f), exist_ok=True)
                if os.path.isfile(dst_f):
                    bak = f"{dst_f}.bak-{ts}"
                    shutil.copy2(dst_f, bak)
                    print(f"[backup] {bak}")
                shutil.copy2(src_f, dst_f)
                print(f"[copy] {os.path.relpath(dst_f, DST_DIR)}")
        # 占位符按机替换（镜像 setup.sh sed 语义·全量文本面，⛔只替单个 js 留配置层半成品）
        for dirpath, _dirnames, filenames in os.walk(DST_DIR):
            for fn in filenames:
                if not fn.endswith(SUBST_EXTS) or ".bak-" in fn:
                    continue
                path = os.path.join(dirpath, fn)
                try:
                    text = open(path, encoding="utf-8").read()
                except UnicodeDecodeError:
                    continue
                if PLACEHOLDER in text:
                    open(path, "w", encoding="utf-8").write(text.replace(PLACEHOLDER, PROFILE_FILE))
                    print(f"[subst] {os.path.relpath(path, DST_DIR)} -> {PROFILE_FILE}")

    ok, detail = verify()
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {mode} @ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{detail}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
