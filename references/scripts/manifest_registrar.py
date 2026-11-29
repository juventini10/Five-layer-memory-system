#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""manifest_registrar.py — scripts_manifest 机械登记器（治理链执行器 · 半边E）。

版本：v1.0.0（2026-09-10 · 童灵根治轮首版·存量孤儿治理报告 §五 G1 落地·`--self-test` 4/4）

存在理由（2026-09-10 童灵根治轮 · 存量孤儿治理报告 §四）：
  scripts_manifest 的孤儿缺的**不是观测器**——Stop 链 registry_guards.sh `--script-center`
  与周检 script_family_check L2 都能看见它们（观测缺口 G3 已于同日补齐）。缺的是**执行器**：
  「观察到」与「消灭掉」之间没有机械力量，13 天累积 27 项（≈2 项/天）。
  本脚本补执行器：磁盘新脚本 → 机械入册。让 sc_orphans 从「会累积的债」变成「恒零不变量」。

设计约束（八条，全部机械可查）：
  ① **复用守卫扫描口径**：import guard_doc_consistency.check_script_center——
     ⛔不新写扫描器（两套口径 = 新的双源漂移，违 SSOT 精神）。
  ② **只动自己造的**：只 append 未入册条目；**退役回路只撤「本器盖章」的条目**
     （note 以 AUTO_TAG 开头）——手工条目一字节不动（属性列归人/童灵维护）。
  ③ **fail-closed 默认**：新条目 in_package=False（未分类脚本绝不进安装包）+ deployed_wb=False，
     note 标「自动入册·属性待补」——「待补」在报告里显形，不静默漂。
  ④ **成熟期闸门**：跳过 mtime 新于 SETTLE_MINUTES 的文件——别端 mtime 数分钟内=活跃工作，
     铁律-014「活跃不介入」；顺带避免把一次性运维件（如 dsh_restart.sh）当场固化成库存。
  ⑤ **退役回路**：本器盖章条目若磁盘消失 → 同轮撤条目——否则自动入册会把「易失件被删」
     转成 dangling 硬漂移（把观测缺口换成新缺口，等于没治）。
  ⑥ **幂等 + 零副作用静默路径**：无增无撤 → 不写盘、不打印（Hook 零噪音纪律）。
  ⑦ **原子写 + 写前 .bak**：同目录 tmp + os.replace；任何异常 → exit 0 不写盘（Hook 三纪律）。
  ⑧ **可观测**：每次实际增/撤追加一行台账（logs/manifest_registrar.jsonl），静默不等于无痕。

模式：`--dry-run`（默认·只看不动） / `--apply`（写入） / `--self-test`（隔离夹具）
     `--quiet`（仅在「实际增撤」时打印·Hook 挂载用）
     `--refresh`（v1.4·sha8 派生字段追平：默认 dry-run，配 `--apply` 写盘，⛔只碰 sha8 一个键）
⛔ 铁律-014：写入类工具先隔离压测——本脚本 `--self-test` 用合成数据全流程演练，不碰真文件。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass

# version: v1.1.1（2026-10-02 Qoder CN 童灵·出包台账治理工单 T4）：main() 前置 fail-loud——manifest 不存在时 stderr 指名路径 + return 2，⛔不再把 FileNotFoundError 吞成 [SKIP]+rc=0（病例①根因：默认 MANIFEST=BASE/scripts_manifest.json，仅作者机同目录掩盖，任何非同目录安装如 脚本中心/ 派生副本解析到不存在 sibling→静默空转·真身同样带此设计病只是被掩盖）。病例② T6 夹具已随 v1.1.0 绿·本次不重复改（不越界）。验收：--self-test 6/6 + 正常 --dry-run 0 SKIP + 缺 manifest rc=2。
# version: v1.1.0（2026-09-18 Qoder CN）：新增 --add 显式入册口＋T5/T6 夹具——发现域 check_script_center
#   扫描根写死 开发工具/，路由家族/scripts 的新脚本结构上入不了册（实测 registrar 报「无增无撤」=仪器不测该项）。
#   ⛔未直接扩域：ZCode Stop 挂 `manifest_registrar --apply`，扩域会让下次 Stop 批量自动写共享台账
#   （不可控批量写·§3.5 越界条）⇒ 先给显式口，扩域与否连存量 42 项一并交归属端裁决。
# version: v1.4（2026-11-11 Qoder Desktop 你批「1、✓」：新增 --refresh 腿——sha8 派生字段机械追平。病名「台账 sha8 恒烂，只能靠人偶发撞见」：入册时写死一次，之后文件怎么改都没人回头刷账。实盘实测规模（非抄文档）：391 条目中 164 条带 sha8 键、**99 条漂移**（57 本器盖章／42 手工条目）、227 条系旧 schema 无该键、4 条路径解析不到实体。⛔不擅自给 227 条补键（=改别人端条目的结构·待裁面只计数）。判据三态精神沿用姊妹件 install_ledger_reconcile（账实一致/账滞后/活跃不介入），⛔另起一套口径=双本账（#C0141）。约束②边界如实化：退役回路只撤本器盖章条目；refresh 腿只写 sha8 一个派生键——写盘前深拷贝逐条比对，差异越出 sha8 即 raise 不落盘。写后重跑判据复验残留（改过≠改对）。T9/T10 夹具。⛔不挂 Stop（沿用 v1.1 批量自动写共享台账顾虑），自愈挂在已实测在岗的 launchd 12h 承载位 doc_consistency_audit.sh 第4腿。）
# version: v1.5（2026-11-11 Qoder Desktop 你终审令「按符合愿景全部推进，过程中遇到问题我充分授权」：新增 `--fill-missing`——旧 schema 缺 sha8 键的 227 条 write-if-missing 补齐，一次性收敛「账面 57% 空白」长期挂账。v1.4 的 ⛔不擅自补键 判断在 v1.4 语境成立（未授权→只计数＋显形），授权到位后改判为可动，但边界只放宽一格：①唯一允许的新增键=sha8（派生键·机器字段），②⛔动已有值（fill 只在键缺失时写），③真尺 `diff_outside_sha8` 由「键集不许变」精确化为「键集增量只许是新增 sha8」——删键/加他键仍判越界（负例 T12③）。自逮一条（律四取证面第三例·死开关）：v1.5 首版把开关只挂 argparse，函数默认 False ⇒ 加不加开关读数完全一样＝假配置，比没开关更坏（读的人会以为这条路试过）；现入口与写后复验两把尺子同轴传参，T12⑤ 用「两种调用读数必须不同」自证接线。T12 五断言。第4腿 doc_consistency_audit.sh 同轮带上本开关=防复发（否则他端再写旧 schema 行，空白重新积累）。）
# version: v1.6（2026-11-11 Qoder Desktop 端童灵·同轮自逮续账「审计结论随调用者站位而变」）：resolve_entry_path 相对路径候选域封闭为 BASE(脚本中心)→HOME→档案根三 base，⛔不再把 `os.path.expanduser(p)`（对纯相对串＝原样返回）当第一候选——旧写法使 sha8 审计结果依赖 cwd：同一份 manifest 在 `脚本中心/` 下报 `ok=387 missfile=0`，在 `/tmp`/档案根下报 `ok=386 missfile=1`（条目 `知识联邦引擎/scripts/_hermes_transcript_adapter.py` 系脚本中心相对方言，此前只在 cwd 恰为脚本中心时被裸相对候选蒙对）。更坏方向＝误命中别处同名文件（变异自证：旧式在 decoy cwd 下返回裸串，按该值算得 5ccd397b ≠ 真文件 dfe88090＝拿错文件算 sha8 还能显示"账实一致"＝假绿）。根治＝解析输入只认三个确定 base；新增 T13 负例（同条目双 cwd 同解＋decoy 不被命中＋解析失败返 None），--self-test 13/13。
# version: v1.2（2026-10-15 Qoder CN 批D：新增 --dev-retire 腿——主线批次搬迁产生的 manifest 死径机械撤账，判据=死径∧中心git跟踪层有同名落点（宁红不误撤·仪器故障输出 stderr）·T7 夹具三态+变异负例×2·真跑撤16留1(待裁 soul_format_guard)·T6 17→1 合计171→155 与批A前持平恢复。⛔不挂 Stop 自动跑（沿用 v1.1 扩域顾虑）手动批用。）
import os
import sys
import json
import copy
import time
import shutil
import hashlib
import datetime
import argparse
import subprocess  # v1.2 dev-retire 腿（本行曾因缺失被宽 except 吞成 None·教训=仪器异常宁炸不默）

