#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""suspend_verdict_gate.py — 悬置区显形判定回填闸 + 月报产出物对账闸（v1.2 · 2026-12-03）

v1.2 变更（2026-12-03）：去向容器集不再硬编码——改由《悬置区.md》§1.6「容器枚举（机读…」行派生，
读不到即 fail-closed 退出（⛔ 静默回退）；去向词判定从全文 `search` 改为**锚定句首**（依据段里的
同名路径/字样不再作证）；RED 文案点名「转<词> 不在容器枚举」。selftest 加 T26/T27（锚定正反例）
与 T28/T29/T30/T31（fail-closed×2、集合等价、文案点名）。
前值 v1.1（2026-12-03）：去向容器词表 `DEST_RX` 补 4 词（派单卡／工程债／设计决策／命题失效），
真源与发布包副本双腿同改；selftest 加 T24 正例／T25 负例钉住"新词放行、造词仍红"。

【为什么有这个文件】
月报 SOP 第1.6步原文要求「扫描所有未闭合条目，逐条判定」，但交付判据是文本自检清单，
无脚本 exit 拦截。实跑后果（2026-12-02 取证）：悬置区 526 个 `显形:` 槽位中 511 个仍含
「待」字、真判定仅 15 条；§1.7 三个月时效窗升级闸历史零触发；9月月报正文声称「已记入
显形台账」而台账该月创建条目仅 2 行且判定日全为 2026-10-26——产出物声明与实内容无对账件。

【两腿判据】
腿A 回填闸：作用域内每条残差的 `显形:` 槽位必须落 R1-R4 码，且码后内容不得是空条件。
腿B 对账闸：该月月报正文凡出现「已记入显形台账 / 本月追加 N 行」类声明，须与显形台账
            该月「显形判定日期」列实际行数对上；对不上即红并点名声明值/实值/文件行号。

【作用域（scope·防上线当天全端瘫痪的关键设计）】
  S1 本月新增条目（毛坯按记录日归月）
  S2 老化超阈条目：状态仍为 悬置(未闭合) 且记录日距今 > --aging-days(默认90)
  ⛔不追溯"历史所有未闭合"——那会让闸上线当天对 487 条存量同时判红，
  存量必须先经 --aging 封顶转 R4，作用域才收敛。顺序=先封顶后接线。

【R 码口径（真源=悬置区.md §1.5 状态机 + §1.7 时效窗）】
  R0 未判定（写侧钩子初始态，⛔终态）
  R1 现能归因 → 转出（须含去向词 + 依据指针）
  R2 条件未具备 → 保留观察（须含具体条件 + 判定日，空条件判红）
  R3 误标 → 当场可归因、本不该入容器（须含 §1.3 指针）
  R4 老化超阈 → 升级课题 + 标 悬置-深层(>3月未闭合)

【退出码（2026-12-04 登记）】
  0 = 合格／1 = 用法错或前置缺失（die 默认）／2 = 判据红（回填未完、对账不符；`--selftest` 未全绿也返 2）
  3 = `--aging` 腿中止（备份哈希与源不一致／A 层封顶声称条数盘上查不到——两处 die 均在 cmd_aging 内）
  4 = --verify-weekly 时周拍清单从未生成（EXIT_NO_LIST，2026-12-04 由「不判红返 0」改判）
      ⚠️ 4 非 0 非 2：消费方（finalize_report Step W／Step 4.6）按"闸异常"拒收收口→自己 exit(7)，
         首拍机器须先跑 --weekly 生成清单——有意取舍，⛔ 用静默放行换首拍顺畅。
      ⛔ 不复用 3：3 已被 cmd_aging 占用，混码＝把"老化腿中止"读成"清单没生成"，两回事。

【纪律】
- 只读默认：不带 --commit 时磁盘零写入（除 --report 指定的输出文件）
- ⛔不做语义归因，机器只管"有没有逐条表过态"和"声明与实内容对不对得上"
- FAIL 分支必带可行动对象（逐条点名残差号），⛔只给计数
- 零命中分支必说出测了什么（口径行），⛔静默返回

用法：
  python3 suspend_verdict_gate.py --month 2026-12 --verify
  python3 suspend_verdict_gate.py --month 2026-12 --generate
  python3 suspend_verdict_gate.py --aging [--commit]     # A层老化封顶（先备份）
  python3 suspend_verdict_gate.py --selftest
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import collections
import datetime
import hashlib
import os
import re
import shutil
import sys

HOME = os.path.expanduser("~")
ZONE = os.path.join(os.path.expanduser("[记忆共享中心]"), "未知未知/悬置区.md")
LEDGER = os.path.join(os.path.expanduser("[记忆共享中心]"), "未知未知/显形台账.md")
MONTHLY_DIR = os.path.join(HOME, "[日记仓库]/1-每日计划/03-月报")
AMBER = os.path.join(os.path.expanduser("[记忆共享中心]"), "记忆琥珀")

ENTRY_RX = re.compile(r"^### 残差#(\d{1,4}) · (\d{4}-\d{2}-\d{2})", re.M)
VERDICT_RX = re.compile(r"^-\s*显形[:：]\s*(.*)$", re.M)
STATUS_RX = re.compile(r"^-\s*状态[:：]\s*(.*)$", re.M)

# 空条件黑名单：这些词写进 R2 等于没判定（本轮要证的缺口②判据）
HOLLOW = ("待月报回看", "待月报", "待回看", "待观察", "待定", "待处理",
          "待下月", "待后续", "待补", "未判定", "R0")
RCODE_RX = re.compile(r"^R([1-4])\b")
# 去向容器词表 v1.1（2026-12-03 加词，真源与包面双腿同改）：补 `派单卡／工程债／设计决策／命题失效`。
# 理由：前三者是盘上真实落点——工程债的机检权威面＝`open_items_scan.py` 只认 frontmatter
#       `type: handoff` 卡＋表头「到期」列（派单卡即其载体），而旧词表没这一格 ⇒ 已有条目的去向
#       为真却恒判 RED（假信号每周复现）。第四项让「R1 转命题失效关闭」类判定无需改写定版条目即可
#       放行（⛔ 为过闸而改动版行＝把落点说错）。
# ⛔ 无脑放宽成"有词就算去向"：排他性由 selftest T25 负例钉住（词表外造词仍须判红）。
# ── 去向容器集＝单一真源派生（R3 批·2026-12-03）────────────────────────────────
# 判据来源：《悬置区.md》§1.6 的「容器枚举（机读…」行。本文件⛔ 保留词表硬编码副本——
#   两本账必漂：v1.1 加词当日真源与包面副本就出现行号分叉；散文里还散落 CORE/SHADOW 等字样
#   （⛔ 扫 §1.6 散文取词，取到的集合≠词表）。
# fail-closed：读不到该行或解析为空 ⇒ 打印查过的位置并 exit 1。⛔ 静默回退旧词表——
#   回退等于埋一个"平时不报错、真源被改坏后自动接管判定"的隐式真源（代理信号冒充判据的同族）。
# 锚定：去向词只认**句首**（`R1 转<容器>` 剥掉引导字 `转` 后的头部），⛔ 全文 search——
#   旧写法实证：`R1 转专卡 依据 …-派单卡.md` 因依据段路径含「派单卡」被判绿（残留路径即作证）。
CONTAINER_ENUM_HOME_REL = "[记忆共享中心]/未知未知/悬置区.md"   # 第二候选：ZONE 被补丁改走时回落权威位置
CONTAINER_ENUM_DISPLAY = CONTAINER_ENUM_HOME_REL + " §1.6"  # 报错/判据文案里的位置名
# 基线词集（11 词，v1.1 加词批的盘上真值）：仅供 selftest 做**集合等价**断言用，
#   ⛔ 运行期判据一律读 §1.6 枚举行（本常量不是判据来源，改词表不需要同步它——需要同步的是 T31）。
#   它存在的意义只有一个：§1.6 被人手改词集时，夹具必须报红，逼一次显式确认（增词＝放宽，删词＝集体转红）。
BASELINE_CONTAINERS = ("SHADOW", "成长箱", "CORE", "立场卡", "认知发现", "误标", "课题",
                       "派单卡", "工程债", "设计决策", "命题失效")
CONTAINER_ENUM_RX = re.compile(r"^>\s*\*\*容器枚举（机读[^）]*）\*\*：(.+?)\s*$", re.M)
_container_cache = {}                              # 按解析到的路径缓存，⛔ 跨 ZONE 重定向串味
# 夹具专用行（⛔ 运行期判据来源——判据一律读 ZONE 的 §1.6 行）。由 BASELINE_CONTAINERS 拼出，
# 让所有临时件（自测种子件 / _tz 夹具）与 §1.6 的**行型**保持同源；行型漂了，夹具就测不到真解析路径。
_ENUM_LINE = "> **容器枚举（机读·单一真源·⛔ 手改词集）**：" + "|".join(BASELINE_CONTAINERS) + "\n"


def container_enum(path=None):
    """读出容器元组（保序）。读不到／解析为空 → 打印查过的位置并退出（fail-closed）。"""
    cands = [path] if path else [ZONE, os.path.join(HOME, CONTAINER_ENUM_HOME_REL)]
    tried = []
    for c in cands:
        if not c or c in [t[0] for t in tried]:
            continue
        try:
            txt = open(c, encoding="utf-8", errors="replace").read()
        except Exception as e:
            tried.append((c, "读失败:%r" % (e,)))
            continue
        m = CONTAINER_ENUM_RX.search(txt)
        if not m:
            tried.append((c, "已读但无枚举行"))
            continue
        words = [w.strip() for w in m.group(1).split("|") if w.strip()]
        if not words:
            tried.append((c, "已读但枚举行解析为空"))
            break
        if path is None:
            _container_cache[c] = tuple(words)
        return tuple(words)
    sys.stderr.write(
        "GATE:FAIL 容器枚举读不到，fail-closed 退出（⛔ 回退硬编码词表）\n"
        "  已查位置：%s\n"
        "  期望行型：^> **容器枚举（机读…）**：<词1>|<词2>|…\n"
        "  修法：恢复《%s》§1.6 该行（增删词＝改判据，须你确认）\n"
        % ("；".join("%s(%s)" % t for t in tried), CONTAINER_ENUM_HOME_REL))
    sys.exit(1)


def enum_cached():
    """运行期容器集（ZONE 变化时由 selftest 显式清缓存）。"""
    return _container_cache.get(ZONE) or container_enum()


def dest_head(rest):
    """R1/R3 的去向头部：取 `依据` 之前、首个空白之前的串，再剥引导字 `转`。"""
    head = re.split(r"\s依据\s|\s", rest.strip(), 1)[0]
    return head[1:] if head.startswith("转") else head


def dest_hit(rest):
    """去向是否锚定句首命中枚举词 → (命中?, 词, 头部原文)。"""
    head = dest_head(rest)
    for c in enum_cached():
        if head.startswith(c):
            return True, c, head
    return False, "", head
POINTER_RX = re.compile(r"(#|:|L\d|§|\.md|日志|台账|卡|见)")

EXIT_OK, EXIT_USAGE, EXIT_VERIFY, EXIT_AGING = 0, 1, 2, 3
# 「清单从未生成」独立码（2026-12-04 第三件）：⛔ 复用 3——3 已属 --aging 的中止语义
#   （:588 备份哈希不一致、:629 封顶未完成），混码会让消费方读不出是哪类故障。
EXIT_NO_LIST = 4


def die(msg, code=EXIT_USAGE):
    sys.stderr.write("GATE:FAIL %s\n" % msg)
    return code


def parse_entries(text):
    """返回 [(num, date, body)]，body=该条目到下一条/下一 ## 之前的原文。"""
    hits = list(ENTRY_RX.finditer(text))
    out = []
    for i, m in enumerate(hits):
        start = m.end()
        nxt = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        seg = text[start:nxt]
        stop = re.search(r"^## ", seg, re.M)
        if stop:
            seg = seg[:stop.start()]
        out.append((m.group(1), m.group(2), seg))
    return out


