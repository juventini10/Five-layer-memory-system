#!/usr/bin/env bash
# panel_live_watch.sh — 面板实时化守护（2026-08-21·愿景: 全自动化·刷新即最新）
# fswatch 监听数据源变化 → 防抖 5s → 自动重渲染 panel_live.html
# 让"已接/缺多少 + 四方向指标读数"随数据源变化自动更新，不依赖人记得手动跑 panel_snapshot.py
# v0.2（2026-08-22·你裁定"看板必须先自动化"·补全自动闭环到源头）：
#   原始数据源（免疫复发记录/规范反哺日志/变更日志/guard 日志）变化 → 幂等重算 evolution json → 重渲染
#   refresh_evolution_data 由"当日json缺失才补"改为"总是重算"（原始日志一写面板即最新·愿景①落地）
set -u
# 2026-09-27 童灵根治：launchd 环境精简 PATH（无 /usr/local/bin）→ command -v fswatch 失败 →
# 静默降级 30s 轮询。此前 fswatch 一直在跑纯因旧进程继承了手工会话环境——kickstart/重启即打回降级。
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"

# PYTHON 启动前用 env -u 清污染（Trae Work shell 注入 PYTHONHOME/PYTHONPATH，直接调会报 encodings 缺失）
run_py() { env -u PYTHONHOME -u PYTHONPATH python3 "$@"; }
# 2026-10-26 可达性对齐（端用户全功能可用为判据）：
#   病根＝本件把「记忆中心名 + 子目录层级」两件事写死（家目录下的记忆中心字面目录、脚本中心子目录层级…），
#   而安装器 ①生成脚本中心 是**平铺**复制到 <MC>/脚本中心/ 根（子目录层级不交付），
#   端用户机上这些路径必 FileNotFoundError；作者机上又确实存在子目录布局——单边写死两边必坏一边。
#   修法＝先解析 MC 根（env 优先），再按「子目录 → 平铺」双候选回落，两边同时成立；⛔不猜、找不到就显形。
_self_mc() {  # 按脚本真实路径向上找名为 脚本中心 的目录，取其父目录
  local d
  d="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || return 1
  while [ "$d" != "/" ]; do
    [ "$(basename "$d")" = "脚本中心" ] && { dirname "$d"; return 0; }
    d="$(dirname "$d")"
  done
  return 1
}
MC_ROOT="${MEMORY_CENTER:-${BULUOTUO_MC:-$(_self_mc || true)}}"
if [ -z "$MC_ROOT" ] || [ "${MC_ROOT#/}" = "$MC_ROOT" ]; then
  echo "[panel_live_watch][FATAL] 记忆共享中心根必须为绝对路径（env MEMORY_CENTER/BULUOTUO_MC 未设且自定位失败）⇒ 退出，⛔不猜路径" >&2
  exit 3
fi
LOG="$MC_ROOT/脚本中心/logs/panel_live_watch.log"

if [ "${1:-}" = "--probe" ]; then
  printf 'MC_ROOT=%s\nLOG=%s\n' "$MC_ROOT" "$LOG"
  exit 0
fi

resolve_py() {  # $1=子目录相对路径（作者机布局） $2=文件名（端用户机平铺布局）
  local sub="$1" base="$2" cand
  for cand in "$MC_ROOT/脚本中心/$sub/$base" "$MC_ROOT/脚本中心/$base"; do
    [ -f "$cand" ] && { printf '%s\n' "$cand"; return 0; }
  done
  cand=$(find "$MC_ROOT/脚本中心" -maxdepth 3 -name "$base" -type f 2>/dev/null | head -1)
  [ -n "$cand" ] && { printf '%s\n' "$cand"; return 0; }
  echo "[panel_live_watch][WARN] 未定位 ${base}（脚本中心下三档候选均缺）⇒ 该环节跳过并显形" >&2
  return 1
}
PANEL_PY=$(resolve_py "内容创作" "panel_snapshot.py" || true)
# 2026-11-04 告警出口同治：装机面 ①生成脚本中心 是**平铺**的，告警件落 <MC>/脚本中心/panel_alert.sh，
#   而调用行原硬编 内容创作/ 子目录 ⇒ 端用户机上"喊不出去"的通道本身第二次静默死（与 2026-10-26 同病）。
#   修法＝与 PANEL_PY 同走 resolve_py 三档候选（子目录→平铺→find），⛔不再写死层级。
ALERT_SH=$(resolve_py "内容创作" "panel_alert.sh" || true)
EVO_PY=$(resolve_py "记忆蒸馏" "evolution_deviation.py" || true)
# 2026-09-27 童灵根治：渲染后必须补碰撞合并——panel_snapshot 重渲染会整体覆盖 HTML，
# 冲掉 07:30 链 merge_collision_viz.py 合并的碰撞仪表盘（幂等，重复跑安全）
MERGE_PY="$MC_ROOT/可视化呈现/scripts/merge_collision_viz.py"
# 2026-10-26 五环节环P3：认知盲区轴模块同病同治——重渲染覆盖HTML，注入器必须同链补跑（幂等·重复安全）
MERGE2_PY="$MC_ROOT/可视化呈现/scripts/merge_suspend_axis.py"
MERGE3_PY="$MC_ROOT/可视化呈现/scripts/merge_twin_axis.py"

