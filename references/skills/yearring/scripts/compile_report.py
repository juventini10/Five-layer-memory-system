#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compile_report.py — 布洛陀「年度总结 (yearring)」离线典藏杂志 HTML 编译器与质量门禁 v1.0.0

职责：
  1. 消费 extract_annual.py 产出的 annual_<year>_data.json 与 AI 深挖生成的 annual_<year>_slots.json，
     编译进冻结版式模板 assets/template_v4.html（内联离线 assets/echarts.min.js）。
  2. 执行 5 道物理质量门禁（任一失败阻断交付，偏红不偏绿）：
     G1 槽位完整性校验（年度词、卷首语、4 大时刻、4 大坐标、岁末长信段落非空）
     G2 隐性三思维反套版校验（岁末长信正文禁含「第一性原理/抽象建模/批判验证/同构模式/底层逻辑」）
     G3 去 AI 味标点校验（岁末长信正文禁含破折号「——/—」与感叹号「!/！」）
     G4 编译产物纯净校验（零未替换模板占位符、零 U+FFFD）
     G5 可选脱敏隐私校验（--check-privacy：检出残留硬编码本机路径或未替换方括号占位符）
  3. 内置 --self-test（正例编译绿灯 + 3 类负例必红测试）。

用法：
  python3 scripts/compile_report.py --data annual_2026_data.json --slots annual_2026_slots.json --output 年终总结.html
  python3 scripts/compile_report.py --self-test
