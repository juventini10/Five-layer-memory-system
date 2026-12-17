#!/usr/bin/env bash
#
# launchd_health_daily.sh — launchd健康巡检常态化wrapper（P0-3）
# Version: 1.2.0 (2026-12-03)
#
# 职责（单一）：定期运行健康巡检，自动kickstart死形态任务，写系统日志。
# 设计原则（守卫编写规范 + 脚本哲学）：
#   - 单一职责：health_check负责"检测"（人读友好），本wrapper负责"报告+自愈"
#   - 自愈有界：只kickstart一次，验证 exit=0 且本次 stderr 新增段无 GATE:FAIL 才算修复，不无限重试
#   - 自愈不写盘（v1.2.0·A2 腿 A）：ProgramArguments 含写模式参数的 label 只报不踢——
#     kickstart＝再跑一次原命令，用它验健康等于替任务重写一次盘
#   - 日志分层：异常时写详细8字段条目，正常时写简洁摘要
#   - 失败放行：本脚本自身失败不阻断其他任务（exit 0除非严重错误）
#
# 自动kickstart逻辑（童灵愿景裁决2026-09-03·v1.1.0 A2 补第二条腿）：
#   runs=0 → kickstart一次 → 等待5秒 → 检查 exit code ＋ 本次 stderr 新增段
#   exit=0 且 新增段无 GATE:FAIL → 标记已修复并记录
#   exit=0 但 新增段有 GATE:FAIL → 报警（掩绿型：plist 写死 exit 0 时长得像成功）
#   exit!=0 → 报警（runs数增加≠任务成功，必须验证exit=0）
#
# 用法：
#   launchd_health_daily.sh   # 完整运行（巡检+自愈+日志）
#
set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
HEALTH_CHECK="$SCRIPT_DIR/launchd_health_check.sh"
LOG_SCRIPT="[记忆共享中心]/技能配置/system-logger/scripts/append_log_entry.py"
BANNER_SCRIPT="[记忆共享中心]/技能配置/system-logger/scripts/render_mode_banner.py"

# ── 1. 运行健康巡检 ──────────────────────────────────────────────
output=$("$HEALTH_CHECK" --summary 2>&1) || true

# ── 1b. plist 脚本漂移重指提案（B段·plist_repoint.py·2026-10-20 人工批·只提案不写入·失败放行）──
REPOINT="${SCRIPT_DIR}/plist_repoint.py"
if [ -x "$REPOINT" ]; then
  repoint_out=$(/usr/bin/python3 "$REPOINT" 2>&1) || true
  if echo "$repoint_out" | grep -q "提案 "; then
    output="${output}
[plist重指提案] $(echo "$repoint_out" | grep -c '提案 ') 件待批准（运行 plist_repoint.py --apply 或人工处置）"
    echo "$repoint_out" >> "${SCRIPT_DIR}/repoint_proposals.log"
  fi
fi

# 解析摘要数字（macOS BSD grep不支持-P，用sed）
healthy=$(echo "$output" | sed -n 's/.*健康: \([0-9]*\).*/\1/p' | head -1)
dead=$(echo "$output" | sed -n 's/.*死形态: \([0-9]*\).*/\1/p' | head -1)
error=$(echo "$output" | sed -n 's/.*异常: \([0-9]*\).*/\1/p' | head -1)
stale=$(echo "$output" | sed -n 's/.*日志陈旧: \([0-9]*\).*/\1/p' | head -1)
masked=$(echo "$output" | sed -n 's/.*掩绿: \([0-9]*\).*/\1/p' | head -1)   # v1.1.0·A2：exit=0 而 stderr 含 GATE:FAIL
total=$(echo "$output" | sed -n 's/.*共 \([0-9]*\).*/\1/p' | head -1)
# 空值兜底
[[ -z "$healthy" ]] && healthy="?"
[[ -z "$dead" ]] && dead="?"
[[ -z "$error" ]] && error="?"
[[ -z "$stale" ]] && stale="?"
[[ -z "$masked" ]] && masked="?"
[[ -z "$total" ]] && total="?"

