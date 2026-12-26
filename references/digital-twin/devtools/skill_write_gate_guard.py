#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
# version: v0.18（2026-12-26·ZCode·只读命令误拦根治＋核心域前置流程点名）
#   ① 判读写按命令语义不按字面：主命令是只读命令（grep/rg/ls/find…）时，-i 按忽略大小写/inode 号处理、
#      find 的 -exec/-execdir 后接只读命令时不当写动作；不是只读命令的一律照旧（sed -i、find -exec rm、sh -c 仍拦）。
#      病历：2026-12-26 ZCode 端一轮连拦三次只读命令（grep -i ×2、find -exec cat）。自测加 P10–P13、N16–N21。
#   ② 核心域（脚本中心/记忆蓝图/记忆规则）拦截语点名『核心脚本变更前置流程』四步——该域没有专属 Skill，
#      原提示的留痕条件无法满足（2026-12-26 实证：问你无答、本轮核心目录零写入）。自测加 H1。
#   前值 v0.17（机器记忆新增文本校验，豁免与留痕不绕过数据层检查）
# skill_write_gate_guard.py — Skill管辖目录写入门卫（铁律-017物理拦截层）
# Disease: PAT-014家族新实例（2026-09-20实证）——AI知道要记成长箱，却直接Bash手写
#   成长箱/drafts/（绕过growth-box Skill）——"用绕过手段记录绕过错误"套娃。
# Verdict (mechanical): PreToolUse拦截——写Skill管辖目录时，检查启动标记文件
#   （~/.cache/skill_gate/{domain}.active·mtime<4h）。无标记→exit 2物理阻断+引导语；
#   有标记→exit 0放行。标记由Skill启动时touch（或AI按阻断引导显式touch=留痕动作）。
# Usage:
#   hook mode (stdin JSON, PreToolUse):
#     ZCode shape:  {"toolName":"Write","input":{"file_path":..}}
#     Bash shape:   {"toolName":"Bash","input":{"command":..}}  (命令串含管辖路径也拦)
#     WB shape:     {"toolName":"Write","tool_input":{...}}   (extract归一兼容)
#     -> block exit 2 (physical), ok exit 0
# Scope: 成长箱/ 技能配置/ 数字分身/ 发布库/ ~/.workbuddy/ （个人AI档案下前四者）
#        + core域（2026-12-12 A2·WB端反馈#11补）：脚本中心/ 记忆蓝图/ 记忆规则/
# Exempt: guard自身 / append_log_entry.py / growth-box scripts/（Skill自有引擎）
#         + EXEMPT_PATHS（2026-12-12 A2·路径级合法自动写豁免·每条带写入方证据，见证据文件）
# version: v0.16（2026-12-17 真机 Windows 二次红根治·2.2.39 Loop K1·CI run 50046373064）：
#   ①Win模拟组留痕根出沙盒根治：本组曾设 MARKER_DIR="C:\\Users\\u\\.cache\\skill_gate\\"，
#     POSIX 下它是 cwd 相对字面名（困在 tmp 里），真机 Windows 下它是真实盘路径——夹具种的
#     core.active 因此跨副本存活：第一份副本 rc=0，第二份副本 W3（core 域）读到留痕即放行
#     → 41/42 唯一红（三份随包实体 sha256 全等 68930d3f057cd412…，排除副本漂移与判据差异）。
#     修：留痕根改宿主无关形状（".cache\\skill_gate\\" + cwd=tmp），种与读同侧，⛔不写宿主绝对路径。
#   ②补外溢闸 W10/MUT3：W10 断言夹具生效中的留痕根 realpath 后仍在本轮 tmp 沙盒内
#     （真机侧旧形状必红·Mac 侧恒绿，边界如实声明）；MUT3 把留痕根指到沙盒外证明该闸
#     有分辨力（防 W10 沦为恒真腿）。守卫运行态判据零改动——本轮红是仪器沙盒，不是拦截面。
# version: v0.15（2026-12-17 真机 Windows 自测红根治·2.2.39 Loop K1）：
#   ①P7c 跨端口径修正：原判据 `LOGS/… → 必拦` 把 POSIX 大小写敏感写成通用期望，真机
#     Windows（normcase 折叠）同形状落进豁免子树返回放行 → 39/40 唯一红。折叠平台上二者是
#     同一物理目录，放才是正确语义，原判据等于验收"误拦"。改为按 normcase 语义分支断言。
#   ②补折叠语义负例 W9/P7d：W9（ntpath 模拟·拉丁管辖根 .WORKBUDDY\hooks\ → 拦）经牙齿探针实测
#     ——把 _is_within 的 normcase 摘掉即失去归属（None→放行形），证明该钉有分辨力、非恒真；
#     P7d（真实夹具 WORKBUDDY↔workbuddy）按折叠与否分支，把"折叠平台必拦/敏感平台必放"钉成
#     两侧各唯一的期望。首版候选「脚本中心/SEARCH_KB.PY 恒拦」探针证伪（中文目录名摘掉 normcase
#     照样绿＝构造性绿·A1 同款病）→ 撤销不占验收位。折叠分支的真机验收落在 Win CI 腿（Mac 侧不可达）。
# version: v0.13（2026-12-12 WB端2.2.36反馈#11/#12根治·guards阶段）：
#   ①跨端前缀判据根治：hit_scope 原判据 `ap.startswith(pre + "/")` 在 Windows 恒假
#     （os.path.realpath 出反斜杠 vs 硬拼正斜杠）⇒ 写入门卫对管辖目录内写入自装机起
#     从未命中（端侧实证：写 .workbuddy\hooks\ rc0）。修：抽出 _is_within(path, root)——
#     双侧 normcase+normpath 归一后判相等或 root+os.path.sep 前缀；不同盘符/空路径明确 False；
#     POSIX 行为不变（realpath 产物本已 normpath，normcase 在 POSIX 恒等）。
#   ②pkg_hit 同判据收口：原 `realpath(p).startswith(realpath(PKG_ROOT))` 无分隔符校验，
#     兄弟目录（…安装包-备份/…）会误命中；改走 _is_within。
#   ③Bash 路径抽取 Windows 盲区补：原引号内/裸 token 只认 `~` 或 `/` 开头 ⇒ `C:\…`/`C:/…`
#     盘符路径抽不到 ⇒ Bash cp 写 .workbuddy\hooks\ 漏拦。补盘符绝对路径识别（引号内+裸 token）。
#     已知诚实边界（不扩大）：未加引号且含空格的 Windows 路径仍靠碎片重组（POSIX 向·fail-safe）。
#   ④A2 core 域纳入管辖：脚本中心/ 记忆蓝图/ 记忆规则/ → domain=core，留痕标记 core.active。
#     <MC> 解析链 _mc_root()：env BULUOTUO_PATH_ARCHIVE_ROOT → runtime_paths.json 声明
#     （BULUOTUO_RUNTIME_PATHS→DOENGLINGZ_CONFIG_DIR→本件邻位）→ 装机填充值 MC_BAKED（isdir 才采）
#     → ~/个人AI档案（作者默认·isdir）→ ~/记忆库（若存在）→ ~/个人AI档案（终判·保持既有行为）。
#     装机填充档插在声明后：声明缺失时端机仍拿安装器填的真实根（⛔不靠猜）。
#   ⑤自测扩容：A2 四管辖域负例+留痕正例+豁免正例+兄弟路径负例；Windows 模拟组
#     （os.path→ntpath 纯字符串语义模拟·stdin JSON 走真实 main()）；MUT2 把 hit_scope
#     退回旧 `startswith(pre+"/")` 判据必须翻绿（证明拦截来自新判据非恒真）。
# version: v0.12（2026-11-10 WB 端·soft 通道 WB 兼容根治）：软提示原 stderr+exit0，但 WB 平台把
#   PreToolUse 任何 stderr 渲染为工具错误并阻断（2026-11-10 两起纯读命令实锤：tail|python3 -c 纯读、
#   shasum/ls/find 纯读均被硬拦文案拦下）⇒ 软提示在 WB 实际=硬拦且守卫无感知。修：主 soft 与包面
#   soft 两通道改 stdout；自测加 S1（unknown 命中管辖=exit0 且 stderr 必空=WB 兼容判据）。硬拦
#   通道（stderr+exit2）不变——真写无标记仍物理拦。
# version: v0.11（2026-10-27 GitHub issue#7 外部反馈根治·tiger5325·2026-10-26 报）：--selftest 空桩假绿根治——
#   注释宣称「负例夹具 8/8」而 __main__ 的 --selftest 分支体是 pass（跑它恒 exit0 恒「通过」零断言·三副本同病）。
#   补真实自测：负例 8（Write/cp/rm/软链/重定向 直写四管辖域 + 包面 FREE/持锁未认领 两态·各应 exit2）
#   + 正例 5（只读放行/标记有效放行/锁操作恒放行/豁免件放行/非管辖放行）
#   + 变异自证（marker_fresh 整路置真 → N1 同形状必须翻绿=绿来自判据非恒真·§3.9）。
#   夹具全临时目录隔离（SCOPES/MARKER_DIR/PKG_* 重指·finally 还原），⛔不碰真管辖目录；
#   入口接 --selftest（探针词保持无连字形）与 --self-test 双拼写。
# version: v0.10（2026-10-17 Qoder CN端·包面写门禁：写 布洛陀-多平台安装包/ 需锁周期认领·FREE硬拦引导acquire·release目睹清账·--claim-package-lock·负例夹具8/8·LRN-20261017-01机制化）
#   ⚠️ 上行「负例夹具 8/8」宣称与实态不符（2026-10-26 tiger5325 issue#7 实证=pass 空桩）——
#   v0.11 已补真实夹具，宣称面与代码一致；历史行保留作教训锚（注释宣称的覆盖面必须与代码一致）。
#   原 v0.9.1（2026-10-10 Qoder CN端·heredoc 假红根治：WRITE_FEATURES 剔 `<<`——
#   `<<` 喂 stdin 不落盘，误列硬拦形⇒只读分析被 exit2；间接写归 unknown 只提示（v0.4 分级同界·不扩大）。
#   原 v0.9（2026-10-05 Qoder CN端·软链根治+hint花括号修+v0.8回归合并收口；v0.2判据绝对前缀/v0.3畸形放行/v0.4动作分级/v0.4.1剔无害重定向/v0.5剥双引号/v0.6评估通道，沿革见下）：
#   v0.2 判据 子串→绝对路径前缀 ｜ v0.3 畸形输入失败放行
#   v0.4 Bash 动作分级：read→放行 ／ write(明确写)→硬拦exit2 ／ unknown→仅提示不打断
#   v0.4.1 剔无害重定向（2>/dev/null、2>&1）再判动作——防只读命令被 `>` 误判为写（WB端实测自锁）
#   v0.5 剥双引号字面量再判 WRITE_FEATURES（2026-09-23 童灵根治：python -c 内比较符/箭头文案误拦）
#   version行 v0.4→v0.5 补记 2026-10-03（E6声明滞后自纠）
#   v0.6 EVAL_CHANNELS 评估修复通道（skillforge←clockloop.active·2026-10-03 三链事故后续接线）
#   v0.7 软链绕过根治（2026-10-05 Qoder CN 实证：Write/cp 经 ~/.qoder-cn/skills 软链写技能配置 exit0 放行）：
#     ① _resolve 与 SCOPES 前缀 normpath→realpath；② hint 花括号 bug 修（引导留痕命令产出真文件名）。
#     与条文45同源病根的读取侧另一面；已知诚实边界不变：python -c 间接写仍 soft 提示（v0.4 力度分级设计）。
#   v0.8（2026-10-05 LobsterAI 端·同文件并发补丁·版本行未抬）：加引号内空格路径切分+相邻重组，修向成立。
#   v0.9（2026-10-05 Qoder CN 端·合并收口）：paths.extend(toks) 修 v0.8 丢裸 token 回归；
#     五组对照复验（真实路径拦/软链Write拦/软链cp拦/只读放行/非管辖放行）全绿为准出。
#   ⚠️ 2026-10-03 三链事故实录：本文件升 v0.4.1/v0.5 后，包内副本与 ~/.qoder-cn/hooks 部署件
#     长期未随源更新（部署件停 v0.4.0 缺两补丁）→ Qoder CN 会话纯读命令被硬拦 exit2。
#     根治=源→包(sync_script_center --only)→hooks(cp)三链重部署+运行态复验；
#     残余风险=已交付件内容哈希无常态对账器（登记待建·见本会话交付报告）
__version__ = "v0.18"  # 机器可读版本位（2026-12-26·ZCode·只读命令误拦根治·核心域前置流程点名）·与头注 version 同源
import sys, json, os, re, time

