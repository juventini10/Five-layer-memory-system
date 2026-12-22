#!/usr/bin/env bash
# tests/test_immun_note.sh — 免疫史留痕三态回归（工单 R-20261220-04·growth_box_check.sh v2.3）
#
# 治什么病：antibody_gate --run 对「超时/报错」返回 res=M + note 非空。v2.2 在同一分支
#   屏显「⏱ 未复验…⛔不计命中」之后，仍向 免疫抗体历史.md 追加 `✅免疫`——
#   一次**根本没发生的测量**在证据台账里冒充成"验过且干净"。下游 L365（3 命中无免疫史）
#   与 L437（真红/疑似噪声分层）都按 cmd grep 该台账，假行使分层建立在不存在的事实上。
#
# 夹具纪律：⛔不重写被测实现——被测体是**真实的** growth_box_check.sh 抗体段，
#   只用桩 gate 喂入三态 TSV（GB_GATE_PY/GB_HITS_LOG/GB_IMMUN_LOG/IMMUNE_RETIRE_LOG 四个 v2.3 env 缝）。
#   T3 变异自证：摘掉 v2.3 守卫的副本必须在同一输入下复现旧病，否则 T1 的绿＝放宽不是修好。
#
# 用例：
#   T1 超时行 → 免疫史 0 行 且屏显「未复验」
#   T2 干净行 → 免疫史恰 1 行 ✅免疫（守卫没把正常路径一起堵死）
#   T3 变异体（摘守卫）→ 超时行被写进免疫史（病症复现＝判据有牙）
#   T4 命中行 → 进复发记录、不进免疫史（守卫没装错分支）
#   T5 同日重跑 → 免疫史不自我膨胀（IMMUN_CACHE 去重仍生效）

set -uo pipefail
SRC="${GB_CHECK_SRC:-[记忆共享中心]/技能配置/growth-box/scripts/growth_box_check.sh}"
[[ -f "$SRC" ]] || { echo "❌ 被测脚本不存在: $SRC"; exit 1; }

BOX="$(mktemp -d -t gb-immun)"
trap 'rm -rf "$BOX"' EXIT
HITS="$BOX/hits.md"; IMMUN="$BOX/immun.md"; RETIRE="$BOX/retire.md"
: > "$HITS"; : > "$IMMUN"; : > "$RETIRE"

# ── 桩 gate：三条抗体，覆盖 M+note / M 干净 / H 命中 三态 ──────────────────
#   注意：被测体用 `"$PYBIN" "$GATE_PY" --list/--run` 调用，桩件必须是 python 入口（bash 桩会被 python3 解释→静默 0 条）
cat > "$BOX/stub_gate.py" <<'STUB'
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
US = "\x1f"
arg = sys.argv[1] if len(sys.argv) > 1 else ""
if arg == "--list":
    for lineno, cmd, title in ((1, "[[ -f /gb-never-a ]]", "T1超时抗体"),
                               (2, "[[ ! -f /gb-never-b ]]", "T2干净抗体"),
                               (3, "true", "T4命中抗体")):
        sys.stdout.write(US.join(["stub.md", str(lineno), cmd, title, "", "", ""]) + "\n")
elif arg == "--run":
    sys.stdout.write(US.join(["0", "M", "timeout"]) + "\n")
    sys.stdout.write(US.join(["1", "M", ""]) + "\n")
    sys.stdout.write(US.join(["2", "H", ""]) + "\n")
sys.exit(0)
STUB

run_case(){ # $1=被测脚本 $2=输出文件
  GB_ANTIBODY_ONLY=1 GB_GATE_PY="$BOX/stub_gate.py" GB_HITS_LOG="$1" \
  GB_IMMUN_LOG="$2" IMMUNE_RETIRE_LOG="$RETIRE" bash "$SRC" >/dev/null 2>&1 || true
}

fails=0; total=0
OUT1="$BOX/out1.txt"
GB_ANTIBODY_ONLY=1 GB_GATE_PY="$BOX/stub_gate.py" GB_HITS_LOG="$HITS" \
GB_IMMUN_LOG="$IMMUN" IMMUNE_RETIRE_LOG="$RETIRE" bash "$SRC" > "$OUT1" 2>&1 || true

# T1 超时行不入免疫史 + 屏显未复验
n_t1=$(grep -cF 'T1超时抗体' "$IMMUN" 2>/dev/null || true); total=$((total+1))
if [[ "${n_t1:-0}" == "0" ]] && grep -q "未复验(执行异常·timeout" "$OUT1"; then
  echo "✅ T1 超时行：屏显未复验且免疫史 0 行（假绿已根治）"
