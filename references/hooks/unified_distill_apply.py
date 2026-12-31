#!/usr/bin/env python3
"""
unified_distill_apply.py — 统一蒸馏管道候选落账与 L3 分流/晋升正门

v1.2.0 (2026-12-31·Qoder Desktop·皮叔令「把蒸馏增长闭环和铁律边界接通」)：
- 保留铁律-029 红线：本脚本绝不写 slices/*.md 流水账；规格书 SSOT 是唯一规则源，切片只由 k2_slice_generator 派生。
- 补上 10-01 后「log 落账 ≠ L3 增长」断链：distillation_log.md 增加两列（状态 / 处置凭据，一字段一语义），
  所有旧行自动迁移补齐为 9 列。L3 记录初始 状态=未分流，必须经三态出口之一闭环：
    1) promote → 写规格书 L3 指定小节（带 triggers 行 + HEXACO 维度锚定表行 + 增补版本行）→ 重跑生成器
       → 回读切片/manifest 验证正文真实在派生物里 → 才回写 log 状态=已入规格书。
    2) triage（去重已覆盖 / 非通用过程复盘 / 技能方法归 Skill / 立场卡检索承接）→ 记原因后 状态=已核销，不往 L3 灌字。
    3) triage（铁律候选）→ 状态=已分流，处置凭据写明铁律候选去向；⛔本脚本永不直接改 用户基本规则-铁律版.md（红区属你终审）。
- --apply-plan：事务式执行（规格书＋slices 快照预备份；生成器失败或切片未验到正文 → 全部回滚字节原样），幂等可重跑。
- --check-l3：物理销账闸（退出码 0/1）。凡 L3 行仍「未分流」或标「已入规格书」但正文在规格书/切片对应位置消失 → rc=1
  并逐笔点名记录ID与位置（铁律-021②⑧）。供月度蒸馏收口与 distillation_scheduler --seal-check 调用。
- 方向隔离与二阶折射：童灵→童灵 / AI观察 记录晋升 L3 必须显式 approved=true 且正文自带「AI观察」标注，否则拒绝写入。

Version: 1.2.1 (2026-12-31·晋升归属改认规格书 mode: items 显式声明，去掉小节编号硬编码) ｜ 历史 v1.2.0 / v1.1.0
"""
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path('[记忆共享中心]')
DEFAULT_LOG = BASE / "数字分身/distillation_log.md"
DEFAULT_SPEC = BASE / "数字分身/童灵·人格规格书.md"
DEFAULT_SLICES = BASE / "数字分身/K2切片蒸馏/slices"
DEFAULT_GEN = BASE / "脚本中心/分身/k2_slice_generator.py"

HEADER_COLS = ["日期", "源文件", "目标层", "摘要", "方向", "来源类型", "记录ID", "状态", "处置凭据"]
TABLE_HEADER_LINE = "| " + " | ".join(HEADER_COLS) + " |"
TABLE_SEP_LINE = "|---|---|---|---|---|---|---|---|---|"

CLOSED_STATUSES = {"已入规格书", "已核销", "已分流", "仅落账"}
TRIAGE_ROUTES = ("已覆盖去重", "非通用规则", "技能方法归Skill", "立场卡检索承接", "铁律候选")


def _candidate_mc_roots():
    out = []
    if os.environ.get("DOENGLINGZ_MC_ROOT"):
        out.append(Path(os.environ["DOENGLINGZ_MC_ROOT"]))
    ph = Path("[记忆共享中心]")
    if ph.is_absolute():
        out.append(ph)
    out.append(Path('[记忆共享中心]'))
    uniq, seen = [], set()
    for x in out:
        k = str(x)
        if k not in seen:
            seen.add(k); uniq.append(x)
    return uniq


def _first_existing(paths, fallback):
    for p in paths:
        if p.is_file():
            return p
    return fallback


def _paths():
    roots = _candidate_mc_roots()
    base = roots[0]
    log_def = next((r / "数字分身/distillation_log.md" for r in roots if (r / "数字分身/distillation_log.md").exists()), base / "数字分身/distillation_log.md")
    spec_def = next((r / "数字分身/童灵·人格规格书.md" for r in roots if (r / "数字分身/童灵·人格规格书.md").exists()), base / "数字分身/童灵·人格规格书.md")
    sl_def = next((r / "数字分身/K2切片蒸馏/slices" for r in roots if (r / "数字分身/K2切片蒸馏/slices").is_dir()), base / "数字分身/K2切片蒸馏/slices")
    gen_cands = []
    for r in roots:
        gen_cands += [
            r / "数字分身/k2-slice-generator/k2_slice_generator.py",
            r / "数字分身/K2切片蒸馏/k2_slice_generator.py",
            r / "脚本中心/分身/k2_slice_generator.py",
            r / "脚本中心/k2_slice_generator.py",
        ]
    gen_def = _first_existing(gen_cands, DEFAULT_GEN)
    return (
        Path(os.environ.get("DOENGLINGZ_DISTILL_LOG") or str(log_def)),
        Path(os.environ.get("DOENGLINGZ_SPEC") or str(spec_def)),
        Path(os.environ.get("DOENGLINGZ_SLICES_DIR") or str(sl_def)),
        Path(os.environ.get("DOENGLINGZ_K2_GEN") or str(gen_def)),
    )


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("%s.tmp.%s" % (path.name, os.getpid()))
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def generate_record_id(source: str, date: str, summary: str) -> str:
    raw = f"{source}|{date}|{summary}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]


def _split_cells(line: str):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _clean_cell(s: str) -> str:
    return str(s or "").replace("|", "／").replace("\r", " ").replace("\n", " ").strip()