GUARD_NAME = "skill_write_gate_guard.py"
HOME = os.path.expanduser("~")
# 管辖目录判据 = 【绝对路径前缀】（2026-09-19 WB端修正·第一性原理）：
# 原用「子串包含」(`prefix in p`) → 任何含 `.workbuddy/` 的路径都命中，
# 把项目级 `WorkBuddy/开发/.workbuddy/` 误伤（WB 端实测：记忆写入被拦）。
# 判据目标 = 「路径**归属**」非「子串**出现**」→ 改绝对路径前缀匹配（v0.13 起经 _is_within 跨端归一）。
# ── <MC> 官方运行时解析链（v0.13·A2·WB端反馈#11补）──
# 优先级：env(BULUOTUO_PATH_ARCHIVE_ROOT) → runtime_paths.json 声明(archive_root)
#        → 装机填充值 MC_BAKED（isdir 才采·安装器 _fill 把 [记忆共享中心] 填成真实根）
#        → ~/个人AI档案（作者默认·isdir 才采）→ ~/记忆库（若存在）→ ~/个人AI档案（终判）
# ⛔失败不抛（守卫契约：PreToolUse 热路径上声明缺失不得阻断所有写入——
#   与 runtime_paths.rp 的抛错契约刻意不同，差异理由=本件是物理拦截层·fail-open 语义）。
MC_BAKED = os.path.join(os.path.expanduser("~"), "[记忆共享中心]")  # 装机期被 _fill 替换为真实 MC 根


def _mc_root():
    v = os.environ.get("BULUOTUO_PATH_ARCHIVE_ROOT")
    if v:
        return os.path.expanduser(v)
    _decl_cands = []
    _envp = os.environ.get("BULUOTUO_RUNTIME_PATHS")
    if _envp:
        _decl_cands.append(os.path.expanduser(_envp))
    _cfg = os.environ.get("DOENGLINGZ_CONFIG_DIR")
    if _cfg:
        _base = os.path.expanduser(_cfg)
        _decl_cands.append(os.path.join(_base, "doenglingz", "runtime_paths.json"))
        _decl_cands.append(os.path.join(_base, "runtime_paths.json"))
    _decl_cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime_paths.json"))
    for _c in _decl_cands:
        try:
            _k = json.load(open(_c, encoding="utf-8")).get("archive_root")
            if _k:
                return os.path.expanduser(_k)
        except Exception:
            pass
    if os.path.isdir(MC_BAKED):
        return MC_BAKED
    for _d in (os.path.expanduser("[记忆共享中心]"), os.path.join(HOME, "记忆库")):
        if os.path.isdir(_d):
            return _d
    return os.path.expanduser("[记忆共享中心]")


_MC = _mc_root()
SCOPES = [
    (os.path.join(_MC, "成长箱"),  "growthbox"),
    (os.path.join(_MC, "技能配置"), "skillforge"),
    (os.path.join(_MC, "数字分身"), "digitaltwin"),
    (os.path.join(_MC, "发布库"),  "release"),
    (os.path.join(HOME, ".workbuddy"),          "workbuddy"),
    # A2 新增 core 域（2026-12-12·WB端反馈#11补·领导裁定）：三个高危目录纳入管辖
    (os.path.join(_MC, "脚本中心"), "core"),
    (os.path.join(_MC, "记忆蓝图"), "core"),
    (os.path.join(_MC, "记忆规则"), "core"),
]
MARKER_DIR = os.path.expanduser("~/.cache/skill_gate/")
MARKER_TTL = 4 * 3600  # 4h
EXEMPT = ("skill_write_gate_guard.py", "append_log_entry.py",
          "/growth-box/scripts/", "/数字分身/scripts/")


def _fx(*parts):
    """构造豁免判据路径（统一 POSIX 斜杠形·匹配前 full_text 已归一反斜杠）。"""
    return "/".join((_MC.replace("\\", "/"),) + parts)


# ── A2 路径级豁免（2026-12-12）：合法自动写落点——只放行下列具体子路径，⛔不开整个域。
# 每条带写入方证据（写入方文件/行号·guards阶段证据文件 01_守卫与路径.md §豁免依据）：
#  · <MC>/脚本中心/logs/           ← 运行产物目录（路由/route_adoption_draft.py:27-29、
#     hook_protocol.py:105、内容创作/traecn_pretool_guard.py:26、守卫/path_landing_truth_guard.py:77+617、
#     守卫/guard_selftest_check.py:706-707 等·memory_pointer 排除表同口径「runtime 运行产物新位」）
#  · <MC>/脚本中心/知识联邦引擎/log.md        ← 概念管道单一日志（scripts/extract_concepts.py:24,61）
#  · <MC>/脚本中心/知识联邦引擎/.batch_state.json ← 批次状态（scripts/extract_concepts.py:26）
#  · <MC>/脚本中心/知识联邦引擎/collision_candidates.json ← 碰撞队列（scripts/collision_scan.py:27、
#     scripts/sync_collision_queue.py:34）
#  · <MC>/脚本中心/知识联邦引擎/calibration.json   ← 碰撞校准（scripts/collision_scan.py:28）
#  · <MC>/脚本中心/知识联邦引擎/rejected_pending.json ← 拒收队列（scripts/extract_concepts.py:416、
#     scripts/kb_concept_lint.py:20）
#  · <MC>/脚本中心/知识联邦引擎/restill_pending.json  ← 待重蒸队列（scripts/kb_concept_lint.py:23）
#  · <MC>/记忆蓝图/…/03-体检记录/件端覆盖矩阵.md    ← 守卫再生产物（守卫/coverage_audit_matrix_gen.py:299-300）
# 记忆规则/：全库扫描无合法自动写（仅自测夹具字符串）→ 无需豁免（⛔不凭空开洞）。
EXEMPT_PATHS = (
    _fx("脚本中心", "logs") + "/",
    _fx("脚本中心", "知识联邦引擎", "log.md"),
    _fx("脚本中心", "知识联邦引擎", ".batch_state.json"),
    _fx("脚本中心", "知识联邦引擎", "collision_candidates.json"),
    _fx("脚本中心", "知识联邦引擎", "calibration.json"),
    _fx("脚本中心", "知识联邦引擎", "rejected_pending.json"),
    _fx("脚本中心", "知识联邦引擎", "restill_pending.json"),
    _fx("记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学", "03-体检记录", "件端覆盖矩阵.md"),
)

