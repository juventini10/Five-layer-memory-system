#!/bin/bash
# version_truth_guard.sh v1.5 -- frontmatter version truth gate (pre-commit slot 5)
# v1.5 (2026-10-21): 快照类豁免（V2.2.8 clock-loop 快照死结根治·你令落地）——
#   固化引用件（frontmatter 带 source_skill / 非URL source + ^version:）的 version 是「源版本指针」
#   而非「本文件内容地址」：sync_guard + check_cured_snapshot 强制 version≡源，而本守卫 R1 又要求
#   「内容变→bump version」，两把尺在同一字段互斥（单字段双语义）——bump 即破 version≡源，不 bump 即破本守卫，
#   级联手工对齐每轮重演。根治=承认固化件 version 唯一语义是源指针，其内容变由 mirror-sync/_deident 字节面守，
#   本守卫对它免 R1/R2/R3/R4（与 CHANGELOG 台账豁免同理·双记账）。判据与 sync_guard.extract_references_versions 同口径。
# v1.4 (2026-08-30): R4 severity fixed -- from "any duplicate in the staged blob" to
#   "duplicate count increased by this commit". Reason: 4 files already carry duplicate
#   entry versions in HEAD, so the absolute test pinned those files for everyone (a gate
#   that blocks unrelated commits gets worked around, which is worse than no gate).
#   Pre-existing collisions now print as 预存 info and are queued to the owning end.
# R3/R4 (v1.3, 2026-08-29): cross-end concurrent version-collision root cure.
#   Live proof 2026-08-29: 06-跨端适配规范.md ended up with TWO v1.20 changelog entries
#   and 01-脚本架构设计通用规范.md double-claimed v1.3.33 -- WorkBuddy and ZCode bumped
#   independently the same day; R1/R2 are blind to "new version already used by someone else"
#   and to "duplicate entry in same file". Anchor: 愿景① detection must not rely on human
#   discipline; 立场卡 S014 机械是药.
# Principle: frontmatter version = addressable identity of content state.
#   Content changed while version unchanged = lying identity; every downstream
#   consumer (changelog_guard ver-diff / recall verify / rollback) builds on a fake address.
# Anchor: S257 "detection must not rely on human discipline". Live proof 2026-08-23:
#   2 files bumped their INTERNAL changelog section but left frontmatter stale.
# Scope: staged .md files differing from HEAD where either side declares 'version:'.
#   Files without frontmatter are outside the version system (exempt);
#   brand-new files exempt (first declaration); deletions exempt.
# Rules:
#   R1 content changed + new version == HEAD version  -> block (bump patch)
#   R2 HEAD had version + new content drops the line -> block (no silent identity erasure)
set -uo pipefail
fail=0
# norm：剥 `version:` 前缀 + 两侧引号 + 尾空白
#   2026-11-29 修：原式 s/["']?[[:space:]]*$/ 只匹配末尾可选引号 ⇒ 带引号的
#   `version: "1.2.15"` 剥成 `"1.2.15`（开引号残留）⇒ 与 CHANGELOG 顶条
#   `1.2.15` 永不相等 ⇒ R1 恒不触发（牙被静默磨平）。R5 复用本函数，一并根治。
norm() { sed -E 's/^version:[[:space:]]*//; s/^["'"'"']//; s/["'"'"'][[:space:]]*$//; s/[[:space:]]+$//'; }
# duplist <rev-spec> -- changelog entry versions occurring >1 in that blob, as "v=count"
#   形态覆盖（2026-11-29 扩）：`^- v1.2.3`（规范类顶格形态）｜`^### v1.2.3`（Skill 类标题形态）
#   原正则只认顶格 `- v` ⇒ Skill 的 `### v` 形态完全未进检测面（good-good-study 撞号实证）
duplist() {
  git show "$1" 2>/dev/null | grep -E '^(### |#### |- )v[0-9]+([.][0-9]+)+[（( ]' \
    | sed -E 's/^(### |#### |- )(v[0-9]+([.][0-9]+)+).*/\2/' | sort | uniq -c | awk '$1>1{print $2"="$1}'
}
while IFS= read -r f; do
  case "$f" in *.md) ;; *) continue ;; esac
  # v1.2 ledger-class exemption: append-only ledgers' content IS the log itself;
  #   requiring version bumps per append = double-bookkeeping (TE-20260716 ruling).
  b=$(basename "$f")
  case "$b" in CHANGELOG.md) continue ;; esac
  printf '%s' "$b" | grep -qE '^(变更日志\.md|TTL注册表\.md|免疫复发记录\.md)$' && continue
  # v1.5 快照类豁免：固化件 version=源指针(非内容地址)，交 sync_guard/check_cured 管 version≡源，本守卫不绑
  #   判据与 sync_guard 纳管集合同口径：staged blob 头15行含 ^version: 且 (source_skill: 或 非URL source:)
  head15=$(git show ":$f" 2>/dev/null | sed -n '1,15p')
  if printf '%s' "$head15" | grep -qE '^version:'; then
    if printf '%s' "$head15" | grep -qE '^source_skill:'; then continue; fi
    if printf '%s' "$head15" | grep -qE '^source:' && ! printf '%s' "$head15" | grep -qE '^source:[[:space:]]*"?(https?:)?//'; then continue; fi
  fi
  git cat-file -e "HEAD:$f" 2>/dev/null || continue
  head_ver=$(git show "HEAD:$f" 2>/dev/null | grep -m1 -E '^version:' | norm || true)
  new_ver=$(git show ":$f" 2>/dev/null | grep -m1 -E '^version:' | norm || true)
  if [ -z "$head_ver" ] && [ -z "$new_ver" ]; then continue; fi
  if [ -n "$head_ver" ] && [ -n "$new_ver" ] && [ "$head_ver" = "$new_ver" ]; then
    echo "[version_truth] BLOCK: $f content changed but frontmatter version still $head_ver -- bump patch and re-commit"
    fail=1
  fi
  if [ -n "$head_ver" ] && [ -z "$new_ver" ]; then
    echo "[version_truth] BLOCK: $f dropped its frontmatter version line (was $head_ver) -- identity must not be silently erased"
    fail=1
  fi
  # R3: history uniqueness -- new version must never reuse a version another write already used
  if [ -n "$new_ver" ] && [ "$new_ver" != "$head_ver" ]; then
    if git log -S"version: $new_ver" --format=%H -- "$f" 2>/dev/null | head -1 | grep -q .; then
      echo "[version_truth] BLOCK: $f new version $new_ver already occupied in git history (cross-end concurrent bump?) -- read current head-of-file, bump to next FREE sequential version"
      fail=1
    fi
  fi
  # R4 (v1.4 corrected): file-internal collision -- block only what THIS commit adds.
  #   Live proof 2026-08-30: HEAD already carries duplicate entry versions in 4 files
  #   (01-脚本架构设计通用规范 x5 / 03-进度看板 x4 / INDEX x1 / 素然启镜-风格讨论 x1),
  #   so "any dup in the staged blob" pinned those files forever — the committer was
  #   blocked by a defect they did not create (mis-attribution; contradicts 预存态透明 G4).
  #   Test = per-version count delta staged vs HEAD, not staged absolute.
  head_dups=$(duplist "HEAD:$f")
  new_dups=$(duplist ":$f")
  added=""; pre=""
  while IFS= read -r line; do
    [ -z "$line" ] && continue
    v=${line%%=*}; c=${line##*=}
    hc=$(printf '%s\n' "$head_dups" | awk -F= -v v="$v" '$1==v{print $2}')
    case "$hc" in ''|*[!0-9]*) hc=1 ;; esac
    if [ "$c" -gt "$hc" ]; then
      added="$added $v(+$(($c - $hc)))"
    elif [ "$hc" -gt 1 ]; then
      pre="$pre $v"
    fi
  done <<EOF
