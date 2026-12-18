#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
content-gate.py — 布洛陀发布包『内容门禁』
==========================================================

第一性原理
----------
路径脱敏（deident_only）只能把 /Users/<name>/ 换成 ~/，管不住正文里的
真实感数据。发布模板应当只含 {占位符} 与 #000 演示条目——任何带真实
日期戳、连续计数、进度分数、私有实例名、账号名、或长数字块的内容，
都是『开发测试阶段遗留的样例数据』，不应随包分发。

本门禁读取 contamination-signatures.json（遗留样例数据特征库 + 结构检查
配置），扫描发布包，命中即拒绝发布（退出码 1）。两道检查：
1. 文本特征（global_patterns/targets）——遗留样例数据，不应随包分发；
2. 结构检查（structural_checks·仅全包模式生效）——文件系统级缺陷：
   0 字节主名、12 位 hex 副本（同步/写入中断残留）、已知测试残渣名、
   版本三标记漂移（version.md / CHANGELOG 最新条目 / 执行文件 frontmatter）。
这是版本号门禁之外的第二、三道闸——版本号防漂移，文本门禁防样例数据
外泄，结构门禁防损坏包与混合版本发货（2026-09-20 群友 V1.6 实装反馈
驱动新增：其安装包内现 72 个 0 字节主名 + 72 个 hex 副本）。

用法
----
    python3 content-gate.py                 # 扫描发布包，命中则退出码 1
    python3 content-gate.py --package DIR    # 指定包根目录
    python3 content-gate.py --json           # 机器可读输出
    python3 content-gate.py --quiet          # 只输出结论行
    python3 content-gate.py --file X --content Y   # 单文件/待写内容模式
        （release-guard 钩子用·仅文本特征·结构检查不适用）

依赖：仅标准库。特征库默认取同目录 contamination-signatures.json。
发布前强制调用：generate_release.py 生成器已内置本门禁全包扫描为守卫6，
不依赖人记得手动跑。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

# Windows 控制台默认非 UTF-8(cp1252)，强制 stdout/stderr 用 UTF-8，
# 否则 print emoji/中文(✅🔍⚠️) 会 UnicodeEncodeError 崩溃。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

THIS_DIR = Path(__file__).resolve().parent
DEFAULT_SIGNATURES = THIS_DIR / "contamination-signatures.json"
DEFAULT_PACKAGE = Path(os.path.expanduser(
    os.path.expanduser("[记忆共享中心]/发布库/五层记忆系统/布洛陀-多平台安装包")
))  # 2026-09-30 退役断线：手跑默认扫唯一发布线（generate_release 显式传参优先）


