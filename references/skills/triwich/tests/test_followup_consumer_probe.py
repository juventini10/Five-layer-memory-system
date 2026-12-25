#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_followup_consumer_probe.py v1.0.0 —— followup_consumer_probe.py 夹具（只读探测器自身可证伪）

治什么：探测器是「本端无到期消费者腿」这条结论的尺。尺若不辨真假，
      结论就是拿一把恒红/恒绿的尺量出来的——故本夹具的核心不是「能 FOUND」，而是：
  P1 有 `triwich_seal.py followup` 的 launchd 单元 → 必 FOUND（能绿=尺通）
  P2 只有 `triwich_seal.py record`（封口腿，不出队）→ ⛔不得 FOUND（假阳性防线·首版就是在这儿翻车：
     泛词 triwich/到期/超期 会把这些全部误判成消费者腿，恰好掩盖要治的洞）
  P3 只在注释里提到 decision-room → SUSPECT（提及≠出示·不定案）
  P4 空家目录 → NONE 且 rc=0
  P5 --home 指向不存在目录 → PROBE:FAIL rc=2（Fail-Loud·⛔冒充"没有腿"）
  P6 探测器全程零写入（跑完 fake_home 文件集合与内容不变）

用法：env -u PYTHONHOME -u PYTHONPATH python3 test_followup_consumer_probe.py
退出码：0=全绿 1=有红
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "..", "scripts", "followup_consumer_probe.py")

PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
  <key>Label</key><string>{label}</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/python3</string>
    <string>/Users/test/[记忆共享中心]/技能配置/triwich/scripts/triwich_seal.py</string>
    <string>{sub}</string>
  </array>
</dict></plist>
"""


def snapshot(root):
    h = {}
    for d, _ds, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            h[p] = hashlib.md5(open(p, "rb").read()).hexdigest()
    return h


def mkhome(tmp, name, files):
    home = os.path.join(tmp, name)
    la = os.path.join(home, "Library", "LaunchAgents")
    os.makedirs(la)
    for fn, body in files.items():
        with open(os.path.join(la, fn), "w", encoding="utf-8") as fh:
            fh.write(body)
    return home


def run(home):
    r = subprocess.run([sys.executable, PROBE] + (["--home", home] if home else []),
                       capture_output=True, text=True, timeout=60)
    m = re.search(r"^PROBE:(.+)$", r.stdout, re.M)
    return (r.returncode, dict(kv.split("=", 1) for kv in m.group(1).split(" ") if "=" in kv) if m else {}, r.stdout)


def main():
    print("=== followup_consumer_probe 探测器夹具 ===")
    results = []
    tmp = tempfile.mkdtemp(prefix="fcp_")
    try:
        # P1 真出队腿
        h1 = mkhome(tmp, "with_followup", {"com.x.tw-followup.plist": PLIST.format(label="tw", sub="followup")})
        before = snapshot(h1)
        rc, kv, out = run(h1)
        results.append(("P1 launchd 跑 `triwich_seal.py followup` → FOUND",
                        kv.get("consumer_leg") == "FOUND" and rc == 10, "rc=%d %s" % (rc, kv)))
        # P2 封口腿不得算消费者腿（假阳性防线）
        h2 = mkhome(tmp, "record_only", {"com.x.tw-record.plist": PLIST.format(label="tw", sub="record")})
        rc2, kv2, _o = run(h2)
        results.append(("P2 只有 `record`（封口不出队）→ ⛔不得 FOUND",
                        kv2.get("consumer_leg") != "FOUND" and rc2 == 0, "rc=%d %s" % (rc2, kv2)))
        # P3 仅提及 → SUSPECT
        h3 = mkhome(tmp, "mention_only", {})
        os.makedirs(os.path.join(h3, ".qoder", "hooks"))
        with open(os.path.join(h3, ".qoder", "hooks", "note.py"), "w", encoding="utf-8") as fh:
            fh.write("# 收尾会核对 decision-room 是否已登记（注释，不是调用）\nX = 1\n")
        rc3, kv3, _o = run(h3)
        results.append(("P3 注释提到 decision-room → SUSPECT（提及≠出示）",
                        kv3.get("consumer_leg") == "SUSPECT" and rc3 == 1, "rc=%d %s" % (rc3, kv3)))
        # P4 空面 → NONE
        h4 = mkhome(tmp, "empty", {})
        rc4, kv4, _o = run(h4)
        results.append(("P4 无任何单元/配置 → NONE 且 rc=0",
                        kv4.get("consumer_leg") == "NONE" and rc4 == 0, "rc=%d %s" % (rc4, kv4)))
        # P5 坏参数 → Fail-Loud
        rc5, kv5, out5 = run(os.path.join(tmp, "no_such_home"))
        results.append(("P5 --home 不存在 → PROBE:FAIL rc=2（⛔冒充『无腿』）",
                        rc5 == 2 and "PROBE:FAIL" in out5, "rc=%d %s" % (rc5, out5[-90:])))
        # P6 只读承诺
        results.append(("P6 探测全程零写入（被扫目录哈希不变）", snapshot(h1) == before, ""))
        # P7 机器读数行字段齐（跨端回报靠它，⛔靠人转述）
        need = ("consumer_leg", "outlet_activity", "host", "py", "ts", "invoke_legs", "ends", "swept")
        results.append(("P7 末行机器读数含 host/py/ts/invoke_legs（跨端可核对）",
                        all(k in kv for k in need), str(sorted(kv))[:120]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = 0
    for name, good, detail in results:
        print("  %s %s%s" % ("✅" if good else "❌", name, "" if good else "  ← " + str(detail)))
        ok += 1 if good else 0
    print("结果: %d/%d 通过 %s" % (ok, len(results), "✅" if ok == len(results) else "❌"))
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
