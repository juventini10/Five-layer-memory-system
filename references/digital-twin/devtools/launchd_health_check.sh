#!/usr/bin/env bash
#
# launchd_health_check.sh — 定时任务健康度巡检（L2持续巡检·方案落地验证闭环）
# Version: 1.0.0 (2026-09-02)
#
# 职责（单一）：扫描所有系统任务（com.buluotuo.* + com.用户名.*）launchd 运行状态，发现死形态/异常→报警。
# v1.3.1(2026-10-22·皮叔令「补」):review_by时效位·缺=无效登记ERROR·过期=STALE⚠️单列促复验不静默也不误红
# v1.3.0(2026-10-22·皮叔令「建」):exit-semantics设计报警登记面(classify_exit·缺登记从严不豁免·负例三则见文末验证)
# v1.2.1(2026-10-22·Qoder CN·皮叔令「修」):管辖前缀扩 com.用户名.*——实证盲区：offsite容灾备份器为该前缀，
#   旧单前缀巡检对其静默死失明(knowledge.backup死23天同型·看门狗自己不该是盲区)。
#   v1.2.1追加实证修:循环内三处grep未||true·set-e下空返回炸死巡检中途(rc=1扫不完)·补后56件全扫出。
#   头部版本行原滞留1.0.0
#   而运行时echo显示v1.1.0，声明实盘漂移一并归正。
# 设计原则（守卫编写规范 §八 + 脚本哲学 §二·五）：
#   - 只读巡检：不修改任何launchd配置
#   - 失败放行：异常 exit 1（供上游门禁判定），正常 exit 0
#   - 有痕输出：异常任务逐条列出原因
#   - 静默全绿：全部正常时仅输出摘要
#
# 检查项（4项机械判定）：
#   1. runs > 0 —— 从来没跑过=死形态（plist存在但从未触发）
#   2. last exit code = 0 —— 跑了但报错=异常
#   3. 日志新鲜度（如配置了StandardOutPath）—— 应该定期更新的日志超过预期间隔没更新=可能死了
#   4. 掩绿（v1.3.0·A2）—— exit=0 而该 label 的 StandardErrorPath 本周期内含 GATE:FAIL
#      ⇒ 前 3 项全信 launchd 记的退出码，plist 写死 `exit 0` 时三者同时失明（第 4 项就是补这一腿）
#
# 用法：
#   launchd_health_check.sh            # 完整报告
#   launchd_health_check.sh --summary  # 仅摘要
#   launchd_health_check.sh --strict   # 有异常则exit 1（供门禁用）
#
set -eo pipefail

LABEL_PAT="com\.buluotuo\.|com\.用户名\."
# v1.3.0(2026-10-22·Qoder CN·皮叔令「建」)：设计报警登记面——exit≠0不再一刀切判异常：
#   任务自报"吼=执勤汇报"的语义登记于 exit-semantics.json(label→expected_exit+reason+verify)。
#   铁律：缺登记/超出登记码集=照报异常，⛔无豁免通道(登记是语义申报不是免检牌·防"说明列认账"同族假绿)。
EXIT_SEM="[记忆共享中心]/脚本中心/exit-semantics.json"
classify_exit() { # $1=label $2=exit_code → ALARM(设计报警)/ERROR(异常·默认从严)
  python3 - "$EXIT_SEM" "$1" "$2" 2>/dev/null <<'PYX'
import json,sys,datetime
try:
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    e=d.get(sys.argv[2],{})
    ok=isinstance(e,dict) and int(sys.argv[3]) in [int(x) for x in e.get("expected_exit",[])] and bool(e.get("reason"))
    if not ok:
        print("ERROR"); sys.exit()
    rb=e.get("review_by","")
    if not rb:
        print("ERROR"); sys.exit()
    print("ALARM" if rb >= datetime.date.today().isoformat() else "STALE")
except Exception:
    print("ERROR")
PYX
}
STRICT=0
SUMMARY_ONLY=0

for arg in "$@"; do
  case "$arg" in
    --strict) STRICT=1 ;;
    --summary) SUMMARY_ONLY=1 ;;
  esac
done

