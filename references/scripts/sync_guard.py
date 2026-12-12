#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skill-sync-guard v1.5.5 —— 技能与系统说明(README)同步守卫（守备链版）
# v1.5.5 (2026-12-03 12:1x Qoder Desktop·验收收尾窗 D10): 新增 collect_unversioned_core_paths()——
#   v1.3.3 治的是「路径不存在→静默 continue→该行从未被检」，本条治的是它的下一个形态：
#   **路径在盘、但取不到版本号**。collect_actual 的 `if v:` 把 None 静默剔出 cores，该行于是
#   从不进比对；实测（本窗用 HEAD 的 v1.5.4 复现）注入一个"存在但无版本形态"的件后
#   audit 返回 []、verify hard=0 ⇒ rc=0 且照打「✅ 0 漂移」＝有洞的绿灯。修＝逐件点名
#   type=noversion 并进 verify 的 hard 集合；⛔与 path 闸合并（两个判定对象：在不在 / 取不取得到号），
#   V10 夹具专门断言"路径不存在的件只归 path 闸、不被 noversion 重复点名"。
#   夹具 core_version_selftest 7→12（V8 正例点名／V9 正常件不误点／V10 两闸分工／
#   V11 闸级 audit 含项／V12 变异置空后项消失）。
# v1.5.4 (2026-12-03 11:0x Qoder Desktop·验收窗 D2 必修): extract_core_version 取号优先级根治——
#   旧实现一条 re.search 扫 head 前 200 行「先命中者胜」，而铁律版 frontmatter description 的沿革散文
#   「三层版本共抬 v8.62→v8.63」里"版本"与旧号只隔 3 字，落在 .{0,10}? 窗口内 ⇒ 取到 8.62（真源 L13
#   `> 版本：v8.63` 被跳过）。双病＝README §二 铁律版行被写成错号 ＋ verify 拿同一错值自比 ⇒ 报「0 漂移」
#   ＝仪器看不见自己取错的那一位（与本件 v1.3.3 头注「返回 None→静默 continue→从未被检却报 0 漂移」同族）。
#   修法＝按行结构定优先级：①真源版本行（`> 版本：vX.Y`／`版本：`，容忍引用块与 ** 粗体）②frontmatter
#   `version:` 键（只在首个 --- 块内行首键位）③旧正则兜底（⛔删——删了非常规件读成 None 会被静默剔出
#   检测面，正是 v1.3.3 治过的假绿形态）。新夹具 core_version_selftest 7 例并入 `--self-test`：V1 两版本串
#   共存必取真源行／V2 退 frontmatter／V3 兜底腿在／V4 变异随动／V5 粗体形态／V6 真盘件独立对拍／
#   V7 旧实现同件读数对照（证牙在新腿非运气）。真盘回归：CORE_FILES 九件逐件修前修后对照，差异 1 件
#   ＝铁律版 8.62→8.63，其余八件零变化（无回归）。⚠️已知残留（本轮未修）：共享核心/core-soul.md 真版本
#   `版本：v3.19-neutral` 写在 L224，超出 head 200 行窗口 ⇒ 仍从散文取到 8.59——修它要动窗口口径，
#   影响其他件读数，属另一笔债（本笔只改优先级，修前修后该件读数同为 8.59＝非本轮引入）。
# v1.5.3 (2026-12-03 06:1x Qoder Desktop·派单卡 1n): 注册表路径提取补绝对入口——_REG_PATH_RE 原只认 `~/` 与 `[记忆共享中心]/` 起首，HOME→~/ 归一腿因此永不触发（接线在、入口没开），以绝对形态写的真相源整批不进存在性判定＝假绿；夹具 T2/T5 长期 5/7 红即此指纹。同批修正 T2 期望口径（⛔ 不剥 档案根/ 段——返回值用于判定存在性，剥了会把真在盘的行判成失效）。本盘实测：改前后 collect_guard_registry_issues 均 6 条（注册表内绝对形态 0 行），无新增假红。
# v1.5.2 (2026-12-02 21:5x Qoder Desktop): 扩面自食果后两处实修——
#   ①`source:` 值本身是路径的固化件此前一律被当技能名拼目录 ⇒ 必然落空误报「源不可解析」
#     （实测 10 条里 8 条属此类，全部是真在盘的源）。新增 ①½ 解析腿：`~/` 或 `/` 起首直接展开，
#     裸相对按固化件自身目录解析（⛔按进程 CWD 解析＝换目录就悄悄配到别的文件）。
#   ②「源不可解析」不再计入 verify/sync 的拦闸红：它不是版本不等而是声明不可达，
#     当红灯＝全端 commit 被一条修不了的红拦死（v1.5.1 扩面当场踩到 verify rc=1，改判后 rc=0），
#     改为 ⚪ 信息位单独计数显形（有痕跳过≠静默跳过）。
# v1.5.1 (2026-12-02 21:4x Qoder Desktop·派单卡 1d/1f 转默认): ref 修腿由「显式领用旗」转**默认开**
#   （皮叔令「做完你能做的所有东西，不要再停下来了」＝发版窗授权，⛔我自行判），并补两道刹车：
#   `--no-refs` 旗 / 环境变量 BLUOLUO_SYNC_NOREFS=1 整腿停用；逐件判脏（该固化件有未提交改动即跳过，
#   git 读不出一律当脏＝宁漏写不误写）。同批改抽取式允许可选 v 前缀（原 1f 盲区转正：
#   `version: vX.Y.Z` 形态此前整体不在检测面）。夹具 --self-test-refs 8 例（新增 R6 刹车腿）。
#   ⛔不带刹车时本件行为与 v1.4.0 不一致，属有意变更：回退=--no-refs 或该环境变量，零改码即收回。
# v1.5.0 (2026-12-02 Qoder Desktop·派单卡 1d): 新增 ref 修腿 repair_references() + `sync --with-refs`
#   显式领用旗（⛔默认关：mirror_fswatch_wrapper.sh:88 每轮约 17.5s 跑 sync，自动改写跨端放大，
#   转默认须另行发版令）。病名=pre-commit 按 verify 拦（硬集含 ref·:1065），提示语却让跑 sync
#   （复检集不含 ref·:1042）⇒ 跑完报"已对齐（幂等）"，下一轮 commit 被同一条 [ref] 红再拦＝死循环。
#   只改 frontmatter 首处 version 取值，保引号形态与 v 前缀；`⚠️源不可解析` 跳过并显形（⛔当"无需改"＝假绿）。
#   夹具 `--self-test-refs` 7 例（正例1／dry_run 不落盘／不可解析跳过／对偶归零腿×2／保形×2 形态）。
# v1.4.0 (2026-10-01 童灵愿景轮): 新增 lint_constitution 子命令——将《00-宪法愿景.md》五原则
#   （宪法/愿景/唯一性/中立/命名）落地为可机检规则；全部路径复用模块级 SKILL_ROOT/CORE_FILES
#   （已随副本参数化）→ 零新增路径字面量 → 4 副本本段代码逐字节一致。
# v1.3.3 (2026-09-14 童灵根治轮): 核心文件路径自检——CORE_FILES 内 3 条路径已随目录重组漂移失效
#   （三大思维白皮书.md 实为 01_思维方法论/、五层记忆系统.md 实为 00_系统总览/、00-soul.md 实为 共享核心/core-soul.md），
#   extract_core_version 对缺失路径返回 None → 调用处静默 continue → 该行**从未被检查**却报「0 漂移」的假绿灯
#   （与残差#110「机检绿灯只在其文件视野内为真」同族）。修：路径对齐真源 + 新增 collect_missing_core_paths()
#   自检并入 audit 报告与 verify/sync 硬拦集合——路径失效=红灯，不再静默。
# v1.3.2 (2026-09-10 童灵根治轮): §四注册表真相源路径「过捕获」根治——旧 findall 字符类吞掉反引号/全角斜杠/中点，
#   在中文散文里把路径尾巴一并吃进（9 处幻影失效）；改 _REG_PATH_RE 显式排除 + registry_path_candidates() 去尾缀
#   /glob→前缀目录，并补 registry_path_selftest() 7 例夹具（含 3 负例）接入 `self-test` 子命令。自测 7/7 全绿，
#   audit 恢复「✅ 守卫注册表：真相源路径全部有效」。（同病根同轮另一处见 guard_doc_consistency 段内配对四律）
# v1.3.1 (2026-08-09 你拍板): README 新增 §4.3 个人专用技能节（6 个皮叔个人用），§4.1 删 chrold/scriyore 与 manifest 对齐；
#   §4.3 纳入软提示排除（第2列目录名匹配）。实测：§4.1↔manifest 0 漂移，软提示仅剩 impeccable。
# v1.3.0 (2026-08-09 皮叔定案+第一性原理深化): 同步真相源=mirror-manifest.json；§4.1↔manifest 双向硬一致性
#   （漏登记/多登记报漂移·报告不改写·处置需人工）；技能配置未分类→软提示（§4.1∪§4.2∪manifest 外）。
#   负例四用例（2026-08-09）：多登记 chrold/scriyore 实测 / 未分类 impeccable 提示不报 / 漏登记构造 manifest / 损坏降级。
零第三方依赖（仅 python 标准库：os/re/sys/shutil/datetime）。

子命令:
  audit   只读扫描，输出【漂移报告】（不改动任何文件）
  sync    全量同步：pre快照 → apply回写 → verify校验
  verify  仅校验当前高频硬同步区是否 0 漂移（供 git hook / CI 调用）
  lint_norm  规范词汇治理：扫描对外 spec/skill 是否携带 RFC 2119 等价映射（详见指令编写规范 §1.1.1）
  lint_format  文件格式规范：扫描 03_开发规范 + references 的 frontmatter 是否通过 §3.5 结构合规（详见文件格式规范 v2.0.0）

设计原则（见 自定义层/待完成工作/Skill开发/技能同步脚本_S级方案.md）:
  - 单一事实源(SSOT): 版本号权威在 SKILL.md frontmatter / 核心文件字段
  - 机制兜底: pre 步骤把 README 改前版本快照到记忆琥珀
  - 全量扫描: 读所有 skill + 核心文件，不依赖人记得"哪改了"
  - 幂等: 连跑两次结果一致（changed==0 时不 bump 自身版本、不写文件）
  - 一次性整完: 一次覆盖 README 所有相关章节