BASE = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.expanduser("[记忆共享中心]")
# 🆕 2026-10-03 病例①根治（脚本自己 2026-10-02 在版本注释里写了根因·但没修）：
#   原式 `os.path.join(BASE, "scripts_manifest.json")` 假定 **manifest 与本脚本同目录**。
#   真源侧（开发工具/）同目录 ⇒ 掩盖；**派生副本侧（脚本中心/）同目录没有 manifest**
#   ⇒ 解析到不存在的 sibling ⇒ fail-loud rc=2（本轮在 readonly-guards 挂载面上实测撞到）。
#   ⇒ 改为**多候选探测**：脚本自身目录 → 上级目录（脚本中心→个人AI档案 不成立，
#   故按语义键顺序试）→ `runtime_paths` 声明的真源。真身在 开发工具/（manifest 权威）。
def _find_manifest():
    """按语义顺序找 manifest：自身目录 → 逐级上级 → 开发工具/（本项目真源目录）。"""
    cands = [os.path.join(BASE, "scripts_manifest.json")]
    d = BASE
    for _ in range(3):
        d = os.path.dirname(d)
        if d and d != "/":
            cands.append(os.path.join(d, "scripts_manifest.json"))
            cands.append(os.path.join(d, "开发工具", "scripts_manifest.json"))
    for c in cands:
        if os.path.isfile(c):
            return c
    return cands[0]          # 全不存在 ⇒ 返回首选（交给 main() 的 fail-loud 指名）


MANIFEST = _find_manifest()
LEDGER = os.path.join(BASE, "logs", "manifest_registrar.jsonl")

AUTO_TAG = "自动入册（manifest_registrar）"
SETTLE_MINUTES = 30          # 成熟期：mtime 新于此值的孤儿本轮不碰（铁律-014 活跃不介入）
SCHEMA_KEYS = ("name", "path", "family", "subfamily", "form", "event",
               "version", "win_entry", "sha8", "events", "deployed_wb",
               "note", "in_package")

sys.path.insert(0, BASE)
try:
    import guard_doc_consistency as G   # 复用其扫描口径（约束①）
except Exception:                       # 守卫不可用=无法判定孤儿 → 放行
    G = None


def sha8(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:8]
    except Exception:
        return None


def resolve_entry_path(p):
    """manifest path 方言解析（v1.6 根治 cwd 泄漏·v1.4 提为公用·⛔写读两套口径=双本账 #C0325）。

    ABS / `~` 开头 → 直接 expanduser；纯相对路径 → 只在 **BASE(脚本中心) → HOME → 档案根**
    三个确定 base 上试，返回第一个存在的实体（无则 None）。

    v1.6 病根（2026-11-11 律四族第五例·Qoder Desktop 端自逮）：v1.4-v1.5 把
    `os.path.expanduser(p)` 当作**第一个候选**，而 `expanduser` 对不以 `~`/`/` 开头的串
    原样返回＝候选变成"**当前工作目录**/p"——审计结论随调用者站在哪个目录而变：
    `--refresh` 在 `脚本中心/` 下跑报 `ok=387 missfile=0`，在 `/tmp` 或档案根下跑对同一份
    manifest 报 `ok=386 missfile=1`（条目 `_hermes_transcript_adapter.py` 的 path 漏 `脚本中心/`
    前缀，此前只在 cwd 恰为 `脚本中心/` 时被裸相对候选掩盖）。更坏的方向不是"误报缺失"，
    而是"**误命中同名的别处文件**"——那会让 sha8 拿错文件算值仍显示"账实一致"＝假绿。
    根治＝相对路径的候选域封闭为三个已知 base，⛔把"我在哪儿"当解析输入。

    实测（2026-11-11）：387 条中 324 条相对路径在多 base 下命中数 >1 的**零例**⇒
    候选重排不改变任何一条的解析结果，只改变"站错目录时是否还能蒙对"。
    """
    if p.startswith(("~", "/")):
        c = os.path.expanduser(p)
        return c if os.path.exists(c) else None
    home = os.path.expanduser("~")
    for c in (os.path.join(BASE, p), os.path.join(home, p),
              os.path.join(os.path.expanduser("[记忆共享中心]"), p)):
        if os.path.exists(c):
            return c
    return None


