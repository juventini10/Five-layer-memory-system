#!/usr/bin/env python3
"""K2 切片生成器（v0.1·2026-08-24）——规格书 SSOT → 切片产物的单向流水线。

对齐 D3 设计定稿 §6.2/6.3：
  - core_slice: 注入声明+L1（每会话必注·0.96x SOUL）
  - L6 反向切片: priority=high（对抗性重注·每会话必注）
  - L2/L3/L4/L5 域切片: 按 trigger 路由（按需注入）

幂等可重跑：只读规格书→写切片产物目录，重跑输出一致（src_hash 校验）。
对齐引擎验收四问：契约明确（进规格书/出切片 md）/真源唯一（规格书）/幂等/评测挂接。

用法:
  python3 k2_slice_generator.py [--out 产物目录] [--dry-run]
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import hashlib
import os
import re
import sys
import datetime

# 路径相对本目录的上级「数字分身/」（真身 K2切片蒸馏/ 与部署态 k2-slice-generator/ 同构）：
#   规格书在「数字分身/」根（本目录的上级）；切片恒定输出到 <数字分身>/K2切片蒸馏/slices/。
#   ⚠️ 2026-10-05 路径口径收敛（审计报告 P1-1·方案C）：不论真身/部署态，输出恒定落
#      <数字分身>/K2切片蒸馏/slices —— 与安装器检测 / hook 读者 / 端 Skill / 《入门指南-通用版》
#      口径一致（单一真源）。此前落 BASE/slices，部署态脚本在 k2-slice-generator/ 时
#      会错落 k2-slice-generator/slices，致安装器与 ~15 个 hook 找不到切片。
#   不写死任何机器的绝对路径，拷贝到任意端、无参数即可跑。
# ── A4 来源唯一性迁移（2026-10-18）：路径不再由 __file__ 位置派生 ──
#   搬入 脚本中心/分身/ 后「脚本所在目录的上一级」会算到 脚本中心/，切片将错落
#   脚本中心/K2切片蒸馏/slices —— 即本文件注释自证过的旧病（"致安装器与 ~15 个 hook
#   找不到切片"）在中心复发。取径改走 runtime_paths 单一出口
#   （键 twin / twin_spec / twin_slices 早在位，见 runtime_paths.json 14 键，⛔新增键）。
#   装载姿势照本仓先例：中心子目录跨目录引 rp＝12 件在用形态。
#   ⚠️ 一律 realpath 而非 abspath：旧址将以软链形态被 slice_watch 调用，
#   abspath(__file__) 返回的是软链路径 ⇒ dirname(dirname()) 错位到档案根
#   （对齐 install_script_center.py 那条 2026-10-05 三验实抓警告 + realpath 下沉判据）。
def _rp_find_root(_d):
    """两态自适应上溯：作者端件在 <档案>/脚本中心/分身[/d4_behavior]，装机端件在 <MC>/数字分身/k2-slice-generator。
    逐级向上，每级试「该目录」与「该目录/脚本中心」，命中 runtime_paths.py 即返回（≤4 级）。
    ⛔写死上溯级数（2026-10-18 A5 写死两级令 d4_behavior 层 22 支装载必崩·本窗自纠）。"""
    for _ in range(4):
        for _c in (_d, os.path.join(_d, "脚本中心")):
            if os.path.isfile(os.path.join(_c, "runtime_paths.py")):
                return _c
        _up = os.path.dirname(_d)
        if _up == _d:
            break
        _d = _up
    return None


import sys as _rp_sys
_RP_ROOT = _rp_find_root(os.path.dirname(os.path.realpath(__file__)))
if _RP_ROOT and _RP_ROOT not in _rp_sys.path:
    _rp_sys.path.insert(0, _RP_ROOT)
from runtime_paths import rp
SPEC_DEFAULT = rp("twin_spec")
OUT_DEFAULT = rp("twin_slices")

# L3 运行时窄集真源：与 doenglingz_inject_prompt.RUNTIME_TRIGGERS["L3_行为规则"] 必须一致（自检对账）。
# 裸「验证/边界/方案/预置/是不是/能不能」不入 L3 层触发：验证/铁律走 rule_fragment_inject 单条通道，
# 具体条件性裁决走下方 manifest.l3_items 的条目级 triggers（来自规格书各条目 triggers: 行）。
DOMAIN_TRIGGERS = {
    "L2": ["分析", "为什么", "本质", "底层", "模式", "分类"],
    "L3": ["阻塞", "裁决", "该不该", "权衡", "优先级", "排期", "让步", "底线判断", "规则冲突", "铁律冲突", "授权边界"],
    "L4": ["文案", "口播", "表达", "故事", "命名", "变现"],
    "L5": ["盲区", "终审", "裁决归属", "边界"],
    "L6": ["冲动", "疲劳", "睡眠", "偏差", "对质"],
}

# L3 小节装载模式通用契约（面向全部装机用户，⛔不按小节编号猜用途）：
#   小节标题下显式写一行 `mode: items` → 该节按触发词单条/单块注入（正文入 manifest.l3_items，切片只放短索引）；
#   未写 `mode:` 或写 `mode: core` → 整节原样保留在 L3 通用核切片（安全默认，零抽走、零丢字）；
#   写了其它非法 mode 值 → 显式报错拒绝生成（⛔不静默把写错模式的小节当通用核整片灌入）。
L3_MODE_LINE_RE = re.compile(r"^\s*mode\s*[:：]\s*([A-Za-z_]+)\s*$")


def extract_core(spec):
    """注入声明 + L1 全量（恒驻最小核·设计意图）。

    跳过 ## 🔧 机制登记（指针）：其为纯导航指针（零问题门禁/童灵思考），
    按 K2 定案「以 trigger 簇为边界·到处调用非到处注入」应按需 Read 规格书，不进恒驻核。
    2026-09-11 恒驻核瘦身：10973B→9463B≈1.42×SOUL（目标≤1.5×）。
    """
    decl_m = re.search(r"^## ⚡ 运行时注入声明.*?(?=^## 🔧 机制登记|^## 📍 续蒸游标)", spec, re.M | re.S)
    decl = decl_m.group(0).strip() if decl_m else ""
    l1_m = re.search(r"^## L1 · .*?(?=^## L2 · )", spec, re.M | re.S)
    l1 = l1_m.group(0).strip() if l1_m else ""
    return strip_meta(f"{decl}\n\n{l1}").strip()


def extract_layer(spec, num):
    """提取指定层（含标题）。"""
    m = re.search(rf"^## {num} · .*?(?=^## L?[1-6] · |^## 🔁|^## 📍|\Z)", spec, re.M | re.S)
    return strip_meta(m.group(0)).strip() if m else ""


def strip_meta(text):
    """剔除写作期 HTML 注释（骨架模板里的人话引导等元信息），不进切片。
    兜底：即便 AI 据骨架生成规格书时没删干净引导，切片也不会残留。"""
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def _atomic_write(path, text):
    """同目录临时文件写全后 os.replace，防并发钩子/watcher 读到半写文件。"""
    tmp = "%s.tmp.%s" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def parse_triggers(block):
    m = re.search(r"(?m)^\s*triggers:\s*(.+)$", block)
    if not m:
        return []
    out = []
    for tok in re.split(r"[／/]", m.group(1)):
        w = tok.strip().strip("`").strip()
        if not w or w.startswith(("（", "(", "【", "<")) or len(w) > 40:
            continue
        if w not in out:
            out.append(w)
    return out


def _without_trigger_line(text):
    lines = [ln for ln in text.splitlines() if not re.match(r"^\s*triggers\s*[:：]", ln)]
    return "\n".join(lines).strip()


def _bullet_title(first_ln, fallback):
    m = re.search(r"\*\*(.+?)\*\*", first_ln)
    if m:
        t = m.group(1)
    else:
        t = re.sub(r"^-\s*(?:✅DO|⛔DO NOT|✅|⛔)?\s*", "", first_ln)[:18]
    t = re.split(r"[（(]", t, maxsplit=1)[0].strip()
    return t or fallback


def _parse_items_section(num, clean_ch):
    """把一个 mode: items 小节解析为 (items, group_meta)；兼容两种结构：

    A. 逐条自带 triggers：每个 `- ` 列表项下方紧跟自己的缩进 `  triggers:` 行 → 每条独立成 item；
       小节里未带独立 triggers 的说明/尾注文字收进 group_head/group_tail，注入命中条目时同组补注一次（零丢字）。
    B. 整节共享一组 triggers：无列表项自带 triggers（如整块纪律说明） → 整节正文合并成 1 个 item，
       id=小节号，使用小节级 triggers 注入，说明与判据段全部完整保留在同一个 text 里。
    """
    lines = clean_ch.splitlines()
    head_line = lines[0]
    sm = re.match(r"^###\s+([^\s]+)\s+(.+)$", head_line)
    sec_title_full = sm.group(2).strip() if sm else num
    sec_short = re.split(r"[（(]", sec_title_full, maxsplit=1)[0].strip() or sec_title_full
    if "：" in sec_short and len(sec_short) > 18:
        sec_short = sec_short.split("：", 1)[0].strip()
    body = lines[1:]

    head_parts, tail_parts, bullet_blocks = [], [], []
    sec_trig_lines = []
    cur = None

    def flush_cur():
        nonlocal cur
        if cur is not None:
            bullet_blocks.append(cur)
            cur = None

    for ln in body:
        if not ln.strip():
            continue
        if ln.startswith("- "):
            flush_cur()
            cur = [ln.rstrip()]
        elif cur is not None and ln.startswith((" ", "\t")):
            cur.append(ln.rstrip())
        else:
            flush_cur()
            if re.match(r"^triggers\s*[:：]", ln.strip()):
                sec_trig_lines.append(ln.strip())
            elif bullet_blocks:
                tail_parts.append(ln.strip())
            else:
                head_parts.append(ln.strip())
    flush_cur()

    trig_bullets = []
    untagged_texts = []
    for b_lines in bullet_blocks:
        own_tl = next((l for l in b_lines if re.match(r"^\s+triggers\s*[:：]", l)), None)
        own_trigs = parse_triggers(own_tl) if own_tl else []
        clean_b = _without_trigger_line("\n".join(b_lines))
        if own_trigs and clean_b:
            trig_bullets.append((clean_b, own_trigs))
        elif clean_b:
            untagged_texts.append(clean_b)

    groups = {}
    if trig_bullets:
        head_text = "\n".join(head_parts).strip()
        tail_text = "\n\n".join(untagged_texts + tail_parts).strip()
        groups[num] = {"section": num, "heading": head_line, "group_head": head_text, "group_tail": tail_text}
        items = []
        for k, (b_text, b_trigs) in enumerate(trig_bullets, 1):
            first_ln = b_text.splitlines()[0].strip()
            title = _bullet_title(first_ln, b_text[:16])
            items.append({
                "id": "%s-%02d" % (num, k), "group": num, "section": num,
                "title": title, "triggers": b_trigs, "text": b_text,
            })
        return items, groups

    # 模式 B：整节共享一组 triggers → 合成 1 个完整块 item（正文一字不丢，不含声明行与 triggers 行）
    sec_trigs = []
    for tl in sec_trig_lines:
        for w in parse_triggers(tl):
            if w not in sec_trigs:
                sec_trigs.append(w)
    body_text = _without_trigger_line("\n".join(body)).strip()
    if not body_text:
        return [], {}
    items = [{
        "id": num, "group": num, "section": num, "title": sec_short,
        "triggers": sec_trigs, "text": body_text,
    }]
    groups[num] = {"section": num, "heading": head_line, "group_head": "", "group_tail": ""}
    return items, groups


def extract_l3_parts(spec):
    """按显式 mode 声明切 L3（面向全部用户通用）：
    返回 (L3 通用核切片文本, l3_items 列表, groups_dict)。未声明 mode 的小节一律 core 原样保留。
    显式写非法 mode 值时抛 ValueError（fail-loud，由 main 拒绝生成，⛔不静默回退）。
    """
    l3 = extract_layer(spec, "L3")
    l3 = re.sub(r"\n---\s*$", "", l3).strip()
    hm = re.search(r"^## L3 · .+$", l3, re.M)
    header = hm.group(0) if hm else "## L3 · 行为规则"
    body = l3[hm.end():] if hm else l3
    chunks = re.split(r"(?m)(?=^### )", body)
    preamble = chunks[0].strip()
    core_blocks, items = [], []
    groups_all = {}
    for ch in chunks[1:]:
        ch = re.sub(r"\n---\s*$", "", ch.strip()).strip()
        if not ch:
            continue
        sm = re.match(r"^###\s+(\d+(?:\.\d+)*|[^\s]+)\s+([^\n]+)", ch)
        num = sm.group(1) if sm else ch.splitlines()[0].lstrip("# ").strip()
        mm = re.search(r"(?m)^\s*mode\s*[:：]\s*([A-Za-z_]+)\s*$", ch)
        mode_val = mm.group(1).lower() if mm else "core"
        if mode_val not in ("core", "items"):
            raise ValueError("L3 小节「%s」mode 值非法：%r（仅支持 core 或 items）" % (ch.splitlines()[0], mm.group(1)))
        clean_ch = "\n".join(ln for ln in ch.splitlines() if not L3_MODE_LINE_RE.match(ln)).strip()
        if mode_val == "core":
            core_blocks.append(clean_ch)
            continue
        sec_items, sec_groups = _parse_items_section(num, clean_ch)
        if not sec_items:
            # 空小节兜底不丢标题，按 core 保留
            core_blocks.append(clean_ch)
            continue
        items.extend(sec_items)
        groups_all.update(sec_groups)

    out = [header]
    if preamble:
        out.append(preamble)
    out.extend(core_blocks)
    if items:
        note = ("以下 %d 个条目来自规格书中标记 `mode: items` 的小节，全文存于规格书 SSOT，不在通用核整片常驻。"
                "对话命中各条目 `triggers` 时由注入器自动注入对应全文（每轮最多 2 个条目/块，命中词长者优先）；"
                "未命中条目需细读时按编号 Read 规格书。" % len(items))
        rows = ["| 编号 | 判据 |", "|---|---|"]
        for it in items:
            rows.append("| %s | %s |" % (it["id"], it["title"][:28].replace("|", "／")))
        idx_block = "### L3 条目索引（按需触发·单条展开）\n\n%s\n\n%s" % (note, "\n".join(rows))
        out.append(idx_block)
    core_text = "\n\n".join(x for x in out if x).strip()
    return core_text, items, groups_all


def slug(num, title):
    t = title.split("（")[0].split("·")[0].strip()
    return f"{num}_{t}"


def _self_test():
    fx = """# 测试规格书