def verdict_of(body):
    m = VERDICT_RX.search(body)
    return m.group(1).strip() if m else None


def status_of(body):
    m = STATUS_RX.search(body)
    return m.group(1).strip() if m else None


TERMINAL_RX = re.compile(r"(闭合|合并|误标|部分显形|已显形|转出)")


def status_lines(body):
    """全部状态行。实证病：月报回看把终态注记追加在下面、头部旧行从未同步，
    只取第一条会把已判定条目读成未闭合（2026-12-02 A层封顶误判 6 条即此病）。"""
    return [x.strip() for x in STATUS_RX.findall(body)]


def form_state(body):
    """返回 (是否形态脏, 实质是否已判定)。多状态行且含终态注记=实质已判、形态待清。"""
    sts = status_lines(body)
    if len(sts) < 2:
        return False, False
    return True, any(TERMINAL_RX.search(x) and "悬置(未闭合)" not in x for x in sts[1:])


def age_days(date_s, today=None):
    try:
        d = datetime.date.fromisoformat(date_s)
    except ValueError:
        return None
    return ((today or datetime.date.today()) - d).days


LEGACY_DONE_RX = re.compile(r"(已闭合|闭合|已转出|转出|已归因|合并→)")
LEGACY_WAIT_RX = re.compile(r"^[\(\*]*(待|等)")
# 拆桶（2026-12-04 复验第二件）：R 码制度之前的**合法历史写法**——显形槽里已写出落点编号。
#   实测形状（全库 5 条：#029/#057/#065/#066/#077）＝`… → 立场卡#S005` 或 `去向随#056（→立场卡#S808）`，
#   且其**状态行**带 `部分显形`／`合并→`。⛔ 只认显形槽的"部分显形"字样——散文里也会写这个词
#   （#133 496 字、#494 754 字即此类），必须**落点编号 ∧ 状态行语义**两条同真才算历史合法，
#   缺一仍走「无R码」红（否则又是一个恒绿入口）。
LEGACY_SHOWN_RX = re.compile(r"→\s*立场卡#[A-Za-z]{0,3}\d+|去向随#\d{1,4}")
LEGACY_SHOWN_STATE = re.compile(r"部分显形|合并→")
LEGACY_SHOWN_LABEL = "旧式已显形（合法历史）"


def legacy_shown(v, st):
    """判定是否为「R 码制度前已有落点编号」的历史写法（新档，不计红）。"""
    return bool(LEGACY_SHOWN_RX.search(v or "")) and bool(LEGACY_SHOWN_STATE.search(st or ""))


def check_one(num, date_s, body):
    """返回 None=合格，或 (类别, 点名串)。类别即派单动作，⛔含糊红灯。"""
    v = verdict_of(body)
    st = status_of(body) or ""
    if v is None:
        return ("缺显形槽位", "残差#%s · %s · 无 `显形:` 行 → 补槽位" % (num, date_s))
    m = RCODE_RX.match(v)
    if not m:
        # 先判空话：`待月报回看` 这类既像"旧式待判"又是空话，按空话算——
        # 否则占位符会被"已有具体条件"分支洗白，闸退化成形态判据（本轮缺口②的正身）
        if any(h in v for h in HOLLOW):
            return ("占位未判", "残差#%s · %s · 显形=%r → 逐条判 R1-R4" % (num, date_s, v[:60]))
        # R 码之前的历史写法：按语义分三类，每类给不同动作，⛔一律打"无R码"
        if LEGACY_DONE_RX.search(v):
            if "悬置(未闭合)" in st or "悬置未闭合" in st:
                return ("状态-显形矛盾", "残差#%s · %s · 显形=%r 但状态仍 悬置(未闭合) → 改状态或改判定，二选一"
                        % (num, date_s, v[:50]))
            return None
        if LEGACY_WAIT_RX.match(v):
            if not re.search(r"\d{4}-\d{2}-\d{2}", v):
                return ("旧式待判缺复核日", "残差#%s · %s · 显形=%r → 已有具体条件，补复核日期即转 R2"
                        % (num, date_s, v[:50]))
            return None
        if legacy_shown(v, st):
            # 新档「旧式已显形（合法历史）」：⛔ 计入红，也⛔ 改这些历史条目正文
            #   （§1.6 :24 自述"改字段＝历史条目失效"）；由 `cmd_shape` 单独显形条数。
            return None
        return ("无R码", "残差#%s · %s · 显形=%r → 逐条判 R1-R4" % (num, date_s, v[:60]))
    code = m.group(1)
    rest = v[m.end():].strip()
    if code == "2":
        # R2 必须给具体条件：剥掉条件引导词后仍命中黑名单，或短于4字 → 空条件判红
        cond = re.sub(r"^(待|等|需)", "", rest).strip("（）() :：")
        if not cond or len(cond) < 4 or any(h in cond for h in HOLLOW):
            return ("R2空条件", "残差#%s · %s · R2 条件=%r（未说出等什么）"
                    % (num, date_s, rest[:50]))
        if not re.search(r"\d{4}-\d{2}-\d{2}", rest):
            return ("R2缺判定日", "残差#%s · %s · R2 未带复核日期（无日期=无到期，靠自律的先例已证落空）"
                    % (num, date_s))
        return None
    if code in ("1", "3"):
        ok, _word, head = dest_hit(rest)
        if not ok:
            return ("%s缺去向" % code, "残差#%s · %s · R%s 转%r 不在容器枚举（去向词须锚定句首命中，"
                    "词表读自《%s》§1.6 机读枚举行；依据段里的同名字样不再作证）"
                    % (num, date_s, code, head or "(空)", CONTAINER_ENUM_DISPLAY))
        if not POINTER_RX.search(rest):
            return ("%s缺依据" % code, "残差#%s · %s · R%s 未写依据指针（退账举证三件缺一）"
                    % (num, date_s, code))
        return None
    if code == "4":
        st = status_of(body) or ""
        if "悬置-深层" not in (rest + st):
            return ("R4缺深层标记", "残差#%s · %s · R4 未标 悬置-深层(>3月未闭合)" % (num, date_s))
        return None
    return ("未知R码", "残差#%s · %s · R%s" % (num, date_s, code))


def ledger_rows(month):
    """显形台账中「显形判定日期」列落在 month 的行 → [(残差#, 判定日)]。"""
    if not os.path.isfile(LEDGER):
        return []
    out = []
    for ln in open(LEDGER, encoding="utf-8", errors="replace"):
        if not ln.startswith("|") or "残差#" in ln and "日期" in ln:
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 6 or not cells[0].startswith("#"):
            continue
        if cells[4].startswith(month):
            out.append((cells[0], cells[4]))
    return out


def monthly_claims(month):
    """该月月报正文里关于显形台账的声明 → [(文件, 行号, 原文, 抽出的声明行数或None)]。"""
    path = os.path.join(MONTHLY_DIR, "%s-月总结.md" % month)
    if not os.path.isfile(path):
        return []
    claims = []
    for i, ln in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        if "显形台账" not in ln:
            continue
        if not re.search(r"(已记入|追加|记入|写入)", ln):
            continue
        n = re.search(r"追加\s*(\d+)\s*行", ln)
        claims.append((path, i, ln.strip(), int(n.group(1)) if n else None))
    return claims


def reconcile(month):
    """腿B 对账 → (红清单, 口径行)。"""
    actual = len(ledger_rows(month))
    claims = monthly_claims(month)
    reds = []
    for path, ln, text, n in claims:
        if n is None:
            if actual == 0:
                reds.append("声明无行数且台账该月判定行=0 ｜ %s:%d ｜ %s"
                            % (os.path.basename(path), ln, text[:70]))
            continue
        if n != actual:
            reds.append("声明追加 %d 行 ≠ 台账该月判定行 %d ｜ %s:%d ｜ %s"
                        % (n, actual, os.path.basename(path), ln, text[:70]))
    scope = ("对账口径=月报正文含「显形台账」且含记入类动词的行 ↔ 台账「显形判定日期」列前缀 %s 的行数"
             "（实=%d，声明条数=%d）" % (month, actual, len(claims)))
    return reds, scope


ENTITY_RX = re.compile(
    r"([A-Za-z_][A-Za-z0-9_\-]*\.(?:py|md|sh|json|jsonl|html|yaml|plist|js|tsx))"
    r"|(悬置区|显形台账|断言台账|待确认候选|成长箱|知识联邦|安装包|发布库|镜像|软链"
    r"|finalize_report|distill_containers|changelog_guard|open_items_scan|route_unknown_unknown"
    r"|看板|面板|月报|周报|日记|心跳|守卫|钩子|台账|课题|立场卡|概念库|数字分身|童灵)")
IRREVERSIBLE_RX = re.compile(
    r"(发布|上线|装机|泄露|隐私|删除|覆盖|不可逆|健康|睡眠|数据丢失"
    r"|跨端|多端|全端|生产环境|真实用户|对外|公仓|推送)")
COGNITIVE_RX = re.compile(
    r"(为什么|说不清|无法判断|标准|尺度|偏好|决策|优先级|机制|根因|假设|验证|评测"
    r"|判据|定义|边界|归因|认知|盲区|权衡|该不该|值不值|是不是|算不算|够不够)")
TOOLISH_RX = re.compile(
    r"(路径|软链|脚本|命令|参数|版本号|格式|命名|占位|字段|报错|超时|退出码|前缀"
    r"|拼写|漏改|未入册|未登记|口径|符号|缩进|转义|哈希|备份|重跑)")
HIGH_TIERS = ("S1", "S2", "S4")


def entities_of(desc):
    return set(x for tup in ENTITY_RX.findall(desc or "") for x in tup if x)


def build_repeat_index(rows):
    """实体 → (出现次数, 跨月数)。判据源=#S804③「查重复盲区」。"""
    ent = collections.defaultdict(lambda: ([], set()))
    for num, date_s, desc in rows:
        for e in entities_of(desc):
            ent[e][0].append(num)
            ent[e][1].add(date_s[:7])
    return {e: (len(v[0]), len(v[1])) for e, v in ent.items()}


def tier_of(desc, repeat):
    """兼容旧调用点（自测 T17-T19）：返回 (档位, 重复度)。"""
    t, rep, _sig = classify(desc, repeat)
    return t, rep


def classify(desc, repeat):
    """六档分层 + 课题签名。判据全部外置于 AI 自评：
    重复盲区（#S804③）·不可逆性=错过能不能补（#Z1525）·危害量级不按名头（#Z2813）。"""
    desc = desc or ""
    es = entities_of(desc)
    hits = {e: repeat.get(e, (0, 0)) for e in es}
    rep = max([n for n, mo in hits.values() if n >= 3 and mo >= 2] or [0])
    irrev = IRREVERSIBLE_RX.search(desc)
    cog = len(COGNITIVE_RX.findall(desc))
    tool = len(TOOLISH_RX.findall(desc))
    if irrev and (rep >= 3 or cog >= 2):
        t = "S1"
    elif irrev:
        t = "S2"
    elif rep >= 5 or (rep >= 3 and cog > tool):
        t = "S3"
    elif cog >= 3 and tool == 0:
        t = "S4"
    elif tool >= 2:
        t = "S6"
    else:
        t = "S5"
    # 签名优先级：重复实体 > 不可逆词 > 认知词 > 未聚类（⛔把没聚上的冒充一个课题）
    if hits:
        sig = max(hits.items(), key=lambda kv: (kv[1][0], kv[0]))[0]
    elif irrev:
        sig = "不可逆域·" + irrev.group(0)
    elif cog:
        sig = "认知域·" + COGNITIVE_RX.search(desc).group(0)
    else:
        sig = "未聚类"
    return t, rep, sig


