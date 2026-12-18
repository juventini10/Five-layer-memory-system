#!/bin/bash
# route_doubaowork_reconcile.sh v0.1 — 豆包办公巡逻【对账+解读+兜底】机械层
#
# 存在理由（2026-11-28）：原对账层寄生在豆包办公 cronjob 上，任务虽绑定本地电脑，
#   但本机 app 不在线时平台会静默降级到云端沙箱执行 → 连续 21 轮「环境错配」空转，
#   云端无档案卷，既读不到心跳也补不了跑。根因是：保底层不该依赖云端调度。
#   本脚本把对账层下沉到本机 launchd（9:00/21:00），与云端是否在线无关，Mac 唤醒即补跑。
#
# 职责（对齐 route_doubaowork_patrol.sh 产物口径）：
#   1 心跳新鲜度（≤40min = 机械层正常；>40min 或缺失 = 失效 → 就地补跑 patrol）
#   2 launchd 机械层存活自愈（plist 被 bootout 时自动 bootstrap 回去）
#   3 解读守卫产物：health guard 状态与计数（必查）+ platform_check 末条
#     [OK]/[BROKEN]/[DRIFT]；该腿是否必查由 patrol 日志留痕推导，未挂腿=「N/A」不计异常（K9）
#   4 判定落盘：reconcile_doubaowork.out（追加·留最近 400 行）+ reconcile_state_doubaowork.json
#   5 异常显形：macOS 通知 + reconcile_alert_doubaowork.log（⛔不压成"完成"）
#
# 退出码恒 0：结论以 state json 的 verdict 字段为准，避免 launchd 健康巡检误判为失败任务。
# 创建：2026-11-28 ｜ 对齐 route_doubaowork_patrol.sh / route_traework_patrol.sh 先例
#
# ⚠️ 本件是**装机态面**（包根自有件，作者态真身在 脚本中心/Skill路由引擎/scripts/ 且内容不同态）：
#    心跳目录必须与**同包** route_doubaowork_patrol.sh 的 PATROL_DIR 同根，且必须落在**同包消费方
#    实际扫描的那本账**上（2026-12-18 K8b 归一）——判据取盘面而非旧注释：
#      · 同包尺读路由家族账：platform_adaptation_check.py 心跳尺 / guard_heartbeat_check.py Leg C /
#        autoclaw_gateway_guard.py 默认 ts / 本包 patrol.plist 的 stdout·err 全部指 自定义层/待完成工作/路由家族/.patrol
#      · 作者机 脚本中心/.patrol 的死账实证：last_run_traework.ts 停在 2026-10-25（traework 端退役日），
#        路由家族账同日仍在写（audit_state_doubaowork.json mtime 当日）
#    ⇒ 根统一为路由家族账（⛔写死账＝心跳永不可见＝9:00/21:00 每次 🔴 误报，作者机因两态同根而绿＝开发态绿≠交付态绿）。
#    根一律走 [记忆共享中心] 占位符（setup.sh 落盘时 sed 替换），⛔ 硬编码「HOME+作者档案目录名」。
set -u

MC="[记忆共享中心]"
PATROL_DIR="$MC/自定义层/待完成工作/路由家族/.patrol"
HEARTBEAT="$PATROL_DIR/last_run_doubaowork.ts"
PLATFORM_OUT="$PATROL_DIR/platform_check_doubaowork.out"
PATROL_LOG="$PATROL_DIR/patrol_doubaowork.log"
HEALTH_OUT="$PATROL_DIR/doubaowork_skill_health_guard.out"
REPORT="$PATROL_DIR/reconcile_doubaowork.out"
STATE="$PATROL_DIR/reconcile_state_doubaowork.json"
ALERT_LOG="$PATROL_DIR/reconcile_alert_doubaowork.log"
PATROL_SH="$MC/脚本中心/Skill路由引擎/scripts/route_doubaowork_patrol.sh"
PLIST="$HOME/Library/LaunchAgents/com.buluotuo.doubaowork.patrol.plist"
TOL_MIN=40
KEEP_LINES=400

mkdir -p "$PATROL_DIR"
NOW_EPOCH=$(date +%s)
NOW_TS=$(date +%Y-%m-%dT%H:%M:%S)

# ---------- 1. 机械层存活自愈 ----------
PATROL_LOADED=1
if ! launchctl list 2>/dev/null | grep -q 'com.buluotuo.doubaowork.patrol'; then
  PATROL_LOADED=0
  if [ -f "$PLIST" ]; then
    launchctl bootstrap "gui/$(id -u)" "$PLIST" >/dev/null 2>&1 || launchctl load -w "$PLIST" >/dev/null 2>&1
  fi
