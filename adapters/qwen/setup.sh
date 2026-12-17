#!/usr/bin/env bash
# setup.sh — Qwen Work 端部署（awareness 四件实体 + K2 恒驻核标记对区 + skills 软链 + settings.json hooks 注册 + 自验证）
#
# ## 为什么本端要自己写注册面（hooks_registration: setup）
#   本端实挂命令体**带 env + 参数**（`DOENGLINGZ_CONFIG_DIR` / `WORKBUDDY_CONFIG_DIR` /
#   `--src qwenwork` / `--profile qwenwork` / `--hook-protocol=text`），而安装器标准分支的
#   `_hook_command()` 只拼「解释器 + 路径」，参数面唯一能带的是 env。
#   实测 `doenglingz_guard.py` / `tsl_closeout_guard.py` / `tsl_tree_hook.py` / `route_audit.py`
#   的 `_SRC` 缺省回落他端 ⇒ 走标准分支装机 = 分身台账/W1 水位线端归属落他端
#   ＝2026-09-09 用户定红线「签名串端」同型。根治在共享件补 env 支路（工单件①续条），
#   ⛔不在本端 bash 里造第二套判端逻辑；过渡期由端 setup 单点写注册面（安装器 ③ 已跳过 ⇒
#   仍单一写点·⛔双写）。
#
# ## 唯一数据源
#   要注册什么，只认 `adapters/qwen/capability.yaml` 的 `hooks_surface.delivered`
#   （event / script / src / loc / matcher / env / args 逐行消费）——
#   ⛔不在本文件里另抄一份 ENTRIES 名单（两份名单=双本账，必漂移）。
#
# ## 本端注入面（⛔与 Qoder Desktop 不同，勿照抄其 rules/ 语义）
#   本端注入面 = `<config_root>/awareness/main/` 的**固定四个文件名**
#   （SOUL.md / AGENTS.md / MEMORY.md / USER.md）——宿主按名加载。
#   ⛔未取证宿主是否 glob 同目录其他 .md ⇒ 本脚本只写这四个固定名，不依赖 glob 语义。
#
# ## 用法
#   bash setup.sh [记忆共享中心绝对路径]
#   沙盒测试: DOENGLINGZ_CONFIG_DIR=/tmp/qwk HOME=/tmp/home bash setup.sh /tmp/mc
#   演练零写入: DRY=1 bash setup.sh  或  bash setup.sh --dry-run（双通道·安装器委派契约）
#
# ## 退出码（与安装器委派段同源语义）
#   0=端载体落好（或 dry） 1=真缺失/注册失败 2=承载件缺（拒装残）
#   ⛔不用 3：安装器把 3 播报成「仅『extensions/patrol』注册待手动收尾」（取 hooks_mechanism
#     静态默认值），本端钩子走 settings.json 且注册正是本脚本干的活——那等于把一句失败换成一
#     句假话。
set -uo pipefail

RED='\033[0.31m'; GREEN='\033[0.32m'; YELLOW='\033[1;33m'; CYAN='\033[0.36m'; NC='\033[0m'
AD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKG_DIR="$(cd "$AD_DIR/../.." && pwd)"
CAP="$AD_DIR/capability.yaml"
# 隔离链口径：安装器委派时唯一透传 DOENGLINGZ_CONFIG_DIR（=本端配置根，隔离装时被 --cfg-root
#   覆盖）⇒ 它以它为首优先级，自有变量只作用户直跑时的覆盖位。
QWK_HOME="${DOENGLINGZ_CONFIG_DIR:-${QWENWORK_HOME:-$HOME/.qwenworkcn}}"
AW_DIR="$QWK_HOME/awareness/main"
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