def build_entry_at(full, today):
    """显式入册：任意「[记忆共享中心]/ 之内」的脚本路径 → 机械构造条目。

    为什么需要（2026-09-18 Qoder CN 端实测）：发现域 `check_script_center()` 把扫描根
    写死为 `[记忆共享中心]/脚本中心`（guard_doc_consistency.py L513），而 manifest 本身
    早已收录 `自定义层/…/路由家族/scripts/` 的条目 ⇒ 两者口径不一致，住在那个目录的
    新脚本**结构上入不了册**（`route_source_scan.py` 缺册 5 天即此症，registrar 自己
    还报「无增无撤」=仪器不测该项）。此处给一个显式补偿口：路径/name/sha8 全由脚本算，
    属性沿用 build_entry 的 fail-closed 默认（待分类·待补），⛔不让 AI 手抄 JSON。
    域外路径（档案外）直接拒绝，不猜写。
    """
    full = os.path.abspath(os.path.expanduser(full))
    root = os.path.expanduser("[记忆共享中心]")
    if not full.startswith(root + os.sep):
        raise ValueError("路径不在 %s/ 内（档案根外·不猜写域外地址）：%s" % (root, full))
    if not os.path.isfile(full):
        raise ValueError("文件不存在 %s" % full)
    if not full.endswith((".py", ".sh", ".ps1", ".js", ".mjs", ".cjs")):
        raise ValueError("只收 .py/.sh/.ps1/.js/.mjs/.cjs %s" % full)
    rel_in_root = os.path.relpath(full, root).replace(os.sep, "/")
    entry = {
        "name": os.path.basename(full),
        "path": full,
        "family": "待分类", "subfamily": None, "form": "按需", "event": None,
        "version": None, "win_entry": False, "sha8": sha8(full), "events": [],
        "deployed_wb": False,
        "note": "%s·显式入册·属性待补 %s" % (AUTO_TAG, today),
        "in_package": False,
    }
    return entry


def build_entry(rel, today):
    """把「相对 开发工具/ 的路径」转成 manifest 条目（约束③·fail-closed 默认）。"""
    full = os.path.join(BASE, rel)
    entry = {}
    entry["name"] = os.path.basename(rel)
    entry["path"] = os.path.join(os.path.expanduser("[记忆共享中心]/脚本中心"), rel.replace(os.sep, "/"))
    entry["family"] = "待分类"
    entry["subfamily"] = None
    entry["form"] = "按需"
    entry["event"] = None
    entry["version"] = None
    entry["win_entry"] = False
    entry["sha8"] = sha8(full)
    entry["events"] = []
    entry["deployed_wb"] = False
    entry["note"] = "%s·属性待补 %s" % (AUTO_TAG, today)
    entry["in_package"] = False
    return entry


def is_auto_owned(entry):
    """本器盖章判定（约束②）：只有本器造的条目才允许被退役回路撤除。"""
    return isinstance(entry, dict) and str(entry.get("note", "")).startswith(AUTO_TAG)


def plan(manifest_path, settle_minutes=SETTLE_MINUTES, now=None):
    """返回 (doc, todo, retired)：待入册 + 待撤除。判定完全交给守卫（约束①）。"""
    doc = json.load(open(manifest_path, encoding="utf-8"))
    entries = [e for e in doc.get("scripts", []) if isinstance(e, dict)]
    known = {e.get("path") for e in entries}
    orphans, _dangling = G.check_script_center(manifest_path)
    today = datetime.date.today().isoformat()
    now = now if now is not None else time.time()

    todo = []
    for rel in orphans:
        full = os.path.join(BASE, rel)
        try:                                        # 约束④ 成熟期闸门
            if (now - os.path.getmtime(full)) < settle_minutes * 60:
                continue
        except OSError:
            continue
        entry = build_entry(rel, today)
        if entry["path"] in known:                  # 二次幂等护栏（约束⑥）
            continue
        todo.append(entry)

    retired = []                                    # 约束⑤ 退役回路
    for e in entries:
        if not is_auto_owned(e):
            continue
        p = e.get("path", "")
        _dev_root = os.path.join(ARCHIVE, "开发工具")  # 2026-10-07修:旧split前缀比较对绝对路径恒不等⇒退役回路死码fail-open,改HOME展开判定
        if not p.startswith(_dev_root + os.sep):
            continue
        if not os.path.exists(os.path.join(BASE, os.path.relpath(p, _dev_root))):
            retired.append(p)
    return doc, todo, retired


def apply_changes(manifest_path, doc, todo, retired, refreshed=None):
    """原子写 + 写前 .bak（约束⑦）。返回 (added, removed)。

    refreshed=v1.4：本轮仅追平 sha8 派生字段的条目路径（写进台账，⛔静默不等于无痕）。
    """
    retire_set = set(retired)
    kept = [e for e in doc.get("scripts", [])
            if not (isinstance(e, dict) and e.get("path") in retire_set)]
    doc["scripts"] = kept + list(todo)
    shutil.copy2(manifest_path, manifest_path + ".bak-autoreg")
    tmp = manifest_path + ".tmp-registrar"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, manifest_path)
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                "src": "manifest_registrar",
                "added": [e["path"] for e in todo],
                "retired": retired,
                "n_add": len(todo), "n_retire": len(retired),
                "refreshed": list(refreshed or []),
                "n_refresh": len(refreshed or []),
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return len(todo), len(retired)


def diff_outside_sha8(before_doc, after_doc):
    """真尺（v1.4）：refresh 前后逐条比对，差异必须**只在 sha8 键上**。None=合格 / 字符串=越界描述。

    为什么不是"赋值后自检查键集"：给已存在的键赋值改不动键集，那种断言恒真=假验证。
    本函数比的是深拷贝前后两棵树，能真抓出"顺手把 family/in_package 也写了"的越界。
    """
    b, a = before_doc.get("scripts", []), after_doc.get("scripts", [])
    if len(b) != len(a):
        return "条目数变了 %d→%d（refresh 腿⛔不增删条目）" % (len(b), len(a))
    for x, y in zip(b, a):
        if not isinstance(x, dict) or not isinstance(y, dict):
            if x != y:
                return "非 dict 条目被改动：%r" % (x,)
            continue
        added, removed = set(y) - set(x), set(x) - set(y)
        if removed or (added - {"sha8"}):
            return ("键集越界（⛔删键/加非派生键；v1.5 fill 腿唯一允许的键集增量=新增 sha8 一键）："
                    "%s +%s -%s" % (x.get("path"), sorted(added), sorted(removed)))
        for k in x:
            if k != "sha8" and x[k] != y[k]:
                return "非派生键 %s 被改动：%s" % (k, x.get("path"))
    return None


