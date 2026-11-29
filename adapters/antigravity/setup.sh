#!/usr/bin/env bash
# setup.sh — Antigravity 端部署（macOS / Linux · 7 步幂等安装）
#
# 功能：
#   [1/7] 记忆中心指纹三态检测（非布洛陀目录硬拒 / 装机中途⏳放行 / 装完仍缺判红）
#   [2/7] ~/.gemini/GEMINI.md 全局总纲渲染落盘（无 YAML frontmatter，不覆盖已有文件）
#   [3/7] ~/.gemini/config/rules/ 六件规则渲染落盘（强制 trigger: always_on / model_decision）
#   [4/7] 数字分身 K2 恒驻核组装 → config/rules/doenglingz-core.md（切片缺=⏳不落空壳）
#   [5/7] 端适配器与 crossend_guard.py 部署至 ~/.gemini/config/hooks/ 与 <MC>/脚本中心/adapters/
#   [6/7] runtime_paths.json 落盘 + hooks.json（4 事件统一入口）& skills.json（白名单直挂）单点原子写入
#   [7/7] 读回自验证（GEMINI.md + rules trigger/体积 + runtime_paths.json + hooks.json + skills.json）
#
# 用法：
#   bash setup.sh [记忆共享中心绝对路径]
#   演练（零写入）：DRY=1 bash setup.sh  或  bash setup.sh --dry-run
#   隔离沙箱：DOENGLINGZ_CONFIG_DIR=/tmp/agy_cfg HOME=/tmp/agy_home bash setup.sh /tmp/agy_mc
set -uo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
PKG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
AD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGY_HOME="${DOENGLINGZ_CONFIG_DIR:-${ANTIGRAVITY_CONFIG_DIR:-${ANTIGRAVITY_HOME:-${HOME}/.gemini}}}"
AGY_CFG="${AGY_HOME}/config"
DRY="${DRY:-0}"
PY="${PYTHON:-python3}"
FAIL=0

_MC_ARG=""
for a in "$@"; do
  case "${a}" in
    --dry-run) DRY=1 ;;
    *) _MC_ARG="${a}" ;;
  esac
done

say() { printf '%s\n' "$*"; }
run() { if [ "${DRY}" = "1" ]; then say "  [dry] $*"; else "$@"; fi; }

[ "${DRY}" = "1" ] && echo -e "${CYAN}[dry-run] 演练模式：展示将做什么，⛔ 一个字节都不写。${NC}"

_buluotuo_mc() {
  if [[ -n "${BULUOTUO_MEMORY_CENTER:-}" ]]; then printf '%s' "${BULUOTUO_MEMORY_CENTER}"; return; fi
  local d
  for d in "${HOME}"/.gemini/doenglingz "${HOME}"/.workbuddy/doenglingz "${HOME}"/*/.workbuddy/doenglingz; do
    if [[ -f "${d}/runtime_paths.json" ]]; then
      "${PY}" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('archive_root',''))" "${d}/runtime_paths.json" 2>/dev/null
      return
    fi
  done
  for d in "${HOME}"/*/; do
    [[ -d "${d}脚本中心" || -d "${d}记忆规则" ]] || continue
    printf '%s' "${d%/}"; return
  done
  printf '%s' ""
}
MC="${_MC_ARG:-${MEMORY_CENTER:-$(_buluotuo_mc)}}"

render_if_absent() {
  local src="$1" dst="$2" nm
  nm="$(basename "${dst}")"
  if [ -e "${dst}" ]; then
    echo -e "  ${YELLOW}[keep] ${nm} 已存在，未覆盖（本机真身优先）${NC}"
    return 0
  fi
  if [ "${DRY}" = "1" ]; then
    say "  [dry] 模板渲染 ${nm} → ${dst}"
    return 0
  fi
  mkdir -p "$(dirname "${dst}")" || { echo -e "${RED}  [X] 创建目录失败: $(dirname "${dst}")${NC}"; FAIL=$((FAIL+1)); return 1; }
  "${PY}" - "${src}" "${dst}" "${MC}" <<'PY'
import sys, pathlib
src, dst, mc = sys.argv[1], sys.argv[2], sys.argv[3].rstrip("/")
txt = pathlib.Path(src).read_text(encoding="utf-8")
txt = txt.replace("[记忆共享中心]", mc).replace("{记忆共享中心}", mc)
pathlib.Path(dst).write_text(txt, encoding="utf-8")
PY
  if [ $? -eq 0 ] && [ -s "${dst}" ]; then
    echo -e "  ${GREEN}[OK] ${nm} 渲染落位${NC}"
  else
    echo -e "${RED}  [X] ${nm} 渲染落盘失败${NC}"
    FAIL=$((FAIL+1))
    return 1
  fi
}