# ── render_entity <src> <dst>：占位渲染 → 原子写；已存在实体不覆盖（本机真身优先）──
#   ⛔不覆盖用户实体文件：本端 awareness 四件是宿主 memory 系统自管的承载件，
#   已存在即视为本机真身（换版请人工比对），⛔不做静默覆盖。
render_entity() {
  local src="$1" dst="$2" nm pend
  nm="$(basename "$dst")"
  if [ -L "$dst" ]; then
    echo -e "  ${YELLOW}[keep] $nm 为用户自建软链，不动${NC}"; return 0
  elif [ -e "$dst" ]; then
    echo -e "  ${YELLOW}[keep] $nm 已是实体文件，未覆盖（本机真身优先）${NC}"; return 0
  fi
  [ -f "$src" ] || { echo -e "  ${RED}[X] 包内模板件缺失: ${nm}（${src}）${NC}"; FAIL=$((FAIL+1)); return 1; }
  "$PY" - "$src" "$dst" "$MC" <<'PY'
import sys, pathlib
src, dst, mc = sys.argv[1], sys.argv[2], sys.argv[3]
t = pathlib.Path(src).read_text(encoding="utf-8")
t = t.replace("[记忆共享中心]", mc.rstrip("/")).replace("{记忆共享中心}", mc.rstrip("/"))
pathlib.Path(dst).parent.mkdir(parents=True, exist_ok=True)
pathlib.Path(dst).write_text(t, encoding="utf-8")
PY
  pend="$("$PY" -c "import re,sys,pathlib
t = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace')
print(len([x for x in re.findall(r'\{[^{}]+\}', t) if '记忆共享中心' not in x]))" "$dst" 2>/dev/null)"; pend_rc=$?
  # ⛔不写 `|| echo 0`：判据自身崩时把它当"0 个占位符=渲染干净"=假绿仪器同族
  if [ "$pend_rc" -ne 0 ]; then echo -e "  ${RED}  [X] ${nm} 占位符计数失败（rc=${pend_rc}·判据失效，不当「干净」用）${NC}"; PEND_FAIL=$((PEND_FAIL+1)); return; fi
  if [ "${pend:-0}" -gt 0 ] 2>/dev/null; then
    echo -e "  ${YELLOW}[待填] ${nm} 含 ${pend} 个答题占位符（{称呼}等·须由端 AI 按问卷答案填入·当前为模板原始形态）${NC}"
  fi
  echo -e "  ${GREEN}[OK] ${nm} 渲染落位（实体）${NC}"
}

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

echo -e "${CYAN}=== Qwen Work 端部署（awareness 四件实体 / K2 恒驻核标记对区 / skills 软链 / settings.json hooks 注册） ===${NC}"
say "    配置根: $QWK_HOME$( [ "$DRY" = "1" ] && echo '  (dry-run·零写入)' )"

# ── [1/7] 记忆中心指纹检测（三态：非布洛陀目录=硬拒 / 装机中途=⏳继续 / 装完仍缺=判红）──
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
MID_L1=0
if [ ! -s "$MC/核心层/CORE.md" ] && [ ! -f "$MC/.install/step5-done.md" ]; then MID_L1=1; fi
FP_FAIL=0
fp_file() {  # <相对路径> <层说明> [关键词]
  local f="$MC/$1" kw="${3:-}"
  if [ "$MID_L1" = 1 ]; then echo -e "${YELLOW}  [⏳] $2: $1（step5 未完成·装机中途态，终验交给安装器 verify）${NC}"; return; fi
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
  echo -e "${YELLOW}[1/7] 记忆中心指纹：中途态放行——端件继续落盘；⛔本行≠已装完，完整性由安装器 verify 终审${NC}"
else
  echo -e "${GREEN}[1/7] 记忆中心指纹通过: $MC${NC}"
fi

# ── [2/7] awareness 三件渲染落位（SOUL / USER / MEMORY）──
echo -e "${YELLOW}[2/7] awareness/main/ 三件落位（实体渲染）...${NC}"
if [ "$DRY" = "1" ]; then
  say "  [dry] 渲染 SOUL.md / USER.md / MEMORY.md → $AW_DIR"
else
  mkdir -p "$AW_DIR"
  render_entity "$AD_DIR/rules/core-soul.md"   "$AW_DIR/SOUL.md"
  render_entity "$AD_DIR/rules/core-user.md"   "$AW_DIR/USER.md"
  render_entity "$AD_DIR/rules/core-memory.md" "$AW_DIR/MEMORY.md"
fi
# 体积显形（本端 awareness 四件常驻 ⇒ 每多一件都直接进每轮上下文；⛔不阻断，只让代价可见）
if [ "$DRY" != "1" ]; then
  "$PY" - "$AW_DIR" <<'PY'
import sys, pathlib
d = pathlib.Path(sys.argv[1]); fs = [p for p in sorted(d.glob("*.md")) if not p.name.startswith(".")]
tot = sum(len(p.read_bytes().decode("utf-8", errors="replace").encode("utf-8")) for p in fs)
raw = sum(p.stat().st_size for p in fs)
print("%s  awareness/main/*.md 常驻总体积：decode 口径 %d B / 字节口径 %d B / %d 件%s" % (
    "⚠️" if tot >= 95_000 else "   ", tot, raw, len(fs),
    "（≥95k·逼近注入上限，新增前先瘦身，优先动态快照）" if tot >= 95_000 else "（本端语义=固定四文件名常驻·⛔不是目录全件常驻）"))
PY
fi
echo -e "${GREEN}[2/7] awareness 三件落位完成${NC}"

# ── [3/7] K2 恒驻核标记对区（AGENTS.md 渲染 + core_slice/L6 注入标记对）──
#   ⛔包内不带静态分身核：内容来自 <MC>/数字分身/K2切片蒸馏/slices/（生成器产物·单一真源）。
#   ⛔与作者态 doenglingz_slice_watch.py 的 deploy_marked 同构：同一标记对文本 ⇒ 两边幂等互替。
SLICES="$MC/数字分身/K2切片蒸馏/slices"
AGENTS_SRC="$AD_DIR/templates/AGENTS.md"
AGENTS_DST="$AW_DIR/AGENTS.md"
CORE_START='<!-- K2 core_slice 开始'
CORE_END='<!-- K2 core_slice 结束 -->'
L6_START='<!-- L6 反向约束 开始'
L6_END='<!-- L6 反向约束 结束 -->'
echo -e "${YELLOW}[3/7] K2 恒驻核标记对区 → $AGENTS_DST${NC}"
SLICE_HASH="（slices/manifest.json 未在位）"
if [ -f "$SLICES/manifest.json" ]; then
  SLICE_HASH="$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('src_hash',''))" "$SLICES/manifest.json" 2>/dev/null)"
  [ -n "$SLICE_HASH" ] || SLICE_HASH="（manifest 读取失败）"