fi

# ---------- 2. 心跳新鲜度 ----------
hb_age() {  # $1=时间戳字符串 → echo 分钟差（失败 echo -1）
  local ts="$1" ep
  ep=$(date -j -f "%Y-%m-%dT%H:%M:%S" "$ts" +%s 2>/dev/null) || { echo -1; return; }
  [ -n "$ep" ] || { echo -1; return; }
  echo $(( (NOW_EPOCH - ep) / 60 ))
}

HB=""
[ -f "$HEARTBEAT" ] && HB=$(head -1 "$HEARTBEAT" | tr -d '[:space:]')
AGE=-1
[ -n "$HB" ] && AGE=$(hb_age "$HB")

REPAIRED=0
if [ "$AGE" -lt 0 ] || [ "$AGE" -gt "$TOL_MIN" ]; then
  REPAIRED=1
  if [ -x "$PATROL_SH" ] || [ -f "$PATROL_SH" ]; then
    bash "$PATROL_SH" >/dev/null 2>&1 < /dev/null
  fi
  HB=""
  [ -f "$HEARTBEAT" ] && HB=$(head -1 "$HEARTBEAT" | tr -d '[:space:]')
  AGE=-1
  [ -n "$HB" ] && AGE=$(hb_age "$HB")
fi

# ---------- 3. 解读守卫产物 ----------
# 接入率尺（platform_check）这条腿**挂没挂**，判据取生产方自己的留痕（patrol 日志里的
# `platform_check_doubaowork exit=` 行），⛔ 取注释/端名/本机路径猜：
#   · 作者态 patrol 第 62 行挂此腿 → 日志有该 exit 行 → 产物缺失=真异常（巡逻断了）
#   · 本包 patrol v0.2 依平台边界**不挂**此腿（跑 --src doubaowork 必大量 [BROKEN]：
#     装机态 SSOT/作者侧件不在）→ 恒无产物
# 旧判据把「产物缺失」一律计入异常 ⇒ 用户机 9:00/21:00 每天必发 🔴 通知且永不自愈
# （K9·2026-12-18 根治：交付态消费方要求作者态产物＝必然误报）。
P_REQUIRED=0
[ -f "$PATROL_LOG" ] && grep -q 'platform_check_doubaowork exit=' "$PATROL_LOG" 2>/dev/null && P_REQUIRED=1

PLATFORM_LAST=""
[ -f "$PLATFORM_OUT" ] && PLATFORM_LAST=$(grep -E '^\[(OK|BROKEN|DRIFT)\]' "$PLATFORM_OUT" 2>/dev/null | tail -1)
[ -n "$PLATFORM_LAST" ] || { [ -f "$PLATFORM_OUT" ] && PLATFORM_LAST=$(grep -v '^[[:space:]]*$' "$PLATFORM_OUT" 2>/dev/null | tail -1); }
if [ -z "$PLATFORM_LAST" ]; then
  if [ "$P_REQUIRED" = "1" ]; then P_FLAG="MISSING"; else P_FLAG="N/A"; fi
else
  case "$PLATFORM_LAST" in
    \[OK\]*)     P_FLAG=OK ;;
    \[BROKEN\]*) P_FLAG=BROKEN ;;
    \[DRIFT\]*)  P_FLAG=DRIFT ;;
    *)           P_FLAG=UNKNOWN ;;
  esac
fi
RATE=$(printf '%s' "$PLATFORM_LAST" | sed -n 's/.*接入率[[:space:]]*\([0-9]*\/[0-9]*\).*/\1/p')
[ -n "$RATE" ] || RATE="未挂腿"

H_STATE="产物缺失"; H_TOTAL="?"; H_OK="?"; H_BREAK="?"; H_MISS="?"; H_UNHEALTHY="?"
if [ -f "$HEALTH_OUT" ]; then
  H_STATE=$(grep '^状态:' "$HEALTH_OUT" 2>/dev/null | tail -1 | sed 's/^状态:[[:space:]]*//')
  H_TOTAL=$(grep '总 Skill 数:' "$HEALTH_OUT" 2>/dev/null | tail -1 | sed 's/.*总 Skill 数:[[:space:]]*//' | tr -d ' ')
  H_OK=$(grep '✅ 健康:' "$HEALTH_OUT" 2>/dev/null | tail -1 | sed 's/.*✅ 健康:[[:space:]]*//' | tr -d ' ')
  H_BREAK=$(grep '❌ 断裂:' "$HEALTH_OUT" 2>/dev/null | tail -1 | sed 's/.*❌ 断裂:[[:space:]]*//' | tr -d ' ')
  H_MISS=$(grep '🔴 必备缺失:' "$HEALTH_OUT" 2>/dev/null | tail -1 | sed 's/.*🔴 必备缺失:[[:space:]]*//' | tr -d ' ')
  H_UNHEALTHY=$(grep '🟡 必备不健康:' "$HEALTH_OUT" 2>/dev/null | tail -1 | sed 's/.*🟡 必备不健康:[[:space:]]*//' | tr -d ' ')
  [ -n "$H_STATE" ] || H_STATE="无状态行"
