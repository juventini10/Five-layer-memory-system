#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""card_quality_gate.py — 素裁读书卡 A1—A7 硬条款出厂闸（v1.2.0 · 2027-01-01）

唯一可执行真源：所有阈值固化为模块常量，⛔不提供调参 CLI、⛔不提供跳过开关。
规则文档 references/a-gate-rules.md 的 RULES-FINGERPRINT 机读块与本件常量做现算 hash 对账；
二者不一致即 RULE_SYNC=RED 拒机（rc=1），⛔不以本件为准放行。

硬条款（FAIL 分支逐条点名卡号与字段，供派单，⛔不只报计数）：
  A0 前置：卡片集非空 + --corpus 真相源非空（空集/无源一律拒机）
  A1 note_validator 零违规（委托 note_validator.py，规则单源）
  A2 引文逐段精确回源（省略号切段·去注释夹注·标点归一；4-gram<0.70 诊断兜底）
  A3 引号纪律：AI理解引号字句 100% ⊂ 原文依据
  A4 应用场景句末句号
  A5 标签复用率 ≥ MIN_TAG_REUSE
  A6 关联密度 ≥ MIN_RELATED + 0 断链 + frontmatter/正文关联一致
  A7 kb_no 唯一 + INDEX 书目录段行数 = 实际卡数

用法：
  python3 card_quality_gate.py --dir <书夹> --corpus <源文本文件或目录> [--index <INDEX.md>] [--json]
  python3 card_quality_gate.py --show-rules
  python3 card_quality_gate.py --self-test