fi
if [ "$DRY" = "1" ]; then
  say "  [dry] 组装 AGENTS.md（模板 + __SLICE_HASH__ 替换 + 标记对区注入 core_slice/L6）"
else
  if [ ! -f "$AGENTS_SRC" ]; then
    echo -e "  ${RED}[X] 包内模板缺失: $AGENTS_SRC${NC}"; FAIL=$((FAIL+1))
  else
    "$PY" - "$AGENTS_SRC" "$AGENTS_DST" "$MC" "$SLICES" "$SLICE_HASH" \
           "$CORE_START" "$CORE_END" "$L6_START" "$L6_END" <<'PY'
import sys, pathlib
src, dst, mc, slices, sh = sys.argv[1:6]
core_s, core_e, l6_s, l6_e = sys.argv[6:10]
dst_p = pathlib.Path(dst)
exists = dst_p.is_file()

# ① 底稿：已存在 → 用本机真身（⛔不覆盖用户内容）；不存在 → 模板渲染
if exists:
    t = dst_p.read_text(encoding="utf-8")
else:
    t = pathlib.Path(src).read_text(encoding="utf-8")
    t = t.replace("[记忆共享中心]", mc.rstrip("/")).replace("{记忆共享中心}", mc.rstrip("/"))
    t = t.replace("__SLICE_HASH__", sh)


def _inject(text, start_pfx, end_lit, payload):
    """在 start 标记行后 / end 标记行前 注入 payload（幂等：内容一致不动）。"""
    lines = text.split("\n")
    si = ei = None
    for i, ln in enumerate(lines):
        if si is None and ln.startswith(start_pfx):
            si = i
        if ln.startswith(end_lit):
            ei = i
    if si is None or ei is None or ei <= si:
        return text, False
    cur = "\n".join(lines[si + 1:ei])
    if cur.strip() == payload.strip():
        return text, True
    new = lines[:si + 1] + payload.split("\n") + lines[ei:]
    return "\n".join(new), True


PENDING = "⏳ 待生成：{name} 未生成——跑 k2_slice_generator.py 后重跑本脚本即自动填充（⛔本段刻意留空·⛔禁手抄）"

ok = True
pending = []
for name, s_pfx, e_lit in (("core_slice.md", core_s, core_e), ("L6_反向约束.md", l6_s, l6_e)):
    p = pathlib.Path(slices) / name
    body = p.read_text(encoding="utf-8") if p.is_file() else ""
    if not body.strip():
        # ⛔不落空壳恒驻核：新建时写「明确待生成」占位（⛔不是空壳·⛔不谎称已含恒驻核）；
        #   已存在时⛔不动真身（⛔不拿占位覆盖已有真实切片内容）。
        if exists:
            pending.append(name)
            continue
        ph = PENDING.replace("{name}", name)
        t, done = _inject(t, s_pfx, e_lit, ph)
        if not done:
            print("  [X] 标记对结构异常（%s 标记对缺失）——⛔不落半成品" % name)
            ok = False
        pending.append(name)
        continue
    t, done = _inject(t, s_pfx, e_lit, body)
    if not done:
        print("  [X] 标记对结构异常（%s 标记对缺失）——⛔不落半成品" % name)
        ok = False
if ok:
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    if exists:
        cur = dst_p.read_text(encoding="utf-8")
        if cur != t:
            dst_p.write_text(t, encoding="utf-8")
            print("  [OK] AGENTS.md 已存在·仅补恒驻核标记对区（⛔其余内容不覆盖·hash=%s）" % sh)
        else:
            print("  [keep] AGENTS.md 已存在且恒驻核区已最新（⛔不覆盖）")
    else:
        dst_p.write_text(t, encoding="utf-8")
        print("  [OK] AGENTS.md 落位（模板 + 恒驻核标记对区·hash=%s）" % sh)
    if pending:
        print("  [⏳] 恒驻核待生成：%s（⛔不落空壳恒驻核·生成器产出后重跑本脚本即填充）" % "、".join(pending))
