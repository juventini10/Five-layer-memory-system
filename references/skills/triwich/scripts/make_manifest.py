#!/usr/bin/env python3
# REG: skip triwich Skill 包内页表工程件（非脚本中心守卫族）·版本纪律走本 Skill CHANGELOG·先例=triwich_scan.py 同口径
# -*- coding: utf-8 -*-
"""
make_manifest.py — 页表指纹生成器（M2·2026-10-21·⛔手维护=漂移必发的机械兑现）
病根：page_fingerprint 若靠人抄写，页改版即漂（H3 硬条款：声明值/实盘分叉新载体）。
真源算法（本文件唯一定义处）：
  页体 = 第二个 '---' 行之后到 EOF 的全部字节（含换行，UTF-8）
  指纹 = sha256(页体).hexdigest()[:8]
  ——指纹只盖页体，frontmatter 自指不递归（改指纹行不动页体，天然稳定）。
用法：
  build  [--root <skill目录>]   重算全部页指纹 → 同步写回页 frontmatter + pages/manifest.json
  check  [--root <skill目录>]   只验不写：manifest 表内 == 页 frontmatter 声明 == 重算，三方一致才绿
  --self-test                   包面行为真跑夹具（七腿·全在临时沙盒，⛔不碰真盘）
退出码：0=一致/建表成功/夹具绿；1=漂移或夹具红；2=页缺失/manifest 缺失/用法错误。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys, os, re, json, hashlib, argparse, datetime

def skill_pages(root):
    """页清单 = pages/ 下全部 .md（含 pr-reference/ 子目录）"""
    pages_dir = os.path.join(root, "pages")
    out = []
    for dirpath, dirnames, filenames in os.walk(pages_dir):
        for fn in sorted(filenames):
            if fn.endswith(".md"):
                p = os.path.join(dirpath, fn)
                out.append(os.path.relpath(p, root).replace(os.sep, "/"))
    return sorted(out)

def body_of(text):
    lines = text.splitlines(keepends=True)
    idx = [i for i, l in enumerate(lines) if l.strip() == "---"]
    if len(idx) < 2:
        return text  # 无 frontmatter：全文即页体
    return "".join(lines[idx[1] + 1:])

def fingerprint_text(text):
    return hashlib.sha256(body_of(text).encode("utf-8")).hexdigest()[:8]


def fingerprint(path):
    with open(path, encoding="utf-8", newline="") as f:
        return fingerprint_text(f.read())

def declared_fp(path):
    m = re.search(r"^page_fingerprint:\s*([0-9a-f]{8})\s*$",
                  open(path, encoding="utf-8", newline="").read(), re.M)
    return m.group(1) if m else None

def set_declared_fp(path, fp):
    t = open(path, encoding="utf-8", newline="").read()
    if re.search(r"^page_fingerprint:", t, re.M):
        t2 = re.sub(r"^page_fingerprint:[^\r\n]*", "page_fingerprint: %s" % fp, t, count=1, flags=re.M)
    else:
        t2 = re.sub(r"^(---\r?\n(?:.*?\r?\n)*?)(version:[^\r\n]*)(\r?\n)",
                    lambda match: match[1] + match[2] + match[3] + "page_fingerprint: " + fp + match[3],
                    t, count=1, flags=re.M)
    if t2 == t and "page_fingerprint: %s" % fp not in t:
        raise RuntimeError("无法写入指纹行: %s" % path)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(t2)

def semantic_blob(manifest):
    """语义面 = manifest 去掉 generated_at 后的规范化序列化。
    generated_at 是噪声位（每次 now() 必不同），不进入"是否需要写盘"的判据——
    否则每轮同步都重写派生文件，git 发布面永远脏，「净0件」对齐信号失效。"""
    return json.dumps({k: v for k, v in manifest.items() if k != "generated_at"},
                      ensure_ascii=False, sort_keys=True)


def check_manifest(root):
    root = os.path.realpath(root)
    mf_path = os.path.join(root, "pages", "manifest.json")
    try:
        with open(mf_path, encoding="utf-8", newline="") as f:
            manifest = json.load(f)
    except (OSError, ValueError) as exc:
        return ["manifest 不可读: %s" % exc], {}
    if not isinstance(manifest, dict) or not isinstance(manifest.get("pages"), list):
        return ["manifest 格式错误: pages 必须为列表"], {}
    bad, tab = [], {}
    for entry in manifest["pages"]:
        if not isinstance(entry, dict):
            bad.append("manifest 格式错误: 页条目必须为对象")
            continue
        rel = entry.get("path")
        if (not isinstance(rel, str) or not rel.startswith("pages/")
                or not rel.endswith(".md") or "\\" in rel
                or any(part in ("", ".", "..") for part in rel.split("/"))):
            bad.append("非法页路径: %r" % rel)
            continue
        if rel in tab:
            bad.append("重复页路径: %s" % rel)
            continue
        tab[rel] = entry.get("fingerprint")
        path = os.path.realpath(os.path.join(root, rel))
        try:
            within = os.path.commonpath([root, path]) == root
        except ValueError:
            within = False
        if not within:
            bad.append("非法页路径（越界）: %s" % rel)
            continue
        try:
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
        except (OSError, UnicodeError) as exc:
            bad.append("页丢失或不可读 %s: %s" % (rel, exc))
            continue
        fp = fingerprint_text(text)
        declared = re.search(r"^page_fingerprint:\s*([0-9a-f]{8})\s*$", text, re.M)
        dcl = declared.group(1) if declared else None
        if dcl != fp:
            bad.append("声明漂移 %s: frontmatter=%s 重算=%s" % (rel, dcl or "(缺)", fp))
        if tab[rel] != fp:
            bad.append("表内≠重算 %s: manifest=%s 重算=%s" % (rel, tab[rel], fp))
        if entry.get("bytes") != len(text.encode("utf-8")):
            bad.append("字节数不符 %s: manifest=%s 重算=%d" %
                       (rel, entry.get("bytes"), len(text.encode("utf-8"))))
    for rel in sorted(set(skill_pages(root)) - set(tab)):
        bad.append("新页未入表 %s" % rel)
    if not tab:
        bad.append("manifest 页表为空")
    return bad, tab


# ── 包面行为真跑夹具（2026-11-13 立·Qoder Desktop·皮叔问「这次不对齐，之后我怎么知道要对齐」）──
#   为什么本件必须自带 --self-test：页表是派生件，包内正误此前只在作者侧 run.sh（不随包分发）
#   被查过——three_way_gate 的逐字节 parity 腿对 fingerprint/bytes/generated_at 做了有意的
#   归一化（_strip_volatile：脱敏后包面指纹与源侧本就不同），于是「包内 manifest 在说谎」
#   这件事在发布链上是**无人验**的。镜像件若只会自愈（build 重写）不会自证（check 判红），
#   真漂移就被静默修平，绿灯照旧。本夹具把 check 的承重性在临时沙盒里证明一遍：
#   正例必绿 + 三种说谎形态必红（表内篡改／页体改版不改表／页丢失）+ 噪声闸正例（等值不重写）
#   + 其对偶（增页必重写，防恒真抑制）+ 自愈腿（build 把不符的声明写回，防"只判不修"）。
#   ⛔不碰真盘：全部场景在 mkdtemp 沙盒；沙盒页由本件自造，与真实页无耦合。
def _st_sandbox():
    import tempfile
    d = tempfile.mkdtemp(prefix="mm-selftest-")
    os.makedirs(os.path.join(d, "pages"))
    for n in ("pa", "pb"):
        with open(os.path.join(d, "pages", "p-%s.md" % n), "w", encoding="utf-8", newline="") as f:
            f.write("---\nname: p-%s\nversion: 1.0\n---\nbody-%s\n" % (n, n))
    return d


def _st_run(mode, root):
    import subprocess
    r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), mode, "--root", root],
                       capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _st_stamp(root):
    """(字节, mtime_ns)；表未落盘返回 None——恒真抑制的形态要让腿红，不让它抛。"""
    p = os.path.join(root, "pages", "manifest.json")
    if not os.path.isfile(p):
        return None
    st = os.stat(p)
    return st.st_size, st.st_mtime_ns


def _st_tamper(root, rel_path, fp):
    """把表内某页指纹改成假值（说谎形态①：表内与页体脱钩）。
    返回 False=表根本没落盘（写盘门禁被改成恒真的形态）——不当异常抛，让本腿红得可读。"""
    p = os.path.join(root, "pages", "manifest.json")
    if not os.path.isfile(p):
        return False
    m = json.load(open(p, encoding="utf-8"))
    for e in m["pages"]:
        if e["path"] == rel_path:
            e["fingerprint"] = fp
    with open(p, "w", encoding="utf-8", newline="") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    return True


def selftest():
    import shutil
    legs = []
    tmps = []
    try:
        # L1 正例必绿：沙盒建表后三方一致
        d = _st_sandbox(); tmps.append(d)
        rc_b, _ = _st_run("build", d)
        rc, out = _st_run("check", d)
        legs.append(("L1 正例必绿（建表后三方一致）",
                     rc_b == 0 and rc == 0 and "三方一致" in out, "build rc=%d check rc=%d｜%s" % (rc_b, rc, out.strip()[:90])))

        # L2 说谎形态①必红：表内指纹被改成假值 → check 必须逮住
        ok_t = _st_tamper(d, "pages/p-pa.md", "deadbeef")
        rc, out = _st_run("check", d)
        legs.append(("L2 表内篡改必红（deadbeef 冒充指纹）",
                     ok_t and rc == 1 and "表内≠重算" in out,
                     "落表=%s rc=%d｜%s" % (ok_t, rc, out.strip()[:90])))

        # L3 说谎形态②必红：页体改版而表不动（改版即漂=回执失真的上游）
        d2 = _st_sandbox(); tmps.append(d2)
        _st_run("build", d2)
        with open(os.path.join(d2, "pages", "p-pb.md"), "a", encoding="utf-8", newline="") as f:
            f.write("appended-line\n")
        rc, out = _st_run("check", d2)
        legs.append(("L3 页体改版不改表必红", rc == 1 and out.strip() != "",
                     "rc=%d｜%s" % (rc, out.strip()[:90])))

        # L4 说谎形态③必红：页文件丢失但表仍列（包面空目录=装机后链接全断的形态）
        d3 = _st_sandbox(); tmps.append(d3)
        _st_run("build", d3)
        os.remove(os.path.join(d3, "pages", "p-pa.md"))
        rc, out = _st_run("check", d3)
        legs.append(("L4 页丢失必红", rc == 1 and "页丢失" in out, "rc=%d｜%s" % (rc, out.strip()[:90])))

        # L5 噪声闸正例：内容未变连跑两次 → 字节与 mtime 皆不变（「净0件」信号的承重腿）
        d4 = _st_sandbox(); tmps.append(d4)
        _st_run("build", d4)
        s1 = _st_stamp(d4)
        rc, out = _st_run("build", d4)
        s2 = _st_stamp(d4)
        legs.append(("L5 语义等值不重写盘", rc == 0 and s1 is not None and s1 == s2 and "语义面等值" in out,
                     "rc=%d 前=%s 后=%s｜%s" % (rc, s1, s2, out.strip()[:70])))

        # L6 对偶腿（防恒真抑制）：真增一页必须重写，且重写后仍三方一致
        with open(os.path.join(d4, "pages", "p-pc.md"), "w", encoding="utf-8", newline="") as f:
            f.write("---\nname: p-pc\nversion: 1.0\n---\nbody-pc\n")
        rc, out = _st_run("build", d4)
        s3 = _st_stamp(d4)
        rc2, out2 = _st_run("check", d4)
        legs.append(("L6 增页必重写（噪声闸不是恒真）", s3 != s2 and rc == 0 and rc2 == 0 and "三方一致" in out2,
                     "建表 rc=%d check rc=%d 前=%s 后=%s" % (rc, rc2, s2, s3)))

        # L7 建表自愈：声明缺失/不符时 build 写回 frontmatter，随后三方一致
        d5 = _st_sandbox(); tmps.append(d5)
        pg = os.path.join(d5, "pages", "p-pa.md")
        with open(pg, "w", encoding="utf-8", newline="") as f:
            f.write("---\nname: p-pa\nversion: 1.0\npage_fingerprint: 00000000\n---\nbody-pa\n")
        _st_run("build", d5)
        declared = declared_fp(pg)
        rc, _ = _st_run("check", d5)
        legs.append(("L7 声明漂移由 build 写回", declared == fingerprint(pg) and declared != "00000000" and rc == 0,
                     "声明=%s check rc=%d" % (declared, rc)))
    finally:
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)
    fails = [(n, d) for n, ok, d in legs if not ok]
    for n, ok, d in legs:
        print("  %s %s｜%s" % ("✅" if ok else "❌", n, d))
    if fails:
        print("SELF-TEST FAIL %d/%d legs" % (len(fails), len(legs)))
        return 1
    print("SELF-TEST LEGS %d/%d PASS（正例+表内篡改+页体改版+页丢失+等值不重写+增页必重写+声明写回）"
          % (len(legs), len(legs)))
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", choices=["build", "check"], default=None)
    ap.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--self-test", action="store_true", dest="self_test")
    a = ap.parse_args()
    if a.self_test:
        return selftest()
    if a.mode is None:
        print("用法：make_manifest.py {build|check} [--root <skill目录>] | --self-test",
              file=sys.stderr)
        return 2
    root = os.path.abspath(a.root)
    mf_path = os.path.join(root, "pages", "manifest.json")
    pages = skill_pages(root)
    if not pages:
        print("MANIFEST:FAIL 找不到任何页（%s/pages/）" % root, file=sys.stderr)
        return 2

    if a.mode == "check":
        bad, tab = check_manifest(root)
        if bad:
            print("MANIFEST:FAIL %d 处漂移（跑 make_manifest.py build 重算）：" % len(bad), file=sys.stderr)
            for problem in bad:
                print("   " + problem, file=sys.stderr)
            return 1
        print("MANIFEST:OK 三方一致（表内==声明==重算·%d 页）" % len(tab))
        return 0

    drift = []
    entries = []
    for rel in pages:
        p = os.path.join(root, rel)
        fp = fingerprint(p)
        dcl = declared_fp(p)
        if dcl != fp:
            drift.append((rel, dcl, fp))
        entries.append({"path": rel, "fingerprint": fp,
                        "bytes": os.path.getsize(p)})

    if a.mode == "build":
        for rel, dcl, fp in drift:  # 声明==重算：以重算为准写回（单向，指纹永不手改）
            p2 = os.path.join(root, rel)
            set_declared_fp(p2, fp)
            # 写回指纹行会改页体大小：bytes 必须按写后实测，否则表内记的是写前值 ⇒
            # 下一次 build 因字节不等又重写一轮（多一跳纯噪声写盘，与 generated_at 同病）
            entries[pages.index(rel)]["fingerprint"] = fingerprint(p2)
            entries[pages.index(rel)]["bytes"] = os.path.getsize(p2)
        manifest = {"generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "algorithm": "sha256(body-after-frontmatter)[:8] (真源=make_manifest.py)",
                    "pages": entries}
        old_semantic = None
        if os.path.isfile(mf_path):
            try:
                with open(mf_path, encoding="utf-8", newline="") as f:
                    old_semantic = semantic_blob(json.load(f))
            except (ValueError, OSError):
                old_semantic = None  # 缺失/损坏 → 视为需要重写
        if old_semantic is not None and old_semantic == semantic_blob(manifest):
            # 语义面等值 → 不动盘（字节与 mtime 皆不变）
            print("MANIFEST:OK %d 页无变化（语义面等值→manifest 未重写·漂移同步 %d 处）" % (len(entries), len(drift)))
            for rel, dcl, fp in drift:
                print("   synced %s: %s → %s" % (rel, dcl or "(缺)", fp))
            return 0
        with open(mf_path, "w", encoding="utf-8", newline="") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("MANIFEST:OK %d 页建表（漂移同步 %d 处）→ pages/manifest.json" % (len(entries), len(drift)))
        for rel, dcl, fp in drift:
            print("   synced %s: %s → %s" % (rel, dcl or "(缺)", fp))
        return 0

if __name__ == "__main__":
    sys.exit(main())