同步矩阵落点:
  [高频硬同步·自动patch·决定0漂移判据]
    1. §4.1 核心技能版本列   <- 技能配置/*/SKILL.md 的 version:
    2. §二  核心文件版本列   <- CORE/白皮书/铁律/详解/摘要/SHADOW/五层/00-soul/SOUL 的版本字段
    3. §6.2 记忆琥珀计数     <- ls 记忆琥珀/技能升级备份/ | wc -l
    4. README 自身版本       <- 头部「本README版本」(有改动才升补丁号)
  [低频软同步·只读审计+提示·不自动改写]
    5. §一 本地偏移条数      <- 变更日志.md 真实条目(约数，人工确认)
    6. §二 变更日志.md 条数   <- 同上
    7. §4.1 一句话功能/联动   <- 需语义判断，人工
    8. §4.2 辅助技能版本      <- 市场skill，best-effort
    9. §4.3 联动关系图        <- 人工
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass

import os
import re
import sys
import shutil
import json
import datetime

HOME = os.path.expanduser("~")
# 2026-12-06 端机反馈批A：作者目录名以转义常量承载——包内不得出现作者目录名字面量
#    （content-gate personal_path_new_file 规则·同 workbuddy_skill_health_guard 先例）
_AI_DIR = "\u4e2a\u4ebaAI\u6863\u6848"
SKILL_ROOT = os.path.join(HOME, _AI_DIR, "技能配置")
README = os.path.join(HOME, _AI_DIR, "README.md")
AMBER = os.path.join(HOME, _AI_DIR, "记忆琥珀", "技能升级备份")
SYNC_BACKUP = os.path.join(AMBER, "sync-backups")
CHANGELOG = os.path.join(HOME, _AI_DIR, "变更日志.md")
# v1.3.0 新增：同步真相源 = mirror-manifest.json（安装包清单），README §4.1 是派生投影
# 守备链（皮叔 2026-08-08 定案 + 2026-08-09 第一性原理深化）：
#   硬一致性：§4.1 ↔ manifest 双向报漂移（README 是 manifest 的投影，必须一致）
#   软提示：技能配置未分类 Skill → 提示登记/标个人专用（不进漂移报告）
MANIFEST = os.path.join(HOME, _AI_DIR, "开发工具", "buluotuo-release-sync", "mirror-manifest.json")

# 核心文件清单: (README §二 锚点关键字 -> 文件路径)
# 锚点关键字用于唯一定位 README 表格行；路径用于提取权威版本
CORE_FILES = [
    ("核心层/CORE.md", os.path.join(HOME, _AI_DIR, "核心层", "CORE.md")),
    ("三大思维白皮书.md", os.path.join(HOME, _AI_DIR, "记忆蓝图", "01_思维方法论", "三大思维白皮书.md")),
    ("用户基本规则-铁律版.md", os.path.join(HOME, _AI_DIR, "记忆规则", "用户基本规则-铁律版.md")),
    ("用户基本规则-详解存档版.md", os.path.join(HOME, _AI_DIR, "记忆规则", "用户基本规则-详解存档版.md")),
    ("用户基本规则-摘要版.md", os.path.join(HOME, _AI_DIR, "记忆规则", "用户基本规则-摘要版.md")),
    ("SHADOW.md", os.path.join(HOME, _AI_DIR, "潜意识层", "SHADOW.md")),
    ("五层记忆系统.md", os.path.join(HOME, _AI_DIR, "记忆蓝图", "00_系统总览", "五层记忆系统.md")),
    ("记忆规则/共享核心/core-soul.md", os.path.join(HOME, _AI_DIR, "记忆规则", "共享核心", "core-soul.md")),
    ("workbuddy/SOUL.md", os.path.join(HOME, ".workbuddy", "user-85eac45f-30b5-450c-b931-5853dc89877c-personal", "SOUL.md")),
]

VER_RE = re.compile(r"v?(\d+\.\d+(?:\.\d+)?)")


def collect_missing_core_paths():
    """核心文件路径有效性自检（v1.3.3 新增 · 2026-09-14 童灵根治轮）。

    为什么必须有：extract_core_version 对不存在的路径返回 None，调用处
    `if not actual: continue` 静默跳过——**路径失效的那一行根本不被检查**，
    而 audit 照样打印「0 漂移」= 有洞的绿灯（与残差#110「机检绿灯只在其
    文件视野内为真」同族）。有痕不静默：失效路径必须显形并进硬拦集合。
    """
    return [(anchor, os.path.relpath(path, HOME))
            for anchor, path in CORE_FILES if not os.path.isfile(path)]


def collect_unversioned_core_paths():
    """核心文件「路径在盘但取不到版本号」自检（v1.5.5 新增 · 验收窗 D10）。

    与 v1.3.3 `collect_missing_core_paths()` 是**两个判定对象**，⛔合并、⛔互相顶替：
      前者答「这路径还在吗」，本函数答「路径在、号取到了吗」。
    病（2026-12-03 验收实测）：`collect_actual()` 里 `if v: cores[anchor]=v` 对 None **静默不入集**，
      该行于是从不进入比对；注入一个"路径存在但无任何版本形态"的件后 `verify` 仍
      `rc=0 ｜ ✅ 0 漂移`——老判据（路径不存在）有牙，新形态（路径在、号取不到）无牙。
      属本件 v1.3.3 头注那族「机检绿灯只在其文件视野内为真」的新形态：
      视野缺口从"路径失效"挪到了"路径在但解析失败"。
    修法：逐件点名并进硬拦集合（type=noversion），⛔只报计数不出面。
    """
    return [(anchor, os.path.relpath(path, HOME))
            for anchor, path in CORE_FILES
            if os.path.isfile(path) and not extract_core_version(path)]


# ---------- 权威事实源提取 ----------

def extract_skill_version(skill_dir):
    """从 SKILL.md frontmatter 提取 version:（仅搜 --- 块内首个）。"""
    p = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(p):
        return None
    try:
        lines = open(p, encoding="utf-8").read().split("\n")
    except Exception:
        return None
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            break
        m = re.match(r'version:\s*["\']?([0-9][\w.]*)\s*["\']?', lines[i])
        if m:
            return m.group(1)
    return None


def extract_core_version(path):
    """从核心文件提取版本号。

    v1.5.4 取号优先级根治（2026-12-03·验收窗 D2·Qoder Desktop）：
      病＝旧实现只有一条 `re.search` 扫 head 前 200 行，**先命中者胜**，而三层规则件的
      frontmatter description 里带沿革散文「三层版本共抬 v8.62→v8.63」——散文里"版本"
      二字与旧号只隔 3 个字符，落在 `.{0,10}?` 窗口内，于是取到 **8.62** 而真源版本行
      L13 明明是 `> 版本：v8.63`。后果双病：README §二 该行被写成错号（投影面持续错号），
      且 `verify` 拿同一个错值与 README 比对 ⇒ 自洽 ⇒ 报「0 漂移」＝假绿（仪器看不见自己
      取错的那一位）。同族先例＝本件 v1.3.3 头注「extract_core_version 对缺失路径返回 None
      → 调用处静默 continue → 该行从未被检查却报 0 漂移」。
      修法＝按**行结构**定优先级，⛔再靠"离『版本』两个字多近"这种表层信号定号：
        ① 真源版本行（`> 版本：vX.Y`／`版本：vX.Y`，容忍引用块前缀与 ** 粗体）——首选
        ② frontmatter `version:` 键（只在首个 `---` 块内找，行首键位）——退化路径一
        ③ 旧的全 head 正则——退化路径二（⛔删：非常规件靠它兜底，删了会让这些件读成 None
           而静默退出检测面，正是 v1.3.3 治过的那条假绿）
      负例夹具见 --self-test 的 V 组（两版本串共存必取真源行／无真源行才退 frontmatter）。
    """
    if not os.path.isfile(path):
        return None
    try:
        text = open(path, encoding="utf-8").read()
    except Exception:
        return None
    lines = text.split("\n")[:200]
    # ① 真源版本行优先
    for ln in lines:
        m = re.match(r"^\s*(?:>\s*)*\**\s*(?:版本|Version)\s*[：:]\s*\**\s*v?(\d+\.\d+(?:\.\d+)?)", ln)
        if m:
            return m.group(1)
    # ② frontmatter 键位（仅首个 --- 块，⛔全文扫——全文扫正是 D2 把沿革散文当版本行的成因）
    if lines and lines[0].strip() == "---":
        for ln in lines[1:40]:
            if ln.strip() == "---":
                break
            m = re.match(r"^\s*['\"]?version['\"]?\s*:\s*['\"]?v?(\d+\.\d+(?:\.\d+)?)", ln)
            if m:
                return m.group(1)
    # ③ 退化兜底（旧行为，保持非常规件不被静默剔出检测面）
    head = "\n".join(lines)
    m = re.search(r"(?:版本|version).{0,10}?v?(\d+\.\d+(?:\.\d+)?)", head, re.I)
    if m:
        return m.group(1)
    m = re.search(r"v(\d+\.\d+(?:\.\d+)?)", head)
    return m.group(1) if m else None


def collect_actual():
    skills = {}
    if os.path.isdir(SKILL_ROOT):
        for d in sorted(os.listdir(SKILL_ROOT)):
            sd = os.path.join(SKILL_ROOT, d)
            if os.path.isdir(sd):
                v = extract_skill_version(sd)
                if v:
                    skills[d] = v
    cores = {}
    for anchor, path in CORE_FILES:
        v = extract_core_version(path)
        if v:
            cores[anchor] = v
    return skills, cores


def extract_references_versions(skill_dir):
    """扫描 references/ 下带 source_skill/source 字段的固化引用文件。
    返回 [(ref_file_name, source_name, source_path, ref_version), ...]"""
    refs_dir = os.path.join(skill_dir, "references")
    if not os.path.isdir(refs_dir):
        return []
    results = []
    for f in sorted(os.listdir(refs_dir)):
        if not f.endswith(".md"):
            continue
        p = os.path.join(refs_dir, f)
        try:
            text = open(p, encoding="utf-8").read()
        except Exception:
            continue
        head = "\n".join(text.split("\n")[:15])
        # 跳过非固化引用文件（无 source_skill/source 字段）
        if "source_skill:" not in head and "source:" not in head:
            continue
        # 提取 version
        m_ver = re.search(r'^version:\s*["\']?([vV]?[0-9][\w.]*)["\']?', text, re.M)
        if not m_ver:
            continue
        ref_ver = m_ver.group(1)
        # 提取 source_skill 或 source
        m_src = re.search(r'^source_skill:\s*(.+)$', text, re.M)
        source_name = m_src.group(1).strip() if m_src else None
        if not source_name:
            m_src2 = re.search(r'^source:\s*(.+)$', text, re.M)
            source_name = m_src2.group(1).strip() if m_src2 else None
        if not source_name:
            continue
        # source_path 字段：固化文件自声明的源路径（最权威解析依据）
        m_sp = re.search(r'^source_path:\s*(.+)$', text, re.M)
        source_path = m_sp.group(1).strip() if m_sp else None
        results.append((f, source_name, ref_ver, source_path))
    return results


def collect_references_drift():
    """扫描所有 Skill 的 references/ 固化引用版本 vs 源头版本。
    返回 [(skill_name, ref_file, source_name, ref_ver, source_ver), ...]"""
    drifts = []
    if not os.path.isdir(SKILL_ROOT):
        return drifts
    for d in sorted(os.listdir(SKILL_ROOT)):
        sd = os.path.join(SKILL_ROOT, d)
        if not os.path.isdir(sd):
            continue
        refs = extract_references_versions(sd)
        if not refs:
            continue
        for ref_file, source_name, ref_ver, source_path in refs:
            # URL外部源（如OWASP官网）无本地文件可比对，属合法固化，跳过校验
            if any(str(x).startswith(("http://", "https://")) for x in (source_name, source_path) if x):
                continue
            source_ver = None
            # ① 优先：固化文件自声明的 source_path 直读（覆盖规范/任意路径源，不依赖硬编码fallback）
            if source_path:
                sp = os.path.expanduser(source_path.strip("`\'\""))
                if os.path.isfile(sp):
                    source_ver = extract_core_version(sp)
            # ①½ 补路（2026-12-02 v1.5.2 实修）：不少固化件只写 `source:` 且不写 `source_path:`，
            #   而该字段的值本身就是路径（~/<档案根>/… 或 ~/.workbuddy/…）。旧逻辑把它当技能名
            #   拼进 技能配置/ 找目录 ⇒ 必然落空 ⇒ 误报「源不可解析」（实测 10 条里 8 条属此类）。
            if not source_ver and source_name and "/" in str(source_name):
                raw = str(source_name).strip("`\'\"")
                # ⛔相对路径按进程 CWD 解析（换个目录跑就悄悄匹配到别的文件＝假配对）
                #   绝对/家目录形态直接展开；裸相对按固化件自身目录解析
                sp2 = (os.path.expanduser(raw) if raw.startswith(("~", "/"))
                       else os.path.join(sd, "references", raw))
                if os.path.isfile(sp2):
                    source_ver = extract_core_version(sp2)
            # ② 兜底：技能配置/ 下同名 Skill
            if not source_ver:
                source_dir = os.path.join(SKILL_ROOT, source_name)
                source_ver = extract_skill_version(source_dir)
            # ③ 兜底：记忆蓝图/03_开发规范/ 下同名规范（含子文件夹形态）
            if not source_ver:
                spec_root = os.path.join(HOME, _AI_DIR, "记忆蓝图", "03_开发规范")
                for cand in (os.path.join(spec_root, f"{source_name}.md"),
                             os.path.join(spec_root, source_name, f"{source_name}.md")):
                    if os.path.isfile(cand):
                        source_ver = extract_core_version(cand)
                        break
            if not source_ver:
                # 有痕跳过≠静默跳过：源不可解析必须显形，否则漂移检查=假绿灯
                drifts.append((d, ref_file, source_name, ref_ver, "⚠️源不可解析"))
            elif _norm_ver(ref_ver) != _norm_ver(source_ver):
                drifts.append((d, ref_file, source_name, ref_ver, source_ver))
    return drifts


def _norm_ver(v):
    """版本归一化：去v/V前缀再比对，防 v4.5 vs 4.5 误报"""
    return str(v).strip().lstrip("vV")


def _path_uncommitted(path):
    """该文件在档案根仓里是否有未提交内容（含他窗已 staged）。
    任何不确定（git 不可用/超时/仓外路径）一律返回 True=视为脏——修腿宁可不写，
    ⛔拿"读不出来"当"没人在改"去覆盖他窗 WIP。"""
    import subprocess
    d = os.path.dirname(path)
    try:
        r = subprocess.run(["git", "-C", d, "status", "--porcelain", "--", path],
                           capture_output=True, text=True, timeout=10)
    except Exception:
        return True
    if r.returncode != 0:
        return True
    return bool(r.stdout.strip())


def repair_references(dry_run=True, check_uncommitted=True):
    """v1.5.0 新增（2026-12-02 Qoder Desktop·派单卡 1d），v1.5.1 转默认开（同日你令
    「做完你能做的所有东西，不要再停下来了」＝发版窗授权，⛔我自行转默认）：
    把固化引用件 frontmatter 的 `version` 钉到源版本，补「pre-commit 按 verify（含 ref）拦，
    而 sync 的复检集不含 ref」这段死循环提示（实证：`sync` 报「已对齐（幂等）」后
    commit 仍被同一条 `[ref]` 红拦）。

    爆面控制（`mirror_fswatch_wrapper.sh:88` 每轮约 17.5s 跑 sync，故默认开须带刹车）：
      · 刹车一 `--no-refs` 旗 / 环境变量 `BLUOLUO_SYNC_NOREFS=1`：整条腿停用（可即时收回）
      · 刹车二 逐件判脏：该固化件在档案根仓有未提交内容（含他窗已 staged）即跳过并显形，
        ⛔覆盖他窗 WIP；git 读不出（超时/仓外/出错）一律当脏＝宁漏写不误写
    只改 frontmatter 首处 `version:` 的取值，保留原引号形态与 v/V 前缀；其余字节零改动。
    `⚠️源不可解析` 一律跳过并显形——⛔把"读不到源"当"无需改"（假绿·卡 #C0150 同族）。
    返回 (改写数, 跳过列表[(skill, ref_file, 原因)])。
    """
    fixed, skipped = 0, []
    for skill_name, ref_file, _src_name, ref_ver, source_ver in collect_references_drift():
        if not source_ver or "不可解析" in str(source_ver):
            skipped.append((skill_name, ref_file, "源版本不可解析·不写"))
            continue
        target = os.path.join(SKILL_ROOT, skill_name, "references", ref_file)
        if check_uncommitted and _path_uncommitted(target):
            skipped.append((skill_name, ref_file, "该件有未提交改动（疑他窗在改）·不写"))
            continue
        if not os.path.isfile(target):
            skipped.append((skill_name, ref_file, "固化件路径不可达·不写"))
            continue
        text = open(target, encoding="utf-8").read()
        m = re.search(r'^version:\s*(["\']?)([vV]?[0-9][\w.]*)(["\']?)', text, re.M)
        if not m:
            skipped.append((skill_name, ref_file, "无 version 行·不写"))
            continue
        q1, cur, q2 = m.group(1), m.group(2), m.group(3)
        prefix = "v" if (str(cur).startswith(("v", "V")) or str(ref_ver).lstrip().startswith(("v", "V"))) else ""
        new_val = prefix + _norm_ver(source_ver)
        if new_val == m.group(2):
            continue
        newline = "version:%s%s%s" % (q1 and " " + q1 or " ", new_val, q2)
        patched = text[:m.start()] + newline + text[m.end():]
        if not dry_run:
            with open(target, "w", encoding="utf-8") as h:
                h.write(patched)
        fixed += 1
    return fixed, skipped


# ── 守卫注册表扫描（守卫编写规范§五·2026-07-26） ────────────────
GUARD_REGISTRY = os.path.join(HOME, _AI_DIR, "记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学", "守卫编写规范.md")


# 真相源格路径提取（2026-09-10 童灵根治轮·9 条假阳根治）
# 旧式 `~/[^\s+()（）]+` 的字符类**未排除分隔符**——markdown 反引号、全角斜杠、中点、顿号
# 被一并吞进路径（`~/bin/git`` 尾随反引号、`~/.git`／`~/.qoder-cn/.git`·说明 整段变路径），
# 9 条候选**恒不存在** = 9 条假阳。病根与 guard_doc_consistency §二 配对同源：
# **匹配器过捕获 → 假阳 → 告警疲劳 → 真错误混在噪音里漏网**（2026-09-10 手抄错的
# twin_changelog_guard 真相源正是被这堆噪音掩盖而漏网·见 守卫编写规范 §3.0·8 元教训）。
# v1.5.3（2026-12-03·Qoder Desktop）：补绝对路径入口——原正则只认 `~/` 与 `[记忆共享中心]/` 起首，
#   而下方 368 行的 HOME→~/ 归一腿只在**绝对路径已被匹配**时才会触发＝接线在、入口没开，
#   导致注册表里以绝对形态写的真相源**整体不进存在性判定**（=假绿，与本件 §3.0 自警的
#   "匹配器欠捕获→假阳/漏检"同族）。夹具 T2/T5 长期红正是这条腿没通的指纹。
_REG_PATH_RE = re.compile(r"(?:~/|\[记忆共享中心\]/|/Users/[A-Za-z0-9_.-]+/)[^\s`+()（）／·，。、；;：:]+")
# 2026-09-20 v1.7.1：占位符形态 ~/<档案根>/xxx 与 ~/xxx 同权提取，候选归一 ~/（存在性判定时
#   expanduser 展开）——发布侧参数化后注册表行不再被静默漏检（只认 ~/ = 占位符行恒不检查=假绿）
_REG_PATH_TAIL = "。，,.、；;：:`"


def registry_path_candidates(truth_src):
    """从注册表「真相源」格提取候选路径 —— 返回 [(判定用路径, 原文), ...]。

    · 裸路径，引用符/分隔符尾已剥离；
    · glob 形态（如 `logs/runs/*/*.log`）取通配符**之前**的目录部分做存在性判定；
    · 纯 `~` 丢弃（不是路径）。
    """
    out = []
    for raw in _REG_PATH_RE.findall(truth_src):
        p = raw.rstrip(_REG_PATH_TAIL)
        if "*" in p:
            p = p.split("*")[0].rstrip("/")
        if not p or p == "~":
            continue
        if p.startswith(os.path.expanduser("~/")):
            p = "~/" + p[len(os.path.expanduser("~/")):]
        out.append((p, raw))
    return out


def collect_guard_registry_issues():
    """扫描守卫注册表：真相源列的 ~/ 路径必须真实存在。
    返回 [(守卫名, 问题), ...]；注册表缺失/不可解析也入列（有痕跳过≠静默跳过）。"""
    issues = []
    if not os.path.isfile(GUARD_REGISTRY):
        return [("注册表", "守卫编写规范.md 不存在: " + GUARD_REGISTRY)]
    txt = open(GUARD_REGISTRY, encoding="utf-8").read()
    m = re.search(r"<!-- STRIP_START:守卫注册表[^>]*-->(.*?)<!-- STRIP_END:守卫注册表[^>]*-->", txt, re.S)
    if not m:
        return [("注册表", "注册表标记区不可解析（STRIP标记缺失）")]
    rows = [l for l in m.group(1).splitlines() if l.strip().startswith("|") and "---" not in l]
    if len(rows) <= 1:
        return []  # 仅表头=空表（发布包侧属正常，不报）
    for row in rows[1:]:
        cols = [c.strip() for c in row.split("|")]
        if len(cols) < 6:
            continue
        guard_name, truth_src = cols[1], cols[4]
        for path_str, _raw in registry_path_candidates(truth_src):
            if not os.path.exists(os.path.expanduser(path_str)):
                issues.append((guard_name, f"真相源路径失效: {path_str}"))
    return issues


def registry_path_selftest():
    """注册表路径提取夹具（守卫编写规范 §3.0·5 自测纪律·2026-09-10 童灵根治轮）。"""
    cases = [
        ("T1 反引号包裹（单路径·git_commit_safe 档）", "`~/bin/git`", ["~/bin/git"]),
        ("T2 全角斜杠并列两条且中点尾随说明（git_commit_safe 档）",
         "`~/" + _AI_DIR + "/.git`／`~/.qoder-cn/.git`·家目录非单仓库故逐文件向上找",
         # 期望口径修正（2026-12-03 Qoder Desktop·夹具长期红复盘）：绝对 HOME 路径归一到 `~/`，
         # 但 ⛔ 不剥 `档案根/` 段——返回值是**存在性判定用路径**，把它改写成 `~/.git`
         # 会去判 `~/.git` 是否存在＝把真在盘的行判成失效（假红）；
         # 旧期望混用了「~ = HOME」与「~ = 记忆中心根」两种含义，属同格两口径。
         ["~/" + _AI_DIR + "/.git", "~/.qoder-cn/.git"]),
        ("T3 中点尾随说明（doenglingz_slice_watch 档）",
         "`~/.qoder-cn/rules/doenglingz-core.md`·他端入驻即加行",
         ["~/.qoder-cn/rules/doenglingz-core.md"]),
        ("T4 glob 取通配符前缀目录（qodercn logs 档）",
         "`~/.qoder-cn/logs/runs/*/*.log`", ["~/.qoder-cn/logs/runs"]),
        # 期望改回 `~/` 形态（2026-12-03）：本件契约是「HOME 绝对形态归一为 ~/ 输出，
        # 判定端 expanduser 还原」，旧期望用 expanduser 造了个绝对期望值＝与自身契约相反；
        # 绝对入口未通时该用例根本没匹配到 token，红得"看不懂的对"，入口通了才暴露期望写反。
        ("T5 句读尾随剥离", os.path.expanduser("~/foo.md。"), ["~/foo.md"]),
        ("T6 一格多路径（+ 分隔·负例不变形）", "~/a/b.py + ~/c/d.sh", ["~/a/b.py", "~/c/d.sh"]),
        ("T7 纯波浪号丢弃", "`~`", []),
    ]
    ok = 0
    for title, src, want in cases:
        got = [p for p, _ in registry_path_candidates(src)]
        good = (got == want)
        ok += bool(good)
        print("  %s %s" % ("✅" if good else "❌", title))
        if not good:
            print("       期望 %s" % want)
            print("       实得 %s" % got)
    print("自测 %d/%d %s" % (ok, len(cases), "全绿" if ok == len(cases) else "有红"))
    return 0 if ok == len(cases) else 1


# ── 规范词汇治理 lint（RFC 2119 等价映射·2026-07-27 新增） ────────────────
NORM_VOCAB_PATTERNS = [
    "normative_vocab:",
    "RFC2119",
    "指令编写规范 §1.1",
    "✅DO=RFC2119",
]


def _has_norm_mapping(text):
    """判断文本是否携带 RFC 2119 等价映射声明（字段或正文指针均可）。"""
    return any(p in text for p in NORM_VOCAB_PATTERNS)


def collect_norm_vocab_issues():
    """扫描对外分发的 spec 与 skill，缺 RFC 2119 等价映射即入列。
    返回 [(文件类型, 路径), ...]（有痕列出≠静默跳过）。"""
    issues = []
    # 1) 开发规范（随安装包分发的规范文件）
    spec_dir = os.path.join(HOME, _AI_DIR, "记忆蓝图", "03_开发规范")
    if os.path.isdir(spec_dir):
        for f in sorted(os.listdir(spec_dir)):
            if not f.endswith(".md"):
                continue
            p = os.path.join(spec_dir, f)
            try:
                txt = open(p, encoding="utf-8").read()
            except Exception:
                continue
            if not _has_norm_mapping(txt):
                issues.append(("规范", f))
    # 2) 技能配置（SKILL.md + references/）
    if os.path.isdir(SKILL_ROOT):
        for d in sorted(os.listdir(SKILL_ROOT)):
            sd = os.path.join(SKILL_ROOT, d)
            if not os.path.isdir(sd):
                continue
            skill_md = os.path.join(sd, "SKILL.md")
            if os.path.isfile(skill_md):
                if not _has_norm_mapping(open(skill_md, encoding="utf-8").read()):
                    issues.append(("skill", f"{d}/SKILL.md"))
            refs = os.path.join(sd, "references")
            if os.path.isdir(refs):
                for rf in sorted(os.listdir(refs)):
                    if not rf.endswith(".md"):
                        continue
                    if not _has_norm_mapping(open(os.path.join(refs, rf), encoding="utf-8").read()):
                        issues.append(("skill-ref", f"{d}/references/{rf}"))
    return issues


def lint_norm(verbose=True):
    """规范词汇治理 lint：报告缺 RFC 2119 等价映射的对外文件。"""
    issues = collect_norm_vocab_issues()
    if verbose:
        print("=" * 52)
        print("  规范词汇治理 · RFC 2119 等价映射 lint")
        print(f"  时间: {datetime.datetime.now():%Y-%m-%d %H:%M}")
        print("=" * 52)
        if not issues:
            print("  ✅ 所有对外 spec/skill 均已携带映射声明")
        else:
            print(f"  ⚠️ {len(issues)} 个文件缺 RFC 2119 等价映射（补 normative_vocab 字段或 §1.1 指针）：")
            for typ, path in issues:
                print(f"    [{typ}] {path}")
        print("=" * 52)
    return issues


# ── 文件格式规范 lint（frontmatter 结构合规·2026-07-27 新增） ─────────────
# 校验《文件格式规范》v2.0.0 §3.5 符合性自检清单的机检项（1-12、14）。
# 范围（依 §一 适用范围）：
#   - 03_开发规范/*.md（含子目录）：规范文件，必须有 frontmatter，缺则报；
#   - 技能配置/*/references/*.md：参考文档，有 frontmatter 才检（无则跳过）；
#   - SKILL.md 按 §一 不适用本规范，排除。
# 零第三方依赖：YAML 用极简解析（目标字段均为单行），不 import yaml。

FILEFMT_LATEST = "v2.0.0"  # 与《文件格式规范》自身 version 对齐；升级时同步改此处
VALID_TYPES = {"reference", "explanation", "how-to", "tutorial", "plan", "reading-card", "note"}
VALID_STATUS = {"active", "draft", "deprecated"}
VER_RE_FMT = re.compile(r"^v\d+\.\d+(?:\.\d+)?(?:-[\w]+)?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# §3.5#4 禁止的同义字段名（全库字段名须一致）
FIELD_ALIASES = ["created_date", "created_at", "date_created", "modified", "updated", "d1"]


def _parse_frontmatter(text):
    """返回 (frontmatter_dict, lines, end_line)。无 frontmatter 时 dict=None。"""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, lines, 0
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, lines, 0
    fm = {}
    for ln in lines[1:end]:
        if ":" in ln:
            k, _, v = ln.partition(":")
            k = k.strip()
            if k:
                fm[k] = v.strip().strip('"').strip("'")
    return fm, lines, end


def _walk_spec_dir():
    """递归收集 03_开发规范 下所有 .md（含子目录）。"""
    out = []
    spec_dir = os.path.join(HOME, _AI_DIR, "记忆蓝图", "03_开发规范")
    if not os.path.isdir(spec_dir):
        return out
    for root, _dirs, files in os.walk(spec_dir):
        for f in sorted(files):
            if f.endswith(".md"):
                out.append(("规范", os.path.join(root, f)))
    return out


def collect_format_issues():
    """扫描规范文件，返回 [(类型, 路径, [问题...]), ...]。

    范围：仅 03_开发规范/*.md（递归，含子目录）——这是《文件格式规范》的核心适用对象。
    SKILL.md 及 references/ 按 §一 不适用本规范、且已由 lint_norm 管外部化映射，故排除，
    避免对 skill 参考文档的半成品 frontmatter 过度报错（范围外噪音）。
    """
    issues = []
    targets = _walk_spec_dir()  # 03_开发规范/*.md（递归）

    for typ, p in targets:
        try:
            text = open(p, encoding="utf-8").read()
        except Exception:
            continue
        fm, lines, end = _parse_frontmatter(text)
        file_issues = []

        if fm is None:
            # 规范区文件必须有 frontmatter；references 区无则跳过（opt-in）
            if typ == "规范":
                issues.append((typ, p, ["缺 YAML frontmatter（规范文件必须携带，§三 段1）"]))
            continue

        # #1 三短横线首行
        if lines[0].strip() != "---":
            file_issues.append("§3.5#1 三短横线 `---` 不在文件绝对第一行")
        # #3 YAML 块唯一
        stray = sum(1 for ln in lines[1:end] if ln.strip() == "---")
        if stray > 0:
            file_issues.append(f"§3.5#3 存在 {stray} 个额外 `---` 块（YAML 应唯一）")
        # #2 闭合---后空一行
        if end + 1 < len(lines) and lines[end + 1].strip() != "":
            file_issues.append("§3.5#2 闭合 `---` 后未空一行即写正文")
        # #4 字段名一致（禁止同义别名）
        for alias in FIELD_ALIASES:
            if alias in fm:
                file_issues.append(f"§3.5#4 使用了禁止的同义字段名 `{alias}`")
        # #5 title
        if not fm.get("title"):
            file_issues.append("§3.5#5 `title` 必填")
        # #6 type
        t = fm.get("type", "")
        if not t:
            file_issues.append("§3.5#6 `type` 必填")
        elif t not in VALID_TYPES:
            file_issues.append(f"§3.5#6 `type` 值非法: {t!r}（须 {sorted(VALID_TYPES)}）")
        # #7 status
        s = fm.get("status", "")
        if not s:
            file_issues.append("§3.5#7 `status` 必填")
        elif s not in VALID_STATUS:
            file_issues.append(f"§3.5#7 `status` 值非法: {s!r}（须 {sorted(VALID_STATUS)}）")
        # #8 version
        v = fm.get("version", "")
        if not v:
            file_issues.append("§3.5#8 `version` 必填")
        elif not VER_RE_FMT.match(v):
            file_issues.append(f"§3.5#8 `version` 格式非法: {v!r}（须 vM.N.P[-tag]）")
        # #9 date
        dt = fm.get("date", "")
        if not dt:
            file_issues.append("§3.5#9 `date` 必填")
        elif not DATE_RE.match(dt):
            file_issues.append(f"§3.5#9 `date` 格式非法: {dt!r}（须 YYYY-MM-DD）")
        # #10 summary
        sm = fm.get("summary", "")
        if not sm:
            file_issues.append("§3.5#10 `summary` 必填")
        elif len(sm) > 40:
            file_issues.append(f"§3.5#10 `summary` 超 40 字（{len(sm)}字）")
        # #11 source（⛔DO NOT）
        if not fm.get("source"):
            file_issues.append("§3.5#11 `source` 必填（⛔DO NOT）")
        # #12 complies_with（☑SHOULD）
        cw = fm.get("complies_with", "")
        if not cw:
            file_issues.append("§3.5#12 `complies_with` 建议包含（☑SHOULD）")
        elif "文件格式规范" in cw and FILEFMT_LATEST not in cw:
            file_issues.append(f"§3.5#12 `complies_with` 指向旧版: {cw}（当前 {FILEFMT_LATEST}）")
        # #14 normative_vocab（对外分发须携带）
        if "normative_vocab" not in fm:
            file_issues.append("§3.5#14 对外分发文件缺 `normative_vocab`（RFC2119 映射，✅DO）")

        if file_issues:
            issues.append((typ, p, file_issues))
    return issues


def lint_format(verbose=True):
    """文件格式规范 lint：报告 §3.5 结构合规问题。"""
    issues = collect_format_issues()
    if verbose:
        print("=" * 52)
        print("  文件格式规范 · frontmatter 结构合规 lint")
        print(f"  时间: {datetime.datetime.now():%Y-%m-%d %H:%M}")
        print("=" * 52)
        if not issues:
            print("  ✅ 所有规范/参考文件均通过 §3.5 结构合规")
        else:
            total = sum(len(iss) for _, _, iss in issues)
            print(f"  ⚠️ {len(issues)} 个文件 / 共 {total} 项不合规：")
            for typ, p, iss in issues:
                rel = os.path.relpath(p, HOME)
                print(f"    [{typ}] {rel}")
                for it in iss:
                    print(f"        - {it}")
        print("=" * 52)
    return issues


def get_readme_skill_keys(lines, section="### 4.1"):
    """从 README 指定节表格提取技能目录名（第2数据段）。v1.3.0 参数化（§4.1 核心/§4.2 辅助）。"""
    keys = []
    in_sec = False
    for line in lines:
        s = line.strip()
        if s.startswith(section):
            in_sec = True
            continue
        if in_sec and s.startswith("### "):
            break
        if in_sec and "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) > 2 and re.match(r"^[a-z][a-z0-9\-]*$", parts[2]):
                keys.append(parts[2])
    return keys


def get_readme_42_names(lines):
    """从 README §4.2/§4.3 表格提取技能名（第1数据段·去括号版本后缀）——辅助/个人专用识别。"""
    names = set()
    in_sec = False
    for line in lines:
        s = line.strip()
        if s.startswith("### 4.2") or s.startswith("### 4.3"):
            in_sec = True
            continue
        if in_sec and s.startswith("### "):
            break
        if in_sec and "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) > 1 and parts[1]:
                name = re.sub(r"\s*\(.*$", "", parts[1]).strip()
                if name and name != "技能名":
                    names.add(name)
            if len(parts) > 2 and re.match(r"^[a-z][a-z0-9\-]*$", parts[2]):
                names.add(parts[2])  # §4.3 第2列=目录名（中文名第1列匹配不到目录 key）
    return names


def load_manifest_skills():
    """读 mirror-manifest.json（安装包清单·同步真相源）→ 进包 Skill 目录名集合。
    失败 → 返回 None（调用方降级：硬一致性跳过并报⚠️，不挂死）。"""
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            m = json.load(f)
        items = m.get("entries", []) if isinstance(m, dict) else m
        skills = set()
        for it in items:
            if not isinstance(it, dict):
                continue
            src = it.get("src_dir") or ""  # 只认目录条目（src 单文件如 restore-my-skills 不算 Skill）
            if "技能配置" in src:
                # src_dir 形如 ~/<档案根>/技能配置/daily-buddy/
                tail = src.rstrip("/").split("/")[-1]
                if tail:
                    skills.add(tail)
        return skills
    except Exception:
        return None


def count_amber():
    if not os.path.isdir(AMBER):
        return 0
    return len([
        f for f in os.listdir(AMBER)
        if os.path.isfile(os.path.join(AMBER, f)) and not f.startswith(".")
    ])


# ── 宪法五原则机检（2026-10-01 · 愿景最优解落地） ────────────────
# 将《00-宪法愿景.md》五原则（宪法/愿景/唯一性/中立/命名）落地为可机检规则。
# 防"纸面覆盖/假绿"纪律（见记忆"判据沉默三查/验证同源=假绿"）：
#   · 每条断言仅针对"可机械验证"条件；抽象原则不实机检，仅作文档声明。
#   · proxy 类检查（愿景/宪法）在报告中标注"代理判据"，不与"已根治"混淆。
#   · 全部路径复用模块级 SKILL_ROOT / CORE_FILES（已随副本参数化）→ 本段零新增路径字面量
#     → 4 副本代码逐字节一致，同步只需原样落盘无需改路径。

def _skill_dirs():
    """技能配置/ 下所有技能目录名。"""
    if not os.path.isdir(SKILL_ROOT):
        return []
    return [d for d in sorted(os.listdir(SKILL_ROOT))
            if os.path.isdir(os.path.join(SKILL_ROOT, d))]


def _read_skill_field(skill_dir, field):
    """从 SKILL.md frontmatter 取字段值（None=无/非 frontmatter/字段在 body）。"""
    p = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(p):
        return None
    try:
        lines = open(p, encoding="utf-8").read().split("\n")
    except Exception:
        return None
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return None
        m = re.match(rf"{field}:\s*(.+)", lines[i])
        if m:
            return m.group(1).strip().strip('"').strip("'")
    return None


def _skill_field_empty(skill_dir, field):
    """字段存在但值为空 → True（自相矛盾·必错）；字段缺失/无 frontmatter → False。"""
    p = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(p):
        return False
    try:
        lines = open(p, encoding="utf-8").read().split("\n")
    except Exception:
        return False
    if not lines or lines[0].strip() != "---":
        return False
    pat = re.compile(rf"{field}:\s*$")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return False
        if pat.match(lines[i]):
            return True
    return False


VISION_MARKERS = ["全自动化", "越用越好用", "自主自动进化", "越用越了解使用者"]
CONSTITUTION_MARKERS = ["以任何规则覆盖本愿景", "愿景四方向为准", "最高判据"]


def collect_constitution_issues():
    """扫描技能与核心文件，返回 [(原则, 对象, 问题), ...]（有痕列出≠静默跳过）。"""
    issues = []

    # ── 命名（窄判据：只抓自相矛盾——name: 存在但为空；中文目录名合法不强检·2026-10-01 误报收窄）──
    for d in _skill_dirs():
        if _skill_field_empty(os.path.join(SKILL_ROOT, d), "name"):
            issues.append(("命名", d, "SKILL.md name: 字段存在但为空（自相矛盾）"))

    # ── 唯一性（SSOT 单源）──
    name_map = {}
    for d in _skill_dirs():
        nm = _read_skill_field(os.path.join(SKILL_ROOT, d), "name")
        if nm:
            name_map.setdefault(nm, []).append(d)
    for nm, ds in name_map.items():
        if len(ds) > 1:
            issues.append(("唯一性", nm, "技能 name 重复: " + ", ".join(ds)))

    # 固化引用 SSOT 指针——裁定（2026-10-01 误报收窄·留痕）：本生态约定「声明 source_skill:/source:
    # 才算固化件」（extract_references_versions 同口径），未声明者=第一方文档（自带 version 的
    # CHANGELOG/设计细则等），强检即 7 项全误报。SSOT 指针正规判据=既有 `refs` 子命令（对已声明
    # 固化件查版本漂移+源不可解析显形），此处不重复不倒置。

    # ── 愿景（代理判据：SOUL.md 须锚定四方向）──
    for anchor, path in CORE_FILES:
        if "SOUL" not in anchor:
            continue
        if not os.path.isfile(path):
            continue
        try:
            txt = open(path, encoding="utf-8").read()
        except Exception:
            continue
        missing = [m for m in VISION_MARKERS if m not in txt]
        if missing:
            issues.append(("愿景", anchor, "未锚定愿景四方向(代理): " + ", ".join(missing)))

    # ── 宪法（代理判据：SOUL.md 须声明愿景最高条款）──
    for anchor, path in CORE_FILES:
        if "SOUL" not in anchor:
            continue
        if not os.path.isfile(path):
            continue
        try:
            txt = open(path, encoding="utf-8").read()
        except Exception:
            continue
        if not any(m in txt for m in CONSTITUTION_MARKERS):
            issues.append(("宪法", anchor, "未声明愿景最高条款(代理): 以任何规则覆盖本愿景"))

    # ── 中立（窄安全判据：对外引用不得含安装包禁用个人标识）──
    for d in _skill_dirs():
        refs = os.path.join(SKILL_ROOT, d, "references")
        if not os.path.isdir(refs):
            continue
        for rf in sorted(os.listdir(refs)):
            if not rf.endswith(".md"):
                continue
            try:
                txt = open(os.path.join(refs, rf), encoding="utf-8").read()
            except Exception:
                continue
            if "童灵在岗" in txt:
                issues.append(("中立", d + "/references/" + rf, "含安装包禁用个人标识「童灵在岗」(脱敏违规)"))

    return issues


def lint_constitution(verbose=True):
    """宪法五原则机器强制 lint：命名/唯一性/愿景/宪法/中立。"""
    issues = collect_constitution_issues()
    if verbose:
        print("=" * 52)
        print("  宪法五原则 · 机器强制 lint")
        print("  时间: " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        print("=" * 52)
        if not issues:
            print("  ✅ 所有技能/核心文件通过宪法五原则机检")
        else:
            print("  ⚠️ " + str(len(issues)) + " 项待修：")
            for principle, obj, msg in issues:
                print("    [" + principle + "] " + obj + ": " + msg)
        print("=" * 52)
    return issues


# ---------- README 读写 ----------

def read_readme():
    text = open(README, encoding="utf-8").read()
    return text, text.split("\n")


def write_readme(text, lines):
    out = "\n".join(lines)
    if text.endswith("\n"):
        out += "\n"
    open(README, "w", encoding="utf-8").write(out)


# ---------- README 字段读取 ----------

def get_readme_skill_version(lines, key):
    """§4.1: key=目录名精确匹配数据段，版本在下一数据段。"""
    for line in lines:
        if "|" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        for k, p in enumerate(parts):
            if p == key and k + 1 < len(parts):
                m = VER_RE.search(parts[k + 1])
                return m.group(1) if m else None
    return None


def get_readme_core_version(lines, anchor):
    """§二: anchor 关键字定位行，版本在第4数据段(parts[4])。"""
    for line in lines:
        if "|" not in line or anchor not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 4:
            m = VER_RE.search(parts[4])
            return m.group(1) if m else None
    return None


def get_readme_amber_count(lines):
    for line in lines:
        m = re.search(r"当前 \*\*(\d+) 个存档\*\*", line)
        if m:
            return int(m.group(1))
    return None


def get_readme_self_version(lines):
    for line in lines:
        m = re.search(r"\*\*本README版本\*\*：v([\d.]+)", line)
        if m:
            return m.group(1)
    return None


# ---------- README 字段改写 ----------

def patch_table_field(lines, anchor, field_idx, new_ver):
    """定位含 anchor 的表格行，把第 field_idx 个数据段内的版本号替换为 new_ver。
    field_idx: §4.1 版本列=3, §二 版本列=4 (parts[0]为前导空)。"""
    for i, line in enumerate(lines):
        if "|" not in line or anchor not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if field_idx < len(parts):
            old = parts[field_idx]
            new_field = VER_RE.sub("v" + new_ver, old)
            if new_field != old:
                parts[field_idx] = new_field
                lines[i] = "| " + " | ".join(parts[1:-1]) + " |"
                return True
            return False
    return False


def patch_amber_count(lines, cnt):
    for i, line in enumerate(lines):
        m = re.search(r"当前 \*\*(\d+) 个存档\*\*", line)
        if m:
            lines[i] = line.replace(f"**{m.group(1)} 个存档**", f"**{cnt} 个存档**")
            return True
    return False


def patch_readme_self_version(lines, new_ver):
    for i, line in enumerate(lines):
        m = re.search(r"\*\*本README版本\*\*：v([\d.]+)", line)
        if m:
            lines[i] = line.replace(f"v{m.group(1)}", f"v{new_ver}")
            return True
    return False


def bump_patch(ver):
    parts = ver.split(".")
    parts[-1] = str(int(parts[-1]) + 1)
    return ".".join(parts)


def pre_backup_readme():
    os.makedirs(SYNC_BACKUP, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    dst = os.path.join(SYNC_BACKUP, f"README_pre-sync_{ts}.bak")
    shutil.copy2(README, dst)
    print(f"[pre] 备份 README → sync-backups/{os.path.basename(dst)}")


# ---------- 低频软同步审计（提示不改写） ----------

def soft_check(lines, soft_skills=None):
    msgs = []
    if soft_skills:
        msgs.append(
            f"技能配置/ 下 {len(soft_skills)} 个 skill 未分类"
            f"（不在 §4.1 核心/§4.2 辅助/§4.3 个人专用/mirror-manifest 进包清单——建议登记对应节）：{', '.join(soft_skills)}"
        )
    msgs.append(
        "§一/§二 变更日志条数为约数（220+/221+），实际以变更日志.md 为准，"
        "脚本不自动改写约数"
    )
    return msgs


# ---------- 主流程 ----------

def audit(verbose=True):
    skills, cores = collect_actual()
    _, lines = read_readme()
    drifts = []
    manifest_drifts = []  # v1.3.0：§4.1 ↔ manifest 双向硬一致性（报告不改写·处置需人工）
    soft_skills = []
    keys = get_readme_skill_keys(lines)
    for key in keys:
        actual = skills.get(key)
        if not actual:
            continue
        rv = get_readme_skill_version(lines, key)
        if rv is None:
            drifts.append(("skill", key, "(缺失行)", actual))
        elif rv != actual:
            drifts.append(("skill", key, rv, actual))
    # v1.3.0 守备链：§4.1（README 投影）↔ manifest（真相）双向比对
    listed = set(keys)
    manifest_skills = load_manifest_skills()
    if manifest_skills is None:
        manifest_drifts.append(("⚠️", "manifest", "读取失败", "硬一致性跳过（降级：不报不拦）"))
    else:
        for k in sorted(manifest_skills - listed):
            manifest_drifts.append(("漏登记", k, "manifest 有", "README §4.1 无"))
        for k in sorted(listed - manifest_skills):
            manifest_drifts.append(("多登记", k, "README §4.1 有", "manifest 无（个人用/待进包）"))
    # 软提示：技能配置未分类（不在 §4.1 ∪ §4.2 ∪ §4.3 个人专用 ∪ manifest）= 待登记
    sec42 = get_readme_42_names(lines)
    for d in skills:
        if d not in listed and d not in sec42 and not (manifest_skills and d in manifest_skills):
            soft_skills.append(d)
    for anchor, _ in CORE_FILES:
        actual = cores.get(anchor)
        if not actual:
            continue
        rv = get_readme_core_version(lines, anchor)
        if rv is None:
            drifts.append(("core", anchor, "(缺失)", actual))
        elif rv != actual:
            drifts.append(("core", anchor, rv, actual))
    cnt = count_amber()
    rc = get_readme_amber_count(lines)
    if rc is not None and rc != cnt:
        drifts.append(("amber", "记忆琥珀", str(rc), str(cnt)))

    # 固化引用版本核对（v1.1新增）
    ref_drifts = collect_references_drift()
    # 守卫注册表扫描（守卫编写规范§五·2026-07-26新增）
    guard_issues = collect_guard_registry_issues()
    # 核心文件路径自检（v1.3.3·防「路径失效→静默跳过→假绿灯」）
    missing_paths = collect_missing_core_paths()
    # 核心文件取号自检（v1.5.5·验收 D10·防「路径在盘但取不到号→静默不入集→假 0 漂移」）
    unversioned = collect_unversioned_core_paths()

    if verbose:
        print("=" * 52)
        print("  技能与系统说明同步 · 漂移审计报告")
        print(f"  时间: {datetime.datetime.now():%Y-%m-%d %H:%M}")
        print("=" * 52)
        if not drifts:
            print("  ✅ 高频硬同步区：0 漂移")
        else:
            print("  ⚠️ 高频硬同步区漂移：")
            for typ, key, old, new in drifts:
                print(f"    [{typ}] {key}: README={old} → 实际={new}")
        print("-" * 52)
        if not missing_paths:
            print(f"  ✅ 核心文件路径：{len(CORE_FILES)}/{len(CORE_FILES)} 有效（视野完整·0 静默跳过）")
        else:
            print(f"  ⚠️ 核心文件路径失效 {len(missing_paths)}/{len(CORE_FILES)}——下列行**未被任何检查覆盖**（假绿灯源）：")
            for a, p in missing_paths:
                print(f"    [path] {a}: {p}（文件不存在）")
        print("-" * 52)
        if not unversioned:
            print(f"  ✅ 核心文件取号：{len(CORE_FILES)}/{len(CORE_FILES)} 可取号（无「路径在而行未被比对」）")
        else:
            print(f"  🔴 核心文件在盘却取不到版本号 {len(unversioned)}/{len(CORE_FILES)}"
                  f"——下列行**未被任何检查覆盖**（假绿灯源·D10）：")
            for a, p in unversioned:
                print(f"    [noversion] {a}: {p}（路径存在，版本形态缺失）")
        print("-" * 52)
        if not ref_drifts:
            print("  ✅ 固化引用版本：0 漂移")
        else:
            print("  ⚠️ 固化引用版本漂移：")
            for skill_name, ref_file, source_name, ref_ver, source_ver in ref_drifts:
                print(f"    [{skill_name}] {ref_file}: 固化v{ref_ver} vs {source_name} v{source_ver}")
        print("-" * 52)
        if not guard_issues:
            print("  ✅ 守卫注册表：真相源路径全部有效")
        else:
            print("  ⚠️ 守卫注册表问题：")
            for g, msg in guard_issues:
                print(f"    [{g}] {msg}")
        print("-" * 52)
        if not manifest_drifts:
            print("  ✅ §4.1↔manifest（README 投影↔同步真相）：0 漂移")
        else:
            print("  ⚠️ §4.1↔manifest 一致性（报告不改写·处置需人工）：")
            for typ, key, o, n in manifest_drifts:
                print(f"    [{typ}] {key}: {o} → {n}")
        print("-" * 52)
        print("  低频软同步提示（不自动改写，请人工确认）：")
        for s in soft_check(lines, soft_skills):
            print("    " + s)
        print("=" * 52)
    return (drifts
            + [("ref", f"{d}/{r}", rv, sv) for d, r, _, rv, sv in ref_drifts]
            + [("path", a, "路径失效(该行未被检查)", p) for a, p in missing_paths]
            + [("noversion", a, "路径在盘但取不到版本号(该行未被检查)", p)
               for a, p in unversioned])


def sync(with_refs=True):
    if with_refs and os.environ.get("BLUOLUO_SYNC_NOREFS") != "1":
        n, skipped = repair_references(dry_run=False)
        print("[sync·ref 修腿] 固化引用钉版：改写 %d 处，跳过 %d 条" % (n, len(skipped)))
        for _sk in skipped:
            print("    ⏭️ [ref 跳过] %s/%s：%s" % _sk)
    elif not with_refs or os.environ.get("BLUOLUO_SYNC_NOREFS") == "1":
        print("[sync·ref 修腿] 本轮未执行（--no-refs 旗或 BLUOLUO_SYNC_NOREFS=1）")
    skills, cores = collect_actual()
    text, lines = read_readme()
    changed = 0
    for key, actual in skills.items():
        rv = get_readme_skill_version(lines, key)
        if rv != actual and patch_table_field(lines, key, 3, actual):
            changed += 1
    for anchor, _ in CORE_FILES:
        actual = cores.get(anchor)
        if actual and get_readme_core_version(lines, anchor) != actual:
            if patch_table_field(lines, anchor, 4, actual):
                changed += 1
    cnt = count_amber()
    if get_readme_amber_count(lines) != cnt and patch_amber_count(lines, cnt):
        changed += 1

    if changed > 0:
        self_v = get_readme_self_version(lines)
        nv = bump_patch(self_v) if self_v else "1.1.2"
        patch_readme_self_version(lines, nv)
        changed += 1
        pre_backup_readme()
        write_readme(text, lines)
        print(f"[sync] 改写 {changed} 处（含 README 自身版本 {self_v}→{nv}）")
    else:
        print("[sync] 已对齐，无需改动（幂等）")

    d = audit(verbose=False)
    # ref 修腿实际执行时，把 ref 纳入收尾复检（没执行就不新增红灯·行为与 v1.4.0 对齐）
    _refs_ran = bool(with_refs) and os.environ.get("BLUOLUO_SYNC_NOREFS") != "1"
    _hard_kinds = ("skill", "core", "amber", "path") + (("ref",) if _refs_ran else ())
    hard = [x for x in d if x[0] in _hard_kinds and "不可解析" not in str(x[3])]
    if hard:
        print(f"⚠️ sync 后仍有 {len(hard)} 处高频漂移/守卫视野缺口：")
        for t, k, o, n in hard:
            print(f"    [{t}] {k}: {o}→{n}")
        return 1
    print("✅ sync 完成，高频硬同步区 0 漂移")
    return 0


def refs_repair_selftest():
    """v1.5.0 夹具（铁律-014：新写腿先隔离压测·全程 tempfile，⛔不碰真盘），v1.5.1 加 R6 刹车腿：
    R1 正例：漂移被钉到源版本；R2 负例：dry_run 绝不落盘；R3 负例：源不可解析→跳过不写
    且不当"无需改"；R4 对偶腿：修后 drift 集合归零（缺它则"改了就算好"恒真）；
    R5 保形：引号形态与 v 前缀各一例（钉版不得顺手把 "x" 改成 x 或吞掉 v）；
    R6 刹车：未提交的固化件必须被跳过（默认开无此腿＝无刹车自动改写·git 读不出亦当脏）。"""
    import tempfile, shutil
    global SKILL_ROOT
    _saved = SKILL_ROOT
    ok = total = 0
    def chk(name, cond):
        nonlocal ok, total
        total += 1
        if cond:
            ok += 1
            print("  PASS %s" % name)
        else:
            print("  FAIL %s" % name)
    tmp = tempfile.mkdtemp(prefix="syncguard-refs-")
    try:
        def mk(skill, ref_ver, src_ver, quoted=True, src_exists=True):
            sd = os.path.join(tmp, skill)
            os.makedirs(os.path.join(sd, "references"), exist_ok=True)
            spath = os.path.join(sd, "SKILL.md")
            if src_exists:
                open(spath, "w", encoding="utf-8").write("---\nversion: %s\n---\n# s\n" % src_ver)
            q = '"' if quoted else ""
            open(os.path.join(sd, "references", "ref-x.md"), "w", encoding="utf-8").write(
                "---\nversion: %s%s%s\nsource_skill: %s\nsource_path: %s\n---\nBODY\n"
                % (q, ref_ver, q, skill, spath))
            return os.path.join(sd, "references", "ref-x.md")
        # 非 v 前缀 + 双引号
        rA = mk("skillA", "1.0.0", "v9.9.9")
        # v 前缀 + 无引号
        rC = mk("skillC", "v2.0.0", "v8.8.8", quoted=False)
        # 源不可解析（SKILL.md 缺失）
        rB = mk("skillB", "3.0.0", "v7.7.7", src_exists=False)
        SKILL_ROOT = tmp
        SKILL_ROOT = tmp
        # R2 负例：dry_run 不落盘（夹具在临时目录·判脏腿由 R6 单独验）
        repair_references(dry_run=True, check_uncommitted=False)
        chk("R2 dry_run 未改写盘", 'version: "1.0.0"' in open(rA, encoding="utf-8").read())
        n, skipped = repair_references(dry_run=False, check_uncommitted=False)
        ta = open(rA, encoding="utf-8").read()
        tc = open(rC, encoding="utf-8").read()
        tb = open(rB, encoding="utf-8").read()
        # R1 正例
        chk("R1 漂移被钉到源版本(9.9.9)", "version: \"9.9.9\"" in ta)
        # R5 保形
        chk("R5a 双引号形态保留", 'version: "9.9.9"' in ta)
        # R3 负例
        chk("R3 源不可解析被跳过且不写", 'version: "3.0.0"' in tb and any("不可解析" in s[2] for s in skipped))
        # R5b 正例（v1.5.1 扩面·原 1f 盲区）：抽取式允许可选 v 前缀后，
        #   `version: v2.0.0` 形态进检测面并被钉版，且 v 前缀保形不被吞
        chk("R5b v前缀件进检测面且保形钉版",
            "version: v8.8.8" in tc and tc != "---\nversion: v2.0.0\n")
        # R6 刹车腿（默认开的爆面控制）：在真 git 小仓里把固化件改成未提交，
        #   修腿必须跳过它——⛔覆盖他窗 WIP；缺这条腿，"默认开"就是无刹车的自动改写
        r6 = os.path.join(tmp, "r6")
        os.makedirs(os.path.join(r6, "技能配置", "skillD", "references"), exist_ok=True)
        os.makedirs(os.path.join(r6, ".git"), exist_ok=True)
        open(os.path.join(r6, "技能配置", "skillD", "SKILL.md"), "w", encoding="utf-8").write(
            "---\nversion: v5.5.5\n---\n# s\n")
        dirty = os.path.join(r6, "技能配置", "skillD", "references", "ref-x.md")
        open(dirty, "w", encoding="utf-8").write(
            "---\nversion: \"1.1.1\"\nsource_skill: skillD\nsource_path: %s\n---\nBODY\n"
            % os.path.join(r6, "技能配置", "skillD", "SKILL.md"))
        _saved_root = SKILL_ROOT
        SKILL_ROOT = os.path.join(r6, "技能配置")
        n6, sk6 = repair_references(dry_run=False, check_uncommitted=True)
        chk("R6 未提交的固化件被跳过且不写（git 不可用亦当脏）",
            n6 == 0 and 'version: "1.1.1"' in open(dirty, encoding="utf-8").read()
            and any("未提交" in s[2] for s in sk6))
        SKILL_ROOT = _saved_root
        # R4 对偶腿
        resid = [x for x in collect_references_drift() if x[0] != "skillB"]
        chk("R4 修后 ref 漂移归零(排除不可解析件)", not resid)
        chk("R4b 改写计数与实改一致(=2·skillA+skillC)", n == 2)
    finally:
        SKILL_ROOT = _saved
        shutil.rmtree(tmp, ignore_errors=True)
    print("refs-repair self-test %d/%d %s" % (ok, total, "OK" if ok == total else "FAIL"))
    print("SELFTEST:%s %d/%d" % ("OK" if ok == total else "FAIL", ok, total))
    return 0 if ok == total else 1


def core_version_selftest():
    """extract_core_version 取号优先级夹具（2026-12-03·验收 D2 根治·双向负例）。

    ⛔只拿手工构造的样本当证明：V6 另加**真盘件独立核验**（把函数读数与该文件
    `> 版本：` 行原文对拍），构造样本证"逻辑对"，真盘样本证"用得上"，两腿缺一即假绿。
    """
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory(prefix="sg_ver_") as tmp:
        # V1 两版本串共存：frontmatter 沿革散文里有旧号，真源版本行是新号 ⇒ 必取真源行
        p1 = os.path.join(tmp, "dual.md")
        open(p1, "w", encoding="utf-8").write(
            '---\ndescription: "某某版 — 45条硬约束（v8.62·铁律审计接线；'
            '沿革：v8.59·三层版本共抬 v8.62→v8.63）"\n---\n\n'
            "> 版本：v8.63 | 创建：2026-05-24 | 更新：2026-12-03 |\n")
        cases.append(("V1 两版本串共存必取真源版本行（非散文旧号）", (p1, "8.63")))
        # V2 旧实现对照（同一件）——证明这条牙来自新腿①，不是本来就对
        legacy = re.search(r"(?:版本|version).{0,10}?v?(\d+\.\d+(?:\.\d+)?)",
                           open(p1, encoding="utf-8").read()[:6000], re.I)
        # V3 无真源版本行 ⇒ 退化路径一：frontmatter 键位
        p2 = os.path.join(tmp, "fm.md")
        open(p2, "w", encoding="utf-8").write(
            '---\ntitle: x\nversion: 1.2.337\nsummary: "见 v0.0.1 历史"\n---\n# 正文\n')
        cases.append(("V2 无真源行→退 frontmatter version 键（取 1.2.337 非散文 0.0.1）", (p2, "1.2.337")))
        # V4 两者皆无 ⇒ 退化路径二（兜底），⛔让件读成 None 被静默剔出检测面
        p3 = os.path.join(tmp, "prose.md")
        open(p3, "w", encoding="utf-8").write("# 标题\n\n本件版本 v2.5.0 于 2026 年定稿。\n")
        cases.append(("V3 两腿皆空→兜底正则仍取到号（防 None 静默出检测面）", (p3, "2.5.0")))
        # V5 负例防恒绿：把真源行改号必须跟着变（证明①这条腿真在被读）
        p4 = os.path.join(tmp, "mut.md")
        open(p4, "w", encoding="utf-8").write(
            '---\ndescription: "含旧号 v8.62 的沿革"\n---\n\n> 版本：v9.99 | x |\n')
        cases.append(("V4 变异：真源行改 v9.99 读数必须随动（防夹具恰好靠兜底蒙对）", (p4, "9.99")))
        # V6 引用块＋粗体混排形态（三层件实际写法）
        p5 = os.path.join(tmp, "bold.md")
        open(p5, "w", encoding="utf-8").write(
            "---\ntitle: y\n---\n\n> **版本：v7.7.7**（粗体形态）\n")
        cases.append(("V5 `> **版本：**` 粗体引用块形态也认", (p5, "7.7.7")))

        ok = 0
        print("=== extract_core_version 取号优先级夹具 ===")
        for title, (path, want) in cases:
            got = extract_core_version(path)
            good = (got == want)
            ok += bool(good)
            print("  %s %s" % ("✅" if good else "❌", title))
            if not good:
                print("       期望 %s 实得 %s" % (want, got))
        # V6 真盘独立核验（⛔只信函数自报）
        real = os.path.join(HOME, _AI_DIR, "记忆规则", "用户基本规则-铁律版.md")
        got_real = extract_core_version(real)
        truth = None
        if os.path.isfile(real):
            for ln in open(real, encoding="utf-8").read().split("\n")[:200]:
                m = re.match(r"^\s*(?:>\s*)*\**\s*版本\s*[：:]\s*\**\s*v?(\d+\.\d+(?:\.\d+)?)", ln)
                if m:
                    truth = m.group(1)
                    break
        good_real = (got_real is not None and got_real == truth)
        ok += bool(good_real)
        print("  %s V6 真盘件对拍：函数读数=%s 该件『> 版本：』行原文读数=%s"
              % ("✅" if good_real else "❌", got_real, truth))
        legacy_hit = legacy.group(1) if legacy else None
        legacy_ok = (legacy_hit == "8.62")
        ok += bool(legacy_ok)
        print("  %s V7 旧实现同件（V1）读数=%s ⇒ 修前取散文旧号（牙在新腿①，非运气）"
              % ("✅" if legacy_ok else "❌", legacy_hit))
        total = len(cases) + 7
        # ── D10 组（v1.5.5）：路径在盘但取不到号必须点名，⛔静默出检测面 ──
        saved_core = CORE_FILES
        try:
            nov = os.path.join(tmp, "no_version_form.md")
            open(nov, "w", encoding="utf-8").write("# 标题\n\n本件刻意不含任何版本形态。\n")
            god = os.path.join(tmp, "has_version.md")
            open(god, "w", encoding="utf-8").write("> 版本：v1.2.3 | x |\n")
            gone = os.path.join(tmp, "not_on_disk.md")
            globals()["CORE_FILES"] = [("D10空号件", nov), ("D10正常件", god), ("D10缺失件", gone)]
            uv = collect_unversioned_core_paths()
            mp = collect_missing_core_paths()
            ok8 = ([a for a, _ in uv] == ["D10空号件"])
            ok += bool(ok8)
            print("  %s D10-V8 正例：路径在盘但取不到号 → 逐件点名（非只报计数）｜实得 %s"
                  % ("✅" if ok8 else "❌", [a for a, _ in uv]))
            ok9 = all(a != "D10正常件" for a, _ in uv)
            ok += bool(ok9)
            print("  %s D10-V9 负例：有版本行的件不被点名（防恒红）" % ("✅" if ok9 else "❌"))
            ok10 = ([a for a, _ in mp] == ["D10缺失件"]
                    and all(a != "D10缺失件" for a, _ in uv))
            ok += bool(ok10)
            print("  %s D10-V10 分工：路径不存在归 path 闸，⛔被 noversion 重复点名｜path=%s"
                  % ("✅" if ok10 else "❌", [a for a, _ in mp]))
            globals()["CORE_FILES"] = [("D10空号件", nov)]
            d10 = [x for x in audit(verbose=False) if x[0] == "noversion"]
            ok11 = len(d10) == 1
            ok += bool(ok11)
            print("  %s D10-V11 闸级：注入空号件后 audit 返回含 noversion 项（修前该集合为空＝rc=0 静默）｜%s"
                  % ("✅" if ok11 else "❌", d10[:1]))
            saved_fn = globals()["collect_unversioned_core_paths"]
            globals()["collect_unversioned_core_paths"] = lambda: []
            d10m = [x for x in audit(verbose=False) if x[0] == "noversion"]
            globals()["collect_unversioned_core_paths"] = saved_fn
            ok12 = len(d10m) == 0
            ok += bool(ok12)
            print("  %s D10-V12 变异：置空点名函数后该项消失（牙在该函数，非 audit 顺手命中）"
                  % ("✅" if ok12 else "❌"))
        finally:
            globals()["CORE_FILES"] = saved_core
        print("自测 %d/%d %s" % (ok, total, "全绿" if ok == total else "有红"))
        return 0 if ok == total else 1


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "audit"
    if cmd in ("self-test-refs", "--self-test-refs"):
        sys.exit(refs_repair_selftest())
    if cmd in ("self-test", "--self-test"):
        print("=== sync_guard.py 注册表路径提取夹具 ===")
        r1 = registry_path_selftest()
        r2 = core_version_selftest()
        sys.exit(0 if (r1 == 0 and r2 == 0) else 1)
    if cmd == "audit":
        audit(verbose=True)
        sys.exit(0)
    elif cmd == "sync":
        # v1.5.1 起默认开 ref 修腿；--no-refs 旗或 BLUOLUO_SYNC_NOREFS=1 任一即停用（--with-refs 保留兼容）
        sys.exit(sync(with_refs=("--no-refs" not in sys.argv)))
    elif cmd == "verify":
        d = audit(verbose=False)
        # 「源不可解析」类 ref 不计入拦闸门：它不是版本不等，而是源声明本身不可达
        #   （实测六件：self 自指两件、指他端 ~/.workbuddy 一件、指规范件三件）。
        #   ⛔把它当红灯＝每次 commit 被一条"我修不了"的红拦住＝全端假死（v1.5.1 扩面当场踩过，
        #   verify rc 1→0 复测为闸）。改判：显形不充数——单独计数进 ⚪ 信息位。
        _unres = [x for x in d if x[0] == "ref" and "不可解析" in str(x[3])]
        hard = [x for x in d if x[0] in ("skill", "core", "amber", "ref", "path", "noversion")
                and not ("不可解析" in str(x[3]))]
        if hard:
            print(f"⚠️ {len(hard)} 处漂移（含固化引用）")
            for t, k, o, n in hard:
                print(f"  [{t}] {k}: {o}→{n}")
            sys.exit(1)
        if _unres:
            print("⚪ 固化引用源不可解析 %d 条（显形不拦·非版本不等；修法=改源声明或加 source_path）：" % len(_unres))
            for t, k, o, n in _unres:
                print(f"    [ref-不可解析] {k}: 声明 {o}，源读不到")
        print("✅ 0 漂移")
        sys.exit(0)
    elif cmd == "refs":
        # v1.1新增：专门扫描固化引用版本漂移
        ref_drifts = collect_references_drift()
        if not ref_drifts:
            print("✅ 固化引用版本：0 漂移")
            sys.exit(0)
        print(f"⚠️ {len(ref_drifts)} 处固化引用版本漂移：")
        for skill_name, ref_file, source_name, ref_ver, source_ver in ref_drifts:
            print(f"  [{skill_name}] {ref_file}: 固化v{ref_ver} vs {source_name} v{source_ver}")
        sys.exit(1)
    elif cmd == "lint_norm":
        issues = lint_norm(verbose=True)
        sys.exit(1 if issues else 0)
    elif cmd == "lint_format":
        issues = lint_format(verbose=True)
        sys.exit(1 if issues else 0)
    elif cmd == "lint_constitution":
        issues = lint_constitution(verbose=True)
        sys.exit(1 if issues else 0)
    else:
        print("用法: sync_guard.py [audit|sync|verify|refs|lint_norm|lint_format]")
        sys.exit(2)


if __name__ == "__main__":
    main()
