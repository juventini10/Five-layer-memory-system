#!/bin/bash
# growth_chain.sh — 成长箱自动化链单驱动（D11 根治·2026-09-18·v1.0.0）
# Version: 1.3.0（v1.3.0·2026-12-20·R-20261220-04） — 新增「抗体分诊」棒（antibody_gate --triage-stat --write 日频落派生台账）；10 棒棒序自测断言随之更新
#
# 为什么合并成一份驱动（不是五份 plist）：
#   五份 plist 各自 RunAtLoad=True → 登录批次同刻齐发，"08:00 采集 → 08:15 裁决 →
#   08:30 预测 → 08:45 日报 → 08:50 到期"的**棒序依赖**被打乱（2026-09-18 实测：
#   日报棒 11:22:25 早于采集棒 11:24:07，于是今天的行装的是昨天的数据）。
#   五份调度 = 五个各自为政的时钟；一份驱动 = 一个有序调用。环节数 5→1，不是新增自动化。
#
# 纪律：每棒独立跑、失败不拖垮后棒（记录 rc）；⛔不在本脚本里做任何判定（判据住各棒内）；
#       全程只写各棒既有产物 + 链日志（写域零扩张）。
VERSION="1.3.0"   # v1.3.0（2026-12-20·R-20261220-04）：+「抗体分诊」棒（antibody_gate --triage-stat --write 日频读数落派生台账）——读数尺 12-20 才造出来但没人自动跑＝尺在位≠有人读尺（01-规范 §二·六十八 判据3 的调度侧落地）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="[记忆共享中心]/成长箱"
LOG="$BASE/修复草案/链运行.log"
# 跨平台根治（2026-10-13）：原写死 /usr/bin/python3（Debian/系统位）在 Homebrew-only 机器
# /Windows Git Bash 不存在→静默失效。改为运行期解析：显式 > PATH > 平台常见位 > py。
PYTHON="${PYTHON:-}"
if [ -z "$PYTHON" ]; then
  PYTHON="$(command -v python3 2>/dev/null || true)"
  if [ -z "$PYTHON" ]; then
    for _cand in /usr/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
      [ -x "$_cand" ] && PYTHON="$_cand" && break
    done
  fi
  [ -z "$PYTHON" ] && PYTHON="$(command -v py 2>/dev/null || true)"  # Windows Python launcher
  [ -z "$PYTHON" ] && PYTHON="/usr/bin/python3"  # 末位兜底（作者本机系统 python）
fi

STEPS=(
  "采集|$SCRIPT_DIR/growth_signal_collector.py|"
  "裁决探针|$SCRIPT_DIR/growth_decision_gate.py|--probe"
  "裁决|$SCRIPT_DIR/growth_decision_gate.py|"
  "预测|$SCRIPT_DIR/growth_pattern_predictor.py|"
  "跨域日报|$SCRIPT_DIR/growth_cross_link.py|"
  "到期提醒|$SCRIPT_DIR/immunity_l1_draft.py|--due --notify"
  "派生表对齐|$SCRIPT_DIR/stats.py|--learnings-dir $BASE/learnings/ --index $BASE/learnings/INDEX.md --write"  # 2026-11-14 v1.1.0 根治「G3 派生漂移反复拦 Stop」：drift 的病根是 INDEX 模式目录表靠人填，写 learnings 后没人重算——本棒让派生表每日至少对齐一次（生成端兜底），与 SKILL.md 流程A收尾纪律（即时对齐）互补
  "竞态侦测|[记忆共享中心]/脚本中心/write_race_watch.py|scan"  # 2026-10-17 模块C窗根治断链：脚本中心迁根后链侧引用未随迁（同族直址残留·D13案型本链实例）
  "抗体分诊|$SCRIPT_DIR/antibody_gate.py|--triage-stat --write"  # 2026-12-20 v1.3.0 补 ③落点（你「3个判断按符合愿景最优解根治」）：--triage-stat 尺已于当日上午交付，无调度=每次靠人记得跑（愿景①反例）。判据住 gate（读数/幂等/落账路径全在件内），本棒只调用——⛔不在链脚本里做判定（v1.0.0 纪律）。落账位 成长箱/抗体分诊读数.md（派生只读投影·同日替换不膨胀·实测 3 跑 1 行），消费位=flow-C「抗体分诊」步。
  "台账对账|[记忆共享中心]/技能配置/triwich/scripts/triwich_seal.py|audit-watch"  # 2026-11-17 v1.2.0 补③落点（你「符合愿景最优解处理」）：audit-ledger 判据早已存在但无自动消费方=有闸无监控（LRN-202610-02 同病）。判据住 triwich_seal::audit_ledger，本棒只调用——⛔不在本脚本做判定。日频足够：新孤儿已被 seal v1.6.2 登记门在写入侧关死，残余是慢变量；⛔挂 closeout 每轮=全端噪声埋信号（那是跨端契约件，未领发版令不动）。显形=新增可疑→机器卡债行→open_items_scan 每6h 派进快照「工程债」块，⛔靠人记得。
)