# 2026-12-10 原子发布（根治"数字分身板块时有时无"）：
#   病根＝重渲染链分 4 步各写一次活面板（snapshot 重写整页→collision→suspend→twin 才把板块补回），
#   中间 0.3~1.2s 活面板里 twin 板块整个不存在；任何此刻打开/刷新的人看到的就是"数据不显示"。
#   修法＝全链写 build 副本，四步全绿才 mv（同目录 rename 原子）覆盖活面板，读者永远只看到完整态。
PANEL_HTML="$MC_ROOT/可视化呈现/panel_live.html"
PANEL_BUILD="$PANEL_HTML.build"
render_panel() {
  PANEL_TARGET="$PANEL_BUILD" run_py "$PANEL_PY" && \
  PANEL_TARGET="$PANEL_BUILD" run_py "$MERGE_PY" && \
  PANEL_TARGET="$PANEL_BUILD" run_py "$MERGE2_PY" && \
  PANEL_TARGET="$PANEL_BUILD" run_py "$MERGE3_PY" && \
  mv -f "$PANEL_BUILD" "$PANEL_HTML"
}

mkdir -p "$(dirname "$LOG")"

# 监听目标：平台 settings + SSOT 文档 + 指标 json + 原始数据源（免疫/抗体/变更/guard 日志）
# 覆盖全链路：原始日志变化 → refresh evolution json → 重渲染面板（真·全自动·愿景①）
WATCH=(
  "$HOME/.workbuddy/settings.json"
  "$HOME/.workbuddy-ai/settings.json"
  "$HOME/.qoder-cn/settings.json"
  "$HOME/.qoder/settings.json"
  "$MC_ROOT/记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/01-脚本架构设计通用规范.md"
  "$MC_ROOT/记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/04-跨端接入指南.md"
  "$MC_ROOT/自定义层/待完成工作/okr_quarter.json"
  "$MC_ROOT/脚本中心/logs/runtime/"
  "$MC_ROOT/成长箱/免疫复发记录.md"
  "$MC_ROOT/成长箱/experience/规范反哺日志.md"
  "$MC_ROOT/变更日志.md"
  "$MC_ROOT/脚本中心/logs/"
)

echo "[panel_live_watch] 启动 $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG"

# 演化数据刷新：总是幂等重算当日 json（原始日志变化→重算→渲染·真全自动，非"缺失才补"）
refresh_evolution_data() {
  [ -n "$EVO_PY" ] && run_py "$EVO_PY" >> "$LOG" 2>&1
}

# 变更事件 → 防抖 5s → 先重算当日指标再重渲染（防编辑中途多次触发）
on_change() {
  sleep 5
  refresh_evolution_data
  if render_panel >> "$LOG" 2>&1; then
    echo "[panel_live_watch] 重渲染 $(date '+%H:%M:%S') 数据源变更自动刷新" >> "$LOG"
  else
    echo "[panel_live_watch] 重渲染失败 $(date '+%H:%M:%S')" >> "$LOG"
    # v0.3（2026-10-07 野根根治轮·QoderCN）：失败必须显形——原只记日志=静默崩 4 小时无人喊
    # 2026-11-03 路径同源回扫根治：原内嵌 -c 的单引号使 $MC_ROOT 兜底成字面量→import 必炸→显形通道自身静默死（实测 log 末行 ModuleNotFoundError）；改走 panel_alert.sh 自定位 helper
    # 2026-12-10 同处修正：原 if 挂在 &&/|| 链后属无条件执行（成功也告警）→ 收进失败分支
    if [ -n "${ALERT_SH:-}" ]; then
      # 2026-11-04 同治第二处：helper 自己回退到 $HOME/个人AI档案（装机端必不存在），
      #   而本件已用 env→自定位把 MC_ROOT 解析对了 ⇒ 显式传 MEMORY_CENTER，⛔让告警件二次猜根。
      MEMORY_CENTER="$MC_ROOT" bash "$ALERT_SH" "刷新守护" "panel_live_watch 重渲染失败·活面板停摆（详见 脚本中心/logs/panel_live_watch.log 末行）" >> "$LOG" 2>&1 || true
    else
      # 告警出口自身不可达 → 至少把"没喊出去"这件事写进日志（⛔静默死正是 v0.3 与 11-03 两轮根治的对象）
      echo "[panel_live_watch][WARN] panel_alert.sh 不可达 ⇒ 本次告警只落日志，未弹提示" >> "$LOG"
    fi
  fi
}

