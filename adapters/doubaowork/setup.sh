#!/usr/bin/env bash
# doubaowork-adapter-setup.sh — 豆包办公端部署
#
# ## 本端为什么特殊（别照搬别的端）
#
# 豆包办公**没有规则目录、没有 alwaysApply 机制、没有 hook 事件**。
# 规则唯一常驻通道是「设置 → 工作任务偏好指令」这个**文本框**——平台每次工作任务自动注入框里的文字。
# ⇒ 本端部署做五件事：
#   ① 五系统文件模板落盘到 ~/.doubaowork-config/（T0 指令强制 AI 每次新会话首条 Read）
#   ② 从模板生成待粘贴文本 doubaowork-paste.md（用户复制粘贴，不手抄——手抄必漏字）
#   ③ 2 个端专属 Skill 到点必装（直部署S1豆包user_skills·⛔不进MC共享目录·其他端不可见）
#   ④ TSL机械校验脚本部署到MC/脚本中心/（童灵D3上岗时AI调用·构造权归脚本不归AI）
#   ⑤ 自检：五系统文件在位·paste 非空·关键段齐全·⛔ 不含私人内容·Skill 可达·TSL脚本可达
#
# ⚠️ **诚实标注**：本脚本⛔ 不能替用户点那个保存按钮。
#    装完仍需用户手动粘贴+保存。INSTALL 状态表据此标注为
#    「✅进包（需手动粘贴 1 步）」，⛔ 不写"✅完整"——那是虚假承诺。
#
# ## 用法
#   bash setup.sh [记忆共享中心绝对路径]
#   演练零写入: DRY=1 bash setup.sh  或  bash setup.sh --dry-run
#
# ## 设计: fail-loud + 幂等 + 增量不覆盖 + DRY 零写入
set -uo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'

PKG="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
AD="$PKG/adapters/doubaowork"
OUT="${DOENGLINGZ_CONFIG_DIR:-$HOME/.doubaowork-config}"
DST="$OUT/doubaowork-paste.md"
DRY="${DRY:-0}"
FAIL=0

# ── 参数解析：--dry-run（参数通道）+ 记忆中心路径（$1 或 $2，跳过 --dry-run）──
_MC_ARG=""
for a in "$@"; do
  if [ "$a" = "--dry-run" ]; then DRY=1; else _MC_ARG="$a"; fi
done
if [ "$DRY" = "1" ]; then
  echo -e "${CYAN}[dry-run] 演练模式：展示将做什么，⛔ 一个字节都不写。真装请去掉 --dry-run/DRY 重跑。${NC}"
fi

# ── 记忆中心定位：参数 › MEMORY_CENTER/BULUOTUO_MEMORY_CENTER › 探测（⛔ 不写死任何作者目录名）──
_buluotuo_mc() {
  if [[ -n "${BULUOTUO_MEMORY_CENTER:-}" ]]; then printf '%s' "$BULUOTUO_MEMORY_CENTER"; return; fi
  local d
  for d in "$HOME"/*/.hermes/doenglingz "$HOME"/*/.workbuddy/doenglingz "$HOME"/.workbuddy/doenglingz; do
    if [[ -f "$d/runtime_paths.json" ]]; then
      python3 -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('archive_root',''))" "$d" 2>/dev/null
      return
    fi
  done
  for d in "$HOME"/*/; do
    [[ -d "${d}开发工具" || -d "${d}脚本中心" || -d "${d}记忆规则" || -d "${d}核心层" ]] || continue
    printf '%s' "${d%/}"; return
  done
  printf '%s' ""
}
MC="${_MC_ARG:-${MEMORY_CENTER:-$(_buluotuo_mc)}}"

# ── sed 替换值转义（2026-12-02）：MC 含 \ & | 时裸填会替换坏（| 断表达式·& 表整段匹配）──
_sed_repl() {
  local v="$1"
  v="${v//\\/\\\\}"
  v="${v//&/\\&}"
  v="${v//|/\\|}"
  printf '%s' "$v"
}
SED_MC="$(_sed_repl "$MC")"

# ── 豆包 user_skills 目录定位（多 profile 检测·默认 Default）──
_doubao_user_skills() {
  local base="$HOME/Library/Application Support/DoubaoWork"
  if [ -d "$base/Default/.doubaowork/agent_mode/workspace/.user_skills" ]; then
    printf '%s' "$base/Default/.doubaowork/agent_mode/workspace/.user_skills"; return
  fi
  for p in "$base"/*/; do
    if [ -d "${p}.doubaowork/agent_mode/workspace/.user_skills" ]; then
      printf '%s' "${p}.doubaowork/agent_mode/workspace/.user_skills"; return
    fi
  done
  printf '%s' "$base/Default/.doubaowork/agent_mode/workspace/.user_skills"
}
US="$(_doubao_user_skills)"

say() { printf '%s\n' "$*"; }
run() { if [ "$DRY" -eq 1 ]; then say "  [dry] $*"; else "$@"; fi; }

# ── safe_link <link> <src>：增量安全——⛔绝不覆盖用户实体文件；软链才修正指向；失效软链（源在）重建 ──
safe_link() {
  local link="$1" src="$2" nm; nm="$(basename "$link")"
  if [ -L "$link" ]; then
    if [ -e "$link" ]; then
      if [ "$(readlink "$link")" = "$src" ]; then echo -e "  ${GREEN}[=] ${nm}（已正确）${NC}"
      else ln -sfn "$src" "$link"; echo -e "  ${GREEN}[OK] ${nm}（更新指向）${NC}"; fi
    else
      if [ -e "$src" ]; then
        ln -sfn "$src" "$link"; echo -e "  ${GREEN}[OK] ${nm}（修复失效软链）${NC}"
      else
        echo -e "  ${YELLOW}[skip] ${nm}（失效软链且源缺失）${NC}"
      fi
    fi
  elif [ -e "$link" ]; then
    echo -e "  ${YELLOW}[keep] $nm 已是实体文件，未覆盖（尊重用户已有·本机真身优先）${NC}"
  elif [ -e "$src" ]; then
    ln -s "$src" "$link"; echo -e "  ${GREEN}[OK] ${nm}${NC}"
  else
    echo -e "  ${YELLOW}[skip] ${nm}（源缺失）${NC}"
  fi
}