def load_open_rows():
    """未闭合且非多状态矛盾条目的 (num, date, desc)——分层与判定的共同输入。"""
    text = open(ZONE, encoding="utf-8", errors="replace").read()
    out = []
    for num, date_s, body in parse_entries(text):
        dirty, judged = form_state(body)
        if judged:
            continue
        st = status_of(body) or ""
        if "悬置(未闭合)" in st or "悬置未闭合" in st:
            dm = re.search(r"^-\s*毛坯描述[:：]\s*(.*)$", body, re.M)
            out.append((num, date_s, dm.group(1).strip() if dm else ""))
    return out


def priority_scan(month):
    rows = load_open_rows()
    repeat = build_repeat_index(rows)
    text = open(ZONE, encoding="utf-8", errors="replace").read()
    verdicts = {n: (verdict_of(b) or "") for n, d, b in parse_entries(text)}
    cur = datetime.date.today().strftime("%Y-%m")
    fresh, aged_high = [], []
    counts = collections.Counter()
    for num, date_s, desc in rows:
        t, rep, sig = classify(desc, repeat)
        counts[t] += 1
        v = verdicts.get(num, "")
        if re.match(r"^R[1-4]\b", v):
            continue  # 已表态
        if t not in HIGH_TIERS:
            continue
        rec = (num, date_s, t, rep, sig, desc[:70])
        if date_s.startswith(month) and month == cur:
            fresh.append(rec)
        else:
            aged_high.append(rec)
    return counts, fresh, aged_high, len(rows)