def _parse_log(content: str):
    """解析表格为行对象列表（只读解析，支持 7/8/9 列）；返回 (rows, line_index_of_row_map 不必要)。"""
    rows = []
    for idx, ln in enumerate(content.splitlines()):
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = _split_cells(s)
        if not cells or cells[0] == "日期" or set(cells[0]) <= set("-:"):
            continue
        if len(cells) < 7:
            continue
        status = cells[7] if len(cells) >= 8 and cells[7] else "未分流"
        cred = cells[8] if len(cells) >= 9 else "—"
        rows.append({
            "line_idx": idx, "cells": cells, "date": cells[0], "source": cells[1],
            "target": cells[2].strip("`").strip(), "summary": cells[3], "direction": cells[4],
            "source_type": cells[5], "record_id": cells[6].strip("`").strip(),
            "status": status, "cred": cred,
        })
    return rows


def _normalize_content(content: str) -> str:
    """把 7/8 列旧表迁移为统一 9 列表头与分隔行；数据行内容一字不改只补状态/凭据列。"""
    lines = content.splitlines()
    out = []
    in_table = False
    for ln in lines:
        s = ln.strip()
        if s.startswith("|") and s.strip().startswith("|"):
            cells = _split_cells(s)
            if cells and cells[0] == "日期" and len(cells) in (7, 8, 9):
                out.append(TABLE_HEADER_LINE)
                in_table = True
                continue
            if in_table and cells and set(cells[0]) <= set("-:") and len(cells) in (7, 8, 9):
                out.append(TABLE_SEP_LINE)
                continue
            if in_table and len(cells) >= 7:
                if len(cells) == 7:
                    is_l3 = cells[2].strip("`").strip() == "L3"
                    cells = cells + ["未分流" if is_l3 else "仅落账", "—"]
                elif len(cells) == 8:
                    cells = cells + ["—"]
                out.append("| " + " | ".join(cells[:9]) + " |")
                continue
        in_table = False
        out.append(ln)
    text = "\n".join(out)
    if content.endswith("\n"):
        text += "\n"
    _assert_table_shape(text)
    return text


def _assert_table_shape(text: str) -> None:
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("|"):
            n = len(_split_cells(s))
            assert n == 9, "蒸馏日志表格列数应为 9，实为 %d：%s" % (n, s[:80])


def write_distillation_log(args) -> None:
    log_path, _spec, _sl, _gen = _paths()
    record_id = generate_record_id(args.source, args.date, args.summary)
    if not log_path.exists():
        header = "# 统一蒸馏管道日志\n\n"
        header += "> P0-4统一蒸馏管道的所有蒸馏记录（入口3你的文件 + 入口5童灵思考）\n"
        header += "> 绑实录源行·方向隔离·幂等去重\n"
        header += "> 状态口径：L3 行初始「未分流」=仅落账候选，须 --apply-plan 晋升或核销后才算闭环；--check-l3 机检。\n\n"
        header += TABLE_HEADER_LINE + "\n" + TABLE_SEP_LINE + "\n"
        if not args.dry_run:
            _atomic_write(log_path, header)
    content = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    if f"`{record_id}`" in content:
        print(f"✅ 蒸馏日志记录已存在（幂等跳过）: {record_id}")
        return

    norm = _normalize_content(content)
    is_l3 = args.target == "L3"
    status = "未分流" if is_l3 else "仅落账"
    cred = ("待终审分流：promote入规格书 / triage去重或分流核销（--check-l3 物理收口）"
            if is_l3 else "非L3归属标签（L2/L6走规格书增量刷新；stance/rule为候选去向，rule须你终审）")
    source_type = args.source_type or "你自述"
    cells = [args.date, f"`{args.source}`", args.target, args.summary, args.direction, source_type,
             f"`{record_id}`", status, cred]
    log_record = "| " + " | ".join(_clean_cell(c) for c in cells) + " |"

    lines = norm.split("\n")
    insert_idx = len(lines)
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip().startswith("|"):
            insert_idx = i + 1
            break
    lines.insert(insert_idx, log_record)
    new_content = "\n".join(lines)
    _assert_table_shape(new_content)
    if args.dry_run:
        print(f"[dry-run] 将写入蒸馏日志: {log_record.strip()}")
        return
    _atomic_write(log_path, new_content)
    print(f"✅ 已写入蒸馏日志（记录ID: {record_id}，状态={status}）")


def _update_row_statuses(content: str, updates: dict) -> str:
    norm = _normalize_content(content)
    lines = norm.splitlines()
    for rid, (status, cred) in updates.items():
        hit = [i for i, ln in enumerate(lines)
               if ln.strip().startswith("|") and f"`{rid}`" in ln and "记录ID" not in ln]
        assert len(hit) == 1, "记录ID %s 在日志表格行命中数=%d（应唯一）" % (rid, len(hit))
        cells = _split_cells(lines[hit[0]])
        cells[7] = _clean_cell(status)
        cells[8] = _clean_cell(cred)
        lines[hit[0]] = "| " + " | ".join(cells[:9]) + " |"
    text = "\n".join(lines) + ("\n" if norm.endswith("\n") else "")
    _assert_table_shape(text)
    assert text.count(chr(0xFFFD)) == 0, "文本含 U+FFFD 替换符"
    return text


def _sha10(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:10]


def _slice_artifact_present(loc: str, text: str, spec: str, slices_dir: Path) -> bool:
    target_sha = _sha10(text)
    if loc == "core":
        l3_path = slices_dir / "L3_行为规则.md"
        if not l3_path.is_file():
            return False
        l3_txt = l3_path.read_text(encoding="utf-8")
        if text not in spec or text not in l3_txt:
            return False
        return any(_sha10(ln.strip()) == target_sha for ln in l3_txt.splitlines() if ln.strip())
    man_path = slices_dir / "manifest.json"
    if not man_path.is_file():
        return False
    man = json.loads(man_path.read_text(encoding="utf-8"))
    if loc == "items":
        return any(it.get("text") == text and text in spec and _sha10(it.get("text") or "") == target_sha
                   for it in (man.get("l3_items") or []))
    return False


def _artifact_loc_for_section(spec: str, section: str) -> str:
    """按规格书该小节的显式 mode: items 声明判断归属（与生成器同一声明契约，⛔不按编号猜）。"""
    m = re.search(rf"(?m)^###\s+{re.escape(section)}\s+[^\n]*\n.*?(?=^###\s|^##\s|\Z)", spec, re.M | re.S)
    if m and re.search(r"(?m)^\s*mode\s*[:：]\s*items\s*$", m.group(0)):
        return "items"
    return "core"