def _exempt_subtrees():
    """豁免子树清单（v0.14 remediation P2-1/P1-2）：返回绝对路径前缀列表，
    供 main() 对每个 target 做 _is_within（normcase 精确·非子串）判定。
    构成：
      A. EXEMPT_PATHS（A2 合法自动写落点·八条）；
      B. 用户 overlay 补丁位（P1-2 领导裁定路径级豁免）：
         <配置根>/doenglingz/overlay/ —— WB=~/.workbuddy/…；DOENGLINGZ_CONFIG_DIR env 形态也认。
         用户/AI 合法放入补丁；其余 .workbuddy 管辖不变（兄弟路径仍拦·自测 W7/W8）。"""
    subs = [os.path.realpath(os.path.abspath(_p)) for _p in EXEMPT_PATHS]
    _bases = [os.path.join(HOME, ".workbuddy")]
    _envcfg = os.environ.get("DOENGLINGZ_CONFIG_DIR")
    if _envcfg:
        _bases.append(os.path.expanduser(_envcfg))
    for _b in _bases:
        subs.append(os.path.realpath(os.path.abspath(os.path.join(_b, "doenglingz", "overlay"))))
    return subs


# ── v0.10 包面写门禁（2026-10-17·LRN-20261017-01 机制化·小卡=待完成工作/包面写门禁-session认领机制）──
# 病根：release marker 全局共享（touch 一次 4h 内任何同端窗可写包）——10:44 撞锁案的机制面缺口。
# 判据：写 布洛陀-多平台安装包/ 必须「锁周期认领」——当前 holder ts ∈ claimed 账本。
# 认领=python3 <本件> --claim-package-lock（FREE 拒绝并转述 acquire 引导；同端二次 acquire=REFUSED→闯入窗物理劝退·排队）。
# release 被目睹→清账（锁周期闭合下轮重认领）。acquire/release 命令本身恒放行（⛔不拦锁操作防自锁）。
PKG_ROOT = os.path.join(_MC, "发布库", "五层记忆系统", "布洛陀-多平台安装包")
PKG_HOLDER = os.path.join(PKG_ROOT, ".package-lock", "holder")
PKG_CLAIMED = os.path.join(MARKER_DIR, "pkg_lock_claimed.json")

def _pkg_holder():
    try:
        parts = open(PKG_HOLDER, encoding="utf-8").read().strip().split("\t")
        if len(parts) >= 3 and parts[2].strip().isdigit():
            return parts[0], parts[2].strip()
    except OSError:
        pass
    return None

def _pkg_claimed():
    try:
        v = json.load(open(PKG_CLAIMED, encoding="utf-8"))
        return set(v) if isinstance(v, list) else set()
    except Exception:
        return set()

def _pkg_claim():
    h = _pkg_holder()
    if not h:
        print("FREE（当前无持锁）：先 `bash \"%s/package_lock.sh\" acquire <端名>` 获取锁再认领；"
              "若 REFUSED=他窗持锁（含同端另一窗）——写入需排队，⛔绕行硬写" % PKG_ROOT, file=sys.stderr)
        return 1
    who, ts = h
    try:
        os.makedirs(MARKER_DIR, exist_ok=True)
        cur = _pkg_claimed(); cur.add(ts)
        json.dump(sorted(cur)[-32:], open(PKG_CLAIMED, "w", encoding="utf-8"))
    except OSError as e:
        print("CLAIM FAILED: %r" % e, file=sys.stderr); return 1
    print("CLAIMED: 持锁者=%s ts=%s——本锁周期内包面写入放行（release 后自动失效）" % (who, ts))
    return 0

def extract_event(obj):
    tool = obj.get("toolName") or obj.get("tool_name") or ""
    inp = obj.get("input") or obj.get("tool_input") or {}
    return tool, inp

# ── Bash 动作闸（2026-09-19 WB端·根治"只读命令被误拦"）──
# 病根同"子串 vs 归属"：Bash 侧原只看"命令串里出现管辖路径"→ ls/find/grep 只读也拦。
# 正解=动作×路径：**纯读命令直接放行**（读无害·拦它=纯误伤+告警疲劳）。
# 诚实边界：`python -c "open(p,'w')"` 等间接写不在读白名单→判 unknown：ℹ️提示但不阻断（v0.4 力度分级·⛔不误伤）。"不放过"的兑现形态=提示留痕+人终判，非 exit2 阻断——阻断只留给确定写动作（双盲第11次C-07：原措辞与行为口径差·v0.6.1对齐）。
READ_CMDS = {"ls", "find", "grep", "rg", "cat", "head", "tail", "wc", "stat", "file",
             "du", "df", "diff", "which", "type", "tree", "realpath", "basename",
             "dirname", "echo", "printf", "env", "pwd", "sort", "uniq", "cut", "jq"}
# v0.9.1（2026-10-10）：剔除 `<<` ——heredoc 是喂 stdin 不落盘，原列"明确写"特征致
# 纯只读 `python3 - <<EOF` 分析被 exit2 硬拦（假红·当日实证2次）；间接写面归 unknown 只提示。
WRITE_FEATURES = re.compile(r">>?|-delete\b|-exec\b|\s-i\b|--in-place\b|\|\s*tee\b|truncate")


def _strip_double_quoted(cmd):
    """剥离**双引号内**的字面量（v0.5·2026-09-23 童灵根治假阳性）。

    病根：`WRITE_FEATURES` 的 `>>?` 会命中命令里**任何** `>` 字面——包括 `python3 -c "len(x)>1"`
    里的比较运算符、输出文案里的箭头（如 `<空>`）→ **只读命令被硬拦**（2026-09-23 本轮实测被拦 2 次，
    均为纯 python -c 只读探测）。同族病：判据只看形状不看语义（与当日"守卫格式比对失灵"同源）。

    ⚠️ 刻意的折中边界：**只剥双引号，保留单引号内内容**——`awk` 惯用单引号写重定向
    （`awk '{print > "f"}'`），一并剥离会漏判真写（假阴性比假阳性更伤·§3.4 实锤律）。
    双引号已覆盖 `python -c "..."` 这一主要踩坑面。
    """
    out, inq, prev = [], False, ""
    for ch in cmd:
        if ch == '"' and prev != "\\":
            inq = not inq
            out.append(" ")
            prev = ch
            continue
        out.append(" " if inq else ch)
        prev = ch
    return "".join(out)


WRITE_CMDS = {"cp", "mv", "rm", "rmdir", "touch", "mkdir", "tee", "dd", "truncate",
              "install", "rsync", "ln", "chmod", "chown", "patch", "mkfifo"}

# v0.18（2026-12-26·ZCode）：只读命令误拦根治。10-20 只给 pip 一类安装命令补过 patch，grep/ls 这一类漏了：
#   `grep -i` 的 -i 是忽略大小写、`ls -i` 是 inode 号，被 `\s-i\b` 当成 sed 那种原地写；
#   `find … -exec cat {} +` 的 -exec 后面是只读命令，也被当成写动作。2026-12-26 本端一轮连拦三次只读命令。
#   修法：按命令段看主命令——主命令在 READ_CMDS 里，才按语义摘它的旗标；不是只读命令的一律不摘（保守）。
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_FIND_EXEC_RE = re.compile(r"(-exec(?:dir)?)\s+([^\s;|&]+)")


def _seg_cmd(seg):
    """一段命令的主命令名：跳过前面的环境赋值（`LC_ALL=C grep …`），取路径末段。"""
    for tok in seg.split():
        if _ENV_ASSIGN_RE.match(tok):
            continue
        return os.path.basename(tok)
    return ""


def _neutralize_readonly(seg):
    """只读命令的旗标按语义摘掉：-i（忽略大小写 / inode 号）不是原地写；
    find 的 -exec/-execdir 后面接只读命令时，-exec 不是写动作（接别的命令原样保留）。"""
    seg = re.sub(r"\s-i\b", " ", seg)

    def _rep(m):
        return " " + m.group(2) if os.path.basename(m.group(2)) in READ_CMDS else m.group(0)

    return _FIND_EXEC_RE.sub(_rep, seg)


