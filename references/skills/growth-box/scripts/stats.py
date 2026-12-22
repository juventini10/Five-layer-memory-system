#!/usr/bin/env python3
"""growth-box/stats.py — 从错误源文件重算 INDEX.md 模式目录表

用法：
  python3 stats.py --learnings-dir [记忆共享中心]/成长箱/learnings/ --index [记忆共享中心]/成长箱/learnings/INDEX.md

功能：
  1. 扫描 learnings/ 下所有 *_errors.md / LEARNINGS.md / ERRORS.md / skill_errors.md
  2. 按独立记录统计 PAT-XXX 引用次数（同记录多次提及计1次）+ 最新发生日期
  3. 保留 INDEX.md 中现有的「状态」「关联铁律」元数据
  4. 输出更新后的模式目录表（Markdown 格式）
  5. --board <规范反哺日志路径>：进度看板计数的唯一口径源（v1.2.0·2026-10-12·治 AI 手抄漂数）

设计原则（指令§6.1 单一来源）：
  INDEX.md 的模式目录表是从错误源文件派生的数据。手工维护计数=双本账迟早漂移。
  本脚本只读源文件、实时计算派生数据，不另建独立写入源。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding="utf-8")
    _sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import re
import os
from pathlib import Path
from datetime import date

# 记录身份判据走 SSOT（2026-12-20·同目录 import，⛔本文件再内联第二套标题切分尺）
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in _sys.path:
    _sys.path.insert(0, str(_HERE))
import record_identity as ri

__version__ = "1.3.4"  # v1.3.4（2026-12-21·Qoder Desktop·PAT-173 第一性原理处置配套）：占位名显形腿——
#               立卡（记录里声明新 PAT 号）与命名（INDEX 名称列）之间原本既无义务位也无消费者，
#               结果 16 张卡长期挂「（未知·请手动填写）」而写回照样 rc=0（内部记录 处置追加）。
#               新增 PLACEHOLDER_NAME 常量 + placeholder_rows() 纯判据 + main() 每次跑都往 stderr 点名；
#               --self-test 补双向夹具（占位在场→点名 / 已命名→不显形）。
#               v1.3.3（2026-12-20·Qoder Desktop·记录身份判据归真源）：分块尺子从内联
#               `re.split(r'\n(?=#{2,4} )')`+`_is_record_block` 改为 record_identity.iter_records
#               的「日期形 ID」子集（非日期形记录体向上并块）——口径不变，判据不再多副本。
#               差分证明：改前/改后同一活体语料 PAT 计数表逐行一致（见 脚本中心/logs/test-evidence/）。
#               v1.3.2（2026-11-18·Qoder Desktop·D14）：抽出 carrier_files() 作活体语料载体集合的唯一判据住所（原 scan_error_files 内联枚举·stats/巡检件共用同一尺）
#               v1.3.1（2026-11-18·Qoder Desktop·D12）：表格单元裸竖线转义（写侧）＋读侧按未转义竖线分列＋幂等；--self-test 补转义形态
#               v1.3.0（2026-11-01·WB反哺 FB-20261022-001 收口）：计数口径随输出自报（记录块计1/类比豁免/扫描根·声明与实现同面可质证）
#               v1.2.0=--board 看板计数口径源（2026-10-12·成长箱设计哲学 v2.8 配套）


# PAT 编号正则（PAT-001, PAT-002, ...）
PAT_PTN = re.compile(r'PAT-(\d{3,})')

# ⚠️ 配置化改造须知（2026-09-03 匿名提报实证复现）：若改编号体系（如 PAT- → 端前缀+日期+序号），
# 必须同步改 3 处，否则静默出错：
#   ① 本 PAT_PTN（扫描计数）② 下方 read_index_meta 的 row_ptn（解析 INDEX 元数据，6 组硬编码 PAT-\d{3,}）
#   ③ generate_table 的表列数必须恒为 6。
# 任一漏改 → 匹配失败使 meta 为空 → 下次 --write 把「状态/关联铁律」两列静默清空；或列数漂移致列错位。
# 当前实例为作者原版 PAT 双层体系，故保持硬编码；下游实例勿直接抄本正则（详见 SKILL-stats 提报）。

# 日期形 ID 尾串：不是"什么算一条记录"的判据（那住 record_identity），只是本文件的
# 计数子集口径——PAT 计数只认"发生单元"（带 YYYYMMDD-NNN 的记录），工具卡/临时卡不计。
RECORD_ID_PTN = re.compile(r'\d{8}-\d{1,3}')


def _record_blocks(text: str) -> list:
    """记录块列表 = 真源 iter_records 的日期形子集；非日期形记录体并入上一块。

    与旧内联切分（`re.split(r'\\n(?=#{2,4} )')` + 非记录块向上并块）等价：
      · 记录内 `### 子节` 不是记录标题 → 天然落在所属记录的 body 内（不再需要并块循环）；
      · `### [QCN-T-001]` 这类非日期形记录 → 并入上一日期形记录（旧尺子同行为）；
      · 无日期形记录的文件 → 全文单块（承旧「兼容旧格式」出口，⛔静默丢计数）。
    """
    blocks = []
    for r in ri.iter_records(text):
        if RECORD_ID_PTN.search(r["id"] or ""):
            blocks.append(r["body"])
        elif blocks:
            blocks[-1] += r["body"]
    return blocks or [text]


def _is_record_block(block: str) -> bool:
    """块首行是否为一条日期形记录标题（真源切分后的二次确认，供外部消费者复用）。"""
    heading = block.split('\n', 1)[0]
    return bool(ri.RECORD_HEAD_RE.match(heading) and RECORD_ID_PTN.search(heading))


# 口径 v2 副产物：Logged≥2026-09-20 却缺「PAT 归属」行的记录清单（模块级·供 main 显形）
_UNANNOUNCED: list = []  # 归属行外另提编号的记录清单（供 main 非阻断提示）


CARRIER_PATTERNS = ('*_errors.md', 'LEARNINGS.md', 'ERRORS.md')


def carrier_files(learnings_dir: Path) -> list:
    """活体语料载体集合的唯一判据住所（v1.3.2 抽出·原为 scan_error_files 内联）。
    消费者：scan_error_files（PAT 计数）与 live_corpus_schema_check（全库 schema 巡检）——
    ⛔各处另写一遍 glob 集合＝第二本账，加一类载体时必漏一处。
    集合去重实证：'*_errors.md' 已覆盖 skill_errors.md，第四项显式列出曾致全量计双（INDEX 虚增 28→29）。"""
    files = []
    for pattern in sorted(set(CARRIER_PATTERNS)):
        files.extend(learnings_dir.glob(pattern))
    return sorted(set(files), key=lambda x: x.name)


def scan_error_files(learnings_dir: Path) -> dict:
    """扫描错误文件，返回 {pat_id: {count, latest_date}}

    第一性原理（根治 P2-5 残留虚增）：累计次数 = 该模式被多少条「独立记录」引用。
    - 记录 = 一个带唯一ID的 `## ` 标题块（发生单元）；一条记录内多处提及同一PAT = 同一次发生 → 计1。
    - 旧 P2-5 按 `### ` 子节分块，但 `### ` 是记录内子节（发生了什么/根因/关联PAT…），
      同一记录跨多子节自引会被重复计 → 虚增。现改为按 `## ` 记录边界分块，从根消除。
    - 非记录类 `## ` 标题（章节分隔，如 '## 分类标准'）不含记录ID → 不计。
    - 兼容：文件无 `## ` 记录标题（旧格式）→ 全文作单条记录，防丢计数。
    """
    error_files = carrier_files(learnings_dir)


    pats = {}
    for f in error_files:
        text = f.read_text(encoding='utf-8')
        # 分块判据 = record_identity（SSOT·v1.3.3）。历史三次修复的理由保留在下面口径注释里。
        # 2026-09-20 一次修复：原只切 `## `，而记录标题有 `### LRN-...` → 全文当单块 → PAT 各计 1、
        #   最新发生日取到全文第一个 Logged（实测 PAT-049 被记成 09-18）。
        # 2026-09-20 二次修复：切分放宽到 `#{2,4}` 后，记录内 `### 子节`（Summary/根因/关联 PAT）
        #   被切成独立块又因无记录ID被丢弃 → 子节里的 PAT 引用全漏计。现由真源 body 天然含子节。
        record_blocks = _record_blocks(text)
        for block in record_blocks:
            # ── 口径 v3（2026-10-10 定稿·零误伤）──
            # 病灶：全文扫描不区分「归属」与「类比提及」，一句类比即推高计数，可假推 3/3 阈值
            #   （2026-10-10 实测：某记录两处类比致模式 041 由 1+ 变 2+、084 由 4+ 变 5+）。
            # ⛔曾试过「只认归属行」——dry-run 证伪：09-20 后 84 条记录无归属行，
            #   改口径会使 PAT-001 62+→48+、31 个模式骤降＝把污染换成漏计（真坑消失更危险）。
            # 定稿：基线不动（零误伤）+ 显式类比豁免语法「（类比）PAT-NNN」+ 非阻断提示收敛。
            block_pats = set(PAT_PTN.findall(block.replace("（类比）PAT-", "（类比）pat-")))
            _own = set()
            for _l in block.split("\n"):
                if "PAT 归属" in _l or "PAT归属" in _l:
                    _own |= set(PAT_PTN.findall(_l))
            _extra = block_pats - _own
            if _own and _extra:  # 归属行之外还提到别的编号：可能是类比，提示加标记（不阻断·不丢账）
                _UNANNOUNCED.append("%s → 归属 %s／另提及 %s" % (
                    block.split("\n")[0][:46], ",".join(sorted(_own)), ",".join(sorted(_extra))))
            if not block_pats:
                continue
            block_dates = []
            # 优先取 **Logged** 字段的日期——记录正文里的其他日期（如晋升标注
            # `[TTL: 90d | 过期: YYYY-MM-DD]`）是元数据不是发生日，全文取 max 会让
            # 未来的过期日盖过真实发生日（2026-08-29 实证：PAT-044 最新发生被记成 2026-11-27）
            lm = re.search(r'\*\*Logged\*\*\s*[:：]\s*(\d{4}-\d{2}-\d{2})', block)
            if lm:
                try:
                    block_dates.append(date.fromisoformat(lm.group(1)))
                except ValueError:
                    pass
            if not block_dates:  # 无 Logged 字段才回退全文扫描（兼容旧格式）
                for d in re.findall(r'(\d{4}-\d{2}-\d{2})', block):
                    try:
                        block_dates.append(date.fromisoformat(d))
                    except ValueError:
                        pass
            block_latest = max(block_dates) if block_dates else None
            for m in block_pats:
                pat_id = f'PAT-{m}'
                if pat_id not in pats:
                    pats[pat_id] = {'count': 0, 'latest': None}
                pats[pat_id]['count'] += 1
                if block_latest and (pats[pat_id]['latest'] is None or block_latest > pats[pat_id]['latest']):
                    pats[pat_id]['latest'] = block_latest
    return pats


def read_index_meta(index_path: Path) -> dict:
    """读取 INDEX.md 现有模式目录表，提取状态和关联铁律"""
    text = index_path.read_text(encoding='utf-8')
    meta = {}
    # 匹配表行：| PAT-XXX | 名称 | 次数 | 日期 | 状态 | 铁律 |
    # v1.3.1：分列只认**未转义**竖线（`\|` 是内容不是列界）——旧正则在含裸竖线的行上
    #   会从逃逸位错劈，写侧转义后读侧读不回原名＝双本账（#C0328 写侧校验≠读侧校验）。
    for line in text.split('\n'):
        if not line.lstrip().startswith('| PAT-'):
            continue
        cells = [c.strip() for c in UNESCAPED_PIPE.split(line)]
        if cells and cells[-1] == '':
            cells = cells[1:-1]
        else:
            cells = cells[1:]
        if not cells or not re.match(r'^PAT-\d{3,}$', cells[0]) or len(cells) < 6:
            continue  # 异形行不猜补位（跳过＝该 PAT 元数据走默认值，显式降级非静默吞）
        meta[cells[0]] = {'name': _unesc(cells[1]), 'status': _unesc(cells[4]),
                          'rule': _unesc(cells[5])}
    return meta


# ── 立卡即命名（v1.3.4·PAT-173 第一性原理处置·病根＝无义务位也无消费者）──
# INDEX 名称列由本脚本补位生成，历史事故：记录里声明了新 PAT 号 → 写回自动补占位 → 没人被要求改名
# → 16 张空壳卡挂「（未知·请手动填写）」存活，写回照样 rc=0（假绿）。本段把"占位=欠账"变成每次跑都显形。
PLACEHOLDER_NAME = '（未知·请手动填写）'


def placeholder_rows(pats: dict, meta: dict) -> list:
    """仍挂占位文案的 PAT 编号（升序）。纯函数，供 main() 显形与 --self-test 夹具共用同一把尺。"""
    return sorted(k for k in pats
                  if meta.get(k, {}).get('name', PLACEHOLDER_NAME) == PLACEHOLDER_NAME)


# ── 表格单元转义（v1.3.1·D12·2026-11-18 Qoder Desktop）──────────────────────
# 病：模式名/关联铁律里出现裸 `|`（如「A|B」）时，本脚本把六列拼成七列——
#   渲染撑列＋被 md_table_shape_guard J2 判红（2026-11-18 三形探针实测：未转义 8≠6 红）。
# 治：写侧统一转义、读侧只按未转义竖线分列，两侧同一把尺（⛔只修写侧会把原名读丢）。
UNESCAPED_PIPE = re.compile(r'(?<!\\)\|')


def _unesc(cell: str) -> str:
    """读侧：`\\|` 归一回 `|`，供内部当原文使用。"""
    return cell.replace('\\|', '|')


def _esc_cell(val: str) -> str:
    """写侧：先归一再转义 ⇒ 幂等（存量 `\\|` 不会二次加成 `\\\\|`）。"""
    return UNESCAPED_PIPE.sub(r'\\|', _unesc(val))


def generate_table(pats: dict, meta: dict) -> str:
    """生成模式目录表（Markdown）"""
    header = '| 编号 | 模式名称 | 累计次数 | 最新发生 | 状态 | 关联铁律 |\n|------|---------|---------|---------|------|---------|'
    rows = []

    # 按 PAT 编号排序
    for pat_id in sorted(pats.keys()):
        info = pats[pat_id]
        m = meta.get(pat_id, {})
        name = m.get('name', PLACEHOLDER_NAME)
        cn = info['count']
        status = m.get('status', 'pending')
        # status-count-sync v1: 状态列 pending(N/3) 数字部分按机械计数刷新（裁决字样保留）
        # 2026-10-01 反哺 JOB-003-20261001-006：派生计数不独立存储，防计数-状态双本账漂移
        status = re.sub(r'pending\(\d+/3\)', f'pending({cn}/3)', status)
        rule = m.get('rule', '-')
        latest = info['latest'].isoformat() if info['latest'] else '未知'
        count = f"{info['count']}+"
        rows.append('| %s | %s | %s | %s | %s | %s |' % (pat_id, _esc_cell(name),
                          count, latest, _esc_cell(status), _esc_cell(rule)))

    return header + '\n' + '\n'.join(rows) if rows else '(无 PAT 条目)'


# ── 写回判据唯一真源（B2 根治·2026-10-10 刚叔提请单 F7）──
# 原 `(?=\n## )` 要求"这段后面还得再有一个 ## 段"——单段头文件 / 该段恰为末段
#   两种形态 search=False，走 else 只打印不写回且 rc=0，派生表静默停滞两天无人知。
# `##[^#]` 保住"遇 ### 子标题不截断"的原有语义（### 后紧跟 # → [^#] 不成立 → 不在三级标题处收口），
#   `\Z` 补末段/单段头形态。
# ⚠️ main() 与 --self-test 必须共用本函数·本正则——杜绝"测试一套、生产一套"漂移（PAT-058 检查器不完备同族）。
MODE_DIR_RE = re.compile(r'(^## 模式目录[ \t]*\n)(.*?)(?=\n##[^#]|\Z)',
                         re.DOTALL | re.MULTILINE)


# 2026-12-06 端机反馈 N-07（批 B3）：表头识别兜底——标题字符串失配时按六列表头定位。
#   判据＝表头六列（编号/模式名称/累计次数/最新发生/状态/关联铁律），与 generate_table 同源。
MODE_HEADER_RE = re.compile(
    r'^\|\s*编号\s*\|\s*模式名称\s*\|\s*累计次数\s*\|\s*最新发生\s*\|\s*状态\s*\|\s*关联铁律\s*\|\s*$',
    re.M)


def _table_block_span(text, header_start):
    """从表头行起取连续表格块 [start, end)（表头 + 分隔 + 连续 | 行）。"""
    lines = text[header_start:].splitlines(keepends=True)
    end_off = header_start
    for ln in lines:
        if ln.strip().startswith('|') or ln.strip() == '':
            end_off += len(ln)
            if ln.strip() == '' and end_off > header_start + len(lines[0]):
                break
        else:
            break
    return header_start, end_off


def _cols_of(row):
    return len([c for c in row.strip().strip('|').split('|')])


def rewrite_index(text: str, table: str):
    """把 table 写回 text 的「## 模式目录」区块。
    返回 (new_text, status)。status ∈ OK / NOTFOUND / MIXED：
      · OK      = 已写回（标题或表头任一判据命中）
      · NOTFOUND= 两种判据都未命中——调用方必须显式失败（⛔不得静默 rc=0）
      · MIXED   = 找到六列表头但表格块内混入非六列行（错误索引混排）——
                  自动替换会毁混排行 ⇒ 未写回，提示 --migrate-structure。
    三级子标题 ### 属段内内容（随区块整体替换），⛔不作为区块终结符。"""
    if MODE_DIR_RE.search(text):
        new_text = MODE_DIR_RE.sub(lambda m: m.group(1) + '\n' + table + '\n', text)
        return new_text, 'OK'
    # 标题失配 → 表头兜底（N-07：用户机历史形态无 ## 模式目录 标题）
    m = MODE_HEADER_RE.search(text)
    if not m:
        return text, 'NOTFOUND'
    start, end = _table_block_span(text, m.start())
    block = text[start:end]
    rows = [ln for ln in block.splitlines() if ln.strip().startswith('|')]
    body_rows = [ln for ln in rows if not re.match(r'^\|[\s:\-|]+\|\s*$', ln.strip())]
    _bad = [ln for ln in body_rows if _cols_of(ln) != 6]
    if _bad:
        return text, 'MIXED'
    # 纯六列表：补标题 + 替换表块
    new_text = text[:m.start()] + '## 模式目录\n\n' + table + '\n' + text[end:]
    return new_text, 'OK'