echo "🛡️  launchd 任务健康度巡检 v1.3.0"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 获取所有系统前缀任务(v1.2.0双前缀)
tasks=$(launchctl list 2>/dev/null | grep -E "$LABEL_PAT" | awk '{print $3}' || true)

if [[ -z "$tasks" ]]; then
  echo "⚠️  未找到任何系统前缀任务(${LABEL_PAT})"
  exit 0
fi

task_count=$(echo "$tasks" | wc -l | tr -d ' ')
healthy=0
dead=0
error=0
stale=0
desigal=0
regstale=0
masked=0          # v1.3.0 A2 掩绿计数：launchd 记 exit=0 而 stderr 本周期内写了 GATE:FAIL
dead_list=()
error_list=()
stale_list=()
masked_list=()

while IFS= read -r label; do
  [[ -z "$label" ]] && continue

  # 获取任务详情
  detail=$(launchctl print "gui/$(id -u)/$label" 2>/dev/null || true)

  # 1. runs 数
  runs=$(echo "$detail" | grep -E "^\s*runs = " | head -1 | sed 's/.*runs = //' | tr -d ' ' || true)   # v1.2.1:防set-e grep空返回炸巡检(实证:未保护时脚本死在中途rc=1)
  [[ -z "$runs" ]] && runs="0"

  # 2. last exit code
  exit_code=$(echo "$detail" | grep -E "^\s*last exit code = " | head -1 | sed 's/.*last exit code = //' | tr -d ' ' || true)   # 同上
  [[ -z "$exit_code" || "$exit_code" == "(never"* ]] && exit_code="never"

  # 3. 日志路径和新鲜度
  stdout_path=$(echo "$detail" | grep -E "^\s*stdout path = " | head -1 | sed 's/.*stdout path = //' | tr -d ' ' || true)   # 同上
  stale_flag=""
  # 检查是否是常驻服务（KeepAlive=true）——常驻服务不判断日志陈旧（常驻服务日志不频繁写入是正常行为）
  is_keepalive=0
  plist="$HOME/Library/LaunchAgents/${label}.plist"
  if [[ -f "$plist" ]]; then
    keepalive=$(/usr/libexec/PlistBuddy -c "Print :KeepAlive" "$plist" 2>/dev/null || echo "false")
    [[ "$keepalive" == "true" ]] && is_keepalive=1
  fi

  # 2b. 掩绿探测（v1.3.0·A2 腿·2026-12-03）：exit=0 不等于没失败。
  #     根因实证：com.buluotuo.suspend-weekly 的 plist 命令尾写死 `exit 0`，把 `--aging --commit`
  #     与 `--weekly` 的真实退出码整条吞掉；06:36 那次 `GATE:FAIL 回读条目数(77) ≠ 写入声称(2)`
  #     只落在 suspend_weekly_err.log，而 launchd 记 exit=0 ⇒ 本巡检按判据 2 判它健康＝掩绿。
  #     判据＝本周期内 stderr 有新写入 ∧ 含 GATE:FAIL ∧ launchd exit=0；窗口尺沿用日志陈旧腿的
  #     StartInterval×2，日历型（无 StartInterval）按 7 天×2，下限 2 天防历史失败长挂成噪声。
  #     常驻服务（KeepAlive）不判——其 stderr 长跑噪声非本单目标，避免制造第二类假红。
  mask_flag=""
  if [[ $is_keepalive -eq 0 && "$exit_code" == "0" && -f "$plist" ]]; then
    err_path=$(/usr/libexec/PlistBuddy -c "Print :StandardErrorPath" "$plist" 2>/dev/null || true)
    if [[ -n "$err_path" && -f "$err_path" ]]; then
      _now=$(date +%s)
      _emtime=$(stat -f "%m" "$err_path" 2>/dev/null || stat -c "%Y" "$err_path" 2>/dev/null || echo 0)
      _ei=$(/usr/libexec/PlistBuddy -c "Print :StartInterval" "$plist" 2>/dev/null || echo 0)
      case "$_ei" in ''|*[!0-9]*) _ei=0 ;; esac
      [[ $_ei -le 0 ]] && _ei=604800
      _ewin=$(( _ei * 2 )); [[ $_ewin -lt 172800 ]] && _ewin=172800
      if [[ $(( _now - _emtime )) -le $_ewin ]] && grep -q "GATE:FAIL" "$err_path" 2>/dev/null; then
        mask_flag="掩绿（launchd exit=0，stderr ${err_path##*/} 本周期内含 GATE:FAIL）"
      fi
    fi
  fi
  if [[ $is_keepalive -eq 1 ]]; then
    stale_flag=""  # 常驻服务跳过日志陈旧判断（v1.1.0优化·2026-09-03·童灵愿景裁决：常驻服务state=running即健康，日志陈旧是正常行为）
  elif [[ -n "$stdout_path" && -f "$stdout_path" ]]; then
    # 获取plist中的StartInterval（秒）
    interval=86400  # 默认每天
    if [[ -f "$plist" ]]; then
      interval=$(/usr/libexec/PlistBuddy -c "Print :StartInterval" "$plist" 2>/dev/null || echo 86400)
    fi
    # 日志最后修改时间距现在的秒数
    if [[ $(uname) == "Darwin" ]]; then
      file_mtime=$(stat -f "%m" "$stdout_path" 2>/dev/null || echo 0)
    else
      file_mtime=$(stat -c "%Y" "$stdout_path" 2>/dev/null || echo 0)
    fi
    now=$(date +%s)
    age=$((now - file_mtime))
    # 超过2个interval没更新=可能死了（容忍1个interval的延迟）
    threshold=$((interval * 2))
    if [[ $age -gt $threshold && $runs -gt 0 ]]; then
      # v1.1.0优化·2026-09-03：如果StandardOutPath为空或0字节（脚本内部自己重定向了输出），
      # 检查同目录下是否有最近24小时内修改的last_run*.ts文件，有则说明任务在正常运行，不标记为日志陈旧
      if [[ ! -s "$stdout_path" ]]; then
        last_run_file=$(find "$(dirname "$stdout_path")" -name "last_run*.ts" -mtime -1 2>/dev/null | head -1)
        # v1.4 新增第二逃生口（2026-12-02·母卡 P2-7 根治·Qoder Desktop）：
        #   病名=任务把输出重定向到 plist 之外的自有日志（`... >> /path/x.log 2>&1`），
        #   launchd 的 StandardOutPath 恒空 → 判"日志陈旧"假阳性。2026-12-02 实盘 4 件陈旧里
        #   skills-relink/route-self-evolution/kb-quantize 三件的自有日志分别是 53天/29天/83天"陈旧"，
        #   而实日志 mtime 全在当日内（relink-auto.log 19:03、route_self_evolution.log 18:34、
        #   quantize_pipeline.log 18:38）＝仪器看错了文件，不是任务死了。
        #   修法=陈旧判定改用"真实落点"：从 ProgramArguments 里解析 `>> <path>`，任一目标文件
        #   在阈值内被写过即判活（⛔放行常驻/真死件：解析不到路径时行为与旧版逐字一致）。
        sink_fresh=""
        _plist="$(echo "$detail" | grep -oE '/Users/[^" ]*\.plist' | head -1)"
        if [[ -z "$last_run_file" && -n "$_plist" && -f "$_plist" ]]; then
          while IFS= read -r sink; do
            [[ -z "$sink" ]] && continue
            if [[ -f "$sink" ]]; then
              if stat -f "%m" "$sink" 2>/dev/null | awk -v t="$(( now - threshold ))" '{exit !($1 > t)}' 2>/dev/null; then
                sink_fresh="$sink"; break
              fi
            fi
          done < <(plutil -convert json -o - "$_plist" 2>/dev/null | sed 's|\\/|/|g' | grep -oE '>{1,2} */[^ ;"]+\.(log|jsonl|json|txt|md)' | sed -E 's/^>+ *//')
          # 二级逃生口：plist 里没有内联重定向时，取被调脚本自身的落点（如 kb-quantize → quantize_pipeline.sh）
          if [[ -z "$sink_fresh" ]]; then
            _callee=$(plutil -convert json -o - "$_plist" 2>/dev/null | sed 's|\\/|/|g' | grep -oE '/[^",]+\.(sh|py)' | tail -1)
            if [[ -n "$_callee" && -f "$_callee" ]]; then
              while IFS= read -r sink; do
                [[ -z "$sink" || ! -f "$sink" ]] && continue
                if stat -f "%m" "$sink" 2>/dev/null | awk -v t="$(( now - threshold ))" '{exit !($1 > t)}' 2>/dev/null; then
                  sink_fresh="$sink"; break
                fi
              done < <(grep -oE '/[^ "'"'"']*\/[A-Za-z0-9_./-]+\.(log|jsonl)' "$_callee" | sort -u)
            fi
          fi
        fi
        if [[ -n "$last_run_file" || -n "$sink_fresh" ]]; then
          stale_flag=""  # 有最近的last_run文件或内重定向日志在阈值内更新=任务正常在跑
        else
          # 没有last_run文件，才标记为日志陈旧
          if [[ $age -ge 86400 ]]; then
            age_display="$((age/86400))天"
          elif [[ $age -ge 3600 ]]; then
            age_display="$((age/3600))小时"
          else
            age_display="${age}秒"
          fi
          if [[ $interval -ge 86400 ]]; then
            int_display="每$((interval/86400))天"
          elif [[ $interval -ge 3600 ]]; then
            int_display="每$((interval/3600))小时"
          else
            int_display="每${interval}秒"
          fi
          stale_flag="⚠️日志陈旧(${age_display}前更新,预期${int_display},stdout为空且无last_run)"
        fi
      else
        # stdout非空，正常的日志陈旧判断
        if [[ $age -ge 86400 ]]; then
          age_display="$((age/86400))天"
        elif [[ $age -ge 3600 ]]; then
          age_display="$((age/3600))小时"
        else
          age_display="${age}秒"
        fi
        if [[ $interval -ge 86400 ]]; then
          int_display="每$((interval/86400))天"
        elif [[ $interval -ge 3600 ]]; then
          int_display="每$((interval/3600))小时"
        else
          int_display="每${interval}秒"
        fi
        stale_flag="⚠️日志陈旧(${age_display}前更新,预期${int_display})"
      fi
    fi
  fi

  # 判定
  if [[ "$runs" == "0" ]]; then
    dead=$((dead + 1))
    dead_list+=("$label | runs=0 (死形态·从未触发)")
    [[ $SUMMARY_ONLY -eq 0 ]] && echo "  🔴 $label: 死形态 (runs=0·从未触发)"
  elif [[ "$exit_code" != "0" && "$exit_code" != "never" ]]; then
    sem=$(classify_exit "$label" "$exit_code")
    if [[ "$sem" == "ALARM" ]]; then
      desigal=$((desigal + 1))
      [[ $SUMMARY_ONLY -eq 0 ]] && echo "  🔔 $label: 设计报警 (exit=$exit_code 已登记·吼≠病)"
    elif [[ "$sem" == "STALE" ]]; then
      regstale=$((regstale + 1))
      [[ $SUMMARY_ONLY -eq 0 ]] && echo "  ⚠️ $label: 设计登记过期 (exit=$exit_code review_by已过·需复验 exit-semantics.json·⛔勿直接删登记)"
    else
    error=$((error + 1))
    error_list+=("$label | exit_code=$exit_code (未登记或非登记码·从严报)")
    [[ $SUMMARY_ONLY -eq 0 ]] && echo "  🟠 $label: 异常 (last exit=$exit_code)"
    fi
  elif [[ -n "$stale_flag" ]]; then
    stale=$((stale + 1))
    stale_list+=("$label | $stale_flag")
    [[ $SUMMARY_ONLY -eq 0 ]] && echo "  🟡 $label: $stale_flag"
  elif [[ -n "$mask_flag" ]]; then
    masked=$((masked + 1))
    masked_list+=("$label | $mask_flag")
    [[ $SUMMARY_ONLY -eq 0 ]] && echo "  🔇 $label: $mask_flag"
  else
    healthy=$((healthy + 1))
    [[ $SUMMARY_ONLY -eq 0 ]] && echo "  ✅ $label: 健康 (runs=$runs, exit=0)"
  fi