def _bash_action(cmd):
    """判定 Bash 命令的动作语义：'read' | 'write' | 'unknown'（2026-09-19 v0.4·力度分级）。
    分级目的：明确写动作→硬拦；未知命令（判不出）→仅提示不打断（⛔不误伤）。
    v0.4.1 修：先剔无害重定向（`2>/dev/null`/`>/dev/null`/`2>&1`）再判——原版把 `>` 一网打尽，
    致 `ls ... 2>/dev/null` 这类只读命令被误判为"写"（WB 端实测被自锁）。
    v0.18：判写特征之前，先把只读命令段的旗标按语义摘掉（见 _neutralize_readonly）。"""
    cmd = re.sub(r"[0-9]?>&[0-9]|[0-9]?>\s*/dev/null", "", cmd)
    _parts = re.split(r"([;&|]{1,2})", _strip_double_quoted(cmd))
    for _i, _seg in enumerate(_parts):
        if _i % 2 == 0 and _seg.strip() and _seg_cmd(_seg) in READ_CMDS:
            _parts[_i] = _neutralize_readonly(_seg)
    if WRITE_FEATURES.search("".join(_parts)):
        return "write"
    segs = [s.strip() for s in re.split(r"[;&|]{1,2}", cmd) if s.strip()]
    if not segs:
        return "unknown"
    acts = []
    for seg in segs:
        tok = seg.split()[0]
        acts.append("write" if tok in WRITE_CMDS else ("read" if tok in READ_CMDS else "unknown"))
    if "write" in acts:
        return "write"
    if all(a == "read" for a in acts):
        return "read"
    return "unknown"


# v0.13：Windows 盘符绝对路径识别（引号内与裸 token 共用·`C:\…` 与 `C:/…` 两形）
WIN_DRIVE_RE = re.compile(r"[A-Za-z]:[\\/][^\s'\"|;>()]*")


def extract_paths(tool, inp):
    """抽候选路径：file_path 直取；Bash 抽路径 token（~ 或 / 或 盘符 开头）。
    动作分级（read/write/unknown）由 main() 判定，本函数不再拦截。"""
    paths = []
    fp = inp.get("file_path") or inp.get("path") or ""
    if fp: paths.append(str(fp))
    if tool in ("Bash", "bash"):
        cmd = str(inp.get("command", ""))
        # v0.8·2026-10-05 LobsterAI 端实证·补丁：引号内完整路径优先
        # 病根：原正则 [^\s'\"|;>()]* 遇空格即断 ⇒ 路径含空格（macOS
        # "Library/Application Support/…"）被切成碎片，两片均命不中任何
        # SCOPES ⇒ 经 Bash 的管辖目录写入整体放行（与软链盲区同族·第二洞）。
        # 修：先按引号切段，段内整串作为候选；再对未引号部分走原 token 抽法。
        # v0.13：引号内补 Windows 盘符绝对路径（原只认 ~ 或 / ⇒ `C:\…` 漏抽·WB端反馈#11）
        for seg in re.findall(r'"([^"]*)"|\'([^\']*)\'', cmd):
            q = seg[0] or seg[1] or ""
            if q and (q.startswith("~") or q.startswith("/") or WIN_DRIVE_RE.match(q)):
                paths.append(q.rstrip(",.\\"))
        bare = re.sub(r'"[^"]*"|\'[^\']*\'', " ", cmd)
        toks = [m.group(0).rstrip(",.\\") for m in
                re.finditer(r"(?:~|/)[^\s'\"|;>()]*", bare)]
        # v0.13：裸 token 补 Windows 盘符绝对路径（同上·`cp x C:\Users\u\.workbuddy\hooks\` 漏拦）
        toks += [m.group(0).rstrip(",.\\") for m in WIN_DRIVE_RE.finditer(bare)]
        # v0.9（2026-10-05 Qoder CN 复验逮到 v0.8 回归）：v0.8 算出 toks 后忘并入
        # paths ⇒ 裸路径 Bash 写管辖目录全部静默放行（实测 cp ~/.qoder-cn/skills/…
        # exit0）——洞比它要修的空格路径洞更大。补：裸 token 一律并入候选。
        paths.extend(toks)
        # v0.8·续：裸路径含空格（未加引号的 "…/Library/Application Support/…"）
        # 仍会被切成碎片 ⇒ 对碎片做「相邻重组」：若某碎片 realpath 落进任一
        # SCOPES 前缀，则与前一碎片拼回完整路径再判（fail-safe·宁多判不漏判）。
        # v0.13 边界声明：重组拼接仍用 "/"（POSIX 向）——Windows 未加引号含空格路径
        # 不在本补丁范围（cmd.exe 惯例带引号·引号形态已被整串候选覆盖）。
        if toks:
            for prefix, _domain in SCOPES:
                for i, frag in enumerate(toks):
                    if not os.path.isabs(frag):
                        continue
                    if not any(prefix.startswith(frag) for prefix in
                               (os.path.normpath(prefix),)):
                        continue
                    for j in range(i):
                        merged = toks[j] + "/" + frag
                        paths.append(merged)
    return paths

def _resolve(p):
    """归一到**文件系统真实归属**的绝对路径（v0.7·2026-10-05 软链绕过根治）：
    病根：原版用 normpath 只折叠字符串形状，不解析软链 →
    `~/.qoder-cn/skills/* → 技能配置/*`、`~/.trae-cn/skills/* → 技能配置/*` 等
    真实存在的软链成为门卫盲区（对照实验：真实路径写 exit2、经软链同目标写 exit0）。
    与条文45同病根的另一面：字符串路径 ≠ 路径真实归属（45管书写侧，本管读取侧）。
    修法：realpath 解析软链后再与 SCOPES 真实前缀比对。⛔不得改回 normpath。
    相对路径→None（⛔不判·防项目级 .workbuddy 误伤）。"""
    p = str(p).replace("\\", "/").strip()
    if not p: return None
    if p.startswith("~"): p = os.path.expanduser(p)
    if not os.path.isabs(p): return None
    return os.path.realpath(p)


def _is_within(path, root):
    """跨端安全「路径归属」判据（v0.13·2026-12-12 WB端反馈#11/#12 根治）：
    双侧 normcase+normpath 归一后判相等或 root+os.path.sep 前缀。
    ⛔ 旧判据 `ap.startswith(pre + "/")` 在 Windows 恒假（realpath 出反斜杠 vs 硬拼正斜杠）
    ⇒ 写入门卫自装机起从未拦截。细节：
      · 用 os.path.sep 而非 os.sep——模拟自测换 os.path=ntpath 时判据随行；
      · normcase：Windows 大小写不敏感（ntpath 转小写+反斜杠），POSIX 恒等（posixpath.normcase）；
      · 空路径/不同盘符 → False（归属不成立·显式早退）；
      · realpath 产物本已 normpath，生产路径上 normpath 为幂等兜底（自测夹具直喂字面串时承重）。"""
    if not path or not root:
        return False
    p = os.path.normcase(os.path.normpath(str(path)))
    r = os.path.normcase(os.path.normpath(str(root)))
    if not p or not r or p == "." or r == ".":
        return False
    return p == r or p.startswith(r + os.path.sep)


def hit_scope(p):
    ap = _resolve(p)
    if not ap: return None
    # 字面路径先判（快路径·零成本·覆盖真实目录写入）
    for prefix, domain in SCOPES:
        pre = os.path.realpath(prefix)  # v0.7：管辖前缀也走真实路径，防 SCOPES 自身含软链段
        if _is_within(ap, pre):        # v0.13：跨端归一判据（⛔不得改回旧形·即 startswith 拼正斜杠字面的形态）
            return domain
    return None

# 评估修复通道（v0.6·2026-10-03 皮叔令「按愿景最优解根治」）：
# clock-loop E路径对技能配置的修复写属合法流程（皮叔 09-27 修复授权令），经 clock-loop
# 阶段0 启动留痕 clockloop.active 代 skillforge 域标记——留痕真实性锚=SKILL.md 阶段0
# 确有此动作（载体=技能配置/clock-loop/SKILL.md），⛔流程未启动时手动 touch=撒谎留痕，
# 责任在 touch 者；本通道仅限 skillforge 域，其余域不扩大。
EVAL_CHANNELS = {"skillforge": "clockloop.active"}


def marker_fresh(domain):
    cands = [domain + ".active"] + [EVAL_CHANNELS[domain]] if domain in EVAL_CHANNELS \
        else [domain + ".active"]
    for f in cands:
        p = os.path.join(MARKER_DIR, f)
        try:
            if (time.time() - os.path.getmtime(p)) < MARKER_TTL:
                return True
        except OSError:
            pass
    return False

def _load_memory_instruction_check():
    import importlib.util
    from pathlib import Path
    here = Path(__file__).resolve().parent
    roots = [here, *list(here.parents)[:6], Path(_MC)]
    for key in ("BULUOTUO_PATH_ARCHIVE_ROOT", "BULUOTUO_PATH_DEVTOOLS"):
        if os.environ.get(key):
            roots.append(Path(os.path.expanduser(os.environ[key])))
    declarations = [p / "runtime_paths.json" for p in roots]
    if os.environ.get("BULUOTUO_RUNTIME_PATHS"):
        declarations.insert(0, Path(os.path.expanduser(os.environ["BULUOTUO_RUNTIME_PATHS"])))
    if os.environ.get("DOENGLINGZ_CONFIG_DIR"):
        cfg = Path(os.path.expanduser(os.environ["DOENGLINGZ_CONFIG_DIR"]))
        declarations[:0] = [cfg / "doenglingz/runtime_paths.json", cfg / "runtime_paths.json"]
    for declaration in declarations:
        try:
            data = json.loads(declaration.read_text(encoding="utf-8"))
            roots.extend(Path(os.path.expanduser(data[k])) for k in ("archive_root", "devtools") if data.get(k))
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    for root in roots:
        for relative in ("", "守卫", "scripts", "devtools", "脚本中心/守卫", "脚本中心", "数字分身/devtools", "references/scripts", "references/digital-twin/devtools"):
            candidate = root / relative / "memory_instruction_check.py"
            if candidate.is_file():
                spec = importlib.util.spec_from_file_location("memory_instruction_check", candidate)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                return module
    raise ImportError("memory_instruction_check.py 缺失，拒绝目标机器写入")


