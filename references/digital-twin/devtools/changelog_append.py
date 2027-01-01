#!/usr/bin/env python3
# TRUTH_OF: 脚本中心/守卫/changelog_append.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
# -*- coding: utf-8 -*-
"""changelog_append.py v1.9.5 — 变更日志唯一合法写入口（append-only 账本协议）

根因（2026-08-23 DSH 三明智 L2 判定）：变更日志.md 曾被 444 幽灵权限锁定——
守卫家族全量 grep 无任何 chmod 机制 = 无主锁状态（ctime 已被现场解锁覆盖·归因永久不可考，
这恰好证明：无所有者的锁 = 不可调试的状态）。危害链条：合法追加被拒 → 各端 AI 各自解锁
（姿势漂移）或干脆不记（学习闭环断血）。

第一性原理：要保护的是【历史不可篡改】，不是【文件不可触碰】。

三层防线分工（各管一种坏事·互不越权）：
  git              → 管【改历史】（diff/log 永久可查·事后审计兜底）
  changelog_guard  → 管【漏记录】（--check 内容层检测·既有机制不动）
  本脚本           → 管【写入语义】（账本常态 444 · 校验→按需解锁→追加→try/finally 回锁）

v1.9 新增（2026-12-03 Qoder Desktop·皮叔令「授权你推进」）：**行级隔离提交**。
  病根：中央账本是"多窗共写的一格"，而 git 的 pathspec 粒度是**文件**不是行——A 端追加的行
  还没 commit，B 端 `git commit --only 变更日志.md` 就把 A 的未定稿一并带走（2026-12-02 实证：
  amend 卷入他窗 7 件；--only 后仍空提交）。既然 layout 改分片要动 20+ 消费方（#C0141 双本账风险）
  且包面三处登记（manifest）也吃这个路径，隔离就改在**提交对象层**做：
  HEAD 取账本原样 → 只拼自己的行 → hash-object → 临时索引 read-tree/write-tree →
  commit-tree → update-ref CAS（失败重试 3 次）。⛔不碰共享索引（＝不抢 index.lock），
  ⛔不改他人行（他人未提交行继续留在工作树，由其本人自己提），⛔不在无 git／游离 HEAD／
  HEAD 无此账本时凭空造提交（一律显形 SKIPPED·非静默）。
  刹车：`--no-commit` 回退 v1.8 行为；env `BLUOTUO_CHANGELOG_NO_COMMIT=1` 整腿停用。
  补登既有未提交行：`--claim <本行独有标记>`（可重复），只提自己的行不追加新行。

v1.9.1 新增（2026-12-03 验收窗 D3／D4 必修·Qoder Desktop）：** plumbing 两把锁孔补齐**。
  v1.9 把提交搬到了对象层，代价是这笔提交**不经 git  porcelain**，于是漏了两件事：
  ① **D4 幻影暂存**：update-ref 只推进 ref 不推进共享索引 ⇒ 索引里账本仍是旧 HEAD blob，
     `git status` 出现 `MM`、`git diff --cached` 里刚入账那一行的前缀是 `-`＝幻影删除，
     此后一次不带 pathspec 的提交就能把刚入库的账行真删掉（本需求要治的坏由工具自己造）。
     实测复现两次：09:16:57（index=0c8576dab≠HEAD=714792386）／11:00（index=714792386≠HEAD=6590562ca，
     staged 删除 1 行）。修＝`_align_index()` 条件式对齐到**当前 HEAD blob**（⛔对齐到本笔 blob：
     CAS 后他窗可能又提了账本，对齐本笔会再造幻影）；仅当索引现值==提交前 HEAD blob 才写，
     否则 ⚠️KEEP 不覆盖他人 staged（C7 负例）；⛔删 .git/index、⛔自抢 index.lock（交 git 自己排队）。
  ② **D3 回读盲区**：plumbing 不触发 post-commit ⇒ 最该被回读的账本提交恰好 0 覆盖
     （实测台账对 83d6409d5 命中 0）。修＝`_notify_selfcheck()` 在提交成功后显式调
     `post_commit_selfcheck.py --rev <新> --via changelog_plumbing`，同判据同台账、靠 detail
     里的 `via=` 与 hook 触发记录分源（⛔改 guard_invocation_logger 的 trigger_source 枚举——
     该件在盘 58 副本，且其枚举语义由消费方 evolution_deviation.py 持有）。
  新增两道刹车（各一腿，互不影响）：`BLUOTUO_CHANGELOG_NO_INDEX_ALIGN=1`、
  `BLUOTUO_CHANGELOG_NO_SELFCHECK=1`。夹具 18→**23**（C6 索引≡HEAD／C7 他人 staged 必 KEEP／
  C8 对齐刹车／C9 台账可回指记录／C9b 回读刹车对偶——C9 用**替身 logger**，⛔让隔离测试
  往真仓台账灌测试行）。入口名 `--selftest` 与 `--self-test` 两种拼法都认（D7）。

v1.9.2 新增（2026-12-03 验收窗 D16·Qoder Desktop）：**对齐腿抢锁退避重试**。
  病（D4 的残留面）：本件其余腿全在对象层⛔碰共享索引，唯独对齐腿要写 `.git/index`
      ⇒ 天然与并发写者抢 `index.lock`。活体证据＝间歇失败 1/2，不是必失败：
      12:39 `45761d2a7` 撞锁落 🔴 并回落幻影 `MM`；12:46 `49ac9f595` 同腿 `ALIGNED`。
      ⛔把"偶尔能过"当已修——同一段码两种结果＝撞没撞上锁窗口是运气，不是机制。
  修＝3 次、0.3s 起指数退避（0.3→0.6，最坏多花 0.9s），**末次仍失败才落 🔴**，
      失败行照旧保留可动手法提示；中间每次失败显形 `⏳ 第 n/3`（⛔把退避睡成静默）。
      ⛔删锁、⛔绕锁、⛔为过闸删掉对齐腿（删腿＝把 D4 请回来）。
      重试前重读索引现值再判（等待窗口内他窗可能刚 staged 自己的内容＝⛔覆盖他人暂存；
      此分支为防御性设计，本机无法确定性复现，标🟡AI推断未过夹具）。
  夹具 23→**25**：C10 撞锁后放锁⇒`ALIGNED·重试后成功`（**等子进程真打出 ⏳ 才放锁**，
      ⛔用墙上时钟猜窗口——首跑就被本机 ~0.9s 的子进程开销骗过，假红一次），
      C11 重试耗尽负例（三次全败⇒末次才 🔴＋仍 COMMIT 不回滚＋退避睡满 ≥0.85s＋⛔未删他人锁）。

v1.9.4 修订（2026-12-03 验收窗 D16 三轮·**本件所有派生数只用落盘件重算**）：
  ⚠️ 撤回：v1.9.3 段所写「窗1＝49 窗／在场 40.6%／max 37.00」「窗2＝32 窗／在场 53.9%／p95 35.40／max 38.78」
     系**各进程内存自算**的读数，其落盘件后来被同名第二轮 `"w"` 截断续写（`d16-lock-samples-20261203.jsonl`
     现为两窗混合残留）⇒ 第三者按任何合并约定都重算不出这组数，**一律作废**（作废登记见 `守卫编写规范.md`
     v1.2.352／v1.2.355；同族第二次，L70 曾自记过一次）。**可用值**＝件A 在场率 **30.96%（465/1502）**，
     件B 的 35.91% 因混合残留只作量级旁列、⛔当结论引用。
  **合并约定（写死，⛔换口径不改标签）**：采样粒度 0.20s；同窗判定＝相邻在场样本 t 差 ≤ **0.30s**
     （=1.5×粒度；容差取 0.20s 恰等于步进，浮点比较下每条在场样本会各成一窗——实跑曾因此把 17 窗算成 213 窗，
     那是边界条件错不是现场变了，故另以 0.40s 做敏感性对照，两档结论一致）；窗长＝(末t−首t)+0.20s；
     件尾仍 p=1 的窗标 `≥` 计下界、单列不并入 max；在场率＝本件 p=1 行数／本件总行数（⛔跨件加总）。
     另有三条语义必须写在正文（此前只在 `d16_lock_recount.py:41` 注释里＝第二本账）：
     a) **`p=0` 不立即闭合**：相邻两条在场样本之间允许 ≤tol 的采样空洞仍算同一窗，闭合只发生在差 >tol 或文件结束；
     b) **分位估算器＝`int(round(q*(n-1)))` 取序位**（非插值）——第三者改用手性线性插值会得 p50 22.08／p95 34.56
        而非本件的 19.80／34.80，那是估算器不同，⛔读成数据不同；
     c) **tol=0.21 恰得 49 窗**：被作废的那个「49」正是以一步为界的退化口径产物（同 213 窗那次同一个坑），
        后人按 tol≈0.21 重算得 49 时⛔据此判「撤回是错的」。
  **只用落盘件的重算结果**（第三者复算命令，全只读、⛔需再采样）：
     `python3 [记忆共享中心]/脚本中心/logs/test-evidence/d16_lock_recount.py`
     数据截止＝2026-12-03 13:29:35–14:03:15 三窗采样，⛔当永久基线（高并发时段外分布可能不同，引用必带截止日）：
    件A `d16-lock-samples-135815.jsonl`（窗3 13:58:15→14:03:15·1502 样本·唯一文件名·可归窗）
        ⚠️ 同目录另有**采样器自算摘要** `d16-lock-holds-135815.txt`（p50 2.20／p95 31.40／mean 5.66），与本行
        **recount 口径**（p50 2.00／p95 19.80／mean 5.46）不同源不同估：前者按采样器进程内连续游程，后者按上述
        ≤0.30s 容差合并＋序位估算器。两套并存且互指＝刻意留痕，⛔当两份真值；汇总数以本行 recount 口径为准。
        ＝在场 465（**30.96%**）；窗数 17（容差 0.30s 与 0.40s 同为 17，结论不敏感）；
         窗长 min 0.20／p50 2.00／**p95 19.80**／p99=max **31.20**／mean 5.46s；
         覆盖率 ≤0.9s 24%｜≤3s 76%｜**≤5s 82%｜≤6s 82%｜≤8s 82%｜≤10s 82%**｜≤16s 88%｜≤40s 100%。
    件B `d16-lock-samples-20261203.jsonl`（4500 样本·t 0→899.8·**混合残留，不可归窗**，仅作量级旁证）
        ＝在场 1616（**35.91%**）；容差 0.30s＝44 窗 p50 2.40／**p95 34.80**／max **38.58**，≤6s 36/44＝82%；
          容差 0.40s＝42 窗 p50 2.40／p95 35.39／max 38.58，≤6s 34/42＝81%（与验收窗自算 39–44 窗同量级）。
  结论（照落盘分布说，⛔糊话）：**分布仍双峰**（短簇右界 **4.80 件A／5.60 件B**，长尾下界 **14.40 件A／16.00 件B**，
  其间零窗；旧写作 5.81／16.40 属已作废那组，15:2x 同轮改净），
    **cap 6.0s 与 8.0s 覆盖率相同＝81–82% 的锁窗；尾部 18–19%（长 14.4–38.58s，含验收窗亲采 24.4s）仍落 🔴**。
    ⇒ 上限不是"覆盖现场量级"，只是覆盖短簇。**皮叔 2026-12-03 定案（本件按此收口，⛔重开讨论）**：
    ②**不放宽 KEEP**＝长尾（18–19%，实测 14.4–38.58s）不自作主张分辨「索引滞后／他人暂存」，
      一律靠 🔴 行打印的人工出口 `git update-index --cacheinfo <blob>,<账本>` 处置（放宽＝可能覆盖真在制的人，
      属安全放宽，已由人拍不放宽 ⇒ C13 的幻影不自愈是**设计内代价**，⛔再当 bug 提）；
    ③**持锁方转单**＝病根在 syslog watch／auto-backup 的 `git add -A` 在 20 万文件级工作树上单次持锁 11–39s，
      已立宿主卡 `自定义层/待完成工作/2026-12-03-持锁方git-add-A长持锁-watch-auto-backup归属窗-派单.md`
      归归属窗治（候选修法＝分路径 add／限时释放，⛔本件内定方案）。
  形态与夹具沿革（未变）：弃「固定次数×指数退避」改「轮询至锁消失＋硬上限 `ALIGN_LOCK_WAIT_S=8.0s`」
    （间隔 0.15→0.6s 封顶；固定次数下总预算是隐参数）；夹具 25→26→27→**28**（`SELFTEST PASS (28/28)`，39s）：
    C10 短簇量级锁窗后放⇒`ALIGNED·重试后成功`／C11 锁全程不放⇒上限用尽才 🔴＋仍 COMMIT＋锁仍在场／
    C12 恒假变异腿（env 压回旧 0.9s⇒必红，把"预算够不够"钉成尺）／C13 残留钉桩（🔴 后下一笔走 ⚠️KEEP，
    幻影不自愈）／C14 连续两把锁（仍 ALIGNED，⛔把 ⏳ 行数当判据）。

用法：
  python3 changelog_append.py --tool "DeepSeek Harness" --file "开发工具/xxx.py" \
      --version "vA→vB" --desc "一句话说明"
退出码：0 成功 | 2 输入校验拒绝（未触碰账本） | 3 IO/回锁失败/隔离提交失败（大声报错+手动恢复指引）
设计约束：纯 stdlib 零依赖（铁律-014 写入工具安全·append-only；坏不得堵死最后的人工通道）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import datetime
import os
import re
import stat
import subprocess
import sys
import tempfile
import time

# v1.0.1 根治（2026-10-07）：默认值曾硬编 ~/变更日志.md——该路径不存在，任何 cwd 裸调均 exit=3。
# 现改为「脚本自身位置派生 → 家目录锚兜底」：真源面（脚本中心/开发工具）派生命中，装机面兜底命中。
_SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
# 2026-10-20（Q4/#5·Win 反馈）：候选面曾只有「脚本旁」+「~/个人AI档案」两处——
#   非默认记忆中心（用户自命名/异盘/中文用户名）两处全落空 ⇒ exit=3 写不进。
#   修法=沿脚本位置上溯最多 4 级 + 显式 MC 环境变量 + 家目录默认，按序取第一个存在件；
#   仍然全空时沿用"脚本旁"（保持旧报错语义可诊断），⛔不静默新建账本。
def _walk_up_dirs(start, levels=4):
    cur = start
    out = []
    for _ in range(levels):
        cur = os.path.dirname(cur)
        if not cur or cur == os.path.dirname(cur):
            break
        out.append(cur)
    return out
# 账本根候选（顺序保持：脚本旁优先→env→上溯→作者兜底）
_ROOTS = [os.path.normpath(os.path.join(_SCRIPT_DIR, os.pardir))]
# 显式 MC 环境变量优先于目录上溯（2026-10-20 审查吸收：上溯可能先命中父目录里别人的账本）
_mc_env = os.environ.get("MEMORY_CENTER") or os.environ.get("MC_PATH")
if _mc_env:
    _ROOTS.append(os.path.expanduser(_mc_env))
for _d in _walk_up_dirs(_SCRIPT_DIR, 4):
    _ROOTS.append(_d)
_ROOTS.append(os.path.expanduser("[记忆共享中心]"))
# 每个根补两种布局：<root>/变更日志.md 与 <root>/记忆规则/变更日志.md
#   （2.2.8 上游反馈Bug2：安装包规则层账本落 <MC>/记忆规则/，旧候选只认根→fail(3)；作者本机账本在MC根故未暴露）
_CANDIDATES = []
for _r in _ROOTS:
    _CANDIDATES.append(os.path.join(_r, "变更日志.md"))
    _CANDIDATES.append(os.path.join(_r, "记忆规则", "变更日志.md"))
# 候选全空=不猜落点（write 段对不存在目标会 fail(3) 大声报错）
DEFAULT_TARGET = next((p for p in _CANDIDATES if os.path.exists(p)), "")
LOCK_MODE = 0o444
UNLOCK_MODE = 0o644


def fail(code, msg):
    print("[changelog_append]{}".format(msg), file=sys.stderr)
    sys.exit(code)


class Reject(Exception):
    """输入不合格——main() 转 exit 2（此时账本一个字节都没动）。"""


# v1.7(2026-11-13·Qoder Desktop 端童灵·本轮自踩实证)：成员切分须同时认**空格包 ASCII `+`**。
# 原式只认全角「＋」／无空格的 `A+B`／空格包全角逗号，而实际写入惯例是 `A.md + B.md`（键盘默认形态），
# 于是 `--file` 被当单成员 → 落一条 guard 无法按位绑定的合记行（读取侧 `changelog_guard.sh:414`
# 合记分支只认单一 `A→B` 区间，斜杠列版本绑定失败）→ 逐件假红。
# 本轮实证：中央账 09:45 行「守卫编写规范.md + 02-脚本家族实例/守卫家族实例.md + 03-进度看板.md
# | v1.2.311 / v1.1.51 / v1.230」让 `守卫家族实例.md` 被判「日志最后版本 v1.1.48」。
# 姿势：改写入侧不改造具（`changelog_guard.sh` 的 `+` 判定已把这类行标为多文件，问题只在写入口
# 没展开；⛔放宽读取侧绑定＝拆 v1.10 防跨键互灌的契约）。路径含 " + " 的极端输入会被切成多成员，
# 随即撞上「版本数≠成员数」exit 2 大声拒绝＝fail-closed，不静默造错账。
MEMBER_SPLIT_RE = r"＋|(?<=\S)\+(?=\S)|(?<=\s)\+(?=\s)|(?<=\S)，(?=\S)"


def _ver_tokens(s):
    if not s or s == "—":
        return []
    out = []
    for sg in [x.strip() for x in re.split(r"[／/,，]", s) if x.strip()]:
        ms = re.findall(r"(?:v|新建[→#-])?[0-9]+(?:\.[0-9]+){1,2}", sg)
        if not ms:
            continue
        tok = ms[-1]                                       # A→B 取末位=当前版
        tok = re.sub(r"^新建[→#-]", "", tok)
        out.append(tok if tok.startswith("v") else "v" + tok)
    return out


def esc_cells(s):
    """v1.8(2026-11-18) 列数保护：单元格内裸 ASCII 竖线会把 5 列行撑成 6 列，
    pre-commit md_table_shape_guard 当场判红（实证：desc 里「v1.2|2026-08-07」）。
    归口＝全角｜（本件既有惯例：版本分隔用／｜，见 --version 用法与 S9 夹具）。
    返回 (转义后文本, 转义处数)。"""
    out = s.replace("|", "｜")
    return out, s.count("|")


def build_rows(today, tool, file_, version, desc):
    """按成员逐行展开并绑定版本归属；单成员走原形态，零行为变化。"""
    today, tool = esc_cells(today)[0], esc_cells(tool)[0]
    members = [m.strip().lstrip("{[").rstrip("}]").strip()
               for m in re.split(MEMBER_SPLIT_RE, esc_cells(file_)[0]) if m.strip()]
    version = esc_cells(version)[0]
    desc = esc_cells(desc)[0]
    toks = _ver_tokens(version)
    if len(members) > 1 and version != "—" and not toks:
        # 静默填「—」= 版本被吃掉而账本照记「已记」——正是本件要根治的形态，⛔不允许。
        raise Reject("[拒写] --file 有 {} 个成员，但 --version「{}」解析不出任何版本 token"
                     "——无法绑定归属，请拆成多次调用".format(len(members), version))
    if len(members) > 1 and len(toks) not in (0, 1, len(members)):
        raise Reject("[拒写] --file 有 {} 个成员，但 --version 给出 {} 个版本 token {}"
                     "——无法按位绑定归属。请拆成多次调用，或使版本数=成员数"
                     .format(len(members), len(toks), toks))
    if len(members) > 1:
        return ["| {} | {} | {} | {} | {} |".format(
            today, tool,
            "{}({})".format(m, toks[0] if len(toks) == 1 else toks[i]) if toks else m,
            toks[0] if len(toks) == 1 else (toks[i] if toks else "—"),
            desc) for i, m in enumerate(members)]
    return ["| {} | {} | {} | {} | {} |".format(today, tool, file_, version, desc)]


def selftest():
    """v1.7 双向夹具：正例必展开／负例必拒／变异腿必退回单行／端到端真写盘。

    夹具只在本函数内改 MEMBER_SPLIT_RE（变异腿），生产 build_rows() 无测试分支。
    """
    import subprocess
    import tempfile
    today = "2026-11-13"
    results = []

    def chk(name, cond, detail=""):
        results.append((name, bool(cond), detail))

    old_re = MEMBER_SPLIT_RE
    try:
        # S1 本轮病灶形态：空格包 ASCII `+` 必按成员展开并按位绑版
        r = build_rows(today, "Qoder Desktop", "记忆蓝图/A.md + 记忆蓝图/B.md",
                       "v1.2.311／v1.1.51", "D")
        chk("S1 空格包+ 必展开并按位绑版",
            len(r) == 2 and "| 记忆蓝图/A.md(v1.2.311) | v1.2.311 |" in r[0]
            and "| 记忆蓝图/B.md(v1.1.51) | v1.1.51 |" in r[1], str(r))
        # S2 v1.6 全角「＋」形态照旧（⛔本次改动不得回退既有能力）
        r2 = build_rows(today, "T", "A.md＋B.md", "v1.0→v1.1／v2.0→v2.1", "D")
        chk("S2 全角＋形态照旧",
            len(r2) == 2 and "(v1.1)" in r2[0] and "(v2.1)" in r2[1], str(r2))
        # S3 单成员零行为变化：原样一行，不套注记
        r3 = build_rows(today, "T", "脚本中心/x.py", "v1.0→v1.1", "D")
        chk("S3 单成员零行为变化",
            len(r3) == 1 and r3[0] == "| 2026-11-13 | T | 脚本中心/x.py | v1.0→v1.1 | D |", r3[0])
        # S4 负例：成员数≠版本数必拒（不可按位绑定＝不静默造账）
        for nm, f, v in (("S4 版本数<成员数必拒", "A.md + B.md + C.md", "v1.0／v2.0"),
                         ("S5 多成员无版本 token 必拒", "A.md + B.md", "无版本号")):
            try:
                build_rows(today, "T", f, v, "D")
                chk(nm, False, "未拒写")
            except Reject as e:
                chk(nm, "拒写" in str(e), str(e))
        # S6 单一版本广播（三层同版联动=同一事件·设计内）
        r6 = build_rows(today, "T", "A.md + B.md", "v1.0→v1.1", "D")
        chk("S6 单版本广播两行同版",
            len(r6) == 2 and "(v1.1)" in r6[0] and "(v1.1)" in r6[1], str(r6))
        # S7 变异腿（堵空转夹具）：切分式置回旧式后 S1 输入必退回单行＝红来自比较而非缺件
        globals()["MEMBER_SPLIT_RE"] = r"＋|(?<=\S)\+(?=\S)|(?<=\S)，(?=\S)"
        r7 = build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D")
        chk("S7 变异：旧切分式必退回单行（不展开）", len(r7) == 1 and "A.md + B.md" in r7[0], str(r7))
        globals()["MEMBER_SPLIT_RE"] = old_re
        r7b = build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D")
        chk("S7b 未变异对照（恢复后必仍展开）", len(r7b) == 2, str(r7b))
        # S8 幂等：同输入两次逐字节相等
        chk("S8 幂等", build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D") ==
            build_rows(today, "T", "A.md + B.md", "v1.0／v2.0", "D"))
        # S10 v1.8 列数保护：说明含裸 ASCII 竖线不得撑列（实证 2026-11-18 pre-commit J2 判红）
        r10 = build_rows(today, "T", "A.md", "v1.0→v1.1", "body 原写 v1.2|2026-08-07（未同步）")[0]
        chk("S10 转义正例：6 竖线＋全角｜落地",
            r10.count("|") == 6 and "v1.2｜2026-08-07" in r10, r10[:160])
        r10b = build_rows(today, "T", "A.md", "v1.0→v1.1", "P1|Q|R")[0]
        chk("S10b 多处竖线仍单行 5 列", r10b.count("|") == 6 and r10b.count("｜") == 2, r10b[:160])
        # S9 端到端真写盘（隔离 --target）：两行落账 + 回锁 444 + 负例不动字节
        d = tempfile.mkdtemp(prefix="cla_selftest.")
        led = os.path.join(d, "变更日志.md")
        with open(led, "w", encoding="utf-8") as f:
            f.write("# 变更日志\n\n| 日期 | 工具 | 文件 | 版本 | 说明 |\n|---|---|---|---|---|\n")
        os.chmod(led, LOCK_MODE)
        argv = [sys.executable, os.path.realpath(__file__), "--tool", "T",
                "--file", "记忆蓝图/A.md + 记忆蓝图/B.md", "--version", "v9.0／v9.1",
                "--desc", "selftest", "--target", led]
        p = subprocess.run(argv, capture_output=True, text=True)
        body = open(led, encoding="utf-8").read().rstrip("\n").split("\n")
        mode = stat.S_IMODE(os.stat(led).st_mode)
        chk("S9 端到端：rc0＋落 2 行＋逐成员注记＋回锁444",
            p.returncode == 0 and len(body) == 6 and body[-2].split("|")[3].strip().endswith("(v9.0)")
            and body[-1].split("|")[3].strip().endswith("(v9.1)") and mode == LOCK_MODE,
            "rc={} lines={} mode={:o}".format(p.returncode, len(body), mode))
        size_before = os.path.getsize(led)
        p2 = subprocess.run(argv[:2] + ["--tool", "T", "--file", "A.md + B.md + C.md",
                                        "--version", "v1.0／v2.0", "--desc", "x",
                                        "--target", led], capture_output=True, text=True)
        chk("S9b 负例端到端：exit2 且账本零字节变化",
            p2.returncode == 2 and os.path.getsize(led) == size_before,
            "rc={} size={}->{}".format(p2.returncode, size_before, os.path.getsize(led)))
        os.chmod(led, UNLOCK_MODE)
        # ── v1.9 行级隔离提交腿（铁律-014：新写入面必须隔离环境压测＋负例）──
        gdir = tempfile.mkdtemp(prefix="cla_git.")
        gle = os.path.join(gdir, "变更日志.md")
        gc = ["-c", "user.name=t", "-c", "user.email=t@t.invalid"]
        subprocess.run(["git", "-C", gdir, "init", "-q"], capture_output=True)
        with open(gle, "w", encoding="utf-8") as f:
            f.write("# 变更日志\n\n| 日期 | 工具 | 文件 | 版本 | 说明 |\n|---|---|---|---|---|\n")
        subprocess.run(["git", "-C", gdir] + gc + ["add", "-A"], capture_output=True)
        subprocess.run(["git", "-C", gdir] + gc + ["commit", "-q", "-m", "seed"], capture_output=True)
        # 他人（B 窗）先落一行未提交稿——这正是本腿要保护的对象
        os.chmod(gle, UNLOCK_MODE)
        with open(gle, "a", encoding="utf-8") as f:
            f.write("| 2026-11-13 | B窗 | 他人在制品.md | v0.1 | 未提交的他人行 |\n")
        base_n = int(subprocess.run(["git", "-C", gdir, "rev-list", "--count", "HEAD"],
                                    capture_output=True).stdout)
        # 夹具卫生（2026-12-03 自纠）：C1/C4/C6/C7/C8 都会真产生 plumbing 提交，而 v1.9.1 的
        #   回读补盖腿会把读数写进**真仓台账**（首跑实测污染 23 行，正是本窗批评验收窗的那件事）。
        #   修法＝这些腿统一带 BLUOTUO_CHANGELOG_NO_SELFCHECK=1（它们测的不是回读），
        #   回读腿由 C9 单独用**替身 logger** 的隔离副本覆盖，⛔让夹具往生产台账灌测试行。
        env_iso = dict(os.environ)
        env_iso["BLUOTUO_CHANGELOG_NO_SELFCHECK"] = "1"
        argv_c = [sys.executable, os.path.realpath(__file__), "--tool", "A窗",
                  "--file", "记忆蓝图/C.md", "--version", "v1.0", "--desc", "隔离提交腿",
                  "--target", gle]
        pc = subprocess.run(argv_c, capture_output=True, text=True, env=env_iso)
        head_txt = subprocess.run(["git", "-C", gdir, "show", "HEAD:变更日志.md"],
                                  capture_output=True, text=True).stdout
        wt = open(gle, encoding="utf-8").read()
        new_n = int(subprocess.run(["git", "-C", gdir, "rev-list", "--count", "HEAD"],
                                   capture_output=True).stdout)
        chk("C1 行级隔离：我的行进 HEAD，他人未提交行留在工作树不入 HEAD",
            pc.returncode == 0 and new_n == base_n + 1 and "记忆蓝图/C.md" in head_txt
            and "他人在制品.md" not in head_txt and "他人在制品.md" in wt,
            "rc={} commits={}->{} head_has_mine={} head_leaks_other={}".format(
                pc.returncode, base_n, new_n, "记忆蓝图/C.md" in head_txt,
                "他人在制品.md" in head_txt))
        # C2 负例：--no-commit 不得产生提交
        p2 = subprocess.run(argv_c[:-2] + ["--desc", "不提交腿", "--no-commit", "--target", gle],
                            capture_output=True, text=True)
        n2 = int(subprocess.run(["git", "-C", gdir, "rev-list", "--count", "HEAD"],
                                capture_output=True).stdout)
        chk("C2 负例：--no-commit 提交数不涨", p2.returncode == 0 and n2 == new_n,
            "rc={} commits={} vs {}".format(p2.returncode, n2, new_n))
        # C3 刹车：env 停用整腿必须显形 SKIPPED（⛔静默当成已提交）
        # 环境副本用 dict(os.environ)——先前用 copy.deepcopy(os.environ) 时本腿不稳定复现
        # 「刹车被下一腿继承」（C4 拿到 SKIPPED），换 dict() 后三轮连跑全绿；机理未再追（症状已消·留此注防滑回）
        env = dict(os.environ)
        env["BLUOTUO_CHANGELOG_NO_COMMIT"] = "1"
        p3 = subprocess.run(argv_c[:-2] + ["--desc", "刹车腿", "--target", gle],
                            capture_output=True, text=True, env=env)
        n3 = int(subprocess.run(["git", "-C", gdir, "rev-list", "--count", "HEAD"],
                                capture_output=True).stdout)
        chk("C3 刹车 env=1：行照落账但不提交且显形 SKIPPED",
            p3.returncode == 0 and n3 == n2 and "SKIPPED" in p3.stdout, p3.stdout[-160:])
        # C4 补登模式：把 C3 那条未入库的行按标记认领
        p4 = subprocess.run([sys.executable, os.path.realpath(__file__), "--tool", "A窗",
                             "--claim", "刹车腿", "--target", gle], capture_output=True, text=True,
                            env=env_iso)
        head4 = subprocess.run(["git", "-C", gdir, "show", "HEAD:变更日志.md"],
                               capture_output=True, text=True).stdout
        chk("C4 --claim 认领自己的未提交行（仍不带他人行）",
            p4.returncode == 0 and "刹车腿" in head4 and "他人在制品.md" not in head4
            and "不提交腿" not in head4,
            "rc={} brake={} out={} tail={}".format(
                p4.returncode, "BLUOTUO_CHANGELOG_NO_COMMIT" in os.environ,
                p4.stdout.replace("\n", " | ")[-90:], head4.replace("\n", " | ")[-120:]))
        # C5 负例：标记匹配不到任何未入库行 → exit 2 且不产生提交
        n4 = int(subprocess.run(["git", "-C", gdir, "rev-list", "--count", "HEAD"],
                                capture_output=True).stdout)
        p5 = subprocess.run([sys.executable, os.path.realpath(__file__), "--tool", "A窗",
                             "--claim", "根本不存在的标记XYZ", "--target", gle],
                            capture_output=True, text=True)
        n5 = int(subprocess.run(["git", "-C", gdir, "rev-list", "--count", "HEAD"],
                                capture_output=True).stdout)
        chk("C5 负例：--claim 无匹配 exit2 且提交数不涨",
            p5.returncode == 2 and n5 == n4, "rc={} commits={} vs {}".format(p5.returncode, n5, n4))

        # ── v1.9.1 C6 索引对齐腿（验收窗 D4：plumbing 提交后的幻影暂存删除）──
        def _sh(*a):
            return subprocess.run(["git", "-C", gdir] + list(a), capture_output=True,
                                  text=True).stdout.strip()
        st_raw = _sh("status", "--porcelain", "--", "变更日志.md")
        idx_blob = _sh("rev-parse", ":变更日志.md")
        head_blob = _sh("rev-parse", "HEAD:变更日志.md")
        cached_clean = subprocess.run(["git", "-C", gdir, "diff", "--cached", "--quiet"],
                                      capture_output=True).returncode
        chk("C6 正例：plumbing 提交后索引≡HEAD（无 MM／无幻影暂存删除，他人行只算工作树脏）",
            idx_blob == head_blob and cached_clean == 0
            and not st_raw.startswith("MM") and not st_raw[:1] == "A",
            "status={!r} index==head={} cached_quiet_rc={}".format(st_raw, idx_blob == head_blob,
                                                                    cached_clean))
        # C7 负例（保护他人暂存）：索引里已是他人 staged 的不同内容 ⇒ 对齐腿必须 KEEP，
        #     ⛔顺手把别人的 staged blob 改成自己的＝覆盖他人 WIP（本需求要治的另一面）
        os.chmod(gle, UNLOCK_MODE)
        with open(gle, "a", encoding="utf-8") as f:
            f.write("| 2026-11-14 | C窗 | 他人staged.md | v1 | C7 他人已暂存行 |\n")
        subprocess.run(["git", "-C", gdir, "add", "--", "变更日志.md"], capture_output=True)
        other_blob = _sh("rev-parse", ":变更日志.md")
        p7 = subprocess.run([sys.executable, os.path.realpath(__file__), "--tool", "A窗",
                             "--file", "记忆蓝图/D.md", "--version", "v1.0",
                             "--desc", "C7 触发对齐", "--target", gle],
                            capture_output=True, text=True, env=env_iso)
        after_blob = _sh("rev-parse", ":变更日志.md")
        chk("C7 负例：索引内是他人 staged 内容⇒INDEX_ALIGN ⚠️KEEP 且不覆盖",
            "KEEP" in p7.stdout and after_blob == other_blob and after_blob != _sh("rev-parse", "HEAD:变更日志.md"),
            "out={} keep?={} blob_same={}".format(p7.stdout.replace("\n", " | ")[-120:],
                                                  "KEEP" in p7.stdout, after_blob == other_blob))
        # C8 刹车：env 停用对齐腿必须显形 SKIPPED（⛔静默跳过当成已对齐）
        env8 = dict(os.environ)
        env8["BLUOTUO_CHANGELOG_NO_INDEX_ALIGN"] = "1"
        env8["BLUOTUO_CHANGELOG_NO_SELFCHECK"] = "1"   # 本腿测对齐刹车，⛔污染真台账
        p8 = subprocess.run([sys.executable, os.path.realpath(__file__), "--tool", "A窗",
                             "--file", "记忆蓝图/E.md", "--version", "v1.0",
                             "--desc", "C8 刹车腿", "--target", gle],
                            capture_output=True, text=True, env=env8)
        chk("C8 刹车：NO_INDEX_ALIGN=1 显形 SKIPPED 且提交照成",
            "INDEX_ALIGN SKIPPED" in p8.stdout and p8.returncode == 0
            and "C8 刹车腿" in _sh("show", "HEAD:变更日志.md"),
            "out={}".format(p8.stdout.replace("\n", " | ")[-140:]))

        # ── v1.9.3 C10/C11/C12 抢锁腿（验收窗 D16 二轮：夹具绿、现场红＝本条原病）──
        #    造锁窗只在**替身临时仓**（本仓他窗高频写，⛔在真仓人造 .git/index.lock 卡别人）。
        #    这里的锁是本夹具自己刚创建的空文件，收尾自清＝夹具卫生，⛔被读成"本件会删锁"。
        #    锁时长⛔拍的：LOCK_HOLD_S＝4.0s 锚的是**落盘重算的短簇右界**（件A p50 2.00／上界 4.80s，
        #    件B 上界 5.60s），⛔冒称锚 p95——真 p95＝19.80～34.80s，若按 p95 抬夹具，每次自测要多等
        #    20–35s 且测的必然是"上限用尽"那条路（那条已由 C11 覆盖，无需在此重复付时间成本）。
        #    evidence 文件），取 4.0s；上限 ALIGN_LOCK_WAIT_S＝5.0s。
        #    ⛔用墙上时钟猜"子进程撞没撞上锁"（上轮就是这么假红一次的，#C0459 判据自陷）：
        #    放锁一律**因果挂钩**到子进程实际输出的 ⏳ 行。
        LOCK_HOLD_S = 4.0
        lock = os.path.join(gdir, ".git", "index.lock")
        # 前置：把索引拉回「≡提交前 HEAD blob」，让重试腿真有写活要干
        #（C7 之后索引里是他人 staged 内容＝只会走 KEEP 分支，测不到抢锁写）
        subprocess.run(["git", "-C", gdir, "reset", "-q", "--", "变更日志.md"], capture_output=True)

        def _run_held(tag, desc, fname, env, hold_s):
            """持锁跑正门：hold_s=None ⇒ 全程不放锁；否则等 ⏳ 出现且锁龄达 hold_s 才放。"""
            outp = os.path.join(gdir, tag + ".out")
            with open(lock, "w", encoding="utf-8") as f:
                f.write("")
            t0 = time.time()
            with open(outp, "w", encoding="utf-8") as fh:
                pr = subprocess.Popen([sys.executable, "-u", os.path.realpath(__file__),
                                       "--tool", "A窗", "--file", fname, "--version", "v1.0",
                                       "--desc", desc, "--target", gle],
                                      stdout=fh, stderr=subprocess.DEVNULL, env=env)
                if hold_s is not None:
                    _dl = t0 + 12
                    while time.time() < _dl:                 # ①因果：等子进程真撞上锁
                        if "⏳" in open(outp, encoding="utf-8").read():
                            break
                        time.sleep(0.05)
                    while time.time() - t0 < hold_s:         # ②锁龄抬到与真仓 p95 同量级
                        time.sleep(0.05)
                    if os.path.isfile(lock):
                        os.remove(lock)
                rc = pr.wait(timeout=90)
            return rc, open(outp, encoding="utf-8").read(), time.time() - t0

        rc10, o10, el10 = _run_held("c10", "C10 现场同量级锁窗后释放", "记忆蓝图/H.md", env_iso, LOCK_HOLD_S)
        chk("C10 正例：锁持到真仓 p95 量级（%.1fs）后释放⇒⏳等锁⇒ALIGNED·重试后成功（索引≡HEAD）" % LOCK_HOLD_S,
            rc10 == 0 and "⏳" in o10 and "ALIGNED" in o10 and "重试后成功" in o10
            and _sh("rev-parse", ":变更日志.md") == _sh("rev-parse", "HEAD:变更日志.md")
            and not _sh("status", "--porcelain", "--", "变更日志.md").startswith("MM")
            and el10 >= LOCK_HOLD_S,
            "rc={} 用时={:.2f}s out={}".format(rc10, el10, o10.replace("\n", " | ")[-170:]))
        # C11 耗尽负例：锁**全程不放**（锁龄必然 > 实测 p95）⇒ 上限用尽才落 🔴、
        #      保留手动修法、提交照成不回滚、且本件绝不删他人的锁（锁留着当现场证据）
        rc11, o11, el11 = _run_held("c11", "C11 锁不放至上限", "记忆蓝图/I.md", env_iso, None)
        chk("C11 负例：锁龄超上限⇒⏳等锁到用尽⇒末次才 🔴＋仍 COMMIT 不回滚＋⛔未删他人锁",
            rc11 == 0 and "⏳" in o11 and "INDEX_ALIGN 🔴" in o11
            and "上限 %.1fs 用尽" % ALIGN_LOCK_WAIT_S in o11
            and "本件未删锁" in o11 and "git update-index --cacheinfo" in o11 and "COMMIT" in o11
            and "C11 锁不放至上限" in _sh("show", "HEAD:变更日志.md")
            and el11 >= ALIGN_LOCK_WAIT_S and os.path.isfile(lock),
            "rc={} 用时={:.2f}s 锁在场={} out={}".format(
                rc11, el11, os.path.isfile(lock), o11.replace("\n", " | ")[-170:]))
        os.remove(lock)                    # 夹具自造锁自清（非真仓共享锁约定）
        # C12 恒假变异腿（堵「夹具只测有重试、不测预算够不够」）：同一把 4.0s 的锁，
        #      把上限压回**旧预算 0.9s** ⇒ 必须转 🔴。若本件参数被改小回退，这条当场红。
        #      ⚠️ 首跑这里就是 🔴→KEEP 走偏：C11 故意不释放锁 ⇒ 索引被留在陈旧态（≠ C12 的
        #      提交前 HEAD blob）⇒ 对齐腿按契约正确地走了 KEEP（不覆盖），测不到写失败路径。
        #      修＝C12 前把索引重置于「≡HEAD」（等价于真仓里"上一笔已被他窗自行对齐"的常态），
        #      ⛔把 C11 的残留态当 C12 的前置（夹具之间必须自置前置，⛔靠顺序耦合）。
        subprocess.run(["git", "-C", gdir, "reset", "-q", "--", "变更日志.md"], capture_output=True)
        env12 = dict(env_iso)
        env12["BLUOTUO_CHANGELOG_ALIGN_WAIT_S"] = "0.9"
        rc12, o12, el12 = _run_held("c12", "C12 旧预算变异", "记忆蓝图/J.md", env12, LOCK_HOLD_S)
        chk("C12 变异：同锁窗下上限压回旧 0.9s⇒必落 🔴（证明预算与现场匹配被尺锁住）",
            "上限 0.9s 用尽" in o12 and "INDEX_ALIGN 🔴" in o12 and rc12 == 0
            and "COMMIT" in o12 and el12 >= 0.9,
            "rc={} 用时={:.2f}s out={}".format(rc12, el12, o12.replace("\n", " | ")[-170:]))
        if os.path.isfile(lock):
            os.remove(lock)
        # C13 把**残留面**钉成夹具（本轮实测揪出，不是"通过＝修好了"而是"通过＝残留被钉住"）：
        #      一次 🔴（锁龄超上限）之后索引停在**更老的 HEAD blob** ⇒ 下一次正门的对齐腿把它
        #      判成「他人已 staged」走 ⚠️KEEP，⛔不再补对齐 ⇒ 幻影**不自愈**（只有他窗 add 才清）。
        #      本腿用 env 把上限压到 1.2s 只为省时间（测的是 🔴 的**后果**，不是预算大小）。
        env13 = dict(env_iso)
        env13["BLUOTUO_CHANGELOG_ALIGN_WAIT_S"] = "1.2"
        subprocess.run(["git", "-C", gdir, "reset", "-q", "--", "变更日志.md"], capture_output=True)
        rc13a, o13a, _e13a = _run_held("c13a", "C13 先制造 🔴", "记忆蓝图/K.md", env13, None)
        if os.path.isfile(lock):
            os.remove(lock)                       # 锁此后不再在场：排除"还在抢锁"这个混淆项
        p13b = subprocess.run([sys.executable, os.path.realpath(__file__), "--tool", "A窗",
                               "--file", "记忆蓝图/L.md", "--version", "v1.0",
                               "--desc", "C13 锁已消失的下一笔", "--target", gle],
                              capture_output=True, text=True, env=env_iso)
        chk("C13 残留钉桩：🔴 之后锁已消失，下一笔仍走 ⚠️KEEP 且索引≠HEAD（幻影不自愈，⛔宣称已根治）",
            "INDEX_ALIGN 🔴" in o13a and "C13 先制造 🔴" in _sh("show", "HEAD:变更日志.md")
            and "INDEX_ALIGN ⚠️ KEEP" in p13b.stdout
            and "ALIGNED" not in p13b.stdout
            and _sh("rev-parse", ":变更日志.md") != _sh("rev-parse", "HEAD:变更日志.md"),
            "a={} b={}".format(o13a.replace("\n", " | ")[-90:],
                               p13b.stdout.replace("\n", " | ")[-140:]))

        # C14 连续争用（验收窗补量块1 的"多行 ⏳"意图）：放掉第一把锁后**立刻再造第二把**（新 inode），
        #      模拟两个写者先后占锁。断言只看**结局**（终成 ALIGNED、索引≡HEAD、无 MM）与"至少一条 ⏳"，
        #      ⛔把 ⏳ 行数当判据——轮询形态下一次等锁只报一行（每行自带"第 N 次·等锁共 X.XXs"），
        #      两把连续的锁会被**合并进同一次等待**，这正是轮询比固定次数省的地方（少一次无效写）。
        subprocess.run(["git", "-C", gdir, "reset", "-q", "--", "变更日志.md"], capture_output=True)
        c14out = os.path.join(gdir, "c14.out")
        with open(lock, "w", encoding="utf-8") as f:
            f.write("")
        t14 = time.time()
        with open(c14out, "w", encoding="utf-8") as fh:
            pr14 = subprocess.Popen([sys.executable, "-u", os.path.realpath(__file__), "--tool", "A窗",
                                     "--file", "记忆蓝图/M.md", "--version", "v1.0",
                                     "--desc", "C14 两把连续锁", "--target", gle],
                                    stdout=fh, stderr=subprocess.DEVNULL, env=env_iso)
            while time.time() - t14 < 2.2:                       # 第一把：等 ⏳ 且锁龄 ≥2s（⛔0.05s 短锁）
                if "⏳" in open(c14out, encoding="utf-8").read() and time.time() - t14 >= 2.0:
                    break
                time.sleep(0.05)
            if os.path.isfile(lock):
                os.remove(lock)
            if pr14.poll() is None:                              # 第二把：新锁立刻补上（换个写者）
                with open(lock, "w", encoding="utf-8") as f:
                    f.write("")
                while time.time() - t14 < 2.2 + 1.6:
                    time.sleep(0.05)
                if os.path.isfile(lock):
                    os.remove(lock)
            rc14 = pr14.wait(timeout=90)
        o14 = open(c14out, encoding="utf-8").read()
        n14 = len([l for l in o14.split("\n") if "INDEX_ALIGN ⏳" in l])
        chk("C14 连续两把锁（每把 ≥2s）⇒ 仍重试后 ALIGNED、索引≡HEAD（⛔把 ⏳ 行数当判据）",
            rc14 == 0 and n14 >= 1 and "ALIGNED" in o14 and "🔴" not in o14
            and _sh("rev-parse", ":变更日志.md") == _sh("rev-parse", "HEAD:变更日志.md")
            and not _sh("status", "--porcelain", "--", "变更日志.md").startswith("MM"),
            "⏳行数=%d rc=%d out=%s" % (n14, rc14, o14.replace("\n", " | ")[-150:]))

        # ── v1.9.1 C9 回读补盖腿（验收窗 D3：plumbing 提交不触发 git hook ⇒ 账本提交曾 0 回读）──
        #    夹具用**替身 logger**（同目录同名件），⛔让隔离测试往真仓台账灌测试行
        #    （验收窗自己就被这点咬过：探针 sha 落进了真台账）。真台账格式与本断言无关。
        import shutil as _shutil
        ndir = tempfile.mkdtemp(prefix="cla_notify.")
        _shutil.copy(os.path.realpath(__file__), os.path.join(ndir, "changelog_append.py"))
        _real_sc = os.path.join(os.path.dirname(os.path.realpath(__file__)), "post_commit_selfcheck.py")
        if os.path.isfile(_real_sc):
            _shutil.copy(_real_sc, os.path.join(ndir, "post_commit_selfcheck.py"))
        else:
            with open(os.path.join(ndir, "post_commit_selfcheck.py"), "w", encoding="utf-8") as _fsc:
                _fsc.write(_PKG_SELFCHECK_STUB)
        with open(os.path.join(ndir, "guard_invocation_logger.py"), "w", encoding="utf-8") as f:
            f.write("import sys, io\n"
                    "io.open(__file__ + '.log', 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\n")
        ngit = os.path.join(ndir, "repo")
        os.makedirs(ngit)
        subprocess.run(["git", "-C", ngit, "init", "-q"], capture_output=True)
        nled = os.path.join(ngit, "变更日志.md")
        with open(nled, "w", encoding="utf-8") as f:
            f.write("# 变更日志\n\n| 日期 | 工具 | 文件 | 版本 | 说明 |\n|---|---|---|---|---|\n")
        subprocess.run(["git", "-C", ngit] + gc + ["add", "-A"], capture_output=True)
        subprocess.run(["git", "-C", ngit] + gc + ["commit", "-q", "-m", "seed"], capture_output=True)
        os.chmod(nled, LOCK_MODE)
        p9 = subprocess.run([sys.executable, os.path.join(ndir, "changelog_append.py"),
                             "--tool", "A窗", "--file", "记忆蓝图/F.md", "--version", "v1.0",
                             "--desc", "C9 正门回读", "--target", nled],
                            capture_output=True, text=True)
        log_path = os.path.join(ndir, "guard_invocation_logger.py.log")
        log_txt = open(log_path, encoding="utf-8").read() if os.path.isfile(log_path) else ""
        sha9 = (p9.stdout.split("COMMIT")[-1].strip()[:9] if "COMMIT" in p9.stdout else "")
        chk("C9 正例：走正门的那笔提交在台账留可回指记录（sha＋via=changelog_plumbing）",
            p9.returncode == 0 and sha9 and ("sha=" + sha9) in log_txt
            and "via=changelog_plumbing" in log_txt and "--guard post_commit_selfcheck" in log_txt,
            "rc={} sha={} log={}".format(p9.returncode, sha9, log_txt.replace("\n", " | ")[:150]))
        # C9b 对偶（防恒绿）：刹车时不得留台账行——否则"有记录"可能是别处写的
        env9 = dict(os.environ)
        env9["BLUOTUO_CHANGELOG_NO_SELFCHECK"] = "1"
        n_before = log_txt.count("\n")
        p9b = subprocess.run([sys.executable, os.path.join(ndir, "changelog_append.py"),
                              "--tool", "A窗", "--file", "记忆蓝图/G.md", "--version", "v1.0",
                              "--desc", "C9b 刹车", "--target", nled],
                             capture_output=True, text=True, env=env9)
        n_after = (open(log_path, encoding="utf-8").read().count("\n")
                   if os.path.isfile(log_path) else 0)
        chk("C9b 刹车对偶：NO_SELFCHECK=1 显形 SKIPPED 且台账零新增行（记录来自该腿本身）",
            "SELFCHECK SKIPPED" in p9b.stdout and n_after == n_before,
            "out={} lines {}->{}".format(p9b.stdout.replace("\n", " | ")[-120:], n_before, n_after))

        # ── C15（issue#15）：装机态缺作者侧回读件降级 ⚪；非装机态缺件仍 🔴（防恒绿负例）──
        import importlib.util as _ilu, io as _io, contextlib as _ctx
        for _tag, _has_inst, _want_na in (
            ("C15a 装机态（.install/version 在）无回读件⇒⚪ N/A 且无 🔴", True, True),
            ("C15b 非装机态（无 .install 标记）无回读件⇒仍 🔴 显形", False, False),
        ):
            _root = tempfile.mkdtemp(prefix="cla_c15_" + ("na." if _has_inst else "author."))
            _mcdir = os.path.join(_root, "mc")
            _scdir = os.path.join(_mcdir, "脚本中心")
            os.makedirs(_scdir)
            _ca_copy = os.path.join(_scdir, "changelog_append.py")
            _shutil.copy(os.path.realpath(__file__), _ca_copy)
            if _has_inst:
                os.makedirs(os.path.join(_mcdir, ".install"))
                with open(os.path.join(_mcdir, ".install", "version"), "w", encoding="utf-8") as _f:
                    _f.write("2.3.1\n")
            _spec = _ilu.spec_from_file_location("ca_c15_" + ("a" if _has_inst else "b"), _ca_copy)
            _mod = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(_mod)
            _env_bak = os.environ.pop("BLUOTUO_CHANGELOG_NO_SELFCHECK", None)
            _buf = _io.StringIO()
            try:
                with _ctx.redirect_stdout(_buf):
                    _mod._notify_selfcheck(_mcdir, "abcdef0123456789")
            finally:
                if _env_bak is not None:
                    os.environ["BLUOTUO_CHANGELOG_NO_SELFCHECK"] = _env_bak
            _o = _buf.getvalue()
            if _want_na:
                _cond = ("⚪" in _o and "未随包分发" in _o and "🔴" not in _o)
            else:
                _cond = ("🔴 回读件缺失" in _o and "⚪" not in _o)
            chk(_tag, _cond, "out=%s" % _o.replace("\n", " | "))
    finally:
        globals()["MEMBER_SPLIT_RE"] = old_re
    bad = [x for x in results if not x[1]]
    for nm, ok, detail in results:
        print("{} {}{}".format("✅" if ok else "❌", nm, "" if ok else " ｜" + detail[:160]))
    print("SELFTEST {} ({}/{})".format("PASS" if not bad else "FAIL",
                                       len(results) - len(bad), len(results)))
    return 1 if bad else 0


def _g(repo, *args, **kw):
    """git 子进程统一入口·index=临时索引（⛔不碰共享 .git/index＝不抢 index.lock）。"""
    env = dict(os.environ)
    env.pop("GIT_INDEX_FILE", None)
    if kw.get("index"):
        env["GIT_INDEX_FILE"] = kw["index"]
    return subprocess.run(["git", "-C", repo] + [str(x) for x in args],
                          capture_output=True, env=env)


def _find_repo(path):
    d = os.path.dirname(os.path.realpath(path))
    for _ in range(10):
        g = os.path.join(d, ".git")
        if os.path.isdir(g) or os.path.isfile(g):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return ""


ALIGN_LOCK_WAIT_S = 8.0   # 抢锁等待硬上限（秒）＝验收窗 D16 定案口径 b)「轮询至锁消失＋硬上限 8s」
ALIGN_LONG_TAIL_S = 16.0  # 长尾下界·现场量锚（落盘件可复算＝件A **14.40**／件B **16.00**；短簇右界＝件A **4.80**／
                          #   件B **5.60** ⇒ 6s 与 8s 覆盖率同为 **81–82%**，8s 买的是余量不是覆盖率）。
                          #   ⛔无代码消费者，仅现场量锚（全仓实扫命中＝本定义行＋包面 3 副本＋两处叙述文本，
                          #   对照 ALIGN_LOCK_WAIT_S 全仓命中 7 件＝4 副本代码内实读＋3 处文本提及），
                          #   历史值见规范 v1.2.352／v1.2.355。
                          #   本行为**历史锚**，⛔当行为参数读（改值零行为影响，⛔参与判定）。
ALIGN_POLL_MIN = 0.15     # 等锁轮询起步粒度（秒）
ALIGN_POLL_MAX = 0.6      # 轮询间隔上限（秒）——⛔让间隔长过锁窗本身
ALIGN_MAX_TRIES = 40      # 循环硬护栏（防极端抖动下的无界循环，正常由时间上限先截止）


def _git_lock_path(repo):
    """解析 `.git/index.lock` 实际位置（用 git 自己的 `--git-dir`，⛔手拼 `.git` 假定普通仓库）。"""
    gd = _g(repo, "rev-parse", "--git-dir").stdout.decode().strip()
    if not gd:
        return ""
    return os.path.join(gd if os.path.isabs(gd) else os.path.join(repo, gd), "index.lock")


def _wait_lock_release(lock, budget):
    """轮询等 `index.lock` 消失（只观察，⛔删锁·⛔绕锁）。返回 (是否消失, 已等秒)。"""
    if not lock:
        return False, 0.0
    t0 = time.time()
    d = ALIGN_POLL_MIN
    while True:
        left = budget - (time.time() - t0)
        if left <= 0:
            return not os.path.exists(lock), time.time() - t0
        time.sleep(min(d, left))
        if not os.path.exists(lock):
            return True, time.time() - t0
        d = min(d * 2, ALIGN_POLL_MAX)


def _align_index(repo, rel, prev_head):
    """v1.9.1 索引对齐腿（2026-12-03 验收窗 D4 必修·条件式·⛔覆盖他人 staged 内容）。

    病：本件走 plumbing（hash-object/write-tree/commit-tree/update-ref），只推进 ref
        不推进共享索引 ⇒ 索引里 rel 仍是**旧 HEAD 的 blob**，而 HEAD 已前进 ⇒
        `git status --porcelain` 出现 `MM`，`git diff --cached` 里刚入账的那一行前缀是 `-`
        ＝**幻影暂存删除**。此后任何一次不带 pathspec 的提交都会把刚入库的账行真删掉
        ——正是本需求要治的"行被卷走/被删"，由工具自己造出来。
        实测复现两次：09:16:57（验收窗采得 index=0c8576dab≠HEAD=714792386）与
        11:00（本窗采得 index=714792386≠HEAD=6590562ca，`git diff --cached` 账本 1 删除）。
        第一次靠他窗随后的 add 自愈＝运气，不是机制。
    修法：把索引条目对齐到**当前 HEAD 的 blob**（不是本笔 blob——CAS 成功后他窗可能又提了
        账本，对齐到本笔 blob 会再次造幻影）。条件：仅当索引现值 == 提交前 HEAD 的 blob
        （＝没人往索引放过不同内容）才改写；否则 ⛔动它，显形交人工。
    v1.9.2（D16 一轮）＝3 次、0.3s 指数退避，总预算 0.9s。**该预算当场被验收窗判为半修**：
        替身仓夹具绿，真仓现场红——现场单次锁持有远长于 0.9s。
    v1.9.3/v1.9.4（D16 二轮定参·三轮**只用落盘件重算汇总行**）：预算来自真仓实测锁占时，⛔拍数。
        采样尺＝`脚本中心/logs/test-evidence/d16_lock_hold_sampler.py`（一次性·0.20s 粒度·只读·采样期内本窗
        ⛔提交免量到自己·逐样本 flush 落盘·文件按启动时刻命名一次一份）。
        **合并约定（写死）**：同窗判定＝相邻在场样本 t 差 ≤ **0.30s**（1.5×粒度；取 0.20s 恰等于步进，
        浮点比较下每条在场样本各成一窗——曾把 17 窗算成 213 窗，是边界条件错非现场变）；
        窗长＝(末t−首t)+0.20s；件尾仍 p=1 者计下界单列；在场率＝本件 p=1 行数／本件总行数（⛔跨件加总）。
        **第三者复现命令（全只读）**：
          python3 [记忆共享中心]/脚本中心/logs/test-evidence/d16_lock_recount.py
          （默认读两份落盘件，容差 0.30s 与 0.40s 各出一遍；件＝同目录 `d16-lock-samples-*.jsonl`）
        **重算结果（只用盘上件）**：
          件A `d16-lock-samples-135815.jsonl`（窗3 13:58:15→14:03:15·1502 样本·唯一文件名·可归窗）＝
            在场 465＝**30.96%**；窗数 **17**（容差 0.30s／0.40s 同为 17 ⇒ 结论对容差不敏感）；
            窗长 min 0.20／p50 **2.00**／p95 **19.80**／p99=max **31.20**／mean 5.46s；
            覆盖率 ≤0.9s 24%｜≤3s 76%｜**≤5s 82%｜≤6s 82%｜≤8s 82%｜≤10s 82%**｜≤16s 88%｜≤40s 100%。
          件B `d16-lock-samples-20261203.jsonl`＝4500 样本、在场 1616＝**35.91%**、t 0→899.8s，
            但该件是两轮**同名覆盖后的混合残留**（后起者 "w" 截断、旧偏移续写）⇒ ⛔归窗，仅作量级旁证：
            容差 0.30s＝44 窗、p50 2.40／p95 **34.80**／max **38.58**、≤6s 36/44＝82%；
            容差 0.40s＝42 窗、p50 2.40／p95 35.39／max 38.58、≤6s 34/42＝81%。
        ⚠️ **撤回**：本 docstring 曾写「窗1＝49 窗／在场 40.6%／max 37.00」「窗2＝32 窗／在场 53.9%／
           p95 35.40／max 38.78」「三窗并 100 窗 ≤6s＝80%」——那些是各进程内存自算值，落盘件已不可重算出，
           按「数字必须能回指到盘」作废（同族第二次；根因＝采样文件同名复用）。
        结构结论（盘上可复算）：**双峰**——短簇右界 4.80（件A）／5.60（件B），长尾下界 14.40（件A）／16.00（件B），其间零窗；
        件A 长尾窗 3 个（16.00／19.80／31.20s），件B 长尾 8 个（14.40–38.58s）。
        ⇒ **上限 6.0s 与 8.0s 覆盖率相同＝盖 81–82% 的锁窗，尾部 18–19% 仍必然落 🔴**（长 14.4–38.58s，
        含验收窗亲采 24.4s）；8s 相对 6s 只买到"短簇右界离 6s 仅 0.19s"的漂移余量，⛔写成"预算已覆盖现场量级"。
        要吃到长尾需 ≥16.4s、全覆盖需 ≈39s ⇒ 会把一次账行追加拖成锁队列排队者（正门典型 1–2s、
        post-commit 回读另占 0.6–1.5s），⛔为"看起来不会红"这么干；治长尾的正面解在**持锁方**
        （syslog watch／auto-backup 的 `git add -A` 长持锁），⛔本件代改。
        残余面与人工出口：撞长尾＝8.0s 用尽后落 🔴＋打印 `git update-index --cacheinfo <blob>,变更日志.md`
        ＋显形「本件未删锁」；且下次正门按 C13 形态会显形 ⚠️KEEP（⛔静默），不靠把上限设成分钟级假装闭环。
        ⛔删锁、⛔绕锁（不拿 GIT_INDEX_FILE 之类假对齐）、⛔为过闸删掉对齐腿（删腿＝把 D4 请回来）。
        每轮重试前**重读索引现值再判**：等待窗口里他窗可能刚 staged 自己的内容，
        ⛔拿首轮读到的旧判定盲写＝覆盖他人暂存（与 C7 同一条保护，只是多了时间维度）。
        ⚠️ 本轮实测揪出一处**回落后果**（已钉成夹具 C13）：一次 🔴 之后索引停在**更老的 HEAD blob**，
        下一次正门的对齐腿会把它判成「他人已 staged」⇒ 走 ⚠️KEEP 而⛔不再补对齐，**幻影不自愈**，
        只有他窗 `git add` 该账本才清。根治需区分「索引滞后」与「他人暂存」（比索引 blob 是否等于
        某祖先 HEAD 的账本 blob）——那是 KEEP 契约的安全权衡（放宽＝可能覆盖真在制的人）。
        ✅ **皮叔 2026-12-03 已定案：②不放宽 KEEP** ⇒ 上句只作备选记录，⛔据此改判据；幻影不自愈
        从此是**设计内代价**，人工出口＝🔴 行打印的 `git update-index --cacheinfo <blob>,<账本>`
        （执行前先验前置：index blob 是否等于某祖先账本，等则＝滞后、不等＝他人在制⛔动）。
        **③持锁方转单**＝`自定义层/待完成工作/2026-12-03-持锁方git-add-A长持锁-watch-auto-backup归属窗-派单.md`。
        本段所有数字以模块头 v1.9.5 段的**同一张表**为准（⛔两处各写一套），数据截止 2026-12-03 13:29–14:03。
    调参面：env `BLUOTUO_CHANGELOG_ALIGN_WAIT_S=<秒>` 覆盖上限（0＝不等，等同 v1.9.1 行为；
        夹具 C12 用它把预算压回旧 0.9s 做**变异腿**，自证"参数与现场匹配"这件事被尺锁住）。
    刹车：env `BLUOTUO_CHANGELOG_NO_INDEX_ALIGN=1` 整腿停用（回退 v1.9 行为）。
    """
    if os.environ.get("BLUOTUO_CHANGELOG_NO_INDEX_ALIGN") == "1":
        print("[changelog_append]INDEX_ALIGN SKIPPED(env BLUOTUO_CHANGELOG_NO_INDEX_ALIGN=1 刹车)")
        return
    raw_cap = os.environ.get("BLUOTUO_CHANGELOG_ALIGN_WAIT_S", "")
    try:
        cap = float(raw_cap) if raw_cap else ALIGN_LOCK_WAIT_S
        if cap < 0:
            raise ValueError(raw_cap)
    except ValueError:
        print("[changelog_append]INDEX_ALIGN ⚪ 调参面 BLUOTUO_CHANGELOG_ALIGN_WAIT_S=%r 非非负数"
              "⇒ 按默认 %.1fs（⛔静默采纳坏值）" % (raw_cap, ALIGN_LOCK_WAIT_S))
        cap = ALIGN_LOCK_WAIT_S
    lock = _git_lock_path(repo)
    t_start = time.time()
    n = 0
    while n < ALIGN_MAX_TRIES:
        n += 1
        ls = _g(repo, "ls-files", "--stage", "--", rel)
        if ls.returncode != 0:
            print("[changelog_append]INDEX_ALIGN ⚪ 索引不可读（%s）⇒ 不判不写"
                  % ls.stderr.decode()[:60].strip())
            return
        entries = [l for l in ls.stdout.decode().splitlines() if l.strip()]
        if len(entries) != 1:
            print("[changelog_append]INDEX_ALIGN ⚪ 索引条目 %d 条（非单档形态）⇒ 不猜，人工核"
                  % len(entries))
            return
        idx_blob = entries[0].split()[1]
        prev_blob = _g(repo, "rev-parse", "%s:%s" % (prev_head, rel)).stdout.decode().strip()
        cur_head = _g(repo, "rev-parse", "HEAD").stdout.decode().strip()
        cur_blob = _g(repo, "rev-parse", "%s:%s" % (cur_head, rel)).stdout.decode().strip()
        if not cur_blob:
            print("[changelog_append]INDEX_ALIGN ⚪ 当前 HEAD 无此账本 ⇒ 不写（⛔凭空造条目）")
            return
        waited = time.time() - t_start
        tail = "" if n == 1 else "（第%d次·等锁共%.2fs／上限%.1fs）" % (n, waited, cap)
        if idx_blob == cur_blob:
            print("[changelog_append]INDEX_ALIGN ALREADY（索引≡HEAD）%s"
                  % ("" if n == 1 else "·等待期间他窗已自行对齐%s" % tail))
            return
        if idx_blob != prev_blob:
            print("[changelog_append]INDEX_ALIGN ⚠️ KEEP——索引里是他人已 staged 的不同内容"
                  "（index=%s ≠ 提交前HEAD=%s），⛔覆盖他人暂存。幻影态需人工处置："
                  "git diff --cached -- %s 自查后决定重提或 restore --staged"
                  % (idx_blob[:9], prev_blob[:9], rel))
            return
        ui = _g(repo, "update-index", "--cacheinfo", "100644,%s,%s" % (cur_blob, rel))
        if ui.returncode == 0:
            print("[changelog_append]INDEX_ALIGN ALIGNED（index %s→%s≡HEAD）%s"
                  % (idx_blob[:9], cur_blob[:9],
                     "" if n == 1 else "·重试后成功%s" % tail))
            return
        err = ui.stderr.decode()[:60].strip()
        spent = time.time() - t_start
        if cap - spent <= 0:
            print("[changelog_append]INDEX_ALIGN 🔴 写索引失败（尝试 %d 次／等锁共 %.2fs＝上限 %.1fs 用尽，"
                  "末次：%s）——提交已生效不回滚，本件未删锁；手动修法：git update-index --cacheinfo %s,%s"
                  % (n, spent, cap, err, cur_blob[:9], rel))
            return
        print("[changelog_append]INDEX_ALIGN ⏳ 第 %d 次抢锁失败（%s）⇒ 轮询等锁释放"
              "（剩余预算 %.2fs／上限 %.1fs，⛔删锁·⛔绕锁，交 git 自己排队）"
              % (n, err, cap - spent, cap))
        _wait_lock_release(lock, cap - spent)


# 包内/装机态自测替身（作者侧 post_commit_selfcheck 未随包分发时使用）：与真件同 logger 调用契约
_PKG_SELFCHECK_STUB = (
    "import os, sys, subprocess\n"
    "a = sys.argv[1:]\n"
    "rev = a[a.index('--rev') + 1] if '--rev' in a else ''\n"
    "via = a[a.index('--via') + 1] if '--via' in a else 'hook'\n"
    "lg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guard_invocation_logger.py')\n"
    "subprocess.run([sys.executable, lg, '--guard', 'post_commit_selfcheck', '--source', 'manual' if via != 'hook' else 'hook_auto', '--exit', '0', '--detail', 'sha=%s via=%s (fixture_selfcheck)' % (rev, via)], capture_output=True, timeout=10)\n"
    "print('SELFCHECK stub ok')\n"
)


def _notify_selfcheck(repo, sha):
    """v1.9.1 回读补盖腿（2026-12-03 验收窗 D3 必修）。

    病：plumbing 提交不触发任何 git hook ⇒ 本件造的这笔账本提交**既不过 pre-commit 16 闸，
        也不被 post-commit 回读盖到**（实测 `grep -c 83d6409d5` 台账 = 0 命中）。
        最该看的那笔提交恰好漏网＝第二把钥匙没装锁孔。
    修法：提交成功后显式调一次 `post_commit_selfcheck.py --rev <新 sha> --via changelog_plumbing`
        ——同判据、同台账格式，靠 detail 里的 `via=` 与 hook 触发的记录区分来源。
        调用失败/件缺失一律 ⚠️ 显形，⛔把"没回读"读成"回读过且通过"，也⛔因此改退出码
        （行已入库是本件主职，回读是附加闸）。
    刹车：env `BLUOTUO_CHANGELOG_NO_SELFCHECK=1` 停用（回退 v1.9 行为）。
    """
    if os.environ.get("BLUOTUO_CHANGELOG_NO_SELFCHECK") == "1":
        print("[changelog_append]SELFCHECK SKIPPED(env BLUOTUO_CHANGELOG_NO_SELFCHECK=1 刹车)")
        return
    me = os.path.realpath(__file__)
    sc = os.path.join(os.path.dirname(me), "post_commit_selfcheck.py")
    if not os.path.isfile(sc):
        # 装机态判据与 install_scripts.py _ever_installed 同源（外部 issue#15）：
        # post_commit_selfcheck.py 属作者侧件未随包分发，装机态报 🔴 会误导端用户与 AI。
        _mc_cands = []
        if os.path.basename(os.path.dirname(me)) == "脚本中心":
            _mc_cands.append(os.path.dirname(os.path.dirname(me)))
        if repo:
            _mc_cands.append(os.path.abspath(repo))
        _installed = any(
            os.path.isfile(os.path.join(_m, ".install", _mk))
            for _m in _mc_cands
            for _mk in ("version", "step7-done.md", "versions.json")
        )
        if _installed:
            print("[changelog_append]SELFCHECK ⚪ N/A（post_commit_selfcheck.py 属作者侧件·未随包分发，跳过回读）")
        else:
            print("[changelog_append]SELFCHECK 🔴 回读件缺失: %s ⇒ 本笔账本提交未被回读"
                  "（这不等于「回读通过」）。手动补跑：python3 %s --rev %s" % (sc, sc, sha[:9]))
        return
    try:
        p = subprocess.run([sys.executable, sc, "--rev", sha, "--via", "changelog_plumbing"],
                           capture_output=True, text=True, cwd=repo, timeout=30)
        out = (p.stdout or "").strip()
        if p.returncode == 0 and out:
            print(out)
        else:
            print("[changelog_append]SELFCHECK ⚠️ 回读件 rc=%d 无输出 ⇒ 本笔未被回读覆盖，"
                  "手动补跑：python3 %s --rev %s" % (p.returncode, sc, sha[:9]))
        err = (p.stderr or "").strip()
        if err:
            print("[changelog_append]SELFCHECK stderr: %s" % err[:160])
    except Exception as e:
        print("[changelog_append]SELFCHECK ⚠️ 调用异常 %r ⇒ 本笔账本提交未被回读" % (e,))


def isolate_commit(target, rows, msg, max_try=3):
    """把 rows 叠在 HEAD 版账本上做一笔只含自己行的提交。返回短码或显形串。"""
    if os.environ.get("BLUOTUO_CHANGELOG_NO_COMMIT") == "1":
        return "SKIPPED(env BLUOTUO_CHANGELOG_NO_COMMIT=1 刹车)"
    if not rows:
        return "SKIPPED(无可提交行)"
    repo = _find_repo(target)
    if not repo:
        return "SKIPPED(账本不在 git 仓内)"
    rel = os.path.relpath(os.path.realpath(target), repo).replace(os.sep, "/")
    sr = _g(repo, "symbolic-ref", "-q", "HEAD")
    if sr.returncode != 0:
        return "SKIPPED(游离 HEAD·不猜分支)"
    ref = sr.stdout.decode().strip()
    last = "未进入循环"
    for _ in range(max_try):
        hr = _g(repo, "rev-parse", "HEAD")
        if hr.returncode != 0:
            last = "取不到 HEAD"
            continue
        head = hr.stdout.decode().strip()
        br = _g(repo, "show", "{}:{}".format(head, rel))
        if br.returncode != 0:
            return "SKIPPED(HEAD 无此账本·⛔凭空建提交)"
        if _g(repo, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
            return "SKIPPED(空仓无提交·留给首个正常提交)"
        blob = br.stdout
        if blob and not blob.endswith(b"\n"):
            blob += b"\n"
        blob += ("\n".join(rows) + "\n").encode("utf-8")
        ho = subprocess.run(["git", "-C", repo, "hash-object", "-w", "--stdin"],
                            input=blob, capture_output=True)
        if ho.returncode != 0:
            last = "hash-object 失败: " + ho.stderr.decode()[:80]
            continue
        sha = ho.stdout.decode().strip()
        idx = os.path.join(tempfile.mkdtemp(prefix="cla_idx_."), "i")
        if _g(repo, "read-tree", "--empty", index=idx).returncode != 0:
            last = "read-tree --empty 失败"
            continue
        if _g(repo, "read-tree", head, index=idx).returncode != 0:
            last = "read-tree HEAD 失败"
            continue
        if _g(repo, "update-index", "--add", "--cacheinfo",
              "100644,{},{}".format(sha, rel), index=idx).returncode != 0:
            last = "update-index 失败"
            continue
        tr = _g(repo, "write-tree", index=idx)
        if tr.returncode != 0:
            last = "write-tree 失败"
            continue
        ct = _g(repo, "commit-tree", tr.stdout.decode().strip(), "-p", head, "-m", msg)
        if ct.returncode != 0:
            last = "commit-tree 失败"
            continue
        new = ct.stdout.decode().strip()
        ur = _g(repo, "update-ref", ref, new, head)     # CAS：被别人推进则重试
        if ur.returncode != 0:
            last = "ref 被并发推进（CAS 失败·重试）: " + ur.stderr.decode()[:60]
            continue
        try:
            os.remove(idx)
        except OSError:
            pass
        # v1.9.1 同轮两腿：先把共享索引对齐（D4 幻影暂存），再补回读（D3 plumbing 不过 hook）
        _align_index(repo, rel, head)
        _notify_selfcheck(repo, new)
        return new[:9]
    return "FAILED({})".format(last)


def main():
    if "--selftest" in sys.argv or "--self-test" in sys.argv:   # 夹具入口·不参与写入判据
        sys.exit(selftest())                                     # （D7 两种拼法都认·防拼错被读成"跑过了"）
    ap = argparse.ArgumentParser(description="变更日志唯一合法写入口（append-only 协议）")
    ap.add_argument("--tool", required=True, help="执行端工具名（规范名·如 DeepSeek Harness）")
    ap.add_argument("--file", required=False, help="本次变更涉及的主文件/范围（表内第3列·--claim 模式可省）")
    ap.add_argument("--version", default="—", help="版本变化（表内第4列·无则填 —）")
    ap.add_argument("--desc", required=False, help="一句话说明（表内第5列）")
    ap.add_argument("--desc-file", default=None,
                  help="从文件读取说明（含 emoji／长文本优先用它·绕开 argv 传输层丢字符）")
    ap.add_argument("--target", default=DEFAULT_TARGET, help="账本路径（默认中央变更日志·可用于隔离压测）")
    ap.add_argument("--commit", dest="commit", action="store_true", default=True,
                    help="追加后为本行做行级隔离提交（v1.9 默认开·他人未提交行不被卷提）")
    ap.add_argument("--no-commit", dest="commit", action="store_false",
                    help="只追加不提交（回退 v1.8 行为·另一道刹车）")
    ap.add_argument("--claim", action="append", default=[], metavar="标记",
                    help="不追加新行：把账本里含该标记、且 HEAD 尚无的行做行级隔离提交（可重复）")
    a = ap.parse_args()

    # ①' 补登模式（v1.9）：账本里已有我的行但没入库（例如上一轮为避免卷提而搁置），
    #     按本行独有标记认领并提交——⛔整文件提交（那会连别人未定稿一起提）。
    if a.claim:
        target = a.target
        if not os.path.exists(target):
            fail(3, "[拒做] 账本不存在: {}".format(target))
        repo = _find_repo(target)
        if not repo:
            print("[changelog_append]CLAIM SKIPPED 账本不在 git 仓内（显形·非静默）", file=sys.stderr)
            sys.exit(3)
        rel = os.path.relpath(os.path.realpath(target), repo).replace(os.sep, "/")
        hr = _g(repo, "rev-parse", "HEAD")
        br = _g(repo, "show", "{}:{}".format(hr.stdout.decode().strip(), rel)) if hr.returncode == 0 else None
        in_head = set((br.stdout.decode("utf-8", "replace").splitlines()
                       if br and br.returncode == 0 else []))
        mine, seen = [], set()
        for line in open(target, encoding="utf-8", errors="replace").read().splitlines():
            if line in in_head or line in seen:
                continue
            if any(m in line for m in a.claim):
                mine.append(line)
                seen.add(line)
        if not mine:
            print("[changelog_append]CLAIM 0 行——标记没匹配到 HEAD 之外的行（{}）".format("、".join(a.claim)),
                  file=sys.stderr)
            sys.exit(2)
        res = isolate_commit(target, mine, "[changelog] {} 补登 {} 行（行级隔离·{}）".format(
            a.tool, len(mine), datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
        print("CLAIM_ROWS {}".format(len(mine)))
        print("COMMIT {}".format(res))
        if res.startswith("FAILED"):
            fail(3, "[严重] 行级隔离提交失败: {} —— 账本已落盘未入库；手动恢复："
                    "git add 本件后自行 commit，或跑 --no-commit 后交人工".format(res))
        sys.exit(0)

    # ① 输入校验（不合格 exit 2·此时账本一个字节都没动）
    today = datetime.date.today().isoformat()
    if bool(a.desc) == bool(a.desc_file):
        fail(2, "[拒写] --desc 与 --desc-file 必须二选一")
    _raw_desc = a.desc
    if a.desc_file:
        _p = os.path.expanduser(a.desc_file)
        if not os.path.exists(_p):
            fail(2, "[拒写] --desc-file 不存在: {}".format(_p))
        with open(_p, encoding="utf-8") as _f:
            _raw_desc = _f.read()
    tool, file_, desc = a.tool.strip(), a.file.strip(), " ".join(str(_raw_desc).split())
    version = (a.version or "—").strip() or "—"
    # v1.5.4 U+FFFD 写前闸（2026-10-12 成长箱 Loop 亲造实证）：命令行 argv 经传输层会把 astral emoji
    # 打成两个 U+FFFD 落进账本＝静默 mojibake；同一病已让 反哺日志 R-20261012-03 的 📅 隐身、
    # 整条条目躲过全部闸门校验（schema_check v2.2.2 首跑才逮住）。拒写不照收——坏字节进不了 444 账本；
    # 正路是长文本走 --desc-file（读文件不走 argv）。
    for _nm, _v in (("tool", tool), ("file", file_), ("version", version), ("desc", desc)):
        if "\ufffd" in _v:
            fail(2, "[拒写] {} 字段含 U+FFFD 替换符（传输层 mojibake）——含 emoji 的说明请改走 "
                    "--desc-file <路径>，或去掉 emoji 重跑".format(_nm))

    if not tool or not file_ or not desc:
        fail(2, "[拒写] --tool/--file/--desc 均不能为空")

    # v1.6(2026-11-06·童灵根治「跨键版本互灌」)：多文件合记行的版本归属依赖 guard 提取器的
    # 行级多文件判定，而该判定只认 ASCII `+` / `{}` / 逗号——写入惯例却是全角「＋」，
    # 于是 guard 把这类行当**单文件行**扫 $5，把同一个版本灌给行内每个成员。
    # 实证（本轮自造）：`摘要版＋shadow_sleep_gate.py | v8.55→v8.56／gate v1.0→v1.2`
    # 让 shadow_sleep_gate.py 在中央账的真身 v1.2 被 v8.56 覆盖。
    # 姿势：⛔不盲改 72KB 共享匹配器（380 行历史一次性翻成报警=代价不对称·#C256），
    # 改在源头——多成员时逐成员成行，版本按位绑定并写进 guard 的**文件列注记通道**
    # `path(vX.Y.Z)`（该通道天然按 key 绑定，本就是设计给多文件行用的合法形态）。
    # 单成员行走原路径，零行为变化。v1.7 起切分形态与展开逻辑提为 build_rows()（夹具可直调）。
    try:
        rows = build_rows(today, tool, file_, version, desc)
    except Reject as e:
        fail(2, str(e))
    row = "\n".join(rows)
    for _r in rows:
        if not _r.startswith("| {} | ".format(today)) or not _r.endswith(" |"):
            fail(2, "[拒写] 行格式异常：{}".format(_r))
        # v1.8 列数硬闸：5 列表＝6 个竖线。esc_cells 已使裸竖线不可能落账，此处兜住
        # 未来新增字段绕过转义的情况（⛔让坏行写到盘上再被 pre-commit 逮）。
        if _r.count("|") != 6:
            fail(2, "[拒写] 表格列数异常（应 6 竖线＝5 列，实得 {}）：{}"
                    .format(_r.count("|"), _r[:120]))
    _piped = sum(esc_cells(x)[1] for x in (desc, a.file, version))
    if _piped:
        print("⚙️ [列数保护] 说明/文件/版本内 {} 处裸 ASCII 竖线已转全角｜"
              "（防表格撑列·原文语义不变）".format(_piped), file=sys.stderr)

    # ② 受控追加（按需解锁 → O_APPEND → finally 回锁）
    target = a.target
    if not os.path.exists(target):
        fail(3, "[拒写] 账本不存在: {}".format(target))
    try:
        cur = stat.S_IMODE(os.stat(target).st_mode)
        if cur & 0o222 == 0:            # 只读态才解锁（已是可写则不动）
            os.chmod(target, UNLOCK_MODE)
        needs_nl = False
        try:
            with open(target, "rb") as fb:
                fb.seek(-1, os.SEEK_END)
                needs_nl = fb.read(1) != b"\n"
        except OSError:
            pass                        # 空文件
        with open(target, "a", encoding="utf-8") as f:
            f.write(("\n" if needs_nl else "") + row + "\n")
    except Exception as e:
        fail(3, "[错误] 追加失败: {}\n手动恢复指引: chmod 644 '{}' 后人工补行:\n{}".format(e, target, row))

    # ③ 回锁断言（裸奔 = 最严重的失败模式·必须大声喊出来）
    try:
        if stat.S_IMODE(os.stat(target).st_mode) != LOCK_MODE:
            os.chmod(target, LOCK_MODE)
    except Exception as e:
        fail(3, "[严重] 回锁失败: {} —— 账本正在裸奔！立即执行: chmod 444 '{}'".format(e, target))
    end_mode = stat.S_IMODE(os.stat(target).st_mode)
    print("APPENDED {} bytes -> {}".format(len(row.encode("utf-8")), target))
    print("TIME {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    for _r in rows:
        print("ROW {}".format(_r))          # v1.6: 多成员逐行回显——原单条 ROW 打印让第 2..N 行
                                            # 不带前缀，AI relay 时看不见自己刚写了哪几个文件
    if end_mode != LOCK_MODE:
        fail(3, "[严重] 结束模式 {:o} != 444 —— 账本未回锁！".format(end_mode))
    print("LOCK 444 ok")

    # ④ 行级隔离提交（v1.9 默认开·两道刹车：--no-commit 与 env BLUOTUO_CHANGELOG_NO_COMMIT=1）
    #    目的不是"自动提交"，是**不把别人的未定稿卷进我的 commit**——账本是多窗共写的一格，
    #    git 的 pathspec 只能整文件，故在提交对象层拼 HEAD＋自己的行（见模块头 v1.9 注）。
    if a.commit:
        res = isolate_commit(target, rows, "[changelog] {} · {}（行级隔离·{}）".format(
            tool, a.file, datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
        print("COMMIT {}".format(res))
        if res.startswith("FAILED"):
            fail(3, "[严重] 行级隔离提交失败: {} —— 行已落盘未入库；手动恢复："
                    "git commit --only 变更日志.md（注意会带他人行）或交人工".format(res))


if __name__ == "__main__":
    main()