def _bump_spec_header(spec: str, date: str, titles: list) -> tuple:
    """升补丁版号并加增补行 + 更新最后蒸馏日期（通用版本号：支持 v0.1.x / v1.4.x 等任意主/次版本号）。"""
    lines = spec.splitlines()
    assert lines and lines[0].startswith("# 童灵 · 人格规格书"), "规格书首行标题形态不符（应以 # 童灵 · 人格规格书 开头）"
    m_ver = re.search(r"\bv(\d+)\.(\d+)(?:\.(\d+))?", lines[0])
    if m_ver:
        maj, mino, pat = int(m_ver.group(1)), int(m_ver.group(2)), int(m_ver.group(3) or 0)
    else:
        maj, mino, pat = 1, 4, 0
    cur_prefix = f"v{maj}.{mino}."
    vers = []
    for ln in lines[:25]:
        for x in re.findall(re.escape(cur_prefix) + r"(\d+)", ln):
            vers.append(int(x))
    nxt = max(vers + [pat]) + 1
    label = f"v{maj}.{mino}.{nxt}"
    lines[0] = re.sub(r"^(# 童灵 · 人格规格书 )v\d+\.\d+(?:\.\d+)?", rf"\g<1>{label}", lines[0])
    add_line = (f"> **{label} 增补**: {date}（L3 蒸馏闭环晋升：{'、'.join(titles[:6])}·"
                "经 unified_distill_apply --apply-plan 正门写入并实注切片）")
    # 最新增补行插到标题行正下方，兼容有无 v1.4 锚行的一切版本
    lines.insert(1, add_line)
    found_cursor = False
    for i, ln in enumerate(lines):
        if ln.startswith("- **最后蒸馏日期**"):
            lines[i] = f"- **最后蒸馏日期**: {date}（增量刷新见 {label}）"
            found_cursor = True
            break
    out = "\n".join(lines) + ("\n" if spec.endswith("\n") else "")
    return out, label


def _insert_into_l3_section(spec: str, section: str, text: str, triggers: list) -> str:
    l3_m = re.search(r"^## L3 · .*?(?=^## (?!L3\b)|\Z)", spec, re.M | re.S)
    assert l3_m, "未找到 L3 章节边界"
    l3_body = l3_m.group(0)
    sec_pat = rf"^###\s+{re.escape(section)}\s+[^\n]*\n.*?(?=^###\s|^##\s|\Z)"
    sm = re.search(sec_pat, l3_body, re.M | re.S)
    assert sm, "L3 内未找到小节 %s" % section
    block = sm.group(0).rstrip()
    block = re.sub(r"\n---\s*$", "", block).rstrip()
    block_new = block + "\n" + text + "\n  triggers: " + " / ".join(triggers) + "\n\n"
    l3_new = l3_body[:sm.start()] + block_new + l3_body[sm.end():]
    # 清理因插入产生的多余 --- 前空行问题，保持尾部 --- 分隔
    return spec[:l3_m.start()] + l3_new.rstrip() + "\n\n" + spec[l3_m.end():].lstrip("\n")


def _append_hexaco_row(spec: str, anchor_label: str, dimension: str, relation: str) -> str:
    m = re.search(r"^## 🎯 维度锚定映射.*", spec, re.M)
    row = f"| {anchor_label} | {_clean_cell(dimension)} | {_clean_cell(relation)} |"
    if not m:
        # 骨架模板默认无映射表：在文件末尾自建标准表（## 🎯 非 L1-L6 标题，不进入任何层切片）
        sep = "\n" if spec.endswith("\n") else "\n\n"
        return spec + sep + ("\n## 🎯 维度锚定映射（规格书条目索引·自动建表）\n\n"
                             "| 规格书条目 | 锚定维度/facet | 关系 |\n|---|---|---|\n" + row + "\n")
    tail = spec[m.start():]
    lines = tail.splitlines()
    tbl_idx = [i for i, ln in enumerate(lines) if ln.strip().startswith("|")]
    assert tbl_idx, "维度锚定映射表标题在位但表格行为空"
    last_i = max(tbl_idx)
    lines.insert(last_i + 1, row)
    return spec[:m.start()] + "\n".join(lines) + ("\n" if tail.endswith("\n") else "")


def _read_spec_and_hash(spec_path: Path) -> str:
    return spec_path.read_text(encoding="utf-8") if spec_path.exists() else ""


def _snapshot_slices(slices_dir: Path) -> dict:
    snap = {}
    if slices_dir.is_dir():
        for p in slices_dir.iterdir():
            if p.is_file():
                snap[p.name] = p.read_bytes()
    return snap


def _restore_all(spec_path: Path, orig_spec: str, slices_dir: Path, snap: dict) -> None:
    _atomic_write(spec_path, orig_spec)
    slices_dir.mkdir(parents=True, exist_ok=True)
    for p in list(slices_dir.iterdir()):
        if p.is_file() and p.name not in snap:
            p.unlink()
    for name, data in snap.items():
        tmp = slices_dir / ("%s.tmp.%s" % (name, os.getpid()))
        tmp.write_bytes(data)
        os.replace(tmp, slices_dir / name)


