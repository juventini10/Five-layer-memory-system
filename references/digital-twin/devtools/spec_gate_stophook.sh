#!/usr/bin/env bash
# spec_gate_stophook.sh — Skill架构规范 变更触发式 Stop 钩子
# 哲学：只在规范文件变更后跑闸（零变更零开销/零噪音）；闸红不更新绿标，持续告警直到修好。
# 纪律：只记录不拦截 / 失败放行 / 保守判定（守卫编写规范 §八）。
# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=实测本件头注无版本号（仅功能说明）⇒ v0.0 起登；bash 无 __version__ 语义，用 VERSION 变量承接；
#   本件此前无任何版本声明（实测头部/docstring 均无 v 号），⛔凭空编历史 ⇒ v0.0 为**登记起点**、不代表历史版本。
VERSION="v0.0"  # 登记于 2026-12-06（bash 无 __version__ 形态，用同名变量承接）

set -uo pipefail

# ── 最小自测（专项卡 §四 批 B·守卫编写规范 §3.0·5「自测必须真跑入口」）────────────
# 形态照本仓既有 shell 守卫夹具惯例（守卫/changelog-guard/tests/run_tests.sh：pass/fail 计数
#   ＋逐例 ✅/❌＋末行「N 通过 / M 失败」＋[ "$fail" -eq 0 ] 退出），差别只在本件把夹具内嵌进
#   --self-test 旗：聚合器对 .sh 的命令形就是 `bash <件> <旗>`（见 guard_selftest_check L487-489），
#   再建一个 tests/run_tests.sh 反而等于第二套入口（⛔）。
# 沙箱性：HOME→临时位（绿标 $HOME/.cache/spec_gate/last_ok 落沙箱，⛔不碰真绿标）、
#   BULUOTUO_MEMORY_CENTER→临时 MC（规范目录＋假 spec_gate.py），⛔不读真规范、⛔不调真闸。
# 检出说明：detect_entry_flag 的语境闸只认 python 形态（add_argument|sys.argv|argv[|in argv），
#   bash 侧以真数组 argv=("$@") 承接同名语境后单行分派（照 B-2 三件「改旗标形落进已有闸」先例，
#   ⛔改聚合器、⛔加扫描根、⛔逐件加名单）。
# 生产零改动：MC 解析→变更探测→跑闸→exit 0 的路径一字未动；不带旗时本块只定义一个函数，
#   不产生任何副作用（argv 空 → case 不匹配 → 继续原流程）。
_selftest() {
  local pass=0 fail=0 h mc spec gdir stamp out rc me
  h=$(mktemp -d "${TMPDIR:-/tmp}/specgate_home.XXXXXX") || return 1
  mc=$(mktemp -d "${TMPDIR:-/tmp}/specgate_mc.XXXXXX") || return 1
  spec="$mc/记忆蓝图/03_开发规范/Skill架构规范"; gdir="$mc/脚本中心/守卫"
  mkdir -p "$spec/pages" "$gdir" "$(dirname "$h/.cache/spec_gate/last_ok")" || return 1
  printf '# Skill架构规范（自测夹具）\n\n## 一、章\n' > "$spec/Skill架构规范.md"
  # 假闸：被调一次留一行痕（让"调没调"可观测），退出码由夹具控制 ⇒ 绿/红两分支都能造
  cat > "$gdir/spec_gate.py" <<'PYFIX'
import os, sys
d = os.environ.get("SPECGATE_FIX")
if d:
    with open(os.path.join(d, "called.log"), "a", encoding="utf-8") as f:
        f.write("call\n")
    sys.exit(int(open(os.path.join(d, "exit_code"), encoding="utf-8").read().strip()))
sys.exit(0)
PYFIX
  me="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
  stamp="$h/.cache/spec_gate/last_ok"
  _rec() { if [ "$1" -eq 0 ]; then echo "  ✅ $2"; pass=$((pass + 1)); else echo "  ❌ $2 ｜ $3"; fail=$((fail + 1)); fi; }
  _run() { HOME="$h" BULUOTUO_MEMORY_CENTER="$mc" SPECGATE_FIX="$mc" bash "$me" 2>&1; }
  # 截断只用于失败时给人看：无 LANG 时 cut 按字节切会咬断多字节字符 ⇒ 过一遍 iconv 丢残字节，
  #   ⛔让聚合器 stdout 出现非法字节（上一版就是这么把错误读成看不懂的\ufffd 的）
  _snip() { printf '%s' "$1" | head -1 | cut -c1-46 | { iconv -f UTF-8 -t UTF-8 -c 2>/dev/null || cat; }; }
  # 正例：假闸绿(exit 0) → 必打「✅ spec_gate」且落绿标
  printf '0' > "$mc/exit_code"; : > "$mc/called.log"; rm -f "$stamp"
  out=$(_run); rc=$?
  if [ "$rc" -eq 0 ] && printf '%s' "$out" | grep -q '✅ spec_gate' && [ -f "$stamp" ]; then
    _rec 0 "正例 假闸绿→打✅且落绿标·rc=0"
  else
    _rec 1 "正例 假闸绿→打✅且落绿标" "rc=$rc out=$(_snip "$out") 绿标=$([ -f "$stamp" ] && echo 在 || echo 无)"
  fi
  # 负例：假闸红(exit 1) → 必打「🔴 spec_gate 红」且⛔不落绿标（哲学：闸红不更新绿标）
  printf '1' > "$mc/exit_code"; rm -f "$stamp"
  out=$(_run); rc=$?
  if printf '%s' "$out" | grep -q '🔴 spec_gate 红' && [ ! -f "$stamp" ]; then
    _rec 0 "负例 假闸红→打🔴·不落绿标·仍放行 rc=${rc}（不拦截纪律）"
  else
    _rec 1 "负例 假闸红→打🔴·不落绿标" "rc=$rc out=$(_snip "$out") 绿标=$([ -f "$stamp" ] && echo 在 || echo 无)"
  fi
  # 对照：规范零变更（绿标比规范新）→ 根本不调闸也不出声（哲学：零变更零开销/零噪音）
  printf '0' > "$mc/exit_code"; : > "$mc/called.log"; touch "$stamp"
  touch -t 202001010000 "$spec/Skill架构规范.md"
  out=$(_run); rc=$?
  if [ "$rc" -eq 0 ] && [ -z "$out" ] && [ ! -s "$mc/called.log" ]; then
    _rec 0 "对照 规范零变更→不调闸不出声"
  else
    _rec 1 "对照 规范零变更→不调闸不出声" "rc=$rc out=$(_snip "$out") 调闸=$(wc -l < "$mc/called.log" | tr -d ' ')次"
  fi
  echo "===== spec_gate_stophook 自测: $pass 通过 / $fail 失败（分母 $((pass + fail)) 派生自实跑计数） ====="
  rm -rf "$h" "$mc"
  [ "$fail" -eq 0 ]
}
argv=("$@"); case "${argv[0]:-}" in --self-test) _selftest; exit $? ;; esac