def migrate_structure(text):
    """把混排 INDEX 拆成标准结构（N-07 一次性迁移·批 B3）。
    返回 (new_text, changed:bool, note:str)。只动「六列表头起的那个表块」——
    按列数分流：6 列行归模式目录，5 列行归错误索引；其余正文零改动。"""
    if MODE_DIR_RE.search(text):
        return text, False, '已含「## 模式目录」区块（无需迁移）'
    m = MODE_HEADER_RE.search(text)
    if not m:
        return text, False, '未找到六列表头（无从定位混排表）'
    start, end = _table_block_span(text, m.start())
    block = text[start:end]
    rows = [ln for ln in block.splitlines() if ln.strip().startswith('|')]
    is_sep = lambda ln: bool(re.match(r'^\|[\s:\-|]+\|\s*$', ln.strip()))
    six, five = [], []
    for ln in rows:
        if is_sep(ln):
            continue
        if _cols_of(ln) == 6:
            six.append(ln)
        elif _cols_of(ln) == 5:
            five.append(ln)
        else:
            return text, False, '混排表内含无法归类的 %d 列行，⛔不自动迁移' % _cols_of(ln)
    out = ['## 模式目录', '',
           '| 编号 | 模式名称 | 累计次数 | 最新发生 | 状态 | 关联铁律 |',
           '|------|---------|---------|---------|------|---------|'] + six + ['']
    if five:
        out += ['## 错误索引', '',
                '| 编号 | 日期 | 类型 | Priority | Status |',
                '|------|------|------|----------|--------|'] + five + ['']
    section = '\n'.join(out) + '\n'
    new_text = text[:start] + section + text[end:]
    return new_text, True, '拆分完成：模式目录 %d 行 / 错误索引 %d 行' % (len(six), len(five))