fi
for v in H_TOTAL H_OK H_BREAK H_MISS H_UNHEALTHY; do
  eval "x=\${$v}"; [ -n "$x" ] || eval "$v='?'"
done

# ---------- 4. 判定 ----------
REASONS=""
[ "$AGE" -ge 0 ] && [ "$AGE" -le "$TOL_MIN" ] || REASONS="$REASONS 心跳陈旧(${AGE}min)"
# 守卫腿：N/A（本包巡逻未挂此腿）不计异常；MISSING（挂了却没产物）与 BROKEN/DRIFT/UNKNOWN 同样计异常
{ [ "$P_FLAG" = "OK" ] || [ "$P_FLAG" = "N/A" ]; } || REASONS="$REASONS 守卫=${P_FLAG}"
case "$H_STATE" in HEALTHY*) ;; *) REASONS="$REASONS 健康守卫=${H_STATE}" ;; esac
[ "$H_BREAK" != "0" ] && [ "$H_BREAK" != "?" ] && REASONS="$REASONS 断裂=${H_BREAK}"
[ "$H_MISS" != "0" ] && [ "$H_MISS" != "?" ] && REASONS="$REASONS 必备缺失=${H_MISS}"
[ "$H_UNHEALTHY" != "0" ] && [ "$H_UNHEALTHY" != "?" ] && REASONS="$REASONS 必备不健康=${H_UNHEALTHY}"

if [ -z "$REASONS" ]; then
  VERDICT="OK"
  LINE="$NOW_TS | 巡逻正常 | 心跳=${HB}(距现在${AGE}min) | 接入率=${RATE}(${P_FLAG}) | health=${H_STATE:-HEALTHY} ${H_OK:-?}/${H_TOTAL:-?} | launchd=$([ "$PATROL_LOADED" = 1 ] && echo 在跑 || echo 已重载) | 补跑=$REPAIRED"
else
  VERDICT="ALERT"
  LINE="$NOW_TS | 🔴巡逻异常 | 心跳=${HB:-无}(距现在${AGE}min) | 接入率=${RATE}(${P_FLAG}) | health=${H_STATE} | 断裂=${H_BREAK} 必备缺失=${H_MISS} 不健康=${H_UNHEALTHY} | 异常项:${REASONS} | 补跑=$REPAIRED"
fi

printf '%s\n' "$LINE" >> "$REPORT"
if [ "$(wc -l < "$REPORT" | tr -d ' ')" -gt "$KEEP_LINES" ]; then
  tail -"$KEEP_LINES" "$REPORT" > "$REPORT.tmp" && mv "$REPORT.tmp" "$REPORT"
fi

cat > "$STATE" <<EOF
{
  "last_run": "$NOW_TS",
  "verdict": "$VERDICT",
  "heartbeat": "${HB}",
  "heartbeat_age_min": ${AGE},
  "tolerance_min": ${TOL_MIN},
  "platform_guard": "${P_FLAG}",
  "platform_leg_installed": ${P_REQUIRED},
  "access_rate": "${RATE}",
  "health_state": "${H_STATE}",
  "health_skills": "${H_OK}/${H_TOTAL}",
  "breaks": "${H_BREAK}",
  "required_missing": "${H_MISS}",
  "launchd_patrol_loaded": ${PATROL_LOADED},
  "repaired_patrol": ${REPAIRED},
  "report": "$REPORT"
}
EOF

# ---------- 5. 异常显形 ----------
if [ "$VERDICT" = "ALERT" ]; then
  printf '%s\n' "$LINE" >> "$ALERT_LOG"
  tail -50 "$ALERT_LOG" > "$ALERT_LOG.tmp" && mv "$ALERT_LOG.tmp" "$ALERT_LOG"
  /usr/bin/osascript -e "display notification \"${REASONS}\" with title \"🔴 豆包办公巡逻异常\" subtitle \"接入率 ${RATE} · 心跳 ${HB}\"" >/dev/null 2>&1
fi

exit 0