def _load_signatures(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _read_text(path: Path) -> str:
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return f.read()
    except (UnicodeDecodeError, ValueError, OSError):
        return ""


def _scan_text(text: str, patterns: list) -> list:
    """返回命中列表：[(pattern_id, desc, 首个命中行号, 命中片段)]。"""
    hits = []
    for pat in patterns:
        rx = re.compile(pat["regex"])
        m = rx.search(text)
        if m:
            line_no = text.count("\n", 0, m.start()) + 1
            snippet = m.group(0).replace("\n", "\\n")[:60]
            hits.append((pat["id"], pat.get("desc", ""), line_no, snippet))
    return hits


# ── 结构检查（文件系统级·仅全包模式）────────────────────────────────────
# 2026-09-20 群友 V1.6 实装反馈驱动：文本特征管不住"文件本身坏了"——
# 0 字节主名 + hex 副本是分发/写入中断的形态，版本三标记漂移是混合版本
# 发货的形态。配置驱动（contamination-signatures.json → structural_checks），
# 新增检查类型只改 JSON 不改代码。

def _walk_files(pkg_root: Path):
    """遍历包内全部文件（排除 .git/__pycache__ 内部件）。"""
    for p in sorted(pkg_root.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or ".git" in p.parts:
            continue
        yield p


def _frontmatter_version(text: str):
    m = re.search(r'^version:\s*"?([^"\s]+)"?', text, re.MULTILINE)
    return m.group(1) if m else None


# ── 版本轴判据（2026-10-01 修判据·你裁定"不存在发布前/发布后两个版本状态"；
#    2026-10-22 同步《版本命名规范》v3.3——你裁定废止 `[未发布]` 占位备注）────
# 依据《版本命名规范》：§1 版本串统一纯数字（2026-09-01 已废意象后缀），
# §4.1② v3.3 起 CHANGELOG 顶段头**恒写具体版本号**（改完即进位），发布状态
# 由 LAST-PUBLISHED 锚行承载——发版那一刻只移锚行，段头不再 relabel。
# 原实现把 `[未发布]` 当成与 version.md 竞争的"版本串"，于是：
#   ① 任何尚未发布的包 100% 报 version-drift（真包实测 1 红 + 连带 4 处 label-miss）；
#   ② 有人为消红把状态塞进版本串（version.md=2.0.0-dev）⇒ 状态住了两个载体、
#      且 `-dev` 会随归档文件名叫成 `V2.0.0-dev.zip`（用户可见）⇒ 宣称位反而更乱。
# 现判据：版本串必须纯数字 X.Y(.Z)，带后缀即红；段头行残留"未发布/占号"注记
#   且该号已发布 ⇒ version-changelog-stale-mark 开火（2.2.9 账实错案根治腿）。
_UNRELEASED_MARKS = {"未发布", "unreleased"}
_STALE_MARK_RX = re.compile("未发布|占号")
_VERSION_PURE_RX = re.compile(r"\d+\.\d+(?:\.\d+)?")


def _is_version_str(s):
    """纯数字版本号（X.Y 或 X.Y.Z）为真；含 -dev / + 等状态后缀为假。"""
    return bool(_VERSION_PURE_RX.fullmatch((s or "").strip()))


def _is_unreleased_mark(s):
    """CHANGELOG 顶段头是否为历史遗留的裸未发布状态词（v3.3 前旧形态·豁免比对）。"""
    return (s or "").strip().lower() in _UNRELEASED_MARKS


def structural_scan(pkg_root: Path, sig: dict) -> list:
    """结构检查：0 字节主名 / 12 位 hex 副本 / 测试残渣名 / 版本三标记漂移。
    返回与文本特征同构的 findings 列表（scope=structural）。"""
    cfg = sig.get("structural_checks", {})
    findings = []

    def add(cid: str, desc: str, rel: str, extra: str = ""):
        findings.append({
            "scope": "structural", "file": rel, "pattern": cid,
            "desc": desc, "line": 0, "snippet": extra,
        })

    # 1) 0 字节主名（allow_names 例外·如 .gitkeep 约定空文件）
    c = cfg.get("zero_byte_files", {})
    if c.get("enabled"):
        allow = set(c.get("allow_names", []))
        for p in _walk_files(pkg_root):
            try:
                if p.stat().st_size == 0 and p.name not in allow:
                    add("zero-byte-file", c.get("desc", ""),
                        str(p.relative_to(pkg_root)), "0 字节")
            except OSError:
                pass

    # 2) 12 位 hex 副本名（同步/写入中断残留）
    c = cfg.get("hash_copy_suffix", {})
    if c.get("enabled"):
        rx = re.compile(c.get("regex", r"-[0-9a-f]{12}\.[^./]+$"))
        for p in _walk_files(pkg_root):
            if rx.search(p.name):
                add("hash-copy-suffix", c.get("desc", ""),
                    str(p.relative_to(pkg_root)), p.name)

    # 3) 已知测试残渣文件名（证据驱动·见一个加一个）
    c = cfg.get("residue_names", {})
    if c.get("enabled"):
        names = set(c.get("names", []))
        for p in _walk_files(pkg_root):
            if p.name in names:
                add("residue-name", c.get("desc", ""),
                    str(p.relative_to(pkg_root)), p.name)

    # 4) 版本三标记一致（version.md = CHANGELOG 顶条 = 执行文件 frontmatter）
    #    2026-10-01 修判据：[未发布] 段头属 §4.1 授权的状态标记，不参与版本串比对；
    #    version.md 带状态后缀（-dev/+…）单独开火 version-state-suffix（一因一报）。
    c = cfg.get("version_consistency", {})
    if c.get("enabled"):
        marks = {}
        vf_name = c.get("version_file", "version.md")
        vf = pkg_root / vf_name
        ssot_pure = True
        if vf.is_file():
            v = _frontmatter_version(_read_text(vf))
            if v:
                marks[vf_name] = v
                if not _is_version_str(v):
                    ssot_pure = False
                    add("version-state-suffix",
                        "版本串必须纯数字 X.Y(.Z)（《版本命名规范》§1 已废一切后缀）。"
                        "发布状态由 CHANGELOG 的 LAST-PUBLISHED 锚行承载（§4.1② v3.3：顶段头恒写具体号）。"
                        "实测后果：一处 -dev 连带制造 version-drift + 4 处 label-miss 共 5 红，"
                        "并让归档名变成 V2.0.0-dev.zip（用户可见）",
                        vf_name, "version.md=" + v)
        cf_name = c.get("changelog_file", "CHANGELOG.md")
        cf = pkg_root / cf_name
        if cf.is_file():
            m = re.search(r"^##\s*\[([^\]]+)\]", _read_text(cf), re.MULTILINE)
            if m:
                top = m.group(1).strip()
                if _is_unreleased_mark(top):
                    pass  # v3.3 前旧形态裸[未发布]段头——豁免比对；发布态错账由 stale-mark 腿兜住
                elif not _is_version_str(top):
                    add("version-changelog-head-bad",
                        "CHANGELOG 顶段头既不是 [未发布] 状态词、也不是纯版本号 X.Y(.Z)——"
                        "升级检测与三标记比对都从这里取号，形态非法＝这两项检查失明",
                        cf_name, "顶段头=[" + top + "]")
                else:
                    marks[cf_name] = top
        # 4b) 已发布号段头残留"未发布/占号"注记（v3.3 废止令的机检腿）
        #     病根实证 2026-10-22：2.2.9 已发 GitHub release，段头仍挂"占号·⛔未发布"
        #     被 WorkBuddy 检出——①取号正则只读方括号内，括号外注记门禁历来看不见；
        #     ②v3.3 废止占位备注时只改了规范文档，本门禁判据注释与逻辑没跟批。
        cl_text = _read_text(cf) if cf.is_file() else ""
        lp = re.search(r"LAST-PUBLISHED:\s*(\d+\.\d+(?:\.\d+)?)", cl_text)
        hm = re.search(r"^##\s*\[[^\]]+\].*$", cl_text, re.MULTILINE)
        if lp and hm and _STALE_MARK_RX.search(hm.group(0)):
            add("version-changelog-stale-mark",
                "段头版本已发布（LAST-PUBLISHED=%s），段头行仍带\"未发布/占号\"注记——"
                "《版本命名规范》§4.1② v3.3 已废止占位备注，对外读者账实误导（2.2.9 案同型）。"
                "发版封口动作=删段头注记+上移 LAST-PUBLISHED 锚行" % lp.group(1),
                cf_name, hm.group(0)[:80])
        ff_name = c.get("frontmatter_file", "")
        if ff_name:
            ff = pkg_root / ff_name
            if ff.is_file():
                v = _frontmatter_version(_read_text(ff))
                if v:
                    marks[ff_name] = v
        if len(marks) >= 2 and len(set(marks.values())) > 1:
            detail = " / ".join(f"{k}={v}" for k, v in marks.items())
            add("version-drift", c.get("desc", ""), detail)

        # 4b) 用户可见版本文案声称必须含 SSOT 版本（label_claims·存在性检查）
        # {version} 占位符 → re.escape 后的 SSOT 版本值（防正则元字符误伤）
        # 2026-10-01：SSOT 含状态后缀时跳过本项——真因已由 version-state-suffix 报出，
        #   此处再报 4 条衍生红只是把"宣称位没抄对"的同一个因拆成噪声（一因一报）。
        #   ⛔ 不是放松：后缀修回纯数字后本项照常全量开火（夹具 T4 证承重）。
        lc = c.get("label_claims", {})
        if lc.get("enabled") and ssot_pure:
            ssot = marks.get(vf_name)
            if ssot:
                for item in lc.get("files", []):
                    rel_path = item.get("path", "")
                    rx_tpl = item.get("regex", "")
                    if not rel_path or not rx_tpl:
                        continue
                    f = pkg_root / rel_path
                    if not f.is_file():
                        continue
                    rx = re.compile(rx_tpl.replace("{version}", re.escape(ssot)))
                    if not rx.search(_read_text(f)):
                        add("version-label-miss", lc.get("_comment", ""), rel_path,
                            f"缺 SSOT 版本声称 {ssot}（regex: {rx_tpl}）")

    # 5) 禁入文件名模式（本体数据类·类级拦截·2026-09-30 隐私抢救根治）
    # 背景：HEXACO 本体数据（作答/向量/观察者/校准/互照报告）曾共 142 件漏入 git、
    #       616 件滞留包内——根因=门禁只认「模板样例数据」特征，不认「作者本体数据类文件名」。
    # 判据：类级正则（不含具体日期/批次）→ 未来任何批次的同类文件自动拦截，不靠人工逐次清理
    #       （配套：.gitignore v4 全局同源规则 + 源侧隔离，三处同源防复发）。
    c = cfg.get("forbidden_name_patterns", {})
    if c.get("enabled"):
        for rule in c.get("rules", []):
            rx = re.compile(rule.get("regex", r"(?!x)x"))
            for p in _walk_files(pkg_root):
                if rx.search(p.name):
                    add(rule.get("id", "forbidden-name"),
                        rule.get("desc", c.get("desc", "")),
                        str(p.relative_to(pkg_root)), p.name)

    return findings


def personal_path_findings(pkg_root: Path, wl_path=None) -> list:
    """个人路径白名单对账（v1.3.0·2026-09-20·事前变换漏网的出包机械拦截层）。

    背景：content-gate 特征库不含「个人AI档案」路径字面量（2026-09-20 16:23 实锤）
    ——变换规则(relocate/deident)漏新形态时，出包环节此前零机械拦截。
    白名单外新文件含「个人AI档案」→ findings（拒发）。
    白名单: personal-path-whitelist.json（当日人工定性结论固化·53 文件四类）。
    判据单一真源 = personal_path_audit.scan（同目录·命令行/本门禁两入口共用）。
    `wl_path` 形参仅供 `--self-test` 夹具注入合成台账，默认仍是同目录正式白名单。
    fail-closed：审计器/白名单缺失 → **发布链侧**返回 findings 拒发（拒绝盲放）。
    装机端例外（2026-11-12 根治）：包只分发本件单文件（其审计器+白名单台账裁定不入包），
    用户机上这条红线保护的对象（作者隐私）根本不存在，硬拒发=给用户一条无法执行的指令。
    故以「同目录是否有 mirror-manifest.json」区分发布链/装机副本：装机副本显形跳过并
    打 stderr 告警（⚠️ 非通过），发布链仍 fail-closed——与本文件 unmanaged_inventory
    「台账缺失→[]（不误伤）」同一判据形态。
    """
    release_chain = (Path(__file__).resolve().parent / "mirror-manifest.json").exists()

    def _skip_if_installed_copy(why: str):
        if release_chain:
            return None
        print(f"⚠️ 个人路径腿跳过：{why}（装机副本·本腿在发布链侧才真跑·⚠️ 非通过）", file=sys.stderr)
        return []

    try:
        import personal_path_audit
    except ImportError:
        if (s := _skip_if_installed_copy("审计器 personal_path_audit.py 未随包分发")) is not None:
            return s
        return [{"pattern": "personal_path_audit_missing", "file": "<gate>",
                 "desc": "个人路径审计器缺失——发布机必须部署 personal_path_audit.py（拒发）"}]
    wl_path = Path(wl_path) if wl_path else (Path(__file__).resolve().parent / "personal-path-whitelist.json")
    if not wl_path.exists():
        if (s := _skip_if_installed_copy(f"白名单不存在: {wl_path}")) is not None:
            return s
        return [{"pattern": "personal_path_whitelist_missing", "file": "<gate>",
                 "desc": f"白名单不存在: {wl_path}——拒绝盲放（先定性建白名单再出包）"}]
    try:
        hits = personal_path_audit.scan(str(pkg_root))
        allowed = set(json.load(open(wl_path, encoding="utf-8")).get("files", {}))
    except Exception as e:
        return [{"pattern": "personal_path_audit_broken", "file": "<gate>",
                 "desc": f"个人路径审计器故障: {e}——fail-closed 拒发（修好再出包）"}]
    return [{"pattern": "personal_path_new_file", "file": f,
             "desc": f"白名单外新出现「个人AI档案」×{n}——定性后:合法保留入白名单(留痕)/否则修源侧走 relocate 占位化"}
            for f, n in sorted(hits.items()) if f not in allowed]


_NA_LEG = 2  # 夹具腿对外合法出口之一：本上下文不适用（⚪ 非通过、非失败）


def _fixture_leg_context() -> str:
    """夹具腿上下文："installed"（端上装机副本）/"release"（发布链）/"chain_broken"（作者机发布链破损）。

    ⛔不拿「同目录有无 mirror-manifest.json」单信号自证——那是自我循环：manifest 一旦在作者机上
    丢失，本应炸红的降级会被自己判成"装机态"从而变 N/A（把保护吞掉）。第二信号取作者侧专属件
    generate_release.py（不在 mirror-manifest 任何 pkg 面里 ⇒ 装机副本必无、发布链必有）。
    """
    _here = Path(__file__).resolve().parent
    _author = (_here / "generate_release.py").exists()
    _chain = (_here / "mirror-manifest.json").exists()
    if _author and _chain:
        return "release"
    return "chain_broken" if _author else "installed"


def _selftest_personal_path() -> int:
    """个人路径白名单腿 双向夹具（2026-11-12 补·安装包对齐轮当晚立的债）。

    当晚对「守卫编写规范.md」做了白名单定性（12 处逐条实读），但这条豁免通道本身没有
    任何正/负例：判据一旦被改松、或键形被写错，下一次发布照样全绿——绿灯证明不了开机。
    本夹具验五件事（合成件，⛔不碰真台账）：
      1 负例必红：白名单外文件含「个人AI档案」→ 必出 finding（拒发）
      2 正例必绿：同件以 scan() 返回的 pkg-relative 形态入册 → 必静默
      3 形态敏感：同件以**绝对路径形态**入册 → 仍必红（键形错=登记了却零保护，
        且不会报错，只给假绿——今晚最可能重犯的坑）
      4 fail-closed：白名单文件缺失 → 必出 whitelist_missing，⛔不得静默 []
      5 发布链门：mirror-manifest.json 必须在位——它一旦丢失，本腿在作者机上
        静默 return []（跳过≠通过），这条断言把"跳过"变成红灯
    上下文分流（2026-11-12 包面实测补）：装机副本无发布链，本腿按设计走「显形跳过」，
      4 项行为断言没有被测对象——硬跑只会打 4 个 ❌ 假红（谎报仪器坏了），故显式 ⚪ N/A。
    """
    if _fixture_leg_context() == "installed":
        print("  ⚪ 个人路径白名单腿 N/A（装机副本无作者侧发布链件·本腿只在发布链真跑·⚪ 非通过）")
        return _NA_LEG
    import shutil
    import tempfile
    fails = []
    rel = "references/templates/记忆蓝图/夹具件.md"
    d = Path(tempfile.mkdtemp(prefix="pp_selftest_"))

    def _assert(tag, cond, detail=""):
        print(("  ✅ " if cond else "  ❌ ") + tag + ("" if cond else " — " + detail))
        if not cond:
            fails.append(tag)

    try:
        target = d / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("本件引用 [记忆共享中心]/情境层/动态状态快照.md 作为反例。\n", encoding="utf-8")

        def _mk(name, files):
            p = d / name
            p.write_text(json.dumps({"files": files}, ensure_ascii=False), encoding="utf-8")
            return p

        _assert("发布链门 mirror-manifest.json 在位（缺=本腿静默跳过）",
                (Path(__file__).resolve().parent / "mirror-manifest.json").exists(),
                "同目录无 mirror-manifest.json → personal_path_findings 走装机副本分支返回 []")

        a = personal_path_findings(d, _mk("unlisted.json", {}))
        _assert("负例必红（白名单外→finding）",
                len(a) == 1 and a[0]["file"] == rel and a[0]["pattern"] == "personal_path_new_file",
                "实得 %s" % a)

        b = personal_path_findings(d, _mk("ok.json", {rel: {"cat": "doc_history"}}))
        _assert("正例必绿（pkg-relative 键入册→静默）", b == [], "实得 %s" % b)

        c = personal_path_findings(d, _mk("absform.json", {str(target): {"cat": "doc_history"}}))
        _assert("形态敏感（绝对路径键入册→仍必红）",
                len(c) == 1 and c[0]["file"] == rel,
                "键形写错却被当成已登记=假绿，实得 %s" % c)

        e = personal_path_findings(d, d / "不存在的台账.json")
        _assert("fail-closed（台账缺失→whitelist_missing 非空）",
                len(e) == 1 and e[0]["pattern"] == "personal_path_whitelist_missing",
                "静默放行=改松判据的免费通道，实得 %s" % e)
    finally:
        shutil.rmtree(d, ignore_errors=True)

    if fails:
        print("SELF-TEST RED: 个人路径白名单腿 %d 项未过" % len(fails))
        return 1
    print("SELF-TEST GREEN: 个人路径白名单腿 负例1+正例1+形态敏感1+fail-closed1+发布链门1 全过")
    return 0




# ── 纳管面对账（2026-10-13 判据洞根治：checker扫描面必须=纳管面∪豁免面 · 分阶段advisory）──
_UNM_MANIFEST = Path(__file__).resolve().parent / "mirror-manifest.json"
_UNM_EXEMPT = Path(__file__).resolve().parent / "unmanaged-exemptions.json"
_UNM_HARD_SINCE = None   # 填"YYYY-MM-DD"后未纳管未豁免=计入findings拒发（存量定性期满翻转）

def unmanaged_inventory(pkg_root: Path) -> list:
    """包内 既无manifest条目 又无豁免台账 的文件相对路径清单。台账缺失→[]（不误伤）。"""
    try:
        manifest = json.loads(_UNM_MANIFEST.read_text(encoding="utf-8"))
        es = manifest.get("entries", [])
    except Exception:
        return []
    PK = Path(os.path.expanduser(str(pkg_root)))
    try:
        # v0.2（2026-12-12）：manifest 侧 rel 同样归一——Windows relpath 出反斜杠，
        # 与归一后的 walk rel（POSIX 斜杠）比对须两侧同形（夹具实证：只归一 walk 侧仍漏）。
        rels_single = {os.path.normpath(os.path.relpath(os.path.expanduser(e["pkg"]), PK)).replace("\\", "/")
                       for e in es if e.get("pkg")}
        rels_dir = [os.path.normpath(os.path.relpath(os.path.expanduser(e["pkg_dir"]), PK)).replace("\\", "/")
                    for e in es if e.get("pkg_dir")]
    except Exception:
        return []
    package_only_files = set()
    for key in ("package_only_files_v2", "excluded_package_only_files", "package_owned"):
        package_only_files.update(str(x) for x in manifest.get(key, []) if isinstance(x, str))
    package_only_dirs = [str(x).rstrip("/") for x in manifest.get("package_only_dirs_v2", [])
                         if isinstance(x, str) and str(x).rstrip("/")]
    exempt_pats = []
    if _UNM_EXEMPT.exists():
        try:
            raw_pats = json.loads(_UNM_EXEMPT.read_text(encoding="utf-8")).get("patterns", [])
            for item in raw_pats:
                if isinstance(item, str) and item:
                    exempt_pats.append(item)
                elif isinstance(item, dict):
                    pat, reason = item.get("pattern"), item.get("reason")
                    if isinstance(pat, str) and pat and isinstance(reason, str) and reason.strip():
                        exempt_pats.append(pat)
        except Exception:
            exempt_pats = []
    import fnmatch
    out = []
    for r, _d, fs in os.walk(PK):
        for f in fs:
            if f.endswith(".pyc") or "__pycache__" in r or f == ".DS_Store":
                continue
            # v0.2（2026-12-12 WB端反馈#12 第三项根治）：rel 先 normpath 归一再统一 POSIX 斜杠——
            # Windows 下 os.path.relpath 出反斜杠，而 manifest 侧与 `d + "/"` 判据全按 `/` 书写
            # ⇒ 目录排除/单件对账在 Windows 整体失效（夹具实证·guards阶段证据文件）。
            rel = os.path.normpath(os.path.relpath(os.path.join(r, f), PK)).replace("\\", "/")
            if (rel in rels_single or rel in package_only_files
                    or any(rel.startswith(d + "/") for d in rels_dir + package_only_dirs)):  # rel 已 normpath 归一（上行）·两侧同形
                continue
            if any(fnmatch.fnmatch(rel, pat) for pat in exempt_pats):
                continue
            out.append(rel)
    return sorted(out)

def scan_all(pkg_root: Path) -> list:
    """完整包扫描 = 文本特征 + 结构检查 + 个人路径白名单对账。发布前门禁总入口
    （generate_release.py 守卫6 调用；返回 findings 列表，空=通过）。"""
    sig = _load_signatures(DEFAULT_SIGNATURES)
    return scan_package(pkg_root, sig) + structural_scan(pkg_root, sig) + personal_path_findings(pkg_root)


def scan_package(pkg_root: Path, sig: dict) -> list:
    """扫描整个包，返回命中记录列表。"""
    findings = []

    # 1) 全局特征：扫所有 .md（作者署名类正当归属由特征库精确措辞规避）
    global_patterns = sig.get("global_patterns", [])
    if global_patterns:
        for md in sorted(pkg_root.rglob("*.md")):
            if "__pycache__" in md.parts or ".git" in md.parts:
                continue
            text = _read_text(md)
            for pid, desc, ln, snip in _scan_text(text, global_patterns):
                findings.append({
                    "scope": "global",
                    "file": str(md.relative_to(pkg_root)),
                    "pattern": pid, "desc": desc, "line": ln, "snippet": snip,
                })

    # 2) 定点特征：按 target 的 file / file_glob 精确扫描
    for target in sig.get("targets", []):
        patterns = target.get("patterns", [])
        rels = []
        if "file" in target:
            rels = [target["file"]]
        elif "file_glob" in target:
            rels = [str(p.relative_to(pkg_root))
                    for p in sorted(pkg_root.glob(target["file_glob"]))]
        for rel in rels:
            fpath = pkg_root / rel
            if not fpath.exists():
                continue
            text = _read_text(fpath)
            for pid, desc, ln, snip in _scan_text(text, patterns):
                findings.append({
                    "scope": "target",
                    "file": rel,
                    "pattern": pid, "desc": desc, "line": ln, "snippet": snip,
                })
    # 3) 结构检查（文件系统级·仅全包模式）：0字节/hash副本/测试残渣/版本漂移
    findings.extend(structural_scan(pkg_root, sig))
    return findings


def _selftest_unmanaged_exemptions() -> int:
    import tempfile
    global _UNM_MANIFEST, _UNM_EXEMPT
    old_manifest, old_exempt = _UNM_MANIFEST, _UNM_EXEMPT
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "pkg"
            root.mkdir()
            (root / "install_scripts.py").write_text("x = 1\n", encoding="utf-8")
            (root / "other.py").write_text("x = 2\n", encoding="utf-8")
            (root / "pkg.py").write_text("x = 3\n", encoding="utf-8")
            (root / "owned.py").write_text("x = 4\n", encoding="utf-8")
            (root / "excluded.py").write_text("x = 5\n", encoding="utf-8")
            (root / "pkgdir").mkdir()
            (root / "pkgdir" / "inside.py").write_text("x = 6\n", encoding="utf-8")
            manifest = Path(td) / "manifest.json"
            manifest.write_text(json.dumps({
                "entries": [],
                "package_only_files_v2": ["pkg.py"],
                "package_owned": ["owned.py"],
                "excluded_package_only_files": ["excluded.py"],
                "package_only_dirs_v2": ["pkgdir/"],
            }), encoding="utf-8")
            exempt = Path(td) / "exempt.json"
            exempt.write_text(json.dumps({"patterns": [
                {"pattern": "install_scripts.py", "reason": "fixture·包自有"},
                {"pattern": "other.py"},
            ]}, ensure_ascii=False), encoding="utf-8")
            _UNM_MANIFEST, _UNM_EXEMPT = manifest, exempt
            got = unmanaged_inventory(root)
            ok = got == ["other.py"]
            print(("  ✅ " if ok else "  ❌ ") +
                  "纳管豁免 dict schema：有效 pattern+reason 豁免，缺 reason 不豁免且不崩溃 → %s" % got)
            return 0 if ok else 1
    finally:
        _UNM_MANIFEST, _UNM_EXEMPT = old_manifest, old_exempt


def main():
    parser = argparse.ArgumentParser(description="布洛陀发布包 内容门禁")
    parser.add_argument("--package", default=str(DEFAULT_PACKAGE),
                        help="发布包根目录")
    parser.add_argument("--file", default=None,
                        help="单文件模式：只扫这一个文件（pre_tool_call 拦截用，"
                             "避免扫全包把历史遗留当成本次写的风险）")
    parser.add_argument("--content", default=None,
                        help="待写内容模式：直接扫这段即将写入的内容（write_file 的"
                             "content 参数），无需文件已存在即可拦'将要写的内容'")
    parser.add_argument("--signatures", default=str(DEFAULT_SIGNATURES),
                        help="特征库 JSON 路径")
    parser.add_argument("--json", action="store_true", help="机器可读输出")
    parser.add_argument("--quiet", action="store_true", help="只输出结论行")
    parser.add_argument("--self-test", action="store_true",
                        help="判据自测（三条腿都跑）：版本轴=正例必绿+4 类负例必红+3 处变异证承重；"
                             "个人路径白名单腿=负例必红+pkg-relative 正例必绿+绝对路径键仍必红"
                             "+台账缺失 fail-closed+发布链门在位；纳管豁免=dict schema 正负例")
    args = parser.parse_args()

    if args.self_test:
        # 腿清单=本处单一登记处，并对外聚合为一行可机读分数（SELF-TEST LEGS n/N）。
        #   病根（2026-11-12 安装包对齐轮自逮）：调用方旧口径 any("SELF-TEST") 单腿即可满足
        #   =「版本轴腿没跑也算绿」的静默半绿。分数不匹配（n≠N）即红，加腿忘跑会被逮。
        _legs = [("版本轴", _version_selftest()),
                 ("个人路径白名单", _selftest_personal_path()),
                 ("纳管豁免", _selftest_unmanaged_exemptions())]
        _ok = [n for n, rc in _legs if rc == 0]
        _na = [n for n, rc in _legs if rc == _NA_LEG]
        _bad = [n for n, rc in _legs if rc not in (0, _NA_LEG)]
        # 分母=适用腿数（N/A 腿单列不入分母·也不冒充绿灯）
        print("SELF-TEST LEGS %d/%d PASS%s：%s"
              % (len(_ok), len(_ok) + len(_bad),
                 " +%d N/A(%s)" % (len(_na), "+".join(_na)) if _na else "",
                 "+".join(_ok) if _ok else "无适用腿"))
        sys.exit(0 if not _bad else 1)

    sig_path = Path(os.path.expanduser(args.signatures))

    if not sig_path.exists():
        print(f"❌ 特征库不存在: {sig_path}")
        sys.exit(2)

    sig = _load_signatures(sig_path)
    _unm = []

    # 待写内容模式优先：直接扫即将写入的内容（write_file 的 content 参数）
    # 无需文件存在即可拦'将要写的内容'，是 pre_tool_call 拦新文件的正确姿势。
    # 注意：必须优先于 --file 分支——release-guard 会同时传 --content 和 --file
    # （--file 仅用于 target 文件名匹配），若先判 --file 会因文件不存在而误放行。
    if args.content is not None:
        text = args.content
        findings = []
        for pat in sig.get("global_patterns", []):
            for pid, desc, ln, snip in _scan_text(text, [pat]):
                findings.append({
                    "scope": "global", "file": args.file or "<pending-write>",
                    "pattern": pid, "desc": desc, "line": ln, "snippet": snip,
                })
        for target in sig.get("targets", []):
            patterns = target.get("patterns", [])
            tf = target.get("file")
            if tf and args.file and os.path.basename(args.file) == os.path.basename(tf):
                for pid, desc, ln, snip in _scan_text(text, patterns):
                    findings.append({
                        "scope": "target", "file": args.file,
                        "pattern": pid, "desc": desc, "line": ln, "snippet": snip,
                    })
    # 单文件模式：只扫本次要写的文件（release-guard pre_tool_call 调用）
    elif args.file:
        fpath = Path(os.path.expanduser(args.file))
        if not fpath.is_file():
            # pre_tool_call 在 write_file 执行前触发：新建文件尚不存在，
            # 无内容可扫 → 放行（失败放行原则，不误拦未写出的新文件）
            print(f"✅ 内容门禁通过 — 目标文件尚未写出，无可扫内容（特征库 v{sig.get('version')}）")
            sys.exit(0)
        text = _read_text(fpath)
        findings = []
        for pat in sig.get("global_patterns", []):
            for pid, desc, ln, snip in _scan_text(text, [pat]):
                findings.append({
                    "scope": "global", "file": str(fpath),
                    "pattern": pid, "desc": desc, "line": ln, "snippet": snip,
                })
        for target in sig.get("targets", []):
            patterns = target.get("patterns", [])
            tf = target.get("file")
            if tf and fpath.name == os.path.basename(tf):
                for pid, desc, ln, snip in _scan_text(text, patterns):
                    findings.append({
                        "scope": "target", "file": str(fpath),
                        "pattern": pid, "desc": desc, "line": ln, "snippet": snip,
                    })
    else:
        pkg_root = Path(os.path.expanduser(args.package))
        if not pkg_root.is_dir():
            print(f"❌ 包根目录不存在: {pkg_root}")
            sys.exit(2)
        findings = scan_package(pkg_root, sig) + personal_path_findings(pkg_root)
        # 纳管面对账 advisory(只报不拦·_UNM_HARD_SINCE到期翻转拒发)
        _unm = unmanaged_inventory(pkg_root)
        if _unm:
            print(f"⚠️ 纳管面缺口: {len(_unm)} 个包内文件未纳管未豁免（扫描面>纳管面·定性批处理中·清单见 --json detail/unmanaged_list）")

    if args.json:
        print(json.dumps({
            "package": str(pkg_root),
            "signatures_version": sig.get("version"),
            "clean": len(findings) == 0,
            "hit_count": len(findings),
            "findings": findings,
            "unmanaged_count": len(_unm),
            "unmanaged_list": _unm,
        }, ensure_ascii=False, indent=2))
        sys.exit(1 if findings else 0)

    if not findings:
        print(f"✅ 内容门禁通过 — 未发现遗留样例数据（特征库 v{sig.get('version')}）")
        sys.exit(0)

    if not args.quiet:
        print(f"🚫 内容门禁拦截 — 发现 {len(findings)} 处问题（样例数据/结构缺陷）：\n")
        for f in findings:
            loc = f["file"] + (f":{f['line']}" if f.get("line") else "")
            print(f"  [{f['pattern']}] {loc}")
            print(f"      {f['desc']}")
            if f.get("snippet"):
                print(f"      命中: {f['snippet']}")
    print(f"\n🚫 拒绝发布：请先修复上述问题（命中 {len(findings)} 处）")
    sys.exit(1)


# ── 版本轴判据自测（2026-10-01 新增）─────────────────────────────────────
# 三态纪律（门禁必须自证有牙）：
#   正例必绿＝不出现"判据恒红"（否则真包永远红→红警疲劳→真漂移被淹没）；
#   负例必红＝不出现"判据恒绿"（假绿比假红危险：它看起来是"检查跑过了"）；
#   变异必红＝把判据分支逐个短路后，对应正/负例必须翻转（证明这几行真承重，
#   不是注释装饰）。⛔ 变异体若与源文件逐字相同＝自测恒真（本函数显式拒绝该形态）。
_SELFTEST_SIG = {
    "structural_checks": {
        "version_consistency": {
            "enabled": True,
            "version_file": "version.md",
            "changelog_file": "CHANGELOG.md",
            "frontmatter_file": "",
            "desc": "三标记一致",
            "label_claims": {
                "enabled": True, "_comment": "宣称位存在性",
                "files": [{"path": "INSTALL.md",
                           "regex": "布洛陀[\\s]*{version}", "desc": "入口标题"}],
            },
        }
    }
}


def _mk_fixture(root, ver, cl_head, install_claim, last_pub=None):
    """造最小假包：version.md + CHANGELOG 顶段头（可选 LAST-PUBLISHED 锚行）+ INSTALL 宣称位。"""
    p = Path(root)
    (p / "version.md").write_text('version: "%s"\n' % ver, encoding="utf-8")
    anchor = ("<!-- LAST-PUBLISHED: %s (GitHub release v%s) -->\n\n" % (last_pub, last_pub)) if last_pub else ""
    (p / "CHANGELOG.md").write_text("# 变更记录\n\n" + anchor + "## [%s] — 2026-10-01\n\n### 新增\n- x\n"
                                    % cl_head, encoding="utf-8")
    (p / "INSTALL.md").write_text("# 🏮 布洛陀 %s — 多平台安装入口\n" % install_claim,
                                  encoding="utf-8")
    return p


def _ver_findings(scan_fn, root):
    got = scan_fn(Path(root), _SELFTEST_SIG)
    return sorted(f["pattern"] for f in got if f["pattern"].startswith("version-"))


def _version_selftest() -> int:
    import tempfile
    here = Path(__file__).resolve()
    src = here.read_text(encoding="utf-8")

    def _load(mut_from=None, mut_to=None):
        code = src
        if mut_from is not None:
            n = src.count(mut_from)
            if n != 1:
                raise AssertionError("变异锚点命中 %d 次（应为 1）：%r" % (n, mut_from[:40]))
            code = src.replace(mut_from, mut_to)
            if code == src:
                raise AssertionError("变异体与源逐字相同＝自测恒真，拒绝出结论")
        ns = {"__name__": "content_gate_selftest_ns", "__file__": str(here)}
        exec(compile(code, "<cg-selftest>", "exec"), ns)
        return ns["structural_scan"]

    cases = [
        # (名, version.md, CHANGELOG 段头, INSTALL 宣称, 期望开火的 pattern 列表)
        ("T1 未发布态正例（§4.1 状态词不参与比对）", "2.0.0", "未发布", "2.0.0", []),
        ("T2 版本串带状态后缀 -dev", "2.0.0-dev", "未发布", "2.0.0",
         ["version-state-suffix"]),
        ("T3 真漂移不被豁免吞（CHANGELOG 已定号且≠真源）", "2.0.0", "1.7.2", "2.0.0",
         ["version-drift"]),
        ("T4 纯号下宣称位撒谎仍开火（豁免≠总关）", "2.0.0", "未发布", "1.7.2",
         ["version-label-miss"]),
        ("T5 段头形态非法（既非状态词也非版本号）", "2.0.0", "进行中", "2.0.0",
         ["version-changelog-head-bad"]),
        ("T6 预发布正常态（新号已进位未发布·段头干净）", "2.1.0", "2.1.0", "2.1.0", [], "2.0.0"),
        ("T9 旧形态裸[未发布]段头+锚行在（v3.3 后非法）", "2.0.0", "未发布", "2.0.0",
         ["version-changelog-stale-mark"], "2.0.0"),
        ("T7 已发布号段头干净（v3.3 正常形态）", "2.0.0", "2.0.0", "2.0.0", [], "2.0.0"),
        ("T8 已发布号段头仍挂占号注记（2.2.9 案复现）", "2.0.0",
         "2.0.0] — 2026-10-21（占号·⛔未发布：待下次发布批定稿最终号", "2.0.0",
         ["version-changelog-stale-mark"], "2.0.0"),
    ]
    fails = 0
    scan = _load()
    with tempfile.TemporaryDirectory() as td:
        print("── 版本轴判据自测 ──")
        for case in cases:
            name, ver, head, claim, expect = case[:5]
            last_pub = case[5] if len(case) > 5 else None
            root = _mk_fixture(td, ver, head, claim, last_pub)
            got = _ver_findings(scan, root)
            ok = got == sorted(expect)
            print(("  ✅ " if ok else "  ❌ ") + name +
                  " → 开火=%s 期望=%s" % (got or "无", expect or "无"))
            if not ok:
                fails += 1
        # 变异三向：逐条短路判据分支，对应用例必须翻转
        # ⚠️ 变异锚点必须拆成相邻字面量拼接写：整行写死时本函数自身就是源码里的
        #    第二处命中（2026-10-01 自测实跑抓到 count=2），锚点计数判据会失真。
        muts = [
            ("M1 未发布豁免短路",
             "                if _is_unreleased_" "mark(top):",
             "                if False:",
             ("T1", "2.0.0", "未发布", "2.0.0", "version-drift")),
            ("M2 状态后缀判据短路",
             "                if not _is_version_" "str(v):",
             "                if False:",
             ("T2", "2.0.0-dev", "未发布", "2.0.0", "version-state-suffix")),
            ("M3 宣称位腿短路", "        if lc.get(\"enabled\") and ssot_pure:",
             "        if False:", ("T4", "2.0.0", "未发布", "1.7.2", "version-label-miss")),
            ("M4 stale-mark腿短路（负例必红翻转）",
             "        if lp and hm and _STALE_MARK_RX.search(hm.g" "roup(0)):",
             "        if False:",
             ("T8", "2.0.0", "2.0.0] — 2026-10-21（占号·⛔未发布：待下次发布批定稿最终号", "2.0.0",
              "version-changelog-stale-mark", "2.0.0")),
        ]
        print("── 变异测试（证明判据分支承重）──")
        for mname, a, b, mcase in muts:
            _t, ver, head, claim, should_disappear = mcase[:5]
            m_last_pub = mcase[5] if len(mcase) > 5 else None
            try:
                mscan = _load(a, b)
            except AssertionError as exc:
                print("  ❌ %s — 变异锚点失效：%s" % (mname, exc))
                fails += 1
                continue
            root = _mk_fixture(td, ver, head, claim, m_last_pub)
            got = _ver_findings(mscan, root)
            ok = should_disappear not in got
            print(("  ✅ " if ok else "  ❌ ") + "%s — 短路后 %s 应消失，实得 %s"
                  % (mname, should_disappear, got or "无"))
            if not ok:
                fails += 1
    print(("\n🟢 版本轴自测全绿（用例 9 + 变异 4）" if fails == 0
           else "\n🔴 版本轴自测 %d 项失败——判据有假绿/假红，勿据此发货" % fails))
    return 0 if fails == 0 else 1



# ── 布洛陀发布包·路径覆盖层 ──────────────────────────────────
# 装包时安装器生成本机实况的 path_override.py，把上面这些
# **作者态落点**（"[记忆共享中心]/…"）改成本机值或哨兵路径。
# ⛔ 本块必须留在**所有模块级常量之后**——插早了会被后面的定义覆盖回去。
# 作者侧运行（开发工具/ 下）时 path_overlay 不可达 ⇒ ImportError ⇒ 原样运行。
try:
    from path_overlay import apply_override
    apply_override(globals())
except ImportError:
    pass
if __name__ == "__main__":
    main()
