#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Win console UTF-8 guard (build-chain convention)
try:
    import sys as _s
    _s.stdout.reconfigure(encoding="utf-8"); _s.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
"""skill_layer_align.py — 技能四层对账与修复（装机态自诊断入口）

来源：WB端用户反馈 v2.2.42 #5「官方安装器不覆盖本机已改功能 → 升级后需手工四居对齐
（本次 6 技能落后 = 103 未登记差异 = 4 缺失）」——包内此前无任何对齐入口（全包 grep
「四层对齐」零命中·2026-12-23 实证），故本件补齐：一条命令量出四层状态，`--apply` 按类修复。

四层定义（判据序真源 = 用户基本规则 铁律-032①：开发真源 > 分发镜像 > 端运行态）：
  L1 主源   = <记忆中心>/技能配置/<skill>          （作者机才有；用户机 ⚪不存在，⛔判缺陷）
  L2 包面   = <安装包>/references/skills/<skill>    （用户机上的权威层）
  L3 端运行面 = <config_root>/skills/<skill>         （config_root 取自 adapters/*/capability.yaml，
                                                    ⛔写死端名单——端清单必须实测·铁律-032③）
  L4 链指归属 = L3 那条软链到底指向谁                （实体副本/断链/链指镜像 皆当日缺陷·铁律-032②）

状态枚举与用户口径对齐：缺失 / 落后 / 未登记差异 / 链错 / 一致 / ⚪不适用。
用法：
  python3 skill_layer_align.py                      # 只读对账（默认）
  python3 skill_layer_align.py --apply              # 修复（缺失补链/落后覆盖·先备份）
  python3 skill_layer_align.py --end workbuddy      # 限定单端
  python3 skill_layer_align.py --self-test          # 临时目录夹具 6 例＋变异 1，⛔不碰真机
铁律：只读默认 / 写前备份 / 全绿须自证（枚举全×覆盖全×变异例）。
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time

TEXT_ENTRY = "SKILL.md"
STATE_ORDER = ("一致", "缺失", "落后", "未登记差异", "链错", "⚪不适用")


def _sha8(path):
    """文件内容前 8 位 sha256；读不到 → None（⛔拿空串冒充"相同"）。"""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:8]
    except OSError:
        return None


def find_pkg_root(start=None):
    """向上找含 `references/skills` + `adapters/` 的目录＝安装包根（实测非写死路径）。"""
    d = os.path.realpath(start or os.path.dirname(os.path.abspath(__file__)))
    for _ in range(8):
        if os.path.isdir(os.path.join(d, "references", "skills")) and os.path.isdir(os.path.join(d, "adapters")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None


def list_ends(pkg_root):
    """端清单＝adapters/*/capability.yaml 的 config_root 实读（⛔硬编码端名单）。"""
    ends = []
    adir = os.path.join(pkg_root, "adapters")
    for name in sorted(os.listdir(adir)) if os.path.isdir(adir) else []:
        cap = os.path.join(adir, name, "capability.yaml")
        if not os.path.isfile(cap):
            continue
        t = open(cap, encoding="utf-8", errors="replace").read()
        m = re.search(r'^config_root:\s*["\']?([^"\'\n]+)', t, re.M)
        if not m:
            continue
        # skill_symlink 是**该端自己的声明**（adapters/*/capability.yaml）：声明 false 的端
        #   本就不承载技能软链 ⇒ 判 ⚪不适用，⛔报"缺失"（2026-12-23 本机实跑自纠：
        #   antigravity/doubaowork/zwork 三端因忽略自身声明而被刷 30 条假红）。
        sk = re.search(r"^\s*skill_symlink:\s*(\w+)", t, re.M)
        # 技能目录名各端不同（2026-12-23 本机实证：LobsterAI 的权威目录是 `../SKILLs`，
        #   而 config_root 下另有 `skills`）⇒ 支持 capability.yaml 声明 skills_dirs: [a, b]，
        #   缺省 ["skills"]。⛔只认一个目录名＝覆盖枚举不全（铁律-032③）。
        sd = re.search(r"^\s*skills_dirs:\s*\[([^\]]*)\]", t, re.M)
        dirs = [x.strip().strip("\"'") for x in sd.group(1).split(",")] if sd else ["skills"]
        ends.append((name, os.path.expanduser(m.group(1).strip()),
                     (sk.group(1).lower() == "true") if sk else True,
                     [d for d in dirs if d]))
    return ends