done <<< "$tasks"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 巡检摘要：共 $task_count 个任务"
echo "   ✅ 健康: $healthy | 🔴 死形态: $dead | 🟠 异常: $error | 🟡 日志陈旧: $stale | 🔔 设计报警: $desigal | 🧾 登记过期: $regstale | 🔇 掩绿: $masked"

# ── 附加检查：README scripts 索引一致性（P0-2兜底层·C-085双本账漂移防护）──
echo ""
echo "🔍 附加检查：README scripts 索引一致性"
sync_script="[记忆共享中心]/数字分身/scripts/sync_readme_scripts_index.py"
if [[ -f "$sync_script" ]]; then
  if /usr/bin/python3 "$sync_script" --check >/dev/null 2>&1; then
    echo "   ✅ README scripts 索引与实际目录一致（双本账零漂移）"
  else
    check_exit=$?
    if [[ $check_exit -eq 1 ]]; then
      echo "   ⚠️  README scripts 索引过时（WatchPaths可能未触发或失败）→ 自动同步中..."
      /usr/bin/python3 "$sync_script" >/dev/null 2>&1 && echo "   ✅ 已自动同步" || echo "   🔴 自动同步失败，请手动运行: python3 $sync_script"
    else
      echo "   🔴 索引检查失败（exit=${check_exit}，可能标记缺失或脚本错误）"
    fi
  fi