def refresh_plan(doc, settle_minutes=SETTLE_MINUTES, now=None, sha_fn=None, fill_missing=False):
    """sha8 派生字段对账（v1.4·根治「台账 sha8 恒烂，只能靠人偶发撞见」）。

    病：sha8 只写入一次（--add / build_entry / script_scaffold），此后文件怎么改都没人回头刷账
    → 派生字段与实体长期分离。本腿=机器代写机器字段（立场卡 #S922/#C0210 同族），⛔人肉凑数。

    返回 (updates, counts)；updates=[(entry, old, new)]（entry 是 doc 内的原对象，old=None=补键）。
    三态口径沿用姊妹件 install_ledger_reconcile（⛔另起一套=双本账 #C0141）：
      ok            账实一致
      stale         账滞后且已过成熟期 → 待刷
      deferred      账滞后但 mtime 在 SETTLE 内 → 本轮不碰（铁律-014 活跃不介入·非缺陷）
      no_fingerprint 条目本就没有 sha8 键（227 条旧 schema 行）→ 默认只计数待裁
      filled        v1.5 `--fill-missing` 显式开关下：旧 schema 行**只补 sha8 一键**（write-if-missing，
                    ⛔已有键不改值·⛔不碰任何其他字段），把"57% 空白"这类长期挂账一次性收敛
      missing_file  路径解析不到实体/不是文件/读哈希失败 → 归 dev-retire 腿，本腿不动
    """
    sha_fn = sha_fn or sha8
    now = time.time() if now is None else now
    updates = []
    counts = {"ok": 0, "stale": 0, "deferred": 0, "filled": 0,
              "no_fingerprint": 0, "missing_file": 0, "no_path": 0}
    for e in doc.get("scripts", []):
        if not isinstance(e, dict):
            continue
        p = e.get("path", "")
        if not p:
            counts["no_path"] += 1
            continue
        filling = "sha8" not in e
        if filling and not fill_missing:
            counts["no_fingerprint"] += 1
            continue
        full = resolve_entry_path(p)
        if not full or not os.path.isfile(full):
            counts["missing_file"] += 1
            continue
        actual = sha_fn(full)
        if actual is None:
            counts["missing_file"] += 1
            continue
        if not filling:
            if actual == e.get("sha8"):
                counts["ok"] += 1
                continue
        try:
            age = now - os.path.getmtime(full)
        except OSError:
            counts["missing_file"] += 1
            continue
        if age < settle_minutes * 60:
            counts["deferred"] += 1
            continue
        updates.append((e, e.get("sha8"), actual))
        counts["filled" if filling else "stale"] += 1
    return updates, counts


def refresh_apply(manifest_path, doc, updates):
    """先深拷贝对账（差异越出 sha8 即 raise·⛔不落盘），合格才走 apply_changes 三件套。"""
    before = copy.deepcopy(doc)
    for e, _old, new in updates:
        e["sha8"] = new
    bad = diff_outside_sha8(before, doc)
    if bad:
        raise RuntimeError("refresh 腿越界（未写盘）：%s" % bad)
    return apply_changes(manifest_path, doc, [], [],
                         refreshed=[e.get("path", "") for e, _o, _n in updates])