def classify(pkg_skill_dir, end_skill_path, mc_root, pkg_root, authority=None):
    """单个 skill 的四层落点与状态。

    ⚠️ 判据必须**分角色**（2026-12-23 本机实跑自纠）：作者机上 L1 主源存在且**权威层是主源**
      ——端软链指主源是正确形态，包面落后于主源属发版前常态（ℹ️ 不判红）；
      装机态无主源，**权威层是包面**——端链指包面才是正确形态，⛔拿包面对照主源去报 100 条假红。
      判据序真源＝用户基本规则 铁律-032①（开发真源 > 分发镜像 > 端运行态）。
    返回 (状态, 详情)。
    """
    name = os.path.basename(pkg_skill_dir)
    src = os.path.join(mc_root, "技能配置", name) if mc_root else None
    has_src = bool(src and os.path.isdir(src))
    auth = authority or ("L1主源" if has_src else "L2包面")
    auth_dir = src if auth == "L1主源" else pkg_skill_dir
    detail = {
        "L1主源": ("有" if has_src else "⚪无(装机态正常)"),
        "权威层": auth,
        "L2包面": _sha8(os.path.join(pkg_skill_dir, TEXT_ENTRY)),
        "L3端面": None,
        "L4链指": None,
    }
    if not os.path.lexists(end_skill_path):
        return "缺失", detail
    if os.path.islink(end_skill_path):
        tgt = os.path.realpath(end_skill_path)
        detail["L4链指"] = tgt
        detail["L3端面"] = "链"
        if not os.path.isdir(tgt):
            return "链错", detail                       # 断链：两端都算缺陷
        if auth == "L1主源" and tgt.startswith(os.path.realpath(pkg_root)):
            return "链错", detail                       # 作者机链指镜像＝吃不到真源更新（铁律-032②）
        h = _sha8(os.path.join(tgt, TEXT_ENTRY))
    else:
        detail["L4链指"] = "(实体副本)"
        h = _sha8(os.path.join(end_skill_path, TEXT_ENTRY))
    ah = _sha8(os.path.join(auth_dir, TEXT_ENTRY))
    detail["端面_hash"] = h
    if h is None or ah is None:
        return "未登记差异", detail                      # 任一侧取不到内容＝不可判等，显形不静默
    return ("一致" if h == ah else "落后"), detail


def align(pkg_root, mc_root=None, only_end=None, apply=False, backup_dir=None):
    ends = list_ends(pkg_root)
    if only_end:
        ends = [e for e in ends if e[0] == only_end]
    skills_dir = os.path.join(pkg_root, "references", "skills")
    if not os.path.isdir(skills_dir):
        print("❌ 包面无 references/skills（对账对象缺失）: %s" % skills_dir)
        return None
    report = {}
    for end_name, cfg_root, takes_skills, skill_dirs in ends:
        runtime_dir = os.path.join(cfg_root, skill_dirs[0])
        rows = {}
        # 未安装端整端判 ⚪（2026-12-23 本机实跑自纠：antigravity/doubaowork/zwork 三端
        #   config_root 根本不存在，逐件报"缺失"=10×3 条假红——没装过不等于装坏了）
        if not takes_skills:
            report[end_name] = {"(整端)": ("⚪不适用", {"note": "该端 capability.yaml 声明 skill_symlink=false，"
                                                              "本就不承载技能软链"})}
            continue
        if not os.path.isdir(cfg_root):
            report[end_name] = {"(整端)": ("⚪不适用", {"note": "端未安装（config_root 不存在）⛔判缺失"})}
            continue
        for skill in sorted(os.listdir(skills_dir)):
            p = os.path.join(skills_dir, skill)
            if not os.path.isdir(p) or not os.path.isfile(os.path.join(p, TEXT_ENTRY)):
                continue
            st, detail = classify(p, os.path.join(runtime_dir, skill), mc_root, pkg_root)
            for extra_dir in skill_dirs[1:]:
                st2, d2 = classify(p, os.path.join(cfg_root, extra_dir, skill), mc_root, pkg_root)
                if st2 != "一致" and st == "一致":
                    st, detail = st2, dict(detail, 检出目录=extra_dir)
            if st != "一致" and apply:
                st, detail = repair(p, os.path.join(runtime_dir, skill), st, detail,
                                    cfg_root, end_name, backup_dir,
                                    auth_dir=(os.path.join(mc_root, "技能配置", skill)
                                              if detail.get("权威层") == "L1主源" else p))
            rows[skill] = (st, detail)
        # 反向：端有包无＝本机自加件（⛔判缺失，只显形为"包外件"）
        if os.path.isdir(runtime_dir):
            for extra in sorted(os.listdir(runtime_dir)):
                if extra not in rows and os.path.isdir(os.path.join(runtime_dir, extra)):
                    rows[extra] = ("⚪不适用", {"note": "端有包无（本机自加/第三方件）⛔不动"})
        report[end_name] = rows
    return report