$new_dups
EOF
  if [ -n "$added" ]; then
    echo "[version_truth] BLOCK: $f this commit adds duplicate changelog entry versions:$added -- concurrent-write collision; read current head-of-file, renumber the new entry to next FREE version"
    fail=1
  fi
  if [ -n "$pre" ]; then
    echo "[version_truth] 预存(非本轮引入·不拦): $f already carries duplicate entry versions:$pre in HEAD -- 归位归原登记端，⛔不记在本次提交头上"
  fi
done < <(git -c core.quotepath=false diff --cached --name-only --diff-filter=ACM -- '*.md')

# ── R5（2026-11-29 立）：CHANGELOG 顶条版本 > frontmatter 版本 ⇒ 账实漂移 ──
#   病根（good-good-study 实证）：版本号寄居 SKILL.md frontmatter，而版本变更可能只发生在
#   references/ 附件里（§六 step5 / §10.2-4 / §10.4 等）⇒ 抬了 CHANGELOG 段却漏抬 frontmatter。
#   R1 判的是「本体内容变不抬版本」（单文件 staged vs HEAD），覆盖不到「只改附件」这一形态。
#   ⇒ 本腿跨文件对账：<Skill>/SKILL.md 的 version  vs  <Skill>/references/CHANGELOG.md 顶条。
#   方向律：偏红不偏绿——漂移可见；⛔不因"CHANGELOG 更高=只是附加说明"而放行。
#   范围：技能配置/*/SKILL.md（随包 Skill 一律有 references/CHANGELOG.md）。
_r5_fail=0
# 仓根自定位（守卫 cwd=脚本中心/守卫 ⇒ 相对路径 find 技能配置 空转 ⇒ R5 静默失效·实证 2026-11-29）
# 口径改造（2026-11-29·条文47 声明驱动 + 包内形态域）：
#   ⛔原式用「作者侧家目录路径」做 fallback = 硬编码作者路径 ⇒ ①包内 personal_path 门禁报红
#     （包内不得含作者侧路径字面量）②端用户机上回落成**错误的家目录**⇒ R5 扫错根静默空转。
#   ✅改声明驱动：根唯一来源 = runtime_paths.py 的 archive_root 声明
#     （包内脚本同范式·如 watch_control_loop.sh·判据源=条文47）。
#   ⚠️形态域互覆（#C0442）：runtime_paths.py 在两落点**相对位置不同**——
#     作者机=脚本中心/守卫/ → ../runtime_paths.py（脚本中心/runtime_paths.py）
#     包内=references/scripts/ → ./runtime_paths.py（references/scripts/runtime_paths.py）
#     ⛔只写一种相对路径 ⇒ 另一形态落空⇒读不到声明⇒显形退出（本件不静默空转·但功能失效）。
#     修：两候选依次探测，取先命中者。
#   ⛔不回落默认值：runtime_paths 读不到声明即显形退出（回落=静默空转·包内 runtime_paths 亦同此纪律）。
#   Skill 根做**双形态探测**：作者机=技能配置/ ·包内=references/skills/（形态域互覆·#C0442）。
_r5_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
_r5_rt=""
for _r5_cand in "$_r5_dir/../runtime_paths.py" "$_r5_dir/runtime_paths.py"; do
  if [ -f "$_r5_cand" ]; then _r5_rt="$_r5_cand"; break; fi