def cmd_priority(month, write_report):
    counts, fresh, aged_high, total = priority_scan(month)
    print("GATE:PRIORITY 未闭合参与分层 %d 条 ｜ 高优先级档=%s（S1不可逆+反复撞/S2不可逆单次/S4纯认知）"
          % (total, "/".join(HIGH_TIERS)))
    for t in sorted(counts):
        print("  %-3s %4d 条 (%.1f%%)" % (t, counts[t], counts[t] * 100.0 / max(total, 1)))
    print("  本月新增高优先级未判=%d ｜ 存量高优先级未判=%d" % (len(fresh), len(aged_high)))
    if not write_report:
        print("GATE:DRYRUN 未出清单（带 --report <路径> 落明细）")
        return EXIT_OK
    # 按实体聚类成课题：99 条≠99 个课题（#S804③ 重复盲区合并攻）
    groups = collections.defaultdict(list)
    for num, date_s, t, rep, sig, desc in fresh + aged_high:
        groups[sig].append((num, date_s, t))
    ordered = sorted(groups.items(), key=lambda kv: (kv[0] == "未聚类", -len(kv[1])))
    n_real = len([k for k, _ in ordered if k != "未聚类"])
    lines = ["---", "title: 悬置区高优先级未判定课题清单（机械派生·⛔手改）",
             "type: handoff-detail", "date: %s" % datetime.date.today().isoformat(),
             # ⛔ 本串写裸 `脚本中心/记忆蒸馏/…`：relocate 的一级形态族只认带前缀的
             #   `[记忆共享中心]/脚本中心/…`（`_FORMS`＋`_MEM_DIRS` 含 记忆蒸馏），
             #   裸形态不被压平 ⇒ 投影后包面仍是 `脚本中心/记忆蒸馏/…`，而装机落点是
             #   `脚本中心/`（install_scripts.py:10「脚本中心 ← references/scripts 全量」）
             #   ⇒ 端用户照本串回查必扑空（D14b 实证·A8 只扫 *.md 看不见运行期写出的串）。
             "generated_by: [记忆共享中心]/脚本中心/suspend_verdict_gate.py --priority --report",
             "---", "", "# 悬置区高优先级未判定课题清单", "",
             "> 分层判据全部外置：重复盲区（#S804③）·不可逆性=错过能不能补（#Z1525）·危害量级不按名头（#Z2813）。",
             "> 分档口径 S1/S2/S4=高优先级（现在就该有人动）；S3 交议题聚类，S5/S6 交老化腿自动推进。",
             "> **%d 条高优先级未判 → 可聚类课题 %d 个 ＋ 未聚类 %d 条**（签名优先级：重复实体＞不可逆域词＞认知域词；未聚类≠课题，是签名不足，须人工起题）"
             % (len(fresh) + len(aged_high), n_real, len(groups.get("未聚类", []))), "",
             "| 课题签名 | 条数 | 残差#（档·记录日） |", "|:---|:---|:---|"]
    for key, items in ordered:
        cell = "、".join("#%s(%s·%s)" % (n, t, d[5:]) for n, d, t in items[:8])
        if len(items) > 8:
            cell += " …共%d条" % len(items)
        lines.append("| %s | %d | %s |" % (key.replace("|", "｜"), len(items), cell))
    open(write_report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("GATE:REPORT 已落 %s ｜ 高优先级 %d 条 → 课题 %d 个"
          % (write_report, len(fresh) + len(aged_high), len(ordered)))
    return EXIT_OK


def cmd_verify(month, aging_days):
    if not os.path.isfile(ZONE):
        return die("悬置区不存在：%s" % ZONE)
    entries = parse_entries(open(ZONE, encoding="utf-8", errors="replace").read())
    if not entries:
        return die("解析到 0 条残差——仪器没响，不是没电；检查条目标题格式是否仍为 `### 残差#N · YYYY-MM-DD`")
    scope, misses, forms = [], [], []
    cur = datetime.date.today().strftime("%Y-%m")
    for num, date_s, body in entries:
        dirty, judged = form_state(body)
        if dirty:
            forms.append((num, date_s, status_lines(body)))
        if judged:
            continue  # 实质已判定、形态待清：⛔因形态脏把历史矛盾算成未判定而拦当月月报
        st = status_of(body) or ""
        open_state = "悬置(未闭合)" in st or "悬置未闭合" in st
        aged = age_days(date_s)
        # S1 本月新增只在 month==当前月 时纳入：历史月报重跑（如他端补做 v1.1 收口）
        #    不该被当月之后的新闸追溯拦死；漏判的条目由 S2 在 90 天处兜住，⛔永不逃逸。
        is_new = date_s.startswith(month) and (month == cur)
        is_aged = open_state and aged is not None and aged > aging_days
        if not (is_new or is_aged):
            continue
        scope.append((num, date_s, aged))
        bad = check_one(num, date_s, body)
        if bad:
            misses.append(bad)
    for num, date_s, sts in forms:
        print("  GATE:WARN[多状态行矛盾] 残差#%s · %s ｜ 状态行=%s"
              % (num, date_s, [x[:34] for x in sts]))
    if forms:
        print("  GATE:WARN 多状态行矛盾 %d 条（实质已判定·形态待清·不拦收口）" % len(forms))
    reds, rec_scope = reconcile(month)
    print("GATE:SCOPE 作用域 %d 条（本月新增%s ∪ 未闭合且老化>%d天）｜ %s"
          % (len(scope), ("·当前月" if month == cur else "·非当前月不计"), aging_days, rec_scope))
    # 对账腿分硬/软：当前月硬拦（防新假声明），历史月软警告（已发布月报不该被事后上线的闸拦死收口，
    # 但假声明必须显形——按 #C353 追加订正，⛔覆写历史正文）
    hard_reds = reds if month == cur else []
    for r in reds:
        print("  GATE:%s[产出物对账] %s" % ("RED" if month == cur else "WARN", r))
    # 腿C 优先级闸（第7条腿·2026-12-02 童灵D3 自决接线·判据全外置 #S804/#Z1525/#Z2813）
    #   本月新增的高优先级条目未判定 → 硬拦（防"重要的也一并拖到老化"这一新 backlog 形态）
    #   存量高优先级未判 → WARN 点名 + 指向课题清单（⛔接线当天把 99 条历史项砸在月报上）
    pcounts, pfresh, paged, ptotal = priority_scan(month)
    for num, date_s, t, rep, sig, desc in pfresh:
        misses.append(("高优先级未判%s·重复%d" % (t, rep),
                       "残差#%s · %s · %s｜%s → 本月新增即属重要档，须先于收口判定"
                       % (num, date_s, t, desc)))
    if paged:
        print("  GATE:WARN[高优先级存量] %d 条 S1/S2/S4 未判定（不拦收口·认领清单见 --priority --report）"
              % len(paged))
        for num, date_s, t, rep, sig, desc in paged[:5]:
            print("    样本 残差#%s · %s · %s(重复%d)｜%s" % (num, date_s, t, rep, desc[:42]))
    print("GATE:PRIORITY 分层参与 %d 条 ｜ %s ｜ 本月新增高优先级未判=%d ｜ 存量=%d"
          % (ptotal, " ".join("%s:%d" % (k, v) for k, v in sorted(pcounts.items())),
             len(pfresh), len(paged)))
    if misses or hard_reds:
        for tag, who in misses:
            print("  GATE:RED[%s] %s" % (tag, who))
        print("GATE:FAIL 回填不合格 %d 条 / 对账红 %d 处（逐条已点名，⛔不让人回去手数）"
              % (len(misses), len(hard_reds)))
        return EXIT_VERIFY
    if reds:
        print("GATE:OK 历史月对账软警告 %d 处（不拦收口·已点名，待追加订正行）" % len(reds))
    print("GATE:OK 作用域 %d 条已逐条表态（R码+非空条件）；月报声明与台账行数对上（实=%d）"
          % (len(scope), len(ledger_rows(month))))
    return EXIT_OK


def cmd_generate(month):
    entries = parse_entries(open(ZONE, encoding="utf-8", errors="replace").read())
    new = [(n, d, b) for n, d, b in entries if d.startswith(month)]
    if not new:
        print("GATE:GEN 本月（%s）无新增残差，无需回填骨架。口径=按条目记录日归月。" % month)
        return EXIT_OK
    print("# %s 悬置显形判定回填骨架（逐条把 显形: 行改成 R1-R4 后交 --verify）" % month)
    print("# 码表 R1现能归因→转出 | R2条件未具备→待<具体条件>（判定日YYYY-MM-DD） | "
          "R3误标→当场可归因本不该入 | R4老化超阈→升级课题")
    for n, d, b in new:
        print("### 残差#%s · %s" % (n, d))
        desc = re.search(r"^-\s*毛坯描述[:：]\s*(.*)$", b, re.M)
        print("- 毛坯描述: %s" % (desc.group(1).strip()[:80] if desc else "（无描述行）"))
        print("- 显形: R<码> <填>")
        print("")
    print("GATE:GEN 共 %d 条待回填" % len(new))
    return EXIT_OK


def cmd_aging(aging_days, commit):
    text = open(ZONE, encoding="utf-8", errors="replace").read()
    entries = parse_entries(text)
    targets = []
    for num, date_s, body in entries:
        if len(status_lines(body)) > 1:
            continue  # 多状态行条目实质已判或互相矛盾，交人工裁，⛔自动封顶会把它读成未判定
        st = status_of(body) or ""
        if "悬置(未闭合)" not in st and "悬置未闭合" not in st:
            continue
        aged = age_days(date_s)
        if aged is None or aged <= aging_days:
            continue
        v = verdict_of(body) or ""
        if RCODE_RX.match(v):
            continue
        targets.append((num, date_s, aged))
    print("GATE:AGING 老化超阈(>%d天)且未判定 = %d 条 ｜ 最老 %s"
          % (aging_days, len(targets), targets[0][1] if targets else "-"))
    for num, date_s, aged in targets[:5]:
        print("  样本 残差#%s · %s · %d天" % (num, date_s, aged))
    if not commit:
        print("GATE:DRYRUN 未写盘（带 --commit 才动；写前先备份记忆琥珀）")
        return EXIT_OK
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    src_hash = hashlib.sha256(open(ZONE, "rb").read()).hexdigest()[:16]
    bak = os.path.join(AMBER, "悬置区_%s_%s.bak" % (stamp, src_hash[:6]))
    os.makedirs(AMBER, exist_ok=True)
    shutil.copy2(ZONE, bak)
    bak_hash = hashlib.sha256(open(bak, "rb").read()).hexdigest()[:16]
    if src_hash != bak_hash:
        return die("备份哈希与源不一致，中止（铁律-005 原始先备份）", EXIT_AGING)
    today = datetime.date.today().isoformat()
    out, pos, done = [], 0, 0
    done_ids = set()
    for m in ENTRY_RX.finditer(text):
        seg_end = m.end()
        nxt = text.find("\n### 残差#", seg_end)
        nxt2 = text.find("\n## ", seg_end)
        cut = min(x for x in (nxt, nxt2, len(text)) if x != -1)
        body = text[seg_end:cut]
        st = status_of(body) or ""
        aged = age_days(date_s=m.group(2))
        v = verdict_of(body) or ""
        need = (("悬置(未闭合)" in st or "悬置未闭合" in st) and aged and aged > aging_days
                and not RCODE_RX.match(v) and len(status_lines(body)) <= 1)
        if need:
            new_v = "- 显形: R4 悬置-深层(>%d天未闭合) 判定日%s 去向=升级课题（待你/另一端认领）" % (aging_days, today)
            if VERDICT_RX.search(body):
                nb = VERDICT_RX.sub(new_v, body, count=1)
            else:
                # 4 条历史条目根本没有显形行：插入而非替换，⛔让 assert 把整批 abort
                nb = body.rstrip("\n") + "\n" + new_v + "\n"
            nb = STATUS_RX.sub("- 状态: 悬置-深层(>%d天未闭合)" % aging_days, nb, count=1)
            assert nb != body, "残差#%s 未发生任何变更（静默无操作）" % m.group(1)
            out.append(text[pos:seg_end]); out.append(nb); pos = cut; done += 1
            done_ids.add(m.group(1))
    out.append(text[pos:])
    open(ZONE, "w", encoding="utf-8").write("".join(out))
    after = open(ZONE, encoding="utf-8").read()
    # 按条目计数，⛔按出现次数——每条同时改状态行与显形行，出现次数=2×条数会虚高一倍
    deep_ids = {_n for _n, _d, _b in parse_entries(after)
                if "悬置-深层(>%d天未闭合)" % aging_days in (status_of(_b) or "")}
    missing = sorted(done_ids - deep_ids)
    print("GATE:COMMIT 已封顶 %d 条 ｜ 全库 悬置-深层 条目=%d（含历轮）｜ 本次漏落地=%d ｜ 备份=%s(%s)"
          % (done, len(deep_ids), len(missing), os.path.basename(bak), bak_hash))
    # ⚠️ 断言口径（2026-12-03 修·launchd 首跑自捕）：本件回读的是**全库**深层条目数（含历轮已封顶），
    #   旧写法 `n_deep != done` 只在「本批是全库第一批」时成立——首轮 done=81、n_deep=81 恰好相等，
    #   把口径错藏了 3 天，第二次自动跑 done=2／n_deep=77 即报假红（同 内部记录 方法错误：
    #   拿一次相符当验证）。正解＝**集合包含判定**：本次声称封顶的编号必须全部在盘上是深层态。
    if missing:
        return die("本次声称封顶 %d 条，盘上查不到其中 %d 条：%s（落点可疑，见备份文件回滚）"
                   % (done, len(missing), ",".join("#" + x for x in missing[:8])), EXIT_AGING)
    return EXIT_OK


def doctor():
    """宿主实盘体检（v2.2.42 新增·与 selftest 纯夹具分离）：活体 §1.6 容器枚举集。

    存量机升级后缺机读枚举行 ⇒ 这里报 FAIL 并给出迁移步骤，
    ⛔ 不再让 selftest 因宿主档案缺行恒红（单元/体检两件事分开）。
    """
    _live_path = os.path.join(HOME, CONTAINER_ENUM_HOME_REL)
    try:
        _live = tuple(container_enum(path=_live_path))
    except SystemExit:
        print("DOCTOR:FAIL 活体 §1.6 容器枚举行读不到 → %s" % _live_path)
        print("  迁移：在《悬置区.md》§1.6 补入机读行 "
              "`> **容器枚举（机读·单一真源）**：<词1>|<词2>|…`")
        return EXIT_VERIFY
    if _live != BASELINE_CONTAINERS:
        print("DOCTOR:FAIL 活体枚举集漂移 → 实得 %r ｜ 基线 %r" % (_live, BASELINE_CONTAINERS))
        return EXIT_VERIFY
    print("DOCTOR:OK 活体 §1.6 枚举集==基线11词（%s）" % _live_path)
    return EXIT_OK


def selftest():
    """夹具自测：正例必须放行，负例必须逐条点名（含本轮要证的 R2 空条件腿）。"""
    # global 必须先于本函数内对 ZONE/WEEKLY_FILE 的任何赋值（同 run_self_test 的既有坑·本轮预先写死）
    global ZONE, WEEKLY_FILE
    # 自测隔离（v1.2·2026-12-03）：T 组用例走 check_one→dest_hit→enum_cached，枚举派生要读 ZONE。
    #   ZONE 在装机端/作者机不一定可读（本包副本更是安装期占位符）⇒ 容器枚举会 fail-closed，
    #   把整轮自测打断在第一条 R1（连红绿灯都读不到，比报红更坏）。处置：先把 ZONE 指向含
    #   §1.6 枚举行的一次性种子件——测的是"词表可从机读行派生"这一事实；词集是否==基线由 T30
    #   单独断言（源腿读活体悬置区，包面腿读随包模板），⛔ 拿 BASELINE_CONTAINERS 直接喂判据当兜底。
    _orig_zone, _orig_weekly = ZONE, WEEKLY_FILE
    import tempfile as _tf_seed
    ZONE = os.path.join(_tf_seed.mkdtemp(prefix="enum-seed-"), "悬置区.md")
    open(ZONE, "w", encoding="utf-8").write(_ENUM_LINE + "### 残差#0 · 2026-01-01\n")
    tpl = ("### 残差#%s · %s\n- 触发: T5\n- 状态: %s\n- 毛坯描述: 测试样本\n- 显形: %s\n\n")
    today = datetime.date.today()
    fresh = today.isoformat()
    old = (today - datetime.timedelta(days=200)).isoformat()
    cases = [
        ("T1 R2带具体条件放行", tpl % ("1", fresh, "悬置(未闭合)",
         "R2 待外部理论调研（判定日2026-12-30）"), None),
        ("T2 R2空条件判红", tpl % ("2", fresh, "悬置(未闭合)", "R2 待观察"), "R2空条件"),
        ("T3 R2缺复核日判红", tpl % ("3", fresh, "悬置(未闭合)",
         "R2 待知识联邦引擎v2发布"), "R2缺判定日"),
        ("T4 占位符判红", tpl % ("4", fresh, "悬置(未闭合)", "(待月报回看)"), "占位未判"),
        ("T5 R1缺依据判红", tpl % ("5", fresh, "悬置(未闭合)", "R1 转成长箱"), "1缺依据"),
        ("T6 R1齐件放行", tpl % ("6", fresh, "悬置(未闭合)",
         "R1 转成长箱 依据系统日志2026-12-02 L88"), None),
        ("T7 R4缺深层标记判红", tpl % ("7", old, "悬置(未闭合)", "R4 升级课题"), "R4缺深层标记"),
        ("T8 R4带深层标记放行", tpl % ("8", old, "悬置-深层(>90天未闭合)",
         "R4 悬置-深层(>90天未闭合)"), None),
        ("T9 缺显形行判红", "### 残差#9 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: x\n\n" % fresh,
         "缺显形槽位"),
        ("T10 旧式已闭合且状态已改→放行",
         tpl % ("10", fresh, "已闭合(2026-08-12·皮叔拍板统一)", "2026-09-03 已闭合·根因已定位"), None),
        ("T11 旧式已闭合但状态仍悬置→矛盾红",
         tpl % ("11", fresh, "悬置(未闭合)", "**已闭合（2026-09-03）** 反哺落地"), "状态-显形矛盾"),
        ("T12 旧式待判有具体条件缺日期→补日期红",
         tpl % ("12", fresh, "悬置(未闭合)", "(待外部理论调研:认知机制)"), "旧式待判缺复核日"),
        ("T13 旧式待判有具体条件带日期→放行",
         tpl % ("13", fresh, "悬置(未闭合)", "待外部理论调研（2026-12-30 复看）"), None),
        # 写侧钩子 build_entry 的出厂默认态必须判红：否则件4 只是把旧占位符换了个名字
        ("T14 写侧R0出厂态判红",
         tpl % ("14", fresh, "悬置(未闭合)", "R0 (未判定·待月报1.6逐条表态)"), "占位未判"),
        # v1.1 去向词表双腿自证（2026-12-03）：T24 证新容器词放行，T25 是**重点负例**——
        #   加词不等于开闸：词表外的造词即便带齐依据指针，仍须判「缺去向」，否则第 166 行退化成"写没写词"的形式检查。
        #   编号避开既有 T15/T16（form_state 组已占·首版误撞号后改）。
        ("T24 新容器词派单卡且依据齐→放行",
         tpl % ("24", fresh, "悬置(未闭合)", "R1 转派单卡 依据系统日志2026-12-03 L88"), None),
        ("T25 词表外造词且依据齐→仍缺去向红",
         tpl % ("25", fresh, "悬置(未闭合)", "R1 转随便起的容器名 依据系统日志2026-12-03 L88"), "1缺去向"),
        # R3 批（2026-12-03）：锚定句首后，依据段里的枚举词**不再作证**——T26 就是验收上轮实测到的漏口
        #   （旧 `DEST_RX.search(rest)` 下这条判绿，因为路径里含「派单卡」），现须判红。
        ("T26 假容器但依据段含同名字→红（路径不再替去向作证）",
         tpl % ("26", fresh, "悬置(未闭合)",
                "R1 转假容器ZZZ 依据 AI学习库/立场卡#S001.md L1"), "1缺去向"),
        ("T27 真容器在句首且依据齐→放行（锚定不误伤正例）",
         tpl % ("27", fresh, "悬置(未闭合)",
                "R1 转成长箱 依据 AI学习库/立场卡#S001.md L1"), None),
        # 拆桶批（2026-12-04 复验第二件）：R 码制度前的合法历史写法转新档，⛔ 不再计红。
        #   T33/T34/T35 是**重点反例**——只认一半就绿＝恒绿入口（散文里也会写"部分显形"，实测 #133/#494）。
        ("T32 旧式已显形（落点编号∧状态部分显形）→新档放行",
         tpl % ("32", fresh, "部分显形(2026-08-14 你复核)",
                "已提炼为通用洞察，具体去向 → 立场卡#S005"), None),
        ("T33 反例·状态写部分显形但显形无落点编号→无R码仍红",
         tpl % ("33", fresh, "部分显形(2026-08-14 你复核)",
                "已提炼为通用洞察，观察记录尚未指向任何容器"), "无R码"),
        ("T34 反例·显形有落点编号但状态仍悬置(未闭合)→无R码仍红",
         tpl % ("34", fresh, "悬置(未闭合)",
                "长期观察，具体去向 → 立场卡#S005"), "无R码"),
        ("T35 反例·长散文占槽（无R码无落点）→无R码仍红",
         tpl % ("35", fresh, "悬置(未闭合)",
                "本地与云端两侧同时挂账但当日无法归因，现象冻结在这里："
                "同一份配置在两台机器上表现不一致，重复出现三次仍找不到共同前提"), "无R码"),
    ]
    ok = 0
    for name, body, expect in cases:
        m = ENTRY_RX.search(body)
        num, date_s = m.group(1), m.group(2)
        res = check_one(num, date_s, body[m.end():])
        tag = res[0] if res else None
        if tag == expect:
            ok += 1
            print("T OK   %s → %s" % (name, tag or "放行"))
        else:
            print("T FAIL %s → 期望 %s 实得 %s（%s）"
                  % (name, expect or "放行", tag, (res[1] if res else "")))
    total = len(cases)
    # ── 容器枚举单一真源自证（R3 批·2026-12-03）：fail-closed 两条＋集合等价一条＋文案点名一条 ──
    import io as _io, contextlib as _cl, tempfile as _tf_enum
    _enum_dir = _tf_enum.mkdtemp(prefix="enum-st-")

    def _enum_case(tag, content, want_exit, want_in_stderr=""):
        nonlocal ok, total
        total += 1
        _p = os.path.join(_enum_dir, tag[:6] + ".md")
        open(_p, "w", encoding="utf-8").write(content)
        _buf = _io.StringIO()
        _got = False
        try:
            with _cl.redirect_stderr(_buf):
                container_enum(path=_p)
        except SystemExit:
            _got = True
        if _got == want_exit and (not want_in_stderr or want_in_stderr in _buf.getvalue()):
            ok += 1
            print("T OK   %s → %s" % (tag, "fail-closed 退出并打印查过的位置" if _got else "正常读出词表"))
        else:
            print("T FAIL %s → 期望exit=%s 实得exit=%s ｜ stderr=%r"
                  % (tag, want_exit, _got, _buf.getvalue()[:110]))

    _enum_case("T28 枚举行被删→fail-closed",
               "### 残差#1 · 2026-12-01\n- 显形: R1 转成长箱 依据日志L1\n", True, "已查位置")
    _enum_case("T29 枚举行置空→fail-closed",
               "> **容器枚举（机读·单一真源）**：\n\n### 残差#1 · 2026-12-01\n", True, "已查位置")
    # 集合等价：**活体**《悬置区.md》§1.6 读出的词集必须逐位等于基线 11 词；不等即报红（＝本次交付不被证明），
    #   这是"⛔ 顺手加词/删词"的机械哨兵——改词必须同时改 BASELINE_CONTAINERS 并留你的确认。
    #   ⛔ 读 ZONE——那已是上面的种子件（自证循环）；此处显式指回权威位置，且 fail-closed 须计入红项而非打断自测。
    # v2.2.42根治(#9)：selftest 纯夹具，活体档案检查移入 --doctor。
    #   原 T30 读真实悬置区 → 存量机缺机读枚举行 ⇒ selftest 恒红（49/50），
    #   把"单元测试"和"宿主实盘体检"混在一起。夹具侧只验"种子件可派生出基线词集"。
    total += 1
    try:
        _fixture_enum = tuple(container_enum(path=ZONE))  # ZONE 已被重定向到种子件
    except SystemExit:
        _fixture_enum = None
    if _fixture_enum == BASELINE_CONTAINERS:
        ok += 1
        print("T OK   T30 夹具 §1.6 枚举集==基线11词（种子件·词数 %d）" % len(_fixture_enum))
    else:
        print("T FAIL T30 夹具枚举集漂移 → 实得 %r ｜ 基线 %r"
              % (_fixture_enum, BASELINE_CONTAINERS))
    # 文案点名：红项必须写出「不在容器枚举」与被拒头部，第三者才能核对口径（⛔ 只回一句"未写去向容器"）
    total += 1
    _bad = check_one("900", fresh, "- 状态: 悬置(未闭合)\n- 显形: R1 转专卡 依据 台账L1")
    if _bad and "不在容器枚举" in _bad[1] and "专卡" in _bad[1]:
        ok += 1
        print("T OK   T31 RED 文案点名被拒去向 → %s" % _bad[1][:74])
    else:
        print("T FAIL T31 文案未点名 → %r" % (_bad,))
    # 腿C 分层判据自测：判据必须可复算，且"重要"由外部标准决定而非 AI 自评
    fake_repeat = {"finalize_report.py": (9, 3)}
    tier_cases = [
        ("T17 不可逆+跨端+重复→S1",
         tier_of("跨端发布前该判据未验证，finalize_report.py 的退出码语义可能全端不一致",
                 fake_repeat)[0], "S1"),
        ("T18 工具口径类不进高优先档",
         tier_of("finalize_report.py 的路径口径与软链前缀写法不一致，需统一命名",
                 fake_repeat)[0] in HIGH_TIERS, False),
        ("T19 无信号句不进高优先档",
         tier_of("今天随手记一句", {})[0] in HIGH_TIERS, False),
        ("T20 已表态(R码)条目不进未判清单",
         bool(re.match(r"^R[1-4]\b", "R2 待外部调研（判定日2026-12-30）")), True),
    ]
    for name, got, want in tier_cases:
        total += 1
        if got == want:
            ok += 1
            print("T OK   %s → %s" % (name, got))
        else:
            print("T FAIL %s → 期望 %s 实得 %s" % (name, want, got))
    # 多状态行防线（2026-12-02 A层封顶误判 6 条的直接回归钉）：
    # 首行悬置(未闭合) + 次行终态 ⇒ 实质已判、形态待清，⛔进 aging 目标、⛔进 verify 作用域
    multi = ("### 残差#99 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: x\n"
             "- 状态: 重复合并→#035（2026-08-01月报回看）\n- 显形: (待月报回看)\n\n" % fresh)
    dirty, judged = form_state(multi)
    single = ("### 残差#98 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: x\n- 显形: (待月报回看)\n\n" % fresh)
    d2, j2 = form_state(single)
    ok += 0
    if dirty and judged:
        ok += 1
        total += 1
        print("T OK   T15 多状态行含终态→实质已判形态脏 → (%s,%s)" % (dirty, judged))
    else:
        total += 1
        print("T FAIL T15 多状态行防线未生效 → (%s,%s)＝A层误判会复发" % (dirty, judged))
        ok = ok
    if (not d2) and (not j2):
        ok += 1
        total += 1
        print("T OK   T16 单状态行未闭合→不误判为已判 → (%s,%s)" % (d2, j2))
    else:
        total += 1
        print("T FAIL T16 单状态行被误判脏 → (%s,%s)" % (d2, j2))
    # 腿D 形态闸自测（2026-12-02）：真盘报「0 截断 0 缺字段」之前，先证明仪器能响。
    dirty_shape = ("### 残差#61 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: x\n"
                   "## 三、被动诱捕状态\n- 显形: R1 转成长箱 依据日志L1\n\n"
                   "### 残差#62 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: y\n- 显形: R0 (未判定)\n\n"
                   % (fresh, fresh))
    r61, m61, t61 = shape_audit(dirty_shape)
    if [x[0] for x in r61] == ["61"]:
        ok += 1
        total += 1
        print("T OK   T21 体内 `^## ` →点名残差#61（截断行号 %s）" % r61[0][2])
    else:
        total += 1
        print("T FAIL T21 截断未被逮到 → reds=%s ＝十六条旧病会静默复发" % r61)
    # 截断条目的显形行在被截段内：parse_entries 读不到、shape_audit 读得到（本件的立件理由）
    if r61 and "- 显形" in dirty_shape.split("### 残差#61")[1].split("### 残差#62")[0]:
        ok += 1
        total += 1
        print("T OK   T22 被截字段仍在原文内 → 证「显形缺失」读数确由截断伪造（非真未表态）")
    else:
        total += 1
        print("T FAIL T22 原文里找不到被截的显形行 → 立件前提不成立，须重判")
    clean_shape = ("### 残差#63 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: z\n"
                   "- 显形: R2 待外部调研（判定日2026-12-30）\n\n" % fresh)
    r63, m63, _ = shape_audit(clean_shape)
    nofield = "### 残差#64 · %s\n- 状态: 悬置(未闭合)\n- 毛坯描述: w\n\n" % fresh
    r64, m64, _ = shape_audit(nofield)
    if (not r63) and (not m63) and [x[0] for x in m64] == ["64"]:
        ok += 1
        total += 1
        print("T OK   T23 干净样例零红 ＋ 缺显形行单例点名 → 仪器非常红也非恒绿")
    else:
        total += 1
        print("T FAIL T23 形态腿判据失真 → clean=%s/%s miss64=%s" % (r63, m63, m64))
    # ── 腿E 周拍闸自证（2026-12-03）：真盘已跑过生成与核对，此处只证「能响」与「不误响」──
    import tempfile
    _td = tempfile.mkdtemp(prefix="weekly-st-")
    _tz, _tw = os.path.join(_td, "悬置区.md"), os.path.join(_td, "清单.md")
    _j = ("\n- 触发: T5\n- 状态: 悬置(未闭合)\n- 毛坯描述: finalize_report.py 的路径口径与软链前缀"
          "不一致，跨端复发三次\n- 显形: R1 转成长箱 依据系统日志2026-12-03 L12\n\n")
    _u = ("\n- 触发: T5\n- 状态: 悬置(未闭合)\n- 毛坯描述: 跨端发布前该判据未验证，finalize_report.py "
          "退出码语义可能全端不一致\n- 显形: (待月报回看)\n\n")
    open(_tz, "w", encoding="utf-8").write(_ENUM_LINE +
                                           "### 残差#901 · 2026-10-01" + _j +
                                           "### 残差#902 · 2026-10-02" + _u +
                                           "### 残差#903 · 2026-10-03" + _u)
    # 夹具状态格与产品侧同形（⬜ U+2B1C）：`_hdr` 下面几条夹具写的就是产品生成的清单形状，
    #   写 `☐` 会让夹具与产品不同形——消费者 `open_items_scan.py:386 OPEN_STATE` 只认 ⬜。
    _hdr = "| 编号 | 日期 | 档位 | 重复数 | 签名实体 | 到期 | 状态 |\n|:--|:--|:--|:--|:--|:--|:--|\n"
    _keep_zone, _keep_weekly = ZONE, WEEKLY_FILE
    w_cases = []
    try:
        ZONE, WEEKLY_FILE = _tz, _tw
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 902 | 2026-10-02 | S1 | 3 | 脚本 | 2026-12-10 | ⬜ |\n"
                                               "| 903 | 2026-10-03 | S1 | 3 | 脚本 | 2026-12-10 | ⬜ |\n")
        w_cases.append(("W1 清单两条未表态→rc=%d 显形（周配额未走完）" % EXIT_WEEKLY,
                       cmd_weekly("2026-12", True) == EXIT_WEEKLY))
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 901 | 2026-10-01 | S1 | 3 | 脚本 | 2026-12-10 | ☑ |\n")
        w_cases.append(("W2 负例·R1 依据齐的已表态条目→rc=0 不误响",
                        cmd_weekly("2026-12", True) == EXIT_OK))
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 999 | 2026-10-09 | S1 | 3 | 幽灵 | 2026-12-10 | ⬜ |\n")
        w_cases.append(("W3 负例·清单编号在悬置区查不到→rc 红并点名回指落点",
                        cmd_weekly("2026-12", True) == EXIT_WEEKLY))
        _picked, _denom, _cnt = weekly_pick("2026-12")
        w_cases.append(("W4 真盘选条受配额上限约束（≤%d）" % WEEKLY_CAP, len(_picked) <= WEEKLY_CAP))
        # W5-W7：月拍欠账同表显形／复验／清账（2026-12-03·证「在册 0」是数据干净非仪器不响）
        _tc = os.path.join(_td, "蒸馏中心.md")
        open(_tc, "w", encoding="utf-8").write(
            "## 2026-11\n\n| 执行日期 | 蒸馏类型 | 状态 | 执行摘要 | 预期下次 |\n"
            "|:-------:|---------|:---:|---------|:-------:|\n"
            "| 2026-11-03 | 🔍 资产体检 | ✅ | 上轮 | 2026-12-10 |\n\n"
            "<!-- DISTILLATION-TODO:START -->\n\n| 🔍 资产体检 | 2026-12-10 | 🟢今天到期 | x |\n\n"
            "<!-- DISTILLATION-TODO:END -->\n")
        os.environ["DOENGLINGZ_CENTER"] = _tc
        os.environ["DOENGLINGZ_TODAY"] = "2026-12-11"
        _md = moon_due()
        w_cases.append(("W5 月拍到期未落账→moon_due 逮到（在册 0 属数据干净非不响）",
                        bool(_md) and any("资产体检" in k for k in _md)))
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 901 | 2026-10-01 | S1 | 3 | 脚本 | 2026-12-10 | ☑ |\n"
                                               "\n### 月拍欠账\n\n- 🔍 资产体检 ｜ 预期 2026-12-10 已过 1 天 ｜ 触发词「x」\n")
        w_cases.append(("W6 悬置已表态但月拍仍欠→rc 红（月拍⛔ 被悬置绿顶掉）",
                        cmd_weekly("2026-12", True) == EXIT_WEEKLY))
        open(_tc, "w", encoding="utf-8").write(
            "## 2026-12\n\n| 执行日期 | 蒸馏类型 | 状态 | 执行摘要 | 预期下次 |\n"
            "|:-------:|---------|:---:|---------|:-------:|\n"
            "| 2026-12-11 | 🔍 资产体检 | ✅ | 补跑 | 2027-01-01 |\n")
        w_cases.append(("W7 负例·月拍补账后同表不再红（欠账有清账路径）",
                        cmd_weekly("2026-12", True) == EXIT_OK))
        # W8：跨批结转——上批未表态条目必须留在新清单里（⛔ 整表覆写把欠账挤没）
        open(_tz, "w", encoding="utf-8").write(_ENUM_LINE +
                                               "### 残差#901 · 2026-10-01" + _j +
                                               "### 残差#902 · 2026-10-02" +
                                               _u.replace("finalize_report.py", "守卫配置文件路径口径与软链前缀不一致，跨端复发"))
        os.environ.pop("DOENGLINGZ_CENTER", None)
        os.environ["DOENGLINGZ_TODAY"] = "2026-12-11"
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 902 | 2026-10-02 | S1 | 3 | 脚本 | 2026-12-10 | ⬜ |\n")
        cmd_weekly("2026-12", False)
        _after = open(_tw, encoding="utf-8").read()
        w_cases.append(("W8 上批未表态 902 在新清单中仍存在（结转生效）",
                        "| 902 |" in _after))
        # W9-W12：结转上限夹具（2026-12-04 第一件·WEEKLY_CARRY_CAP=6）
        # carry=3/6/12/0 四例——重点是延后条必须显形：DEFER 行真列出被延后编号，⛔ 静默消失
        def _carry_case(n_open, n_carry):
            open(_tz, "w", encoding="utf-8").write(_ENUM_LINE + "".join(
                "### 残差#%d · 2026-08-%02d\n- 触发: T5\n- 状态: 悬置(未闭合)\n"
                "- 毛坯描述: 跨端发布前该判据未验证，carryprobe_%d.py 的退出码语义可能全端不一致\n"
                "- 显形: (待月报回看)\n\n" % (700 + i, (i % 28) + 1, 700 + i)
                for i in range(n_open)))
            open(_tw, "w", encoding="utf-8").write(_hdr + "".join(
                "| %d | 2026-08-01 | S1 | 0 | 脚本 | 2026-12-10 | ⬜ |\n" % (700 + i)
                for i in range(n_carry)))
            _b = _io.StringIO()
            with _cl.redirect_stdout(_b):
                cmd_weekly("2026-12", False)
            _o = _b.getvalue()
            _m = re.search(r"WEEKLY:CARRY 上批未表态 (\d+) 条，本拍结转 (\d+) 条", _o)
            _d = re.search(r"WEEKLY:CARRY-DEFER 上批未表态 \d+ 条，本拍结转 (\d+)，延后 (\d+)＝([^\n]+)", _o)
            _ids = [int(x) for x in re.findall(r"^\| (\d+) \|", open(_tw, encoding="utf-8").read(), re.M)]
            for _ln in _o.splitlines():
                if _ln.startswith("WEEKLY:CARRY"):
                    print("   ⊳ carry=%d 例原样输出：%s" % (n_carry, _ln))
            return (_m and int(_m.group(2)) or 0), (_d and int(_d.group(2)) or 0), \
                   set(int(x[1:]) for x in _d.group(3).split(",")) if _d else set(), set(_ids)
        _c3 = _carry_case(12, 3)
        w_cases.append(("W9 carry=3→结转3＋新选9（未触顶·⛔无DEFER行）",
                        _c3[0] == 3 and _c3[1] == 0 and len(_c3[3]) == WEEKLY_CAP))
        _c6 = _carry_case(12, 6)
        w_cases.append(("W10 carry=6→边界值全进＋新选6（⛔无DEFER行）",
                        _c6[0] == WEEKLY_CARRY_CAP and _c6[1] == 0 and len(_c6[3]) == WEEKLY_CAP))
        _c12 = _carry_case(12, 12)
        w_cases.append(("W11 carry=12→结转封顶%d＋DEFER 行真列出被截掉的 %d 个编号（⛔ 静默消失）＋清单仍占满%d席"
                        % (WEEKLY_CARRY_CAP, WEEKLY_CARRY_CAP, WEEKLY_CAP),
                        _c12[0] == WEEKLY_CARRY_CAP and _c12[1] == WEEKLY_CARRY_CAP
                        and _c12[2] == set(range(706, 712)) and len(_c12[3]) == WEEKLY_CAP))
        _c0 = _carry_case(12, 0)
        w_cases.append(("W12 carry=0→新选12（现行回归·上限件不影响零结转）",
                        _c0[0] == 0 and _c0[1] == 0 and len(_c0[3]) == WEEKLY_CAP))
        # W13-W14：拆桶后 verify 腿必须与 shape 腿同尺（第二件随动）——
        #   旧式合法历史条目不再计红（但须显形为 WEEKLY:LEGACY 行），散文占槽条目仍计红。
        open(_tz, "w", encoding="utf-8").write(_ENUM_LINE +
            "### 残差#910 · 2026-08-05\n- 触发: T5\n- 状态: 部分显形(2026-08-14 你复核)\n"
            "- 毛坯描述: 跨端发布前该判据未验证，legprobe.py 的退出码语义可能全端不一致\n"
            "- 显形: 已提炼为通用洞察，具体去向 → 立场卡#S005\n\n"
            "### 残差#911 · 2026-08-06\n- 触发: T5\n- 状态: 悬置(未闭合)\n"
            "- 毛坯描述: 两台机器上同一份配置表现不一致，当日无法归因\n"
            "- 显形: 现象冻结在这里，重复出现三次仍找不到共同前提，本地与云端两侧同时挂账\n\n")
        os.environ["DOENGLINGZ_CENTER"] = _tc      # 月拍腿置成无欠账，rc 只反映悬置判定
        os.environ["DOENGLINGZ_TODAY"] = "2026-12-11"
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 910 | 2026-08-05 | S1 | 0 | 脚本 | 2026-12-10 | ⬜ |\n")
        _b13 = _io.StringIO()
        with _cl.redirect_stdout(_b13):
            _rc13 = cmd_weekly("2026-12", True)
        _o13 = _b13.getvalue()
        w_cases.append(("W13 旧式合法历史条目在清单中→rc=0 且出 WEEKLY:LEGACY 行（不计红也不静默）",
                        _rc13 == EXIT_OK and "WEEKLY:LEGACY 其中 1 条" in _o13
                        and "#910" in _o13 and "WEEKLY:RED" not in _o13))
        print("   ⊳ W13 场景 rc=%d ｜ %s" % (_rc13, [x for x in _o13.splitlines()
                                                    if x.startswith("WEEKLY:")]))
        open(_tw, "w", encoding="utf-8").write(_hdr + "| 911 | 2026-08-06 | S1 | 0 | 脚本 | 2026-12-10 | ⬜ |\n")
        _b14 = _io.StringIO()
        with _cl.redirect_stdout(_b14):
            _rc14 = cmd_weekly("2026-12", True)
        _o14 = _b14.getvalue()
        w_cases.append(("W14 反例·散文占槽条目在清单中→rc=%d 仍点名逐条判 R1-R4（未被拆桶洗白）" % EXIT_WEEKLY,
                        _rc14 == EXIT_WEEKLY and "#911" in _o14 and "逐条判 R1-R4" in _o14
                        and "WEEKLY:LEGACY" not in _o14))
        print("   ⊳ W14 场景 rc=%d ｜ %s" % (_rc14, [x for x in _o14.splitlines()
                                                    if x.startswith("WEEKLY:")]))
        # W15：清单不在位 → 独立非零码（第三件·⛔ 返 0 当通过）
        _tw_missing = os.path.join(_td, "悬置周拍-无此清单.md")
        WEEKLY_FILE = _tw_missing
        _b15 = _io.StringIO()
        with _cl.redirect_stderr(_b15):
            _rc15 = cmd_weekly("2026-12", True)
        _e15 = _b15.getvalue()
        w_cases.append(("W15 清单不在位→rc=%d（非 0 非 2）且文案给出位置与两步命令" % EXIT_NO_LIST,
                        _rc15 == EXIT_NO_LIST and "周拍清单从未生成" in _e15
                        and "--weekly" in _e15 and _tw_missing in _e15))
        print("   ⊳ W15 场景 rc=%d ｜ stderr 首行 %r" % (_rc15, _e15.splitlines()[:1]))
    finally:
        ZONE, WEEKLY_FILE = _keep_zone, _keep_weekly
        for _k in ("DOENGLINGZ_CENTER", "DOENGLINGZ_TODAY"):
            os.environ.pop(_k, None)
    for _name, _hit in w_cases:
        total += 1
        if _hit:
            ok += 1
        print("T %s 腿E %s" % ("OK  " if _hit else "FAIL", _name))
    ZONE, WEEKLY_FILE = _orig_zone, _orig_weekly   # 还原开头的种子重定向（⛔ 把临时件留给后续调用者）
    print("SELFTEST:%s %d/%d" % ("OK" if ok == total else "FAIL", ok, total))
    return EXIT_OK if ok == total else EXIT_VERIFY


