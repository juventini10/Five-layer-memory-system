#!/bin/bash
# amber_weekly_popup.sh — 琥珀周报弹窗（加强渠道，保底仍是唤醒Skill读盘）
# 真源（2026-11-16 入册 mirror-manifest: amber-weekly-popup-sh）：本文件同时是
#   ① 作者运行面（记忆琥珀/engine/amber-weekly-popup.sh 软链至此）
#   ② 交付面 Mac（发布包 references/记忆琥珀/scripts/amber_weekly_popup.sh 由 mirror-sync 派生）
#   —— 一份字节只住一处，⛔不再手抄包内件（#C0364 真源唯一）
# 设计：每周日 19:30 由 launchd 定时触发（com.memoryamber.weeklypopup.plist）
#   出口 = display dialog 中央模态框（与成就系统 achievement_tracker.py L287 同款）
#   文案规范：大白话——零AI基础、零电脑基础的人也能看懂要做什么（大白话文案规范）
#     禁用词：pin / 滚动区 / 永久区 / major —— 对人只说"临时备份 / 永久收藏"
#     行动指引必须带位置：说了怎么存，就要说存在哪（大白话文案规范）
#   ⚠️ 只提醒不代判：收藏与否永远由人决定
# 🔌 G2-2 根治改判（2026-11-16 二轮·童灵 D3·夹具⑧腿抓出）：
#   第一版守卫是「grep 自己的源码找占位字面量」，实测两头都是病：
#   ① 假阴性：检测串本想拆两段再拼接，写成 '[记忆共享'_'中心]' —— 中间那段 `'_'` 是**字面下划线**
#      不是空拼接 ⇒ grep 实为找 "[记忆共享_中心] ⇒ 投毒副本 rc=0，守卫从未生效过。
#   ② 结构性危险：凡是"源码里留占位字面量给自己检测"的写法，都会被 step6.5b/b2 的全局替换
#      连检测串一起改掉（Win 版实测：.Replace 把 Contains('［记忆共享中心］') 改成 Contains(真路径)
#      ⇒ 替换成功后恒真 ⇒ 每次 exit 1 ⇒ Windows 用户永远看不到弹窗）。守卫自己成了新病根。
#   ⇒ 归位（路径正确性不靠自检源码，靠结构判据）：中心必须**同时具备** 记忆琥珀/engine 与 记忆规则
#      才认定；全落空则 fail-loud exit 2。原病（漏替换⇒路径是字面量⇒目录不存在⇒读数恒 0 而弹窗照弹）
#      被结构闸直接堵死：假路径过不了闸 ⇒ 无数据可显示 ⇒ 不弹 ⇒ 台账不落 ⇒ 下次补弹。⛔不需要源码级自检。
set -u
# 记忆中心定位（C03·2026-10-14 E2E 实跑根治·与 amber_checkup.sh 同型同判据）：
# 本行原写死 `$HOME/记忆共享中心/记忆琥珀`——是「字面目录名」而非占位符 `［记忆共享中心］`，
# step6.5b 的 sed 命中不了它；用户中心改名同样落空 → 周报永远读不到 永久收藏 数据。
# 口径：环境变量 > 真源自定位 > 具名候选 > 结构兜底 > 全落空 fail-loud（⛔不静默兜底假路径）
_is_center() { [ -d "$1/记忆琥珀/engine" ] && [ -d "$1/记忆规则" ]; }   # 同时具备才认定，防撞名误命中
_MC=""
for _c in "${AMBER_MC:-}" "${MEMORY_CENTER:-}" \
          "$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)" \
          "$HOME/记忆共享中心" "$HOME/共享中心" "$HOME/记忆中心" "$HOME/布洛陀记忆中心"; do
  # ⛔ 具名候选只放「端用户可能起的通用名」，不放作者侧目录名（作者目录名进包=占位化链路孤儿，
  #   manifest_coverage_check 判红；且下面 $HOME/*/ 结构兜底本就按**结构特征**认中心，与目录叫什么无关）
  [ -n "$_c" ] && _is_center "$_c" && { _MC="$_c"; break; }