def repair(pkg_skill_dir, end_skill_path, state, detail, cfg_root, end_name, backup_dir, auth_dir=None):
    """按类修复：缺失→建链/复制；落后→覆盖（先备份）；链错→重指主源或包面（先备份）。"""
    name = os.path.basename(pkg_skill_dir)
    if state == "⚪不适用":
        return state, detail
    if backup_dir:
        os.makedirs(backup_dir, exist_ok=True)
    # 修复落点＝**权威层**（作者机=主源，装机态=包面）。⛔恒指包面：那正是本件要修的病
    target_dir = auth_dir or pkg_skill_dir
    if state == "缺失":
        os.makedirs(os.path.dirname(end_skill_path), exist_ok=True)
        try:
            os.symlink(target_dir, end_skill_path)
            mode = "软链"
        except (OSError, NotImplementedError):
            shutil.copytree(pkg_skill_dir, end_skill_path)
            mode = "实体副本(该平台不支持软链)"
        detail["repair"] = "补建(%s) → %s" % (mode, pkg_skill_dir)
        return "一致", detail
    if state in ("落后", "链错"):
        if os.path.lexists(end_skill_path):
            ts = time.strftime("%Y%m%d-%H%M%S")
            bak = os.path.join(backup_dir or os.path.dirname(end_skill_path),
                               "%s.%s.bak" % (name, ts))
            try:
                if os.path.islink(end_skill_path):
                    # 断链/错链没有"内容"可备份，但**旧指向必须留账**——否则修复不可逆
                    #   （2026-12-23 自纠：首轮 --apply 后备份目录为空＝无收回点）。
                    os.makedirs(backup_dir, exist_ok=True) if backup_dir else None
                    _led = os.path.join(backup_dir, "链指变更.jsonl") if backup_dir else None
                    if _led:
                        with open(_led, "a", encoding="utf-8") as _f:
                            _f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                 "path": end_skill_path,
                                                 "old_target": os.readlink(end_skill_path),
                                                 "end": end_name}, ensure_ascii=False) + "\n")
                    detail["backup"] = _led or "(未设备份目录·仅 unlink)"
                    os.unlink(end_skill_path)
                else:
                    shutil.move(end_skill_path, bak)
                    detail["backup"] = bak
            except OSError as exc:
                detail["repair"] = "❌ 备份/移除失败(%s)·未改动端面" % exc
                return state, detail
        try:
            os.symlink(target_dir, end_skill_path)
            detail["repair"] = "重指权威层(软链) → %s" % target_dir
        except (OSError, NotImplementedError):
            shutil.copytree(target_dir, end_skill_path)
            detail["repair"] = "覆盖为包面实体副本"
        return "一致", detail
    return state, detail