def run_selftest():
    """隔离夹具（⛔铁律-014）：合成数据全流程演练，不碰真 manifest。"""
    import tempfile
    today = "2026-09-10"
    results = []

    def t1():   # 条目形态
        e = build_entry("zzz_probe_fixture", today)
        assert e["path"] == os.path.join(ARCHIVE, "脚本中心", "zzz_probe_fixture"), e["path"]  # build_entry 本征绝对形态(HOME动态构造·源码无机器名)
        assert e["family"] == "待分类" and e["in_package"] is False
        assert e["deployed_wb"] is False and e["events"] == [] and e["event"] is None
        assert set(e.keys()) == set(SCHEMA_KEYS), set(e.keys()) ^ set(SCHEMA_KEYS)
        assert tuple(e.keys()) == SCHEMA_KEYS
        assert e["note"].startswith(AUTO_TAG) and e["note"].endswith(today)
        return 1
    results.append(("T1 条目形态（键集/键序 = 既有 schema · fail-closed 默认 · 路径归一）", 1, t1))

    def t2():   # sha8
        d = tempfile.mkdtemp()
        p = os.path.join(d, "h.py")
        open(p, "w").write("abc")
        assert sha8(p) == hashlib.sha256(b"abc").hexdigest()[:8]
        shutil.rmtree(d)
        return 1
    results.append(("T2 sha8 = sha256[:8]（与 manifest 既有口径一致）", 1, t2))

    def t3():   # 成熟期闸门
        d = tempfile.mkdtemp()
        fresh = os.path.join(BASE, "_zzz_fresh_probe.py")  # 测试探针·运行时自建自删·端用户态不存在（非部署契约）
        open(fresh, "w").write("x")
        try:
            os.utime(fresh, (time.time() - 10, time.time() - 10))
            skip = (time.time() - os.path.getmtime(fresh)) < SETTLE_MINUTES * 60
        finally:
            os.unlink(fresh)
            shutil.rmtree(d)
        assert skip is True
        return 1
    results.append(("T3 成熟期闸门（mtime 10 秒前 → 本轮跳过·铁律-014 活跃不介入）", 1, t3))

    def t4():   # 盖章判定
        assert is_auto_owned({"note": AUTO_TAG + "·属性待补 2026-09-10"}) is True
        assert is_auto_owned({"note": "手写的说明"}) is False
        assert is_auto_owned({"note": ""}) is False
        assert is_auto_owned({"family": "守卫"}) is False
        return 1
    def t5():   # 显式入册：域内脚本机械构造（路径/名/sha8 全由脚本算·⛔不靠 AI 手抄 JSON）
        root = os.path.expanduser("[记忆共享中心]")
        d = os.path.join(root, "自定义层", "_registrar_probe")
        os.makedirs(d, exist_ok=True)
        fp = os.path.join(d, "probe_script.py")
        try:
            with open(fp, "w") as f:
                f.write("print(1)\n")
            e = build_entry_at(fp, "2026-09-18")
            assert e["path"] == fp, e["path"]
            assert e["name"] == "probe_script.py" and e["sha8"] == sha8(fp), e
            assert e["family"] == "待分类" and "待补" in e["note"], e["note"]
        finally:                                        # 副作用自清理（§3.0·5 纪律⑤）
            if os.path.isfile(fp):
                os.remove(fp)
            if os.path.isdir(d):
                os.rmdir(d)
        return 1

    def t6():   # 负例：域外路径必须被拒——猜写域外地址=造出永久找不到的条目
        try:
            build_entry_at("/tmp/outside_probe.py", "2026-09-18")
        except ValueError as ex:
            assert os.path.expanduser("[记忆共享中心]") in str(ex), ex
            return 1
        raise AssertionError("域外路径未被拒绝＝会写出假地址")
    results.append(("T4 盖章判定（只有本器造的条目可被退役回路撤除·手工条目免疫）", 1, t4))
    results.append(("T5 显式入册·域内路径机械构造（含副作用自清理）", 1, t5))
    results.append(("T6 负例·域外路径拒绝（不猜写地址）", 1, t6))

    def t7():   # dev-retire 腿夹具（注入假仪器·⛔不碰真 git/真 manifest·v1.2）
        doc = {"scripts": [
            {"path": os.path.join(ARCHIVE, "脚本中心", "gone_guard.py")},
            {"path": os.path.join(ARCHIVE, "脚本中心", "alive.py")},
            {"path": os.path.join(ARCHIVE, "脚本中心", "orphan_x.py")},
        ]}
        fake_alive = lambda x: "alive" in x
        fake_ev = lambda b: ["脚本中心/守卫/gone_guard.py"] if b == "gone_guard.py" else []
        ret, held = dev_retire_plan(doc, alive_fn=fake_alive, evidence_fn=fake_ev,
                                    delete_fn=lambda p: [],
                                    repo_wide_fn=lambda b: 5)  # orphan_x 实体在别处=5·保持"无落点有实体→留"
        if not ([q for q, _ in ret] == [os.path.join(ARCHIVE, "脚本中心", "gone_guard.py")] and held == [os.path.join(ARCHIVE, "脚本中心", "orphan_x.py")]):
            raise AssertionError("基础三态错(撤有证据/活不动/无证据保留)")
        ret2, _ = dev_retire_plan(doc, alive_fn=fake_alive, evidence_fn=lambda b: ["x"],
                                  delete_fn=lambda p: [])
        if not (len(ret2) == 2 and all("alive" not in q for q, _ in ret2)):
            raise AssertionError("变异负例1失守(证据恒真时活件仍须不动)")
        ret3, held3 = dev_retire_plan(doc, alive_fn=fake_alive, evidence_fn=lambda b: None,
                                      delete_fn=lambda p: [])
        if not (ret3 == [] and len(held3) == 2):
            raise AssertionError("变异负例2失守(仪器没跑成须全保留零撤)")
        return 1
    results.append(("T7 dev-retire 腿（有证据撤/无证据留报警/仪器未跑成零撤×变异负例×2）", 1, t7))
    def t8():   # v1.3 三态裁级夹具
        doc = {"scripts": [{"path": os.path.join(ARCHIVE, "脚本中心", "ghost_a.py")}, {"path": os.path.join(ARCHIVE, "脚本中心", "ghost_b.py")}]}
        ret, held = dev_retire_plan(doc, alive_fn=lambda x: False, delete_fn=lambda p: [],
                                    evidence_fn=lambda b: [], repo_wide_fn=lambda b: 0 if b == "ghost_a.py" else 3)
        return ([q for q, _ in ret] == [os.path.join(ARCHIVE, "脚本中心", "ghost_a.py")] and held == [os.path.join(ARCHIVE, "脚本中心", "ghost_b.py")]
                and ret[0][1].startswith("RETIRED"))
    results.append(("T8 三态裁级（零实体退役撤/实体在别处留）", 1, t8))

    def t11():  # v1.5 第四态：精确路径有 git 删除提交 → 撤（2026-11-11 四条死径的自证通道）
        doc = {"scripts": [
            {"path": os.path.join(ARCHIVE, "脚本中心", "t_tests", "live_stub.py")},   # 中心无落点·全仓有同名副本
            {"path": os.path.join(ARCHIVE, "脚本中心", "t_tests", "dead_stub.py")},   # 同上，但登记路径本身有删除提交
            {"path": os.path.join(ARCHIVE, "脚本中心", "t_tests", "ghost_new.py")},   # 无删除提交（未跟踪过）→ 仍走零实体裁级
            {"path": os.path.join(ARCHIVE, "脚本中心", "t_tests", "broken_probe.py")},  # 删除证据仪器没跑成 → 保留
        ]}
        def delp(p):
            if "dead_stub" in p:
                return ["fac65e5"]
            if "broken_probe" in p:
                return None
            return []
        ret, held = dev_retire_plan(doc, alive_fn=lambda x: False, evidence_fn=lambda b: [],
                                    delete_fn=delp,
                                    repo_wide_fn=lambda b: 0 if "ghost_new" in b else 2)
        got = dict(ret)
        if sorted(got) != [os.path.join(ARCHIVE, "脚本中心", "t_tests", "dead_stub.py"),
                           os.path.join(ARCHIVE, "脚本中心", "t_tests", "ghost_new.py")]:
            raise AssertionError("第四态集合错：应撤 dead_stub(删除提交)+ghost_new(零实体)，实际 %s" % sorted(got))
        if "git删除提交" not in got[os.path.join(ARCHIVE, "脚本中心", "t_tests", "dead_stub.py")]:
            raise AssertionError("撤销理由未标精确路径删除证据（两本账无从核对）")
        if sorted(held) != [os.path.join(ARCHIVE, "脚本中心", "t_tests", "broken_probe.py"),
                            os.path.join(ARCHIVE, "脚本中心", "t_tests", "live_stub.py")]:
            raise AssertionError("误撤/漏留：本路径无删除史而全仓有实体者不得撤；删除仪器故障(None)必须保留（实际 held=%s）" % held)
        return 1
    results.append(("T11 第四态（精确路径 git 删除提交→撤·同名实体在别处/仪器故障不撤）", 1, t11))


    def t9():   # v1.4 sha8 refresh 腿：四态判定 + 越界保护（合成夹具·不碰真 manifest）
        d = tempfile.mkdtemp()
        try:
            f1 = os.path.join(d, "a.py")
            f2 = os.path.join(d, "b.py")
            open(f1, "w").write("AAA")
            open(f2, "w").write("BBB")
            doc = {"scripts": [
                {"path": f1, "name": "a.py", "sha8": "deadbeef", "family": "守卫"},
                {"path": f2, "name": "b.py", "sha8": sha8(f2), "family": "守卫"},
                {"path": os.path.join(d, "gone.py"), "name": "gone.py", "sha8": "00000000"},
                {"path": f1, "name": "a2.py"},
            ]}
            ups, c = refresh_plan(doc, settle_minutes=0)
            want = {"ok": 1, "stale": 1, "deferred": 0, "filled": 0, "no_fingerprint": 1,
                    "missing_file": 1, "no_path": 0}
            assert c == want, c
            assert len(ups) == 1 and ups[0][0]["path"] == f1, ups
            assert ups[0][1] == "deadbeef" and ups[0][2] == sha8(f1), ups
            # plan 阶段不得改账（dry-run 语义）
            assert doc["scripts"][0]["sha8"] == "deadbeef", "plan 就写盘=越权"
            # 越界真尺：深拷贝前后只许 sha8 变；顺手改属性列必须被抓
            b4 = copy.deepcopy(doc)
            doc["scripts"][0]["sha8"] = sha8(f1)
            assert diff_outside_sha8(b4, doc) is None, "合格改动被误判越界"
            doc["scripts"][1]["family"] = "被偷改"
            bad = diff_outside_sha8(b4, doc)
            assert bad and "family" in bad, bad
            doc["scripts"][1]["family"] = "守卫"
            del doc["scripts"][3]["name"]
            bad2 = diff_outside_sha8(b4, doc)
            assert bad2 and "键集" in bad2, bad2
        finally:
            shutil.rmtree(d)
        return 1
    results.append(("T9 sha8 refresh 四态判定＋plan零写＋越界真尺（属性列/键集被动必被抓）", 1, t9))

    def t10():  # v1.4 负例：成熟期内不介入 + 刷后幂等二跑（⛔反复刷账）
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, "c.py")
            open(f, "w").write("CCC")
            os.utime(f, (time.time() - 10, time.time() - 10))
            doc = {"scripts": [{"path": f, "name": "c.py", "sha8": "00000000"}]}
            ups, c = refresh_plan(doc, settle_minutes=30)
            assert not ups and c["deferred"] == 1, (ups, c)
            ups2, c2 = refresh_plan(doc, settle_minutes=0)
            assert len(ups2) == 1 and c2["stale"] == 1, (ups2, c2)
            doc["scripts"][0]["sha8"] = ups2[0][2]          # 模拟写盘后
            ups3, c3 = refresh_plan(doc, settle_minutes=0)
            assert not ups3 and c3["ok"] == 1, (ups3, c3)
        finally:
            shutil.rmtree(d)
        return 1
    results.append(("T10 负例·成熟期内零刷＋刷后二跑归零（幂等·⛔每轮重复写共享台账）", 1, t10))

    def t12():  # v1.5 fill 腿：write-if-missing 语义 + 真尺只放行"新增 sha8 一键"
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, "old_schema.py")
            open(f, "w").write("OLD")
            os.utime(f, (time.time() - 100, time.time() - 100))
            entry = {"path": f, "name": "old_schema.py",
                     "deployed_wb": True, "in_package": False}
            doc = {"scripts": [dict(entry)]}
            # ① 开关关（默认）：只计数，⛔不动结构——常态下不改他人条目
            ups0, c0 = refresh_plan(doc, settle_minutes=0)
            assert not ups0 and c0["no_fingerprint"] == 1 and c0["filled"] == 0, (ups0, c0)
            # ② 开关开：唯一允许的产出=新增 sha8 一键，old=None
            ups1, c1 = refresh_plan(doc, settle_minutes=0, fill_missing=True)
            assert len(ups1) == 1 and ups1[0][1] is None, ups1
            assert c1["filled"] == 1 and c1["no_fingerprint"] == 0, c1
            assert doc["scripts"][0].keys() == entry.keys(), "plan 阶段不得写盘"
            # ③ 真尺必须放行合规 fill，并拦住"顺手多加一个键"
            before = copy.deepcopy(doc)
            doc["scripts"][0]["sha8"] = ups1[0][2]
            assert diff_outside_sha8(before, doc) is None, "合规 fill 被误判越界"
            doc["scripts"][0]["family"] = "守卫"
            bad = diff_outside_sha8(before, doc)
            assert bad and "键集越界" in bad, bad
            del doc["scripts"][0]["family"]
            del doc["scripts"][0]["deployed_wb"]          # 删键同样越界（fill 只加不减）
            bad2 = diff_outside_sha8(before, doc)
            assert bad2 and "键集越界" in bad2, bad2
            # ④ 幂等：补过之后再跑=ok，⛔不重复写他人条目
            doc2 = {"scripts": [dict(entry, sha8=sha8(f))]}
            ups2, c2 = refresh_plan(doc2, settle_minutes=0, fill_missing=True)
            assert not ups2 and c2["ok"] == 1 and c2["filled"] == 0, (ups2, c2)
            # ⑤ 死开关负例（v1.5 首病例）：入口不传 fill_missing ⇒ 开关形同虚设
            #    判据=同一 doc 两种调用的读数必须不同；相同=开关没接线。
            doc3 = {"scripts": [dict(entry)]}
            a = refresh_plan(doc3, settle_minutes=0)[1]
            b = refresh_plan(doc3, settle_minutes=0, fill_missing=True)[1]
            assert a["no_fingerprint"] == 1 and b["filled"] == 1, (a, b)
        finally:
            shutil.rmtree(d)
        return 1
    results.append(("T12 fill 腿 write-if-missing＋真尺只放行新增sha8＋开关接线自证（⛔死开关）", 1, t12))

    def t13():  # v1.6 负例：解析域必须与 cwd 无关（律四族第五例·cwd 泄漏根治自证）
        import tempfile as _tf
        decoy_dir = _tf.mkdtemp()
        probe = "_zzz_cwd_probe.py"
        true_f = os.path.join(BASE, probe)
        decoy_f = os.path.join(decoy_dir, probe)
        cwd0 = os.getcwd()
        try:
            with open(true_f, "w", encoding="utf-8") as f:
                f.write("TRUE")
            with open(decoy_f, "w", encoding="utf-8") as f:
                f.write("DECOY")
            os.chdir(decoy_dir)
            r_here = resolve_entry_path(probe)
            os.chdir(cwd0)
            r_there = resolve_entry_path(probe)
            # ① 同一条目在两个 cwd 下必须解析到同一实体（v1.5 前：站错目录=换答案）
            assert r_here == r_there == true_f, (r_here, r_there, true_f)
            # ② 假绿方向负例：cwd 下的同名文件不得被选中（选中=拿错文件算 sha8 还能"一致"）
            assert sha8(r_here) == sha8(true_f) and sha8(r_here) != sha8(decoy_f), "命中了别处的同名文件"
            # ③ 解析不到实体的相对方言必须返回 None（⛔返回一个不存在的字符串冒充已解析）
            assert resolve_entry_path(os.path.join(ARCHIVE, "脚本中心", "_zzz_no_such_entity_xyz.py")) is None
        finally:
            os.chdir(cwd0)
            for f in (true_f, decoy_f):
                if os.path.isfile(f):
                    os.remove(f)
            shutil.rmtree(decoy_dir, ignore_errors=True)
        return 1
    results.append(("T13 负例·解析与cwd无关＋同名decoy不被命中＋解析失败返None（v1.6 cwd泄漏根治）", 1, t13))

    ok = 0
    for title, expect, fn in results:
        try:
            got = fn()
        except AssertionError as ex:
            got = "断言失败: %s" % ex
        good = (got == expect)
        ok += bool(good)
        print("  %s %s" % ("✅" if good else "❌", title))
        if not good:
            print("       期望 %s / 实得 %s" % (expect, got))
    print("自测 %d/%d %s" % (ok, len(results), "全绿" if ok == len(results) else "有红"))
    return 0 if ok == len(results) else 1



