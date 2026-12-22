#!/usr/bin/env bash
# registry_guards.sh —— Stop 钩子·登记一致性守卫族自动体检（changelog-guard 族）
# v1.6（2026-10-17·Qoder CN·DOC_CHECK 四态回落根治「静默跳过」；同轮 WorkBuddy AI 端切本母本·本地分叉退役）
# 会话结束自动跑 GUARD_DIR 下全部 *guard.sh（排除 *.bak*）守卫：
#   changelog-guard(变更日志) / skill-version-guard(SKILL↔CHANGELOG) / kb-index-guard(知识池↔INDEX)
#   注: 回复格式合规(排版/脱敏等呈现层)由 core-soul.md 常驻注入承载; reply_format_guard.py 已于 2026-08-26 被你永久删除·实体已删·0 活链(脚本设计哲学明文永久禁复活), 本族不含格式警察类守卫.
#   注: 本件(登记一致性守卫族)由 run_registry_guards.sh 经 runtime_paths 的 twin 键解析调用, 故意不入 scripts_manifest.json 独立条目 —— 双源登记=单一真源矛盾, 故豁免(落点错配说明见 run_registry_guards.sh 头部).
# 任何 alarm=true → 输出该守卫 --report 详情；全过 → 一行 ✅（验收可见性：你要看机制真的在跑）。
# 设计: 机械(检测+报警)脚本自动;修正动作留AI/你。挂载=settings.json hooks.Stop 追加(2026-08-06你"挂吧").
# 依据: 记忆琥珀设计哲学§4.10(常态审计须脚本触发) + 守卫族迁移(你"还能用到哪里") + 触发可靠度排序(品格<脚本<机制兜底·你实证签名漏时间).
# 注意: macOS bash 3.2 UTF-8 坑——中文紧跟变量后必须用 ${var},否则多字节字符被误判进变量名.
#
# 【第一性原理根治·2026-08-11】kb-index 守卫静默死（根治一类, 非修一例）
# 旧版用硬编码 GUARDS 数组声明守卫名, 须人工与磁盘文件保持同步 →
#   "kb-index-guard.sh"(连字符) 与磁盘 "kb_index_guard.sh"(下划线) 命名不一致 →
#   `[ -x ] || continue` 静默跳过 → 知识池↔INDEX 一致性 4 天从未自动跑(沉默失败).
# 根因 = "手工维护的名单" 不是单一真相源, 必然漂移(同今早 schema≠pipeline / changelog brace 污染 / WBE-20260529-002 同类根因:
#   "文档/名单的期望" 与 "文件系统/机制的真相" 脱钩, 且无人机械校验一致性).
# 根治 = 让文件系统成为单一真相源: 自动发现 GUARD_DIR 下全部 *guard.sh(排除备份),
#   名单不可能再与磁盘不一致; 新增守卫零配置自动接入. 发现文件不可执行=显式报警(不再静默 continue).
set -uo pipefail
GUARD_DIR="${BULUOTUO_GUARD_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
# 单守卫耗时预算（v2·2026-09-23 童灵根治）：原实现逐个 `bash "$g" --check` **无任何超时保护**——
# 单个守卫卡死即拖垮整条 Stop 链（实证：changelog_guard --check 实测 3 分 24 秒 / 180s user CPU）。
# 20s = 正常守卫秒级完成，超此即性能回归，须**显形**（⛔不静默 continue——那正是本文件
# 开头 §第一性原理根治 批判过的"沉默失败"）。用 perl alarm（macOS 自带·无 GNU timeout）。
GUARD_TIMEOUT="${GUARD_TIMEOUT:-20}"

# —— 第一性原理根治: 文件系统是唯一真相源, 不信任会漂移的手工名单 ——
GUARDS=()
while IFS= read -r f; do GUARDS+=("$f"); done < <(find "$GUARD_DIR" -maxdepth 1 -name '*guard.sh' ! -name '*.bak*' | sort)

alarm_total=0
AUDIT_SKIPPED=()
# v1.6 补（2026-10-17 隔离实跑抓出）：bash 3.2 + `set -u` 下，空数组 `"${GUARDS[@]}"` 直接
#   报 `GUARDS[@]: unbound variable` 整件崩——正常挂载时 GUARD_DIR 非空所以从未触发，
#   但装机态/裁剪态/路径配错时这条 Stop 链会当场死（且旧版连痕都留不下）。
if [ "${#GUARDS[@]}" -eq 0 ]; then
  echo "⚪ [守卫族体检·零守卫] GUARD_DIR=$GUARD_DIR 下未发现 *guard.sh——这不是全绿，是这条链没东西在跑，须查路径"
  alarm_total=$((alarm_total+1))
