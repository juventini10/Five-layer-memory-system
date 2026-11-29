#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_manifest_write_noise_gate.py — make_manifest 写盘噪声 双向夹具（工单 P2·2026-11-12）

病根（实测）：`build` 每次把 `generated_at = datetime.now()` 无条件写盘 ⇒ 派生文件字节恒变 ⇒
  launchd `com.qclaw.mirror-sync`（KeepAlive fswatch 守护·实测无活动时段仍每 ~17.5s 一轮）
  把这份"内容没变、只有时间戳变"的文件同步进发布库 ⇒ 「git status 发布库/ 净 0 件」
  这个人对齐信号永久脏 ⇒ 下次真漂移混在噪声里看不见。

修法判据：语义面（manifest 去掉 generated_at）等值 → 不动盘（字节与 mtime 皆不变）。

四条腿（⛔只跑正例的夹具等于没夹具——守卫编写规范 §3.9 变异测试族）：
  正例：连跑两次 build → 字节不变 且 mtime 不变
  负例：改一页页体 → 必重写（字节变）
  变异恒真：等值比较改恒真 → 负例场景不再重写 = 夹具必须红
  变异恒假：等值比较改恒假 → 正例场景 mtime 变 = 夹具必须红
  对照：同一场景下未变异脚本行为与变异脚本相反（证明变异真改变了行为，非空转）