echo -e "${CYAN}=== Antigravity 端部署（GEMINI.md / rules / K2 核 / 统一适配器 / hooks.json & skills.json）===${NC}"
say "    配置根: ${AGY_HOME}$([ "${DRY}" = "1" ] && echo '  (dry-run·零写入)')"

# ── [1/7] 记忆中心指纹检测（三态：非布洛陀目录=硬拒 / 装机中途=⏳继续 / 装完仍缺=判红）──
BLT_EMPTY_MC=0
if [ "${BLT_INSTALL_CHAIN:-}" = "1" ] && { [ ! -d "${MC}" ] || [ -z "$(ls -A "${MC}" 2>/dev/null)" ]; }; then
  BLT_EMPTY_MC=1
  echo -e "${YELLOW}[⏳] 记忆中心尚未成型: ${MC:-<未创建>}（装机链内·稍后创建）${NC}"
elif [ ! -d "${MC}" ] || { [ ! -d "${MC}/.install" ] && [ ! -f "${MC}/核心层/CORE.md" ]; }; then
  echo -e "${RED}[X] 记忆中心不存在或非布洛陀指纹: ${MC:-<未找到>}${NC}"
  echo -e "    请先完成布洛陀五层记忆系统安装，再跑本脚本（或显式传入记忆共享中心绝对路径）。"
  exit 1
fi
MID_L1="${BLT_EMPTY_MC}"
if [ ! -s "${MC}/核心层/CORE.md" ] && [ ! -f "${MC}/.install/step5-done.md" ]; then MID_L1=1; fi
FP_FAIL=0
fp_file() {
  local f="${MC}/$1" label="$2" kw="${3:-}"
  if [ "${MID_L1}" = "1" ]; then echo -e "${YELLOW}  [⏳] ${label}: $1（装机中途态）${NC}"; return; fi
  if [ ! -s "${f}" ]; then echo -e "${RED}  [缺] ${label}: $1${NC}"; FP_FAIL=$((FP_FAIL+1)); return; fi
  if [ -n "${kw}" ] && ! grep -q "${kw}" "${f}"; then echo -e "${RED}  [疑] ${label}: $1（无\"${kw}\"）${NC}"; FP_FAIL=$((FP_FAIL+1)); return; fi
  echo -e "${GREEN}  [OK] ${label}${NC}"
}
fp_file "核心层/CORE.md" "L1核心层"
fp_file "记忆规则/用户基本规则-铁律版.md" "行为规则" "铁律"
if [ "${FP_FAIL}" -gt 0 ]; then
  echo -e "${RED}[X] ${MC} 不是完整的布洛陀五层记忆系统（${FP_FAIL} 项指纹缺失）${NC}"
  exit 1
fi
echo -e "${GREEN}[1/7] 记忆中心指纹通过: ${MC}${NC}"

# ── [2/7] ~/.gemini/GEMINI.md（无 YAML frontmatter 全局常驻总纲）──
echo -e "${YELLOW}[2/7] GEMINI.md 落位...${NC}"
if [ ! -f "${AD_DIR}/templates/GEMINI.md" ]; then
  echo -e "${RED}[2/7] 包内模板缺失: templates/GEMINI.md — ⛔拒绝装残${NC}"
  exit 2
fi
render_if_absent "${AD_DIR}/templates/GEMINI.md" "${AGY_HOME}/GEMINI.md"

# ── [3/7] ~/.gemini/config/rules/ 6 件规则落位（强制 trigger: 语法）──
echo -e "${YELLOW}[3/7] config/rules/ 六件套落位...${NC}"
run mkdir -p "${AGY_CFG}/rules"
_R_FAIL=0
for r in core-identity.md core-soul.md core-user.md core-memory.md cross-end-guard.md context-snapshot.md; do
  src="${AD_DIR}/rules/${r}"
  if [ ! -f "${src}" ]; then
    echo -e "${RED}  [X] 包内规则承载件缺失: ${r}${NC}"
    _R_FAIL=$((_R_FAIL+1))
    continue
  fi
  render_if_absent "${src}" "${AGY_CFG}/rules/${r}"
done
if [ "${_R_FAIL}" -gt 0 ]; then
  echo -e "${RED}[3/7] rules 承载件缺 ${_R_FAIL} 件 — ⛔拒绝装残${NC}"
  exit 2