done
_repo_root=""
if [ -n "$_r5_rt" ]; then
  _repo_root=$(python3 "$_r5_rt" get archive_root 2>/dev/null)
fi
if [ -z "$_repo_root" ] || [ ! -d "$_repo_root" ]; then
  echo "❌ version_truth_guard: 读不到 runtime_paths archive_root 声明（R5 判据域不可确定）" >&2
  echo "   ⇒ 作者机先跑 脚本中心/runtime_paths.py build / 端用户机跑安装器（条文47）" >&2
  _r5_fail=1
  _repo_root=""
fi
_r5_skill_roots=""
if [ -n "$_repo_root" ]; then
  for _r in "$_repo_root/技能配置" "$_repo_root/references/skills"; do
    [ -d "$_r" ] && _r5_skill_roots="$_r5_skill_roots $_r"
  done
fi
for _r5_root in $_r5_skill_roots; do
while IFS= read -r _sk; do
  [ -f "$_sk" ] || continue
  _fm=$(grep -m1 -E '^version:' "$_sk" | norm || true)
  [ -n "$_fm" ] || continue
  _cl="$(dirname "$_sk")/references/CHANGELOG.md"
  [ -f "$_cl" ] || continue
  _top=$(grep -m1 -E '^#{2,4}[[:space:]]*v?[0-9]+\.[0-9]+\.[0-9]+' "$_cl" \
         | sed -E 's/^#{2,4}[[:space:]]*v?([0-9]+\.[0-9]+\.[0-9]+).*/\1/' || true)
  [ -n "$_top" ] || continue
  # 语义化比较：段号.小号.补丁号 逐段比大小
  _hi=$(printf '%s\n%s\n' "$_fm" "$_top" | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)
  if [ "$_hi" = "$_top" ] && [ "$_top" != "$_fm" ]; then
    echo "[version_truth] BLOCK: $(dirname "$_sk") CHANGELOG 顶条版本 $_top 高于 SKILL.md frontmatter $_fm -- 只改 references 附件也须抬 frontmatter（版本号住在 frontmatter，账实必须双面一致）"
    _r5_fail=1
  fi
done < <(find "$_r5_root" -maxdepth 2 -name SKILL.md 2>/dev/null | sort)
done
[ "$_r5_fail" -eq 0 ] || fail=1

if [ "$fail" -eq 0 ]; then echo "OK version_truth_guard passed"; fi
exit $fail