"""
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
import sys, os, subprocess, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, ".."))
MM = os.path.join(SKILL, "scripts", "make_manifest.py")
PY = sys.executable
TARGET = "old_semantic == semantic_blob(manifest)"  # 变异靶点（源码内唯一）
FAIL = 0


def check(name, cond):
    global FAIL
    print(("PASS" if cond else "FAIL") + " " + name)
    FAIL += (not cond)


def snap(path):
    st = os.stat(path)
    return (open(path, "rb").read(), st.st_mtime_ns)


def build(script, root):
    return subprocess.run([PY, script, "build", "--root", root],
                          capture_output=True, text=True)


def fresh_root(tmp, name):
    """合成最小页树：frontmatter 带 version: 行（set_declared_fp 的指纹插入锚）+ 页体若干"""
    root = os.path.join(tmp, name)
    pages = os.path.join(root, "pages")
    os.makedirs(pages)
    for i in (1, 2):
        with open(os.path.join(pages, "p%02d-synth.md" % i), "w", encoding="utf-8") as f:
            f.write("---\nversion: v1.0\ntitle: 合成页%d\n---\n\n页体内容第 %d 份（可变异）\n" % (i, i))
    return root


def mutate(tmp, name, expr):
    src = open(MM, encoding="utf-8").read()
    assert src.count(TARGET) == 1, "变异靶点不在场或不唯一——源码已改，夹具需同步"
    out = os.path.join(tmp, name)
    with open(out, "w", encoding="utf-8") as f:
        f.write(src.replace(TARGET, expr))
    return out


def main():
    with open(MM, encoding="utf-8") as f:
        src = f.read()
    check("L0 变异靶点在源且唯一（夹具不空转的前提）", src.count(TARGET) == 1)

    tmp = tempfile.mkdtemp(prefix="mfnoise_")
    try:
        # ---- 正例：连跑两次 → 字节与 mtime 皆不变 ----
        root = fresh_root(tmp, "pos")
        mf = os.path.join(root, "pages", "manifest.json")
        r1 = build(MM, root)
        check("L1a 首跑建表成功（manifest 生成）", r1.returncode == 0 and os.path.isfile(mf))
        s1 = snap(mf)
        r2 = build(MM, root)
        s2 = snap(mf)
        check("L1b 正例·第二次 rc=0", r2.returncode == 0)
        check("L1c 正例·连跑两次字节不变（generated_at 不再拖动盘）", s1[0] == s2[0])
        check("L1d 正例·连跑两次 mtime 不变（git/守护看不到变更）", s1[1] == s2[1])

        # ---- 负例：改一页页体 → 必重写 ----
        victim = os.path.join(root, "pages", "p01-synth.md")
        with open(victim, "a", encoding="utf-8") as f:
            f.write("\n追加一行页体（真内容变更）\n")
        r3 = build(MM, root)
        s3 = snap(mf)
        check("L2a 负例·页体变更后必重写（字节变）", r3.returncode == 0 and s3[0] != s2[0])
        rc_ok = subprocess.run([PY, MM, "check", "--root", root], capture_output=True, text=True)
        check("L2b 负例·重写后三方一致（重写不是把表写坏）", rc_ok.returncode == 0)

        # ---- 变异恒真：等值判断恒真 → 该重写时不重写 ----
        mroot = fresh_root(tmp, "mut_true")
        mmf = os.path.join(mroot, "pages", "manifest.json")
        build(mutate(tmp, "mm_true.py", "True"), mroot)
        base_bytes = open(mmf, "rb").read()
        with open(os.path.join(mroot, "pages", "p02-synth.md"), "a", encoding="utf-8") as f:
            f.write("\n变异场景的页体变更\n")
        build(mutate(tmp, "mm_true.py", "True"), mroot)
        mut_true_refuses = (open(mmf, "rb").read() == base_bytes)
        # 同场景在未变异脚本下必须重写（对照）
        croot = fresh_root(tmp, "ctrl_true")
        cmf = os.path.join(croot, "pages", "manifest.json")
        build(MM, croot)
        ctrl_bytes = open(cmf, "rb").read()
        with open(os.path.join(croot, "pages", "p02-synth.md"), "a", encoding="utf-8") as f:
            f.write("\n变异场景的页体变更\n")
        build(MM, croot)
        ctrl_rewrites = (open(cmf, "rb").read() != ctrl_bytes)
        check("L3 变异恒真→负例场景失效（变异不重写/对照重写·夹具必红）",
              mut_true_refuses and ctrl_rewrites)

        # ---- 变异恒假：等值判断恒假 → 不该重写时也重写 ----
        nroot = fresh_root(tmp, "mut_false")
        nmf = os.path.join(nroot, "pages", "manifest.json")
        build(mutate(tmp, "mm_false.py", "False"), nroot)
        n_before = snap(nmf)
        build(mutate(tmp, "mm_false.py", "False"), nroot)
        n_after = snap(nmf)
        # 判据取 mtime 不取字节：generated_at 是秒粒度，同秒内两次写盘字节可能恰好相同
        # ——"重写了但内容撞同秒"仍是要逮的病（守护看 mtime/inode 变更），mtime 才可靠显形
        mut_false_writes = (n_before[1] != n_after[1])
        # 对照：未变异脚本同场景 mtime 不动（已由 L1d 断言，此处再取一次同树对照防跨树偏差）
        croot2 = fresh_root(tmp, "ctrl_false")
        cmf2 = os.path.join(croot2, "pages", "manifest.json")
        build(MM, croot2)
        b0 = snap(cmf2)
        build(MM, croot2)
        b1 = snap(cmf2)
        check("L4 变异恒假→正例场景失效（无变更也动盘·mtime 变·夹具必红；对照未变异 mtime 不动）",
              mut_false_writes and b0[1] == b1[1])

        # ---- 真盘症状腿：真实 Skill 根连跑两次 build → 派生文件不动盘 ----
        real_mf = os.path.join(SKILL, "pages", "manifest.json")
        rc_real_check = subprocess.run([PY, MM, "check"], capture_output=True, text=True)
        check("L5a 真盘 manifest 三方一致（前置：无待同步漂移）", rc_real_check.returncode == 0)
        if os.path.isfile(real_mf):
            a0 = snap(real_mf)
            build(MM, SKILL)
            a1 = snap(real_mf)
            build(MM, SKILL)
            a2 = snap(real_mf)
            check("L5b 真盘·连跑两次 build 字节与 mtime 皆不变（对齐信号可保持净0件）",
                  a1[0] == a2[0] and a1[1] == a2[1])
        else:
            check("L5b 真盘 manifest 在场", False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    total = 11
    print("结果: %d/%d 通过 %s" % (total - FAIL, total, "✅" if FAIL == 0 else "❌"))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
