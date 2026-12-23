"""蒸馏逾期判定 · 公共口径单一真源（distill_due_core.py）

【为什么有这个文件】
2026-10-02 实测：同一份蒸馏中心，两个判定器给出相反答案——
  · distillation_scheduler.py（数字分身）→ 无逾期
  · awaken_distill_due_check.py（唤醒记忆）  → 7 项逾期
根因：同一判定口径被实现两次，抄文档的那个抄错了
（patrol.md §2 写的是"月段内最近一行"，B 写成了"月段内第一行"）。
依据：Skill架构规范 §6.1 指令编写规范「单一来源原则」——一个东西不出现在两个文件里。

【口径定义（唯一真源·patrol.md §2 的可执行形态）】——口径三要素，缺一即漂移
1. **分桶规则**：按类型字面归一化（`normalize_type`：括号/方括号内的轮次说明不构成新类型），
   或调用方指定 match 子串；⛔ 不可按 cells[1] 字面直接分桶（括号后缀会自成一类）
2. **取行规则**：剔除本脚本自生成的 TODO 标记区（否则调度器回读自己的输出 → 已完成项粘滞），
   全文按文档顺序倒序扫（文档天然时序=时间序），每种类型取**最后一条**账行的「预期下次」
3. **阈值判定**：非 YYYY-MM-DD 单元格跳过（一次性任务的 `—` 天然静默）；今天 >= 预期日期

【v8.3.1 修正·2026-10-02 终验逮到第二处口径漂移】
首版只把「取哪一行」上移，「怎么分桶」仍留在各脚本内，于是：
  · due_check 按 cells[1] 字面分桶 → 5 类（多出「统一蒸馏管道（终审落地+勘误）」）
  · scheduler 按 match 子串分桶 → 4 类（括号后缀归入主类）
同一天同结论、两套分桶 = 换了张脸的口径漂移。修法=分桶规则也上移（normalize_type 单一真源）。
教训：**口径 = 分桶 + 取行 + 阈值，三者缺一不可共；只上移其中一两个，下一轮照样漂。**

【与旧实现的口径差·显式声明】
scheduler 旧版只扫「最新月段」→ 类型在最新月段无行时整体隐身=调度盲区
（v1.1 已修）。本模块统一走全文倒序，消除该盲区且不再依赖月段切分。

【v1.6 新增·2026-12-23 皮叔令「到期未激活就在对话里点名催」】
seal_audit 的输入面由「账行」单面扩成**账行＋待做区两面**：账行零命中而待做区挂 ⏳/🔴 ⇒ 判红并标
`first_run=True`（旧行为落 SKIP，使 W1 派发块对真正没跑的套报「账面无欠账」——正是 铁律-046
「零命中只证明这把尺没测到」的实盘反例）；账行说未到期而待做区挂 ⏳ ⇒ 判 warn 显形两尺不一致。
分桶沿用 `_row_type_hit()` 单一真源，⛔在待做区解析里另写一套字面比较。

【本模块不硬编码蒸馏类型】
类型表由调用方传入（各 Skill 的类型登记可能不同），本模块只管
"给定类型表 → 给出每种的预期下次 + 逾期判定"。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

import datetime
import re
from typing import Dict, List, Optional, Tuple

TODO_REGION = re.compile(
    r"<!-- DISTILLATION-TODO:START -->.*?<!-- DISTILLATION-TODO:END -->",
    re.DOTALL,
)
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
ROW_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

LEVEL_ORDER = {"🔴严重逾期": 0, "🟡已逾期": 1, "🔵即将到期": 2}


def strip_todo_region(content: str) -> str:
    """剔除调度器自生成的待做区，避免自读自写粘滞。"""
    return TODO_REGION.sub("", content)


def normalize_type(raw: str) -> str:
    """类型字面归一：括号内的轮次/批次说明不构成新类型。

    例：
      「🔄 统一蒸馏管道（3月补蒸馏）」      → 「🔄 统一蒸馏管道」
      「🔄 统一蒸馏管道（终审落地+勘误）」  → 「🔄 统一蒸馏管道」
      「🧠 成长箱蒸馏」                    → 「🧠 成长箱蒸馏」（无括号原样返回）
    依据：括号内容是「哪一轮/哪一批」的说明，不是另一种蒸馏类型（v8.3.1 单一真源）。
    """
    return re.split(r"[（(【\[]", raw, maxsplit=1)[0].strip()


def extract_expected(content: str, types_config: Dict[str, dict]) -> Dict[str, str]:
    """全文倒序扫，每种类型取最后一条账行的「预期下次」。

    types_config: {类型名: {"match": <类型列子串>, "normalize": <bool·默认True>}}
      · match 由调用方定义（各 Skill 类型登记可能不同），本模块不硬编码
      · normalize=True（默认）时按 normalize_type() 归并括号后缀；
        调用方若要区分历史批次，可设 False 保留字面
    返回 {归一后类型名: expected_date_str}；无有效账行的类型不出现在结果中。

    【v8.5.5 修正·2026-11-02·你「启动月度蒸馏=能做的全做完」根因修复】
    病根：分桶原按**整行 substring** 判定（`if needle not in line: continue`）——
      账行第4列（执行摘要）里**提到别的类型名**时，该行被误判成 needle 类型的账行：
      实锤（2026-11-02 真盘）：`2026-11-01 | 📓 日记月报 | ✅ | …系统日志蒸馏… | 2026-12-01`
      这一行摘要里含「系统日志蒸馏」六字 → 倒序扫描先撞上它 → 取走它的末字段
      `2026-12-01` 归给「📊 系统日志蒸馏」→ **break 退出** → 真正的系统日志蒸馏账行
      （2026-10-01 · 预期 2026-11-01）再也扫不到 → 该类型从待做清单**整体隐身**。
      根因族＝「代理信号冒充判据」（铁律-002 代理信号条款）：行内 substring 是
      **可观测代理**，类型归属的**真判据是类型列 cells[1]**。
    修法：分桶改判**类型列**（cells[1] 的归一化字面），不再用整行 substring。
      · 兼容：调用方配的 match 若为类型列字面（如「成长箱」）→ 归一后仍命中；
        若配的是含摘要特征的长串 → 归一化后不命中（该用法本就违反判据等价·显形不静默）。
      · 保留 `match_in_row` 兼容开关（默认 False）：仅当调用方显式要求整行匹配时启用。
    依据：铁律-002「信号只做线索·判据必须等价」+ 单一真源原则（口径上移至本模块）。
    """
    scan = strip_todo_region(content)
    lines = [l for l in scan.split("\n") if "|" in l]
    out: Dict[str, str] = {}
    for dtype, cfg in types_config.items():
        needle = cfg["match"]
        do_norm = cfg.get("normalize", True)
        match_in_row = cfg.get("match_in_row", False)
        for line in reversed(lines):
            cells = [c.strip() for c in line.strip("|").split("|")]
            # ⚠️ 索引口径：strip('|') 后再 split，首尾空串被去掉 ⇒
            #    cells[0]=执行日期 cells[1]=类型 … cells[4]=预期下次
            #    （与 awaken_distill_due_check.parse_center 同写法·口径一致）
            #    2026-10-02 负例实证：直接 split('|') 会整体错位一位 → 类型名被当日期取走
            if len(cells) < 5 or not ROW_DATE_RE.match(cells[0]):
                continue  # 非账行（表头/分隔线/子节标题）
            raw_type = cells[1]
            if match_in_row:
                # 兼容旧行为（仅显式开启时）——⛔ 代理信号判据·默认不走此路
                if needle not in line:
                    continue
            else:
                # ✅ 主判据：类型列归属（判据 ≡ 被检对象的真实语义）
                #   口径＝**归一化后互为子串**（任一方向），理由：
                #     ① 必须排除「他行摘要里提到本类型名」的冒充（v8.5.5 修正的核心）；
                #     ② 但调用方配的 match 常省略 emoji 前缀（「成长箱蒸馏」vs「🧠 成长箱蒸馏」），
                #        且夹具/历史账行类型列可能带括号后缀（「统一蒸馏管道（终审落地+勘误）」）
                #        → 严格相等会误杀真声明（4 个既有负例实测红）· 双向包含才是等价判据。
                _hay = normalize_type(raw_type) if do_norm else raw_type
                _needle = normalize_type(needle) if do_norm else needle
                if _hay != _needle and _needle not in _hay and _hay not in _needle:
                    continue
            # 「预期下次」= 末字段，⛔ 不倒序回扫找日期：
            #   一次性任务末字段为 `—`，回扫会一路退到 cells[0]（执行日期），
            #   把「执行日」误当「下次日」→ 刚做完就报逾期（2026-10-02 负例实证）。
            #   非日期 = 该行无预期下次 = 跳过本行，继续找更早的有效行。
            nxt = cells[-1].strip()
            if not ROW_DATE_RE.match(nxt):
                continue
            key = normalize_type(raw_type) if do_norm else raw_type
            out.setdefault(key, nxt)  # 倒序扫：先遇见的=最后一条
            break
    return out


def classify(expected_str: str, today: Optional[datetime.date] = None) -> Tuple[Optional[str], Optional[str]]:
    """三级阈值：🔵提前3天 / 🟡逾期1-7天 / 🔴逾期>7天。

    返回 (level|None, detail|None)；未到阈值返回 (None, None)。
    """
    if today is None:
        today = datetime.date.today()
    try:
        expected = datetime.datetime.strptime(expected_str, "%Y-%m-%d").date()
    except ValueError:
        return None, None
    days = (expected - today).days
    if days < 0:
        overdue = -days
        return ("🔴严重逾期" if overdue > 7 else "🟡已逾期", f"逾期{overdue}天")
    if days <= 3:
        return "🔵即将到期", ("今天到期" if days == 0 else f"{days}天后到期")
    return None, None


def check_overdue(content: str, types_config: dict, today: Optional[datetime.date] = None) -> list:
    """返回 [(级别, 类型, 预期日期, 说明)]，按级别升序（严重在前）。"""
    if today is None:
        today = datetime.date.today()
    rows = []
    for dtype, exp in extract_expected(content, types_config).items():
        level, detail = classify(exp, today)
        if level:
            rows.append((LEVEL_ORDER[level], level, dtype, exp, detail))
    return sorted(rows, key=lambda r: (r[0], r[2]))

# ───────────────── 月拍收口对账尺（2026-12-03 自 脚本中心/记忆蒸馏/distillation_scheduler.py 下沉本公共件）
# 立法背景见 记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/01-脚本架构设计通用规范.md §二·五十九 条文 4：
#   本件原有 classify/check_overdue＝**巡检尺**（到期当天不算红，防晨间假红）；以下 seal_*＝**收口尺**
#   （到期当天即红，防"四套做完即宣布完成"的假绿）。两把尺同处一件、各自命名、各自写明答哪个问题，
#   ⛔ 合并成一个布尔，也⛔ 让消费方各自另写一份解析（2026-10-01 双判定器对同一台账给出相反答案）。
# 消费方三处：distillation_scheduler.py --seal-check（CLI 薄包装）／W1 注入器派发块／awaken V3 验收。
EXIT_SEAL_RED = 3
_SEAL_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DONE_RE = re.compile(r"(✅|已完成|🟢)")


def seal_rows(content: str) -> list:
    """蒸馏中心账行（列口径同 core.extract_expected：strip 后 cells[0]=执行日期
    cells[1]=类型 cells[2]=状态 cells[4]=预期下次）。先剔除 TODO 自生成区，防调度器
    回读自己的输出行（v1.1.1 自引用伪影根治同口径）。"""
    scan = strip_todo_region(content)
    rows = []
    for ln in scan.split("\n"):
        if "|" not in ln:
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 5 or not _SEAL_DATE_RE.match(cells[0]):
            continue  # 表头/分隔线/子节标题
        rows.append(cells)
    return rows


def _row_type_hit(raw_type: str, cfg: dict) -> bool:
    """类型归属判据＝类型列字面（⛔整行 substring——2026-11-02 v8.5.5 实锤：摘要列提到
    别的类型名会顶走真账行）。match 允许是类型列的子串（如「成长箱」配「🧠 成长箱蒸馏」）。"""
    norm = normalize_type(raw_type)   # 本件即 core·⛔再绕一层 _load_core()
    needle = cfg["match"]
    return needle in raw_type or needle in norm or raw_type == needle


def todo_rows(content: str) -> list:
    """待做区（DISTILLATION-TODO 标记区）行 → cells 列表。

    与 `seal_rows()` 互补且⛔不混读：seal_rows 读**账行**（做过什么），本件读**待做区**
    （该做而尚未销账的）。混读会把调度器自生成的行当账行（v1.1.1 自引用伪影同病）。
    """
    m = TODO_REGION.search(content)
    if not m:
        return []
    rows = []
    for ln in m.group(0).split("\n"):
        if not ln.strip().startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        if "蒸馏类型" in cells[0] or set(cells[0]) <= set("-: "):
            continue          # 表头／分隔线
        rows.append(cells)
    return rows


def pending_todo(content: str, types_config: dict) -> dict:
    """待做区里状态含 ⏳／🔴 的类型 → {类型: {"expected","days","raw"}}。

    分桶复用 `_row_type_hit()`（账行与待做区同一把分桶尺，⛔另写一份字面比较）。
    """
    out = {}
    for cells in todo_rows(content):
        state = cells[3] if len(cells) > 3 else ""
        if ("⏳" not in state) and ("🔴" not in state):
            continue
        for dtype, cfg in types_config.items():
            if _row_type_hit(cells[0], cfg):
                out[dtype] = {"expected": cells[1], "days": cells[2], "raw": cells[0]}
                break
    return out


def seal_audit(content: str, types_config: Dict[str, dict], today: Optional[datetime.date] = None) -> dict:
    """逐类型对账本周期是否真落账。返回 {"red":[...], "warn":[...], "green":[...], "skip":[...]}

    红：最新账行的「预期下次」<= today 且该轮无 ✅ 账行 → 到期未消费。
    警告（不阻断）：该轮已有 ✅ 且执行日期 >= 预期下次，但「预期下次」未推进
      ＝账行写了却没更新节律，下月会被巡检重复派发。
    跳过：类型从未出现在账行／预期下次非日期（一次性任务惯例，同 core 口径）。
    """
    today = today or datetime.date.today()
    rows = seal_rows(content)
    pend_all = pending_todo(content, types_config)
    out = {"red": [], "warn": [], "green": [], "skip": []}
    for dtype, cfg in types_config.items():
        own = [c for c in rows if _row_type_hit(c[1], cfg)]
        pend = pend_all.get(dtype)
        if not own:
            # 从未落账 ≠ 无欠账（2026-12-23 实锤：🧲 概念蒸馏月检在待做区挂 ⏳逾期4天，
            # 射程尺只看账行 → 判 SKIP → W1 派发块报「本周期账面无欠账」＝该催的没催）。
            # 待做区已列 ⏳/🔴 而账行零命中 ⇒ 判红并标 first_run，交派发块点名催激活。
            if pend:
                exp = pend["expected"] if _SEAL_DATE_RE.match(pend["expected"] or "") else ""
                days = ((today - datetime.datetime.strptime(exp, "%Y-%m-%d").date()).days
                        if exp else 0)
                out["red"].append((dtype, {
                    "expected": exp or "—", "days": days,
                    "trigger": cfg.get("trigger", ""), "skill": cfg.get("skill", ""),
                    "last_row": "账行零命中（从未落账）·待做区标 %s" % (pend["days"] or "⏳"),
                    "first_run": True}))
                continue
            out["skip"].append((dtype, "账行零命中（该类型从未落账·检查类型列字面）"))
            continue
        last = own[-1]
        exec_d, status, expected = last[0], last[2], last[4]
        if not _SEAL_DATE_RE.match(expected):
            out["skip"].append((dtype, "预期下次非日期串 %r（不参与节律检测·同 core 口径）" % expected))
            continue
        if expected > today.strftime("%Y-%m-%d"):
            if pend:   # 账行说没到期，待做区却挂 ⏳/🔴 ⇒ 两把尺不一致，显形不静默
                out["warn"].append((dtype, "账行示预期 %s 未到期，待做区却挂 ⏳/🔴（标 %s）"
                                           "⇒ 两把尺不一致，本套不派发，请核调度器写区逻辑"
                                           % (expected, pend["days"] or "—")))
                continue
            out["green"].append((dtype, "预期 %s 未到期" % expected))
            continue
        done_this_cycle = [c for c in own if c[0] >= expected and _DONE_RE.search(c[2])]
        if done_this_cycle:
            out["warn"].append((dtype, "本轮已落账（exec %s）但「预期下次」停在 %s ⇒ 节律未推进"
                                       % (done_this_cycle[-1][0], expected)))
            continue
        days = (today - datetime.datetime.strptime(expected, "%Y-%m-%d").date()).days
        out["red"].append((dtype, {
            "expected": expected, "days": days,
            "trigger": cfg.get("trigger", ""), "skill": cfg.get("skill", ""),
            "last_row": "exec %s 状态 %s" % (exec_d, status[:12]),
        }))
    return out


def seal_check(content: str, types_config: Dict[str, dict], today: Optional[datetime.date] = None) -> int:
    """--seal-check 的薄壳：打印逐条点名，返回退出码（0=可收口／3=有到期未消费项）。"""
    res = seal_audit(content, types_config, today)
    today_s = (today or datetime.date.today()).strftime("%Y-%m-%d")
    print("SEAL:SCOPE 对账基准日 %s ｜ 月拍类型 %d 套 ｜ 红 %d ｜ 警告 %d ｜ 绿 %d ｜ 跳过 %d"
          % (today_s, len(types_config), len(res["red"]), len(res["warn"]),
             len(res["green"]), len(res["skip"])))
    for dtype, info in res["red"]:
        tag = " ｜ 🔴从未激活（本月一次没跑过·说触发词即启动）" if info.get("first_run") else ""
        print("SEAL:RED %s ｜ 预期 %s 已过 %d 天 ｜ 最后账行 %s ｜ 触发词「%s」 ｜ 执行体 %s%s"
              % (dtype, info["expected"], info["days"], info["last_row"], info["trigger"], info["skill"], tag))
    for dtype, detail in res["warn"]:
        print("SEAL:WARN %s ｜ %s" % (dtype, detail))
    for dtype, detail in res["skip"]:
        print("SEAL:SKIP %s ｜ %s" % (dtype, detail))
    if res["red"]:
        print("SEAL:VERDICT 🔴 本周期有 %d 套到期未落账——⛔不得宣布『月度蒸馏完成』，"
              "只可写『部分完成＋未消费项见上』；每项按触发词走完整 Skill 流程后补账行再复检。"
              % len(res["red"]))
        return EXIT_SEAL_RED
    print("SEAL:VERDICT ✅ 本周期无到期未消费项（警告/跳过不阻断，按需处置）")
    return 0
