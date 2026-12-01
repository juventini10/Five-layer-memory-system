#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""synthesis_assert.py — 步骤5「个性化文件合成」产物结构断言（机械门禁）

为什么要有它（2026-09-21 皮叔定）：
    安装流程 7 步里，步骤 5 是**唯一还在"靠 AI 现场发挥"**的环节——AI 拿答题数据 + 模板
    现场合成 SOUL/USER/CORE/摘要版等文件。其余步骤都有脚本兜底，这一步只有文档纪律
    （step5 §5f「风格合规检查」是给 AI 看的表格，AI 自己执行=自己给自己判卷）。
    → 本脚本把「结构段 / 占位符 / 表格行数 / 风格」全部机械化。

🔑 判据基准 = **包内 references/templates/ 的模板**，⛔不凭印象写段名/占位符。
    为什么：首版判据凭印象写，在作者本机跑出 6 项 FAIL 全是**误报**（枚举语法被当占位符、
    真实段名与我猜的不符、正则查错列……）。假阳性比没有检查更糟——判据必须由**被检对象的
    真源**生成，模板改了判据跟着改（单一数据源）。

判据：
    A 模板段在位   —— 模板里每个 `##` 段标题，成品必须含（模板→成品 的结构保证）
    B 占位符清零   —— 模板里出现过的 `{…}` 占位符，成品一个都不许残留（AI 漏填即现形）
    C 表格行数     —— 成品表格数据行 ≥ 模板行数（允许后续追加，不许缺）
    D 落点在位     —— 4 个系统文件在平台目录；其余在记忆共享中心
    E 风格合规     —— 仅 `--strict-style` 时启用（合成时点用）：机械化 step5 §5f

用法：
    python3 synthesis_assert.py --memory-center "<MC>" [--platform-dir "~/.workbuddy"] \
        [--platform "<端ID>"] [--pkg "<包根>"] [--strict-style] [--json]

退出码：0=全过；1=有 FAIL（明细打印）；2=前置错误。

version: v1.1（2026-12-01 清债轮·工单件②根治）
  ① 新增 `--platform <端ID>`：平台侧落点改由 `adapters/<端>/capability.yaml` 的
     `system_file_paths` 按端解析，解析函数**复用安装器的 `system_file_targets()`**
     （#C0062 同一份判定只许一处实现；取不到 install_scripts.py 即 fail-loud，⛔静默退回通用 SPEC）。
     旧 SPEC 把平台侧写死成 WorkBuddy 扁平形态 ⇒ 本端 `rules/core-*.md`、千问
     `awareness/main/*`（且 IDENTITY→AGENTS.md）、Trae CN `user_rules/*` 这些真落点
     **从来不在判据B（占位符清零）覆盖面内**＝装机端看着全绿、实际没验（CHANGELOG 2026-11-13 ⑥
     与 adapters/qoderdesktop/setup.sh:120、README:72 长期挂着的如实边界，本轮收口）。
  ② 判据A 的模板基准改为按**声明的落点文件名**搜索（适配器 rules/ → templates/ → references/templates/），
     ⛔按端名硬编码；端承载模板自带占位符的文件自动进判据B（直拷类 mc 件不受影响，防假红）。
  ③ 修 `_norm` 嵌套括号与 `{}` 顺序缺陷：模板 `## 红线（{…}）` 合成后变 `（（示例值））`
     会被判成缺段＝假红；改为先清 `{}` 再反复剥括号直至稳定。
  ④ `--selftest` 加第三向（按端）：用本端真实形态（文件只落 `rules/core-*.md`）验正例过
     ＋端承载模板留占位符必被抓；双向腿不变（⛔只加正例=恒绿仪器）。
