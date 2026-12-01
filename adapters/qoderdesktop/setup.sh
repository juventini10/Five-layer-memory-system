#!/usr/bin/env bash
# setup.sh — Qoder Desktop 端部署（rules 实体 + K2 恒驻核 + 系统模板 + skills 软链 + settings.json hooks 注册 + 自验证）
#
# ## 为什么本端要自己写注册面（hooks_registration: setup）
#   本端实挂命令体**带参数/带 env**（`--src qoderdesktop` / `--hook-protocol=json` / `KB_HOST=qoder` /
#   `CARD_GUARD_HOST=qoder` / `WORKBUDDY_CONFIG_DIR`），而安装器标准分支的 `_hook_command()` 只拼
#   「解释器 + 路径」，参数面唯一能带的是 env，且全包只有 2 件读 `DOENGLINGZ_SRC`
#   ⇒ 走标准分支装机时 `doenglingz_guard.py` 会按 `_SRC` 默认值 qodercn 回落 `~/.qoder-cn/settings.json`
#   ＝2026-09-09 用户定红线「签名串端」同型。根治在共享件补 env 支路（已登记工单件①续条），
#   ⛔不在本端 bash 里造第二套判端逻辑；过渡期由端 setup 单点写注册面（安装器 ③ 已跳过 ⇒ 仍单一写点·⛔双写）。
#
# ## 唯一数据源
#   要注册什么，只认 `adapters/qoderdesktop/capability.yaml` 的 `hooks_surface.delivered`
#   （event / script / src / loc / matcher / env / args 逐行消费）——
#   ⛔不在本文件里另抄一份 ENTRIES 名单（两份名单=双本账，必漂移；minimaxcode 的硬编码形态是反例）。
#
# ## 用法
#   bash setup.sh [记忆共享中心绝对路径]
#   沙盒测试: DOENGLINGZ_CONFIG_DIR=/tmp/qd HOME=/tmp/home bash setup.sh /tmp/mc
#   演练零写入: DRY=1 bash setup.sh  或  bash setup.sh --dry-run（双通道·安装器委派契约）
#
# ## 退出码（与安装器委派段 L3660 起同源语义）
#   0=端载体落好（或 dry） 1=真缺失/注册失败 2=rules 承载件缺（拒装残）
#   ⛔不用 3：安装器把 3 播报成「仅『extensions/patrol』注册待手动收尾」（取 hooks_mechanism 静态默认值），
#     本端钩子走 settings.json 且注册正是本脚本干的活——那等于把一句失败换成一句假话。
set -uo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
PKG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
AD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CAP="$AD_DIR/capability.yaml"
# 隔离链口径（2026-11-01 全端统一）：安装器委派时唯一透传 DOENGLINGZ_CONFIG_DIR（=本端配置根，
#   隔离装时被 --cfg-root 覆盖）⇒ 它以它为首优先级，自有变量只作用户直跑时的覆盖位。
QD_HOME="${DOENGLINGZ_CONFIG_DIR:-${QODER_DESKTOP_HOME:-$HOME/.qoder}}"
DRY="${DRY:-0}"
PY="${PYTHON:-python3}"
FAIL=0        # 前置步骤显形过的红项（打包缺陷/判据失效）——[7/7] 必须消费，⛔不留在"喊过红却 rc=0"
PEND_FAIL=0   # 渲染件占位符计数判据自身崩溃（不当「干净」用）

_MC_ARG=""; RELINK="${RELINK:-0}"
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --relink-skills) RELINK=1 ;;
    *) _MC_ARG="$a" ;;
  esac
done
[ "$DRY" = "1" ] && echo -e "${CYAN}[dry-run] 演练模式：展示将做什么，⛔ 一个字节都不写。真装请去掉 --dry-run/DRY 重跑。${NC}"