# ── dev-retire 腿（v1.2 · 2026-10-15 批D机制缺口：registrar 原扫描域=中心易失件，
#    主线批次搬迁产生的 manifest 死径无人管辖→T6 常红。本腿只撤「有搬家证据」的死径：
#    basename 在 中心 git 跟踪层存在＝搬迁落点实证→撤；无证据→保留报警（需裁面 ⛔误撤）。
#    ⛔不挂 Stop 自动跑（沿用 v1.1 备注「扩域会让下次 Stop 批量自动写共享台账」之顾虑）——手动批用。──
def _dialect_alive(p):
    """manifest path 方言感知存活判据（ABS→HOME→档案根 三 base 全试·⛔单一base假死径·台账L0 609假数先例）。
    v1.4：三 base 规则上提至 resolve_entry_path（refresh 腿需要"活在哪"），本函数只判存在——两处同一真源。"""
    return resolve_entry_path(p) is not None

def _center_evidence(basename, repo=None):
    """中心 git 跟踪层里 basename 的落点列表（空=无证据；None=仪器没跑成⛔当无证据用）。"""
    repo = repo or ARCHIVE
    try:
        r = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=false",
                            "ls-files", "脚本中心"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as ex:
        print("[dev-retire] 证据仪器故障（按零撤处理·宁红不误撤）: %s" % ex, file=sys.stderr)
        return None
    if r.returncode != 0:
        return None
    return [x for x in r.stdout.splitlines() if os.path.basename(x) == basename]

