#!/bin/bash
# REG: skip 告警出口helper非守卫仪器·无判据·挂靠 panel_live_watch 家族（路径同源回扫-20261103 根治件）
# panel_alert.sh — 面板守护告警出口（路径同源回扫-20261103 根治件）
# 病根：原内嵌 python3 -c '...os.environ.get("MC_ROOT","$MC_ROOT")...' 单引号防展开
#       → 兜底值成字面量 "$MC_ROOT" → import hook_protocol 必炸 → 失败显形通道本身静默死
#       （= v0.3"静默崩4小时"根治目标长期未真达成·重渲染失败时喊不出去）。
# 正解：MC_ROOT 自定位三级回退（env→记忆中心标准位），⛔不依赖调用方导出。
set -u
_MC="${MEMORY_CENTER:-${BULUOTUO_MC:-$HOME/个人AI档案}}"
if [ ! -f "$_MC/脚本中心/hook_protocol.py" ]; then
  echo "[panel_alert] hook_protocol 不可达: $_MC/脚本中心/ （告警降级为stderr·退出0不阻断守护）" >&2
  exit 0
fi
TITLE="${1:-刷新守护}"
BODY="${2:-panel_live_watch 异常}"
MC_ROOT="$_MC" python3 - "$TITLE" "$BODY" <<'PYEOF'
import sys, os
sys.path.insert(0, os.environ["MC_ROOT"] + "/脚本中心")
import hook_protocol
hook_protocol.alert(sys.argv[1], sys.argv[2])
PYEOF