def _memory_instruction_error(tool, inp):
    if tool not in ("Write", "Edit", "MultiEdit"):
        return None
    path = inp.get("file_path") or inp.get("path") or ""
    names = ("memory.md", "shadow.md", "动态状态快照.md", "00_动态状态快照.md")
    if not any(str(p).replace("\\", "/").rsplit("/", 1)[-1].casefold() in names
               for p in (path, os.path.realpath(os.path.expanduser(str(path))))):
        return None
    try:
        checker = _load_memory_instruction_check()
        findings = checker.check_tool_input(tool, inp)
        if findings:
            return "source=machine " + checker.format_findings(findings)
    except Exception as exc:
        return "source=machine 检查失败: {}".format(exc)
    return None


def main():
    if "--claim-package-lock" in sys.argv:
        sys.exit(_pkg_claim())
    try:
        obj = json.load(sys.stdin)
    except Exception:
        return  # 畸形/空输入 → 失败放行（守卫规范·⛔不因守卫自身异常阻断用户操作）
    if not isinstance(obj, dict):
        return
    tool, inp = extract_event(obj)
    if tool not in ("Write", "Edit", "Bash", "MultiEdit", "NotebookEdit"):
        return
    if not isinstance(inp, dict):
        return
    instruction_error = _memory_instruction_error(tool, inp)
    if instruction_error:
        print("[memory_instruction_check] 拒写: " + instruction_error, file=sys.stderr)
        sys.exit(2)
    if os.environ.get("SKILL_GATE_BYPASS") == GUARD_NAME:
        return
    # v0.10：锁操作命令本身恒放行；release 目睹=清认领账（锁周期闭合）
    _cmd0 = str(inp.get("command", ""))
    if tool == "Bash" and "package_lock.sh" in _cmd0:
        if "release" in _cmd0:
            try:
                os.remove(PKG_CLAIMED)
            except OSError:
                pass
        return
    # 豁免检查用完整原文（command/file_path）——match短串查不到豁免件（v0.1 bug修正）
    full_text = str(inp.get("command", "")) + " " + str(inp.get("file_path", ""))
    if any(x in full_text for x in EXEMPT):
        return  # 豁免件（append_log_entry/growth-box引擎/guard自身）→ 放行
    # v0.14 P2-1：EXEMPT_PATHS 整串子串匹配退役——子串可被路径穿越（logs/../search_kb.py）
    #   与命令串任意提及绕过（评审实证 rc=0 五组）。豁免判定移到 target 解析之后：
    #   每个 target 的 realpath 落进某豁免子树（_is_within·normcase 精确）才放行；
    #   多 target 时任一非豁免即按原力度拦（下方 blocked 收集处）。
    # 动作分级（v0.4）：file_path（Write/Edit）恒为写；Bash 按动作语义判 read/write/unknown
    severity = "hard"
    act = None  # v0.14 P2-5：Write/Edit 无动作分级（file_path 抽取完整·不受空格影响）⇒ None
    if tool in ("Bash", "bash"):
        act = _bash_action(str(inp.get("command", "")))
        if act == "read":
            return                                      # 只读命令 → 放行（不误伤）
        severity = "hard" if act == "write" else "soft"  # 未知命令 → 仅提示·不打断
        # v0.14 P2-5：未加引号的含空格 Windows 盘符路径 = 抽取不到完整目标（fail-open 旧形态）
        #   ⇒ 至少 soft 显形（stdout·WB 不拦），⛔静默放行；文档同步写明「Windows 路径必须加引号」。
    targets = extract_paths(tool, inp)
    blocked = set()
    _subs = _exempt_subtrees()
    for p in targets:
        d = hit_scope(p)
        if not d:
            continue
        _ap = _resolve(p)
        # v0.14 P2-1：路径级豁免（realpath + _is_within·normcase）——落进豁免子树才放行；
        #   多 target 任一非豁免仍进 blocked（原力度拦）。normcase 使 Windows 大小写变异不误拦。
        if _ap and any(_is_within(_ap, _st) for _st in _subs):
            continue  # 合法自动写落点/用户 overlay 补丁位（证据见 EXEMPT_PATHS/_exempt_subtrees 注）
        if not marker_fresh(d):
            blocked.add(d)
    # v0.10 包面锁账本判据（严于 release marker·同端窗互盲的补强）：命中安装包路径的写，
    # 当前 holder ts 未被认领 ⇒ 硬拦（soft 仅提示·力度分级沿用）；release marker 旧制对包外发布库件不变。
    # v0.13：前缀比对改 _is_within（原 realpath(p).startswith(realpath(PKG_ROOT)) 无分隔符校验，
    # 兄弟目录「…安装包-备份/…」会误命中）
    # v0.14 P2-5：未加引号含空格 Windows 盘符路径 + unknown 判不出读写 + 无豁免命中
    #   ⇒ soft 显形（stdout·⛔静默放行封口·文档同步「Windows 路径必须加引号」）
    if not blocked and act not in (None, "read") \
            and _win_spaced_drive_hint(tool, str(inp.get("command", ""))) \
            and not any(_is_within(_resolve(p) or "", _st) for p in targets for _st in _exempt_subtrees()):
        print("ℹ️ Skill写入门卫（提示·不阻断）：命令含未加引号的含空格 Windows 盘符路径——"
              "无法判定完整目标（空格切碎片），⛔静默放行改为提示：Windows 路径请加引号后重试。")
        return
    pkg_hit = [p for p in targets
               if hit_scope(p) == "release" and _is_within(os.path.realpath(p), os.path.realpath(PKG_ROOT))]
    if pkg_hit:
        _h = _pkg_holder()
        if _h is None:
            _pkg_msg = ("包面未持锁（FREE）——写安装包必须先持锁：`bash \"%s/package_lock.sh\" acquire <端名>`，"
                        "获取成功后执行 `python3 \"%s\" --claim-package-lock` 认领留痕" % (PKG_ROOT, os.path.abspath(__file__)))
            if severity == "hard":
                print("⛔ 包面写门禁：" + _pkg_msg, file=sys.stderr); sys.exit(2)
            print("ℹ️ 包面写门禁（提示·不阻断）：" + _pkg_msg)  # v0.12：soft 通道 stdout（WB stderr=阻断·同主 soft 通道修）
            return
        if _h[1] not in _pkg_claimed():
            _pkg_msg = ("包面锁现由「%s」持有（ts=%s）——若贵窗正是持锁窗：认领一次全锁期通行 "
                        "`python3 \"%s\" --claim-package-lock`；若贵窗不是持锁窗：`acquire` 会 REFUSED，"
                        "写入必须排队，⛔绕行硬写（本判据=LRN-20261017-01 机制化·release 后认领账自动失效）"
                        % (_h[0], _h[1], os.path.abspath(__file__)))
            if severity == "hard":
                print("⛔ 包面写门禁：" + _pkg_msg, file=sys.stderr); sys.exit(2)
            print("ℹ️ 包面写门禁（提示·不阻断）：" + _pkg_msg)  # v0.12：soft 通道 stdout（WB stderr=阻断·同主 soft 通道修）
            return
    if not blocked:
        return
    names = {"growthbox": "growth-box（成长箱）", "skillforge": "相关Skill（skill-forge）",
             "digitaltwin": "数字分身工具链", "release": "发布同步（mirror-sync）",
             "workbuddy": "WorkBuddy系统文件",
             "core": "核心脚本与规则域（脚本中心/记忆蓝图/记忆规则）"}
    domains = "、".join(sorted(names.get(d, d) for d in blocked))
    # v0.7 hint 花括号 bug 修：原 f-string `{{{...}}}` 渲染出字面 `{skillforge}.active`，
    # 照抄留痕的人 touch 出的文件名永远对不上 marker_fresh（实锤：盘上 {release}.active 垃圾件）。
    marker_list = " ".join(f"{d}.active" for d in sorted(blocked))
    hint = (f"→ 请先启动对应 Skill（如说'启动成长箱'），走完流程后重试；"
            f"若 Skill 流程确已在本会话走完，执行 "
            f"`mkdir -p ~/.cache/skill_gate && touch ~/.cache/skill_gate/{marker_list}` "
            f"留痕后重试。")
    if "core" in blocked:
        # v0.18（2026-12-26·ZCode）：核心域没有专属 Skill，泛泛的「启动对应 Skill」在这域无法满足。
        #   点名该走的前置流程（2026-12-26 皮叔令「按愿景最优解根治」·铁律-039 自决并留痕）：
        #   四步都是既有纪律的合集（启动协议的自检、检索引用防谎报、改系统级内容前通读、Skill 路由的声明），不是新立的规矩。
        hint += ("核心域没有专属 Skill，走『核心脚本变更前置流程』再留痕：①唤醒记忆系统自检 ②实跑 kbask 检索立场卡 "
                 "③改前通读要动的哲学条款 ④声明『核心脚本变更流程已启动』，然后 touch core.active；"
                 "事后在系统日志留一行（做了什么、依据哪条、怎么收回）。")
    if severity == "hard":
        print(f"⛔ Skill写入门卫：本次写入命中 Skill 管辖目录（{domains}）。"
              f"对应 Skill 本会话未启动（无有效启动标记）。{hint}", file=sys.stderr)
        sys.exit(2)
    # soft：Bash 命令判不出读写（如 python -c）→ 只提示、不阻断（v0.4·力度分级·防误伤）
    # v0.12（2026-11-10 WB 端实证根治）：软提示原走 stderr+exit0——但 WB 平台把 PreToolUse
    # 的任何 stderr 输出都渲染为工具错误并阻断（当日两起纯读命令被拦实锤：tail|python3 -c、
    # shasum/ls/find）⇒ 软提示在 WB 实际=硬拦，守卫自身无感知。修法：软通道改 stdout（平台
    # 不拦·提示仍可达），硬拦通道（stderr+exit2）原样保留。WB 兼容判据入自测 S1（stderr 必空）。
    print(f"ℹ️ Skill写入门卫（提示·不阻断）：该命令可能写 Skill 管辖目录（{domains}），"
          f"但无法判定读写，故只提醒不拦截。{hint}")
    return