exit 0=全绿；1=有红（含逐条点名）；2=参数/环境错误
"""
import os, re, sys, glob, json, shutil, hashlib, unicodedata, argparse, subprocess, tempfile, inspect

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# ══ 硬条款常量（不可经 CLI 改写；改动须同步 references/a-gate-rules.md 与 --self-test）══
RULE_VERSION = "A1-A7/HARD/v1.2.0"
MIN_TAG_REUSE = 0.20
MIN_RELATED = 0.60
MIN_GRAM_COV = 0.70
QUOTE_MIN_LEN = 2
QUOTE_MAX_LEN = 80
RULE_IDS = ("A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7")

POOL = "~/[日记仓库]/2-知识库/05-知识池"
_HERE = os.path.dirname(os.path.abspath(__file__))
VALIDATOR = os.path.join(_HERE, "note_validator.py")
RULE_DOC = os.path.join(os.path.dirname(_HERE), "references", "a-gate-rules.md")


def rules_dict():
    """机读规则清单：--show-rules 输出，供审计与跨端对账。"""
    return {
        "rule_version": RULE_VERSION,
        "immutable": True,
        "cli_override_allowed": False,
        "skip_switch": None,
        "exit_codes": {"0": "全绿", "1": "任一硬条款红·输出逐条点名", "2": "参数/环境错误"},
        "constants": {
            "MIN_TAG_REUSE": MIN_TAG_REUSE,
            "MIN_RELATED": MIN_RELATED,
            "MIN_GRAM_COV": MIN_GRAM_COV,
            "QUOTE_MIN_LEN": QUOTE_MIN_LEN,
            "QUOTE_MAX_LEN": QUOTE_MAX_LEN,
        },
        "rules": {k: v for k, v in _RULE_TEXT.items()},
    }


_RULE_TEXT = {
    "A0": "前置：卡片集非空且 --corpus 真相源非空，空集/无源拒机",
    "A1": "note_validator 零违规 + frontmatter 定界存在",
    "A2": "引文按……切段后逐段精确回源，4-gram 覆盖不得<0.70",
    "A3": "AI理解中2—80字引号字句100%属于原文依据",
    "A4": "应用场景必存在且句末为。！？",
    "A5": "本夹标签复用率≥0.20",
    "A6": "关联密度≥0.60 + 0断链 + frontmatter与正文关联一致",
    "A7": "kb_no唯一 + INDEX《书名》目录段行数=实际卡数",
}


def rule_hash(obj):
    """规则清单规范化 sha256[:12]；排序键+紧凑分隔，消 JSON 排版差异。"""
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def check_rule_doc(doc_path=RULE_DOC):
    """规则文档机读指纹块 ↔ 脚本常量现算 hash 对账；不一致即拒机。"""
    if not os.path.isfile(doc_path):
        return False, "RULE_SYNC=RED 规则文档缺失：" + doc_path, None, None
    with open(doc_path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"<!-- RULES-FINGERPRINT:START -->\s*```json\s*(.*?)\s*```\s*<!-- RULES-FINGERPRINT:END -->",
                  text, re.S)
    if not m:
        return False, "RULE_SYNC=RED 规则文档缺 RULES-FINGERPRINT 机读块：" + doc_path, None, None
    try:
        doc = json.loads(m.group(1))
    except Exception as e:
        return False, "RULE_SYNC=RED 规则文档指纹块 JSON 非法：" + str(e), None, None
    script = rules_dict()
    dh, sh = rule_hash(doc), rule_hash(script)
    if dh == sh:
        return True, "RULE_SYNC=GREEN hash=" + sh, dh, sh
    diffs = []
    for k in sorted(set(doc) | set(script)):
        dv, sv = doc.get(k), script.get(k)
        if isinstance(dv, dict) and isinstance(sv, dict):
            for kk in sorted(set(dv) | set(sv)):
                if dv.get(kk) != sv.get(kk):
                    diffs.append(k + "." + kk + "(doc=" + str(dv.get(kk)) + ",script=" + str(sv.get(kk)) + ")")
        elif dv != sv:
            diffs.append(k + "(doc=" + str(dv)[:60] + ",script=" + str(sv)[:60] + ")")
    return False, "RULE_SYNC=RED doc=" + str(dh) + " script=" + str(sh) + " 差异=" + ";".join(diffs), dh, sh


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[〔\[（(]\s*\d+\s*[〕\]）)]", "", s)
    return re.sub(r"[\s\u3000，。、；：？！「」『』（）()《》\[\]【】〔〕·—\-…,.!?;:\"']", "", s)


def grams(s, n=4):
    return set(s[i:i + n] for i in range(max(0, len(s) - n + 1)))


def load_corpus(path):
    if os.path.isfile(path):
        return open(path, encoding="utf-8", errors="replace").read()
    files = sorted(glob.glob(os.path.join(path, "*.txt")))
    return "".join(open(p, encoding="utf-8", errors="replace").read() for p in files)


def gate(card_dir, corpus_path, index_path=None, pool_root=POOL):
    issues = []
    files = sorted(glob.glob(os.path.join(card_dir, "*-卡片*.md")),
                   key=lambda p: int(re.search(r"卡片(\d+)-", p).group(1)) if re.search(r"卡片(\d+)-", p) else 0)
    if not files:
        return 1, ["A0 卡片目录为空或 glob 失配：" + card_dir + "（⛔空集不得判绿）"], {}
    if not corpus_path or not os.path.exists(corpus_path):
        return 1, ["A0 缺源文本 --corpus：" + str(corpus_path) + "（无真相源不得判绿）"], {}
    nc = norm(load_corpus(corpus_path))
    if not nc:
        return 1, ["A0 源文本为空：" + str(corpus_path)], {}
    all_names = set(os.path.basename(p)[:-3]
                    for p in glob.glob(os.path.join(pool_root, "**", "*.md"), recursive=True))
    all_names |= set(os.path.basename(p)[:-3] for p in files)
    rows = []
    for p in files:
        t = open(p, encoding="utf-8").read()
        if "---\n" not in t:
            issues.append("A1 " + os.path.basename(p) + " 缺 frontmatter 定界")
            continue
        fm, body = t.split("---\n", 2)[1], t.split("---\n", 2)[2]
        def g(k):
            m = re.search(r"^" + k + r":\s*(.*)$", fm, re.M)
            return m.group(1).strip() if m else ""
        src = g("source")
        qm = re.search(r"「(.*?)」", src)
        quote = qm.group(1) if qm else ""
        ai = re.search(r"\*\*AI理解\*\*：([^\n]+)", body)
        ai = ai.group(1) if ai else ""
        app = re.search(r"\*\*应用场景\*\*：([^\n]+)", body)
        app = app.group(1).strip() if app else ""
        tags = re.findall(r'^  - "?(.*?)"?$', fm, re.M)
        rel = re.search(r"\*\*关联卡片\*\*：([^\n]*)", body)
        rel = rel.group(1).strip() if rel else ""
        rel_fm = g("related")
        links = re.findall(r"\[\[(.*?)\]\]", rel)
        fm_links = re.findall(r"\[\[(.*?)\]\]", rel_fm)
        rows.append(dict(n=os.path.basename(p), quote=quote, ai=ai, app=app,
                         tags=tags, links=links, fm_links=fm_links,
                         kb=g("kb_no"), title=g("title")))
    n = len(rows)
    # A1
    r = subprocess.run([sys.executable, VALIDATOR, card_dir], capture_output=True, text=True)
    if r.returncode != 0:
        for line in (r.stdout + r.stderr).splitlines():
            if line.strip():
                issues.append("A1 " + line.strip())
    # A2
    for x in rows:
        segs = [norm(s) for s in x["quote"].split("……") if norm(s)]
        if not segs:
            issues.append("A2 " + x["n"] + " 原文依据引文为空")
            continue
        for s in segs:
            if s not in nc:
                gc = len(grams(s) & grams(nc)) / max(1, len(grams(s)))
                if gc < MIN_GRAM_COV:
                    issues.append("A2 " + x["n"] + " 引文未回源(4gram=" + str(round(gc, 2)) + ")：" + s[:40])
    # A3
    for x in rows:
        for q in re.findall(r"[「“]([^」”]{" + str(QUOTE_MIN_LEN) + "," + str(QUOTE_MAX_LEN) + r"})[」”]", x["ai"]):
            if q not in x["quote"]:
                issues.append("A3 " + x["n"] + " AI理解超引引号：" + q)
    # A4
    for x in rows:
        if not x["app"] or x["app"][-1] not in "。！？":
            issues.append("A4 " + x["n"] + " 应用场景缺句末句号")
    # A5
    slots = [t for x in rows for t in x["tags"]]
    reuse = (len(slots) - len(set(slots))) / len(slots) if slots else 0
    if reuse < MIN_TAG_REUSE:
        issues.append("A5 标签复用 " + str(round(reuse * 100, 1)) + "% < " + str(round(MIN_TAG_REUSE * 100)) + "%（受控高频词未复用）")
    # A6
    linked = sum(1 for x in rows if x["links"])
    rel_rate = linked / n
    for x in rows:
        for l in x["links"]:
            if l not in all_names:
                issues.append("A6 " + x["n"] + " 断链：" + l)
        if set(x["links"]) != set(x["fm_links"]):
            issues.append("A6 " + x["n"] + " frontmatter与正文关联卡片不一致")
    if rel_rate < MIN_RELATED:
        empties = [x["n"] for x in rows if not x["links"]]
        issues.append("A6 关联密度 " + str(round(rel_rate * 100, 1)) + "% < " + str(round(MIN_RELATED * 100)) + "%；无关联卡：" + "、".join(empties[:20]))
    # A7
    seen = {}
    for x in rows:
        if x["kb"]:
            seen.setdefault(x["kb"], []).append(x["n"])
    for k, ns in seen.items():
        if len(ns) > 1:
            issues.append("A7 " + k + " 重复：" + "、".join(ns))
    if index_path and os.path.isfile(index_path):
        idx = open(index_path, encoding="utf-8").read()
        book = os.path.basename(os.path.normpath(card_dir))
        m = re.search(r"^### 《?" + re.escape(book) + r"》?[^\n]*$", idx, re.M)
        if not m:
            issues.append("A7 INDEX 缺《" + book + "》书目录段")
        else:
            end = idx.find("\n### ", m.end())
            seg = idx[m.end():end if end > 0 else len(idx)]
            idx_rows = len(re.findall(r"^\|\s*\d+\s*\|", seg, re.M))
            if idx_rows != n:
                issues.append("A7 INDEX《" + book + "》索引行 " + str(idx_rows) + " ≠ 实际 " + str(n) + " 卡")
    stats = dict(rule_version=RULE_VERSION, cards=n, tag_slots=len(slots),
                 tag_reuse=round(reuse * 100, 1), linked=linked,
                 related_rate=round(rel_rate * 100, 1), issues=len(issues))
    return (0 if not issues else 1), issues, stats


def self_test():
    """八条款逐项负例 + 正例 + 不可调参自证（单侧不算闭环）。"""
    base = tempfile.mkdtemp(prefix="sucair_gate_")
    try:
        corpus = os.path.join(base, "src.txt")
        open(corpus, "w", encoding="utf-8").write("原文一：甲乙丙丁戊己庚辛。原文二：子丑寅卯辰巳午未。")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import note_validator as nv

        def write_card(d, n, quote="甲乙丙丁戊己庚辛", ai="说明甲乙丙丁戊己庚辛",
                       app="用一句。", tags=None, links=None, kb=None, break_fm=False):
            tg = tags or ["甲", "乙", "丙"]
            lk = links or []
            kb = kb or "#Z900" + str(n)
            src = "源：「" + quote + "」"
            fm = nv.build_card_frontmatter("测试书", {}, n, "T" + str(n), "话题",
                                          "概念", src, "2027-01-01",
                                          category="测试", tags=tg,
                                          related=["[[" + x + "]]" for x in lk],
                                          kb_no=kb, usage="high")
            if break_fm:
                fm.pop("category", None)
            body = "## T" + str(n) + "\n\n**原文依据**：「" + quote + "」\n\n**AI理解**：" + ai + "\n\n**应用场景**：" + app + "\n\n**可作为核心启发的标签**：是\n\n**关联卡片**：" + (" ".join("[[" + l + "]]" for l in lk) if lk else "—") + "\n"
            open(os.path.join(d, "书-卡片" + str(n) + "-T" + str(n) + ".md"), "w", encoding="utf-8").write("---\n" + nv.dump_frontmatter(fm) + "\n---\n\n" + body)

        def make_dir(name, mutate=None):
            d = os.path.join(base, name)
            os.makedirs(d)
            for i in range(1, 6):
                kw = dict(tags=["甲", "乙", "共通词"],
                          links=["书-卡片" + str(j) + "-T" + str(j) for j in range(1, 6) if j != i])
                if mutate:
                    mutate(kw, i)
                write_card(d, i, **kw)
            return d

        # 正例
        good = make_dir("good")
        rc, iss, st = gate(good, corpus, index_path=None)
        assert rc == 0 and st["cards"] == 5, ("正例应绿", rc, iss, st)

        # A0 空集 / 无源
        empty = os.path.join(base, "empty"); os.makedirs(empty)
        rc, iss, _ = gate(empty, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A0") for x in iss), ("A0空集须红", iss)
        rc, iss, _ = gate(good, None, index_path=None)
        assert rc == 1 and any(x.startswith("A0") for x in iss), ("A0无源须红", iss)

        # A1 缺必填
        d = make_dir("a1", lambda kw, i: kw.update(break_fm=(i == 1)))
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A1") for x in iss), ("A1须红", iss)

        # A2 伪造引文
        d = make_dir("a2")
        write_card(d, 1, quote="凭空捏造的引文内容", tags=["甲", "乙", "共通词"],
                   links=["书-卡片" + str(j) + "-T" + str(j) for j in range(2, 6)])
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A2 书-卡片1-") for x in iss), ("A2须点名", iss)

        # A3 超引
        d = make_dir("a3", lambda kw, i: kw.update(ai="说明「自造概括词」") if i == 1 else None)
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A3 书-卡片1-") for x in iss), ("A3须点名", iss)

        # A4 缺句号
        d = make_dir("a4", lambda kw, i: kw.update(app="用一句") if i == 1 else None)
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A4 书-卡片1-") for x in iss), ("A4须点名", iss)

        # A5 低复用
        d = make_dir("a5", lambda kw, i: kw.update(tags=["独词" + str(i), "乙" + str(i), "丙" + str(i)]))
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A5") for x in iss), ("A5须红", iss)

        # A6 断链 + 密度不足
        d = make_dir("a6", lambda kw, i: kw.update(links=["不存在的卡"] if i == 1 else []))
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A6 书-卡片1-") and "断链" in x for x in iss) and any(x.startswith("A6 关联密度") for x in iss), ("A6须点名", iss)

        # A7 重号 + INDEX 缺失
        d = make_dir("a7", lambda kw, i: kw.update(kb="#Z9001"))
        rc, iss, _ = gate(d, corpus, index_path=None)
        assert rc == 1 and any(x.startswith("A7 #Z9001 重复") for x in iss), ("A7重号须红", iss)
        idxp = os.path.join(base, "INDEX.md")
        open(idxp, "w", encoding="utf-8").write("| 日期 | 源名 |\n")
        rc, iss, _ = gate(good, corpus, index_path=idxp)
        assert rc == 1 and any(x.startswith("A7 INDEX") for x in iss), ("A7 INDEX段须红", iss)

        # 不可调参自证
        sig = inspect.signature(gate).parameters
        assert not any(k.startswith("min_") for k in sig), ("gate 不得暴露阈值参数", sig)
        with open(os.path.abspath(__file__), encoding="utf-8") as f:
            src = f.read()
        banned = ("--" + "min-tag-reuse", "--" + "min-related",
                  "--" + "skip", "--" + "force")  # 拼接防自指字面量
        assert all(b not in src for b in banned), "CLI 不得暴露阈值参数或跳过开关"

        # 规则文档 ↔ 脚本 hash 对账：正例绿，改常量/改条文红且点名字段
        ok, msg, _, _ = check_rule_doc()
        assert ok and "RULE_SYNC=GREEN" in msg, ("规则文档对账须绿", msg)
        fake = os.path.join(base, "fake_rules.md")
        def write_fake(obj):
            open(fake, "w", encoding="utf-8").write(
                "<!-- RULES-FINGERPRINT:START -->\n```json\n" +
                json.dumps(obj, ensure_ascii=False, indent=2) +
                "\n```\n<!-- RULES-FINGERPRINT:END -->\n")
        bad = rules_dict(); bad["constants"]["MIN_TAG_REUSE"] = 0.10
        write_fake(bad)
        ok, msg, _, _ = check_rule_doc(fake)
        assert not ok and "RULE_SYNC=RED" in msg and "constants.MIN_TAG_REUSE" in msg, ("改常量须红且点名", msg)
        bad = rules_dict(); bad["rules"]["A4"] = "应用场景可不写句号"
        write_fake(bad)
        ok, msg, _, _ = check_rule_doc(fake)
        assert not ok and "rules.A4" in msg, ("改条文须红且点名", msg)

        print("SELFTEST:OK " + ",".join(RULE_IDS) + " 逐项负例均红且点名｜正例绿｜常量不可调参无跳过开关｜RULE_SYNC双关")
        return 0
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=None)
    ap.add_argument("--corpus", default=None)
    ap.add_argument("--index", default=os.path.join(POOL, "INDEX.md"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--show-rules", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    ok, msg, _, _ = check_rule_doc()
    if not ok:
        print("❌ " + msg, file=sys.stderr)
        return 1
    if a.show_rules:
        out = rules_dict()
        out["rule_hash"] = rule_hash(out)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if a.self_test:
        return self_test()
    if not a.dir:
        print("ERROR: --dir 必填（或 --self-test / --show-rules）", file=sys.stderr)
        return 2
    rc, issues, stats = gate(a.dir, a.corpus, a.index)
    if a.json:
        print(json.dumps({"grade": "GREEN" if rc == 0 else "RED", "stats": stats, "issues": issues},
                         ensure_ascii=False, indent=2))
        return rc
    if rc == 0:
        print("✅ A_GRADE=GREEN cards=%(cards)s tag_reuse=%(tag_reuse)s%% related=%(related_rate)s%%" % stats)
    else:
        print("❌ A_GRADE=RED cards=%(cards)s tag_reuse=%(tag_reuse)s%% related=%(related_rate)s%% 缺陷=%(issues)s" % stats)
        for i in issues:
            print("  " + i)
    return rc


if __name__ == "__main__":
    sys.exit(main())
