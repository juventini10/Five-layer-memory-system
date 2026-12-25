#!/bin/bash
# amber_fswatch_wrapper.sh — 记忆琥珀监听真源（macOS · 加固版，Intel + Apple Silicon 通用）
# ─────────────────────────────────────────────────────────────
# 修复真机问题：
#   ① fswatch 路径硬编码 /usr/local/bin/fswatch → Apple Silicon 在 /opt/homebrew/bin 失效
#      对策：command -v 优先，再依次探 /opt/homebrew/bin(M) 与 /usr/local/bin(Intel)
#   ② fswatch 是外部依赖，没装就静默不备份
#      对策：探测不到 fswatch → 自动退回「轮询模式」（与 Windows amber-watch.ps1 同哲学，零依赖）
#   ③ 记忆中心路径写死
#      对策：AMBER_MC 环境变量优先，默认 $HOME/[记忆共享中心]
# ─────────────────────────────────────────────────────────────
# 测试用环境变量：
#   AMBER_MC         记忆中心根
#   AMBER_INTERVAL   轮询间隔秒（默认 15，仅轮询模式用）
#   AMBER_ONCE=1     只跑一轮就退出（轮询模式，功能测试用）
#   AMBER_MAXSEC     最长运行秒数（0=永久）
#   AMBER_NO_FSWATCH=1  强制走轮询（测试回退路径用）

set -u

HOMEDIR="${HOME}"
MC="${AMBER_MC:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
# P13#3 根治（2026-10-19·真库泄监）：无 AMBER_MC 时靠脚本自定位——launchd 语境下
# 该回退可算出真实档案库并静默监听。保留回退（作者机设计）但必须显形告警 + 拒 HOME 缺省。
if [ -z "${AMBER_MC:-}" ]; then
  echo "[WARN] AMBER_MC 未注入，回退自定位 MC=${MC}（launchd 拉起必须经 plist 注入 AMBER_MC+HOME·P13#3）" >&2
fi
# P13#1：端配置根（谁调用谁定根·step3-done 单一权威，⛔写死 .workbuddy 全端默认）
_CFGROOT=""
if [ -f "$MC/.install/step3-done.md" ]; then
  _CFGROOT="$(grep -m1 '^CONFIG_ROOT=' "$MC/.install/step3-done.md" 2>/dev/null | cut -d= -f2)"
  _CFGROOT="${_CFGROOT/#\~/$HOMEDIR}"
fi
ENGINE="$MC/记忆琥珀/engine"
BACKUP_SCRIPT="$ENGINE/amber_backup.sh"
# 命名迁移探针（2026-12-24 归口轮）：发布链是下划线族（amber_backup.sh，其 [记忆共享中心]
#   占位符由安装器替换，⛔本端不手改）；尚未走安装链升级的机器只有连字符 legacy 件，
#   故此处回退到它——**只回退文件选择，⛔不复制两份逻辑**。下划线件到位后探针自动失效。
if [ ! -f "$BACKUP_SCRIPT" ] && [ -f "$ENGINE/amber-backup.sh" ]; then
  BACKUP_SCRIPT="$ENGINE/amber-backup.sh"
fi
LOG_DIR="$ENGINE/logs"
# 日志目录先建（2026-12-24 根治·从 legacy 版移植）：目录不存在时 bash 的 redirect 失败
#   信息会绕过行内 2>/dev/null 落进 stderr，而告警本体丢失＝信号没有消费者。
[ -d "$LOG_DIR" ] || mkdir -p "$LOG_DIR"
WATCH_LOG="$LOG_DIR/amber-watch.log"
HEARTBEAT="$LOG_DIR/amber-watch.heartbeat"
LOCK_FILE="/tmp/amber-fswatch-debounce_$(printf '%s' "$MC" | shasum -a 256 | cut -c1-8).lock"
DEBOUNCE_SEC=3
INTERVAL="${AMBER_INTERVAL:-15}"

mkdir -p "$LOG_DIR"

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >>"$WATCH_LOG"; }

# 启动截断（zhangyan#8·2026-10-26）：守护日志超5MB保留尾1000行，防无界增长
# （实现承 amber_backup.sh log() 同款：cat 截断不删 inode·多写者 O_APPEND 安全）
if [ -f "$WATCH_LOG" ]; then
  _sz=$(wc -c < "$WATCH_LOG" 2>/dev/null | tr -d ' ')
  if [ "${_sz:-0}" -gt 5242880 ]; then
    tail -n 1000 "$WATCH_LOG" > "$WATCH_LOG.rot.$$" 2>/dev/null \
      && cat "$WATCH_LOG.rot.$$" > "$WATCH_LOG" 2>/dev/null
    rm -f "$WATCH_LOG.rot.$$" 2>/dev/null
  fi