# ── 2. 自动kickstart死形态任务（自愈有界）──────────────────────
kickstart_results=""
# >>> A2-SKIP-KICK-BEGIN（双腿逐字一致·夹具按此对哨兵原样提取执行，⛔ 手写等价副本）
# A2 腿 A（v1.2.0·2026-12-03）：带写副作用的 label 只报不踢。
#   根因：kickstart 的语义就是「再执行一次 ProgramArguments」。若该命令自带写模式，那么
#   "验证它健康" 的代价是真写一次盘——写侧任务由此被自愈腿反复触发（实测今日 5 份
#   记忆琥珀/悬置区-aging-20261203_*.md 各对应一次 `--aging --commit` 落盘；健康 wrapper 的
#   踢腿一旦命中同类 label 就是同一后果，与"谁先发起"无关）。
#   识别口径（先机读，⛔ 人工拄名单——拄不完必漏）：只取 plist 的 ProgramArguments 字段，
#   按 token 边界匹配（锚定字段＋边界，⛔ 拿整份 plist 做子串——路径/日志名里出现同名字样即假绿）。
#   命中集＝--commit（含 `--aging --commit`）｜--weekly（独立成词；`--verify-weekly` 不含
#   双连字符前缀故天然不命中）｜--selftest（实测会覆写 记忆琥珀/悬置周拍-<date>.md 当日备份）。
#   两种写法都要认：旧串尾 `exit 0` 与新串 `rc=$((..)); exit $rc` 透传——判据只看参数字段，
#   不看退出码语义，所以本单改 plist 不影响本判据（夹具③钉住这点）。
#   三态分流：WRITE=命中写参数→不踢；CLEAN=字段可读且确认无写参数→照踢（既有自愈能力不误伤）；
#   UNKNOWN=plist 缺失或字段读不出→按最严不踢并留痕（实测 66 个受巡 label 全有用户级 plist，
#   UNKNOWN 今天不产生漏自愈）。
HEALTH_LEDGER="[记忆共享中心]/脚本中心/logs/launchd_health_masked.log"
label_write_class() {
  local lab="$1" pl args
  pl="$HOME/Library/LaunchAgents/$lab.plist"
  [[ -f "$pl" ]] || { echo "UNKNOWN"; return; }
  args=$(/usr/libexec/PlistBuddy -c "Print :ProgramArguments" "$pl" 2>/dev/null || true)
  [[ -z "$args" ]] && { echo "UNKNOWN"; return; }
  if printf '%s' "$args" | grep -qE '(^|[[:space:];])(--commit|--weekly|--selftest)([[:space:];]|$)'; then
    echo "WRITE"
  else
    echo "CLEAN"
  fi
}
# <<< A2-SKIP-KICK-END
if [[ "$dead" =~ ^[0-9]+$ ]] && [[ "$dead" -gt 0 ]]; then
  dead_labels=$(echo "$output" | grep "🔴.*死形态" | sed 's/.*🔴 //' | sed 's/:.*//' || true)
  for label in $dead_labels; do
    [[ -z "$label" ]] && continue
    # 仅对形如 a.b.c 的合法 label 分型；dead_labels 解析出的噪声 token（如 "|"／"runs=0"／"死形态"）
    #   维持原行为（照旧尝试后被 launchctl 拒），⛔ 在本单顺手修解析器（另计缺陷，见交付报告）。
    if [[ "$label" == *.* && "$label" != *[!A-Za-z0-9._-]* ]]; then
      wcls=$(label_write_class "$label")
      if [[ "$wcls" != "CLEAN" ]]; then
        if [[ "$wcls" == "WRITE" ]]; then _why="带写副作用参数"; else _why="写面无法判定·按最严"; fi
        kickstart_results+="🔇$label 死形态·${_why}·仅报不踢; "
        mkdir -p "$(dirname "$HEALTH_LEDGER")" 2>/dev/null || true
        printf '%s | %s | SKIP_KICK %s（死形态自愈跳过，仅报不踢）\n' \
          "$(date '+%Y-%m-%d %H:%M:%S')" "$label" "$wcls" >> "$HEALTH_LEDGER" 2>/dev/null || true
        continue
      fi
    fi
    # A2 第二条腿（v1.1.0·2026-12-03）：「修复成功」不再等于 exit=0——plist 命令尾写死 exit 0 时
    #   launchd 恒记 0（实证：suspend-weekly 06:36 的 GATE:FAIL 被掩，此后两次重跑不留异常面）。
    #   先记 stderr 字节位，kickstart 后只查**本次新增**那段：err 日志不轮转，全文 grep 会把
    #   历史失败算进每次判定＝长期假红（⛔ 用假红换假绿不是根治）。
    _err=$(/usr/libexec/PlistBuddy -c "Print :StandardErrorPath" "$HOME/Library/LaunchAgents/$label.plist" 2>/dev/null || true)
    _sz0=$(stat -f "%z" "$_err" 2>/dev/null || echo 0)
    if launchctl kickstart -k "gui/$(id -u)/$label" >/dev/null 2>&1; then
      sleep 5
      new_exit=$(launchctl print "gui/$(id -u)/$label" 2>/dev/null | grep "last exit code" | head -1 | sed 's/.*= //' | tr -d ' ' || echo "?")
      _sz1=$(stat -f "%z" "$_err" 2>/dev/null || echo 0)
      _newtail=""
      if [[ "$_sz1" =~ ^[0-9]+$ ]] && [[ "$_sz0" =~ ^[0-9]+$ ]] && [[ $_sz1 -gt $_sz0 ]]; then
        _newtail=$(tail -c $((_sz1 - _sz0 + 1)) "$_err" 2>/dev/null || true)
      fi
      if [[ "$new_exit" != "0" ]]; then
        kickstart_results+="🔴$label kickstart后exit=$new_exit(需人工排查); "
      elif printf '%s' "$_newtail" | grep -q "GATE:FAIL"; then
        kickstart_results+="🔴$label exit=0但本次stderr新出GATE:FAIL(掩绿型·未真正修复,需人工); "
      else
        kickstart_results+="✅$label kickstart修复(exit=0·stderr新增段无GATE:FAIL); "
      fi
    else
      kickstart_results+="🔴$label kickstart失败; "
    fi
  done