def shape_audit(text):
    """纯函数：返回 (截断红集, 缺显形行红集, 条目总数)。⛔不读盘——夹具可在内存构造。"""
    hits = list(ENTRY_RX.finditer(text))
    reds, miss = [], []
    for i, m in enumerate(hits):
        start = m.end()
        nxt = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        full = text[start:nxt]          # ⛔用原文，不用 parse_entries 的截断段
        num, d = m.group(1), m.group(2)
        bad = [j + 1 for j, ln in enumerate(full.splitlines())
               if re.match(r"^## ", ln)]
        if bad:
            reds.append((num, d, bad))
        if not re.search(r"^-\s*显形[:：]", full, re.M):
            miss.append((num, d))
    return reds, miss, len(hits)


def cmd_shape():
    """腿D 形态契约闸（2026-12-02 立）：条目体内混入 `^## ` 二级标题 → 逐条点名。

    病形实证（本会话 12-02）：16 条同病曾使三口径互斥（严格 426／grep 427／台账 433），
    修完格式收敛为 428／438。机制＝parse_entries 在 `^## ` 处主动截断 body（见 83 行），
    而被截掉的段落里往往正是 `- 显形:` 行 ⇒ **条目「看着没表态」其实是「表态被截在体外」**。
    这是读写不同源型的第三支：写侧格式越界，读侧按界切分后把**格式问题报成语义缺失**，
    判据再据此把执行者判红——与同日 L7-3「台账有行读侧看不见」、月拍「0 项仍逾期」同根。

    ⛔执法位为什么在判据侧不在写侧：截断来自 AI 手动 Write 照抄（route_unknown_unknown
    的 sanitize_blind 只覆盖钩子路轮；且 build_entry 已把续行缩进 2 空格，`  ## ` 不触发
    `^## `），在写侧猜着堵必漏。放这里则谁写都跑不掉。
    """
    reds, miss, total = shape_audit(open(ZONE, encoding="utf-8").read())
    print("SHAPE:SCOPE 条目 %d ｜ 体内混入 `^## ` %d 条 ｜ 原文缺显形行 %d 条（基准 %s）"
          % (total, len(reds), len(miss), os.path.basename(ZONE)))
    # 拆桶显形（2026-12-04 第二件）：把「无R码」里的两类相反事实分开报数——
    #   旧式已显形（有落点编号·合法历史，不计红）vs 散文占槽（无落点编号，仍红）。
    _legacy, _prose = [], []
    for num, date_s, body in parse_entries(open(ZONE, encoding="utf-8", errors="replace").read()):
        _v = (verdict_of(body) or "").strip()
        if re.match(r"^R[1-4]\b", _v) or any(h in _v for h in HOLLOW):
            continue
        # 与 check_one 同序（2026-12-04）：`已归因/闭合/转出`、`待…（带日期）` 两类由**更早的既有分支**
        #   放行，不属本次新档——否则本行会把 12-03 之前就被放行的条目也算进「新档 5 条」，
        #   读数与红项净减对不上（#056 实证：显形含"已归因"，基线即绿）。
        if LEGACY_DONE_RX.search(_v) or LEGACY_WAIT_RX.match(_v):
            continue
        if legacy_shown(_v, status_of(body) or ""):
            _legacy.append(num)
        else:
            _prose.append((num, len(_v)))
    print("SHAPE:LEGACY %s %d 条（%s）｜ 无R码-散文占槽 %d 条（%s）"
          % (LEGACY_SHOWN_LABEL, len(_legacy), ",".join("#" + x for x in _legacy[:8]) or "无",
             len(_prose), ",".join("#%s(%d字)" % (n, L) for n, L in _prose[:6]) or "无"))
    for num, d, lns in reds:
        print("SHAPE:RED 残差#%s（%s）体内出现二级标题行 相对行号 %s ⇒ 读侧被截断，"
              "须降级为 `#### `（同 12-02 十六条修法）" % (num, d, lns[:6]))
    for num, d in miss:
        print("SHAPE:RED 残差#%s（%s）全文无 `- 显形:` 字段 ⇒ 出厂槽位缺失，补 R0" % (num, d))
    if reds or miss:
        print("SHAPE:VERDICT 🔴 形态违 %d 条（截断 %d ＋ 缺字段 %d）——"
              "⛔在补齐前 --verify 的「未表态」读数不可采信" % (len(reds) + len(miss), len(reds), len(miss)))
        return EXIT_VERIFY
    print("SHAPE:VERDICT ✅ 条目形态干净（无截断、显形字段齐）")
    return EXIT_OK