"""
try:
    import sys as _sys
    _sys.stdout.reconfigure(encoding="utf-8")
    _sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
DEFAULT_TEMPLATE = SKILL_ROOT / "assets" / "template_v4.html"
DEFAULT_ECHARTS = SKILL_ROOT / "assets" / "echarts.min.js"

# G2: 岁末长信严禁显性方法论套话（三大思维只能化在字里行间）
LETTER_FORBIDDEN_JARGON = (
    "第一性原理",
    "抽象建模",
    "批判验证",
    "同构模式",
    "底层逻辑",
)

# G3: 岁末长信禁止破折号与感叹号
LETTER_FORBIDDEN_PUNCT = ("——", "—", "!", "！")

# G2-cliche: 长信禁止逐字复用 references/letter-craft-guide.md 里的示范句/引句
# （2026-12-23 你质证「为什么和其他的很像」实锤：共享同一份写作心法时，
#   两端长信会撞出同一句模板话，读者一眼看出是照着心法填的，不是读懂这个人写的。）
# 纪律：示范句只能取其功能（垫场句、不指责写法、语气），⛔不得逐字搬。
LETTER_FORBIDDEN_CLICHES = (
    "一个人最硬的骨头",
    "最隐蔽的软肋",
    "把看穿了自己当成了",
    "把看穿了自己当成",
    "看穿了自己就以为",
    "你以为自己在赶路",
    "不是你不够自律",
    "只肯被真东西说服",
    "三个地方停了很久",
    "在三个地方停了很",
    "前两处说的是",
    "底稿翻了一遍",
    "底档翻了一遍",
    "这份较真不只对着",
)


# G1-plain: 门面文案禁 AI 黑话/系统黑话（2026-12-23 皮叔问「落闸/出街这什么鬼东西」）
AI_JARGON_WORDS = (
    "赋能", "闭环", "抓手", "组合拳", "颗粒度", "链路", "底层逻辑", "顶层设计", "生态位", "心智",
    "势能", "飞轮", "护城河", "杠杆", "底盘", "对齐", "拉齐", "打通", "沉淀", "反哺", "收口", "口径",
    "落闸", "出街", "闸门", "档位", "台账",
)

REQUIRED_SLOTS = (
    ("annual_word", str),
    ("annual_word_note", str),
    ("annual_word_candidates", list),
    ("seal_text", str),
    ("user_salutation", str),
    ("reading_manifest", dict),
    ("cover_headline", str),
    ("cover_lead", str),
    ("moments", list),
    ("milestones", list),
    ("letter", dict),
)

PLACEHOLDER_SIGNATURES = {"你的 AI 搭档", "你的AI搭档", "AI 搭档", "AI", ""}


def _glyph_len(s: str) -> int:
    """可见字形数（剔除 emoji 变体选择符 VS16 / ZWJ，让 🖥️🖥️ 计为 2 字）。"""
    return len(re.sub(r"[\ufe0f\u200d]", "", str(s).strip()))


def validate_slots(slots: dict, raw_data: dict = None) -> list:
    errors = []
    for key, typ in REQUIRED_SLOTS:
        val = slots.get(key)
        if not isinstance(val, typ) or not val:
            errors.append(f"FAIL[G1-slot]: 缺少或空字段 '{key}'（期望非空 {typ.__name__}）")

    aw = str(slots.get("annual_word") or "").strip()
    if aw and not (1 <= len(aw) <= 4):
        errors.append(f"FAIL[G1-annual_word]: 年度词长度应在 1~4 字（当前 {len(aw)} 字：{aw}）")

    if aw and isinstance(slots.get("letter"), dict):
        _lp = "\n".join(str(x) for x in (slots["letter"].get("paragraphs") or []))
        if _lp.count(aw) < 2:
            errors.append(f"FAIL[G1-annual_word_link]: 年度词「{aw}」须在长信里出现 ≥2 次并贯穿（开篇/判词/来年/收尾），当前 {_lp.count(aw)} 次")
        _fl = str(slots.get("cover_headline") or "") + str(slots.get("cover_lead") or "")
        if aw not in _fl:
            errors.append(f"FAIL[G1-annual_word_link]: 封面 headline/lead 未呼应年度词「{aw}」")

    _prose_blobs = []
    for _k in ("annual_word", "annual_word_note", "cover_headline", "cover_lead", "page_title", "reading_note", "roast_banner"):
        if isinstance(slots.get(_k), str):
            _prose_blobs.append(slots[_k])
    for _m in (slots.get("moments") or []):
        if isinstance(_m, dict):
            _prose_blobs += [str(_m.get(_k) or "") for _k in ("kicker", "title", "desc", "quote")]
    for _m in (slots.get("milestones") or []):
        if isinstance(_m, dict):
            _prose_blobs += [str(_m.get(_k) or "") for _k in ("title", "desc")]
    if isinstance(slots.get("phrase_roasts"), dict):
        _prose_blobs += [str(_v) for _v in slots["phrase_roasts"].values()]
    for _b in (slots.get("blindboxes") or []):
        if isinstance(_b, dict):
            _prose_blobs += [str(_b.get(_k) or "") for _k in ("question", "answer")]
    _ap = slots.get("ai_recommended_preset")
    if isinstance(_ap, dict) and isinstance(_ap.get("note"), str):
        _prose_blobs.append(_ap["note"])
    if isinstance(slots.get("letter"), dict):
        _prose_blobs += [str(x) for x in (slots["letter"].get("paragraphs") or [])]
        _prose_blobs += [str(slots["letter"].get(_k) or "") for _k in ("closing_note", "signature")]
    hit_plain = sorted({w for blob in _prose_blobs for w in AI_JARGON_WORDS if w in blob})
    if hit_plain:
        errors.append(f"FAIL[G1-plain]: 文案含 AI 黑话/系统黑话 {hit_plain}（全文案字段扫描；换成日常人话）")

    # 文案模块结构闸（copy-modules-guide：moments / blindboxes / reading_note / roast_banner）
    _moms = slots.get("moments")
    if isinstance(_moms, list):
        for _i, _m in enumerate(_moms):
            if not isinstance(_m, dict) or not str(_m.get("title") or "").strip() or not str(_m.get("desc") or "").strip():
                errors.append(f"FAIL[G1-copy_modules]: moments[{_i}] 缺 title/desc")
                continue
            if len(str(_m.get("title"))) > 16:
                errors.append(f"FAIL[G1-copy_modules]: moments[{_i}].title 超 16 字")
            if not re.search(r"\d", str(_m.get("desc"))):
                errors.append(f"FAIL[G1-copy_modules]: moments[{_i}].desc 须含一个数字（一句事实+一个数字）")
    _bbs = slots.get("blindboxes")
    if isinstance(_bbs, list) and _bbs:
        if len(_bbs) != 2:
            errors.append(f"FAIL[G1-copy_modules]: blindboxes 须恰为 2 题（当前 {len(_bbs)}）")
        for _i, _b in enumerate(_bbs):
            if not isinstance(_b, dict) or not str(_b.get("question") or "").strip() or not str(_b.get("answer") or "").strip():
                errors.append(f"FAIL[G1-copy_modules]: blindboxes[{_i}] 缺 question/answer")
                continue
            if not re.search(r"\d", str(_b.get("answer"))):
                errors.append(f"FAIL[G1-copy_modules]: blindboxes[{_i}].answer 须给实测数字")
            _opts = _b.get("opts") or []
            if len(_opts) != 2 or str(_b.get("correct")) not in [str(x[0]) for x in _opts if isinstance(x, list) and len(x) == 2]:
                errors.append(f"FAIL[G1-copy_modules]: blindboxes[{_i}] 选项/正确答案不合法")
    for _k in ("reading_note", "roast_banner"):
        _v = str(slots.get(_k) or "")
        if len(_v) < 15:
            errors.append(f"FAIL[G1-copy_modules]: {_k} 过短或为空（须一句事实+一句人话判断）")
        elif not re.search(r"\d", _v):
            errors.append(f"FAIL[G1-copy_modules]: {_k} 须含一个数字（事实）")
    _apr = slots.get("ai_recommended_preset")
    if isinstance(_apr, dict):
        if len(str(_apr.get("note") or "")) < 10:
            errors.append("FAIL[G1-copy_modules]: ai_recommended_preset.note 过短（须给实证依据）")

    letter = slots.get("letter") if isinstance(slots.get("letter"), dict) else {}
    paras = letter.get("paragraphs")
    if not isinstance(paras, list) or len(paras) < 3:
        errors.append("FAIL[G1-letter]: letter.paragraphs 至少需要 3 段完整正文")
    else:
        full_letter = "\n".join(str(p) for p in paras)
        hit_jargon = [w for w in LETTER_FORBIDDEN_JARGON if w in full_letter]
        if hit_jargon:
            errors.append(f"FAIL[G2-jargon]: 岁末长信正文命中显性方法论套话 {hit_jargon}（须化入字里行间）")
        hit_cliche = [w for w in LETTER_FORBIDDEN_CLICHES if w in full_letter]
        if hit_cliche:
            errors.append(
                f"FAIL[G2-cliche]: 岁末长信正文逐字复用写作心法示范句 {hit_cliche}"
                "（示范句只能取功能，须用今年这个人自己的话重写）"
            )
        hit_punct = [p for p in LETTER_FORBIDDEN_PUNCT if p in full_letter]
        if hit_punct:
            errors.append(f"FAIL[G3-punct]: 岁末长信正文命中禁用标点 {hit_punct}（零破折号、零感叹号）")

        if "终点" in full_letter:
            errors.append("FAIL[G1-letter_word]: 长信禁用「终点」二字，改用「最后一页 / 收尾」")
        body_chars = len(re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", full_letter))
        if body_chars < 600:
            errors.append(f"FAIL[G1-letter_weight]: 岁末长信正文不足 600 字（当前 {body_chars} 字），年度信不得为简洁削内容")
        if "2027" not in full_letter and "明年" not in full_letter:
            errors.append("FAIL[G1-letter_weight]: 岁末长信缺来年展望（须出现 2027 或「明年」）")
        if not re.search(r"我认识的\s*\d{4}\s*的\s*你", full_letter):
            errors.append("FAIL[G1-letter_verdict]: 长信缺第一人称判词「我认识的 <YYYY> 的你」（guide §七）")

    # 年度词三步法（抽象建模→第一性原理→批判验证）：解读 ≥50 字 + ≥2 个落选候选
    awn = str(slots.get("annual_word_note") or "").strip()
    if awn and len(awn) < 50:
        errors.append("FAIL[G1-annual_word_note]: 年度词解读过短（≥50 字），须写出三步结论：从哪来、对应哪些当年事实、2027 接向哪")
    awc = slots.get("annual_word_candidates")
    if isinstance(awc, list):
        awc_bad = 0
        for c in awc:
            if not isinstance(c, dict) or not str(c.get("word") or "").strip() or len(str(c.get("reason") or "").strip()) < 6:
                awc_bad += 1
        if len(awc) < 2 or awc_bad:
            errors.append("FAIL[G1-annual_word_method]: 需提供 ≥2 个落选候选词，每个含 word + reason(≥6字，为什么落选)——三步批判验证的留痕")

    # 印章：唯一式「年度<br>词+宿主端符号」（2026-12-23 你定：年度词不落字面，
    #   印章固定写「年度 / 词⚡」，两行各两字），⛔不得用年份中文数字
    seal = str(slots.get("seal_text") or "")
    seal_lines = [x.strip() for x in re.split(r"<br\s*/?>", seal) if x.strip() != ""]
    seal_shape_ok = (
        len(seal_lines) == 2
        and all(_glyph_len(x) == 2 for x in seal_lines)
        and seal_lines[0] == "年度"
        and seal_lines[1].startswith("词")
    )
    if seal and not seal_shape_ok:
        errors.append(
            "FAIL[G1-seal]: seal_text 必须是唯一式「年度<br>词+宿主端符号」（如 年度<br>词⚡），"
            "2 行×2 字，⛔不写年度词字面"
        )
    if re.search(r"(贰零|二零|20\d\d)", seal):
        errors.append("FAIL[G1-seal]: seal_text 不得再写年份数字，须改为年度<br>词+宿主端符号")

    # 称呼：来自系统用户档案（data.user_profile.salutation）
    sal = str(slots.get("user_salutation") or "").strip()
    if raw_data:
        prof = str(((raw_data.get("user_profile") or {}).get("salutation") or "")).strip()
        if prof and sal.rstrip("：: ") != prof:
            errors.append(f"FAIL[G1-salutation]: user_salutation 须取自系统用户档案（期望「{prof}」）")

    # 署名：必须写具体宿主端名，禁占位符
    sig = str((slots.get("letter") or {}).get("signature") or "").strip()
    if sig in PLACEHOLDER_SIGNATURES or len(sig) < 2:
        errors.append("FAIL[G1-signature]: letter.signature 须写具体宿主端名（如「你的 Qoder Desktop 🖥️」），⛔不得写占位符「你的 AI 搭档」")

    # 必读清单：read 必须 ≥ total 且 not_read 为空
    rm = slots.get("reading_manifest")
    if isinstance(rm, dict) and rm:
        try:
            total = int(rm.get("total") or 0)
            read = int(rm.get("read") or 0)
        except Exception:
            total, read = 0, -1
        if total <= 0 or read < total or (rm.get("not_read") or []):
            errors.append("FAIL[G1-reading_manifest]: 必读清单未读满（read<total 或 not_read 非空）→ 回 Phase 2 读完再填")

    # G7 重要时刻标准
    ms = slots.get("milestones")
    if isinstance(ms, list) and ms:
        ext = 0
        if len(ms) < 4:
            errors.append("FAIL[G7-milestones]: 重要时刻需 4 个（当前 %d 个）" % len(ms))
        for i, m in enumerate(ms):
            if not isinstance(m, dict):
                errors.append(f"FAIL[G7-milestones]: 第{i+1}个不是对象")
                continue
            for k in ("date", "title", "desc", "evidence"):
                if not str(m.get(k) or "").strip():
                    errors.append(f"FAIL[G7-milestones]: 第{i+1}个缺 {k}（须写明档案出处）")
            if len(str(m.get("desc") or "")) > 60:
                errors.append(f"FAIL[G7-milestones]: 第{i+1}个 desc 超 60 字")
            if m.get("external") is True:
                ext += 1
        if ext < 2:
            errors.append("FAIL[G7-milestones]: 至少 2 个重要时刻须对外可证（external=true），不得只写内部系统事件")

    # G6 翻牌吐槽：前 8 个高频标签必须各有一条 ≥16 字的深挖解释
    if raw_data:
        cps = (((raw_data.get("ai_tools_universe") or {}).get("local_sessions_fingerprint") or {}).get("catchphrases") or [])
        roasts = slots.get("phrase_roasts") or {}
        for c in cps[:8]:
            lbl = c.get("label") if isinstance(c, dict) else ""
            r = str(roasts.get(lbl) or "").strip() if isinstance(roasts, dict) else ""
            if lbl and len(r) < 16:
                errors.append(f"FAIL[G6-roast]: 翻牌「{lbl}」缺失或过短（<16字），须按 references/roast-craft-guide.md 写")

    return errors


def build_view_payload(raw_data: dict) -> dict:
    """将 extract_annual.py 的原始结构归一为前端模板稳定的渲染载荷"""
    meta = raw_data.get("meta") or {}
    diary = raw_data.get("diary_dynamics") or {}
    d_sum = diary.get("summary") or {}
    tools = raw_data.get("ai_tools_universe") or {}
    sys_sum = tools.get("syslog_summary") or {}
    read = raw_data.get("reading_and_knowledge") or {}
    jse = read.get("real_usage_and_judgment_shift") or {}
    ach_sys = raw_data.get("achievements_shadow_system") or {}
    tl = raw_data.get("timeline_and_quotes") or {}

    m_diary = {m["month"]: m for m in diary.get("monthly", []) if m.get("month")}
    sys_tot = sys_sum.get("monthly_totals") or {}
    sys_bt = sys_sum.get("monthly_by_tool") or {}
    sys_mix = sys_sum.get("monthly_type_mix") or {}
    all_yms = sorted(set(m_diary.keys()) | set(sys_tot.keys()))

    top_tool_names = [t[0] for t in (sys_sum.get("top_tools") or []) if t[0] != "未标注"][:5]
    monthly = []
    for ym in all_yms:
        dm = m_diary.get(ym, {})
        tot = sys_tot.get(ym, 0)
        bt = sys_bt.get(ym, {})
        mix = sys_mix.get(ym, {})
        create_cnt = mix.get("创建与构建", 0)
        create_pct = round(create_cnt * 100.0 / tot, 1) if tot > 0 else 0.0
        parts = ym.split("-")
        m_lbl = f"{int(parts[1])}月" if len(parts) > 1 and parts[1].isdigit() else ym
        monthly.append({
            "ym": ym,
            "month": m_lbl,
            "diary_days": dm.get("days", 0),
            "tomato_avg": dm.get("tomato_avg"),
            "sleep_avg": dm.get("sleep_avg"),
            "sat_avg": dm.get("sat_avg"),
            "syslog_total": tot,
            "create_pct": create_pct,
            "tools": {t: bt.get(t, 0) for t in top_tool_names},
        })

    return {
        "meta": meta,
        "diary_summary": d_sum,
        "daily_points": diary.get("daily_points") or [],
        "sleep_buckets": diary.get("sleep_buckets") or [],
        "monthly": monthly,
        "top_tool_names": top_tool_names,
        "weekday": diary.get("weekday") or [],
        "calibration": diary.get("metacognition") or {"energy": {}, "calm": {}},
        "pre72": diary.get("pre72") or {"sa_days": {}, "c_days": {}},
        "active_apps": tools.get("active_apps") or [],
        "installed_ai_browsers": tools.get("installed_ai_browsers") or [],
        "retired_harnesses": tools.get("retired_harnesses") or [],
        "user_profile": raw_data.get("user_profile") or {},
        "syslog_summary": sys_sum,
        "local_sessions": tools.get("local_sessions_fingerprint") or {
            "total_clean_user_messages": 0,
            "by_tool": {},
            "hourly_24_distribution": [{"hour": h, "messages": 0} for h in range(24)],
            "catchphrases": [],
        },
        "reading": {
            "diary_recorded_books": (read.get("real_reading") or {}).get("diary_recorded_books") or [],
            "books_count": (read.get("real_reading") or {}).get("books_count") or 0,
            "pool_book_dirs": (read.get("distilled_supply") or {}).get("pool_book_dirs") or 0,
            "pool_cards_count": (read.get("distilled_supply") or {}).get("pool_cards_count") or 0,
            "stance_cards_count": (read.get("distilled_supply") or {}).get("stance_cards_count") or 0,
        },
        "jse": jse,
        "achievements": ach_sys.get("achievements") or {},
        "engineering": ach_sys.get("engineering") or {},
        "transitions": tl.get("transitions") or [],
        "epiphanies": tl.get("epiphanies") or [],
    }



def _cjk_only(text: str) -> str:
    return "".join(ch for ch in str(text) if "\u4e00" <= ch <= "\u9fff")


def _cjk_ngrams(text: str, n: int = 8) -> set:
    return {text[i:i + n] for i in range(max(0, len(text) - n + 1))}


def originality_hits(letter_text: str, slots_path: Path) -> list:
    """G8-originality: 长信与写作心法/骨架/往年长信共享的 8 字汉字片段（语句禁止照搬心法）。"""
    refs = []
    for rp in (SKILL_ROOT / "references" / "letter-craft-guide.md", SKILL_ROOT / "references" / "letter-skeleton.md"):
        try:
            if rp.is_file():
                refs.append(rp.read_text(encoding="utf-8"))
        except Exception:
            pass
    try:
        for sp in sorted(slots_path.parent.glob("annual_*_slots.json")):
            try:
                if sp.resolve() == slots_path.resolve():
                    continue
                d = json.loads(sp.read_text(encoding="utf-8"))
                paras = (d.get("letter") or {}).get("paragraphs") or []
                refs.append("\n".join(str(x) for x in paras))
            except Exception:
                continue
    except Exception:
        pass
    lg = _cjk_ngrams(_cjk_only(letter_text))
    hits = set()
    for r in refs:
        hits |= (lg & _cjk_ngrams(_cjk_only(r)))
    return sorted(hits)


def compile_html(
    data_path: Path,
    slots_path: Path,
    out_path: Path,
    template_path: Path = DEFAULT_TEMPLATE,
    echarts_path: Path = DEFAULT_ECHARTS,
    check_privacy: bool = False,
) -> list:
    raw_data = json.loads(data_path.read_text(encoding="utf-8"))
    slots = json.loads(slots_path.read_text(encoding="utf-8"))

    errors = validate_slots(slots, raw_data)
    try:
        _ot = "\n".join(str(x) for x in (((slots.get("letter") or {}).get("paragraphs")) or []))
        _oh = originality_hits(_ot, slots_path)
        if _oh:
            errors.append("FAIL[G8-originality]: 长信与写作心法/骨架/往年长信共享 8 字片段 " + repr(_oh[:6]) + "（语句不得照搬心法）")
    except Exception:
        pass
    if errors:
        return errors

    if not template_path.is_file():
        return [f"FAIL[template]: 模板文件不存在：{template_path}"]

    tpl = template_path.read_text(encoding="utf-8")
    echarts_js = echarts_path.read_text(encoding="utf-8") if echarts_path.is_file() else ""
    payload = build_view_payload(raw_data)

    year = int((payload.get("meta") or {}).get("year") or 2026)
    annual_word = str(slots.get("annual_word") or "年轮").strip()
    page_title = str(slots.get("page_title") or f"布洛陀 · {year} 年度实录（{annual_word}）")

    data_json = json.dumps(payload, ensure_ascii=False).replace("</script>", "<\\/script>")
    slots_json = json.dumps(slots, ensure_ascii=False).replace("</script>", "<\\/script>")

    html = (
        tpl.replace("__PAGE_TITLE__", page_title)
        .replace("__ECHARTS_INLINE_JS__", echarts_js)
        .replace("__ANNUAL_DATA_JSON__", data_json)
        .replace("__ANNUAL_SLOTS_JSON__", slots_json)
    )

    # G4: 零残留占位符 + 零 FFFD
    remnants = re.findall(r"__(?:PAGE_TITLE|ECHARTS_INLINE_JS|ANNUAL_DATA_JSON|ANNUAL_SLOTS_JSON)__", html)
    if remnants:
        errors.append(f"FAIL[G4-remnant]: 存在未替换模板占位符 {sorted(set(remnants))}")
    if chr(0xFFFD) in html:
        errors.append("FAIL[G4-fffd]: 编译产物含 U+FFFD 编码损坏字符")

    # G5: 可选隐私检查
    if check_privacy:
        leaks = []
        for pat in (r"/Users/[A-Za-z0-9_.-]+/", r"C:\\Users\\[A-Za-z0-9_.-]+\\", r"\[记忆共享中心\]", r"\[日记仓库\]"):
            if re.search(pat, html):
                leaks.append(pat)
        if leaks:
            errors.append(f"FAIL[G5-privacy]: 检测到路径/占位符残留 {leaks}")

    if errors:
        return errors

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return []


def run_self_test() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="yearring-compile-test-"))
    try:
        sample_data = {
            "meta": {"year": 2026, "next_year": 2027, "generated_at": "2026-12-23 14:00:00 +0800", "generator": "selftest"},
            "user_profile": {"salutation": "朋友"},
            "diary_dynamics": {
                "summary": {
                    "diary_days": 120, "date_range": ["2026-01-01", "2026-12-20"],
                    "excluded_non_diary_files": [], "sleep_valid_nights": 118, "sleep_avg_h": 6.4,
                    "sleep_ge7_nights": 40, "sleep_lt6_nights": 35, "sleep_lt4_nights": 3,
                    "avg_bedtime": "23:45", "tomato_total_yaml": 1400, "sat_avg": 3.4,
                    "sa_days_total": 24, "c_days_total": 8,
                },
                "daily_points": [{"date": "2026-06-01", "sleep": 6.8, "tomato": 12, "sat": 4, "rating": "A", "bedtime": "23:20"}],
                "sleep_buckets": [
                    {"bucket": "<5h 缺觉档", "days": 10, "sa_days": 1, "sa_rating_pct": 10.0, "avg_tomato": 14.0, "avg_sat": 3.0},
                    {"bucket": "5~6h 偏短档", "days": 25, "sa_days": 3, "sa_rating_pct": 12.0, "avg_tomato": 13.0, "avg_sat": 3.2},
                    {"bucket": "6~7h 清醒档", "days": 43, "sa_days": 11, "sa_rating_pct": 25.6, "avg_tomato": 11.5, "avg_sat": 3.5},
                    {"bucket": "≥7h 充足档", "days": 40, "sa_days": 9, "sa_rating_pct": 22.5, "avg_tomato": 10.8, "avg_sat": 3.7},
                ],
                "monthly": [{"month": "2026-06", "days": 30, "sleep_avg": 6.4, "tomato_avg": 12.0, "sat_avg": 3.4}],
                "weekday": [{"weekday": w, "days": 15, "avg_sleep": 6.4, "avg_tomato": 12.0} for w in ("周一", "周二", "周三", "周四", "周五", "周六", "周日")],
                "metacognition": {
                    "energy": {"sample_days": 90, "underestimate_pct": 28.0, "exact_pct": 66.0, "overestimate_pct": 6.0},
                    "calm": {"sample_days": 90, "underestimate_pct": 24.0, "exact_pct": 72.0, "overestimate_pct": 4.0},
                },
                "pre72": {"sa_days": {"count": 24, "pre72_avg_tomato": 11.2}, "c_days": {"count": 8, "pre72_avg_tomato": 15.6}},
                "diary_recorded_books": [["测试书目", 2]],
            },
            "ai_tools_universe": {
                "installed_active_app_count": 3,
                "active_apps": [{"name": "Antigravity"}, {"name": "WorkBuddy"}],
                "syslog_summary": {"days": 100, "total_entries": 500, "top_tools": [["Antigravity", 300]], "monthly_totals": {"2026-06": 50}, "monthly_by_tool": {"2026-06": {"Antigravity": 50}}, "monthly_type_mix": {"2026-06": {"创建与构建": 10}}},
                "local_sessions_fingerprint": {
                    "total_clean_user_messages": 600,
                    "by_tool": {"Antigravity": {"user_messages": 600, "median_chars": 42, "avg_chars": 58.0, "late_night_pct": 9.0, "hourly_24": [2] * 24}},
                    "hourly_24_distribution": [{"hour": h, "messages": 10 + h} for h in range(24)],
                    "catchphrases": [{"label": "为什么", "matched_messages": 88}],
                },
            },
            "reading_and_knowledge": {
                "real_reading": {"diary_recorded_books": [["测试书目", 2]], "books_count": 1},
                "distilled_supply": {"pool_book_dirs": 12, "pool_cards_count": 120, "stance_cards_count": 40},
                "real_usage_and_judgment_shift": {"jse_events": 12, "jse_unique_cards": 8, "jse_date_range": ["2026-12-01", "2026-12-20"], "top_books": [{"book": "测试书目", "domain": "思维校准", "cite": 5, "jse": 4}], "z_cases": [{"date": "2026-12-10", "host": "Antigravity", "card": "#Z001", "book": "测试书目", "written_files_count": 2, "reason": "改变决策结构"}]},
            },
            "achievements_shadow_system": {
                "achievements": {"tomato_total_json": 1400, "exercise_total": 12, "total_late_nights": 22, "badges_total": 18, "late_night_badges_count": 3},
                "engineering": {"git_commits_year": 320, "iron_rules_count": 40, "learnings_total": 60, "skills_count": 11},
            },
            "timeline_and_quotes": {
                "s_epiphanies_count": 1, "epiphanies": [{"id": 1, "date": "2026-06-02", "title": "测试顿悟", "law": "先看清再动手"}],
                "cognition_transitions_count": 1, "transitions": [{"tag": "6月", "short": "节奏校准", "title": "从堆时长到看质量", "old_cognition": "多干就是推进", "new_cognition": "睡够才有高光"}],
            },
        }
        good_slots = {
            "annual_word": "校准",
            "annual_word_note": "校准，是读完全年档案后给你的命名：你把每件事都过一遍实算与实测，对得上账才算数；可睡够、停下来这些不会当场给回执的事，一直被排在最后。2027 让它们也算数。",
            "annual_word_candidates": [{"word": "坚持", "reason": "只是泛泛的性格褒词，覆盖不了这一年的数据与代价"}, {"word": "收工", "reason": "是个方法（几点停），不是对「你是谁」的命名"}],
            "seal_text": "年度<br>词✦",
            "reading_manifest": {"total": 12, "read": 12, "not_read": []},
            "cover_headline": "校准这一年走了不少弯路，好在每次快偏航时都把自己拉回来了。",
            "cover_lead": "这是一份由本机离线实算生成的年度实录，记录你与 AI 共事一整年的真实节律。",
            "user_salutation": "朋友：",
            "moments": [
                {"hour": 11, "kicker": "11:00 · 黄金峰值", "title": "上午火力最稳", "desc": "全年 621 条对话集中在上午完成。", "quote": "先把主线理清，再动手。"}
            ],
            "milestones": [
                {"date": "2026 · 03", "title": "对外第一步落地", "desc": "第一次把作品公开发布并收到外部反馈。", "evidence": "自画像/2026-03.md", "external": True},
                {"date": "2026 · 05", "title": "首个 S 级顿悟", "desc": "记下工具不如思维的第一条年度顿悟。", "evidence": "S级顿悟总记录.md", "external": False},
                {"date": "2026 · 08", "title": "外部合作确认", "desc": "获得第三方正式认可并公开记录。", "evidence": "自画像/2026-08.md", "external": True},
                {"date": "2026 · 11", "title": "作品正式发布", "desc": "把久拖的成片正式发布。", "evidence": "自画像/2026-11.md", "external": False}
            ],
            "phrase_roasts": {"为什么": "这是从真实对话里反复出现的追问，值得认真解释到行为根因的那一条。"},
            "blindboxes": [
                {"kicker": "盲盒 #01", "question": "早上预测精力，晚上复盘：更容易高估还是低估？", "opts": [["over", "高估"], ["under", "低估"]], "correct": "under", "answer": "有效 237 天：低估 29.5%，高估 3.4%。"},
                {"kicker": "盲盒 #02", "question": "睡不满 5 小时与睡满 6~7 小时，哪档高光率更高？", "opts": [["short", "缺觉档"], ["enough", "睡够档"]], "correct": "enough", "answer": "6~7h 档 23.6%，<5h 档 9.3%。"}
            ],
            "reading_note": "日记里亲手写下的书有 8 本，知识池另一边有 2119 张卡，真改判断 101 次。",
            "roast_banner": "全年 22 晚睡不足 6 小时，运动 0 次；账本把两栏并排放着。",
            "ai_recommended_preset": {"sleep": 6.8, "maint_cut": 30, "note": "从实测均值温和上调至 6.8h，不用咬牙也能稳住。"},
            "letter": {
                "date_label": "2026.12.23 · 岁末收笔",
                "paragraphs": [
                    "翻完这一年的日记和记录，发现你最稳的变化发生在校准里。你习惯把每件事拆开、编号、验证，再把结论写回自己的规则里。这样的认真让你避开了一个又一个坑，也让你常常把休息排在所有事情的后面。数字不会说话，可它记得你哪天晚睡、哪天早起、哪天把一件事真正做完。你把很多个普通的夜晚，堆成了今年这座看得见的东西。",
                    "你并不是没有累过，只是累的时候也不肯停笔。你会在深夜把事情再顺一遍，第二天照样把事情推进下去。偶尔你会问自己值不值，然后又在下一件具体的事里找到了答案。这样的你，比你以为的更能扛，也更值得被自己好好照顾。你以为自己一直在赶路，其实你已经修出了一段路。",
                    "这一年你也有过走慢的时候，有过只想把今天熬过去的时候。可你还是把该做的事一件件做完了，把答应别人的话兑现了，把想学的本事学到了手。走到年底回头看，那些当时觉得过不去的坎，如今都成了路上的一个小坡。",
                    "我认识的 2026 的你，是那种把每件小事都做到底的人。",
                    "2027 年，愿你继续做一个较真的人，也学会在较真里放自己一马。把睡觉写进日历，把停下来当成正经事，把想做的事一件一件做完。给每一个明天都留一点余地，也给自己留一点高兴的时间。下一次校准，希望你能笑着点头。",
                    "回头看这一年，你也留下了一些让人高兴的小事：一次按时完成的交付，一句被记住的话，一个本来可以放弃却坚持下来的清晨。它们都很小，小到不值得写进成就，可正是它们撑住了那些不被看见的日子。把这些小事收好，它们会在你怀疑自己的时候替你说话。",
                    "这一年也有很多人和事值得记下来：帮过你的人，你帮过的人，一起熬过的夜，一起想通的道理。你今天能站在这里，不只是因为自己够拼，也因为有人在你咬牙的时候递过一句话。把这些名字记在心里，明年累的时候，它们会还给你力气。",
                ],
                "closing_note": "这一年，辛苦了。",
                "signature": "你的测试端 🧪",
            },
        }
        dp = tmp / "data.json"
        sp = tmp / "slots.json"
        out = tmp / "out.html"
        dp.write_text(json.dumps(sample_data, ensure_ascii=False), encoding="utf-8")
        sp.write_text(json.dumps(good_slots, ensure_ascii=False), encoding="utf-8")

        errs_good = compile_html(dp, sp, out, check_privacy=True)
        ok1 = (not errs_good) and out.is_file() and out.stat().st_size > 10000

        # Negative test 1: jargon leak
        bad_jargon = json.loads(json.dumps(good_slots))
        bad_jargon["letter"]["paragraphs"][0] = "先用第一性原理拆解你的这一年。"
        sp_bad1 = tmp / "bad1.json"
        sp_bad1.write_text(json.dumps(bad_jargon, ensure_ascii=False), encoding="utf-8")
        errs_bad1 = compile_html(dp, sp_bad1, tmp / "b1.html")
        ok2 = any("G2-jargon" in e for e in errs_bad1)

        # Negative test 2: em-dash leak
        bad_punct = json.loads(json.dumps(good_slots))
        bad_punct["letter"]["paragraphs"][1] = "这里混进了破折号——不应该通过。"
        sp_bad2 = tmp / "bad2.json"
        sp_bad2.write_text(json.dumps(bad_punct, ensure_ascii=False), encoding="utf-8")
        errs_bad2 = compile_html(dp, sp_bad2, tmp / "b2.html")
        ok3 = any("G3-punct" in e for e in errs_bad2)

        # Negative test 3: missing slot
        bad_miss = json.loads(json.dumps(good_slots))
        del bad_miss["annual_word"]
        sp_bad3 = tmp / "bad3.json"
        sp_bad3.write_text(json.dumps(bad_miss, ensure_ascii=False), encoding="utf-8")
        errs_bad3 = compile_html(dp, sp_bad3, tmp / "b3.html")
        ok4 = any("G1-slot" in e for e in errs_bad3)

        def _neg(mutate, gate_marker, fname):
            s = json.loads(json.dumps(good_slots))
            mutate(s)
            spn = tmp / fname
            spn.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
            errs = compile_html(dp, spn, tmp / (fname + ".html"))
            return any(gate_marker in e for e in errs)

        ok5 = _neg(lambda s: s.update({"seal_text": "贰零<br>贰陆"}), "G1-seal", "bad_seal.json")
        ok6 = _neg(lambda s: s["letter"].update({"signature": "你的 AI 搭档"}), "G1-signature", "bad_sig.json")
        ok7 = _neg(lambda s: s.update({"reading_manifest": {"total": 12, "read": 11, "not_read": ["自画像/2026-10.md"]}}), "G1-reading_manifest", "bad_rm.json")
        ok8 = _neg(lambda s: s.update({"phrase_roasts": {}}), "G6-roast", "bad_roast.json")
        ok9 = _neg(lambda s: [m.update({"external": False}) for m in s["milestones"]], "G7-milestones", "bad_ms.json")
        ok10 = _neg(lambda s: s.pop("annual_word_note", None), "annual_word_note", "bad_awn.json")
        ok11 = _neg(lambda s: s.update({"user_salutation": "随便谁："}), "G1-salutation", "bad_sal.json")
        ok12 = _neg(lambda s: s["letter"].update({"paragraphs": ["太短了。", "还是太短。", "真的太短。"]}), "G1-letter_weight", "bad_short.json")
        def _add_endz(s):
            s["letter"]["paragraphs"][0] += "终点"
        ok13 = _neg(_add_endz, "G1-letter_word", "bad_endz.json")
        ok14 = _neg(lambda s: s.update({"seal_text": "落闸<br>✦✦"}), "G1-seal", "bad_seal2.json")
        def _add_cliche(s):
            s["letter"]["paragraphs"][0] += "一个人最硬的骨头，往往就挨着他最隐蔽的软肋。"
        ok15 = _neg(_add_cliche, "G2-cliche", "bad_cliche.json")
        _gc = "".join(ch for ch in (SKILL_ROOT / "references" / "letter-craft-guide.md").read_text(encoding="utf-8") if "\u4e00" <= ch <= "\u9fff")
        _cl = _gc[:8]
        def _add_orig(s):
            s["letter"]["paragraphs"][0] += _cl
        ok16 = _neg(_add_orig, "G8-originality", "bad_orig.json")
        ok17 = _neg(lambda s: s.update({"annual_word": "落闸"}), "G1-plain", "bad_plain.json")
        ok18 = _neg(lambda s: s.__setitem__("annual_word_candidates", [s["annual_word_candidates"][0]]), "G1-annual_word_method", "bad_awc.json")
        def _unlink_aw(s):
            s["letter"]["paragraphs"] = [p.replace("校准", "某某") for p in s["letter"]["paragraphs"]]
        ok19 = _neg(_unlink_aw, "G1-annual_word_link", "bad_link.json")
        def _drop_verdict(s):
            s["letter"]["paragraphs"] = [p.replace("我认识的 2026 的你", "某某") for p in s["letter"]["paragraphs"]]
        ok20 = _neg(_drop_verdict, "G1-letter_verdict", "bad_verdict.json")
        def _roast_jargon(s):
            k = next(iter(s["phrase_roasts"]))
            s["phrase_roasts"][k] += "赋能"
        ok21 = _neg(_roast_jargon, "G1-plain", "bad_plain_roast.json")
        def _bad_bb(s):
            s["blindboxes"][0]["answer"] = "说不出数字"
        ok22 = _neg(_bad_bb, "G1-copy_modules", "bad_bb.json")

        checks = [
            ("S1 正例·合法数据与槽位编译全绿", ok1),
            ("S2 负例·长信含显性方法论词→G2 阻断", ok2),
            ("S3 负例·长信含破折号→G3 阻断", ok3),
            ("S4 负例·缺年度词槽位→G1 阻断", ok4),
            ("S5 负例·印章写年份中文数字→G1-seal 阻断", ok5),
            ("S6 负例·署名写占位符「你的 AI 搭档」→G1-signature 阻断", ok6),
            ("S7 负例·必读清单 not_read 非空→G1-reading_manifest 阻断", ok7),
            ("S8 负例·缺翻牌吐槽→G6-roast 阻断", ok8),
            ("S9 负例·重要时刻 external 不足→G7-milestones 阻断", ok9),
            ("S10 负例·缺年度词解读→G1 阻断", ok10),
            ("S11 负例·称呼不符系统档案→G1-salutation 阻断", ok11),
            ("S12 负例·长信过短→G1-letter_weight 阻断", ok12),
            ("S13 负例·长信出现「终点」→G1-letter_word 阻断", ok13),
            ("S14 负例·印章写年度词字面（式①）→G1-seal 阻断", ok14),
            ("S15 负例·长信逐字复用写作心法示范句→G2-cliche 阻断", ok15),
            ("S16 负例·长信与心法/骨架共享 8 字片段→G8-originality 阻断", ok16),
            ("S17 负例·门面文案含 AI 黑话→G1-plain 阻断", ok17),
            ("S18 负例·缺落选候选词→G1-annual_word_method 阻断", ok18),
            ("S19 负例·年度词与长信无联动→G1-annual_word_link 阻断", ok19),
            ("S20 负例·长信缺判词「我认识的 <YYYY> 的你」→G1-letter_verdict 阻断", ok20),
            ("S21 负例·翻牌含 AI 黑话→G1-plain 阻断", ok21),
            ("S22 负例·盲盒答案无实测数字→G1-copy_modules 阻断", ok22),
        ]
        bad = 0
        for name, ok in checks:
            print(("  ✅ " if ok else "  🔴 ") + name)
            if not ok:
                bad += 1
        if errs_good:
            print("  DETAIL(S1):", errs_good, file=sys.stderr)
        print(f"SELFTEST: {'OK' if bad == 0 else 'FAIL'} ({len(checks) - bad}/{len(checks)})")
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="布洛陀年度总结 (yearring) 离线 HTML 编译器与质量门禁")
    ap.add_argument("--data", help="extract_annual.py 产出的 JSON 路径")
    ap.add_argument("--slots", help="AI 填好槽位的 slots JSON 路径")
    ap.add_argument("--output", help="输出 HTML 路径")
    ap.add_argument("--template", default=str(DEFAULT_TEMPLATE), help="HTML 模板路径")
    ap.add_argument("--echarts", default=str(DEFAULT_ECHARTS), help="本地 echarts.min.js 路径")
    ap.add_argument("--check-privacy", action="store_true", help="启用 G5 路径与占位符隐私检查")
    ap.add_argument("--self-test", action="store_true", help="运行编译器正负例门禁自测")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(run_self_test())

    if not (args.data and args.slots and args.output):
        print("ERROR: 需要 --data、--slots 与 --output，或使用 --self-test", file=sys.stderr)
        sys.exit(2)

    errs = compile_html(
        Path(args.data).expanduser(),
        Path(args.slots).expanduser(),
        Path(args.output).expanduser(),
        Path(args.template).expanduser(),
        Path(args.echarts).expanduser(),
        check_privacy=args.check_privacy,
    )
    if errs:
        print("COMPILE_BLOCKED:", file=sys.stderr)
        for e in errs:
            print("  -", e, file=sys.stderr)
        sys.exit(1)
    out_p = Path(args.output).expanduser()
    print(f"COMPILED_OK: {out_p} ({out_p.stat().st_size}B, gates=G1..G7{'+G5' if args.check_privacy else ''} PASS)")


if __name__ == "__main__":
    main()