def _repo_wide_entities(basename):
    """全仓（含未跟踪）数同名活文件（排除 .bak/备份/缓存/台账文档）。"""
    n = 0
    for dp, dns, fns in os.walk(ARCHIVE):
        dns[:] = [d for d in dns if d not in ('.git', '__pycache__', 'node_modules', '记忆琥珀', '发布库') and not d.startswith('.')]
        if basename in fns:
            f = os.path.join(dp, basename)
            if '.bak' not in f and '/bak' not in dp and '/_backup' not in dp:
                n += 1
    return n


def _git_delete_evidence(path, repo=None):
    """登记路径是否「曾被 git 跟踪且已有删除提交」——精确路径判据（v1.5 第四态证据）。

    为什么需要：v1.2/v1.3 两态证据都按 **basename** 找落点（搬迁/全仓零实体）。
    实测 2026-11-11 四条死径（l3_conclusion_guard_tests/ 族）卡在中间态：
      中心无同名落点（A 不成立）∧ 全仓有同名桩/夹具副本（C 不成立）→ 只能"保留报警"，
      而报警的收口动作是**抛给你裁**——台账里明明有一次 git 删除提交可自证其死（fac65e558），
      仪器却不查这一维。病名＝取证面窄于事实面（守卫编写规范 §3.9g 律四同族）。
    ⛔不用 basename 判删除（同名件遍布发布库副本，必误撤）——只用 manifest 里的原路径。

    返回 [短哈希,...]（空=无证据）；仪器没跑成返回 None（按保留处理·⛔把"没测到"当"确认没有"）。
    """
    repo = repo or ARCHIVE
    specs = [path]
    if path.startswith("个人AI档案/"):
        specs.append(path[len("个人AI档案/"):])
    for sp in specs:
        try:
            r = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=false", "log",
                                "--oneline", "--diff-filter=D", "--", sp],
                               capture_output=True, text=True, timeout=25)
        except (OSError, subprocess.TimeoutExpired) as ex:
            print("[dev-retire] 删除证据仪器故障（按无证据·保留处理）: %s" % ex, file=sys.stderr)
            return None
        if r.returncode != 0:
            print("[dev-retire] 删除证据仪器非零退出（rc=%d·保留处理）: %s"
                  % (r.returncode, r.stderr.strip()[:120]), file=sys.stderr)
            return None
        hits = [ln.split()[0] for ln in r.stdout.splitlines() if ln.strip()]
        if hits:
            return hits
    return []


def dev_retire_plan(doc, alive_fn=None, evidence_fn=None, repo_wide_fn=None, delete_fn=None):
    """返回 (可撤[(path,dst)], 保留报警[path])。证据不齐一律保留——宁红不误撤。"""
    alive_fn = alive_fn or _dialect_alive
    evidence_fn = evidence_fn or _center_evidence
    repo_wide_fn = repo_wide_fn or _repo_wide_entities
    delete_fn = delete_fn or _git_delete_evidence
    retired, held = [], []
    for e in doc.get("scripts", []):
        path = e.get("path", "") if isinstance(e, dict) else ""
        if not path or alive_fn(path):
            continue
        dst = evidence_fn(os.path.basename(path))
        if dst is None:
            held.append(path)  # 仪器没跑成≠确认无落点·按保留处理（⛔把"没测到"判成"确认没有"）
        elif dst:
            retired.append((path, dst[0]))
        else:
            del_ev = delete_fn(path)
            if del_ev is None:
                held.append(path)  # 同上：删除证据仪器没跑成，不猜
            elif del_ev:
                # v1.5 第四态：路径本身有 git 删除提交 = 该登记项已死（精确路径自证，非同名推断）
                retired.append((path, "RETIRED:git删除提交%s" % "/".join(del_ev[:2])))
            elif repo_wide_fn(os.path.basename(path)) == 0:
                # v1.3 三态裁级（2026-10-15 你令愿景最优根治）：无落点且**全仓零实体**＝已退役件
                # （如 soul_format_guard 全域无实体=登记幽灵）→ 可撤；实体在别处未归位 → 保留报警。
                retired.append((path, "RETIRED:全仓零实体(退役裁级)"))
            else:
                held.append(path)
    return retired, held