def _self_test() -> int:
    """--self-test：写回四形态 + 负例的沙盒自检（tempfile，⛔不碰真实 INDEX.md）。
    经 subprocess 走真实 main() 路径，同时验退出码 rc 与落盘内容。
    退出码 0=全过，非 0=有失败。"""
    import subprocess
    import tempfile
    script = str(Path(__file__).resolve())
    py = _sys.executable
    TABLE_MARK = '| 累计次数 |'  # generate_table 表头特征串（写回成功的可判据）
    results = []

    def _mk_learnings(td):
        ld = os.path.join(td, 'learnings')
        os.makedirs(ld, exist_ok=True)
        with open(os.path.join(ld, 'selftest_errors.md'), 'w', encoding='utf-8') as f:
            f.write('## WBE-20260101-001：自检记录\n\n- **Logged**: 2026-01-01\n- PAT 归属：PAT-001\n')
        return ld

    def _run(idx_text):
        with tempfile.TemporaryDirectory() as td:
            ld = _mk_learnings(td)
            idx = os.path.join(td, 'INDEX.md')
            with open(idx, 'w', encoding='utf-8') as f:
                f.write(idx_text)
            p = subprocess.run([py, script, '--learnings-dir', ld, '--index', idx, '--write'],
                               capture_output=True, text=True)
            with open(idx, encoding='utf-8') as f:
                after = f.read()
            return p.returncode, p.stderr, after

    # 形态1·单段头（整个文件只有模式目录段）
    rc, _err, out = _run('## 模式目录\n\n| 编号 | 旧 |\n|---|---|\n')
    results.append(('单段头', rc == 0 and TABLE_MARK in out and out.startswith('## 模式目录'), rc))

    # 形态2·多段头（后继各 ## 段必须原样保留）
    rc, _err, out = _run('## 模式目录\n\n| 旧 |表 |\n\n## 第二节\nbody2\n\n## 第三节\nbody3\n')
    results.append(('多段头', rc == 0 and TABLE_MARK in out
                    and '## 第二节\nbody2' in out and '## 第三节\nbody3' in out, rc))

    # 形态3·末段无后继（模式目录恰为最后一 ## 段）
    rc, _err, out = _run('## 前言\nintro\n\n## 模式目录\n\n| 旧 |\n')
    results.append(('末段无后继', rc == 0 and TABLE_MARK in out
                    and '## 前言\nintro' in out and '| 旧 |' not in out, rc))

    # 形态4·段内含 ### 子标题：不得在 ### 处截断（### 属段内被整体替换，后继 ## 段保序不丢）
    rc, _err, out = _run('## 模式目录\n\n| 旧 |表 |\n\n### 目录附注\n这是段内三级标题\n\n## 模式详情\n详情正文保留\n')
    ok4 = (rc == 0 and TABLE_MARK in out
           and '## 模式详情\n详情正文保留' in out
           and '### 目录附注' not in out)  # 若在 ### 处截断，孤儿 ### 会残留在新表之后
    results.append(('段内###不截断', ok4, rc))

    # 形态5·转义双向（D12·v1.3.1）：含 `|` 的模式名写侧必转义、读侧必原样回读、二次跑幂等
    idx5 = '## 模式目录\n\n| 编号 | 模式名称 | 累计次数 | 最新发生 | 状态 | 关联铁律 |\n|---|---|---|---|---|---|\n| PAT-001 | 管道A\\|B | 1+ | 2026-01-01 | pending(1/3) | 铁律X\\|Y |\n'
    rc, _err, out = _run(idx5)
    row5 = [l for l in out.split('\n') if l.startswith('| PAT-001 |')]
    ok5 = (rc == 0 and len(row5) == 1
           and r'管道A\|B' in row5[0] and r'\|B' not in row5[0].replace(r'A\|B', 'A')
           and len([c for c in re.split(r'(?<!\\)\|', row5[0])[1:-1]]) == 6)
    results.append(('转义双向+六列守恒', ok5, rc))
    # 幂等腿：对写回结果再跑一次，必须字节不变（⛔二次转义 = 派生表每次重算都漂）
    rc2, _e2, out2 = _run(out)
    row2 = [l for l in out2.split('\n') if l.startswith('| PAT-001 |')]
    results.append(('二次重算幂等', rc2 == 0 and row2 == row5, rc2))

    # 负例·完全没有「## 模式目录」段：必须未写回 + 可被调用方识别（rc!=0，⛔非静默 rc=0）
    rc, err, out = _run('## 说明\n只有说明段，没有模式目录。\n')
    results.append(('负例·无模式目录段', rc != 0 and '未找到' in err and TABLE_MARK not in out, rc))

    # 形态6（N-07·2026-12-06）：无 ## 模式目录标题但纯六列表头 ⇒ 表头兜底写回 + 补标题
    idx6 = ('| 编号 | 模式名称 | 累计次数 | 最新发生 | 状态 | 关联铁律 |\n'
            '|---|---|---|---|---|---|\n'
            '| PAT-001 | 管道A | 1+ | 2026-01-01 | pending(1/3) | 铁律X |\n')
    rc, _err, out = _run(idx6)
    results.append(('无标题纯六列→表头兜底写回', rc == 0 and '## 模式目录' in out and TABLE_MARK in out, rc))

    # 形态7（N-07）：六列表混入 5 列错误索引行 ⇒ 拒写（rc=3）并提示 --migrate-structure
    idx7 = idx6 + '| E-001 | 2026-01-02 | 类型A | P1 | pending |\n'
    rc, err, out = _run(idx7)
    results.append(('混排→拒写并提示migrate', rc == 3 and '--migrate-structure' in err, rc))

    # 形态8（N-07）：--migrate-structure 拆混排 → 再 --write 必成功
    with tempfile.TemporaryDirectory() as td:
        ld = _mk_learnings(td)
        idx = os.path.join(td, 'INDEX.md')
        with open(idx, 'w', encoding='utf-8') as f:
            f.write(idx7)
        pm = subprocess.run([py, script, '--learnings-dir', ld, '--index', idx, '--migrate-structure'],
                            capture_output=True, text=True)
        pw = subprocess.run([py, script, '--learnings-dir', ld, '--index', idx, '--write'],
                            capture_output=True, text=True)
        with open(idx, encoding='utf-8') as f:
            after8 = f.read()
        ok8 = (pm.returncode == 0 and pw.returncode == 0
               and '## 模式目录' in after8 and '## 错误索引' in after8
               and os.path.isfile(idx + '.bak-pre-migrate'))
        results.append(('migrate→write 全链', ok8, pm.returncode))

    # 形态9·占位名显形（v1.3.4·PAT-173 病根）：名称列挂补位文案 → 每次跑必点名（写回 rc=0 不算完）
    idx9 = ('| 编号 | 模式名称 | 累计次数 | 最新发生 | 状态 | 关联铁律 |\n'
            '|---|---|---|---|---|---|\n'
            f'| PAT-001 | {PLACEHOLDER_NAME} | 1+ | 2026-01-01 | pending(1/3) | - |\n')
    rc, err9, _out9 = _run(idx9)
    results.append(('占位名→stderr 点名（有牙齿）',
                    rc == 0 and '立卡即命名' in err9 and 'PAT-001' in err9, rc))

    # 形态10·已命名→不显形（⛔把"每次都喊"当无害：无债时报警＝噪音，噪音会让下次真报警被忽略）
    rc, err10, _out10 = _run(idx6)
    results.append(('已命名→不显形（无噪音）', rc == 0 and '立卡即命名' not in err10, rc))

    _sys.stdout.write('== stats.py --self-test 写回四形态+负例 ==\n')
    fail = 0
    for name, ok, rcode in results:
        _sys.stdout.write(('  PASS \u2705 ' if ok else '  FAIL \u274c ') + name + '  (rc=%d)\n' % rcode)
        if not ok:
            fail += 1
    _sys.stdout.write('断言命中数：%d/%d\n' % (len(results) - fail, len(results)))
    if fail:
        _sys.stderr.write('\u26d4 自检失败 %d 项\n' % fail)
        return 1
    _sys.stdout.write('\u2705 全部通过（四形态写回成功 + 负例可识别退出）\n')
    return 0