# ───────────── 腿E 周拍推进闸（2026-12-03 新增·皮叔问「未知未知的机制能不能确保按时间进度推进」）
# 病根（同日实盘）：未闭合 430 条中未判定（R0/占位/空）**421 条**，其中高优先档 S1+S2+S4=92 条。
#   而现有全部执法位都在**月拍**（finalize_report Step4.6 exit 5）⇒ 推进寄生在「这个月有人跑月报」
#   这个偶发动作上。实证：显形台账按月判定数 2026-09＝**0 行**、2026-11＝**0 行**（7月4/8月7/10月8/12月8），
#   即"月度蒸馏会把当月未知未知解决"这个假设从来没成立过。按 12 月速率 8 条/月清 421 条要 52 周。
# 与本件另四腿的分工：腿A 只管「当月新增 ∪ 老化超阈」的**表态质量**（月度），腿E 管**推进速率**（周度）；
#   ⛔ 把周配额定成「421/13＝33 条/周」——那是要人一周花数小时凑数，靠自律的配额必落空
#   （立场卡 #P2611 实证：8 月靠排序的决策兑现 4/5、靠自律的 11 月结转 0/4）。
#   故拆两条通道：**机器自判**（>90 天未判 → --aging --commit 升 R4 转课题，零人工，挂 launchd）
#   ＋ **人工小额**（每周高优先 ≤12 条，S1 重复实体优先），后者不足由前者兜底，绝不靠"下次记得"。
# 质量锁复用本件既有判据 check_one（⛔ 另写第二套 R 码校验＝§6.1 违例）。