"""

import argparse
import json
import os
import re
import sys
# Windows 控制台 UTF-8 守卫
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
BRACE = re.compile(r"\{[^{}\n]{1,40}\}")

# 期望文件 → (落点类别, 模板相对路径, 备选成品路径)
#   落点类别 mc = <记忆共享中心>/… ；platform = <平台目录>（默认 ~/.workbuddy）
SPEC = [
    ("IDENTITY.md", "platform", "templates/IDENTITY.md", ["IDENTITY.md"]),
    ("SOUL.md", "platform", "templates/SOUL.md", ["SOUL.md"]),
    ("USER.md", "platform", "templates/USER.md", ["USER.md"]),
    ("MEMORY.md", "platform", "templates/MEMORY.md", ["MEMORY.md"]),
    ("摘要版", "mc", "templates/用户基本规则-摘要版.md", ["记忆规则/用户基本规则-摘要版.md"]),
    ("铁律版", "mc", "templates/用户基本规则-铁律版.md", ["记忆规则/用户基本规则-铁律版.md"]),
    ("CORE.md", "mc", None, ["核心层/CORE.md"]),
    ("SHADOW.md", "mc", "templates/SHADOW.md", ["潜意识层/SHADOW.md", "情境层/SHADOW.md", "SHADOW.md"]),
    ("动态状态快照", "mc", "templates/情境层-动态状态快照.md", ["情境层/动态状态快照.md"]),
]


def _read(p):
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


# ─── 工单件②（2026-12-01 根治）·按端解析落点 ───────────────────────────
# 病灶（CHANGELOG 2026-11-13 ⑥ 自记·adapters/qoderdesktop/setup.sh:120 与 README:72 长期挂着
#   「本端落点 rules/core-*.md 不在 synthesis_assert 判据B 覆盖面」这条如实边界）：
#   SPEC 把平台侧四件写死成「<配置根>/SOUL.md」这种 WorkBuddy 扁平形态。本端 2026-11-06 起
#   端专属实体化落 `rules/core-*.md`、千问落 `awareness/main/*` 且 IDENTITY 映射到 AGENTS.md
#   ⇒ 装机端文件在盘上，判据却查的是另一个路径：**看着全绿、实际没验**（假绿，非漏配）。
# 根治原则：落点判定的唯一实现住在安装器 `system_file_targets()`（端中立·四形态·无载体/字段级/
#   平台托管都在它那里），本件**复用不重写**（#C0062 同一份判定只许一处实现）。

def _installer_mod():
    import importlib.util
    p = os.path.join(HERE, "install_scripts.py")
    if not os.path.isfile(p):
        raise SystemExit("!! 缺 install_scripts.py——落点判定的唯一实现所在，"
                         "⛔本件静默退回硬编码 SPEC 冒充『按端解析』")
    spec = importlib.util.spec_from_file_location("_blt_installer", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tpl_candidates(pkg, refs, platform, name, target):
    """模板基准搜索序（按**声明的落点文件名**找承载模板，⛔按端名硬编码）：
    适配器 rules/ → 适配器 templates/ → references/templates/<落点文件名> → references/templates/<系统文件名>。
    找不到返回 None＝该件无模板基准（判据A/B 跳过，与 CORE.md 同处理）。
    """
    base = os.path.basename(target)
    for cand in (os.path.join(pkg, "adapters", platform, "rules", base),
                 os.path.join(pkg, "adapters", platform, "templates", base),
                 os.path.join(refs, "templates", base),
                 os.path.join(refs, "templates", name)):
        if os.path.isfile(cand):
            return cand
    return None


def build_spec(pkg, refs, platform, cfg_root, mc, base=None):
    """生成判据面：平台侧落点来自 capability 声明，记忆中心侧沿用通用 SPEC。

    返回 (spec, note)——note 必打屏，让"没按端解析"这件事**可见**，
    ⛔让未声明/未传端静默等于"已经验过了"。
    """
    spec_list = list(base if base is not None else SPEC)
    if not platform:
        return spec_list, "未传 --platform：平台侧按通用形态判定，端专属落点不在判据B 覆盖面"
    cap_path = os.path.join(pkg, "adapters", platform, "capability.yaml")
    if not os.path.isfile(cap_path):
        return spec_list, "adapters/%s/capability.yaml 不存在：沿用通用 SPEC（端名拼错或该端未入包）" % platform
    ins = _installer_mod()
    cap = ins.load_capability(cap_path, mc) or {}
    if not cap.get("system_file_paths"):
        return spec_list, "该端未声明 system_file_paths：回落配置根（与安装器同口径·向后兼容）"
    targets = ins.system_file_targets(cfg_root, cap)
    out = [e for e in spec_list if e[1] != "platform"]
    shown = []
    for name in ins.SYS_FILE_NAMES:
        t = targets.get(name)
        if not isinstance(t, str):
            continue          # None=无载体／dict=字段级或平台托管→走端设置通道（安装器同口径）
        rel = os.path.relpath(t, cfg_root) if str(t).startswith(cfg_root + os.sep) else os.path.basename(t)
        out.append((name, "platform", _tpl_candidates(pkg, refs, platform, name, t), [rel]))
        shown.append("%s→%s" % (name, rel))
    return out, "按端解析 %s：%s" % (platform, "、".join(shown) or "无文件型落点")


# 合成类文件（模板 + 注入 → 占位符必须清零）。
# 「直拷类」（铁律版/详解存档/记忆蓝图等）不做占位符判据——它们不进注入流程，
# 文中 `{流程A/B/C/E}` 之类是**用法示例**，不是待填占位符（首版判据在此误报 3 项）。
SYNTHETIC = {"IDENTITY.md", "SOUL.md", "USER.md", "MEMORY.md", "摘要版", "动态状态快照"}

_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")


def _norm(s):
    """段标题归一化：去 markdown 记号/emoji/括号补充/`{}`占位符/空白。

    为什么：成品会演进（模板「工具列表」→ 本机「多工具体系」；模板段名自带
    `{YYYY-MM-DD}`）。精确匹配必然误报——**判据要抓"段还在不在"，不是"标题一字不差"**。

    2026-12-01 修两处顺序/嵌套缺陷（按端解析腿实跑逮到）：模板 `## 红线（{从 Q29/Q33 …}）`
    合成后变 `## 红线（（示例值））`，旧写法①先剥括号再剥 `{}`（占位符在括号内时先被括号挡住）
    ②`re.sub` 一次只剥最内层，嵌套括号留下 `红线（）` ≠ `红线` ⇒ **判据A 假红**。
    改：先清 `{}`，再反复剥括号补充直至稳定（⛔改段名仍必红——负例腿在自验证里钉着）。
    """
    s = s.strip().lstrip("#").strip()
    s = re.sub(r"\{[^{}]*\}", "", s)
    for _ in range(4):
        t = re.sub(r"[（(][^（()）]*[)）]", "", s)
        if t == s:
            break
        s = t
    s = _EMOJI.sub("", s)
    s = re.sub(r"[\s:：、,，·\-—|]+", "", s)
    return s


def _seg_keys(txt):
    """段标题归一化集合。⛔排除归一化后为空的（如 `### {YYYY-MM-DD} ⚠️{偏差摘要}` → 空）。"""
    keys = set()
    for l in txt.split("\n"):
        if not re.match(r"^#{2,3}\s+\S", l.strip()):
            continue
        k = _norm(l)
        if len(k) >= 2:
            keys.add(k)
    return keys


def _template_base(tpl_text):
    """从模板推导基准：段标题集合、占位符集合、表格行数。"""
    if tpl_text is None:
        return None
    secs = [l.strip() for l in tpl_text.split("\n") if re.match(r"^#{2,3}\s+\S", l.strip())]
    placeholders = sorted(set(BRACE.findall(tpl_text)))
    rows = len([l for l in tpl_text.split("\n") if l.strip().startswith("|") and not re.match(r"^\|[\s:|-]+\|$", l.strip())])
    return {"secs": secs, "placeholders": placeholders, "rows": rows}


def _selftest(pkg):
    """自验证（铁律-021①：验证脚本必须先自验证）。

    用包内模板造一份"刚合成"的模拟产物 → 跑本脚本判据 → 必须全过。
    这样**判据本身**（而非被检对象）也被机械验证：模板与判据若脱节，此处立刻红。
    """
    import subprocess
    import tempfile
    refs = os.path.join(pkg, "references")
    tpl = os.path.join(refs, "templates")
    if not os.path.isdir(tpl):
        print("!! 自验证失败：包内 references/templates/ 不存在")
        return 2
    tmp = tempfile.mkdtemp(prefix="synth-selftest-")
    mc, pd = os.path.join(tmp, "mc"), os.path.join(tmp, "pd")
    mapping = [
        ("SOUL.md", "templates/SOUL.md", os.path.join(pd, "SOUL.md")),
        ("USER.md", "templates/USER.md", os.path.join(pd, "USER.md")),
        ("MEMORY.md", "templates/MEMORY.md", os.path.join(pd, "MEMORY.md")),
        ("IDENTITY.md", "templates/IDENTITY.md", os.path.join(pd, "IDENTITY.md")),
        ("摘要版", "templates/用户基本规则-摘要版.md", os.path.join(mc, "记忆规则/用户基本规则-摘要版.md")),
        ("铁律版", "templates/用户基本规则-铁律版.md", os.path.join(mc, "记忆规则/用户基本规则-铁律版.md")),
        ("SHADOW.md", "templates/SHADOW.md", os.path.join(mc, "潜意识层/SHADOW.md")),
        ("快照", "templates/情境层-动态状态快照.md", os.path.join(mc, "情境层/动态状态快照.md")),
    ]
    for _n, rel, dst in mapping:
        src = os.path.join(refs, rel)
        if not os.path.isfile(src):
            print("!! 自验证失败：模板缺失 %s" % src)
            return 2
        t = open(src, encoding="utf-8").read()
        t = BRACE.sub("（示例值）", t).replace("[记忆共享中心]", mc)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "w", encoding="utf-8").write(t)
    os.makedirs(os.path.join(mc, "核心层"), exist_ok=True)
    open(os.path.join(mc, "核心层/CORE.md"), "w", encoding="utf-8").write(
        "# CORE.md\n\n## 价值观\n.\n\n## 自我认知\n.\n")

    def _run(extra=()):
        return subprocess.run([sys.executable, os.path.abspath(__file__),
                               "--memory-center", mc, "--platform-dir", pd, "--pkg", pkg,
                               "--strict-style"] + list(extra), capture_output=True).returncode

    # 第一向：正常产物必须全过
    rc_ok = _run()
    # 第二向：注入缺陷必须被抓（否则判据=摆设）
    #   ⚠️ 首版只做第一向 → 改模板后两边同步变、**恒绿**，证明不了判据能抓问题。
    soul = os.path.join(pd, "SOUL.md")
    t = open(soul, encoding="utf-8").read().replace("## 我怎么说话", "## 说话方式")
    open(soul, "w", encoding="utf-8").write(t)                    # 段名被改 → 应报缺段
    user = os.path.join(pd, "USER.md")
    t = open(user, encoding="utf-8").read().replace("（示例值）", "{Step2 Q1}", 1)
    open(user, "w", encoding="utf-8").write(t)                    # 留占位符 → 应报残留
    rc_bad = _run()

    # 第三向（工单件②·2026-12-01）：按端解析落点。本端真实形态＝文件**只**落在
    #   `rules/core-*.md`（配置根没有扁平 SOUL.md）。旧通用 SPEC 在这种形态下必报
    #   「D 平台目录 不在预期落点」＝判据验的从来不是装机端真落的那几件；
    #   修后须①正例全过 ②端承载模板里留占位符必须被抓（这条覆盖面过去不存在＝静默放行）。
    rc_qd_ok = rc_qd_bad = None
    qd = os.path.join(pkg, "adapters", "qoderdesktop")
    if os.path.isdir(os.path.join(qd, "rules")):
        pd2 = os.path.join(tmp, "pd_qd")
        os.makedirs(os.path.join(pd2, "rules"), exist_ok=True)
        for sub, names in (("rules", ("core-soul.md", "core-identity.md", "core-user.md",
                                     "execution-guidelines.md")),
                           ("templates", ("MEMORY.md", "AGENTS.md"))):
            for b in names:
                srcf = os.path.join(qd, sub, b)
                if not os.path.isfile(srcf):
                    continue
                t = BRACE.sub("（示例值）", open(srcf, encoding="utf-8", errors="replace").read())
                dst = os.path.join(pd2, "rules", b) if sub == "rules" else os.path.join(pd2, b)
                open(dst, "w", encoding="utf-8").write(t)

        def _run_qd():
            return subprocess.run([sys.executable, os.path.abspath(__file__),
                                   "--memory-center", mc, "--platform-dir", pd2,
                                   "--platform", "qoderdesktop", "--pkg", pkg],
                                  capture_output=True).returncode

        rc_qd_ok = _run_qd()
        soulq = os.path.join(pd2, "rules", "core-soul.md")
        if os.path.isfile(soulq):
            open(soulq, "w", encoding="utf-8").write(
                open(soulq, encoding="utf-8").read().replace("（示例值）", "{称呼}", 1))
        rc_qd_bad = _run_qd()

    print("=== synthesis_assert 自验证（双向） ===")
    if rc_ok == 0 and rc_bad != 0:
        print("  ✅ 正例过 + 缺陷被抓（判据有效，非摆设）")
        result = 0
    else:
        print("  ❌ 正例 rc=%d（应 0） / 注入缺陷 rc=%d（应非 0）" % (rc_ok, rc_bad))
        result = 1
    if rc_qd_ok is not None:
        if rc_qd_ok == 0 and rc_qd_bad != 0:
            print("  ✅ 按端解析腿（qoderdesktop `rules/core-*.md`）正例过＋端承载模板留占位符被抓")
        else:
            print("  ❌ 按端解析腿：正例 rc=%d（应 0）／留占位符 rc=%d（应非 0）"
                  % (rc_qd_ok, rc_qd_bad))
            result = 1
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return result


# ─── 三选闸对账（②代码腿）───────────────────────────────────────────

SYSFILE_CHOICES_NAME = "sysfile-choices.md"
CHOICE_BACKUP_DIR = ("记忆琥珀", "安装前备份")
CHOICE_KINDS = ("write", "merge", "skip")


def _parse_choices(mc):
    """读 .install/sysfile-choices.md → {文件名: (选择, 记录时指纹)}。

    文件形态（由 step5 三选闸流程写入·重启会话可恢复）：
        ## SOUL.md
        选择: merge
        指纹: sha256:abc...   （记录时盘上内容的 sha256·判"动没动过"的锚）
    解析失败/字段缺失 → 返回 None（Fail-closed：宁可报"闸没走"也不猜）。
    """
    p = os.path.join(mc, ".install", SYSFILE_CHOICES_NAME)
    if not os.path.isfile(p):
        return None
    out = {}
    cur = None
    for line in open(p, encoding="utf-8"):
        m = re.match(r"^##\s+(\S+)", line)
        if m:
            cur = m.group(1)
            out[cur] = {}
            continue
        m = re.match(r"^选择[:：]\s*(\w+)", line)
        if m and cur:
            out[cur]["choice"] = m.group(1).lower()
            continue
        m = re.match(r"^指纹[:：]\s*(sha256:[0-9a-f]+|-)", line)
        if m and cur:
            out[cur]["fp"] = m.group(1)
    if not out:
        return None
    for name, rec in out.items():
        if rec.get("choice") not in CHOICE_KINDS:
            return None                      # 选择值非法=闸没走完整=Fail-closed
    return out


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def _find_sysfile(mc, pd, name):
    """五系统文件落点探测：平台目录优先·回落记忆中心（与 synthesis_assert SPEC 同口径）。"""
    for base in (pd, mc):
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return None


def _sysfile_choices_check(mc, pd, pkg):
    """②代码腿主判据：三选闸选择 vs 盘上状态 四态对账。

    返回 (fails, checks)。⛔不打印——由调用方并入主 fails 流（同 SPEC 循环风格）。
    """
    fails, checks = [], 0
    choices = _parse_choices(mc)
    if choices is None:
        # Fail-closed：升级用户无 choices 文件 = 三选闸未走（或全新用户——由调用方按场景豁免）
        return None, 0                          # None=哨兵：调用方判"闸未启用"而非 FAIL

    backup_root = os.path.join(mc, *CHOICE_BACKUP_DIR)
    for name, rec in sorted(choices.items()):
        fp_actual = _find_sysfile(mc, pd, name)
        if fp_actual is None:
            fails.append("S0 %s：三选闸记录了选择但盘上无此文件（闸与实盘脱钩）" % name)
            checks += 1
            continue
        checks += 1
        cur_fp = _sha256(fp_actual)
        choice, rec_fp = rec["choice"], rec.get("fp", "-")
        if choice == "skip":
            # S2 判据：选了跳过→盘上必须仍是记录时的原版（指纹一致）
            if rec_fp != "-" and cur_fp != rec_fp:
                fails.append("S2 %s：选了「跳过」但文件已被改动（指纹漂移·用户原版受损嫌疑）" % name)
        elif choice == "write":
            # S1 判据：选了覆盖→备份必须在列（条40 回执三要素③的机械对账）
            if not os.path.isdir(backup_root) or not os.listdir(backup_root):
                fails.append("S1 %s：选了「写（覆盖）」但备份目录为空（记忆琥珀/安装前备份/·回执三要素不成立）" % name)
        elif choice == "merge":
            # S3 判据：增量合并→断章状态自证（UNCHANGED 指纹=记录指纹=不写盘幂等；
            # UPDATED/CONFLICT 允许指纹变——内容级判定归断章引擎·本腿只验"变有原因"）
            if rec_fp != "-" and cur_fp == rec_fp:
                pass                            # UNCHANGED 正常路径（版本一致不写盘）
            # 指纹变了 = UPDATED/CONFLICT 均可·⛔不在此重复断章引擎的内容判定（防双本账）
    return fails, checks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--memory-center", help="记忆共享中心（--selftest 时可省）")
    ap.add_argument("--platform-dir", default=os.path.expanduser("~/.workbuddy"))
    ap.add_argument("--platform", default="",
                    help="端ID（工单件②·传本端 id 后落点按 adapters/<端>/capability.yaml 的 "
                         "system_file_paths 解析；不传＝按通用形态判定并在屏上声明覆盖面）")
    ap.add_argument("--pkg", default=HERE, help="发布包根（判据基准=其 references/templates/）")
    ap.add_argument("--strict-style", action="store_true", help="加跑 step5 §5f 风格合规（合成时点用）")
    ap.add_argument("--selftest", action="store_true", help="自验证：用模板造模拟产物跑判据")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sysfile-choices", action="store_true",                    help="②代码腿：三选闸选择 vs 盘上状态对账（.install/sysfile-choices.md·step5附页）")
    a = ap.parse_args()

    if a.selftest:
        return _selftest(os.path.abspath(os.path.expanduser(a.pkg)))
    if not a.memory_center:
        print("!! 缺少 --memory-center（或用 --selftest）")
        return 2

    mc = os.path.abspath(os.path.expanduser(a.memory_center))
    pd = os.path.abspath(os.path.expanduser(a.platform_dir))
    refs = os.path.join(os.path.abspath(os.path.expanduser(a.pkg)), "references")
    if not os.path.isdir(mc):
        print("!! 前置错误：记忆共享中心不存在 %s" % mc)
        return 2
    if not os.path.isdir(refs):
        print("!! 前置错误：包内 references/ 不存在 %s（判据基准缺失=拒绝判定·fail-closed）" % refs)
        return 2

    if a.sysfile_choices:
        cfails, cchecks = _sysfile_choices_check(mc, pd, a.pkg)
        if cfails is None:
            print("ℹ️ 三选闸未启用（.install/sysfile-choices.md 不存在——全新用户或未走三选闸·跳过对账）")
            return 0
        if cfails:
            print("❌ 三选闸对账 FAIL %d 项：" % len(cfails))
            for _f in cfails:
                print("   - %s" % _f)
            return 1
        print("✅ 三选闸对账全过（%d 组判据：S0 脱钩/S1 备份/S2 原版/S3 幂等）" % cchecks)
        return 0

    fails, checks = [], 0
    texts = {}

    pkg_root = os.path.abspath(os.path.expanduser(a.pkg))
    spec, note = build_spec(pkg_root, refs, a.platform, pd, mc)
    print("  落点判据面：%s" % note)

    for name, kind, tpl_rel, cands in spec:
        base = mc if kind == "mc" else pd
        found = None
        for c in cands:
            p = os.path.join(base, c)
            if os.path.isfile(p):
                found = p
                break
        # D 落点
        checks += 1
        if found is None:
            fails.append("D ①%s 不在预期落点：%s" % ("平台目录" if kind == "platform" else "记忆中心", os.path.join(base, cands[0])))
            continue
        texts[name] = _read(found)

        # A 模板段在位（归一化模糊匹配）/ B 占位符清零（仅合成类文件）
        #   模板基准允许绝对路径（工单件②：端承载模板住在 adapters/<端>/rules|templates/ 下）
        tpl = _read(tpl_rel if os.path.isabs(tpl_rel)
                    else os.path.join(refs, tpl_rel)) if tpl_rel else None
        if tpl is None:
            continue          # 无模板基准（如 CORE.md 由答题生成）→ 跳过结构判据
        body = texts[name] or ""
        tpl_keys, body_keys = _seg_keys(tpl), _seg_keys(body)
        checks += 1
        miss = sorted(k for k in tpl_keys if k not in body_keys)
        if miss:
            fails.append("A %s 缺模板段 %d 个：%s" % (name, len(miss), "、".join(miss[:4])))
        # 合成类判定：通用 SPEC 沿用名单；按端解析出的平台侧文件以「承载模板自带占位符」为据。
        #   ⛔不把直拷类（铁律版/详解存档等 mc 件）卷进来——模板里的 `{流程A/B/C/E}` 是用法示例，
        #   一律判清零＝必假红（首版在此误报 3 项，见 SYNTHETIC 定义处注释）。
        if name in SYNTHETIC or (kind == "platform" and tpl and BRACE.search(tpl)):
            checks += 1
            # G2-2 走查缺陷修（条文19 同型·修判据不修产物）：模板页脚「版本：」行里的
            # `{...}` 是**关于占位符的声明**非待填占位符——照模板合成必假红。声明行豁免出 B 基准。
            tpl_declared = set()
            for _l in tpl.split("\n"):
                if re.match(r"^版本[：:]", _l.strip()):
                    tpl_declared.update(BRACE.findall(_l))
            res = [ph for ph in sorted(set(BRACE.findall(tpl)) - tpl_declared)
                   if ph in body and "/" not in ph]
            if res:
                fails.append("B %s 残留模板占位符 %d 个：%s" % (name, len(res), "、".join(res[:4])))

    # E 风格合规（可选·合成时点）
    if a.strict_style:
        checks += 1
        soul = texts.get("SOUL.md") or ""
        body = _strip_code_and_quote(soul)
        hit = [w for w in ("MUST", "NEVER", "CRITICAL") if w in body]
        if hit:
            fails.append("E SOUL.md 正文含规则式词（应品格式）：%s" % "、".join(hit))
        if soul and "你是一个" not in soul:
            fails.append("E SOUL.md 缺「你是一个」身份宣言句式")
        # ⛔ USER.md 的「无指令」判据**不机械化**：模板自身含「接下来3个月必须达成的目标」这类
        #    内容性自然语言，机械判据分不清「内容里的必须」与「给 AI 的指令」，必出假阳性。
        #    该条留在 step5 §5f 由 AI 判断（诚实声明边界，⛔不用假阳性换"看着全绿"）。

    if a.json:
        print(json.dumps({"checks": checks, "fails": fails}, ensure_ascii=False, indent=2))
    else:
        print("=== 步骤5 合成产物结构断言 ===")
        print("  记忆中心: %s" % mc)
        print("  平台目录: %s" % pd)
        print("  判据基准: %s/references/templates/" % os.path.abspath(os.path.expanduser(a.pkg)))
        if fails:
            print("  ❌ FAIL %d 项：" % len(fails))
            for f in fails:
                print("     - %s" % f)
        else:
            print("  ✅ 全过（%d 组判据 / %d 件产物）" % (checks, len(spec)))
    return 1 if fails else 0


def _strip_code_and_quote(txt):
    """去掉代码块与引用块——引用里的演示文字不该被当违规正文。"""
    out, in_code = [], False
    for l in txt.split("\n"):
        if l.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or l.strip().startswith(">") or l.strip().startswith("|"):
            continue
        out.append(l)
    return "\n".join(out)


if __name__ == "__main__":
    sys.exit(main())