def board_census(feedback_log: Path) -> int:
    """v1.2.0：成长箱设计哲学 03-进度看板 两行（反哺整合/验证执行）的唯一计数源。
    口径全部显式打印；三个登记面（### 块／含📅日期条目块／总追踪表行）**不同面⛔相加**
    ——依据 QCN-20261011-032（混面数字比没数更坏）＋主线 7（派生数据不由 AI 手抄）。"""
    import collections
    text = feedback_log.read_text(encoding="utf-8")
    blocks = [b for b in re.split(r"(?=^### )", text, flags=re.M) if b.startswith("### ")]
    dated = [b for b in blocks if re.search(r"^- 📅 日期[：:]\s*\d{4}-\d{2}-\d{2}", b, re.M)]

    def bucket(line, table):
        for key, pat in table:
            if pat in line:
                return key
        return "（缺/异形）"

    def field(block, name):
        m = re.search(r"^- " + name + r"[：:]\s*(.+)$", block, re.M)
        return m.group(1).strip() if m else ""

    ST = (("待整合", "🔴"), ("独立落地", "📌"), ("否决", "否决"), ("已整合", "✅"), ("已整合", "已整合"))
    VR = (("待验证", "⏳"), ("需修正", "⚠️"), ("不适用", "❌"), ("适用", "✅"))
    st = collections.Counter(bucket(field(b, "🚦 状态"), ST) for b in dated)
    vr = collections.Counter(bucket(field(b, "🔍 验证状态"), VR) for b in dated)
    rows = len(re.findall(r"^\| \d\d-\d\d \|", text, re.M))
    shield = len(re.findall(r"^- 🛡 复发检测条件[：:]\s*\S", text, re.M))
    print("BOARD 口径声明（stats.py --board 产出·⛔ 看板手抄/⛔ 三面相加）：文件 %s" % feedback_log.name)
    print("  面1 `### ` 块总数 = %d（含批次小标题·schema_check 计数同此口径）" % len(blocks))
    print("  面2 含 `- 📅 日期：` 的真条目块 = %d（本命令的状态分布即按此面）" % len(dated))
    print("  面3 总追踪表 `| MM-DD |` 行 = %d（另一面·不与面2 相加）" % rows)
    print("  🚦 状态分布（面2）: " + "·".join("%s %d" % (k, v) for k, v in sorted(st.items(), key=lambda x: -x[1])))
    print("  🔍 验证状态分布（面2）: " + "·".join("%s %d" % (k, v) for k, v in sorted(vr.items(), key=lambda x: -x[1])))
    print("  🛡 复发检测条件在册 = %d 条（growth_box_check 可扫面）" % shield)
    return 0