WEEKLY_FILE = os.path.join(os.path.expanduser("[记忆共享中心]"), "自定义层/待完成工作/悬置周拍-高优先表态清单.md")
CENTER_FILE = os.path.join(os.path.expanduser("[记忆共享中心]"), "记忆蒸馏/蒸馏中心.md")


def moon_due():
    """月拍逾期未落账套 → {类型名: 描述串}；装载失败返回 None（⛔ 当"无欠账"）。

    为什么塞进周拍清单（2026-12-03·皮叔令「按愿景最优解推进」）：月度收口的两个闸
      （`finalize_report.py --type monthly` Step 4.6／system-logger D4.6）都是**被动闸**——
      只有"这个月有人跑了月报/月度蒸馏"才会被踩。而周报是每周一必发动作。
      让月拍欠账搭周拍这趟班车显形，⛔ 再依赖"谁恰好跑了月度"（#P2611：靠自律的不兑现）。
    判据真源＝`distill_due_core.seal_audit`（经调度器类型册调用），⛔ 在此另写一套逾期计算。
    """
    center = os.environ.get("DOENGLINGZ_CENTER") or CENTER_FILE   # 测试缝（守卫规范 §3.9）
    if not os.path.isfile(center):
        return None
    try:
        import importlib.util
        sp = os.path.join(HOME, "[记忆共享中心]/脚本中心/distillation_scheduler.py")
        if not os.path.isfile(sp):
            return None
        spec = importlib.util.spec_from_file_location("_ds_moon", sp)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        content = open(center, encoding="utf-8").read()
        _td = (os.environ.get("DOENGLINGZ_TODAY") or "").strip()   # 日期缝：模拟"下个月"
        res = (mod.seal_audit(content, datetime.datetime.strptime(_td, "%Y-%m-%d").date())
               if _td else mod.seal_audit(content))
        return {k: "预期 %s 已过 %d 天 ｜ 触发词「%s」"
                    % (v["expected"], v["days"], v.get("trigger", ""))
                for k, v in res["red"]}
    except Exception as e:
        print("MOON:WARN 月拍射程装载失败（%r）→ 本拍⛔ 输出月拍节（⛔ 静默当无欠账）" % (e,))
        return None
WEEKLY_CAP = 12
WEEKLY_CARRY_CAP = 6   # 你定（2026-12-04）：结转最多占 6 席，其余显形为延后，⛔ 悄悄挤掉新条目
WEEKLY_DAYS = 7
EXIT_WEEKLY = EXIT_VERIFY


def weekly_pick(month, cap=WEEKLY_CAP):
    """选条：高优先档（S1/S2/S4）未判定 → 档位优先 → 同档内重复实体数降序。

    返回 (本拍清单, 未判分母, 档位计数)。
    ⛔ 按编号或年龄排——那会把「同一件工具反复咬人」的强信号挤到后面，而它正是该先判的
       （腿C 立档本意：重复实体＝同一病灶复发，比单条陈旧更值钱）。
    """
    counts, fresh, aged_high, _total = priority_scan(month)
    pool = list(fresh) + list(aged_high)
    pool.sort(key=lambda r: ({"S1": 0, "S2": 1, "S4": 2}.get(r[2], 9), -r[3]))
    return pool[:cap], len(pool), {k: counts.get(k, 0) for k in HIGH_TIERS}