done
if [ -z "$_MC" ]; then
  for _d in "$HOME"/*/; do                        # 结构兜底：扫 $HOME 一层子目录
    _d="${_d%/}"; [ -d "$_d" ] && _is_center "$_d" && { _MC="$_d"; break; }
  done
fi
if [ -z "$_MC" ]; then
  echo "❌ $(basename "$0")：未探测到记忆中心（须同时含 记忆琥珀/engine 与 记忆规则）——请设 AMBER_MC=<绝对路径> 或 MEMORY_CENTER=<绝对路径> 后重跑；⛔不静默兜底假路径（防弹窗文案与数据错位）" >&2
  exit 2
fi
AMBER_DIR="$_MC/记忆琥珀"
PERM_DIR="$AMBER_DIR/永久收藏"

# 临时备份：本周（7天内）新增数
bak_week=$(find "$AMBER_DIR" -maxdepth 1 -name "*.bak" -mtime -7 2>/dev/null | wc -l | tr -d ' ')

# 永久收藏：总件数 + 最近一次主动收藏距今天数
perm_total=$(find "$PERM_DIR" -maxdepth 1 -type f ! -name "归档清单*" ! -name ".DS_Store" 2>/dev/null | wc -l | tr -d ' ')
newest_pin=$(find "$PERM_DIR" -maxdepth 1 -name "*_major_*.bak" -print0 2>/dev/null | xargs -0 ls -t 2>/dev/null | head -1)
if [ -z "$newest_pin" ]; then
  perm_msg="「永久收藏」里有 ${perm_total} 份文件，但你还没主动收藏过新东西。"
else
  age_days=$(( ( $(date +%s) - $(stat -f %m "$newest_pin") ) / 86400 ))
  perm_msg="「永久收藏」里有 ${perm_total} 份文件，最近一次收藏是 ${age_days} 天前。"
fi

# 补偿守卫（关机错过补弹·静默幂等）：只在「最近一个周日19:30已过 且 该周期还没弹过」时才弹
# 正常周日19:30触发=该弹；开机RunAtLoad触发=本周期弹过就静默退出，没弹过就补弹一次
# 送达台账口径（回执化）：LOG 只记"点击确认"的送达——没点掉=没送达，下次登录补弹
LOG="$AMBER_DIR/engine/logs/weekly-popup.log"
ERR_LOG="$AMBER_DIR/engine/logs/weekly-popup.err"
now_epoch=$(date +%s)
dow=$(date +%w)
target=$(date -v-"${dow}"d -v19H -v30M -v0S +%s)
[ "$target" -gt "$now_epoch" ] && target=$((target - 604800))
last_pop=0
if [ -f "$LOG" ]; then
  last_ts=$(tail -1 "$LOG" | sed -E 's/^\[([0-9-]+ [0-9:]+)\].*/\1/')
  [ -n "$last_ts" ] && last_pop=$(date -j -f "%Y-%m-%d %H:%M:%S" "$last_ts" +%s 2>/dev/null || echo 0)
fi
[ "$last_pop" -ge "$target" ] && exit 0

# 提示音
afplay /System/Library/Sounds/Glass.aiff >/dev/null 2>&1 &

# 中央模态框（大白话文案 + 存放位置指引）
# 无 giving up：弹窗常驻直到点击才关（广播改提醒——60s 自动消失等于没人看也记送达，是假绿）
# ⚠️ with timeout：AppleEvent 回复超时默认 120s，人不在桌前超过它 osascript 就带 -1712 先退出，
#    之后点击无人记账 ⇒ 本周期台账永缺 ⇒ 每次开机重复补弹。抬到 24h 让 rc 真反映有没有点掉。
# 位置行用 $(basename "$_MC") 实报目录名（2026-11-16 根治）：原写死"记忆共享中心"是通用叫法，
#   用户中心改名后指引就指错地方——探测已锁定真路径，文案就该报真路径。
osascript -e 'with timeout of 86400 seconds' -e "tell app \"System Events\" to display dialog \"这一周，我自动帮你临时备份了 ${bak_week} 次。\n（临时备份只保留 7 天，之后会自动清掉）\n\n${perm_msg}\n\n如果这周有写完、改好的重要文件，想永远留住——\n就对 AI 说：帮我永久保存某某文件。\n\n收藏好的文件都在这里：\n$(basename "$_MC") → 记忆琥珀 → 永久收藏\" with title \"🟠 每周备份小管家 · $(date '+%m月%d日')\" buttons {\"知道了\"} default button \"知道了\" with icon note" -e 'end timeout' >/dev/null 2>>"$ERR_LOG"
pop_rc=$?

# 回执化：点击确认=已送达入台账；失败只落 err 不记台账（补偿守卫下次登录自动补弹）
if [ "$pop_rc" -eq 0 ]; then
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 周报弹窗已送达（点击确认）：临时备份+${bak_week} / ${perm_msg}" >> "$LOG"
else
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 周报弹窗发送失败 rc=${pop_rc}——未记送达，等下次开机补弹（stderr 见上）" >> "$ERR_LOG"
fi