def _win_spaced_drive_hint(act, cmd):
    r"""v0.14 P2-5：未加引号的含空格 Windows 盘符路径检测（unknown 态的 ⛔静默放行封口）。
    旧形态：Bash 命令含「盘符:\用户名 含空格\…」形态（空格切碎片·盘符片段不在辖区）⇒
    blocked 空直接放行=静默漏拦（评审 P2-5 实证 rc=0；真实字面夹具见 self-test S5）。
    修：unknown 态命中盘符片段且无豁免命中时，先打 soft 提示（stdout·WB 兼容不阻断）
    再走原 soft 流程。"""
    if act != "Bash" or not cmd:
        return False
    if WIN_DRIVE_RE.search(cmd) and (" " in cmd.strip()):
        return True
    return False


# ── 自测（v0.11·2026-10-27 issue#7 根治：v0.10 曾宣称「负例夹具 8/8」实为 pass 空桩）────────
# 判据必须可证伪：负例 8（各应 exit2）+ 正例 5（各应 exit0）+ MUT（marker_fresh 置真→N1 必翻绿）。
# 夹具全临时目录隔离：SCOPES/MARKER_DIR/PKG_* 重指临时面，finally 逐项还原，⛔不碰真管辖目录。
# v0.13 扩容：A2 组（core 域负例/留痕正例/豁免正例/兄弟路径负例）+ Windows 模拟组（os.path→ntpath）
# + MUT2（hit_scope 退回旧 startswith(pre+"/") 判据·W1 必须翻绿=修复承重证明）。
def self_test():
    import contextlib
    import io as _io
    import tempfile
    import shutil as _sh
    import ntpath

    tmp = tempfile.mkdtemp(prefix="skw_gate_")
    ok = bad = 0

    def case(name, cond):
        nonlocal ok, bad
        print(("  ✅ " if cond else "  ❌ ") + name)
        ok += 1 if cond else 0
        bad += 0 if cond else 1

    scopes = {}
    for dom in ("growthbox", "skillforge", "digitaltwin", "release", "workbuddy"):
        d = os.path.join(tmp, dom)
        os.makedirs(d, exist_ok=True)
        scopes[dom] = d
    core_dirs = {}
    for nm in ("脚本中心", "记忆蓝图", "记忆规则"):
        d = os.path.join(tmp, nm)
        os.makedirs(d, exist_ok=True)
        core_dirs[nm] = d
    real = {"SCOPES": list(SCOPES), "MARKER_DIR": MARKER_DIR,
            "PKG_ROOT": PKG_ROOT, "PKG_HOLDER": PKG_HOLDER, "PKG_CLAIMED": PKG_CLAIMED}
    try:
        SCOPES[:] = [(scopes[k], k) for k in ("growthbox", "skillforge",
                                              "digitaltwin", "release", "workbuddy")]
        SCOPES.extend([(core_dirs[nm], "core") for nm in ("脚本中心", "记忆蓝图", "记忆规则")])
        marker_dir = os.path.join(tmp, "markers")
        os.makedirs(marker_dir, exist_ok=True)
        globals()["MARKER_DIR"] = marker_dir
        pkg_root = os.path.join(tmp, "release", "PKG")
        os.makedirs(pkg_root, exist_ok=True)
        globals()["PKG_ROOT"] = pkg_root
        globals()["PKG_HOLDER"] = os.path.join(pkg_root, ".package-lock", "holder")
        globals()["PKG_CLAIMED"] = os.path.join(marker_dir, "pkg_lock_claimed.json")
        # A2 豁免判据随夹具重指（EXEMPT_PATHS 里的 _MC 落点换临时根）
        real["EXEMPT_PATHS"] = EXEMPT_PATHS
        globals()["EXEMPT_PATHS"] = tuple(
            p.replace(_MC.replace("\\", "/"), tmp.replace("\\", "/")) for p in EXEMPT_PATHS)

        def run(payload):
            """喂 stdin JSON → (exit_code, stderr)。静默 return=exit 0；SystemExit 取码。"""
            buf_err = _io.StringIO()
            old_in, old_err = sys.stdin, sys.stderr
            sys.stdin = _io.StringIO(json.dumps(payload, ensure_ascii=False))
            sys.stderr = buf_err
            code = 0
            try:
                main()
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 0
            finally:
                sys.stdin, sys.stderr = old_in, old_err
            return code, buf_err.getvalue()

        def wp(path_):
            return {"toolName": "Write", "input": {"file_path": path_, "content": "x"}}

        def bp(cmd_):
            return {"toolName": "Bash", "input": {"command": cmd_}}

        # ── 8 负例：各应 exit 2（确定写动作·无有效标记）──
        case("N1 Write 直写 growthbox 管辖目录→拦",
             run(wp(os.path.join(scopes["growthbox"], "a.md")))[0] == 2)
        case("N2 Bash cp 写 skillforge→拦",
             run(bp("cp /tmp/x.py '%s'" % os.path.join(scopes["skillforge"], "y.py")))[0] == 2)
        try:
            _lnk = os.path.join(tmp, "lnk")
            os.symlink(scopes["digitaltwin"], _lnk)
            case("N3 软链写绕行→拦（v0.7 回归）",
                 run(wp(os.path.join(_lnk, "z.md")))[0] == 2)
        except (OSError, NotImplementedError):
            print("  ⏭ N3 跳过（本机不支持符号链接·非判据问题）")
        case("N4 Bash rm 删管辖内→拦",
             run(bp("rm -rf %s" % os.path.join(scopes["growthbox"], "sub")))[0] == 2)
        case("N5 Write 直写 workbuddy 管辖→拦",
             run(wp(os.path.join(scopes["workbuddy"], "CORE.md")))[0] == 2)
        case("N6 包面写 FREE（无持锁）→拦",
             run(wp(os.path.join(pkg_root, "INSTALL.md")))[0] == 2)
        os.makedirs(os.path.dirname(PKG_HOLDER), exist_ok=True)
        with open(PKG_HOLDER, "w", encoding="utf-8") as _fh:
            _fh.write("other\t20261027T000000\t1750000000")
        case("N7 包面写 持锁未认领→拦",
             run(wp(os.path.join(pkg_root, "README.md")))[0] == 2)
        case("N8 Bash 重定向写 release（非包面）→拦",
             run(bp("echo hi > %s" % os.path.join(scopes["release"], "log.txt")))[0] == 2)
        # ── v0.13 A2 组：core 域三目录负例 + 留痕/豁免正例 + 兄弟路径负例 ──
        case("N9 Write 直写 脚本中心（core）→拦",
             run(wp(os.path.join(core_dirs["脚本中心"], "x.py")))[0] == 2)
        case("N10 Write 直写 记忆蓝图（core）→拦",
             run(wp(os.path.join(core_dirs["记忆蓝图"], "y.md")))[0] == 2)
        case("N11 Write 直写 记忆规则（core）→拦",
             run(wp(os.path.join(core_dirs["记忆规则"], "z.md")))[0] == 2)
        case("N12 Bash cp 写 记忆规则（core·Bash 面）→拦",
             run(bp("cp /tmp/t.md %s" % os.path.join(core_dirs["记忆规则"], "r.md")))[0] == 2)
        # ── v0.14 P2-1：路径级豁免穿越/正例/大小写（EXEMPT_PATHS 子串匹配退役后的回归钉）──
        _log_dir = os.path.join(core_dirs["脚本中心"], "logs", "runtime")  # 随块走（P7/N15c 夹具用）
        os.makedirs(_log_dir, exist_ok=True)
        case("N15 [P2-1] Write logs/../search_kb.py 穿越→拦（子串匹配退役负例）",
             run(wp(os.path.join(core_dirs["脚本中心"], "logs", "..", "search_kb.py")))[0] == 2)
        case("N15b [P2-1] Bash cp logs/../search_kb.py 穿越→拦",
             run(bp("cp /tmp/t.py %s" % os.path.join(core_dirs["脚本中心"], "logs", "..", "search_kb.py")))[0] == 2)
        case("N15c [P2-1] 多 target：logs 豁免件+非豁免件同行→拦",
             run(bp("cp %s %s" % (os.path.join(_log_dir, "ok.log"),
                                  os.path.join(core_dirs["脚本中心"], "vital.py"))))[0] == 2)
        _logs_sub = os.path.join(core_dirs["脚本中心"], "logs", "runtime", "sub")
        os.makedirs(_logs_sub, exist_ok=True)
        case("P7b [P2-1] 正例：logs/子目录/a.log 直写→放（豁免子树含子层）",
             run(wp(os.path.join(_logs_sub, "a.log")))[0] == 0)
        _upper = os.path.join(core_dirs["脚本中心"], "LOGS", "runtime", "u.log")
        # v0.15（真机 Windows run#80 唯一红 39/40）：原判据把「LOGS≠logs」写死成跨平台通用期望，
        #   但 normcase 折叠的平台上二者是同一物理目录，落进豁免子树→放行才是正确语义，
        #   断言必拦＝把误拦当验收。期望按 normcase 语义分支，两侧各自唯一（⛔不写"或"兜底）。
        _case_folds = os.path.normcase("A") != "A"
        case("P7c [P2-1·v0.15] 大小写变异豁免目录：折叠平台→放（同一物理目录，⛔误拦）/ 恒等平台→拦",
             run(wp(_upper))[0] == (0 if _case_folds else 2))
        case("P7d [v0.15] 大小写变异管辖根 WORKBUDDY↔workbuddy：折叠平台→拦（同一物理目录，⛔侧信道）/ 恒等平台→放（确属不同目录）",
             run(wp(os.path.join(tmp, "WORKBUDDY", "hooks", "z.py")))[0] == (2 if _case_folds else 0))
        # ── v0.14 P1-2：overlay 用户补丁位路径级豁免（cfg 根=HOME/.workbuddy 形态）──
        globals()["HOME"] = scopes["workbuddy"]  # W7/W8：豁免子树 HOME 随夹具重指
        _ovlay = os.path.join(scopes["workbuddy"], "doenglingz", "overlay", "MC", "脚本中心")
        os.makedirs(_ovlay, exist_ok=True)
        _real_home = globals()["HOME"]
        _ovlay = os.path.join(scopes["workbuddy"], ".workbuddy", "doenglingz", "overlay", "MC", "脚本中心")  # 生产形态=HOME/.workbuddy/…
        os.makedirs(_ovlay, exist_ok=True)
        case("W7 [P1-2] overlay/MC/… 写→放（用户补丁位·路径级豁免·生产 HOME/.workbuddy 形态）",
             run(wp(os.path.join(_ovlay, "patched.py")))[0] == 0)
        case("W8 [P1-2] overlay 兄弟路径仍拦（.workbuddy/doenglingz/hooks_disabled.json 不豁免）",
             run(wp(os.path.join(scopes["workbuddy"], ".workbuddy", "doenglingz", "hooks_disabled.json")))[0] == 2)
        globals()["HOME"] = _real_home  # W7/W8 后恢复
        # 豁免/兄弟路径判据必须在 core.active 留痕【之前】跑——否则 marker 通道放行会让判据变空转
        _log_dir = os.path.join(core_dirs["脚本中心"], "logs", "runtime")
        os.makedirs(_log_dir, exist_ok=True)
        case("P7 路径级豁免：写 脚本中心/logs/ 运行产物→放（写入方证据在 EXEMPT_PATHS 注）",
             run(wp(os.path.join(_log_dir, "guard_probe.log")))[0] == 0)
        case("P8 路径级豁免：写 知识联邦引擎/.batch_state.json→放",
             run(wp(os.path.join(core_dirs["脚本中心"], "知识联邦引擎", ".batch_state.json")))[0] == 0)
        case("N13 兄弟路径普通写仍拦（豁免没开成大口子）：写 脚本中心/search_kb.py→拦",
             run(wp(os.path.join(core_dirs["脚本中心"], "search_kb.py")))[0] == 2)
        case("N14 兄弟路径普通写仍拦：写 脚本中心/知识联邦引擎/config.json（状态文件未豁免）→拦",
             run(wp(os.path.join(core_dirs["脚本中心"], "知识联邦引擎", "config.json")))[0] == 2)
        case("P9 路径级豁免：写 记忆蓝图 体检记录矩阵→放（守卫再生产物·coverage_audit_matrix_gen.py）",
             run(wp(os.path.join(core_dirs["记忆蓝图"], "04_系统文件设计", "布洛陀脚本架构设计哲学",
                                 "03-体检记录", "件端覆盖矩阵.md")))[0] == 0)
        # ── v0.18（2026-12-26·ZCode）：只读命令误拦根治——判读写按命令语义，不按字面 ──
        _core_py = os.path.join(core_dirs["脚本中心"], "x.py")
        case("P10 [v0.18] grep -i 读核心目录→放（-i 是忽略大小写，不是原地写）",
             run(bp("grep -n -i pattern %s" % _core_py))[0] == 0)
        case("P11 [v0.18] find -exec cat 读核心目录→放（-exec 后面是只读命令）",
             run(bp("find %s -name '*.py' -exec cat {} +" % core_dirs["脚本中心"]))[0] == 0)
        case("P12 [v0.18] find -execdir grep -i 读核心目录→放",
             run(bp("find %s -type f -execdir grep -i -n foo {} +" % core_dirs["记忆规则"]))[0] == 0)
        case("P13 [v0.18] 带环境前缀的 grep -i、ls -i 读核心目录→放",
             run(bp("LC_ALL=C grep -i foo %s" % _core_py))[0] == 0 and run(bp("ls -i %s" % _core_py))[0] == 0)
        case("N16 [v0.18] grep -i 带重定向写→仍拦（只摘 -i，重定向留着）",
             run(bp("grep -i foo %s > /tmp/out.txt" % _core_py))[0] == 2)
        case("N17 [v0.18] find -exec rm 删核心目录→仍拦（-exec 后面不是只读命令）",
             run(bp("find %s -name '*.py' -exec rm {} +" % core_dirs["脚本中心"]))[0] == 2)
        case("N18 [v0.18] find -exec sh -c 读核心目录→仍拦（保守：不是只读命令就不摘）",
             run(bp("find %s -type f -exec sh -c 'cat \"$1\"' _ {} +" % core_dirs["脚本中心"]))[0] == 2)
        case("N19 [v0.18] sed -i 原地改核心目录→仍拦",
             run(bp("sed -i '' s/a/b/ %s" % _core_py))[0] == 2)
        case("N20 [v0.18] grep -i 配 tee 写核心目录→仍拦",
             run(bp("grep -i foo /tmp/x | tee %s" % _core_py))[0] == 2)
        case("N21 [v0.18] grep -i 管道接 cp 写核心目录→仍拦（只摘那一段的 -i）",
             run(bp("grep -i foo /etc/hosts | cp /etc/hosts %s" % _core_py))[0] == 2)
        _h1 = run(wp(os.path.join(core_dirs["记忆蓝图"], "h.md")))[1]
        case("H1 [v0.18] 核心域拦截语点名『核心脚本变更前置流程』四步（该域没有专属 Skill）",
             "核心脚本变更前置流程" in _h1 and "kbask" in _h1 and "core.active" in _h1)
        open(os.path.join(marker_dir, "core.active"), "w").close()
        case("P6 core.active 留痕后写 脚本中心→放（A2 留痕通道）",
             run(wp(os.path.join(core_dirs["脚本中心"], "ok.py")))[0] == 0)
        # ── 5 正例：各应放行（exit 0）──
        case("P1 只读 ls 管辖目录→放", run(bp("ls %s" % scopes["growthbox"]))[0] == 0)
        open(os.path.join(marker_dir, "growthbox.active"), "w").close()
        case("P2 标记有效（4h 内）→放",
             run(wp(os.path.join(scopes["growthbox"], "b.md")))[0] == 0)
        case("P3 锁操作命令恒放行（防自锁）",
             run(bp('bash "/x/package_lock.sh" release e2e'))[0] == 0)
        case("P4 豁免件放行", run(wp("/somewhere/append_log_entry.py"))[0] == 0)
        case("P5 非管辖路径放行", run(wp("/tmp/nowhere/f.md"))[0] == 0)
        # ── v0.12 WB 兼容夹具：unknown 命令命中管辖=exit0 且 stderr 必空（WB 把 stderr 当阻断）──
        _s1 = run(bp("python3 -c \"print('probe')\" %s" % os.path.join(scopes["workbuddy"], "f.md")))
        # ── v0.14 P2-5：未加引号含空格盘符路径 → 非静默（soft 提示 stdout）──
        # S5 走真文件 stdin 捕获 stdout（run() 只捕 stderr·软提示在 stdout——v0.12 起软通道全走 stdout）
        import tempfile as _tfp
        _pf = os.path.join(_tfp.mkdtemp(prefix="s5_"), "p.json")
        _cmd5 = "cp x.py C:" + chr(92) + chr(92) + "Users" + chr(92) + chr(92) + "John Smith" + chr(92) + chr(92) + ".workbuddy" + chr(92) + chr(92) + "hooks" + chr(92) + chr(92) + "y.py"
        open(_pf, "w", encoding="utf-8").write(json.dumps(bp(_cmd5)))
        _oc, _oe, _oi = sys.stdout, sys.stderr, sys.stdin
        _cap, _cape = _io.StringIO(), _io.StringIO()
        sys.stdout, sys.stderr = _cap, _cape
        sys.stdin = open(_pf, encoding="utf-8")
        _rc5 = 0
        try:
            main()
        except SystemExit as _e:
            _rc5 = _e.code if isinstance(_e.code, int) else 0
        finally:
            sys.stdout, sys.stderr, sys.stdin = _oc, _oe, _oi
        case("S5 [P2-5] 未引号含空格盘符路径→非静默（rc0·stdout 含加引号指引）",
             _rc5 == 0 and "Windows 路径请加引号" in _cap.getvalue())
        case("S1 unknown命中管辖→exit0且stderr空（WB兼容·v0.12）",
             _s1[0] == 0 and _s1[1] == "")
        # ── v0.13 Windows 模拟组：os.path→ntpath 纯字符串语义模拟·stdin JSON 走真实 main() ──
        # 模拟边界（如实声明）：仅换 os.path 模块对象为 ntpath（normcase/realpath/isabs/join/
        # getmtime 的纯字符串与 POSIX-fallback 语义）；真实 Windows 的 fs 大小写保留、权限、
        # 软链解析、盘符挂载行为未模拟——真机回归见 guards 阶段证据文件「Windows 回归」节。
        _old_path = os.path
        _old_cwd = os.getcwd()
        try:
            os.path = ntpath
            os.chdir(tmp)  # 假盘符路径的 getmtime 落 cwd（macOS 视 \ 为文件名字符）·防污染原 cwd
            SCOPES[:] = [
                ("C:\\Users\\u\\.workbuddy", "workbuddy"),
                ("C:\\Users\\u\\MC\\脚本中心", "core"),
                ("C:\\Users\\u\\MC\\记忆蓝图", "core"),
                ("C:\\Users\\u\\MC\\记忆规则", "core"),
                ("C:\\Users\\u\\MC\\发布库", "release"),
            ]
            # v0.16 沙盒收口（真机 Windows 泄漏案根治）：原写假绝对根
            #   "C:\\Users\\u\\.cache\\skill_gate\\"——POSIX 下 getmtime 把它当 cwd 相对的字面名
            #   （沙盒内），真机 Windows 下它是**真实盘路径**，夹具与上一份副本留下的
            #   core.active 会被下一份读到 → W3（core 域）由「拦」翻「放」=同字节两副本一绿一红。
            #   改相对形状：ntpath/posixpath 两侧都落 cwd(=tmp) 内，宿主无关。
            globals()["MARKER_DIR"] = ".cache\\skill_gate\\"
            w_write = run(wp("C:\\Users\\u\\.workbuddy\\hooks\\x.py"))
            case("W1 [Win模拟] Write 直写 .workbuddy\\hooks\\ → 拦（旧判据恒放行的负例·反馈#11主病灶）",
                 w_write[0] == 2)
            case("W2 [Win模拟] Write 非管辖路径 → 放",
                 run(wp("C:\\Users\\u\\Documents\\a.md"))[0] == 0)
            case("W3 [Win模拟] Write 直写 <MC>\\脚本中心\\（core）→ 拦",
                 run(wp("C:\\Users\\u\\MC\\脚本中心\\search_kb.py"))[0] == 2)
            case("W4 [Win模拟] Bash cp 写 .workbuddy\\hooks\\（盘符裸 token·反馈#11 Bash 盲区）→ 拦",
                 run(bp("cp C:\\tmp\\x.py C:\\Users\\u\\.workbuddy\\hooks\\y.py"))[0] == 2)
            case("W5 [Win模拟] Bash cp 引号内 C:/ 正斜杠盘符路径 → 拦",
                 run(bp('cp "C:/tmp/x.py" "C:\\Users\\u\\.workbuddy\\hooks\\y2.py"'))[0] == 2)
            # v0.15：折叠语义的侧信道负例——管辖根写成大小写变异（.WORKBUDDY）必须仍拦，
            #   否则"normcase 归一"只给放行面开门、不给拦截面开门＝不对称漏洞（真机同形状由 CI 腿验）
            case("W9 [v0.15 Win模拟] 大小写变异管辖根 .WORKBUDDY\\hooks\\z.py → 拦（折叠不并拦截面）",
                 run(wp("C:\\Users\\u\\.WORKBUDDY\\hooks\\z.py"))[0] == 2)
            # 留痕放行（v0.16 宿主无关）：标记串与 MARKER_DIR 同形状，落点用**真宿主** os.path 拼，
            #   POSIX=tmp 下一个含反斜杠的字面文件名 / Windows=tmp\.cache\skill_gate\core.active；
            #   ⛔用组内 ntpath 拼盘符绝对路径（真机上会写到沙盒外，跨副本泄漏）。
            _mfull = _old_path.join(tmp, ".cache\\skill_gate\\core.active")
            os.makedirs(_old_path.dirname(_mfull), exist_ok=True)
            open(_mfull, "w").close()
            case("W6 [Win模拟] core.active 留痕后同路径 → 放（留痕通道跨端有效）",
                 run(wp("C:\\Users\\u\\MC\\脚本中心\\search_kb.py"))[0] == 0)
            # MUT2：hit_scope 退回旧 `startswith(pre + "/")` 判据 ⇒ W1 同形状必须翻绿
            # （证明 v0.13 拦截来自新判据而非恒真·反馈#11 主病灶的负例复现）
            _old_hit = globals()["hit_scope"]

            def _legacy_hit(p):
                ap = _resolve(p)
                if not ap: return None
                for prefix, domain in SCOPES:
                    pre = os.path.realpath(prefix)
                    if ap == pre or ap.startswith(pre + "/"):
                        return domain
                return None
            globals()["hit_scope"] = _legacy_hit
            w_mut = run(wp("C:\\Users\\u\\.workbuddy\\hooks\\x.py"))
            globals()["hit_scope"] = _old_hit
            case("MUT2 hit_scope 退回旧 startswith(pre+\"/\") 判据→W1 同形状翻绿（旧判据负例可复现·修复承重）",
                 w_mut[0] == 0)
            # ── v0.16 沙盒不外溢闸（真机 Windows 泄漏案根治·同字节两副本一绿一红）──
            # 病根：本组曾把 MARKER_DIR 写成宿主绝对路径 "C:\\Users\\u\\..."。POSIX 下它是 cwd 相对的
            #   字面名（困在沙盒里），真机 Windows 下它是真实盘路径 ⇒ 夹具种的 core.active 跨副本存活，
            #   下一份副本的 W3（core 域）读到留痕即放行＝判据翻空（CI run 50046373064 实锤 41/42）。
            # 闸：夹具生效中的留痕根解析后必须落在本轮 tmp 沙盒内（realpath 防软链伪装）。
            def _marker_in_sandbox(mdir):
                ap = _old_path.realpath(_old_path.join(os.getcwd(), mdir.replace("\\", "/")))
                root = _old_path.realpath(tmp)
                return ap == root or ap.startswith(root + _old_path.sep)
            case("W10 [v0.16] Win模拟组留痕根解析后仍在 tmp 沙盒内（不外溢·真机泄漏负例锚）",
                 _marker_in_sandbox(globals()["MARKER_DIR"]))
            case("MUT3 留痕根指到沙盒外→W10 同判据翻红（外溢检测有分辨力·非恒真）",
                 not _marker_in_sandbox(_old_path.dirname(tmp)))
        finally:
            os.path = _old_path
            os.chdir(_old_cwd)
            # Windows 组收口：SCOPES 恢复 POSIX 夹具集（后续 MUT 仍按 POSIX 形状做判据置真变异）
            SCOPES[:] = [(scopes[k], k) for k in ("growthbox", "skillforge",
                                                  "digitaltwin", "release", "workbuddy")]
            SCOPES.extend([(core_dirs[nm], "core") for nm in ("脚本中心", "记忆蓝图", "记忆规则")])
            globals()["MARKER_DIR"] = marker_dir
            globals()["PKG_ROOT"] = pkg_root
            globals()["PKG_HOLDER"] = os.path.join(pkg_root, ".package-lock", "holder")
            globals()["PKG_CLAIMED"] = os.path.join(marker_dir, "pkg_lock_claimed.json")
            globals()["EXEMPT_PATHS"] = tuple(
                p.replace(_MC.replace("\\", "/"), tmp.replace("\\", "/")) for p in EXEMPT_PATHS)
        # ── 变异自证（§3.9）：判据整路置真 ⇒ N1 同形状必须翻绿（绿来自判据非恒真）──
        _orig_mf = globals()["marker_fresh"]
        globals()["marker_fresh"] = lambda d: True
        _mut = run(wp(os.path.join(scopes["skillforge"], "mut.py")))[0] == 0
        globals()["marker_fresh"] = _orig_mf
        case("MUT marker_fresh 置真→N1 同形状翻绿（绿有分辨力）", _mut)
    finally:
        SCOPES[:] = real["SCOPES"]
        for k, v in real.items():
            globals()[k] = v
        _sh.rmtree(tmp, ignore_errors=True)
    print("自测结果: %d/%d 通过" % (ok, ok + bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    # v0.11（issue#7）：探针词接真实自测——旧分支体是 pass 空桩（恒 exit0 恒「通过」零断言），
    # 注释宣称的覆盖面必须与代码一致。--selftest（无连字·原探针词）与 --self-test 双拼写。
    if "--selftest" in sys.argv or "--self-test" in sys.argv:
        sys.exit(self_test())
    main()