else
  echo "❌ T1 免疫史出现超时行（行数=${n_t1:-?}）或屏显缺失 → v2.3 守卫未生效"; fails=$((fails+1))
fi

# T2 干净行仍入免疫史（防过严把正常路径一起堵死）
n_t2=$(grep -cF '✅免疫 | T2干净抗体' "$IMMUN" 2>/dev/null || true); total=$((total+1))
if [[ "${n_t2:-0}" == "1" ]]; then echo "✅ T2 干净行照常写 ✅免疫 一行（守卫不误伤正常路径）"
else echo "❌ T2 期望 1 行，实得 ${n_t2:-?}（把免疫史写死了＝另一个方向的假账）"; fails=$((fails+1)); fi

# T4 命中行进复发记录、不进免疫史（守卫装错分支的探针）
h_t4=$(grep -cF '🔴命中 | T4命中抗体' "$HITS" 2>/dev/null || true)
i_t4=$(grep -cF 'T4命中抗体' "$IMMUN" 2>/dev/null || true); total=$((total+1))
if [[ "${h_t4:-0}" == "1" && "${i_t4:-0}" == "0" ]]; then echo "✅ T4 命中行落复发记录且不入免疫史"
else echo "❌ T4 分支错位（命中=${h_t4:-?}/免疫=${i_t4:-?}）"; fails=$((fails+1)); fi

# T5 同日重跑 → 免疫史不膨胀（去重锚仍在）
run_case "$HITS" "$IMMUN"
n_t5=$(grep -cF '✅免疫 | T2干净抗体' "$IMMUN" 2>/dev/null || true); total=$((total+1))
if [[ "${n_t5:-0}" == "1" ]]; then echo "✅ T5 两轮巡检免疫史仍 1 行（去重未随守卫一起失效）"
else echo "❌ T5 期望 1 行，实得 ${n_t5:-?}（台账自我膨胀）"; fails=$((fails+1)); fi

# T3 变异自证：摘掉 v2.3 守卫 ⇒ 超时行必须被写进免疫史（复现旧病）
MUT="$BOX/mutated.sh"
# 变异体＝**v2.2 生产原形**（记忆琥珀/抗体三态根治-20261220/growth_box_check.sh 逐字节同形），
# 非自造近似形：`*` 在 BRE 里是量词，sed 模式匹不到字面星号，故走字面串替换并断言唯一命中。
python3 - "$SRC" "$MUT" <<'PYX'
import io, sys
src, dst = sys.argv[1], sys.argv[2]
t = io.open(src, encoding="utf-8").read()
V23 = 'if [[ -z "$note" ]] && [[ "$IMMUN_CACHE" != *"$cm"* ]]; then'
V22 = 'if [[ "$IMMUN_CACHE" != *"$cm"* ]]; then'
assert t.count(V23) == 1, "变异锚与被测体守卫行形态不符（判据失锚，夹具需同步）"
io.open(dst, "w", encoding="utf-8").write(t.replace(V23, V22, 1))
PYX
[[ $? -eq 0 ]] || { echo "❌ T3 变异体构造失败（守卫行形态与夹具锚不符）"; exit 1; }
bash -n "$MUT" || { echo "❌ T3 变异体语法非法（副本本身坏，反例不成立）"; exit 1; }
MH="$BOX/mut_hits.md"; MI="$BOX/mut_immun.md"; : > "$MH"; : > "$MI"
GB_ANTIBODY_ONLY=1 GB_GATE_PY="$BOX/stub_gate.py" GB_HITS_LOG="$MH" \
GB_IMMUN_LOG="$MI" IMMUNE_RETIRE_LOG="$RETIRE" bash "$MUT" >/dev/null 2>&1 || true
m_t3=$(grep -cF 'T1超时抗体' "$MI" 2>/dev/null || true); total=$((total+1))
if [[ "${m_t3:-0}" == "1" ]]; then echo "✅ T3 变异体复现旧病：超时行被记 ✅免疫（判据有牙·非放宽）"
else echo "❌ T3 变异体未复现 → T1 的绿来自别处，本判据无专属证据"; fails=$((fails+1)); fi

echo "IMMUN-NOTE: $((total-fails))/$total 通过"
[[ $fails -eq 0 ]] && { echo "MUT:OK 超时不入免疫史=T3 可复现"; exit 0; } || { echo "MUT:FAIL"; exit 1; }