PY
  fi
fi
echo -e "${GREEN}[3/7] K2 恒驻核标记对区处理完成${NC}"

# ── [4/7] skills 软链（记忆中心 技能配置/ → 本端 skills/）──
echo -e "${YELLOW}[4/7] skills 软链...${NC}"
if [ "$DRY" = "1" ]; then
  say "  [dry] 软链 $MC/技能配置/* → $QWK_HOME/skills/"
else
  mkdir -p "$QWK_HOME/skills"
  SK_N=0
  for sd in "$MC/技能配置"/*/; do
    [ -d "$sd" ] || continue
    nm="$(basename "$sd")"
    [ -f "$sd/SKILL.md" ] || continue
    safe_link "$QWK_HOME/skills/$nm" "${sd%/}"
    SK_N=$((SK_N+1))
  done
  echo -e "  ${GREEN}[OK] skills 软链处理 ${SK_N} 件（⛔实体文件优先·不覆盖用户自建实体）${NC}"
fi

# ── [5/7] hooks 注册面单点写（settings.json）——名单唯一数据源 = capability.yaml ──
echo -e "${YELLOW}[5/7] settings.json hooks 注册面单点写...${NC}"
REG="$AD_DIR/hooks/register_hooks.py"
if [ ! -f "$REG" ]; then
  echo -e "  ${RED}[X] 包内注册件缺失: $REG${NC}"; FAIL=$((FAIL+1))
else
  if [ "$DRY" = "1" ]; then
    "$PY" "$REG" "$PKG_DIR" "$QWK_HOME" "$MC" "$CAP" plan
  else
    "$PY" "$REG" "$PKG_DIR" "$QWK_HOME" "$MC" "$CAP" apply || FAIL=$((FAIL+1))
  fi
fi

# ── [6/7] 端自验证（注册面读回 + awareness 四件在位 + 标记对在位）──
echo -e "${YELLOW}[6/7] 端自验证...${NC}"
if [ "$DRY" = "1" ]; then
  say "  [dry] 读回验：settings.json 逐件 + awareness 四件 + K2 标记对"
else
  "$PY" "$REG" "$PKG_DIR" "$QWK_HOME" "$MC" "$CAP" check || FAIL=$((FAIL+1))
  for f in SOUL.md AGENTS.md USER.md MEMORY.md; do
    if [ -s "$AW_DIR/$f" ]; then echo -e "  ${GREEN}[OK] awareness/main/$f 在位${NC}"
    else echo -e "  ${RED}[缺] awareness/main/$f${NC}"; FAIL=$((FAIL+1)); fi
  done
  if [ -f "$AW_DIR/AGENTS.md" ] && grep -q "$CORE_START" "$AW_DIR/AGENTS.md" 2>/dev/null && grep -q "$CORE_END" "$AW_DIR/AGENTS.md" 2>/dev/null; then
    if grep -q "⏳ 待生成" "$AW_DIR/AGENTS.md" 2>/dev/null; then
      echo -e "  ${YELLOW}[⏳] K2 恒驻核标记对区在位但内容待生成（⛔分身未造·生成器产出后重跑本脚本即填充·⛔不记绿）${NC}"
    else
      echo -e "  ${GREEN}[OK] K2 恒驻核标记对区在位（含真实切片内容·hash 已嵌）${NC}"
    fi
  else
    echo -e "  ${RED}[缺] K2 恒驻核标记对区（AGENTS.md）${NC}"; FAIL=$((FAIL+1))
  fi
fi

# ── [7/7] 收口：红项消费 + 诚实边界 ──
if [ "$PEND_FAIL" -gt 0 ]; then
  echo -e "${RED}[X] 占位符计数判据自身崩 ${PEND_FAIL} 次——判据失效，⛔不当「干净」收场${NC}"; FAIL=$((FAIL+1))
fi
if [ "$FAIL" -gt 0 ]; then
  echo -e "${RED}[7/7] 端部署存在 ${FAIL} 项红——⛔不喊绿${NC}"
  exit 1
fi
echo -e "${GREEN}[7/7] Qwen Work 端部署完成${NC}"
echo -e "  ${YELLOW}⚠️ 生效条件：settings.json hooks 按会话装载 ⇒ 改动后需重启 Qwen Work${NC}"
echo -e "  ${YELLOW}⚠️ 本端 stdout→模型仅 SessionStart / UserPromptSubmit 两事件 ⇒ Stop 输出只落盘不进上下文${NC}"
exit 0