run_chain() {
  mkdir -p "$(dirname "$LOG")"
  local line rc_any=0 rc
  for s in "${STEPS[@]}"; do
    IFS='|' read -r name script args <<< "$s"
    if [ ! -f "$script" ]; then
      printf '%s | %s | MISSING %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$name" "$script" >> "$LOG"
      rc_any=1
      continue
    fi
    # shellcheck disable=SC2086
    "$PYTHON" "$script" $args >/dev/null 2>&1
    rc=$?
    [ "$rc" -ne 0 ] && rc_any="$rc"
    printf '%s | %s | rc=%s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$name" "$rc" >> "$LOG"
  done
  echo "growth_chain: ${#STEPS[@]} 步按序完成（日志 ${LOG}·最差 rc=${rc_any}）"
  return "$rc_any"
}

self_test() {
  # 断言：①每棒脚本存在 ②顺序为 采集→探针→裁决→预测→日报→到期→派生表对齐→竞态→抗体分诊→台账对账 ③到期棒带 --notify ④末棒=台账对账（有闸必有自动消费方·防被静默摘除）
  local fail=0 i=0 name script args
  for s in "${STEPS[@]}"; do
    IFS='|' read -r name script args <<< "$s"
    [ -f "$script" ] || { echo "  ✗ T1 缺脚本：$name → $script"; fail=1; }
    i=$((i+1))
  done
  order=$(printf '%s\n' "${STEPS[@]}" | cut -d'|' -f1 | tr '\n' ',')
  want="采集,裁决探针,裁决,预测,跨域日报,到期提醒,派生表对齐,竞态侦测,抗体分诊,台账对账,"  # v1.3.0 +抗体分诊（在台账对账之前：先产读数，末棒仍留给对账）
  [ "$order" = "$want" ] || { echo "  ✗ T2 棒序漂移：$order ≠ $want"; fail=1; }
  grep -q -- "--due --notify" <(printf '%s\n' "${STEPS[@]}") \
    || { echo "  ✗ T3 到期棒未带 --notify（D12 消费端断线）"; fail=1; }
  last=$(printf '%s\n' "${STEPS[@]}" | cut -d'|' -f1 | tail -1)
  [ "${last}" = "台账对账" ] || { echo "  ✗ T4 末棒非台账对账（${last}）——audit-ledger 又没人消费了"; fail=1; }
  [ "$fail" -eq 0 ] && echo "SELF-TEST PASS（T1 各棒脚本齐·T2 序对·T3 通知在·T4 对账棒在末位·共 ${#STEPS[@]} 棒）"
  return "$fail"
}

case "${1:-run}" in
  --self-test|selftest) self_test ;;
  *) run_chain ;;
esac