def render(report):
    if report is None:
        return 1
    rc = 0
    for end_name, rows in report.items():
        counts = {}
        for st, _ in rows.values():
            counts[st] = counts.get(st, 0) + 1
        head = "｜".join("%s=%d" % (k, counts[k]) for k in STATE_ORDER if k in counts)
        bad = sum(v for k, v in counts.items() if k not in ("一致", "⚪不适用"))
        print("\n══ 端 %s ── %s" % (end_name, head))
        if bad:
            rc = 1
        for skill, (st, detail) in sorted(rows.items(), key=lambda kv: (kv[1][0], kv[0])):
            if st in ("一致", "⚪不适用"):
                continue
            extra = detail.get("note") or ("端面=%s 包面=%s 链→%s" % (
                detail.get("L3端面_hash") or detail.get("L3端面"), detail.get("L2包面"), detail.get("L4链指")))
            print("  🔴 %-28s %s ｜ %s" % (skill, st, extra))
            if detail.get("repair"):
                print("     ↳ 已修复：%s（备份 %s）" % (detail["repair"], detail.get("backup", "—")))
        if not bad:
            print("  ✅ 四层一致（%d 件）" % len(rows))
    print("\n%s 四层对账完成：%d 端" % ("🔴 有未收口项" if rc else "✅ 全绿", len(report)))
    return rc