fi
echo -e "${GREEN}[3/7] config/rules/ 落位完成${NC}"

# ── [4/7] 数字分身 K2 恒驻核组装 → config/rules/doenglingz-core.md ──
SLICES="${MC}/数字分身/K2切片蒸馏/slices"
CORE_HEADER="${AD_DIR}/templates/doenglingz-core-header.md"
DT_CORE="${AGY_CFG}/rules/doenglingz-core.md"
echo -e "${YELLOW}[4/7] 数字分身 K2 恒驻核 → ${DT_CORE}${NC}"
if [ -e "${DT_CORE}" ]; then
  echo -e "  ${YELLOW}[keep] doenglingz-core.md 已存在（本机真身优先）${NC}"
elif [ -f "${SLICES}/core_slice.md" ] && [ -f "${SLICES}/L6_反向约束.md" ]; then
  if [ "${DRY}" = "1" ]; then
    say "  [dry] 从 K2 slices 组装 doenglingz-core.md"
  elif [ ! -f "${CORE_HEADER}" ]; then
    echo -e "${RED}  [X] 缺恒驻核头模板: ${CORE_HEADER}${NC}"; FAIL=$((FAIL+1))
  else
    SLICE_HASH="（见 slices/manifest.json）"
    if [ -f "${SLICES}/manifest.json" ]; then
      SLICE_HASH="$("${PY}" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('src_hash',''))" "${SLICES}/manifest.json" 2>/dev/null)"
      [ -n "${SLICE_HASH}" ] || SLICE_HASH="（manifest 读取失败）"
    fi
    mkdir -p "$(dirname "${DT_CORE}")"
    { cat "${CORE_HEADER}"; cat "${SLICES}/core_slice.md"; printf '\n\n'; cat "${SLICES}/L6_反向约束.md"; printf '\n'; } > "${DT_CORE}.tmp.$$"
    "${PY}" - "${DT_CORE}.tmp.$$" "${DT_CORE}" "${MC}" "${SLICE_HASH}" <<'PY'
import sys, pathlib
src, dst, mc, sh = sys.argv[1], sys.argv[2], sys.argv[3].rstrip("/"), sys.argv[4]
t = pathlib.Path(src).read_text(encoding="utf-8")
t = t.replace("__SLICE_HASH__", sh).replace("[记忆共享中心]", mc).replace("{记忆共享中心}", mc)
pathlib.Path(dst).write_text(t, encoding="utf-8")
PY
    rm -f "${DT_CORE}.tmp.$$"
    if [ -s "${DT_CORE}" ]; then
      echo -e "  ${GREEN}[OK] K2 恒驻核组装落盘（hash=${SLICE_HASH}）${NC}"
    else
      echo -e "${RED}  [X] K2 恒驻核落盘失败${NC}"; FAIL=$((FAIL+1))
    fi
  fi
else
  echo -e "  ${YELLOW}[⏳] K2 切片尚未生成——⛔不落空壳。切片就位后重跑本脚本即可幂等组装。${NC}"
fi

# ── [5/7] 统一适配器与跨端守卫落位（条文63：先 mkdir -p + 写后二元检查）──
echo -e "${YELLOW}[5/7] 部署 Antigravity 统一适配器...${NC}"
HOOKS_DST="${AGY_CFG}/hooks"
ADAPTER_DST="${HOOKS_DST}/antigravity_hook_adapter.py"
if [ "${DRY}" = "1" ]; then
  say "  [dry] 复制 antigravity_hook_adapter.py / antigravity_title_namer.py → ${HOOKS_DST}/"