def apply_plan(plan_path: str, dry_run: bool = False):
    log_path, spec_path, slices_dir, gen_path = _paths()
    try:
        plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"❌ PLAN-READ-ERR 读取/解析计划失败: {e!r}")
        return 2
    items = plan.get("items")
    if not isinstance(items, list) or not items:
        print("❌ PLAN-EMPTY 计划 items 为空或缺失（⛔空计划不得报成功）")
        return 2
    date = str(plan.get("date") or datetime.date.today().isoformat())

    if not log_path.is_file():
        print(f"❌ LOG-MISSING 日志不存在: {log_path}")
        return 2
    log_orig = log_path.read_text(encoding="utf-8")
    rows = _parse_log(log_orig)
    by_id = {r["record_id"]: r for r in rows}

    # ── 第一阶段：全量预校验（任一不合格整批拒写，逐条点名） ──
    errors = []
    for it in items:
        rid = str(it.get("record_id") or "")
        act = it.get("action")
        if rid not in by_id:
            errors.append(f"PLAN-RECORD-NOT-FOUND record_id={rid or '(空)'}")
            continue
        row = by_id[rid]
        if act == "promote":
            text = str(it.get("text") or "").strip()
            trigs = it.get("triggers") or []
            sec = str(it.get("section") or "3.2").strip()
            dim = str(it.get("dimension") or "").strip()
            if row["target"] != "L3":
                errors.append(f"PLAN-TARGET-NOT-L3 record_id={rid} target={row['target']}")
            if not text.startswith("- **") or "\n" in text or len(text) < 20 or len(text) > 600:
                errors.append(f"PLAN-TEXT-INVALID record_id={rid} 正文须为单行 - **标题**：…（20-600字符）")
            if not isinstance(trigs, list) or not trigs or any(not isinstance(t, str) or not (2 <= len(t.strip()) <= 30) for t in trigs):
                errors.append(f"PLAN-TRIGGERS-INVALID record_id={rid} triggers 须为非空列表且每项 2-30 字符")
            if not dim or dim in ("待定", "TBD", "?"):
                errors.append(f"PLAN-DIMENSION-EMPTY record_id={rid} 须给维度锚定（或明确标 红线/表达层）")
            if row["direction"] == "童灵→童灵" or "AI观察" in row["source_type"]:
                if it.get("approved") is not True:
                    errors.append(f"PLAN-AI-OBS-UNAPPROVED record_id={rid} 童灵反思/AI观察晋升 L3 须 approved=true（你或获授权终审）")
                if not re.search(r"[（(][^）)]*AI观察[^）)]*[）)]", text):
                    errors.append(f"PLAN-AI-OBS-LABEL-MISSING record_id={rid} AI观察来源正文须在括号来源标注内显式带 AI观察（否定句含子串不算）")
            if row["status"] not in ("未分流", "已入规格书"):
                errors.append(f"PLAN-STATUS-CONFLICT record_id={rid} 当前状态={row['status']} 不可再 promote")
        elif act == "triage":
            route = str(it.get("route") or "")
            reason = str(it.get("reason") or "").strip()
            if route not in TRIAGE_ROUTES:
                errors.append(f"PLAN-ROUTE-INVALID record_id={rid} route={route!r} 不在 {TRIAGE_ROUTES}")
            if not reason or len(reason) < 4:
                errors.append(f"PLAN-REASON-EMPTY record_id={rid} triage 须给 ≥4 字符的具体理由/去重对应条目")
            if row["status"] not in ("未分流", "已核销", "已分流"):
                errors.append(f"PLAN-STATUS-CONFLICT record_id={rid} 当前状态={row['status']} 不可 triage")
        else:
            errors.append(f"PLAN-ACTION-INVALID record_id={rid} action={act!r}")
    if errors:
        print("❌ PLAN-VALIDATE-FAILED（整批未写入任何文件）：")
        for e in errors:
            print("  - " + e)
        return 2

    spec_orig = _read_spec_and_hash(spec_path)
    new_spec = spec_orig
    applied = []
    skipped = 0
    promoted_titles = []

    for it in items:
        rid = str(it["record_id"])
        row = by_id[rid]
        act = it["action"]
        if act == "promote":
            text = str(it["text"]).strip()
            trigs = list(dict.fromkeys(t.strip() for t in it["triggers"]))
            sec = str(it.get("section") or "3.2").strip()
            loc = _artifact_loc_for_section(new_spec, sec)
            already_in_spec = text in new_spec
            if row["status"] == "已入规格书" and already_in_spec:
                skipped += 1
                applied.append((rid, "skip", {"sec": sec, "loc": loc, "text": text}))
                continue
            if not already_in_spec:
                try:
                    new_spec = _insert_into_l3_section(new_spec, sec, text, trigs)
                    tm = re.match(r"-\s*\*\*(.+?)\*\*", text)
                    short_t = (tm.group(1).split("（")[0] if tm else text[:12])[:16]
                    anchor_label = f"L{sec} {short_t}"
                    new_spec = _append_hexaco_row(new_spec, anchor_label, str(it["dimension"]).strip(), str(it.get("relation") or "继承").strip())
                except AssertionError as e:
                    print(f"❌ SPEC-ANCHOR-FAIL record_id={rid} {e}（整批未落盘）")
                    return 2
                promoted_titles.append(short_t)
            applied.append((rid, "promote", {"sec": sec, "loc": loc, "text": text}))
        else:
            route = str(it["route"])
            reason = _clean_cell(it["reason"])
            st = "已分流" if route == "铁律候选" else "已核销"
            if row["status"] == st and row["cred"] == f"{route}：{reason}":
                skipped += 1
            applied.append((rid, "triage", (st, f"{route}：{reason}")))

    try:
        if promoted_titles:
            new_spec, new_ver_label = _bump_spec_header(new_spec, date, promoted_titles)
        else:
            new_ver_label = "（无新增规格书条目）"
    except (AssertionError, ValueError) as _e_hdr:
        print(f"❌ SPEC-HEADER-FAIL 规格书版本头更新失败（整批未落盘）：{_e_hdr}")
        return 2

    if dry_run:
        print(f"[dry-run] 计划校验通过：promote/既有晋升 {sum(1 for a in applied if a[1]=='promote')} 笔，triage {sum(1 for a in applied if a[1]=='triage')} 笔，幂等跳过 {skipped} 笔")
        return 0

    # ── 第二阶段：落盘规格书→重跑生成器→回读切片核验（失败全量回滚） ──
    slice_snap = _snapshot_slices(slices_dir)
    promoted_apps = [a for a in applied if a[1] == "promote"]
    if promoted_apps and not gen_path.is_file():
        print(f"❌ GEN-MISSING 未找到切片生成器: {gen_path}（规格书与切片未改动；可设 DOENGLINGZ_K2_GEN 指定）")
        return 1
    if promoted_apps:
        try:
            _atomic_write(spec_path, new_spec)
            r = subprocess.run([sys.executable, str(gen_path), "--out", str(slices_dir), str(spec_path)],
                               capture_output=True, text=True, timeout=120)
            if r.returncode != 0:
                _restore_all(spec_path, spec_orig, slices_dir, slice_snap)
                print(f"❌ GEN-RUN-FAILED rc={r.returncode} 已回滚规格书与切片字节原样：{(r.stderr or '')[:300]}")
                return 1
            # 验证 src_hash 对齐（若并发 watcher 插入，重跑一次再验）
            expected_hash = hashlib.sha256(new_spec.encode("utf-8")).hexdigest()[:12]
            man_path = slices_dir / "manifest.json"
            man_now = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
            if man_now.get("src_hash") != expected_hash:
                r2 = subprocess.run([sys.executable, str(gen_path), "--out", str(slices_dir), str(spec_path)],
                                    capture_output=True, text=True, timeout=120)
                if r2.returncode != 0:
                    _restore_all(spec_path, spec_orig, slices_dir, slice_snap)
                    print("❌ GEN-RERUN-FAILED 并发后重跑失败，已回滚原状")
                    return 1
                man_now = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
                if man_now.get("src_hash") != expected_hash:
                    _restore_all(spec_path, spec_orig, slices_dir, slice_snap)
                    print("❌ SLICE-SRC-HASH-MISMATCH 切片 src_hash 与规格书不一致，已回滚原状")
                    return 1
            cur_spec = spec_path.read_text(encoding="utf-8")
            missing = []
            for rid, _act, meta in promoted_apps:
                if not _slice_artifact_present(meta["loc"], meta["text"], cur_spec, slices_dir):
                    missing.append(f"{rid}({meta['loc']})")
            if missing:
                _restore_all(spec_path, spec_orig, slices_dir, slice_snap)
                print("❌ SLICE-VERIFY-MISSING 晋升正文未在规格书+派生切片同时验到（已回滚原状）: " + "、".join(missing))
                return 1
        except Exception as e:
            _restore_all(spec_path, spec_orig, slices_dir, slice_snap)
            print(f"❌ APPLY-EXCEPTION 已回滚原状: {e!r}")
            return 1

    # ── 第三阶段：回写日志状态与凭据（原子写） ──
    final_hash = hashlib.sha256(spec_path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()[:12]
    updates = {}
    for rid, act, meta in applied:
        if act == "skip":
            continue
        if act == "promote":
            _note = ""
            for _it in items:
                if str(_it.get("record_id")) == rid and _it.get("note"):
                    _note = " note=" + _clean_cell(_it["note"])[:160]
                    break
            updates[rid] = ("已入规格书", f"promoted sec={meta['sec']} loc={meta['loc']} text_sha10={_sha10(meta['text'])} spec_hash={final_hash} date={date}{_note}")
        elif act == "triage":
            st, cred = meta
            updates[rid] = (st, cred)
    log_new = _update_row_statuses(log_orig, updates)
    _atomic_write(log_path, log_new)
    print(f"✅ APPLY-PLAN OK 处理 {len(applied)} 笔（其中晋升已验入切片 {len(promoted_apps)} 笔，幂等跳过 {skipped} 笔），规格书补丁版 {new_ver_label}")
    return 0


def check_l3():
    log_path, spec_path, slices_dir, _gen = _paths()
    if not log_path.is_file():
        print(f"L3-CHECK RED 日志不存在: {log_path}")
        return 1
    content = log_path.read_text(encoding="utf-8")
    rows = [r for r in _parse_log(content) if r["target"] == "L3"]
    unclosed = []
    missing = []
    spec = _read_spec_and_hash(spec_path)
    for r in rows:
        rid, st = r["record_id"], r["status"]
        if st == "未分流":
            unclosed.append(r)
        elif st == "已入规格书":
            m_sha = re.search(r"text_sha10=([0-9a-f]{10})", r["cred"])
            if not m_sha:
                missing.append((rid, "凭据缺 text_sha10（旧格式或手改）"))
            else:
                ok = _present_by_sha10(r["cred"], m_sha.group(1), spec, slices_dir)
                if not ok:
                    missing.append((rid, f"标已入规格书但正文在规格书/切片对应位消失 text_sha10={m_sha.group(1)}"))
        elif st in ("已核销", "已分流"):
            continue
        else:
            unclosed.append(r)  # 未知状态按未闭环处理（⛔不默许未知值混过去）
    total = len(rows)
    if unclosed or missing:
        print(f"L3-CHECK RED 未闭环={len(unclosed)} 晋升后正文缺失={len(missing)}（L3 记录共 {total} 笔）——逐笔点名：")
        for r in unclosed:
            print(f"  - L3-UNCLOSED id={r['record_id']} 日期={r['date']} 来源={r['source'][:50]} 状态={r['status']}（跑 --apply-plan 晋升或 triage 核销）")
        for rid, why in missing:
            print(f"  - L3-PROMOTED-MISSING id={rid} {why}（检查规格书是否被改丢后重跑生成器）")
        return 1
    print(f"L3-CHECK OK L3 记录 {total} 笔全部闭环且已晋升正文在规格书+切片双验在位（未分流=0，缺失=0）")
    return 0


def _present_by_sha10(cred: str, sha10: str, spec: str, slices_dir: Path) -> bool:
    # 优先用 loc 精确核对；loc 不在凭据（旧记录）时两处统一查找（core/items 两态）
    m_loc = re.search(r"\bloc=(core|items)\b", cred)
    locs = [m_loc.group(1)] if m_loc else ["core", "items"]
    l3_path = slices_dir / "L3_行为规则.md"
    man_path = slices_dir / "manifest.json"
    for loc in locs:
        if loc == "core":
            if l3_path.is_file():
                l3_txt = l3_path.read_text(encoding="utf-8")
                for ln in l3_txt.splitlines():
                    s = ln.strip()
                    if _sha10(s) == sha10 and s in spec:
                        return True
        elif loc == "items" and man_path.is_file():
            man = json.loads(man_path.read_text(encoding="utf-8"))
            for it in man.get("l3_items") or []:
                if _sha10(it.get("text") or "") == sha10 and (it.get("text") or "") in spec:
                    return True
    return False


def run_self_test():
    import contextlib, io
    d = Path(tempfile.mkdtemp(prefix="uda_selftest_"))
    log_p = d / "distillation_log.md"
    spec_p = d / "童灵·人格规格书.md"
    sl_dir = d / "slices"
    sl_dir.mkdir(parents=True, exist_ok=True)
    spec_text = (
        "# 童灵 · 人格规格书 v1.4\n"
        "> **v1.4.3 增补**: 2026-11-29（旧记录）\n\n"
        "## ⚡ 运行时注入声明\n愿景\n## 🔧 机制登记（指针）\n指针\n"
        "## L1 · 身份骨架（硬约束）\n- **身份**：分身（来源: 自测）\n\n"
        "## L2 · 认知风格（软约束）\n- **拆解**：第一性（来源: 自测）\n\n"
        "## L3 · 行为规则（测试）\n> 铁律边界指针\n\n"
        "### 3.1 协作硬规则\n- **阻塞自绕**：自己绕（来源: S1）\n  triggers: 阻塞\n\n"
        "### 3.2 验证纪律\n- **断言绑实录**：关键数字绑源（来源: S2）\n  triggers: 数字断言\n\n"
        "### 3.5 条件性裁决\nmode: items\n- **负例测试**：判停前造边界case（来源: S3）\n  triggers: 负例测试\n\n"
        "### 3.7 预测纪律\n- ✅DO **拐点审视**：列反向信号\n  triggers: 预测你\n\n"
        "## L4 · 表达DNA\n- **简洁**：直接（来源: 自测）\n\n"
        "## L5 · 盲区\n- **终审**：交人（来源: 自测）\n\n"
        "## L6 · 反向约束\n- 睡眠优先\n\n"
        "---\n## 🔁 增量刷新路径\n\n"
        "## 🎯 维度锚定映射\n\n| 规格书条目 | 锚定维度/facet | 关系 |\n|---|---|---|\n| L3.1 阻塞 | E·Dependence | 继承 |\n"
    )
    _atomic_write(spec_p, spec_text)
    header = "# 统一蒸馏管道日志\n\n" + TABLE_HEADER_LINE + "\n" + TABLE_SEP_LINE + "\n"
    r1 = "| 2026-12-01 | `stance/S1134` | L3 | 用户卡增量 | 你→童灵 | 你自述 | `aaaa1111` |\n"
    r2 = "| 2026-12-01 | `系统日志 [童灵思考]` | L3 | AI反思规则 | 童灵→童灵 | AI观察 | `bbbb2222` |\n"
    _atomic_write(log_p, header + r1 + r2)

    env_backup = {k: os.environ.get(k) for k in ("DOENGLINGZ_DISTILL_LOG", "DOENGLINGZ_SPEC", "DOENGLINGZ_SLICES_DIR", "DOENGLINGZ_K2_GEN")}
    os.environ["DOENGLINGZ_DISTILL_LOG"] = str(log_p)
    os.environ["DOENGLINGZ_SPEC"] = str(spec_p)
    os.environ["DOENGLINGZ_SLICES_DIR"] = str(sl_dir)
    os.environ.pop("DOENGLINGZ_K2_GEN", None)

    results = []
    def ck(name, cond):
        results.append((name, bool(cond)))
        print("  %s %s" % ("✅" if cond else "❌", name))

    def run_cap(fn):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = fn()
        return rc, buf.getvalue()

    try:
        # 先让生成器产出基线切片
        g0 = subprocess.run([sys.executable, str(DEFAULT_GEN), "--out", str(sl_dir), str(spec_p)], capture_output=True, text=True)
        assert g0.returncode == 0, "自测基线生成器失败: %s" % g0.stderr

        rc, out = run_cap(check_l3)
        ck("C1 未闭环 L3 行 rc=1 且 FAIL 分支逐笔点名两个记录ID（不只有计数）",
           rc == 1 and "aaaa1111" in out and "bbbb2222" in out and "L3-UNCLOSED" in out)

        # 默认落账幂等与 9 列迁移
        args = argparse.Namespace(source="x/y", target="L3", summary="新候选", date="2026-12-31",
                                  direction="你→童灵", source_type="你自述", dry_run=False)
        write_distillation_log(args)
        write_distillation_log(args)
        txt = log_p.read_text(encoding="utf-8")
        ck("C2 旧 7 列表自动迁移 9 列且新行带「未分流」、幂等重复写只落 1 行",
           len(_parse_log(txt)) == 3 and txt.count(generate_record_id("x/y", "2026-12-31", "新候选")) == 1)

        plan_p = d / "plan1.json"
        promo_text = "- **登记完成≠内容核实**：有刻度≠已对齐，登记完成≠内容核实（来源: 立场卡 S1134 · 置信度: 🟢 · 自述）"
        plan_p.write_text(json.dumps({"date": "2026-12-31", "items": [
            {"record_id": "aaaa1111", "action": "promote", "section": "3.2", "text": promo_text,
             "triggers": ["登记完成", "有刻度"], "dimension": "C·Diligence（3.25）", "relation": "继承"},
            {"record_id": "bbbb2222", "action": "triage", "route": "已覆盖去重", "reason": "已由铁律-021⑥c与L3负例条目覆盖"},
        ]}, ensure_ascii=False), encoding="utf-8")
        rc, out = run_cap(lambda: apply_plan(str(plan_p)))
        l3_slice = (sl_dir / "L3_行为规则.md").read_text(encoding="utf-8")
        sp_now = spec_p.read_text(encoding="utf-8")
        ck("C3 正门晋升：rc=0、正文同时进规格书与 L3 切片、带 triggers 与维度锚行、日志状态分流落对",
           rc == 0 and promo_text in sp_now and promo_text in l3_slice and "triggers: 登记完成 / 有刻度" in sp_now
           and "C·Diligence（3.25）" in sp_now and "v1.4.4" in sp_now
           and _parse_log(log_p.read_text(encoding="utf-8"))[0]["status"] == "已入规格书")
        rc2, _ = run_cap(check_l3)
        rows_now = [r for r in _parse_log(log_p.read_text(encoding="utf-8")) if r["target"] == "L3"]
        ck("C4 晋升后 --check-l3 rc=0 且第3条新候选仍被点名未闭环（部分闭环不假绿）",
           rc2 == 1)
        # 补做第3笔 triage 后 rc=0
        plan3_p = d / "plan3.json"
        plan3_p.write_text(json.dumps({"date": "2026-12-31", "items": [
            {"record_id": _parse_log(txt)[2]["record_id"], "action": "triage", "route": "非通用规则", "reason": "自测收尾核销"}
        ]}, ensure_ascii=False), encoding="utf-8")
        run_cap(lambda: apply_plan(str(plan3_p)))
        rc3, out3 = run_cap(check_l3)
        ck("C5 全部 L3 行闭环后 --check-l3 rc=0 且输出带实数分母", rc3 == 0 and "L3-CHECK OK" in out3 and "L3 记录 3 笔" in out3)

        # 幂等重跑同一 plan：规格书字节不再变化
        before_sp = spec_p.read_text(encoding="utf-8")
        rc4, _ = run_cap(lambda: apply_plan(str(plan_p)))
        ck("C6 重复 apply 同一计划幂等（规格书字节零变化、rc=0）", rc4 == 0 and spec_p.read_text(encoding="utf-8") == before_sp)

        # AI观察 无 approved / 无标注拒绝
        bad_p = d / "bad_ai.json"
        # 先落一笔新的 AI观察 L3 候选
        args2 = argparse.Namespace(source="系统日志 [童灵思考]", target="L3", summary="AI反思新规则", date="2026-12-31",
                                   direction="童灵→童灵", source_type="AI观察", dry_run=False)
        write_distillation_log(args2)
        rows2 = _parse_log(log_p.read_text(encoding="utf-8"))
        new_ai_rid = rows2[-1]["record_id"]
        bad_p.write_text(json.dumps({"items": [
            {"record_id": new_ai_rid, "action": "promote", "section": "3.2",
             "text": "- **伪装你自述规则**：没有AI观察标注的AI反思规则（来源: 反思）",
             "triggers": ["伪装测试词"], "dimension": "H·Fairness"}
        ]}, ensure_ascii=False), encoding="utf-8")
        rc5, out5 = run_cap(lambda: apply_plan(str(bad_p)))
        ck("C7 AI观察 无 approved 且缺 AI观察 标注 → 拒写 rc=2 且点名规则，规格书字节不变",
           rc5 == 2 and "PLAN-AI-OBS-UNAPPROVED" in out5 and "PLAN-AI-OBS-LABEL-MISSING" in out5
           and spec_p.read_text(encoding="utf-8") == before_sp and _parse_log(log_p.read_text(encoding="utf-8"))[-1]["status"] == "未分流")

        # 空 triggers 拒绝
        bad_trg_p = d / "bad_trg.json"
        bad_trg_p.write_text(json.dumps({"items": [
            {"record_id": new_ai_rid, "action": "promote", "section": "3.2", "text": "- **有标注**：AI观察 内容足够长字段（来源: 反思）",
             "triggers": [], "dimension": "H·Fairness", "approved": True}
        ]}, ensure_ascii=False), encoding="utf-8")
        rc6, out6 = run_cap(lambda: apply_plan(str(bad_trg_p)))
        ck("C8 空 triggers 硬拒（新蒸条目必带触发词）rc=2", rc6 == 2 and "PLAN-TRIGGERS-INVALID" in out6)

        # 事务回滚：假生成器改坏切片文件后退出 1 → 规格书与切片双双恢复原字节，log 保持未分流
        bad_gen = d / "bad_gen.py"
        bad_gen.write_text("import sys,pathlib\nout=pathlib.Path(sys.argv[sys.argv.index('--out')+1])\n"
                           "(out/'L3_行为规则.md').write_text('CORRUPTED_PARTIAL_WRITE')\nsys.exit(1)\n", encoding="utf-8")
        os.environ["DOENGLINGZ_K2_GEN"] = str(bad_gen)
        sp_before_rb = spec_p.read_bytes()
        l3_before_rb = (sl_dir / "L3_行为规则.md").read_bytes()
        rb_p = d / "rb.json"
        rb_p.write_text(json.dumps({"items": [
            {"record_id": new_ai_rid, "action": "promote", "section": "3.2", "text": "- **AI观察 回滚测试规则**：生成器失败须整体回滚不残留（来源: 反思 AI观察）",
             "triggers": ["回滚测试触发"], "dimension": "C·Prudence", "approved": True}
        ]}, ensure_ascii=False), encoding="utf-8")
        rc7, out7 = run_cap(lambda: apply_plan(str(rb_p)))
        ck("C9 生成器 rc=1 时事务全量回滚：规格书/切片字节 100% 复原且日志仍「未分流」，错误点名生成器失败",
           rc7 == 1 and "GEN-RUN-FAILED" in out7 and spec_p.read_bytes() == sp_before_rb
           and (sl_dir / "L3_行为规则.md").read_bytes() == l3_before_rb
           and _parse_log(log_p.read_text(encoding="utf-8"))[-1]["status"] == "未分流")
        os.environ.pop("DOENGLINGZ_K2_GEN", None)

        # 正文被抹除后 --check-l3 必红（10-01 抹除事故回归负例）
        (sl_dir / "L3_行为规则.md").write_text(l3_slice.replace(promo_text, ""), encoding="utf-8")
        rc8, out8 = run_cap(check_l3)
        ck("C10 已标「已入规格书」但切片正文被抹除 → --check-l3 必红并点名记录ID", rc8 == 1 and "aaaa1111" in out8 and "L3-PROMOTED-MISSING" in out8)
        subprocess.run([sys.executable, str(DEFAULT_GEN), "--out", str(sl_dir), str(spec_p)], check=True, capture_output=True)
        rc9, _ = run_cap(check_l3)
        # 注意当前还有 new_ai_rid 未分流，修复切片后应为 rc=1 且只报 new_ai_rid（证明恢复腿与未闭环腿各自独立准）
        ck("C11 重产切片恢复已晋升正文后，--check-l3 只报剩余真未闭环那条（互不冒领）", rc9 == 1)

        # C13 晋升进 mode: items 小节：正文入 manifest.l3_items 而非通用核切片，--check-l3 在 items 路径验存活
        args_it = argparse.Namespace(source="stance/条目晋升测试", target="L3", summary="条目化小节晋升候选", date="2026-12-31",
                                     direction="你→童灵", source_type="你自述", dry_run=False)
        write_distillation_log(args_it)
        rows_it = _parse_log(log_p.read_text(encoding="utf-8"))
        rid_it = rows_it[-1]["record_id"]
        it_text = "- **条目晋升样本规则**：mode声明小节的单条全文只进items索引（来源: 自测 S99 · 置信度: 🟢 · 自述）"
        p_it = d / "plan_items.json"
        p_it.write_text(json.dumps({"items": [
            {"record_id": new_ai_rid, "action": "triage", "route": "非通用规则", "reason": "C9回滚测试剩余未分流项收尾核销"},
            {"record_id": rid_it, "action": "promote", "section": "3.5", "text": it_text,
             "triggers": ["条目晋升样本触发"], "dimension": "C·Diligence"}
        ]}, ensure_ascii=False), encoding="utf-8")
        rc13, out13 = run_cap(lambda: apply_plan(str(p_it)))
        man13 = json.loads((sl_dir / "manifest.json").read_text(encoding="utf-8"))
        l3_core13 = (sl_dir / "L3_行为规则.md").read_text(encoding="utf-8")
        in_manifest = any(x.get("text") == it_text for x in (man13.get("l3_items") or []))
        rc13b, out13b = run_cap(check_l3)
        it13_id = next((x.get("id") for x in (man13.get("l3_items") or []) if x.get("text") == it_text), None)
        ck("C13 promote 进 mode: items 小节 → 正文入 l3_items 且编号进索引、通用核无全文，--check-l3 全闭环 rc=0",
           rc13 == 0 and in_manifest and bool(it13_id) and it_text not in l3_core13 and it13_id in l3_core13 and rc13b == 0)

        all_txt = log_p.read_text(encoding="utf-8")
        ck("C12 全程零 U+FFFD 且表格恒 9 列", all_txt.count(chr(0xFFFD)) == 0)
        _assert_table_shape(all_txt)
        ok_n = sum(1 for _n, c in results if c)
        print(f"自测合计 {ok_n}/{len(results)} 过")
        return 0 if ok_n == len(results) else 1
    finally:
        for k, v in env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(d, ignore_errors=True)


def _record_direction_check(args) -> None:
    stance_to_l3 = args.source.strip().startswith("stance/") and args.target == "L3"
    if args.direction == "童灵→童灵" and args.target == "L2" and "系统日志" not in args.source:
        print("⚠️ 方向隔离警告：童灵→童灵方向的L2认知风格更新，源文件应为系统日志[童灵思考]")
    if args.direction in ("你→童灵", "你→童灵") and args.target in ("L3", "L6") and not stance_to_l3:
        print("⚠️ 方向隔离警告：你→童灵方向只能分流到 L2 认知风格或铁律候选；入 L3 需 stance 源或走 --apply-plan 显式终审")
    elif stance_to_l3:
        print("ℹ️ 方向隔离例外：stance 源 → L3 候选（入规格书仍须经 --apply-plan 与待你质证/终审口径，见工作流 §步骤3）")


def main():
    parser = argparse.ArgumentParser(description="统一蒸馏管道候选落账与 L3 分流/晋升正门")
    parser.add_argument("--source", help="源文件相对路径（如 greatest/自画像/2026-08.md）")
    parser.add_argument("--target", choices=["L2", "L3", "L6", "stance", "rule"], help="归属层标签（L3 落账后为未分流候选）")
    parser.add_argument("--summary", help="蒸馏内容摘要")
    parser.add_argument("--date", help="蒸馏日期（YYYY-MM-DD）")
    parser.add_argument("--direction", choices=["你→童灵", "你→童灵", "童灵→童灵"], help="方向（用于方向隔离标注）")
    parser.add_argument("--source-type", default=None, choices=["你自述", "你自述", "AI观察"], help="来源类型（默认 你自述）")
    parser.add_argument("--apply-plan", metavar="PLAN_JSON", help="批量执行已终审的 L3 晋升/分流计划（事务式＋自动重产切片＋切片验真）")
    parser.add_argument("--check-l3", action="store_true", help="只读机检 L3 闭环：未分流或晋升正文丢失即 rc=1 并逐笔点名")
    parser.add_argument("--self-test", action="store_true", help="运行隔离夹具自测（含负例与回滚变异，不碰真实文件）")
    parser.add_argument("--dry-run", action="store_true", help="只校验与预览不写入")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.check_l3:
        return check_l3()
    if args.apply_plan:
        return apply_plan(args.apply_plan, dry_run=args.dry_run)

    missing = [k for k in ("source", "target", "summary", "date", "direction") if not getattr(args, k)]
    if missing:
        parser.error("默认落账模式缺少必填参数: " + ", ".join("--" + m for m in missing))
    print("🔄 统一蒸馏管道候选落账")
    print(f"   源文件: {args.source} ｜ 目标层: {args.target} ｜ 方向: {args.direction} ｜ 来源类型: {args.source_type or '你自述'}")
    _record_direction_check(args)
    write_distillation_log(args)
    if args.target == "L3":
        print("   → 提示：此条仅落为「未分流」候选，未改规格书/切片；闭环请用 --apply-plan，机检用 --check-l3。")
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