fi
for g in "${GUARDS[@]+"${GUARDS[@]}"}"; do
  name=$(basename "$g")
  # 审计类守卫跳过（v2·2026-09-23 童灵根治）：脚本头部声明 `AUDIT_CLASS=1` = 耗时超 Stop
  # 预算（如 changelog_guard 实测 49s）+ 语义允许滞后 → 不进每轮 Stop，改由定时任务承载。
  # ⛔ 显形不静默：跳过的必须在收尾汇总里列出（否则又是"沉默失败"）。
  if grep -q 'AUDIT_CLASS=1' "$g" 2>/dev/null; then
    AUDIT_SKIPPED+=("$name")
    continue
  fi
  # 发现文件但不可执行 = 显式报警(不再静默 continue)
  [ -x "$g" ] || { echo "⚠️ [$name] 守卫存在但不可执行(chmod +x 缺失)——已跳过并报警"; alarm_total=$((alarm_total+1)); continue; }
  start=$(date +%s)
  # 单守卫超时保护（v2·2026-09-23 童灵根治·根治"无超时即拖垮 Stop 链"）
  # perl alarm = macOS 自带超时原语（无 GNU timeout）；SIGALRM 终止时 exit code = 142
  out=$(perl -e 'alarm shift; exec @ARGV' "$GUARD_TIMEOUT" bash "$g" --check 2>/dev/null)
  rc=$?
  elapsed=$(( $(date +%s) - start ))
  if [ "$rc" -eq 142 ]; then
    alarm_total=$((alarm_total+1))
    echo "⚠️ [$name] 超时 ${GUARD_TIMEOUT}s 被终止（超出耗时预算）——性能回归，须优化或移出 Stop 链"
    continue
  fi
  # 耗时预算断言（2026-08-07 立·根除静默失败）：守卫超 10s = 性能回归，须大声报警非静默超时
  if [ "$elapsed" -gt 10 ]; then
    echo "⚠️ [$name] 耗时 ${elapsed}s 超预算(>10s)——性能回归！检查 O(n²)/循环内子进程"
  fi
  if printf '%s' "$out" | grep -q '"alarm": true'; then
    alarm_total=$((alarm_total+1))
    echo "⚠️ [$name] 登记一致性告警："
    bash "$g" --report 2>/dev/null | head -25
    echo ""
  fi
done

# —— 守卫文档 ↔ 机制一致性 · 到达腿（v1.7·2026-10-17）——
# 沿革（同一病灶的三层剥法，逐层都被实测推翻过一层）：
#   · 2026-08-20 立巡检：每次 Stop 现算三腿（正向／--reverse／--script-center）；
#   · v1.6 前：DOC_CHECK 默认落点写死"本件同目录"，而核对器实体在 脚本中心/ ⇒ `[ -f ]` 恒假
#     ⇒ **整段静默跳过约三周**（本文件开头自己批判过的"沉默失败"·§3.9c 崩点静默的 shell 版）；
#   · v1.6 修解析：巡检真的跑起来了，但实测三腿 ≈40s ⇒ 又踩中本文件自己的">10s 性能回归"红线。
# 正解（形态分离律）：计算体交 launchd 12h 位 `脚本中心/守卫/doc_consistency_audit.sh`
#   （产出：logs/runtime/doc_consistency_summary.txt 一行机读 + _full.log 全文），
#   Stop 侧只 relay 摘要并核新鲜度；缺摘要／超龄／verdict 异常一律显形计 alarm，
#   ⛔不得静默跳过，⛔不得把"仪器没跑"读成"已通过"。
_AUDIT_NAME="doc_consistency_audit.sh"
DOC_AUDIT="${BULUOTUO_DOC_AUDIT:-}"
if [ -z "${DOC_AUDIT}" ]; then
  _AD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  # 2026-12-22 根治：真身在 <devtools>/守卫/，旧落点漏一层「守卫」且含过期「记忆共享中心」路径
  # ⇒ 巡检器恒「仪器失明」。改由 runtime_paths.devtools 派生 + HOME 回落，⛔不硬编码作者绝对路径。
  _DOC_DEVTOOLS="$(python3 - "${BULUOTUO_RUNTIME_PATHS:-}" <<'PYEOF' 2>/dev/null
import json, sys, os
p = sys.argv[1]
if p and os.path.isfile(p):
    try:
        print(json.load(open(p, encoding="utf-8")).get("devtools") or "")
    except Exception:
        pass
PYEOF
)"
  _DOC_CANDS=("${_AD_DIR}/${_AUDIT_NAME}" \
              "[记忆共享中心]/脚本中心/${_AUDIT_NAME}")
  [ -n "${_DOC_DEVTOOLS}" ] && _DOC_CANDS+=("${_DOC_DEVTOOLS}/守卫/${_AUDIT_NAME}")
  for _c in "${_DOC_CANDS[@]}"; do
    if [ -f "${_c}" ]; then DOC_AUDIT="${_c}"; break; fi
  done
fi
if [ -n "${DOC_AUDIT}" ]; then
  _relay_out="$(bash "${DOC_AUDIT}" --relay 2>&1)"
  [ -n "${_relay_out}" ] && printf '%s\n' "${_relay_out}"
  case "${_relay_out}" in
    *"巡检未跑"* | *"仪器异常"* | *"·漂移"*) alarm_total=$((alarm_total + 1)) ;;
  esac
else
  if [ -d "${HOME}/个人AI档案" ]; then
    echo "🔴 [守卫文档一致性·仪器失明] 未找到 ${_AUDIT_NAME}（env／同目录／${#_DOC_CANDS[@]} 落点皆无）——本段巡检已跳过，属真缺件须补回"
    alarm_total=$((alarm_total + 1))
  else
    echo "⚪ [守卫文档一致性·N/A] 装机态未携带巡检件，本段不适用（非缺陷）"
  fi
fi

if [ "${#AUDIT_SKIPPED[@]}" -gt 0 ]; then
  echo "⏸ 审计类守卫（AUDIT_CLASS=1·超 Stop 预算·由定时任务承载）：$(printf '%s ' "${AUDIT_SKIPPED[@]}")"
fi

if [ "$alarm_total" -eq 0 ]; then
  echo "✅ 登记一致性守卫：自动发现 ${#GUARDS[@]} 个守卫全部通过（$(printf '%s ' "${GUARDS[@]+"${GUARDS[@]}"}" | xargs -n1 basename | tr '\n' ' '))"
else
  echo "⚠️ 登记一致性守卫：${alarm_total} 个守卫报不一致（明细如上，须 AI 补记/修复）"
fi
exit 0