MC="${BULUOTUO_MEMORY_CENTER:-${MEMORY_CENTER:-}}"
if [ -z "$MC" ] && [ -n "${BULUOTUO_RUNTIME_PATHS:-}" ] && [ -f "$BULUOTUO_RUNTIME_PATHS" ]; then
  MC=$("${PYTHON:-python3}" -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8")).get("archive_root",""))' "$BULUOTUO_RUNTIME_PATHS" 2>/dev/null || true)
fi
if [ -z "$MC" ]; then
  echo "spec_gate_stophook: memory center unresolved (set BULUOTUO_MEMORY_CENTER or BULUOTUO_RUNTIME_PATHS)" >&2
  exit 0
fi
SPEC="$MC/记忆蓝图/03_开发规范/Skill架构规范"
GATE="$MC/脚本中心/守卫/spec_gate.py"
STAMP="$HOME/.cache/spec_gate/last_ok"
mkdir -p "$(dirname "$STAMP")" 2>/dev/null || true

run=0
if [ ! -f "$STAMP" ]; then
  run=1
elif find "$SPEC" -type f \( -name '*.md' -o -name '*.json' \) -newer "$STAMP" 2>/dev/null | head -1 | grep -q .; then
  run=1
fi
[ "$run" -eq 0 ] && exit 0

out=$("${PYTHON:-python3}" "$GATE" --check 2>&1); rc=$?
if [ "$rc" -eq 0 ]; then
  touch "$STAMP" 2>/dev/null || true
  lines=$(wc -l < "$SPEC/Skill架构规范.md" 2>/dev/null | tr -d ' ')
  pages=$(find "$SPEC/pages" -maxdepth 1 -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
  echo "✅ spec_gate: ${lines}行/${pages}页"
else
  echo "🔴 spec_gate 红：规范页表/链接/版本漂移（改完跑 spec_gate.py --write-manifest）"
  printf '%s\n' "$out" | head -20
fi
exit 0