fi

# ── 3. 写系统日志（异常详写/正常略写）──────────────────────────
# 先跑banner（输出丢弃，满足Skill流程要求）
python3 "$BANNER_SCRIPT" --mode 日写入 >/dev/null 2>&1 || true

if [[ "$dead" == "0" && "$error" == "0" && "$masked" == "0" ]]; then
  # 正常：简洁摘要
  python3 "$LOG_SCRIPT" --tool 豆包 >/dev/null 2>&1 << EOF
### launchd健康巡检（常态化·12h）
- **工具**：豆包
- **完成**：<NOW>
- **类型**：巡检
- **涉及文件**：launchd任务共${total}个
- **对话摘要**：P0-3 launchd健康巡检常态化自动运行（每12小时）
- **结论**：✅全部健康——健康${healthy}/死形态${dead}/异常${error}/日志陈旧${stale}/掩绿${masked}
- **来源**：🟢验证
- **置信度**：🟢A
EOF
  log_status="✅正常已记"
else
  # 异常：详细条目
  python3 "$LOG_SCRIPT" --tool 豆包 >/dev/null 2>&1 << EOF
### launchd健康巡检（常态化·发现异常+自动自愈）
- **工具**：豆包
- **完成**：<NOW>
- **类型**：巡检+自愈
- **涉及文件**：launchd任务共${total}个
- **对话摘要**：P0-3 launchd健康巡检常态化自动运行，发现死形态/异常任务并自动kickstart
- **结论**：⚠️发现异常——健康${healthy}/🔴死形态${dead}/🟠异常${error}/🟡日志陈旧${stale}/🔇掩绿${masked}。自动kickstart结果：${kickstart_results:-无死形态任务}。修复建议：kickstart后仍exit!=0的任务需人工排查plist配置/脚本bug；日志陈旧任务检查调度间隔是否合理；掩绿任务查 plist ProgramArguments 命令尾是否写死 'exit 0'（吞真实退出码），改透传后 bootout/bootstrap 复验，台账见 脚本中心/logs/launchd_health_masked.log。
- **来源**：🟢验证
- **置信度**：🟢A
EOF
  log_status="⚠️异常已记+自愈"
fi

# ── 4. 输出巡检结果（供launchd日志）────────────────────────────
echo "=== launchd健康巡检常态化 $(date '+%Y-%m-%d %H:%M') ==="
echo "任务: ${total} | 健康: ${healthy} | 死形态: ${dead} | 异常: ${error} | 日志陈旧: ${stale}"
echo "自愈: ${kickstart_results:-无}"
echo "日志: ${log_status}"
echo "$output" | tail -5
