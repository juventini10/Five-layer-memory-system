#!/usr/bin/env bash
# spec_gate_stophook.sh — Skill架构规范 变更触发式 Stop 钩子
# 哲学：只在规范文件变更后跑闸（零变更零开销/零噪音）；闸红不更新绿标，持续告警直到修好。
# 纪律：只记录不拦截 / 失败放行 / 保守判定（守卫编写规范 §八）。
set -uo pipefail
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