## ⚡ 运行时注入声明
声明内容
## 🔧 机制登记（指针）
x
## L1 · 身份骨架
- **身份**：测试（来源: S1）
## L2 · 认知风格
- **思维**：拆解
## L3 · 行为规则（测试）
> 铁律边界指针测试行
### 3.1 协作硬规则
- **阻塞自绕**：自己先绕（来源: S1）
  triggers: 阻塞
### 3.5 条件性裁决
mode: items
- **规则甲**：第一条细则（来源: S2）
  triggers: 负例测试 / 判停
- **规则乙**：第二条细则（来源: S3）
  triggers: 规划谬误
### 3.7 时间管理（普通自定义节·未声明 mode）
- **早睡早起**：固定作息规则（来源: S9）
### 3.9 共享触发纪律（任意编号·整节共享一组 triggers）
mode: items
> 来源说明测试
- ✅DO **拐点审视**：列出反向信号并逐条评估
- ✅DO **稳态判断**：显式回答稳态或拐点
**适用域**：预测场景
**机械判据**：须含稳态/拐点标注
  triggers: 预测用户 / 拐点研判
## L4 · 表达DNA
- **风格**：简洁
## L5 · 盲区
- **边界**：未知
## L6 · 反向约束
- 睡眠优先
"""
    core, items, groups = extract_l3_parts(fx)
    assert "铁律边界指针测试行" in core and "阻塞自绕" in core
    assert "规则甲**：第一条细则" not in core and not re.search(r"(?m)^mode: items\s*$", core), "mode: items 正文或声明行不应留在通用核"
    assert "3.5-01" in core and "规则甲" in core and "3.9" in core, "索引表须带编号与标题"
    assert "负例测试" not in core and "预测用户" not in core, "紧凑索引表不应把长触发词列灌进切片"
    assert len(items) == 3, "预期 2 个逐条条目 + 1 个整节共享块条目，实得 %d" % len(items)
    assert items[0]["id"] == "3.5-01" and items[1]["id"] == "3.5-02"
    assert items[0]["triggers"] == ["负例测试", "判停"] and items[0]["text"] in fx
    blk = items[2]
    assert blk["id"] == "3.9" and blk["triggers"] == ["预测用户", "拐点研判"], blk
    assert "来源说明测试" in blk["text"] and "适用域" in blk["text"] and "机械判据" in blk["text"], "整节块条目须保留头尾说明"
    assert "triggers:" not in blk["text"] and "mode:" not in blk["text"]
    assert "### 3.7 时间管理" in core and "固定作息规则" in core, "未声明的 3.7 普通小节必须默认 core 保留"
    custom = "\n".join([
        "## L3 · 行为规则\n" + "\n".join("### 3.%d 自定义%d\n- **规%d**：正文（来源: CAND）" % (i, i, i) for i in range(6, 10)),
        "## L4 · 表达DNA\nx"])
    c_c, c_i, _g = extract_l3_parts(custom)
    assert c_i == [] and all("### 3.%d" % i in c_c for i in range(6, 10))
    bad = custom.replace("### 3.6 自定义6", "### 3.6 自定义6\nmode: itme")
    try:
        extract_l3_parts(bad)
        raise AssertionError("非法 mode 值未被拒绝")
    except ValueError:
        pass
    skel_tpl = open(rp("twin", "onboarding", "童灵·人格规格书-骨架模板.md"), encoding="utf-8").read()
    sk_c, sk_i, _skg = extract_l3_parts(skel_tpl)
    assert sk_i == [] and "3.5 条件性裁决" in sk_c and "【用户反复确认的" in sk_c
    print("✅ k2_slice_generator 通用两态自测 6/6 过（逐条items+整节共享块+未声明默认core保字+编号无关+非法mode拒写+骨架兼容）")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("spec", nargs="?", default=SPEC_DEFAULT)
    args = ap.parse_args()
    if args.self_test:
        return _self_test()

    # 人话报错（同族 hexaco_slice_generator.fail:263 的姿势·⛔不抛 traceback）：
    #   规格书不是预置文件——装机日它本就不存在，用户/AI 需先把 onboarding 骨架模板
    #   复制到位并改名（口径同 INSTALL.md「首次由 AI 复制骨架模板到 数字分身/ 根、改名」）。
    #   旧行为=裸 FileNotFoundError 栈，对非编程用户是死胡同；此处给出源路径、目标文件名、可复制的两条命令。
    if not os.path.exists(args.spec):
        tpl = rp("twin", "onboarding", "童灵·人格规格书-骨架模板.md")
        print("\n[X] 没找到规格书，生成器没法跑：\n   %s" % args.spec)
        print("   规格书不是预置文件，需要先从骨架模板复制过来并改名：")
        print("     源模板：%s" % tpl)
        print("     复制为：%s" % args.spec)
        print("   复制后照模板开头「给 AI 的总引导」逐层填你自己的资料，再重跑本脚本。")
        print("   嫌麻烦可以直接对你的 AI 说：帮我造数字分身——它会复制模板、改名、陪你逐层蒸。")
        return 2

    with open(args.spec, encoding="utf-8") as f:
        spec = f.read()
    src_hash = hashlib.sha256(spec.encode("utf-8")).hexdigest()[:12]

    # 组装切片
    slices = []
    core = extract_core(spec)
    slices.append(("core_slice", "恒驻最小核（注入声明+L1·每会话必注）", core, "always"))
    l6 = extract_layer(spec, "L6")
    slices.append(("L6_反向约束", "反向约束层（SHADOW+自我状态·对抗性重注）", l6, "always"))
    try:
        l3_core, l3_items, l3_groups = extract_l3_parts(spec)
    except ValueError as _e_l3mode:
        print("❌ L3 模式配置错误，已拒绝生成（未改写任何切片文件）：%s" % _e_l3mode)
        return 3
    for num in ["L2", "L3", "L4", "L5"]:
        if num == "L3":
            txt = l3_core
        else:
            txt = extract_layer(spec, num)
        title_m = re.search(rf"^## {num} · (.+)$", txt, re.M)
        title = title_m.group(1) if title_m else num
        trig = DOMAIN_TRIGGERS.get(num, [])
        slices.append((f"{num}_{title.split('（')[0].strip()}", title.split("（")[0].strip(), txt, "|".join(trig)))

    # 输出
    os.makedirs(args.out, exist_ok=True)
    manifest = {
        "src": args.spec, "src_hash": src_hash,
        "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "slices": [], "l3_items": l3_items, "l3_item_groups": l3_groups,
    }
    total = 0
    for name, desc, content, strat in slices:
        bytes_n = len(content.encode("utf-8"))
        total += bytes_n
        manifest["slices"].append({"name": name, "desc": desc, "bytes": bytes_n, "strategy": strat})
        if not args.dry_run:
            path = os.path.join(args.out, f"{name}.md")
            _atomic_write(path, content)
            print(f"  ✅ 写入 {path} ({bytes_n}B)")
        else:
            print(f"  [dry] {name} ({bytes_n}B) strat={strat}")

    if not args.dry_run:
        # 待填显形（advisory·⛔不阻断）——骨架的既定设计就是「渐进式，不追求一次填满」。
        #   实测触发原因：模板一个字不填也能产出 6 片切片（core 2KB·仅 2 处占位残留），
        #   用户拿到的其实是「通用底壳」，而系统零信号告诉他「分身还不像他」——这比报错更伤体验
        #   （他会以为已经蒸好了）。这里把剩余占位数与所在层显形，让「再蒸一轮」有可查的靶子
        #   （愿景④越用越了解使用者·前提是先能看见"还没懂到哪"）。
        _ph = []
        for name, _desc, content, _strat in slices:   # 四元组（解包姿势对齐 :115 写入循环）
            c = content.count("【")
            if c:
                _ph.append("%s(%d)" % (name, c))
        if _ph:
            _n = sum(int(x.split("(")[1][:-1]) for x in _ph)
            print("  ⚠️ 待填占位仍存 %d 处 → %s" % (_n, "、".join(_ph)))
            print("     切片可用（内置底线已生效），但「分身像不像你」取决于上面这些格子。")
            print("     想更贴自己：把日记/文案/周报喂给 AI，说「蒸馏规格书」增量补，再重跑本脚本。")
        man_path = os.path.join(args.out, "manifest.json")
        import json
        _atomic_write(man_path, json.dumps(manifest, ensure_ascii=False, indent=2))
        print(f"  ✅ 写入 manifest.json (src_hash={src_hash})")
    print(f"  切片总数 {len(slices)} · 全量字节 {total} · src_hash={src_hash}")


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)   # 返回值须落到退出码（缺规格书=2）