def main():
    ap = argparse.ArgumentParser(description="scripts_manifest 机械登记器（孤儿→入册 / 易失件→退役）")
    ap.add_argument("--apply", action="store_true", help="写入 manifest（默认 dry-run 只看不动）")
    ap.add_argument("--dry-run", action="store_true", dest="dry_run",
                    help="显式 dry-run（默认行为·只看不动）")
    ap.add_argument("--quiet", action="store_true", help="仅在「实际增撤」时打印（Hook 挂载用）")
    ap.add_argument("--settle-minutes", type=int, default=SETTLE_MINUTES)
    ap.add_argument("--manifest", default=MANIFEST)
    ap.add_argument("--add", nargs="*", default=[],
                    help="显式入册指定脚本路径（补偿发现域写死 开发工具/ 的盲区·默认 dry-run）")
    ap.add_argument("--dev-retire", action="store_true",
                    help="撤「死径且中心有搬家证据」条目（默认 dry-run·配 --apply 写盘·⛔不挂Hook自动跑）")
    ap.add_argument("--refresh", action="store_true",
                    help="追平 sha8 派生字段（v1.4·默认 dry-run·配 --apply 写盘·只碰 sha8 一个键·写后复验残留）")
    ap.add_argument("--fill-missing", action="store_true", dest="fill_missing",
                    help="配 --refresh：给旧 schema 缺 sha8 键的条目 write-if-missing 补键"
                         "（v1.5·皮叔 2026-11-11 令「按符合愿景全部推进」·一次性收敛 57%% 空白；"
                         "⛔默认关闭=⛔常态改他人条目结构，只在本开关显式开启时补，且唯一允许的新增键=sha8）")
    ap.add_argument("--self-test", action="store_true", dest="self_test")
    args = ap.parse_args()

    if args.self_test:
        print("=== manifest_registrar.py 自测夹具 ===")
        return run_selftest()

    # fail-loud（出包台账治理工单 T4·2026-10-02·Qoder CN）：manifest 不存在 = 登记器前提缺失，
    #   硬退出非零并指名路径，⛔不以 [SKIP]+rc=0 静默空转（旧逻辑把 FileNotFoundError 吞进计划阶段
    #   except→[SKIP]，真身仅因 manifest 与自身同目录才掩盖；任何非同目录安装（如 脚本中心/ 派生副本）
    #   默认 MANIFEST 解析到不存在的 sibling→静默 SKIP 空转＝病例①根因）。
    if not os.path.exists(args.manifest):
        print("🔴 manifest 不存在（fail-loud·非静默SKIP）：%s" % args.manifest, file=sys.stderr)
        return 2

    if args.add:
        today = datetime.date.today().isoformat()
        doc = json.load(open(args.manifest, encoding="utf-8"))
        known = {e.get("path") for e in doc.get("scripts", []) if isinstance(e, dict)}
        todo = []
        for a in args.add:
            try:
                e = build_entry_at(a, today)
            except ValueError as ex:
                print("🔴 拒绝入册：%s" % ex)
                continue
            if e["path"] in known:
                print("ℹ️ 已在册，幂等跳过：%s" % e["path"])
                continue
            todo.append(e)
            print("拟入册：%s → %s（sha8=%s·属性待补）" % (e["name"], e["path"], e["sha8"]))
        if not todo:
            return 0
        if not args.apply:
            print("（dry-run·加 --apply 才写盘）")
            return 0
        n_add, _ = apply_changes(args.manifest, doc, todo, [])
        print("✅ 显式入册 %d 条" % n_add)
        return 0

    if args.refresh:
        doc = json.load(open(args.manifest, encoding="utf-8"))
        # v1.5：fill_missing 必须**同时**接到入口与写后复验两把尺子上。
        # 病（本轮自逮·律四取证面第三例）：v1.5 首版把开关只挂在 argparse 上，
        # 函数默认 False ⇒ 加不加 --fill-missing 读数完全一样＝**死开关**（假配置）。
        # 死开关比没开关更坏：读的人会以为「已经试过补键这条路」。
        updates, c = refresh_plan(doc, args.settle_minutes, fill_missing=args.fill_missing)
        print("sha8 对账：待刷 %d / 其中补键 %d / 账实一致 %d / 未成熟(活跃不介入) %d / "
              "无指纹键 %d / 实体缺失 %d / 无path %d"
              % (c["stale"] + c["filled"], c["filled"], c["ok"], c["deferred"],
                 c["no_fingerprint"], c["missing_file"], c["no_path"]))
        for e, old, new in updates[:15]:
            print("   %s %s  %s → %s" % ("+" if old is None else "~",
                                         str(e.get("path", ""))[-62:], old, new))
        if len(updates) > 15:
            print("   …（共 %d 条）" % len(updates))
        if not updates:
            print("REFRESH healed=0 deferred=%d orphan=0 ok=%d nofp=%d missfile=%d filled=0"
                  % (c["deferred"], c["ok"], c["no_fingerprint"], c["missing_file"]))
            return 0
        if not args.apply:
            print("（dry-run·加 --apply 才写盘——台账长期烂就是这么攒下来的）")
            print("REFRESH healed=0 deferred=%d orphan=%d ok=%d nofp=%d missfile=%d filled=%d"
                  % (c["deferred"], c["stale"], c["ok"], c["no_fingerprint"], c["missing_file"],
                     c["filled"]))
            return 1
        try:
            refresh_apply(args.manifest, doc, updates)
        except Exception as ex:
            print("🔴 refresh 失败（fail-loud·⛔不得读成 OK）：%s: %s" % (type(ex).__name__, ex),
                  file=sys.stderr)
            return 2
        # 写后真尺：重读落盘件重跑判据，残留必须归零（改过≠改对）
        # v1.5 同口径复验：开关开着时残留判据也必须含 fill，否则「nofp 还有 227」会被读成
        #      「本轮没让它归零」而不是「它没归零」——判据与动作不同轴=假绿。
        left, c2 = refresh_plan(json.load(open(args.manifest, encoding="utf-8")),
                                args.settle_minutes, fill_missing=args.fill_missing)
        print("✅ sha8 追平 %d 条（其中补键 %d·值追平 %d）（.bak-autoreg＋台账 jsonl 随 "
              "apply_changes 三件套）·写后复验残留 %d"
              % (len(updates), c["filled"], c["stale"], len(left)))
        print("REFRESH healed=%d deferred=%d orphan=%d ok=%d nofp=%d missfile=%d filled=%d"
              % (len(updates), c2["deferred"], len(left), c2["ok"],
                 c2["no_fingerprint"], c2["missing_file"], c["filled"]))
        return 1 if left else 0

    if args.dev_retire:
        doc = json.load(open(args.manifest, encoding="utf-8"))
        retired, held = dev_retire_plan(doc)
        print("dev-retire：待撤 %d（有搬家证据）/ 保留报警 %d（无证据·待裁）" % (len(retired), len(held)))
        for pth, dst in retired:
            print("   - %s → %s" % (pth[:70], dst[:56]))
        for pth in held:
            print("   ⚠️保留 %s（中心无落点证据·⛔不撤）" % pth[:70])
        if not retired:
            return 0
        if not args.apply:
            print("（dry-run·加 --apply 才写盘）")
            return 0
        _, n = apply_changes(args.manifest, doc, [], [p for p, _ in retired])
        print("✅ dev-retire 写盘：撤 %d 条（.bak-autoreg+台账 jsonl 随 apply_changes 三件套）" % n)
        return 0

    if G is None:
        if not args.quiet:
            print("[SKIP] guard_doc_consistency 不可用 → 无法判定孤儿（放行）")
        return 0

    try:
        doc, todo, retired = plan(args.manifest, args.settle_minutes)
    except Exception as ex:
        if not args.quiet:
            print("[SKIP] 计划阶段异常: %s: %s" % (type(ex).__name__, ex))
        return 0

    if not todo and not retired:
        if not args.quiet:
            print("✅ 无增无撤（sc_orphans 已清零 / 无易失件）——零副作用静默")
        return 0

    if not args.apply:
        print("dry-run（未写盘）：待入册 %d 项 / 待退役 %d 项" % (len(todo), len(retired)))
        for e in todo:
            print("   + %-46s family=%s in_package=%s" % (e["path"], e["family"], e["in_package"]))
        for p in retired:
            print("   - %s（本器盖章条目·磁盘已消失）" % p)
        return 0

    try:
        n_add, n_ret = apply_changes(args.manifest, doc, todo, retired)
    except Exception as ex:
        print("[ERR] 写入失败（未落盘）: %s: %s" % (type(ex).__name__, ex), file=sys.stderr)
        return 0
    print("✅ 机械登记：入册 %d 项 · 退役 %d 项（新条目 in_package=False 默认不进包）" % (n_add, n_ret))
    for e in todo:
        print("   + %s" % e["path"])
    for p in retired:
        print("   - %s" % p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