echo -e "${CYAN}=== 豆包办公端部署（五系统文件 + paste + 端专属Skill） ===${NC}"
say "    配置根: $OUT$( [ "$DRY" = "1" ] && echo '  (dry-run·零写入)' )"
say "    记忆中心: ${MC:-<未找到>}"
say "    user_skills: $US"

# ── [1/8] 记忆中心指纹检测（fail-loud·防装到通用空目录）──────────────────────
# ⚠️ 2026-11-01 D6 补实现：装机链自证标志 BLT_INSTALL_CHAIN=1（安装器委派时注入·C30 裁定）
#    「MC 尚未成型」是**装机中途态**不是失败——判据源＝qodercn/setup.sh 同款范式。
#    此前本端只认「有 核心层/CORE.md」⇒ **首次装机（MC 目录树还没建）必被硬拒**
#    ⇒ 端接入面装不上（2026-11-01 沙箱全新安装实跑 exit=1 实锤·非沙箱假象）。
BLT_EMPTY_MC=0
if [ "${BLT_INSTALL_CHAIN:-}" = "1" ] && { [ ! -d "$MC" ] || [ ! -d "$MC/核心层" ]; }; then
  BLT_EMPTY_MC=1
  echo -e "${YELLOW}[⏳] 记忆中心尚未成型: ${MC:-<未创建>}（装机链内·稍后创建目录树与核心文件·本行≠失败）${NC}"
elif [ ! -d "$MC" ] || [ ! -f "$MC/核心层/CORE.md" ]; then
  echo -e "${RED}[X] 记忆中心不存在或非布洛陀指纹: ${MC:-<未找到>}${NC}"
  echo -e "    请先完成布洛陀五层记忆系统安装，再跑本脚本（或显式传记忆中心绝对路径）。"; exit 1
fi
FP_FAIL=0
fp_file() {
  local f="$MC/$1" kw="${3:-}"
  if [ ! -s "$f" ]; then echo -e "${RED}  [缺] $2: $1${NC}"; FP_FAIL=$((FP_FAIL+1)); return; fi
  if [ -n "$kw" ] && ! grep -q "$kw" "$f"; then echo -e "${RED}  [疑] $2: $1（无\"$kw\"关键词）${NC}"; FP_FAIL=$((FP_FAIL+1)); return; fi
  echo -e "${GREEN}  [OK] $2${NC}"
}
# ⚠️ 2026-11-01 D10 判据面＝落点面根治：`核心层/CORE.md` 是**作者态资产**（作者机的档案库里有），
#    而安装器装给用户的 MC **不装 核心层/**（真装件＝脚本中心/数字分身/知识库/记忆规则/记忆蓝图/记忆蒸馏）
#    ⇒ 拿它当硬指纹 ⇒ **新用户必缺 ⇒ 该端装包必然端接入失败**（2026-11-01 沙箱全新安装实跑
#    doubaowork exit=1 实锤）。修法=硬指纹只认安装器真装件；作者态件降为 ⏳待办（不判红）。
if [ -f "$MC/核心层/CORE.md" ]; then echo -e "  [OK] L1核心层（作者态资产·本机在位）"; else echo -e "  [⏳] L1核心层（作者态资产·新用户机无·不判红）"; fi
fp_file "记忆规则/用户基本规则-铁律版.md" "行为规则" "铁律"
if [ "$FP_FAIL" -gt 0 ] && [ "$BLT_EMPTY_MC" -eq 0 ]; then
  echo -e "${RED}[X] $MC 不是完整的布洛陀五层记忆系统（$FP_FAIL 项指纹缺失）${NC}"; exit 1
fi
if [ "$BLT_EMPTY_MC" -eq 1 ]; then
  echo -e "${YELLOW}[1/8] 记忆中心指纹：装机链中途态放行（指纹件由公共资产腿稍后落齐·⛔ 本行≠已装完·终验由 verify.sh 承接）${NC}"
else
  echo -e "${GREEN}[1/8] 记忆中心指纹通过: $MC${NC}"
fi

# ── [2/8] 五系统文件模板落盘（已存在不覆盖·占位符替换）──────────────────────
echo -e "${YELLOW}[2/8] 五系统文件模板落盘（SOUL/IDENTITY/USER/MEMORY/customPrompt）...${NC}"
run mkdir -p "$OUT"
SYS_FAIL=0
for t in SOUL.md IDENTITY.md USER.md MEMORY.md customPrompt.md; do
  src="$AD/templates/$t"
  dst="$OUT/$t"
  if [ ! -f "$src" ]; then
    echo -e "${RED}  [X] 包内模板缺失: $t${NC}"; SYS_FAIL=$((SYS_FAIL+1)); continue
  fi
  if [ "$DRY" = "1" ]; then
    if [ -e "$dst" ]; then say "  [dry] ${t} 已存在·将跳过（不覆盖用户真身）"; else say "  [dry] 落盘 ${t}（占位符替换后）"; fi
    continue
  fi
  if [ -e "$dst" ]; then
    echo -e "  ${YELLOW}[keep] ${t} 已存在，未覆盖（如需更新请手动比对 templates/${t}）${NC}"
  else
    # 占位符双形态：[记忆共享中心]（install_scripts.PLACEHOLDER 单一真源）+ {记忆共享中心}（zcode 系模板形态）
    sed -e "s|\[记忆共享中心\]|$SED_MC|g" -e "s|{记忆共享中心}|$SED_MC|g" "$src" > "$dst.tmp" && mv "$dst.tmp" "$dst"
    echo -e "  ${GREEN}[OK] 装 $t${NC}"
  fi