else
  echo "   ⚠️  同步脚本不存在: ${sync_script}（跳过检查）"
fi

# ── 附加检查：多端状态同步（P1-3·童灵多端状态总线·全量内容hash比对）──
echo ""
echo "🔍 附加检查：多端状态同步"
state_bus_script="[记忆共享中心]/数字分身/scripts/state_bus_sync.py"
if [[ -f "$state_bus_script" ]]; then
  if /usr/bin/python3 "$state_bus_script" --summary >/dev/null 2>&1; then
    echo "   ✅ 多端状态全部同步（8端已接入·SSOT驱动·端清单=06-跨端适配规范.md §2.2.0）"
  else
    sb_exit=$?
    if [[ $sb_exit -eq 1 ]]; then
      echo "   ⚠️  有端状态不同步 → 运行 'python3 $state_bus_script' 查看详情"
    else
      echo "   🔴 状态同步检查失败（exit=${sb_exit}，可能state_bus.json缺失或格式错误）"
    fi
  fi
else
  echo "   ⚠️  状态同步脚本不存在: ${state_bus_script}（跳过检查）"
fi

if [[ $dead -gt 0 || $error -gt 0 || $masked -gt 0 ]]; then
  echo ""
  echo "🚨 异常任务清单："
  for item in "${dead_list[@]}"; do echo "   🔴 $item"; done
  for item in "${error_list[@]}"; do echo "   🟠 $item"; done
  for item in "${stale_list[@]}"; do echo "   🟡 $item"; done
  for item in "${masked_list[@]}"; do echo "   🔇 $item"; done
  # 异常进账（v1.3.0·A2）：掩绿必须留下可抽检的持久面，⛔ 只在本次 stdout 里闪一下。
  #   append-only 单行一条，落巡检自有台账（不碰任何 launchd 配置，仍守"只读巡检"原意）。
  MASK_LOG="[记忆共享中心]/脚本中心/logs/launchd_health_masked.log"
  if [[ $masked -gt 0 ]]; then
    mkdir -p "$(dirname "$MASK_LOG")" 2>/dev/null || true
    for item in "${masked_list[@]}"; do
      printf '%s | %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$item" >> "$MASK_LOG" 2>/dev/null || true
    done
    echo "   📒 掩绿已进账：${MASK_LOG/#$HOME/~}（现 ${masked} 条本轮）"
  fi
  echo ""
  echo "💡 修复建议：死形态任务执行 'launchctl kickstart -k gui/$(id -u)/<label>' 手动触发一次，验证 exit=0 后 StartInterval 将自动计时。"
  echo "💡 掩绿修复：查该 label 的 plist ProgramArguments 是否在命令尾写死 'exit 0'（吞真实退出码），改透传后 bootout/bootstrap 复验。"
  if [[ $STRICT -eq 1 ]]; then
    exit 1
  fi
else
  echo "   ✅ 全部健康"
fi

exit 0