def cmd_weekly(month, verify_only):
    """腿E：生成周拍清单 或 核对上拍清单。"""
    today = datetime.date.today()
    if verify_only:
        if not os.path.isfile(WEEKLY_FILE):
            # 第三件（2026-12-04 复验）：这里原先 `return EXIT_OK` ＋一句「本轮不判红」＝
            #   第二层 fail-open——执行位接上了，但清单没生成过时闸**静默报通过**，
            #   「接上」≠「会响」（#C0150 恒真判据同族：没拿到数据与检查通过在数据层同形）。
            #   现改为独立非零码 EXIT_NO_LIST=4，并给出可自诊断的下一步。
            sys.stderr.write(
                "GATE:FAIL 周拍清单从未生成（%s 不在位）⇒ 本拍无从核账，⛔ 返回 0 当作通过\n"
                "  位置：%s\n"
                "  先跑一次生成：python3 %s --weekly\n"
                "  生成后再核对：python3 %s --verify-weekly\n"
                "  ⚠️ 消费方注意：本码非 0 非 2，按『异常退出』处理（finalize_report 会拒收收口），\n"
                "     首拍机器须先生成清单再收口——这是有意的取舍，⛔ 为不影响首拍而保留静默放行。\n"
                % (os.path.basename(WEEKLY_FILE), WEEKLY_FILE,
                   os.path.abspath(__file__), os.path.abspath(__file__)))
            return EXIT_NO_LIST
        text = open(WEEKLY_FILE, encoding="utf-8").read()
        ids = [m.group(1) for m in re.finditer(r"^\|\s*(\d{1,4})\s*\|", text, re.M)]
        entry = {n: (d, b) for n, d, b in parse_entries(open(ZONE, encoding="utf-8").read())}
        reds = []
        legacy_pass = []   # 旧式合法写法（check_one 判绿）——显形计数，⛔ 与红项混算也⛔ 静默吞掉
        for num in ids:
            hit = entry.get(num)
            if hit is None:
                reds.append((num, "条目在悬置区已查不到（被合并或转出？须回指落点）"))
                continue
            date_s, body = hit
            v = (verdict_of(body) or "").strip()
            if not re.match(r"^R[1-4]\b", v):
                # 单一判据收口（2026-12-04 拆桶随动）：此处原先只要显形无 R 码就直接计红，**绕过了
                #   check_one**——于是 shape 桶已放行的旧式合法历史条目在本腿仍每周变红（同一件事
                #   两本账）。现以 check_one 为唯一尺：判绿→进 legacy_pass 显形条数，判红→原样点名。
                bad = check_one(num, date_s, body)
                if bad:
                    reds.append((num, "显形=%s｜%s" % (v or "(空)", bad[1])))
                else:
                    _lab = (LEGACY_SHOWN_LABEL
                            if legacy_shown(v, status_of(body) or "")
                            and not LEGACY_DONE_RX.search(v) and not LEGACY_WAIT_RX.match(v)
                            else "旧式已闭合/待判带日期（既有放行分支）")
                    legacy_pass.append((num, _lab))
        # 月拍欠账同表复验（判据＝moon_due 内的 seal_audit，⛔ 在此另写逾期算法）
        # ⚠️ 计分口径（2026-12-03 自纠）：悬置与月拍两类欠账各自计数后相加——
        #   旧写法把月拍塞进同一个 reds 再算「已表态 = len(ids) - len(reds)」，
        #   ids 只含悬置 12 条 ⇒ 直接得出「已表态 -4」这种负数（判据对、形状破契约）。
        moon_now = moon_due()
        listed_moon = re.findall(r"^- (\S.*?) ｜ 预期 ", text, re.M)
        moon_reds = [(k, moon_now[k] + "（仍未落账·请说触发词走完整流程补做）")
                     for k in listed_moon if moon_now and k in moon_now]
        n_ids = len(ids)
        n_susp = len(reds)
        print("WEEKLY:SCOPE 悬置本拍 %d 条 ｜ 已表态 %d ｜ 未表态 %d ｜ 月拍欠账在册 %d（基准 %s）"
              % (n_ids, n_ids - n_susp, n_susp, len(moon_reds), os.path.basename(WEEKLY_FILE)))
        if legacy_pass:
            print("WEEKLY:LEGACY 其中 %d 条为旧式合法写法（check_one 判绿·显形无 R 码）：%s"
                  % (len(legacy_pass),
                     " ".join("#%s[%s]" % (n, lab) for n, lab in legacy_pass[:8])))
        for num, why in reds:
            print("WEEKLY:RED 悬置 残差#%s ｜ %s" % (num, why))
        for name, why in moon_reds:
            print("WEEKLY:RED 月拍 %s ｜ %s" % (name, why))
        if reds or moon_reds:
            print("WEEKLY:VERDICT 🔴 本拍未走完：悬置 %d/%d 未表态 ＋ 月拍 %d 套未落账——"
                  "悬置判据＝check_one（显形须 R1-R4 且硬件齐），月拍判据＝seal_audit（同 --seal-check）"
                  % (n_susp, n_ids, len(moon_reds)))
            return EXIT_WEEKLY
        print("WEEKLY:VERDICT ✅ 本拍清单全部表态（R 码硬件齐）")
        return EXIT_OK
    hi, denom, cnt = weekly_pick(month)
    # ⚠️ 跨批结转（2026-12-03 实跑自曝）：旧实现每次整表覆写，若上一批 12 条只判了 5 条，
    #   新清单会按当期分母重选 12 条，**未判完的 7 条可能因排名掉出配额而静默消失**——
    #   这正是本件要治的「入账有闸、退账无闸」在周拍面的复现。故先把上批未表态者结转置顶。
    carry, carry_lost = [], []
    if os.path.isfile(WEEKLY_FILE):
        _old_ids = [m.group(1) for m in re.finditer(r"^\|\s*(\d{1,4})\s*\|",
                    open(WEEKLY_FILE, encoding="utf-8").read(), re.M)]
        _pool = {r[0]: r for r in (weekly_pick(month, cap=10 ** 6)[0] or [])}
        _zparts = re.split(r"(### 残差#\d{1,4} · \d{4}-\d{2}-\d{2})", open(ZONE, encoding="utf-8").read())
        _v = {}
        for _i in range(1, len(_zparts) - 1, 2):
            _n = re.search(r"残差#(\d{1,4})", _zparts[_i])
            if _n:
                _v[_n.group(1)] = (verdict_of(_zparts[_i + 1]) or "").strip()
        for _n in _old_ids:
            v = _v.get(_n, "")
            if v and re.match(r"^R[1-4]\b", v):
                continue                      # 上批已表态，不占本拍名额
            if _n in _pool:
                carry.append(_pool[_n])
            elif not v:
                carry_lost.append(_n)         # 条目在悬置区已查不到＝须回指落点
        _carry_in = carry[:WEEKLY_CARRY_CAP]
        _defer = carry[WEEKLY_CARRY_CAP:]
        if _carry_in:
            # 结转仍**置队首**（⛔ 改队尾——那会让欠账永远排不上，违背 carry 本意），
            #   但上限 WEEKLY_CARRY_CAP 保证下拍必有新条目名额（实测 carry=12 时 fresh=0）。
            hi = (_carry_in + [r for r in hi if r[0] not in {c[0] for c in _carry_in}])[:WEEKLY_CAP]
        if carry:
            print("WEEKLY:CARRY 上批未表态 %d 条，本拍结转 %d 条置队首（⛔ 被新选条挤出）%s"
                  % (len(carry), len(_carry_in),
                     ("；另有 %s 在悬置区查不到，须回指落点" % ",".join("#" + x for x in carry_lost[:6]))
                     if carry_lost else ""))
        if _defer:
            # 被截掉的必须显形：延后≠销账，它们在悬置区的状态行一字未改，下拍继续结转。
            print("WEEKLY:CARRY-DEFER 上批未表态 %d 条，本拍结转 %d，延后 %d＝%s"
                  % (len(carry), len(_carry_in), len(_defer),
                     ",".join("#" + r[0] for r in _defer)))
            print("WEEKLY:CARRY-DEFER ⛔ 延后≠销账：以上 %d 条在悬置区的状态行/显形行未改动，"
                  "下拍仍按队首结转（结转上限 %d 的溢出部分）"
                  % (len(_defer), WEEKLY_CARRY_CAP))
    due = (today + datetime.timedelta(days=WEEKLY_DAYS)).isoformat()
    lines = [
        "---",
        "title: 悬置周拍-高优先表态清单（机械生成·腿E）",
        "type: handoff",
        "date: %s" % today.isoformat(),
        "author: Qoder Desktop（suspend_verdict_gate.py --weekly）",
        "---",
        "",
        "# 悬置周拍 · 高优先表态清单",
        "",
        "> 机械生成 `python3 [记忆共享中心]/脚本中心/suspend_verdict_gate.py --weekly`，⛔手改。",
        "> 分母＝高优先档（S1 重复实体／S2 不可逆域／S4 认知域）未判定 **%d 条**（档位分布 %s）；"
        % (denom, " ".join("%s:%d" % (k, v) for k, v in cnt.items())),
        "> 本拍配额＝≤%d 条（一周约 40-60 分钟），其中上批未表态的结转条≤%d 席（溢出走 `WEEKLY:CARRY-DEFER` 显形，⛔ 静默挤掉新条目）。⛔ 把配额抬到「清完 421 条」——靠自律的大配额不兑现（#P2611）。" % (WEEKLY_CAP, WEEKLY_CARRY_CAP),
        "> 其余未判定存量走**机器自判**通道：>90 天由 `--aging --commit` 升 R4 转课题，⛔ 占本表名额。",
        "> 收口核对：`--verify-weekly`（未表态 >0 即 rc=%d 点名·判据＝check_one 同一把尺）。" % EXIT_WEEKLY,
        "",
        "| 编号 | 日期 | 档位 | 重复数 | 签名实体 | 到期 | 状态 |",
        "|:--|:--|:--|:--|:--|:--|:--|",
    ]
    for num, date_s, tier, rep, sig, desc in [(r[0], r[1], r[2], r[3], r[4], r[5]) for r in hi]:
        # 状态格写 `⬜`（U+2B1C），⛔ 写 `☐`（U+2610）：入账判据在 `open_items_scan.py:386`
        #   `OPEN_STATE = ("⬜", "未闭", "待接单", "待施工")`，只认前者。两字形不同形时本清单
        #   整表「在册不入账」（2026-12-03 实测第 3 批 12 行 0/12 进两账，另三项入账资格全过）。
        #   ⛔ 反过来放宽 OPEN_STATE 去认 `☐`——那是让判据跟错源走；人读面的状态符号必须有
        #   解析它的消费者，无消费者即缺陷。夹具侧同形改见 selftest 的 _hdr 写入位。
        lines.append("| %s | %s | %s | %d | %s | %s | ⬜ 待表态 |" % (num, date_s, tier, rep, sig, due))
    cluster = collections.Counter(r[4] for r in hi)
    lines.append("")
    lines.append("> 本拍病灶聚类：%s ⇒ 同签名实体者可**合并处置但 ⛔ 据同签名直接合判**"
                 "（重复实体是腿C 的立档信号，同签名只说明它们咬在同一批文件上）。"
                 "实证：2026-12-03 第 1 拍 12 条同为「守卫/钩子」，逐条读原文后分成 6 类根因"
                 "（命题失效／已知缺陷转债／跨端待验／判据局部失明／设计决策已定／需新机制），"
                 "合判会一次判错 12 条。落点台账见 "
                 "自定义层/待完成工作/2026-12-03-悬置周拍第1批12条处置台账.md。"
                 % "、".join("%s×%d" % (k, v) for k, v in cluster.most_common()))
    moon = moon_due()
    if moon:
        lines.append("")
        lines.append("### 月拍欠账（同 `--seal-check` 尺·借周拍必发班车显形）")
        lines.append("")
        lines.append("> 这些套到期未落账，月度收口闸只在有人跑月报时才踩得到，故在此每周一同表显形。")
        lines.append("> 处置＝说触发词走完整 Skill 流程补做（⛔ 跳过流程代行·PAT-047），落 ✅ 账行后本行自动消失。")
        for k in sorted(moon):
            lines.append("- %s ｜ %s" % (k, moon[k]))
    elif moon is None:
        lines.append("")
        lines.append("> ⚠️ 月拍射程装载失败，本表**未含**月拍欠账核对（⛔ 把此节缺失读成"
                     "「没有逾期套」，请查 MOON:WARN）。")
    lines.append("")
    lines.append("> 表态格式（§1.6 R 码）：`R1 转<容器>+依据<指针>`／`R2 待<具体条件>（判定日YYYY-MM-DD）`"
                 "／`R3 误标-已转出（§1.3）`／`R4 悬置-深层(>3月未闭合)→课题<名>`。")
    new = "\n".join(lines) + "\n"
    _wstamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    _wsha = hashlib.sha256(open(WEEKLY_FILE, "rb").read()).hexdigest()[:6] if os.path.isfile(WEEKLY_FILE) else "000000"
    bak = os.path.join(AMBER, "悬置周拍_%s_%s.bak" % (_wstamp, _wsha))
    if os.path.isfile(WEEKLY_FILE):
        try:
            os.makedirs(AMBER, exist_ok=True)
            shutil.copy2(WEEKLY_FILE, bak)  # 字节拷贝·Windows 不改行尾·命名合琥珀清理正则
        except Exception as e:
            print("WEEKLY:WARN 旧清单备份失败（%r）→ 仍写新清单（本机文件·可人工恢复）" % (e,))
    assert chr(0xFFFD) not in new, "周拍清单含 U+FFFD"
    open(WEEKLY_FILE, "w", encoding="utf-8").write(new)
    print("WEEKLY:SCOPE 高优先未判 %d 条 ｜ 本拍配额 %d ｜ 到期 %s ｜ 清单 %s"
          % (denom, len(hi), due, os.path.relpath(WEEKLY_FILE, HOME)))
    for num, date_s, tier, rep, sig, desc in [r for r in hi]:
        print("WEEKLY:PICK 残差#%s（%s）｜ %s ｜ 重复%d ｜ %s" % (num, date_s, tier, rep, sig))
    if not hi:
        print("WEEKLY:VERDICT ✅ 高优先档已无未判定条目（⚠️ 未闭合存量仍走机器自判通道，⛔ 当「清零」）")
    else:
        print("WEEKLY:VERDICT ⏳ 本拍 %d 条待表态，%d 天后 `--verify-weekly` 核账" % (len(hi), WEEKLY_DAYS))
    return EXIT_OK


def main():
    ap = argparse.ArgumentParser(description="悬置区显形判定回填闸+产出物对账闸")
    ap.add_argument("--month", help="YYYY-MM")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--aging", action="store_true", help="老化封顶盘点")
    ap.add_argument("--commit", action="store_true", help="配合 --aging 真写盘")
    ap.add_argument("--aging-days", type=int,
                    default=int(os.environ.get("SUSPEND_GATE_AGING_DAYS", "90")),
                    help="老化阈值天；env SUSPEND_GATE_AGING_DAYS 可覆盖（负例夹具与降档演练用）")
    ap.add_argument("--priority", action="store_true", help="重要度分层盘点（腿C）")
    ap.add_argument("--report", help="配合 --priority 落课题清单明细文件路径")
    ap.add_argument("--shape", action="store_true", help="腿D 形态契约闸（截断＋缺显形行）")
    ap.add_argument("--weekly", action="store_true", help="腿E 周拍推进清单（高优先配额）")
    ap.add_argument("--verify-weekly", action="store_true", help="腿E 核对上拍清单表态进度（rc=3 点名）")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--doctor", action="store_true",
                    help="宿主实盘体检（活体悬置区枚举行·与 selftest 分离）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.doctor:
        return doctor()
    if a.shape:
        return cmd_shape()
    if a.weekly or a.verify_weekly:
        # --month 缺省取当月：launchd 里⛔ 动态拼日期（plist 是静态字符串），
        #   要求传参等于要求人工每周改 plist＝节拍必然断（愿景① 机制自动运转）
        return cmd_weekly(a.month or datetime.date.today().strftime("%Y-%m"), a.verify_weekly)
    if a.aging:
        return cmd_aging(a.aging_days, a.commit)
    if a.priority:
        if not a.month:
            return die("--priority 需 --month YYYY-MM")
        return cmd_priority(a.month, a.report)
    if not a.month:
        return die("需 --month YYYY-MM（--verify/--generate）")
    if a.generate:
        return cmd_generate(a.month)
    if a.verify:
        return cmd_verify(a.month, a.aging_days)
    return die("需 --verify 或 --generate")


if __name__ == "__main__":
    sys.exit(main())