done
if [ "$SYS_FAIL" -gt 0 ]; then
  echo -e "${RED}[X] 五系统文件模板缺 $SYS_FAIL 件——⛔ 拒绝装残（T0 指令会 Read 不存在的文件）${NC}"; exit 2
fi
echo -e "${GREEN}[2/8] 五系统文件就位（$OUT/）${NC}"

# ── [3/8] paste.md 从模板生成（占位符替换·每次重新生成确保最新）──────────────
echo -e "${YELLOW}[3/8] 待粘贴文本从模板生成...${NC}"
PASTE_TPL="$AD/templates/paste.md"
if [ ! -f "$PASTE_TPL" ]; then
  echo -e "${RED}[X] 包内 paste 模板缺失: $PASTE_TPL${NC}"; exit 2
fi
if [ "$DRY" = "1" ]; then
  say "  [dry] 将写出 ${DST}（paste 模板 + §10-13 从 customPrompt 派生 + 占位符替换）+ ${DST}.readme"
  bytes=0
else
  run mkdir -p "$OUT"
  # A. §10-13 派生（单一真源=templates/customPrompt.md·防两处手改漂移·2026-12-02）
  DERIVE_SRC="$AD/templates/customPrompt.md"
  DERIVE_BLK="${DST}.block.tmp"
  DERIVE_TMP="${DST}.derive.tmp"
  if [ ! -f "$DERIVE_SRC" ]; then
    echo -e "${RED}[X] 派生源缺失: $DERIVE_SRC${NC}"; exit 2
  fi
  awk '/^## 10\./{f=1} f && /EOF-v3\./{f=0} f' "$DERIVE_SRC" \
    | sed -e 's/^### /#### /' -e 's/^## /### /' > "$DERIVE_BLK"
  _blk_lines=$(wc -l < "$DERIVE_BLK" | tr -d ' ')
  if [ "${_blk_lines:-0}" -lt 40 ]; then
    echo -e "${RED}[X] 派生块异常（仅 ${_blk_lines:-0} 行·源 ${DERIVE_SRC}）——⛔ 拒绝写残件${NC}"; rm -f "$DERIVE_BLK"; exit 2
  fi
  awk -v blk="$DERIVE_BLK" '
    FNR==NR { b = b $0 "\n"; next }
    /DERIVE:10-13 START/ { print; printf "%s", b; skip=1; next }
    /DERIVE:10-13 END/ { skip=0; print; next }
    !skip { print }
  ' "$DERIVE_BLK" "$PASTE_TPL" > "$DERIVE_TMP"
  rm -f "$DERIVE_BLK"
  # B. 占位符替换（派生块里的花括号同批换掉）
  sed -e "s|\[记忆共享中心\]|$SED_MC|g" -e "s|{记忆共享中心}|$SED_MC|g" "$DERIVE_TMP" > "$DST"
  rm -f "$DERIVE_TMP"
  # 说明文件：给人看的，⛔ 不用粘
  cat > "${DST}.readme" <<EOF
# 豆包办公端 · 粘贴说明（**这个文件不用粘**）

待粘贴的内容在同目录的：$(basename "$DST")

## 怎么做