# ── 记忆中心定位：参数 › 环境变量 › 探测（⛔ 不写死任何作者目录名）──
_buluotuo_mc() {
  if [[ -n "${BULUOTUO_MEMORY_CENTER:-}" ]]; then printf '%s' "$BULUOTUO_MEMORY_CENTER"; return; fi
  local d
  for d in "$HOME"/*/.hermes/doenglingz "$HOME"/*/.workbuddy/doenglingz "$HOME"/.workbuddy/doenglingz; do
    if [[ -f "$d/runtime_paths.json" ]]; then
      "$PY" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('archive_root',''))" "$d/runtime_paths.json" 2>/dev/null
      return
    fi
  done
  for d in "$HOME"/*/; do
    [[ -d "${d}开发工具" || -d "${d}脚本中心" || -d "${d}记忆规则" ]] || continue
    printf '%s' "${d%/}"; return
  done
  printf '%s' ""
}
MC="${_MC_ARG:-${MEMORY_CENTER:-$(_buluotuo_mc)}}"

say() { printf '%s\n' "$*"; }
run() { if [ "$DRY" = "1" ]; then say "  [dry] $*"; else "$@"; fi }

# ── safe_link <link> <src>：⛔绝不覆盖用户实体文件；软链才修正指向；失效软链（源在）重建 ──
safe_link() {
  local link="$1" src="$2" nm; nm="$(basename "$link")"
  if [ -L "$link" ]; then
    if [ -e "$link" ]; then
      if [ "$(readlink "$link")" = "$src" ]; then echo -e "  ${GREEN}[=] ${nm}（已正确）${NC}"
      else ln -sfn "$src" "$link"; echo -e "  ${GREEN}[OK] ${nm}（更新指向）${NC}"; fi
    elif [ -e "$src" ]; then
      ln -sfn "$src" "$link"; echo -e "  ${GREEN}[OK] ${nm}（修复失效软链）${NC}"
    else
      echo -e "  ${YELLOW}[skip] ${nm}（失效软链且源缺失）${NC}"
    fi
  elif [ -e "$link" ]; then
    echo -e "  ${YELLOW}[keep] ${nm} 已是实体文件，未覆盖（本机真身优先）${NC}"
  elif [ -e "$src" ]; then
    ln -s "$src" "$link"; echo -e "  ${GREEN}[OK] ${nm}${NC}"
  else
    echo -e "  ${YELLOW}[skip] ${nm}（源缺失）${NC}"
  fi
}

# ── render_entity <src> <dst>：占位渲染 → tmp+mv 原子写；已存在实体不覆盖；本包旧软链升级为实体 ──
#   本端 rules 语义 =「目录内全件常驻」（⛔不是 alwaysApply 门）⇒ 落进 rules/ 即每轮注入，
#   形态必须是端专属**实体**（2026-11-06 用户定「我们这端要有自己的独立核心文件」·断共享软链）。
render_entity() {
  local src="$1" dst="$2" nm tgt pend
  nm="$(basename "$dst")"
  if [ -L "$dst" ]; then
    tgt="$(readlink "$dst")"
    case "$tgt" in
      "$AD_DIR/rules/$nm"|*adapters/qoderdesktop/rules/"$nm"|*"/记忆规则/共享核心/$nm") rm -f "$dst" ;;
      *) echo -e "  ${YELLOW}[keep] $nm 为用户自建软链($tgt)，不动${NC}"; return ;;
    esac
  elif [ -e "$dst" ]; then
    echo -e "  ${YELLOW}[keep] $nm 已是实体文件，未覆盖（本机真身优先）${NC}"; return
  fi
  "$PY" - "$src" "$dst" "$MC" <<'PY'
import sys, pathlib
src, dst, mc = sys.argv[1], sys.argv[2], sys.argv[3]
t = pathlib.Path(src).read_text(encoding="utf-8")
t = t.replace("[记忆共享中心]", mc.rstrip("/")).replace("{记忆共享中心}", mc.rstrip("/"))
pathlib.Path(dst).write_text(t, encoding="utf-8")
PY
  pend="$("$PY" -c "import re,sys,pathlib
t = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace')
print(len([x for x in re.findall(r'\{[^{}]+\}', t) if '记忆共享中心' not in x]))" "$dst")"; pend_rc=$?
  # ⛔不写 `|| echo 0`：判据自身崩时把它当"0 个占位符=渲染干净"=假绿仪器同族
  if [ "$pend_rc" -ne 0 ]; then echo -e "${RED}  [X] ${nm} 占位符计数失败（rc=${pend_rc}·判据失效，不当「干净」用）${NC}"; PEND_FAIL=$((PEND_FAIL+1)); return; fi
  if [ "$pend" -gt 0 ] 2>/dev/null; then
    # ✅边界已收口（2026-12-01 工单件②根治·原 2026-11-13 自逮虚报后改准的如实边界）：
    #   synthesis_assert v1.1 起支持 `--platform <端ID>`，平台侧落点改读
    #   `adapters/<端>/capability.yaml: system_file_paths`（解析复用安装器 system_file_targets）
    #   ⇒ 本端 `rules/core-*.md` **已进入判据A/B 覆盖面**，占位符清零有机械追。
    #   历史：此前三行写的是「不覆盖本端落点」，那是当时的实情，现由工单件②关闭。
    echo -e "  ${YELLOW}[待填] ${nm} 含 ${pend} 个答题占位符（{称呼}等·须由端 AI 按问卷答案填入·当前为模板原始形态·机械追＝synthesis_assert --platform qoderdesktop 判据B）${NC}"
  fi
  echo -e "  ${GREEN}[OK] ${nm} 渲染落位（实体）${NC}"
}

echo -e "${CYAN}=== Qoder Desktop 端部署（rules 实体 / K2 恒驻核 / 系统模板 / skills / hooks 注册） ===${NC}"
say "    配置根: $QD_HOME$( [ "$DRY" = "1" ] && echo '  (dry-run·零写入)' )"

# ── [1/7] 记忆中心指纹检测（三态：非布洛陀目录=硬拒 / 装机中途=⏳继续 / 装完仍缺=判红）──
#   绑过程证据而非放宽阈值——安装器在部署公共资产**之前**就首次委派本脚本（条文13扩展），
#   全新用户此刻 CORE.md/技能配置 还没长出来，按"缺=红"必假红并把用户推向真机复核（C12 同族病）。
BLT_EMPTY_MC=0
if [ "${BLT_INSTALL_CHAIN:-}" = "1" ] && { [ ! -d "$MC" ] || [ -z "$(ls -A "$MC" 2>/dev/null)" ]; }; then
  BLT_EMPTY_MC=1
  echo -e "${YELLOW}[⏳] 记忆中心尚未成型: ${MC:-<未创建>}（装机链内·step1/3/5 稍后创建·本行≠失败）${NC}"
elif [ ! -d "$MC" ] || { [ ! -d "$MC/.install" ] && [ ! -f "$MC/核心层/CORE.md" ]; }; then
  echo -e "${RED}[X] 记忆中心不存在或非布洛陀指纹: ${MC:-<未找到>}${NC}"
  if [ "${BLT_INSTALL_CHAIN:-}" = "1" ]; then
    echo -e "    目录非空却没有布洛陀指纹——可能指到了他端资产或无关目录，请确认路径；确要新建请传空目录。"
  else
    echo -e "    请先完成布洛陀五层记忆系统安装，再跑本脚本（或显式传记忆中心绝对路径）。"
  fi
  exit 1
fi
MID_L1=$BLT_EMPTY_MC
if [ ! -s "$MC/核心层/CORE.md" ] && [ ! -f "$MC/.install/step5-done.md" ]; then MID_L1=1; fi
FP_FAIL=0
fp_file() { # <相对路径> <层说明> [关键词]
  local f="$MC/$1" kw="${3:-}"
  if [ "$MID_L1" = 1 ]; then echo -e "${YELLOW}  [⏳] $2: $1（step5 未完成·装机中途态，终验交给 step7 verify.sh）${NC}"; return; fi
  if [ ! -s "$f" ]; then echo -e "${RED}  [缺] $2: $1${NC}"; FP_FAIL=$((FP_FAIL+1)); return; fi
  if [ -n "$kw" ] && ! grep -q "$kw" "$f"; then echo -e "${RED}  [疑] $2: $1（无\"$kw\"）${NC}"; FP_FAIL=$((FP_FAIL+1)); return; fi
  echo -e "${GREEN}  [OK] $2${NC}"
}
fp_file "核心层/CORE.md" "L1核心层"
fp_file "记忆规则/用户基本规则-铁律版.md" "行为规则" "铁律"
FP_SK=0
for s in awaken-memory-system clock-loop daily-buddy good-good-study growth-box meta-aletheia shall-we-talk sucair system-logger triwich; do
  [ -f "$MC/技能配置/$s/SKILL.md" ] && FP_SK=$((FP_SK+1))
done
MID_SK=0
if [ "$FP_SK" -lt 8 ] && [ ! -f "$MC/.install/step6-done.md" ]; then MID_SK=1; fi
if [ "$FP_SK" -ge 8 ]; then echo -e "${GREEN}  [OK] 记忆Skill: $FP_SK/10${NC}"
elif [ "$MID_SK" = 1 ]; then echo -e "${YELLOW}  [⏳] 记忆Skill: $FP_SK/10（step6 未完成·装机中途态）${NC}"
else echo -e "${RED}  [缺] 记忆Skill仅 $FP_SK/10（step6-done 已写仍缺=真缺失·期望>=8）${NC}"; FP_FAIL=$((FP_FAIL+1)); fi
if [ "$FP_FAIL" -gt 0 ]; then echo -e "${RED}[X] $MC 不是完整的布洛陀五层记忆系统（$FP_FAIL 项指纹缺失）${NC}"; exit 1; fi
if [ "$MID_L1" = 1 ] || [ "$MID_SK" = 1 ]; then
  echo -e "${YELLOW}[1/7] 记忆中心指纹：中途态放行（L1=$([ "$MID_L1" = 1 ] && echo "⏳" || echo "✅")／Skill=$([ "$MID_SK" = 1 ] && echo "⏳" || echo "✅")）——端件继续落盘；⛔本行≠已装完，完整性由 step7 verify.sh 终审${NC}"
else
  echo -e "${GREEN}[1/7] 记忆中心指纹通过: $MC${NC}"
fi

# ── [2/7] rules/ 落位：核心四件=模板渲染实体 + 记忆数据三件=软链（两种形态分治）──
echo -e "${YELLOW}[2/7] rules/ 落位（核心四件实体 + 记忆数据软链）...${NC}"
run mkdir -p "$QD_HOME/rules"
_R_FAIL=0
for r in core-identity.md core-soul.md core-user.md execution-guidelines.md; do
  src="$AD_DIR/rules/$r"
  if [ ! -f "$src" ]; then echo -e "${RED}  [X] 包内模板件缺失: $r${NC}"; _R_FAIL=$((_R_FAIL+1)); continue; fi
  if [ "$DRY" = "1" ]; then say "  [dry] 模板渲染 $r → $QD_HOME/rules/${r}（实体落盘）"; else render_entity "$src" "$QD_HOME/rules/$r"; fi
done
if [ "$DRY" = "1" ]; then
  say "  [dry] 软链 动态状态快照.md / 问卷答案汇总.md / 题目库.md ← 记忆中心对应层"
else
  [ -f "$MC/情境层/动态状态快照.md" ] && safe_link "$QD_HOME/rules/动态状态快照.md" "$MC/情境层/动态状态快照.md"
  [ -f "$MC/记忆规则/问卷答案汇总.md" ] && safe_link "$QD_HOME/rules/问卷答案汇总.md" "$MC/记忆规则/问卷答案汇总.md"
  [ -f "$MC/记忆规则/题目库.md" ] && safe_link "$QD_HOME/rules/题目库.md" "$MC/记忆规则/题目库.md"
fi
# cross-end-guard.md 由安装器 install_end_rules() 投影到 <配置根>/rules/（单点写·⛔本脚本不重复搬=防双本账）
if [ "$_R_FAIL" -gt 0 ]; then echo -e "${RED}[2/7] rules 承载件缺 $_R_FAIL 件——⛔ 拒绝装残${NC}"; exit 2; fi
# 体积显形（本端 rules 全件常驻 ⇒ 每多一件都直接进每轮上下文；⛔不阻断，只让代价可见）
if [ "$DRY" != "1" ]; then
  "$PY" - "$QD_HOME/rules" <<'PY'
import sys, pathlib, glob
d = pathlib.Path(sys.argv[1]); fs = sorted(d.glob("*.md"))
tot = sum(len(p.read_bytes().decode("utf-8", errors="replace").encode("utf-8")) for p in fs)
raw = sum(p.stat().st_size for p in fs)
warn = tot >= 95_000
print("%s  rules/*.md 常驻总体积：decode 口径 %d B / 字节口径 %d B / %d 件%s" % (
    "⚠️" if warn else "   ", tot, raw, len(fs),
    "（≥95k·逼近注入上限，新增前先瘦身，优先动态快照）" if warn else "（本端语义=目录内全件常驻，⛔不是 alwaysApply 门）"))
PY
fi
echo -e "${GREEN}[2/7] rules 落位完成${NC}"

# ── [3/7] 数字分身 K2 恒驻核（单一真源=生成器产物·⛔包内不带静态核·⛔不手抄）──
SLICES="$MC/数字分身/K2切片蒸馏/slices"
CORE_HEADER="$AD_DIR/templates/doenglingz-core-header.md"
DT_CORE="$QD_HOME/rules/doenglingz-core.md"
echo -e "${YELLOW}[3/7] 数字分身恒驻核 → $DT_CORE${NC}"
if [ -e "$DT_CORE" ]; then
  echo -e "  ${YELLOW}[keep] doenglingz-core.md 已存在（本机真身/私人版优先·重生成请跑 k2_slice_generator 后替换）${NC}"
elif [ -f "$SLICES/core_slice.md" ] && [ -f "$SLICES/L6_反向约束.md" ]; then
  if [ "$DRY" = "1" ]; then
    say "  [dry] 从 K2 slices 组装 doenglingz-core.md（本端头模板 + core_slice + L6）"
  elif [ ! -f "$CORE_HEADER" ]; then
    echo -e "  ${RED}❌ 缺恒驻核头模板: ${CORE_HEADER}（打包缺陷·⛔不落无头核）${NC}"; FAIL=$((FAIL+1))
  else
    SLICE_HASH="（见 slices/manifest.json）"
    if [ -f "$SLICES/manifest.json" ]; then
      SLICE_HASH="$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('src_hash',''))" "$SLICES/manifest.json" 2>/dev/null)"
      [ -n "$SLICE_HASH" ] || SLICE_HASH="（manifest 读取失败）"
    fi
    { cat "$CORE_HEADER"; cat "$SLICES/core_slice.md"; printf '\n\n'; cat "$SLICES/L6_反向约束.md"; printf '\n'; } > "$DT_CORE.tmp.$$"
    sed "s@__SLICE_HASH__@${SLICE_HASH}@g" "$DT_CORE.tmp.$$" > "$DT_CORE"
    rm -f "$DT_CORE.tmp.$$"
    "$PY" - "$DT_CORE" "$MC" <<'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1]); mc = sys.argv[2].rstrip("/")
p.write_text(p.read_text(encoding="utf-8").replace("[记忆共享中心]", mc).replace("{记忆共享中心}", mc), encoding="utf-8")
PY
    echo -e "  ${GREEN}[OK] 组装落盘（头模板 + core_slice + L6·hash=${SLICE_HASH}）${NC}"
  fi
else
  echo -e "  ${YELLOW}[⏳] K2 切片未生成——⛔不落空壳。生成后重跑本脚本即可（幂等）：$PY \"$MC/数字分身/k2-slice-generator/k2_slice_generator.py\"${NC}"
fi

# ── [4/7] AGENTS.md（导航仪）/ MEMORY.md（经验积累器·memory_root）落盘──
echo -e "${YELLOW}[4/7] AGENTS.md / MEMORY.md 落盘...${NC}"
for t in AGENTS.md MEMORY.md; do
  src="$AD_DIR/templates/$t"; dst="$QD_HOME/$t"
  if [ ! -f "$src" ]; then echo -e "${RED}  [X] 包内模板缺失: $t${NC}"; FAIL=$((FAIL+1)); continue; fi
  if [ "$DRY" = "1" ]; then
    if [ -e "$dst" ]; then say "  [dry] $t 已存在·将跳过（不覆盖）"; else say "  [dry] 落盘 ${t}（占位符替换后）"; fi
    continue
  fi
  if [ -e "$dst" ]; then
    echo -e "  ${YELLOW}[keep] $t 已存在，未覆盖（如需更新请手动比对 templates/${t}）${NC}"
  else
    mkdir -p "$QD_HOME"
    "$PY" - "$src" "$dst" "$MC" <<'PY'
import sys, pathlib
src, dst, mc = sys.argv[1], sys.argv[2], sys.argv[3]
pathlib.Path(dst).write_text(
    pathlib.Path(src).read_text(encoding="utf-8").replace("[记忆共享中心]", mc.rstrip("/")).replace("{记忆共享中心}", mc.rstrip("/")),
    encoding="utf-8")
PY
    echo -e "  ${GREEN}[OK] 装 $t${NC}"
  fi
done

# ── [5/7] skills/ 软链（10 个=布洛陀全平台包发布口径·权威源=记忆中心/技能配置）──
echo -e "${YELLOW}[5/7] 记忆系统 Skills 软链...${NC}"
run mkdir -p "$QD_HOME/skills"
SK=0
if [ "$DRY" = "1" ]; then
  say "  [dry] 软链 10 个记忆 Skill → $QD_HOME/skills/（计数以真跑为准）"
else
  for s in awaken-memory-system clock-loop daily-buddy good-good-study growth-box meta-aletheia shall-we-talk sucair system-logger triwich; do
    src="$MC/技能配置/$s"
    [ -f "$src/SKILL.md" ] && { safe_link "$QD_HOME/skills/$s" "$src"; SK=$((SK+1)); }
  done
fi
if [ "$DRY" = "1" ]; then
  echo -e "${GREEN}[5/7] skills 软链: （dry·零写入，计数只在真跑成立）${NC}"
else
  echo -e "${GREEN}[5/7] skills 软链: $SK/10${NC}"
fi
if [ "$RELINK" = "1" ] && [ "$DRY" != "1" ] && [ "$SK" -lt 10 ]; then
  echo -e "${RED}[5/7·relink] Skill 落位后复链仍 $SK/10 不足——⛔ rc=0 收场（时序倒置判红）${NC}"; exit 1
fi
if [ "$RELINK" != "1" ] && [ "$DRY" != "1" ] && [ "$SK" -lt 10 ]; then
  echo -e "  ${YELLOW}[i] 软链 $SK/10：若记忆中心处装机中途态，先跑 install_scripts.py --deploy-skills（④落位），再以 --relink-skills 复链巡检${NC}"
fi

# ── [6/7] settings.json hooks 注册（本端唯一写点·名单/env/args 全取 capability.yaml）──
echo -e "${YELLOW}[6/7] hooks 注册 → $QD_HOME/settings.json${NC}"
REG="$AD_DIR/hooks/register_hooks.py"
if [ ! -f "$REG" ]; then echo -e "${RED}[X] 缺端注册器 ${REG}（打包缺陷·⛔不落未注册端）${NC}"; exit 2; fi
if [ "$DRY" = "1" ]; then
  "$PY" -B "$REG" "$PKG_DIR" "$QD_HOME" "$MC" "$CAP" plan || exit 1
else
  "$PY" -B "$REG" "$PKG_DIR" "$QD_HOME" "$MC" "$CAP" apply || exit 1
fi

# ── [7/7] 自验证（装完必验·恒真判据免疫）──
echo -e "${YELLOW}[7/7] 自验证...${NC}"
if [ "$DRY" = "1" ]; then
  say "  [dry] 将验证: rules 四件为实体 · AGENTS.md/MEMORY.md 在位 · skills 计数 · hooks 声明条目可达"
  echo -e "${CYAN}=== [dry] 演练结束（零写入）——以上为计划，未证明任何落盘事实 ===${NC}"
  exit 0
fi
V_FAIL=0
# 消费前置红项：FAIL/PEND_FAIL 在 [2/7]-[4/7] 显形过却从不参与退出判定=「喊过红仍 rc=0」假绿通道
if [ "$FAIL" -gt 0 ] || [ "$PEND_FAIL" -gt 0 ]; then
  echo -e "${RED}  [X] 前置步骤遗留红项：打包缺陷 $FAIL · 判据失效 $PEND_FAIL${NC}"
  V_FAIL=$((V_FAIL + FAIL + PEND_FAIL))
fi
for r in core-identity.md core-soul.md core-user.md execution-guidelines.md; do
  if [ -L "$QD_HOME/rules/$r" ] || [ ! -f "$QD_HOME/rules/$r" ]; then
    echo -e "${RED}  [X] rules/$r 非实体文件（缺失或软链残留）${NC}"; V_FAIL=$((V_FAIL+1))
  fi
done
[ -e "$QD_HOME/AGENTS.md" ] || { echo -e "${RED}  [X] AGENTS.md 缺失${NC}"; V_FAIL=$((V_FAIL+1)); }
[ -e "$QD_HOME/MEMORY.md" ] || { echo -e "${RED}  [X] MEMORY.md 缺失（memory_root·经验积累器）${NC}"; V_FAIL=$((V_FAIL+1)); }
[ -f "$QD_HOME/rules/doenglingz-core.md" ] || echo -e "  ${YELLOW}[⏳] rules/doenglingz-core.md 未生成（K2 切片缺失·非本步失败）${NC}"
# hooks 读回验证：以声明面为期望集，逐行在注册面 grep 到 basename 才算数（⛔不拿"脚本跑完了"当"每步都成"）
HB="$("$PY" -B "$REG" "$PKG_DIR" "$QD_HOME" "$MC" "$CAP" check)"; HB_RC=$?
if [ "$HB_RC" -ne 0 ]; then echo -e "${RED}  [X] hooks 读回验证未过${NC}"; V_FAIL=$((V_FAIL+1)); fi
say "  $HB"
if [ "$V_FAIL" -gt 0 ]; then
  echo -e "${RED}=== [X] 自验证 $V_FAIL 项未过——⛔ 不可视为安装成功 ===${NC}"; exit 1
fi
if [ "$MID_L1" = 1 ] || [ "$MID_SK" = 1 ]; then
  echo -e "${YELLOW}=== [⏳] Qoder Desktop 端载体已落盘（rules 实体／AGENTS／MEMORY／skills／hooks），记忆中心仍处装机中途态 ===${NC}"
  echo -e "  待办：装完 step5/step6 后跑 step7 的 verify.sh 做完整性终审（本脚本不替它判装完）。"
else
  echo -e "${GREEN}=== [OK] Qoder Desktop 端部署完成·自验证通过 ===${NC}"
fi
echo -e "  生效验证：新开 Qoder Desktop 会话问「你是谁」→ 应自报 Qoder Desktop 🖥️ 并带署名规范。"
echo -e "  注：settings.json hooks 由本脚本单点注册（安装器 ③ 按 hooks_registration=setup 跳过·防双写）；改动后需重启客户端生效。"
exit 0