# 冷启动自愈：守护拉起即重算当日指标并初始渲染，保证"打开网页即最新"
refresh_evolution_data
if render_panel >> "$LOG" 2>&1; then
  echo "[panel_live_watch] 初始渲染 $(date '+%H:%M:%S')" >> "$LOG"
else
  echo "[panel_live_watch] 初始渲染失败 $(date '+%H:%M:%S')" >> "$LOG"
fi

# 只响应真正的指标数据源更新：指标 json / okr / settings / SSOT + 原始数据源
# （免疫复发记录/规范反哺日志/变更日志/guard 日志 → 触发 evolution 重算 + 重渲染）
# 双保险：
#  ① fswatch 层 include 正则（OR 集）——提前丢弃无关事件，消洪峰
#  ② should_render 后缀过滤（降级/兜底）——防 include 覆盖不足漏判
# include 是全局作用于所有 WATCH 路径，必须用 OR 集覆盖全部数据源模式，否则精确文件被误滤
FIND_REGEX='(evolution_deviation_.*\.json$|okr_quarter\.json$|settings\.json$|01-脚本架构设计通用规范\.md$|04-跨端接入指南\.md$|免疫复发记录\.md$|规范反哺日志\.md$|变更日志\.md$|platform_adaptation_check\.log$)'

should_render() {
  local changed="$1"
  case "$changed" in
    # 2026-12-10 自激环根治：evolution_deviation_*.json 是本链自己的产物（refresh_evolution_data 写它），
    # 而 logs/runtime/ 也在 WATCH 域内 → 写产物→触发重渲染→再写产物 = 每 16s 无限重写面板。
    # 产物不是数据源：只认上游原始日志（免疫复发/规范反哺/变更日志/GUARD 日志）触发的重算。
    *"logs/runtime/evolution_deviation_"*)
      return 1 ;;
    *"okr_quarter.json"|*"evolution_deviation_"*.json|*.workbuddy/settings.json|*.workbuddy-ai/settings.json|*.qoder-cn/settings.json|*.qoder/settings.json|*"01-脚本架构设计通用规范.md"|*"04-跨端接入指南.md"|*"免疫复发记录.md"|*"规范反哺日志.md"|*"变更日志.md"|*"platform_adaptation_check.log")
      return 0 ;;
    *)
      return 1 ;;
  esac
}

if command -v fswatch >/dev/null 2>&1; then
  fswatch -0 --exclude '.*\.git.*' --include "$FIND_REGEX" "${WATCH[@]}" | while IFS= read -r -d '' ev; do
    if should_render "$ev"; then
      on_change
    fi
  done
else
  echo "[panel_live_watch] fswatch 不可用，降级 30s 轮询" >> "$LOG"
  # ⛔ 禁止用 `declare -A`（关联数组）：macOS 自带 bash 3.2.57 不支持，会报
  #    `declare: -A: invalid option` 并直接退出（退出码 1）。
  #    2026-08-29 实锤：这正是崩溃重启循环的根因——KeepAlive=True 且未设
  #    ThrottleInterval，脚本一退出就被立刻拉起，日志持续刷新，
  #    把「每 5-11 秒崩一次」伪装成了「健康在跑」。
  #    修法：改用索引数组按下标对齐 WATCH（bash 3.2 兼容）。
  declare -a LAST_MT
  while true; do
    idx=0
    for f in "${WATCH[@]}"; do
      mt=$(stat -f %m "$f" 2>/dev/null || echo 0)
      prev="${LAST_MT[$idx]:-}"
      if [[ -n "$prev" && "$prev" != "$mt" ]]; then
        on_change
      fi
      LAST_MT[$idx]="$mt"
      idx=$((idx+1))
    done
    sleep 30
  done
fi