1. 豆包办公 → 左下角点头像 → 设置 → 工作模式任务设置 → 工作任务偏好指令
2. **全选打开 \`$(basename "$DST")\` 的全部内容**（只粘这个文件，⛔ 别粘本说明）
3. 粘贴 → 保存

## ⚠️ 关于字数上限

豆包官方已公布该文本框上限为 10000 字符。
本文件生成的待粘贴文本约 \$(wc -m < "$DST" | tr -d ' ') 字，上限 10000 字。余量以安装器末尾提示为准；接近上限时先精简再追加。
如果以后内容增加接近上限，安装器会自动警告。

## 怎么确认真的生效了

随便问一句：**「你的准则第一条是什么？」**

- 答得出「退一步再动 / 先说假设」⇒ 生效了
- 答不出 ⇒ 没粘上或没保存 ⇒ 回设置里再看一眼那个框

## 为什么这一步必须你手动做

豆包办公**没有规则目录、没有 alwaysApply 机制**（其它端把文件放进目录就自动生效）。
规则唯一常驻通道就是「设置」里那个文本框，平台每次任务自动注入框里的文字。
⇒ 脚本能把文本准备好，**但点那个保存按钮只能你来**。

## 五系统文件已就位

安装器已把五系统文件部署到 \`$OUT/\`：
- SOUL.md（品格+愿景+格式模板）
- IDENTITY.md（身份+署名）
- USER.md（用户画像+童灵core_slice/L6）
- MEMORY.md（导航仪+触发开关+路径索引）
- customPrompt.md（执行准则#10-13+铁律恒驻）

paste.md 首条 T0 指令会强制 AI 每次新会话首条 Read 这五件。
EOF
  bytes=$(wc -c < "$DST" | tr -d ' ')
fi
say "[3/8] 待粘贴文本 ${bytes} 字节（+ 同名 .readme 说明）"

# ── [4/8] Skill 到点必装（端专属2个直部署S1 + 通用10个MC真源→S1软链）──
# 设计：端专属Skill=豆包端独有资产（compatibility: doubao-work），⛔DO NOT放MC/技能配置/共享目录
#       ——其他端会扫描/软链MC/技能配置/，端专属Skill被误加载=混乱（2026-10-06 隔离令根治）
#       端专属2个直接部署到S1（豆包user_skills），通用10个仍走MC/技能配置/真源→S1软链
echo -e "${YELLOW}[4/8] Skill 到点必装（端专属2个直部署S1 + 通用10个MC真源→S1软链）...${NC}"
SK_OK=0
MC_SKILLS="${MC}/技能配置"
for s in "布洛陀-豆包办公规则" "doenglingz-slice-nav-doubao"; do
  src="${AD}/skills/${s}"
  s1_dst="${US}/${s}"
  if [ ! -d "$src" ]; then
    echo -e "${RED}  [X] 包内端专属 Skill 缺失: ${s}${NC}"; FAIL=$((FAIL+1)); continue
  fi
  # 4a. 端专属Skill直接部署到S1（豆包user_skills·不经过MC共享目录·已存在不覆盖）
  if [ "$DRY" = "1" ]; then
    say "  [dry] 部署端专属 ${s} → ${s1_dst}"
  else
    run mkdir -p "$US"
    if [ -e "$s1_dst" ]; then
      echo -e "  ${YELLOW}[keep] ${s}（S1已存在·未覆盖·尊重用户真身）${NC}"
    else
      run cp -r "$src" "$s1_dst"
      if [ -d "$s1_dst" ]; then
        # 占位符三形态：[记忆共享中心] + {记忆共享中心} + <记忆共享中心>（端专属Skill用尖括号形态）
        find "$s1_dst" -name "*.md" -type f | while read -r f; do
          sed -e "s|\[记忆共享中心\]|${SED_MC}|g" -e "s|{记忆共享中心}|${SED_MC}|g" -e "s|<记忆共享中心>|${SED_MC}|g" "$f" > "${f}.tmp" && mv "${f}.tmp" "$f"
        done
        echo -e "  ${GREEN}[OK] ${s}（端专属·直部署S1·占位符已替换）${NC}"
      fi
    fi
  fi
  SK_OK=$((SK_OK+1))
done
echo -e "${GREEN}[4/8] 端专属 Skill: ${SK_OK}/2（直部署S1·不进MC共享目录·其他端不可见）${NC}"

# ── 4c/4d. 通用 Skill 部署（10个·从 references/skills/ → MC/技能配置/ → user_skills 软链）──
# 通用Skill=全端共用资产（awaken-memory-system/clock-loop/daily-buddy/good-good-study/
#   growth-box/meta-aletheia/shall-we-talk/sucair/system-logger/triwich）
# 豆包端 skill_symlink=false（不走 restore-my-skills.sh 的静态软链），由本 setup.sh 自包含部署
GEN_SKILLS=(awaken-memory-system clock-loop daily-buddy good-good-study growth-box meta-aletheia shall-we-talk sucair system-logger triwich)
GEN_OK=0
for s in "${GEN_SKILLS[@]}"; do
  src="${PKG}/references/skills/${s}"
  mc_dst="${MC_SKILLS}/${s}"
  if [ ! -d "$src" ]; then
    echo -e "${RED}  [X] 包内通用 Skill 缺失: ${s}${NC}"; FAIL=$((FAIL+1)); continue
  fi
  # 4c. 部署到MC/技能配置/（统一真源·已存在不覆盖·占位符三形态替换）
  if [ "$DRY" = "1" ]; then
    say "  [dry] 部署通用 ${s} → ${mc_dst}"
  else
    run mkdir -p "$MC_SKILLS"
    if [ -d "$mc_dst" ]; then
      echo -e "  ${YELLOW}[keep] ${s}（MC/技能配置/已存在·未覆盖）${NC}"
    else
      run cp -r "$src" "$mc_dst"
      if [ -d "$mc_dst" ]; then
        find "$mc_dst" -name "*.md" -type f | while read -r f; do
          sed -e "s|\[记忆共享中心\]|${SED_MC}|g" -e "s|{记忆共享中心}|${SED_MC}|g" -e "s|<记忆共享中心>|${SED_MC}|g" "$f" > "${f}.tmp" && mv "${f}.tmp" "$f"
        done
        echo -e "  ${GREEN}[OK] ${s}（通用Skill已部署到MC/技能配置/·占位符已替换）${NC}"
      fi
    fi
  fi
  # 4d. 从MC/技能配置/软链到豆包 user_skills（真源→运行时）
  if [ "$DRY" = "1" ]; then
    say "  [dry] 软链通用 ${s} → ${US}/${s}"
  else
    run mkdir -p "$US"
    safe_link "${US}/${s}" "$mc_dst"
  fi
  GEN_OK=$((GEN_OK+1))
done
echo -e "${GREEN}[4/8] 通用 Skill: ${GEN_OK}/10（真源=MC/技能配置/·运行时=user_skills软链）${NC}"

# ── [5/8] TSL机械校验脚本部署（构造权归脚本不归AI·童灵D3上岗时AI调用relay）──
# 设计哲学：数字分身设计哲学/08-会话级L7验证清单.md §十——根治＝把构造权从AI手里拿走交给脚本
# 豆包端无Stop钩子→AI主动调用脚本（非自绘），脚本机械检查L0-L7可验证部分，AI只许relay stdout
echo -e "${YELLOW}[5/8] TSL机械校验脚本部署（doubaowork_tsl_verify.py → MC/脚本中心/）...${NC}"
TSL_SRC="${AD}/scripts/doubaowork_tsl_verify.py"
TSL_DST="${MC}/脚本中心/doubaowork_tsl_verify.py"
if [ ! -f "$TSL_SRC" ]; then
  echo -e "${RED}  [X] 包内TSL脚本缺失: ${TSL_SRC}${NC}"; FAIL=$((FAIL+1))
else
  if [ "$DRY" = "1" ]; then
    say "  [dry] 部署 TSL脚本 → ${TSL_DST}"
  else
    run mkdir -p "${MC}/脚本中心"
    if [ -f "$TSL_DST" ]; then
      # 已存在：比较版本，版本不同则更新（脚本是基础设施，非用户真身，可覆盖更新）
      src_ver=$(grep -m1 '__version__' "$TSL_SRC" | sed "s/.*= *['\"]//;s/['\"].*//")
      dst_ver=$(grep -m1 '__version__' "$TSL_DST" | sed "s/.*= *['\"]//;s/['\"].*//")
      if [ "$src_ver" != "$dst_ver" ]; then
        run cp "$TSL_SRC" "$TSL_DST"
        echo -e "  ${GREEN}[OK] TSL脚本已更新（${dst_ver}→${src_ver}）${NC}"
      else
        echo -e "  ${GREEN}[=] TSL脚本已为最新（${src_ver}）${NC}"
      fi
    else
      run cp "$TSL_SRC" "$TSL_DST"
      run chmod +x "$TSL_DST"
      echo -e "  ${GREEN}[OK] TSL脚本已部署到MC/脚本中心/（v$(grep -m1 '__version__' "$TSL_SRC" | sed "s/.*= *['\"]//;s/['\"].*//")）${NC}"
    fi
  fi
fi

# ── [5b/8] 知识联邦固定入口部署（kbask + kb_call_audit·2026-11-28 新增）──
# 背景：customPrompt 第12条只认固定入口 kbask；端用户机缺此件时照条文跑必报「文件不存在」。
# 两脚本均支持 BULUOTU_MC 覆盖根目录，端装机由本段传入 MC。
echo -e "${YELLOW}[5b/8] 知识联邦入口部署（kbask + kb_call_audit → MC/脚本中心/）...${NC}"
KB_SRC="${AD}/scripts/kbask"
AUD_SRC="${AD}/scripts/kb_call_audit.py"
KB_DST="${MC}/脚本中心/kbask"
AUD_DST="${MC}/脚本中心/kb_call_audit.py"
if [ ! -f "$KB_SRC" ] || [ ! -f "$AUD_SRC" ]; then
  echo -e "${RED}  [X] 包内知识联邦入口缺失: ${KB_SRC} / ${AUD_SRC}${NC}"; FAIL=$((FAIL+1))
else
  if [ "$DRY" = "1" ]; then
    say "  [dry] kbask → ${KB_DST}"
    say "  [dry] kb_call_audit → ${AUD_DST}"
  else
    run mkdir -p "${MC}/脚本中心"
    run cp "$KB_SRC" "$KB_DST"
    run chmod +x "$KB_DST"
    run cp "$AUD_SRC" "$AUD_DST"
    echo -e "  ${GREEN}[OK] kbask 与 kb_call_audit 已部署（调用前置 BULUOTU_MC=${MC}）${NC}"
  fi
fi

# ── [5c/8] 知识联邦检索源骨架（端形态·2026-11-29 新增）──
# 背景：引擎-min 落 <MC>/知识联邦引擎 后，检索源按「<MC>/知识库/{知识池,读书笔记,概念卡,AI学习库,蓝图索引卡}」
#   探测；不建骨架 ⇒ search_kb 恒「两种布局均缺失·检索源不可达」⇒ 端用户检索 0 候选，
#   被误读成「装了没反应」。建空骨架 + 放置说明，把「没库」与「坏了」分开。
echo -e "${YELLOW}[5c/8] 知识联邦检索源骨架（${MC}/知识库/）...${NC}"
KBROOT="${MC}/知识库"
if [ "$DRY" = "1" ]; then
  say "  [dry] mkdir -p ${KBROOT}/{知识池,读书笔记,概念卡,AI学习库,蓝图索引卡} + ${MC}/成长箱/learnings"
  say "  [dry] 写 ${KBROOT}/README-往这里放卡.md"
else
  for d in 知识池 读书笔记 概念卡 AI学习库 蓝图索引卡; do run mkdir -p "${KBROOT}/${d}"; done
  run mkdir -p "${MC}/成长箱/learnings"
  if [ ! -f "${KBROOT}/README-往这里放卡.md" ]; then
    # 2026-11-29 双真源消除：原为 heredoc 内嵌全文，与包内 references/知识联邦种子卡/README-往这里放卡.md
    #   同文两份 ⇒ 改一处漏一处 ⇒ 端用户拿到的说明与包内资产漂移。改为从包内资产复制（单一真源）。
    if [ -f "${PKG}/references/知识联邦种子卡/README-往这里放卡.md" ]; then
      run cp "${PKG}/references/知识联邦种子卡/README-往这里放卡.md" "${KBROOT}/README-往这里放卡.md"
      say "  [OK] 已写 ${KBROOT}/README-往这里放卡.md"
    else
      echo -e "${YELLOW}  [WARN] 包内缺 references/知识联邦种子卡/README-往这里放卡.md（放卡说明缺失）${NC}"
    fi
  fi
  SEED_DIR="${PKG}/references/知识联邦种子卡"
  SEED_CARD="立场卡#S000-装完即可检索的示例卡.md"
  if [ -d "$SEED_DIR" ]; then
    if [ ! -f "${KBROOT}/AI学习库/${SEED_CARD}" ]; then
      run cp "${SEED_DIR}/${SEED_CARD}" "${KBROOT}/AI学习库/"
      say "  [OK] 种子示例卡已放入 AI学习库/（唯一示例·可随时删除）"
    else
      say "  [skip] 种子示例卡已存在"
    fi
  else
    say "  [WARN] 包内缺 references/知识联邦种子卡（首次自检将无样本可命中）"
  fi
  echo -e "  ${GREEN}[OK] 检索源骨架已就位（空库时 kbask 返回 0 候选并显形「检索源为空」）${NC}"
fi

# ── [5d/8] 知识联邦装机自愈与验收（2026-11-29·用户面零命令）──
# 立场：老用户不该被要求敲命令排障。安装程序自己发现残件、自己补、自己再验、自己报一句话结论。
# 顺序：探活 →（失败则）全量重落必备件 → 再探活 → 种子卡召回 → 用户面一句话报态。
echo -e "${YELLOW}[5d/8] 知识联邦装机自愈与验收（引擎 + 检索源 + 示例卡）...${NC}"

kb_probe() {
  # 返回 kbask --probe 的 rc（0/3/4）
  BULUOTU_MC="${MC}" bash "${MC}/脚本中心/kbask" --probe >/tmp/kb_probe.$$ 2>&1
  return ${?}
}

kb_repair() {
  # 幂等重落：包内引擎全量覆盖 + kbask 覆盖（只刷新包内件，⛔不删用户 cache/vectors/卡）
  local esrc="${PKG}/references/知识联邦引擎-min"
  local edst="${MC}/脚本中心/知识联邦引擎"
  [ -d "$esrc" ] || return 1
  run mkdir -p "${MC}/脚本中心" "$edst"
  run mkdir -p "$edst/scripts"
  run cp -R "${esrc}/scripts/." "$edst/scripts/"
  for f in route_table.json requirements.txt ENGINE-README.md; do
    [ -f "$esrc/$f" ] && run cp "$esrc/$f" "$edst/$f"
  done
  if [ -f "${AD}/scripts/kbask" ]; then
    run cp "${AD}/scripts/kbask" "${MC}/脚本中心/kbask"
    run chmod +x "${MC}/脚本中心/kbask"
  fi
  return 0
}

if [ "$DRY" = "1" ]; then
  say "  [dry] probe →（失败则）kb_repair 重落必备件 → 复探 → 种子卡召回 → 一句话报态"
else
  if [ ! -f "${MC}/脚本中心/kbask" ]; then
    echo -e "${YELLOW}  [skip] ${MC}/脚本中心/kbask 不存在（[5b/8] 未落，本级无法自检）${NC}"
  else
    KB_FIXED="0"
    kb_probe; KB_RC=${?}
    if [ "${KB_RC}" -ne 0 ]; then
      echo -e "${YELLOW}  [fix] 探活 rc=${KB_RC}（3=引擎目录全无 / 4=引擎在位缺 search_kb.py）→ 自动重落包内必备件${NC}"
      if kb_repair; then KB_FIXED="1"; else echo -e "${RED}  [X] 包内引擎源缺失，无法自愈${NC}"; fi
      kb_probe; KB_RC=${?}
    fi
    KB_PROBE_LINE="$(head -1 /tmp/kb_probe.$$ 2>/dev/null)"
    if [ "${KB_RC}" -eq 0 ]; then
      HIT_OUT="$(BULUOTU_MC="${MC}" bash "${MC}/脚本中心/kbask" "装完即可检索的示例卡" 2>&1)"
      if printf '%s' "${HIT_OUT}" | grep -qE '^\[1\]'; then
        HIT_LINE="$(printf '%s\n' "${HIT_OUT}" | grep -E '^\[1\]' | head -1)"
        if [ "${KB_FIXED}" = "1" ]; then
          echo -e "${GREEN}  [OK] 知识联邦：已自愈并就绪（引擎 ✅ / 示例卡命中 ✅）${NC}"
        else
          echo -e "${GREEN}  [OK] 知识联邦：已就绪（引擎 ✅ / 示例卡命中 ✅）${NC}"
        fi
        echo "       ${HIT_LINE}"
      else
        echo -e "${YELLOW}  [WARN] 知识联邦：引擎已就绪，示例卡暂未命中（首次建缓存中，稍后再查即可）${NC}"
      fi
      # 卡目录体检（提示型·⛔不移动用户文件）
      MISPLACED="$(find "${KBROOT}/知识池" "${KBROOT}/读书笔记" "${KBROOT}/概念卡" "${KBROOT}/蓝图索引卡" -maxdepth 1 -name "立场卡#*" 2>/dev/null | head -3)"
      if [ -n "${MISPLACED}" ]; then
        echo -e "${YELLOW}  [提示] 有立场卡放在了非 AI学习库 目录，可能检索不到（不自动移动）：${MISPLACED}${NC}"
      fi
    else
      echo -e "${RED}  [X] 知识联邦：未就绪（复探仍 rc=${KB_RC}）${NC}"
      echo "       探针原文：${KB_PROBE_LINE}"
      echo "       exit 3=引擎目录全无 / exit 4=引擎在位但缺 search_kb.py（包内源缺失或磁盘权限）"
      FAIL=$((FAIL+1))
    fi
    rm -f /tmp/kb_probe.$$
  fi
fi

# ── [6/8] launchd 机械巡逻部署（巡逻脚本落盘 + plist 落位 + bootstrap·对齐 traework）──
# 设计：launchd 是跨工具中立的机械保底（2026-10-09 新增，补豆包端唯独缺失的机械巡逻层）。
PATROL_SRC="$AD/scripts/route_doubaowork_patrol.sh"
PATROL_DST_DIR="$MC/脚本中心/Skill路由引擎/scripts"
PLIST_TMPL="$AD/scripts/com.buluotuo.doubaowork.patrol.plist"
PLIST="$HOME/Library/LaunchAgents/com.buluotuo.doubaowork.patrol.plist"
INSTALL_LD="$AD/scripts/install_launchd.sh"
echo -e "${YELLOW}[6/8] launchd 机械巡逻部署（巡逻脚本 + plist + bootstrap）...${NC}"

# 6a. 巡逻脚本落盘（plist ProgramArguments 指向此·缺则 launchd 跑空=守卫全死）
#    已存在不覆盖：作者机该路径是作者态 v0.1（含 platform check 完整4腿），
#    装机态 v0.2 只3腿，⛔不得用装机态覆盖作者真身（对齐 setup 增量哲学）。
PATROL_DST="$PATROL_DST_DIR/route_doubaowork_patrol.sh"
if [ ! -f "$PATROL_SRC" ]; then
  echo -e "${RED}  [X] 包内巡逻脚本缺失: $PATROL_SRC${NC}"; FAIL=$((FAIL+1))
elif [ "$DRY" = "1" ]; then
  if [ -e "$PATROL_DST" ]; then say "  [dry] 巡逻脚本已存在·跳过（不覆盖真身）"; else say "  [dry] 落盘巡逻脚本 → $PATROL_DST"; fi
elif [ -e "$PATROL_DST" ]; then
  echo -e "  ${YELLOW}[keep] 巡逻脚本已存在，未覆盖（尊重作者态真身·如需更新手动比对）${NC}"
else
  run mkdir -p "$PATROL_DST_DIR"
  sed -e "s|\[记忆共享中心\]|$SED_MC|g" -e "s|{记忆共享中心}|$SED_MC|g" "$PATROL_SRC" > "$PATROL_DST"
  run chmod +x "$PATROL_DST"
  echo -e "${GREEN}  [OK] 巡逻脚本已落盘（占位符已替换）${NC}"
fi

# 6b. plist 落位（幂等：已真实安装/不含占位符则跳过，防 sed 叠写）
if [ ! -f "$PLIST_TMPL" ]; then
  echo -e "${RED}  [X] 包内 plist 模板缺失: $PLIST_TMPL${NC}"; FAIL=$((FAIL+1))
elif [ "$DRY" = "1" ]; then
  say "  [dry] plist 落位 → $PLIST"
elif [ -f "$PLIST" ] && ! grep -qF '[记忆共享中心]' "$PLIST"; then
  echo -e "  ${YELLOW}[=] plist 已安装（占位符已替换）·跳过${NC}"
elif [ -n "${DOENGLINGZ_CONFIG_DIR:-}" ]; then
  # ⚠️ 2026-11-01 隔离装防护：launchd 是**端真机专属面**（~/Library/LaunchAgents）⇒
  #    隔离装不得写真机 ⇒ 显形跳过（⛔不静默·不假绿：真实装机时 DOENGLINGZ_CONFIG_DIR 未设·正常装）。
  echo -e "  ${YELLOW}[skip] 隔离装（DOENGLINGZ_CONFIG_DIR 已设）——launchd plist 面跳过·不写真机 LaunchAgents${NC}"
else
  run mkdir -p "$(dirname "$PLIST")"
  sed -e "s|\[记忆共享中心\]|$SED_MC|g" -e "s|{记忆共享中心}|$SED_MC|g" "$PLIST_TMPL" > "$PLIST"
  echo -e "${GREEN}  [OK] plist 已落位（占位符已替换）${NC}"
fi

# 6c. bootstrap（尽力自动·失败给手动指令·不假绿·需手动不计 FAIL 不阻塞）
if [ "$DRY" = "1" ]; then
  say "  [dry] 跳过 bootstrap"
elif [ -n "${DOENGLINGZ_CONFIG_DIR:-}" ]; then
  # ⚠️ 2026-11-01 隔离装防护：bootstrap 会真注册 launchd 到真机 ⇒ 隔离装显形跳过。
  say "  [skip] 隔离装（DOENGLINGZ_CONFIG_DIR 已设）——launchd bootstrap 面跳过·不写真机"
elif [ -f "$INSTALL_LD" ]; then
  if bash "$INSTALL_LD" </dev/null; then
    echo -e "${GREEN}  [OK] launchd patrol 已注册${NC}"
  else
    echo -e "${YELLOW}  [!] launchd 需手动注册（见上方命令）·文件已全量落盘·未假绿${NC}"
  fi
else
  echo -e "${YELLOW}  [!] 缺 install_launchd.sh·手动: launchctl bootstrap gui/\$(id -u) $PLIST${NC}"
fi
# 6d. 对账层（2026-11-28 新增）：脚本落盘 + plist 落位 + bootstrap
#     存在理由：9:00/21:00 对账层原寄生在云端 cronjob（任务绑本地、但本机 app 离线时平台降级云端
#     执行 → 连续多轮「环境错配」空转）。下沉 launchd 后与云端在线状态无关，Mac 唤醒即跑。
RECON_SRC="$AD/scripts/route_doubaowork_reconcile.sh"
RECON_DST="$PATROL_DST_DIR/route_doubaowork_reconcile.sh"
RECON_TMPL="$AD/scripts/com.buluotuo.doubaowork.reconcile.plist"
RECON_PLIST="$HOME/Library/LaunchAgents/com.buluotuo.doubaowork.reconcile.plist"
if [ ! -f "$RECON_SRC" ]; then
  echo -e "${RED}  [X] 包内对账脚本缺失: $RECON_SRC${NC}"; FAIL=$((FAIL+1))
elif [ "$DRY" = "1" ]; then
  say "  [dry] 对账脚本/plist 落位（${RECON_DST} / ${RECON_PLIST}）"
elif [ -e "$RECON_DST" ]; then
  echo -e "  ${YELLOW}[keep] 对账脚本已存在，未覆盖${NC}"
else
  run mkdir -p "$PATROL_DST_DIR"
  sed -e "s|\[记忆共享中心\]|$SED_MC|g" -e "s|{记忆共享中心}|$SED_MC|g" "$RECON_SRC" > "$RECON_DST"
  run chmod +x "$RECON_DST"
  echo -e "${GREEN}  [OK] 对账脚本已落盘${NC}"
fi

if [ ! -f "$RECON_TMPL" ]; then
  echo -e "${RED}  [X] 包内对账 plist 模板缺失: $RECON_TMPL${NC}"; FAIL=$((FAIL+1))
elif [ "$DRY" = "1" ]; then
  say "  [dry] 对账 plist 落位 → $RECON_PLIST"
elif [ -f "$RECON_PLIST" ] && ! grep -qF '[记忆共享中心]' "$RECON_PLIST"; then
  echo -e "  ${YELLOW}[=] 对账 plist 已安装·跳过${NC}"
elif [ -n "${DOENGLINGZ_CONFIG_DIR:-}" ]; then
  echo -e "  ${YELLOW}[skip] 隔离装（DOENGLINGZ_CONFIG_DIR 已设）——对账 plist 面跳过${NC}"
else
  run mkdir -p "$(dirname "$RECON_PLIST")"
  sed -e "s|\[记忆共享中心\]|$SED_MC|g" -e "s|{记忆共享中心}|$SED_MC|g" "$RECON_TMPL" > "$RECON_PLIST"
  echo -e "${GREEN}  [OK] 对账 plist 已落位${NC}"
fi

if [ "$DRY" = "1" ] || [ -n "${DOENGLINGZ_CONFIG_DIR:-}" ]; then
  say "  [skip] 对账层 bootstrap 跳过（dry 或隔离装）"
elif launchctl bootstrap "gui/$(id -u)" "$RECON_PLIST" >/dev/null 2>&1 || launchctl print "gui/$(id -u)/com.buluotuo.doubaowork.reconcile" >/dev/null 2>&1; then
  echo -e "${GREEN}  [OK] launchd 对账层已注册${NC}"
else
  echo -e "${YELLOW}  [!] 对账层需手动注册: launchctl bootstrap gui/\$(id -u) $RECON_PLIST${NC}"
fi
echo -e "${GREEN}[6/8] launchd 机械巡逻部署完成（调度注册可能需手动 1 步）${NC}"

# ── [7/8] 自检：五系统文件在位 + paste 非空/关键段/无私人内容 + Skill 可达 + TSL脚本可达 ────
echo -e "${YELLOW}[7/8] 自检...${NC}"
if [ "$DRY" = "1" ]; then say "  [dry] 跳过自检"; else
  V_FAIL=0
  # 五系统文件在位
  for t in SOUL.md IDENTITY.md USER.md MEMORY.md customPrompt.md; do
    if [ ! -s "$OUT/$t" ]; then
      echo -e "${RED}  [X] 五系统文件缺失或为空: $t${NC}"; V_FAIL=$((V_FAIL+1))
    fi
  done
  # paste 非空+关键段
  if [ ! -s "$DST" ]; then echo -e "${RED}  [X] paste 产出为空${NC}"; V_FAIL=$((V_FAIL+1)); fi
  miss=""
  for k in "执行准则" "实事求是" "反绕过" "先看清" "T0" "SOUL" "童灵"; do
    grep -q "$k" "$DST" || miss="$miss $k"
  done
  if [ -n "$miss" ]; then
    echo -e "${RED}  [X] paste 关键段缺失：${miss}——⛔ 粘过去也是残的${NC}"; V_FAIL=$((V_FAIL+1))
  fi
  # ⛔ 私人内容闸：与包内同一判据（pkg_cleanliness_check）保持一致
  if grep -qE "$(printf '\xe5\x93\xa5')" "$DST"; then
    echo -e "${RED}  [X] paste 含私人称谓——⛔ 不可发给用户${NC}"; V_FAIL=$((V_FAIL+1))
  fi
  # 五系统文件也查私人称谓（模板脱敏校验）
  for t in SOUL.md IDENTITY.md USER.md MEMORY.md customPrompt.md; do
    if grep -qE "$(printf '\xe5\x93\xa5')" "$OUT/$t" 2>/dev/null; then
      echo -e "${RED}  [X] $t 含私人称谓——模板脱敏失败${NC}"; V_FAIL=$((V_FAIL+1))
    fi
  done
  # Skill 可达（端专属2个+通用10个=12个）
  for s in "布洛陀-豆包办公规则" "doenglingz-slice-nav-doubao" awaken-memory-system clock-loop daily-buddy good-good-study growth-box meta-aletheia shall-we-talk sucair system-logger triwich; do
    if [ ! -e "$US/$s" ]; then
      echo -e "${RED}  [X] Skill 不可达: $s${NC}"; V_FAIL=$((V_FAIL+1))
    fi
  done
  # TSL脚本可达
  if [ ! -f "${MC}/脚本中心/doubaowork_tsl_verify.py" ]; then
    echo -e "${RED}  [X] TSL脚本不可达: ${MC}/脚本中心/doubaowork_tsl_verify.py${NC}"; V_FAIL=$((V_FAIL+1))
  fi
  if [ "$V_FAIL" -gt 0 ]; then
    echo -e "${RED}[X] 自检 $V_FAIL 项未过——⛔ 不可视为安装成功${NC}"; exit 1
  fi
  echo -e "${GREEN}[7/8] 自检 ✅（五系统文件在位·paste 关键段齐全·无私人内容·Skill 可达·TSL脚本可达）${NC}"
fi

# ── [8/8] 如实交付 ────────────────────────────────────────────────────────
echo -e "${GREEN}[8/8] ✅ 就绪${NC}"
if [ "$DRY" = "1" ]; then
  say ""
  say "[dry-run] 真实运行时：把 $DST 全部内容粘进「设置 → 工作模式任务设置 → 工作任务偏好指令」并保存。"
  exit 0
fi
# 统计字符数（中文按字计，非字节）+ 占比
chars=$(wc -m < "$DST" | tr -d ' ')
LIMIT=10000
pct=$(( chars * 100 / LIMIT ))
remain=$(( LIMIT - chars ))
say ""
say "⚠️ **还有 1 步必须你手动做**（本端机制使然，脚本代劳不了）："
say "   豆包办公 → 设置 → 工作模式任务设置 → 工作任务偏好指令"
say "   把 $DST 全文（共 ${chars} 字 / 上限 ${LIMIT} 字 · 已用 ${pct}% · 剩 ${remain} 字）粘进去 → 保存"
say ""
if [ "$pct" -ge 90 ]; then
  say "   🔴 警告：已用 ${pct}%，接近上限！如需追加个人偏好，请先精简 paste.md 里用不上的段落。"
elif [ "$pct" -ge 70 ]; then
  say "   🟡 提醒：已用 ${pct}%，剩余 ${remain} 字，追加个人偏好时注意不要超限。"
else
  say "   ✅ 字数充足（已用 ${pct}%），可放心在末尾追加自己的个性化偏好。"
fi
say ""
say "   五系统文件已部署到 $OUT/（T0 指令强制每次新会话首条 Read）"
say "   12 个 Skill（2端专属+10通用）已软链到 $US/"
if launchctl print "gui/$(id -u)/com.buluotuo.doubaowork.patrol" >/dev/null 2>&1; then
  say "   机械巡逻 launchd 已注册（每30分钟·跨工具保底）"
else
  say "   ⚠️ 机械巡逻待注册（1步·系统终端执行）：bash $INSTALL_LD"
fi
say ""
say "   粘完请自检：随便问一句「你的准则第一条是什么」，答不上来 = 没生效。"
exit 0