def main():
    parser = argparse.ArgumentParser(description='从错误源文件重算 INDEX.md 模式目录表')
    parser.add_argument('--learnings-dir', required=False, help='成长箱 learnings/ 目录')
    parser.add_argument('--index', required=False, help='INDEX.md 文件路径（用于读取元数据状态/铁律）')
    parser.add_argument('--write', action='store_true', help='自动写回 INDEX.md（替换模式目录表区块）')
    parser.add_argument('--self-test', action='store_true', help='跑写回四形态+负例沙盒自检（tempfile，不碰真实 INDEX）')
    parser.add_argument('--migrate-structure', action='store_true', help='一次性结构迁移：把无标题/混排的历史 INDEX 拆成「## 模式目录 + ## 错误索引」标准形态（N-07·带 .bak-pre-migrate 备份）')
    parser.add_argument('--board', metavar='FEEDBACK_LOG', help='成长箱设计哲学进度看板计数（唯一口径源·v1.2.0）')
    parser.add_argument('--next-id', metavar='PREFIX', help='输出该前缀当日下一个可用编号（扫描 learnings 定义标题全局 read-max·2026-10-11 撞号事故根治·发号唯一入口）')
    args = parser.parse_args()
    if args.board:
        _bp = Path(args.board).expanduser()
        if not _bp.exists():
            print('❌ 反哺日志不存在:', args.board)
            return 1
        return board_census(_bp)

    if getattr(args, 'next_id', None):
        import datetime as _dt, re as _re
        today = _dt.date.today().strftime('%Y%m%d')
        # 2026-10-11 发号域第二载体并入（QCN-012 补记第7案根治·你批「愿景最优」）：
        # 病=反哺条目与 learnings 同 QCN- 号段但住 experience/规范反哺日志.md，且标题
        #   `### QCN-x-y·` 无方括号——原尺（glob learnings/*.md + 强制\[）两头都看不见它，
        #   「用了正门仍撞号」。修=方括号可选 + 反哺日志存在即自动入扫（零配置·跨端同构目录）。
        ptn = _re.compile(r'^#{2,3} \[?' + _re.escape(args.next_id) + '-' + today + r'-(\d{1,3})\]?', _re.M)
        mx = 0
        _ld = Path(args.learnings_dir) if args.learnings_dir else (Path("[记忆共享中心]") / '成长箱' / 'learnings')
        _scan = sorted(_ld.glob('*.md'))
        _fb = _ld.parent / 'experience' / '规范反哺日志.md'
        if _fb.is_file():
            _scan.append(_fb)
        for f in _scan:
            if f.name.endswith('.bak'):
                continue
            for mm in ptn.finditer(f.read_text(encoding='utf-8', errors='ignore')):
                mx = max(mx, int(mm.group(1)))
        print('%s-%s-%03d' % (args.next_id, today, mx + 1))
        return

    if args.self_test:
        _sys.exit(_self_test())

    if not args.learnings_dir or not args.index:
        parser.error('--learnings-dir 与 --index 为必填（除 --self-test 外）')

    learnings = Path(args.learnings_dir).expanduser().resolve()
    index = Path(args.index).expanduser().resolve()

    if not learnings.is_dir():
        print(f"❌ learnings 目录不存在: {learnings}", file=__import__('sys').stderr)
        __import__('sys').exit(1)

    pats = scan_error_files(learnings)
    meta = read_index_meta(index) if index.exists() else {}

    # 断裂检测（根治提报②静默失效）：扫描 0 条但 INDEX 已有目录 = 编号体系脱节 → 硬失败阻断写回
    if len(pats) == 0:
        if meta:
            _sys.stderr.write(
                f"⚠️ 扫描到 0 个条目 —— 但 INDEX.md 已存在 {len(meta)} 个模式目录行。\n"
                f"   疑似编号体系与当前正则（PAT-\\d{{3,}}）脱节，已阻断写回以防覆盖真数据。\n"
            )
            _sys.exit(2)
        else:
            _sys.stderr.write("(无 PAT 条目) —— 冷启动：learnings/ 与 INDEX.md 均为空，属正常初始状态。\n")

    # 合并：保留 INDEX 中的 PAT（即使 error 文件中暂时没扫到）
    for pat_id in meta:
        if pat_id not in pats:
            pats[pat_id] = {'count': 0, 'latest': None}

    # v1.3.4 立卡即命名显形：写回成功≠命名完成，占位行必须每次当场点名（⛔只在 --write 才显形=漏 dry 路径）
    _ph = placeholder_rows(pats, meta)
    if _ph:
        _sys.stderr.write(
            f"🔴 [立卡即命名] {len(_ph)} 个 PAT 行名称列仍为占位「{PLACEHOLDER_NAME}」＝空壳卡"
            f"（累计次数是派生列，名字不是——⛔等 --write 成功就当没事）：\n"
            f"   {' '.join(_ph)}\n"
            f"   ⇒ 补第2列：python3 {Path(__file__).resolve()} --learnings-dir <dir> --index <INDEX.md> --write 前先改表行\n")

    table = generate_table(pats, meta)

    # v1.3.0（WB反哺 FB-20261022-001 收口）：口径随输出自报——数字含义随输出可质证，
    # 口径声明不再只住 docstring（防"声明X/实现Y"型分裂再犯；WB 实证 PAT-050 机械4+实为独立2次须人工拆解）。
    print("ℹ️ [计数口径 v1.3] 记录块计1（同记录多次提及=1次）· 类比豁免=「（类比）PAT-NNN」· 未标注类比提及计入并在末尾 _UNANNOUNCED 显形 · 扫描根=%s" % learnings)

    if getattr(args, 'migrate_structure', False):
        # 2026-12-06 N-07（B3）：一次性结构迁移（历史混排 INDEX → 标准双段）
        if not index.exists():
            print(f"❌ INDEX 不存在: {index}", file=__import__('sys').stderr)
            _sys.exit(2)
        _t0 = index.read_text(encoding='utf-8')
        _nt, _changed, _note = migrate_structure(_t0)
        print(_note)
        if not _changed:
            _sys.exit(0 if '无需迁移' in _note else 3)
        _bak = index.with_suffix(index.suffix + '.bak-pre-migrate')
        _bak.write_text(_t0, encoding='utf-8')
        index.write_text(_nt, encoding='utf-8')
        print(f"✅ 已迁移: {index}（备份 {_bak.name}）——请再跑一次 --write 重算计数")
        return

    if args.write and index.exists():
        text = index.read_text(encoding='utf-8')
        # 写回走唯一真源 rewrite_index（与 --self-test 同一函数·防双套正则漂移）
        new_text, status = rewrite_index(text, table)
        if status == 'OK':
            # 保留标题行，替换表格内容（标题后空行+表格）
            index.write_text(new_text, encoding='utf-8')
            print(f"✅ INDEX.md 已更新（模式目录表写回）: {index}")
            print(f"   共 {len(pats)} 个 PAT 条目")
        else:
            if status == 'MIXED':
                # N-07：找到六列表头但块内混排错误索引行——替换会毁混排行，⛔不自动写
                print("⚠️ 找到六列模式目录表头，但表格块内混入非六列行（错误索引混排）——"
                      "自动写回会毁混排行，已跳过。", file=__import__('sys').stderr)
                print("   ⇒ 先跑一次性结构迁移：python3 stats.py --learnings-dir <dir> "
                      "--index <INDEX.md> --migrate-structure（带 .bak 备份）",
                      file=__import__('sys').stderr)
            else:
                # 静默降级根治：未找到区块时打印表格到 stdout 供人读，
                # 并以专属退出码 3 显式告知调用方"未写回"（⛔不再 rc=0 骗过对账）
                print(f"⚠️ 未找到「## 模式目录」区块，未写回。输出表格如下：", file=__import__('sys').stderr)
            print(table)
            _sys.exit(3)
    else:
        print(table)

    # 口径 v2 显形：缺归属行的新条目=聚合层看不见，⛔不静默吞（愿景①可观测）
    if _UNANNOUNCED:
        print("\nℹ️ [口径v3] %d 条记录在「PAT 归属」行之外还提到其他编号（若属类比，改写为「（类比）PAT-NNN」即不计数；"
              "当前仍按全文口径计入，⛔不丢账）：" % len(_UNANNOUNCED), file=__import__('sys').stderr)
        for _m in _UNANNOUNCED[:12]:
            print("   · " + _m, file=__import__('sys').stderr)


if __name__ == '__main__':
    main()