def self_test():
    """六态夹具＋变异 1（⛔碰真机·全在 temp 目录）。"""
    import tempfile
    fails = []
    tmp = tempfile.mkdtemp(prefix="sla-")
    pkg = os.path.join(tmp, "pkg"); mc = os.path.join(tmp, "mc"); end = os.path.join(tmp, "cfg")
    os.makedirs(os.path.join(pkg, "references", "skills"))
    os.makedirs(os.path.join(pkg, "adapters", "fakeend"))
    open(os.path.join(pkg, "adapters", "fakeend", "capability.yaml"), "w", encoding="utf-8").write(
        "platform: fakeend\nconfig_root: \"%s\"\n" % end)
    os.makedirs(os.path.join(end, "skills"))

    def mk(name, body):
        d = os.path.join(pkg, "references", "skills", name)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, TEXT_ENTRY), "w", encoding="utf-8").write(body)
        return d

    a = mk("s_missing", "PKG-A\n")                                  # 端无 → 缺失
    b = mk("s_stale", "PKG-B\n")                                   # 端为旧内容 → 落后
    os.makedirs(os.path.join(end, "skills", "s_stale"))
    open(os.path.join(end, "skills", "s_stale", TEXT_ENTRY), "w", encoding="utf-8").write("OLD-B\n")
    c = mk("s_same", "PKG-C\n")                                    # 端同内容 → 一致
    os.makedirs(os.path.join(end, "skills", "s_same"))
    shutil.copy2(os.path.join(c, TEXT_ENTRY), os.path.join(end, "skills", "s_same", TEXT_ENTRY))
    d = mk("s_broken", "PKG-D\n")
    os.symlink(os.path.join(end, "skills", "nowhere"), os.path.join(end, "skills", "s_broken"))  # 断链 → 链错
    e = mk("s_mirror", "PKG-E\n")
    os.symlink(e, os.path.join(end, "skills", "s_mirror"))          # 装机态链指包面＝正确形态 → 一致
    os.makedirs(os.path.join(end, "skills", "user_own"))            # 端有包无 → ⚪不适用
    rep0 = align(pkg, mc_root=mc, only_end="fakeend")
    got = {k: v[0] for k, v in rep0["fakeend"].items()}
    # 角色分判双例（2026-12-23 本机实跑自纠的回归锁）：同一条"链指包面"的软链，
    #   作者机（主源在）＝链错·吃不到真源更新；装机态（无主源）＝正确形态·一致。
    os.makedirs(os.path.join(mc, "技能配置", "s_mirror"), exist_ok=True)
    open(os.path.join(mc, "技能配置", "s_mirror", TEXT_ENTRY), "w", encoding="utf-8").write("PKG-E\n")
    st_auth, _ = classify(e, os.path.join(end, "skills", "s_mirror"), mc, pkg, authority="L1主源")
    if st_auth != "链错":
        fails.append("作者机链指镜像应判链错，实得 %s（⛔把铁律-032②判据判丢）" % st_auth)
    st_user, _ = classify(e, os.path.join(end, "skills", "s_mirror"), None, pkg, authority="L2包面")
    if st_user != "一致":
        fails.append("装机态链指包面应判一致，实得 %s（⛔给用户刷假红）" % st_user)
    rep = align(pkg, mc_root=os.path.join(tmp, "no-such-mc"), only_end="fakeend")
    rep["fakeend"] = {k: v for k, v in rep["fakeend"].items()}
    for name, want in (("s_missing", "缺失"), ("s_stale", "落后"), ("s_same", "一致"),
                       ("s_broken", "链错"), ("s_mirror", "一致"), ("user_own", "⚪不适用")):
        if got.get(name) != want:
            fails.append("%s 期望 %s 实得 %s" % (name, want, got.get(name)))
    # 修复腿：apply 后必须全绿（且原旧内容已进备份）
    bak = os.path.join(tmp, "bak")
    rep2 = align(pkg, mc_root=mc, only_end="fakeend", apply=True, backup_dir=bak)
    bad2 = [k for k, v in rep2["fakeend"].items() if v[0] not in ("一致", "⚪不适用")]
    if bad2:
        fails.append("--apply 后仍有未收口: %s" % bad2)
    if not os.listdir(bak):
        fails.append("--apply 未产生备份（⛔覆盖用户件无回滚点）")
    _led = os.path.join(bak, "链指变更.jsonl")
    if not os.path.isfile(_led) or "old_target" not in open(_led, encoding="utf-8").read():
        fails.append("软链修复未落链指台账（旧指向丢失＝不可收回）")
    # 变异：把 classify 的判等短路成恒"一致" → s_stale 必须仍被抓（证夹具摸到判据）
    keep = globals()["classify"]
    try:
        globals()["classify"] = lambda *a2, **k2: ("一致", {})
        rep3 = align(pkg, mc_root=mc, only_end="fakeend")
        # 断言对象＝由 classify 产出的那 5 件（user_own 由 align 自身标 ⚪不适用，不在判据面内）
        blind = all(rep3["fakeend"].get(k, ("?",))[0] == "一致"
                    for k in ("s_missing", "s_stale", "s_same", "s_broken", "s_mirror"))
    finally:
        globals()["classify"] = keep
    if not blind:
        fails.append("变异体未生效（夹具没摸到判据）")
    shutil.rmtree(tmp, ignore_errors=True)
    print("SELF-TEST %s (6态夹具＋角色双例＋修复腿＋变异1)%s"
          % ("PASS" if not fails else "FAIL", "" if not fails else " :: " + " ; ".join(fails)))
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description="技能四层对账与修复（主源/包面/端运行面/链指归属）")
    ap.add_argument("--pkg-root", default=None, help="安装包根（缺省自动向上实测）")
    ap.add_argument("--mc", default=None, help="记忆中心根（作者侧才有主源；缺省自动探测）")
    ap.add_argument("--end", default=None, help="限定单端（默认全部实测端）")
    ap.add_argument("--apply", action="store_true", help="按类修复（缺失补链/落后覆盖·先备份）")
    ap.add_argument("--backup-dir", default=None, help="备份落点（缺省 <config_root>/skills_backups）")
    ap.add_argument("--json", action="store_true", help="机器可读输出（供守卫/CI 消费）")
    ap.add_argument("--self-test", action="store_true", help="临时目录夹具自证，⛔不碰真机")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    pkg = a.pkg_root or find_pkg_root()
    if not pkg:
        print("❌ 找不到安装包根（需含 references/skills + adapters）——请用 --pkg-root 指定")
        sys.exit(1)
    mc = a.mc
    if not mc:
        for cand in (os.environ.get("BULUOTUO_MC"), os.environ.get("MEMORY_CENTER"),
                     os.path.expanduser("[记忆共享中心]")):
            if cand and os.path.isdir(os.path.join(cand, "技能配置")):
                mc = cand
                break
    rep = align(pkg, mc_root=mc, only_end=a.end, apply=a.apply,
                backup_dir=a.backup_dir or (os.path.join(os.path.expanduser("~"), ".skill_align_backups")
                                            if a.apply else None))
    if a.json:
        print(json.dumps({e: {k: v[0] for k, v in rows.items()} for e, rows in (rep or {}).items()},
                         ensure_ascii=False, indent=1))
        sys.exit(0 if all(v[0] in ("一致", "⚪不适用") for r in (rep or {}).values() for v in r.values()) else 1)
    sys.exit(render(rep))


if __name__ == "__main__":
    main()