fi

# ── 监听面收窄根治（2026-10-28·Qoder CN·向 Win amber-watch.ps1 白名单语义对齐）──
# 病根：整目录监听端配置根（~/.workbuddy 等）把守护/工具高频自写文件
#   （automation.log/心跳/cache）算成变化 → 备份风暴（作者机实证单日 10,881 条 .bak）。
# 新语义：监听面=白名单本体（amber-whitelist.txt 单一真源，文件级）；
#   白名单缺失/为空时回退原目录级清单（兼容旧装机态）。
WHITELIST="$MC/记忆琥珀/engine/amber-whitelist.txt"
WHITELIST_FILES=()
if [ -f "$WHITELIST" ]; then
  while IFS= read -r _wl_line; do
    case "$_wl_line" in ''|\#*) continue ;; esac
    _wl_real="${_wl_line%%#*}"
    _wl_real="$(echo "$_wl_real" | xargs)"
    [ -z "$_wl_real" ] && continue
    # 尾斜杠归一（fswatch 对带尾斜杠路径报 unpath 退出·目录级受保条目如 [日记仓库]/ 必踩）
    while [ -n "$_wl_real" ] && [ "$_wl_real" != "/" ] && [ "${_wl_real%/}" != "$_wl_real" ]; do _wl_real="${_wl_real%/}"; done
    _wl_real="${_wl_real/#\~/$HOMEDIR}"  # `~/` 条目兜底展开（同 amber_backup.sh 路径归一 C01）
    # [端配置根] 端映射（同 amber_backup.sh P13#1 语义·谁调用谁定根）
    case "$_wl_real" in *"[端配置根]"*) _wl_real="${_wl_real/\[端配置根\]/${_CFGROOT:-$HOMEDIR/.workbuddy}}" ;; esac
    case "$_wl_real" in "$MC/记忆琥珀"/*) continue ;; esac  # ⛔递归监听备份落点
    # 白名单失效路径必须显形（2026-12-24 从 legacy 版移植：此前该告警只存在于 legacy，
    #   发布面没有 ⇒ 新装机用户的死条目永远静默。自检端点是设计性不存在，豁免。
    if [ ! -e "$_wl_real" ]; then
      case "$_wl_real" in *自检端点*) : ;; *)
        echo "$(date +%Y-%m-%dT%H:%M:%S) ⚠️ 白名单失效路径: $_wl_real" >>"$LOG_DIR/amber-whitelist-drift.log" 2>/dev/null || true ;;
      esac
    fi
    WHITELIST_FILES+=("$_wl_real")
  done < "$WHITELIST"
fi
# 回退目录清单（仅白名单缺失/为空时用·旧语义）
PATHS_DIR=(
  "${_CFGROOT:-$HOMEDIR/.workbuddy}"
  "$MC/核心层"
  "$MC/潜意识层"
  "$MC/情境层"
  "$MC/记忆规则"
  "$MC/成就系统/scripts"
  "$MC/技能配置/daily-buddy"
  "$MC/技能配置/good-good-study"
  "$MC/技能配置/shall-we-talk"
  "$MC/技能配置/triwich"
  "$MC/技能配置/clock-loop"
  "$MC/技能配置/growth-box"
  "$MC/技能配置/awaken-memory-system"
  "$MC/技能配置/sucair"
  "$MC/技能配置/system-logger"
  "$MC/技能配置/meta-aletheia"
)
if [ ${#WHITELIST_FILES[@]} -gt 0 ]; then
  PATHS=("${WHITELIST_FILES[@]}")
else
  # ⚠️ 2026-11-01 D14 bash 变量名绑定修复（自引入缺陷·全端扫描实锤）：WHITELIST 变量名后紧跟
  #    全角右括号 ⇒ bash 在 UTF-8 locale 下把全角首字节并入变量名 ⇒ 实际引用的是另一个未定义
  #    变量名（WHITELIST 加全角括号）⇒ 本脚本 set -u ⇒ **白名单文件缺失这条分支必崩**（回退目录级监听失效）。
  #    修法＝凡「变量后紧跟非 ASCII」一律改花括号 `${VAR}`。
  log "⚠️ 白名单不可用（${WHITELIST}），回退目录级监听（面偏宽）"
  PATHS=("${PATHS_DIR[@]}")
fi

# P13#3② 监听清单显形（泄监可见即可拦）
log "实际监听对象候选清单（对账用·P13·收窄版）：${PATHS[*]}"
# 存在性过滤：文件级条目用 [ -e ]（收窄根治·原 [ -d ] 会把单文件判不存在）
EXIST_PATHS=()
for p in "${PATHS[@]}"; do
  [ -e "$p" ] && EXIST_PATHS+=("$p")
done
# 最终态显形（收窄根治配套：候选→实监听差值=白名单-文件系统漂移面，可见即可拦）
log "实际监听对象最终清单（${#EXIST_PATHS[@]}/${#PATHS[@]} 入监）：${EXIST_PATHS[*]}"

run_backup() {
  if [ ! -f "$BACKUP_SCRIPT" ]; then
    log "错误：备份脚本不存在 $BACKUP_SCRIPT"
    return
  fi
  nohup bash "$BACKUP_SCRIPT" >>"$LOG_DIR/amber-fswatch.out.log" 2>&1 &
}

# ── fswatch 路径探测（Intel + Apple Silicon 通用） ──
detect_fswatch() {
  if [ -n "${AMBER_NO_FSWATCH:-}" ]; then echo ""; return; fi
  local c
  c="$(command -v fswatch 2>/dev/null)"; [ -n "$c" ] && { echo "$c"; return; }
  for cand in /opt/homebrew/bin/fswatch /usr/local/bin/fswatch; do
    [ -x "$cand" ] && { echo "$cand"; return; }
  done
  echo ""
}
FSWATCH="$(detect_fswatch)"

# 心跳（30 秒一次，供只读判活）
( while true; do date '+%Y-%m-%d %H:%M:%S' >"$HEARTBEAT"; sleep 30; done ) &
HEARTBEAT_PID=$!
trap 'kill $HEARTBEAT_PID 2>/dev/null' EXIT

START_TS=$(date +%s)
maxsec_reached() {
  [ "${AMBER_MAXSEC:-0}" -gt 0 ] || return 1
  [ $(( $(date +%s) - START_TS )) -ge "${AMBER_MAXSEC:-0}" ]
}

if [ ${#EXIST_PATHS[@]} -eq 0 ]; then
  log "错误：没有可监听的目录（MC=${MC}）"
  exit 1
fi

# ═══ 模式 A：fswatch 事件监听（有 fswatch 时） ═══
if [ -n "$FSWATCH" ]; then
  log "=== 记忆琥珀监听启动（fswatch 模式，${FSWATCH}，${#EXIST_PATHS[@]} 个目录）==="
  rm -f "$LOCK_FILE"
  "$FSWATCH" -0 -l 2 -r "${EXIST_PATHS[@]}" | while IFS= read -r -d '' _event; do
    [ -f "$LOCK_FILE" ] && continue
    touch "$LOCK_FILE"
    ( sleep "$DEBOUNCE_SEC"; rm -f "$LOCK_FILE" ) &
    run_backup
  done
  exit 0
fi

# ═══ 模式 B：轮询回退（无 fswatch，与 Windows 同哲学，零依赖） ═══
log "=== 记忆琥珀监听启动（轮询回退模式 interval=${INTERVAL}s，未检测到 fswatch，${#EXIST_PATHS[@]} 个目录）==="
snapshot() {
  # 输出所有文件的 路径:mtime:size，供比对；噪音排除（.log/缓存/临时件不算"要备份的变化"·Win 同判据 2026-10-08）
  find "${EXIST_PATHS[@]}" -type f 2>/dev/null -exec stat -f '%N:%m:%z' {} + 2>/dev/null \
    | grep -vE '\.log:|__pycache__|\.DS_Store|\.tmp:' | sort
}
PREV=""
FIRST=1
while true; do
  CUR="$(snapshot)"
  if [ "$FIRST" -eq 1 ]; then
    FIRST=0                      # 首轮建基线，不触发
  elif [ "$CUR" != "$PREV" ]; then
    log "检测到变化，触发备份"
    run_backup
  fi
  PREV="$CUR"
  date '+%Y-%m-%d %H:%M:%S' >"$HEARTBEAT"
  [ -n "${AMBER_ONCE:-}" ] && { log "AMBER_ONCE 已设置，跑完一轮退出"; break; }
  maxsec_reached && { log "达到 AMBER_MAXSEC，退出"; break; }
  sleep "$INTERVAL"
done