else
  mkdir -p "${HOOKS_DST}" || { echo -e "${RED}  [X] 创建 ${HOOKS_DST} 失败${NC}"; FAIL=$((FAIL+1)); }
  for f in antigravity_hook_adapter.py antigravity_title_namer.py; do
    if [ ! -f "${AD_DIR}/hooks/${f}" ]; then
      echo -e "${RED}  [X] 包内适配器缺失: hooks/${f}${NC}"; FAIL=$((FAIL+1)); continue
    fi
    cp "${AD_DIR}/hooks/${f}" "${HOOKS_DST}/${f}" && chmod +x "${HOOKS_DST}/${f}" && echo -e "  ${GREEN}[OK] ${f} → ${HOOKS_DST}/${NC}" || { echo -e "${RED}  [X] 复制 ${f} 失败${NC}"; FAIL=$((FAIL+1)); }
  done
  for extra in crossend_guard.py session_title_utils.py; do
    if [ -f "${PKG_DIR}/references/hooks/${extra}" ]; then
      tmp="${HOOKS_DST}/.${extra}.tmp.$$"
      if cp "${PKG_DIR}/references/hooks/${extra}" "${tmp}" && mv -f "${tmp}" "${HOOKS_DST}/${extra}"; then
        echo -e "  ${GREEN}[OK] ${extra} → ${HOOKS_DST}/${NC}"
      else
        echo -e "${RED}  [X] 刷新 ${extra} 失败${NC}"; FAIL=$((FAIL+1))
      fi
    fi
  done
  if [ -d "${MC}/脚本中心" ]; then
    mkdir -p "${MC}/脚本中心/adapters" && \
      cp "${AD_DIR}/hooks/antigravity_hook_adapter.py" "${MC}/脚本中心/adapters/" && \
      cp "${AD_DIR}/hooks/antigravity_title_namer.py" "${MC}/脚本中心/adapters/" && \
      echo -e "  ${GREEN}[OK] 同步适配器副本 → ${MC}/脚本中心/adapters/${NC}" || { echo -e "${RED}  [X] 同步脚本中心副本失败${NC}"; FAIL=$((FAIL+1)); }
  fi
fi

# ── [6/7] hooks.json（4 事件）与 skills.json（白名单）单点原子注册 ──
echo -e "${YELLOW}[6/7] 注册 hooks.json 与 skills.json...${NC}"
REG_PY="${AD_DIR}/hooks/register_antigravity.py"
if [ "${DRY}" = "1" ]; then
  "${PY}" "${REG_PY}" "${AGY_HOME}" "${MC}" "${ADAPTER_DST}" plan "${PY}" || FAIL=$((FAIL+1))
else
  "${PY}" "${REG_PY}" "${AGY_HOME}" "${MC}" "${ADAPTER_DST}" apply "${PY}" || FAIL=$((FAIL+1))
fi

# ── [7/7] 读回自验证（GEMINI.md + rules trigger/体积 + hooks.json + skills.json）──
echo -e "${YELLOW}[7/7] 读回自验证...${NC}"
if [ "${DRY}" = "1" ]; then
  say "  [dry] 跳过落盘读回（演练模式零写入）"
  exit 0
fi
[ -s "${AGY_HOME}/GEMINI.md" ] && echo -e "  ${GREEN}[OK] GEMINI.md 在位${NC}" || { echo -e "${RED}  [X] GEMINI.md 缺失${NC}"; FAIL=$((FAIL+1)); }
"${PY}" - "${AGY_CFG}/rules" <<'PY'
import sys, pathlib, re
d = pathlib.Path(sys.argv[1])
fs = sorted(d.glob("*.md"))
bad_trigger = []
missing_trigger = []
for p in fs:
    txt = p.read_text(encoding="utf-8", errors="replace")
    fm = ""
    if txt.startswith("---\n"):
        end = txt.find("\n---\n", 4)
        if end != -1:
            fm = txt[4:end]
    if re.search(r"^\s*alwaysApply\s*:", fm, re.M):
        bad_trigger.append(p.name)
    if not re.search(r"^\s*trigger\s*:\s*(always_on|model_decision|glob|manual)\b", fm, re.M):
        missing_trigger.append(p.name)
over_24k = [p.name for p in fs if p.stat().st_size >= 24000]
tot = sum(p.stat().st_size for p in fs)
print(f"  [OK] rules/*.md 共 {len(fs)} 件 · 总计 {tot} B")
if bad_trigger:
    print(f"  [X] frontmatter 发现非法 alwaysApply 语法（Antigravity 会静默丢弃）: {bad_trigger}")
    sys.exit(1)
if missing_trigger:
    print(f"  [X] frontmatter 缺少合法 trigger 字段: {missing_trigger}")
    sys.exit(1)
if over_24k:
    print(f"  [X] 发现超过 24KB 单件截断上限的规则: {over_24k}")
    sys.exit(1)
PY
[ $? -eq 0 ] || FAIL=$((FAIL+1))
"${PY}" "${REG_PY}" "${AGY_HOME}" "${MC}" "${ADAPTER_DST}" check "${PY}" || FAIL=$((FAIL+1))

if [ "${FAIL}" -gt 0 ]; then
  echo -e "${RED}=== Antigravity 部署未通过（${FAIL} 项失败）===${NC}"
  exit 1
fi
echo -e "${GREEN}=== Antigravity 端部署全部通过（幂等可重跑）===${NC}"
exit 0
