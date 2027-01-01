### v4.22.0 — 2027-01-01 10:5x（规则文档↔脚本 hash 对账·双本账物理拦截·WorkBuddy）

- **动因**：你采纳 AI 独立观察「给规则文件和脚本加 hash 对账」。v1.1.0 脚本头仍写「二者不一致以本件为准」＝容忍双本账；只改文档或只改脚本常量时，现有版本闸抓不到。
- **改**：`card_quality_gate.py` v1.2.0 新增 `rule_hash()`（规范化 JSON `sha256[:12]`）与 `check_rule_doc()`，运行时解析 `references/a-gate-rules.md` 的 `RULES-FINGERPRINT` 机读块（⛔脚本内手抄文档阈值，#C0048），与自身常量现算 hash 对账（#C0028）；任一 CLI 分支入口前置，不等即 `RULE_SYNC=RED` rc=1 并点名差异字段，`--show-rules` 输出附 `rule_hash`；`--self-test` 补 `RULE_SYNC` 正负双关。`a-gate-rules.md` 升 v1.2.0 增 §六与机读块；`eval-set.md` R21 同步。
- **自证**：真文档 `rule_hash=31605964d3bf`，`--show-rules`/`--self-test` 绿；真实文档变异 `MIN_TAG_REUSE 0.20→0.10` 后两命令均 rc=1 且输出 `❌ RULE_SYNC=RED ... 差异=constants.MIN_TAG_REUSE(doc=0.1,script=0.2)`，恢复回绿；15/15 单测、编排闸正负、anchor_reach、版本闸、#12 78 卡全绿。
- **边界**：改规则唯一正门＝同轮改机读块＋脚本常量＋自验＋抬版；⛔不增运行时覆盖参数或跳过开关。

### v4.21.1 — 2027-01-01 10:0x（A1—A7 写死为不可调参硬条款·WorkBuddy）

- **动因**：皮叔令「启动童灵，把 A1-A7 写死成可执行条款」。实查 `card_quality_gate.py` v1.0.0 仍暴露 `--min-tag-reuse`、`--min-related` CLI 调参口子，且 `gate()` 签名带阈值形参，`--self-test` 只覆盖 A2/A3/A4/A6，文档说「写死」而执行体仍可绕。
- **改**：`scripts/card_quality_gate.py` v1.1.0：五条阈值固化为模块常量（`MIN_TAG_REUSE=0.20`、`MIN_RELATED=0.60`、`MIN_GRAM_COV=0.70`、`QUOTE_MIN_LEN=2`、`QUOTE_MAX_LEN=80`），`gate()` 签名移除阈值形参、CLI 移除调参参数、无 `--skip`/`--force`；新增 `--show-rules` 机读规则清单与 `--json`；`--self-test` 升为 A0—A7 逐项负例＋正例＋不可调参/无跳过开关自证。`references/a-gate-rules.md` 升 v1.1.0 同步不可覆盖条款；`eval-set.md` R21 同步自验口径。
- **自证**：`py_compile` OK；`--self-test` = `SELFTEST:OK A0..A7 逐项负例均红且点名｜正例绿｜常量不可调参无跳过开关`；`test_sucair` 15/15 OK；`orchestration_check.sh` 与 `--negative` 10/10 RED OK；`anchor_reach_check.py` OK；#12 78 卡实跑 `A_GRADE=GREEN`；传 `--min-tag-reuse 0.01` 实测 rc=2 拒收。
- **边界**：判据仍外生，改阈值只能改常量＋规则真源＋自验＋抬版同步生效，⛔不提供运行时覆盖。

### v4.21.0 — 2027-01-01 09:2x（读书主线内容质量物理闸 + 多窗口子代理附则·WorkBuddy）

- **动因**：#12《建国以来毛泽东文稿》4 册×3 窗口试抽 78 卡，机检零违规却出现 29 卡 35 处原文外引号、23 张应用场景缺句号、标签复用 6.8%（全池 38.1%、前四本 20.9%—32.2%）、关联密度 42% 且 related「必填/选填」口径打架。根因不在执行者：读书主线 C3 三问与 Step4 全靠 AI 文本自评，引文回源与去重凭证只存在于蓝图卡分支（B2/B5），且执行本体未规定多窗口/子代理权限分界。
- **改**：① 新增 `scripts/card_quality_gate.py`（A1—A7 内容质量出厂闸，rc≠0 逐条点名卡号/字段，`--self-test` 正负双关）；② 新增 `references/multi-window-protocol.md`（子代理只出草案 JSON、主代理统一落库、A 线七项、受控高频词表 32 词、去重凭证 `.dedup_evidence.json`、统一领号顺序）；③ `references/flow-read.md` v1.0.4 在 C3→Step3 与 Step4 挂物理拦截、统一 related 为必填并纳入 A6、自检清单补一行；④ `SKILL.md` Poka-Yoke 定值式防错与 references 索引同步；⑤ `eval-set.md` / `test_sucair.py` 补 A 线闸负例用例。
- **自证**：`card_quality_gate.py --self-test` 正例绿/负例红且 A2/A3/A4/A6 逐条点名；#12 78 卡实跑 `A_GRADE=GREEN`；`test_sucair`、`orchestration_check.sh`（含 `--negative`）、`anchor_reach_check.py` 全绿。
- **边界**：不纳入 card_type 占比、summary 措辞、usage 与核心启发取值（防改类凑数）；存量书与 INDEX 存量红不回改。

### v4.20.6 — 2026-12-25 10:46（文章蒸馏落点改迁 `精选文章/` 打通联邦引擎·Antigravity）

- **动因**：实盘核查发现 `search_kb.py` 按 2026-11-02 旧令对 `05-知识池/文章卡片/` 实施整夹屏蔽（`_POOL_EXCLUDE_DIRS = {"文章卡片"}`），而 `sucair` 仍默认把新蒸馏文章写进该目录，导致新蒸馏外部精品文章无法进入联邦知识引擎检索。
- **改**：经你确认「OK」，保持旧 `05-知识池/文章卡片/`（30 件）继续屏蔽不动，将 `sucair` 新蒸馏文章/论文/推文串落点统一迁移至 `05-知识池/精选文章/`（同步更新 `references/config.yaml`、`references/flow-read.md`、`references/eval-set.md`、`scripts/note_validator.py` 兼容双目录），天然绕开 `_POOL_EXCLUDE_DIRS` 直通联邦检索。备份落 `记忆琥珀/sucair-jingxuan-20261225/`。

### v4.20.5 — 2026-12-03 06:26（清单条目同行降级声明补齐·Qoder Desktop）

- **动因**：上一版往顶层清单加的发布者工具行只写裸路径，被 mirror-sync 的「承诺路径门禁 A8（检查⑪-白名单前移到进包当场）」拦下（RED 命中本文件 2 条）——该闸要求命中行或其后可见窗内含降级标记，段头声明不在窗内。
- **改**：每条清单行**同行**补「作者侧件·未随本安装包分发」，⛔改门禁放宽判据（放宽＝把既有假绿制度化）。清单内容与条数不变。

### v4.20.4 — 2026-12-03 06:24（声明账回正·Qoder Desktop）

- **撤销**：上条 v4.20.3 所述「往细则插 `> **本文件适用域**` 段」落点选错——本体系降级声明的唯一住所是本文件 `## 📦 发布自包含依赖清单`（原文自述「各消费处原文不改写」），另插＝第二本声明账（内部记录）。已回退，改在本清单**加行点名**（kb_no_map.py；并新建本段（本 Skill 此前无顶层清单＝真缺口））。
- **消费方同步**：`entry_reachability_check.py` 撤自造豁免正则 `FILE_SCOPE_DECL_RE`，改 `skill_cured_names()` 跨文件读本清单（段边界硬停，⛔整文件吞并）；夹具 26/26 含 T22 跨文件豁免／T23 未点名不豁免／T23b 段界不外溢。

### v4.20.3 — 2026-12-03 00:43（H-10 端用户可达性降级声明补齐·Qoder Desktop）

> **订正（2026-12-03 06:20·Qoder Desktop）**：本条所述「5 份随包文档补 `> **本文件适用域**` 段」的落点**选错**——
> 本体系对降级声明的既定唯一住所是 SKILL.md 顶层 `## 📦 发布自包含依赖清单`（该段原文自述「各消费处原文不改写」），
> 且 clock-loop 该段此前已点名 mirror-sync.py／generate_release.py／skill_pack_completeness.py。
> 另插声明段＝第二本声明账，已于同日回退（内部记录）。正解＝在既有顶层清单**加行点名**＋
> 盘点器改读跨文件清单豁免（`skill_cured_names`）。历史原文按「不覆写」保留，以本注为准。

- **动因**：`author-qa-exclude.json`（2026-10-26 立）`_meta.residual` 自记的 H-10——「SKILL.md/细则仍引用不随包分发的发布者工具，端用户侧宜补降级声明」挂了 37 天未销。
- **改**：`references/flow-read.md` 各补一行 `> **本文件适用域**：发布者侧（逐件点名）……装机端判 **N/A（发布者工具·未随包分发）** 为合法终态并跳过本节`，并给端侧等价入口（`references/scripts/smoke_test.py` 结构＋账实／`platform_compat.py` 平台适配）。
- **判据接线**：`entry_reachability_check.py` 新增文件级适用域声明识别（`FILE_SCOPE_DECL_RE`）＋邻域点名降级窗口（≤6 行，⛔窗口泛化）；`three_way_gate.py` ⑦腿据此由🟡盘点升为**默认硬闸**，存量棘轮基线由 17 件重算为 **0 件**。
- **自证**：盘点器负例夹具 25/25（含 T22 文件级声明生效／T23 未点名不得顺带豁免）；真包变异注入一条新死引用 → 死引用 0→1 且点名文档行 ⇒ 仪器有牙。

---
name: CHANGELOG
description: 历史版本变更记录。当前版本信息在 SKILL.md 头部。
normative_vocab: "RFC2119-equivalent (see 指令编写规范 §1.1)"
---
### v4.20.2 — 2026-12-02（作者域闸三态分账·端机 G-04/G-05 根治）

- **背景**：盛磊 Windows 端机 V2.2.33 反馈——`bp_factory --ship` 恒判「⚠️ 未验证 2 项」（越位闸／真尺），`bp_causal_ab.py` 直接 `FileNotFoundError`，28 张蓝图卡因果层永久挂 pending。端侧问「废弃还是补发」。
- **定性**：假二选一。`eval_set.json`（gate0 33 题真值＝发布者逐题价值判定·targets 指向发布者卡库）与 `gate0_rewrite_ab.py`（作者侧 QA 件）都**未废弃、也未登记排除**，是「从未纳入 知识联邦引擎-min 分发集」；而本 Skill 的 `flow-read.md` B5 明文让端用户跑 `--ship` ⇒ 文档承诺面与分发面脱钩。补发也无意义：端机没有那些目标卡，跑不出有意义的绿。
- **改法**：新增 `author_domain_gate()` 三态判据（run／na／missing）＋ `AUTHOR_DOMAIN_DEPS` 登记＋本域凭证台账 `.author_domain_seen.json`。越位闸与真尺闸在装机域判 **⚪ 不适用·作者域**（独立分账，⛔混进失败也⛔混进待办·立场卡 #C0450）；`bp_causal_ab.py` 缺真值时清洁退出并指自建入口（包内 `references/自建33题-答题页-v1.html`），⛔抛 traceback。
- **防假绿**：⛔拿「文件不在」直接判不适用——作者机误删真值会被静默放行。判据＝本域台账**是否曾见过**该依赖：曾见过现缺失 ⇒ ⛔ 判红阻塞；从未见过 ⇒ ⚪ 不适用。与 `step_b2_evidence` 凭证制同构。
- **规范面**：守卫编写规范 v1.2.334 新增 §十·1「作者域／装机域适用域切分」，本条为其产品面落地之一。
- **验证**：`py_compile` 双件通过；作者机真值在位 ⇒ 两闸照常跑（run 态，行为不变）；装机态由 e2e/隔离装实测覆盖。

### v4.20.1 — 2026-11-29（改名收口：正文称呼「读书助手」→「素裁」·触发词保留）

- **背景**：2026-09-30 包面 README 已把产品名改为「素裁 / sucair」（CHANGELOG 记「读书助手更名『素裁 / sucair』」），但源侧 SKILL.md 本体标题、description 首句与正文 8 处仍写「读书助手」，包内 INSTALL 两处表更把「读书助手 / sucair / 素裁」三名列在同一行⇒同一 Skill 三个名，用户与 AI 均无法判定现行名。
- **改名定性**：非错别字修正。产品名承载力不足才是根因——Skill 职责已从「读书做笔记」演进为「知识包生产线（精华+永久卡片+题库写入知识池）」，旧名装不下新内容。
- **改法**：源侧 SKILL.md 正文称呼统一「读书助手」→「素裁」（标题行、description 首句、优先级声明、互斥分工表述、铁律行、阶段表 L1 行、写入新卡片行、功能定位行、功能重叠行共 9 处）；**trigger 字段与 description 触发词表内的「读书助手」保留**（旧口令直呼不断），仅触发表括注改「（旧名仍可直呼·现行名『素裁』）」。
- **包面**：INSTALL 两处 Skill 表「读书助手 / sucair / 素裁」三列并排改「素裁 / sucair」两列；包内 SKILL.md 本体由 mirror-sync 投影同步（`skills-bulk-sucair`·intersection_only·deident_only）。
- **验证**：源侧「读书助手」残留仅 3 处且全为触发词相关（frontmatter trigger 行、description 触发词行、触发表行）；「素裁」出现 11 处；版本真值守卫生效，本条随内容变更抬 patch 4.20.0→4.20.1。
- 回滚点=记忆琥珀/sucair改名素裁-20261129/。

### v4.20.0 — 2026-10-28 16:2x（母卡 trust 接通：bp_index_verify 等价机验上线）

- **2026-11-27 跨平台修复（scripts 实现级·不抬 SKILL 主版本）**：`scripts/assign_kb_no.py` 补齐 `fcntl` `try/except ImportError` 守卫 + Windows `msvcrt` 回落锁 + `tempfile.gettempdir()` 临时路径，消除全平台包 `platform_compat.py` P1 红灯；同步投影至全平台包副本。
- 动因：蓝图卡任务卡 §十-6 挂账——46 母卡写 `trust:` 但引擎 `trust_of()` 只读 `verified:`，声明态≠运行态；皮叔 2026-10-28 授权按愿景自决。
- 新增 `scripts/bp_index_verify.py` v1.0：母卡 source_files 在位级机验（⛔引文级=过度工程）；夹具 5/5（正/负/空集判红/目录缺/类型不误检）；REG:skip 登记=任务卡§四十八+本条。
- 真跑读数：47 母卡｜过验 43 双写 `verified:[machine:bp_index_verify v1.0]`｜挂红 4（源文件声明 glob 花括号/迁移旧径不可机械回指=母卡真缺陷，转生成器修复需求，⛔升档）。
- A/B：精确集 14/21·NDCG 0.545 逐位零退化（备份 记忆琥珀/bpidx-verify-trust-bak-20261028/）；machine-extracted 7 张词表归一等生成器修复后并批。
- 同轮：脚本架构文末十节产卡 BC0396-0405 出厂（七闸全绿·因果新账 harm=0 gain=+2）。

### v4.19.1 — 2026-10-28 14:16（裁决轮：语义闸豁免位 + 卡对去重 + 显示切片修正）

- 动因：皮叔令「符合愿景最优解处理」——§四十六 闸报 10 对待清，本轮全处置并机制接管。
- `bp_semantic_dedup.py` v1.0.1→v1.0.2：新增 `adjudicated_pairs()`（抽检单第四节「非重复」判例=豁免唯一真源；文件丢失豁免清零 fail-closed；MERGE 对不豁免防隔离卡回库）；卡对按 (a,b) 去重报一次；显示切片 [5:-3]→[4:-3]。
- `test_bp_semantic_dedup.py` 新增 T7 三例（正例解析≥7/负例缺文件/变异缺节），全套 12/12 OK。
- 卡库：MERGE 3 对可逆隔离 `_trash-dedup-adjudged-20261028/`（manifest 在册）；BC0222「标准目录」断言并入 BC0014 v1.0.1（⛔内容丢失）；6 文件悬空引用改指；抽检单第四节 13 行判例落表。
- 回归：闸 4684 对·豁免 10·违规 0 rc=0；字段机检 371 零违规；bp_quote_verify 323/323；向量 4778 条；真尺两遍一致 14/21·0.545 逐位同基线。
### v4.19.0 — 2026-10-28 12:0x（蓝图卡语义去重闸上线 + B2 去重门凭证化）

- 动因：任务卡 §四十 根因（跳 B2 去重门致同判断双卡入库；机检层无语义闸，「以卡数替代检索增益」禁令无机制兜底）+ §四十三-1/2 待办。
- 新增 `scripts/bp_semantic_dedup.py`：新卡 vs 同文件既有卡 bge-large(int8) 余弦 ≥0.87 判红（§四十二标定·本窗重标定复核：干净 6598 对·中位 0.743·≥0.87 唯一 10 对含 §四十二 6 对）；打分尺=检索面 text（模板真源 search_kb L1159-1187·与 build_docs 326/326 字符串恒等实测）；md5 键向量缓存增量嵌；判红对覆盖式写抽检单第三节（判罪权在人工，⛔自动删卡）；--set/--to 变异自检、--threshold 须配 --reason。
- 新增 `scripts/test_bp_semantic_dedup.py` 夹具 9 例（正例琥珀对必红/负例抽检单内/凭证读写/缺失过期判红/变异重嵌/阈值 1.01 全绿），首轮抓到 build_docs 临时子库失明与抽检单解析器形制漂移两个真 bug。
- `dedup_recall.py`：blueprint-card 跑完自动写 B2 凭证 `.b2_dedup_evidence.json`（读书卡零扰动·--probe 模式不写防自检冒充证据）。
- `bp_factory.py`：--ship 增两闸——`step_b2_evidence`（无凭证/超 24h=判红，§四十三-2「不跑即出厂判红」落地）+ `step_semantic_dedup`（闸未跑成判红不降级）；去重门探针改 --probe。
- `references/flow-read.md` B2：从「应跑」改「强制门」措辞 + 凭证与产卡后闸步骤。
- 标定发现（入任务卡 §四十六）：上轮打分尺不可复现（脚本未留存），本窗锁定尺=检索面+现模型；同文件配对须按卡路径 set 去重（旧脚本自配对 bug 致 143 组 1.000 虚读数）。
- 回归：夹具 9/9 OK；test_sucair 14/14；字段机检零违规；bp_quote_verify 326/326。
### v4.18.0 — 2026-10-27 14:2x（蓝图卡生产线并入：sucair 开 blueprint-design 分支 + 卡面真值机检上线）

- 动因：《2026-10-27-蓝图卡重造-任务卡》——记忆蓝图 417 个有效设计文件覆盖率 9.9%，单目录压缩 56.9 倍，缺口 220~327 张；批次1 试点授权窗内落地生产线。
- 新增 `note_validator.py` 蓝图卡分支：`BLUEPRINT_CARD_FIELDS`（18 字段·B 族号段 `蓝图卡#BCnnnn`·⛔不设 retrieval_queries[T6 判负]）＋ `validate_blueprint_card`（frontmatter + 正文四段）＋ `build_blueprint_card_frontmatter`（builder 自检·不合格抛 ValueError）＋ `lint_path` 按 type 派发；`_SOURCE_TYPE_SET` 扩 `blueprint-design`。
- 新增 `dump_frontmatter` 长条目多行序列化：`source_files`/`core_principles` 条目含逗号或超长时转块状数组并逐项引号包裹（原行内形态遇条目内逗号必破坏 parse）；parse↔dump 往返恒等实测通过。
- 新增 `scripts/bp_quote_verify.py`（蓝图卡真值机检·v1.0.0）：引文逐条回源 + `source_files` 节锚逐条可达。**批次1 实测自证价值**：首跑 8 张判红 5 张，抓出「自造组合节名」与「概括词入引号冒充原文」两类真实缺陷；仪器自身经变异三例（改字/假锚/空集）检验，修掉两处自产假绿（空集判绿、单文件入参判通过）。
- `dedup_recall.py`：新增 `--type blueprint-card` 召回分支（domain 归一相等 + 关键词子串命中），蓝图卡自此过得了去重门（原 type==reading-card 硬筛会让近似卡门对蓝图卡静默失效）。
- `flow-read.md`：新增「蓝图卡分支」B1–B5（C1 判断穷举→去重门→生成→写入→机检复测），落点 `10-蓝图索引卡/`，⛔05-知识池；B5 硬闸=bp_quote_verify exit 0 方可升 `trust: machine-confirmed`。
- `config.yaml`：分档表增 `blueprint-design` 行 + paths 增蓝图卡落点行；表头注释版本归正（原滞留 v4.16.0）。
- `test_sucair.py`：T8 快照断言随 `_SOURCE_TYPE_SET` 扩集同步。
- 挤位分型根治（皮叔令「按愿景最优解根治」）：旧放行判据「老题名次不许退化」对新产物**单调判罪**（targets 定在蓝图卡体系之前，结构上不可能含新卡），实测 142 张时精确集 14/21→13/21、NDCG 0.501→0.471。曾拟建语义相似度分型（cosine 判重叠/抢位），**自标定即自否**：跨域对 0.753 > 同域对 0.662，母卡间文风同构使 sim 挤在 0.66~0.77 窄带无区分度 ⇒ 该判据作废，件已移出仓库（⛔留坏仪器供他窗误调）。改为双态判据：因果实验自动生成「蓝图卡挤位待勾队列.md」（题号+名次差+上位卡名+三选一裁决位，⛔分身代勾），真尺闸由二分改三态：✅ 通过 / ⚠️ 退化题已入待勾队列 ⇒ **阻塞批次交付、不阻塞生产线** / ⛔ 无待勾台账 ⇒ 判红且阻塞生产。两态表达式与真出厂接线均实测（队列在位 pend=True、移除=False；`--ship` rc=1 输出 ⚠️ 文案）。
- 新增 `scripts/bp_causal_ab.py`（真反事实实验件）：物理摘除→重建缓存→跑 33 题真值→还原+三重复验（文件数/读数回归/manifest 兜底 try-finally）。首轮结论（2026-10-27·42 件摘除）：真值题 target 命中 Top5 有卡=16/33、无卡=16/33，挤位 0、增益 0 ⇒ 本生产线当前对既有真值题**因果中性**，越位闸的同现层读数由此获得解释（未伤人），但也暴露正效果尚未出现——因那 12 道模糊题目标卡属数字分身域，本批卡属守卫/检索域（卡 §十五 已记）。
- 越位同现监控（bp_factory.step_intrusion）：只读 gate0 33 题真值集，计「target 未进 Top5 且 Top5 内有我方卡」的题数，与 `.intrusion_baseline.json` 自比——计数上升即闸红；首跑登记不拦；变异自证（基线置 0 → 本次判红）通过。定性=同现监控非因果结论（B-Q12 该题本就未命中）。设计动机=批次3 放量前需一道「别把新卡挤进他域题」的负向尺，替代不可用的「12 条验收集」（那批 target 全在数字分身域，不测本批）。信任加权接通：`search_kb.trust_of()` 读 `verified` 而非 `trust`，蓝图卡改为双写（`trust` 表语义档 + `verified: machine:<机检件>` 供引擎消费）——`trust` 单独在场时检索面按 unverified×1.0，属「字段在、没人消费」，本轮接通（依据=蓝图卡重造卡§七挂账·皮叔 2026-10-27 令「符合愿景推进」）。
- 新增 `scripts/bp_factory.py`：出厂一条命令（lint+真值机检+覆盖度台账+(--ship)向量增量/serve 重启/真尺 selfcheck+去重门+**越位同现监控**），`--reserve N` 申请连续 BC 号并写 `.bc_ledger.json` 防多窗口撞号；**覆盖度口径唯一声明处=本件**（记忆蓝图 388 个/7.26MB·排除备份目录与 CHANGELOG/INDEX/进度看板），任务卡原「417 个/8.90MB」经四种口径皆不可复算，已按可复算口径订正并注数据截止日。
- 新增 `scripts/bp_c1_scan.py`：C1 候选机械预筛（标题/加粗引导/判据词）+ 字节预算分片（实测守卫编写规范 714KB→15 片≤40KB）+ `--gap` 报「有候选无卡」的节；首跑即暴露自身缺陷（切断判据原用「候选间隔>25 行」→规范文档候选过密永不满足→整份合成一片等于整读），已改为按累计字节切。
- 回归：`unittest` 14/14；存量 05-知识池 2332 文件机检零违规；`10-蓝图索引卡` 56/56 严格解析合法（同轮根治他端生成器 `blueprint_index_generator.py` 裸插值写坏 YAML·3/57 命中）；真尺 14/21·NDCG@5 0.510 与改前逐位相同；延迟 p50=442ms/p95=520ms（基线 822/1268）。
- 信任加权消费面配套：`蓝图卡schema.md` 升 v1.0.1（`verified` 明列双形态并标注引擎只读该字段；机器侧 `BLUEPRINT_CARD_SCHEMA_VERSION` 同步跟主）。
- `bp_quote_verify.py` 增第三闸「关联可达」（批次2A 实证：卡内引用未产 BC 号=假指针，人读与前三闸皆不可见）；负例自测 rc=1 通过。
- 批次2·tranche A 产卡 16 张（BC0009-BC0024·守卫域·源守卫编写规范 L41-393=18.9% 覆盖）；批次2 B/C 片与批次3 未开工，整批判据「12 题进 Top5」待全量后测（⛔以段代批宣称达标）。
- 边界：发布包四副本与镜像版本号⛔不动（本卡只动本机生产线·任务卡§五·该条适用域已由皮叔 2026-10-27 澄清，本端曾误读为「Skill 自身禁升版」）。
- 回滚点：记忆琥珀/sucair-蓝图卡改造-bak-20261027/、blueprint-cards-bak-20261027-batch1/、母卡YAML修复-bak-20261027/。

### v4.17.0 — 2026-10-25 21:45（clock-loop Loop 修复批·轮1审查 P1×1+FAIL×2+P2×6 清偿）

- 动因：2026-10-25 Loop 评估（标准26项·基线刷新 4.10.3→4.16.4 你批准）轮1自查+独立审查。自查漏 P1=LESSON-007 同型，审查实测抓出。
- R2 依赖级联：dependencies shall-we-talk 1.7.6→1.7.7 对齐实盘（v4.18.7 级联律收口）。
- R3 author 三方统一：note_validator builder 默认 author "皮叔"→"用户"（v4.16.1-2 中立化批只改表述面未联检生产者码——LESSON-006 同型；存量 2199 卡按演化契约"存量旧笔记不动"不回填）。
- R4 G4 归一假验收更正：dedup-merge-gate ⓪验收用例"三写法必须同集"被实测证伪（"agent memory"≠"Agent记忆"·normalize 无中英映射）→改"同语言变体同集+跨语言 Known Limitation+EMPTY 中英双查"；test_sucair 新增 3 锚点用例（11→14 例），防口径与实盘再脱钩；别名表设计挂账。
- R5 tests 版本戳 4.14.2→4.17.0 跟主（v4.16.3 负例对账批漏抬戳·模式F）。
- R6 SKILL.md 定值式数字源口径统一（L120 与 L118 反向清偿：常量=机检真源·config=人读投影）。
- R7 body 完整性锁措辞诚实化：物理拒绝→frontmatter 机检/body 步序阻断两级（无机检载体不宣称物理级·挂账补强）。
- R8 杂项口径：flow-read 卡模板 version v1.0.1→v1.0.0 对齐 builder+实盘；validator 文档头 schema v1.3.1→v1.3.4；dedup L60 机检命令 python→python3+补路径参数；flow-read python→python3 ×2；flow_read_gate 自测文案"四锚"→"六锚"（v4.16.3 锚集补全后文案未跟）；SKILL.md 附件索引补 ocr_scan.py/ocr_vision.swift/ocr-corrections.json/test_sucair.py 四行。
- R9 config：转图格式行加"仅 A2 路"限定（A/B 路 PNG 合法——审查"三方矛盾"根因=config 限定缺失）；ocr_vision.py 幽灵引用→ocr_vision 二进制。
- R10 assign_kb_no 支持 OBSIDIAN_VAULT/SUCAIR_MAP_DIR env 覆盖（对齐 platform-paths 占位约定）；删重复 import sys；CHANGELOG 中部孤立 H1 清除。
- 同类扫描核销（纪律②）：全树 grep "皮叔" 非署名面残留=0；`python ` 旧命令形态=0；v1.0.1 残留=0；"四锚"=0；下游 grep `name: sucair` 依赖声明位=除本体外零命中（无级联义务）。
- 收口复审批（同轮清偿）：flow-read L264 完整性锁笼统句按两级口径改写（复审员抓出的同类扫描漏网·预存文案非新引入）；eval-set 历史链 G2 例数 11→14 刷拍；核销 grep 面补「两者任一缺失都触发」=0。
- 回滚点：记忆琥珀/技能升级备份/sucair_4.17.0_20261025_212x/（11 件全量 .bak）。

### v4.16.4 — 2026-10-25 00:22（用户面清理：作者侧 orchestration_check 移出附件索引）

- `scripts/orchestration_check.sh` 为作者侧施工质检入口，不随发布包；从 SKILL 附件索引表移除。
- 源侧脚本保留；判级 patch（文档层清理·功能零变更）。

### v4.16.3 — 2026-10-24（沙箱测试根治批：schema版本归一 P1 + 熔断器锚集补全/守卫副本同步/负例集对账母本 P2×3 + 六项 P3）

起因=2026-10-24 ZCode 端整套沙箱测试（8闸3守卫+2变异探针·记忆档 project-sucair-sandbox-test-20261024），皮叔令「彻底根治所有问题」。改动逐项：

1. **P1 schema 版本两本账归一**：池内实跑 927 张卡已盖 `读书卡片schema v1.3.4`（v1.3.0×1207/v1.3.1×65/v1.3.4×927/v1.3.3×0），v1.3.4 由 v4.16.0 批（git e879eb2d8）经 note_validator.CARD_SCHEMA_VERSION 有意引入，schema 文件台账漏记 → 变异探针实证"按权威现行版 v1.3.3 盖章的卡被自家机检拒收"。修法=**schema 侧补账**（读书卡片schema.md frontmatter v1.3.3→v1.3.4 + 台账补 v1.3.4 补账条目），SKILL.md schema 版本声明 v1.3.1→v1.3.4 三处归一；note_validator 零改动。
2. **P2① 熔断器锚集补全**：flow_read_gate.py MARKERS 增 `### Step 2`/`### Step 2.0`（生成知识包=本体最重段此前无结构锚，丢段后仍>8000B 放行）→ 六锚；__version__ v1.1，诚实边界措辞同步。
3. **P2② anchor_reach 副本同步母本 v1.1**：中文字符类（PATH/ANCHOR_PAT 补 `\u4e00-\u9fa5·`）+ --selftest 内嵌（正例+ASCII死锚/中文死锚/死路径三类负例）；diff 验证副本≡母本零差异。
4. **P2③ wrapper 负例集对账母本十连**：orchestration_check.sh --negative 六变异→十变异（补：重复节/正文引导词行号锚/正文文件指针行号锚/正文规范词行号锚·变异形态对照母本 v1.4 三个 RE 判据设计）。
5. **P3① 称谓中立补漏（.yaml + scripts 面）**：config.yaml L32「或你明示」→「或用户明示」、L83「停下报告你」→「停下报告用户」；note_validator.py 6 处「你」去主语化/改「用户」——背景：skill_neutrality_check v1.2（14:18 并行会话收编）扩扫描面至 scripts/*.py|.sh 后本件新落闸内判红。**builder 两处 author 默认值裁决记录：`"你"`→`"用户"`（本批）→`"皮叔"`（同日你二次裁决·author=维护者署名=皮叔，增量笔记/卡片 frontmatter 随之·存量卡不动）**。
6. **P3② frontmatter 补标准规范 §1 必填字段**：`emoji: 📖` + `trigger:`（触发词清单从 description 提取）。
7. **P3③ 内嵌历史批注清理**：SKILL.md 正文版本号/日期/批号批注 11 处删除（v4.7.0/v3.2.8/v3.3.1/v4.5.2/v3.2.9/v4.2.0/2026-08-17/Loop评估#2/#16/改造文件§十一死指针）；CHANGELOG 载荷先核对（v3.2.8/v3.3.1/v4.6.0=08-17 均在载）；合同值（模板 complies_with/version 示例值）与 CHANGELOG 一行指针（Alternatives→v4.1.0 条目）按规范保留。
8. **P3④ wrapper 头注释陈旧自引用刷新**：「通用件 v1.0·§13.3」「§1.5」→ 通用件 v1.4·pages/09·pages/05 现行坐标。
9. **P3⑥（判定不修·挂账守卫族）**：anchor_reach advisory 双计（已验证 path#§ 锚重复落 advisory 名单）——判据真源在通用件母本，副本单独改=制造第四形态分叉，挂账母本下轮演进批。

遗留声明：skill_neutrality_check.py 扫描面不含 .yaml（本批以人工补齐 sucair 侧；守卫族扫描面扩展影响全库 yaml，须按 D9 正例对照流程单独批）。

10. **skill_eval honest_flags 清零（ dependencies 版本漂移归一）**：frontmatter 依赖声明 shall-we-talk 1.6.2→1.7.6、daily-buddy 3.52.5→3.54.0（对齐两 Skill 实盘 frontmatter·skill_eval raw_pass=true 但 honest_flags 拉passed=false 暴露的存量漂移）。

### v4.16.2 — 2026-10-24（references 用户称谓中立化：执行细则人名统一为「用户」·语义零变更）

### v4.16.1 — 2026-10-24（用户称谓中立化：执行文本人名统一为「用户」·语义零变更）

### v4.16.0 — 2026-10-23（架构革命·双刀下沉：四区骨架 + 容量治理一次走完·712→342 行）

起因=皮叔 2026-10-23 令「以发布安装包里面10个Skill为标准……优先度怎么排？」「不要再像我们刚才一样浪费那么多时间了」——sucair 712 行居 D5 危险区，为包内最厚件。范式全复制 system-logger 当日已验证链（四区骨架+容量治理），⛔未新造。

本批改动（minor·结构迁移，行为零变更）：
1. **刀一（位置）**：新增 `## 🧭 指路牌`（17 节全覆盖·节名锚·禁行号）；T5 十一条（43 行）逐字迁入既有 `references/t5-defense-assessment.md`，主件留 3 行指针+效力声明；对话面呈现模板（5分钟精华 / Step 4 确认）迁 `## 📦 蒸馏输出模板` 终位（L2 在场律·模板@85%）。
2. **刀二（容量）**：执行本体（Step1-4 + 自检清单 + 文件产物模板）逐字沉 `references/flow-read.md`（380 行），主件留「执行流程」熔断器+步骤路由。**712→342 行（-370·-52%）**，D5 由危险区入安全区（≤400）。
3. **熔断器先行**：新增 `scripts/flow_read_gate.py`（自测 P1/N1缺件/N2空壳/N3半覆盖/N4截断残件/MUT-a长度/MUT-b锚集全过；真实 check rc=0 才拆主件）；新增 `scripts/orchestration_check.sh`（母本=脚本中心/守卫/orchestration_gate.py·`--negative` 缺节/幽灵节/模板前移/行号锚/分区词/超行六连全红）+ `scripts/anchor_reach_check.py`（通用件副本）。
4. **判耦同步**：`dedup-merge-gate.md`×3、`config.yaml`×2、`note-template.md`×3 的旧锚（SKILL.md Step/§）改指 flow-read.md；`references/` 索引增 flow-read.md + 三脚本行。⛔知识池落盘格式/摘要命名/引擎逻辑零触碰。
5. **守恒**：执行本体 370 行逐字在场 + 2 处自引用刷新（模板位置/reading_status 表位）如实登记；K1/K2 模板字节一致（K1 1 行自引用刷新）；T5 11 条逐条在场。附件全检 16 件（references 9 + scripts 7）逐件三值判定落任务卡。
6. **自引用刷新（复审补）**：`config.yaml` 头标 v4.10.3→v4.16.0；`t5-defense-assessment.md`「本体位置」→「迁移来源」（迁入后本体在此，旧措辞会误导回主件找）；`eval-set.md` 头标补 v4.16.0 迁移注（用例编号/行为口径不变）。

判级：minor（结构迁移非功能新增）。回滚点：SKILL.md / references/flow-read.md（删）/ references/t5-defense-assessment.md（删 §T5 声明段）/ references/dedup-merge-gate.md / config.yaml / note-template.md / scripts/{flow_read_gate.py,orchestration_check.sh,anchor_reach_check.py}（删）。

### v4.15.5 — 2026-10-23（daily-buddy 依赖声明跟至 3.52.5·升版级联收口）

上游 daily-buddy 3.51.12→3.52.5（编排律迁移+P4 四修+骨架 --out 落盘），本 Skill `dependencies` 的 daily-buddy 声明位同批跟至 3.52.5（clock-loop v4.18.7 铁律口径：升版不追下游=给明天的 Loop 造新脱节）。功能零变更，判级 patch 4.15.4→4.15.5。

### v4.15.4 — 2026-10-21（书精华摘要文件名补书名前缀·对齐自身教义）

config.yaml/SKILL.md 保存路径分流：书精华 `{书名}/精华摘要.md` → `{书名}/{书名}-精华摘要.md`，与卡片 `{书名}-卡片N`、题库 `{书名}-题库.md`、文章精华 `{源标题}-精华.md` 同规（v3.3.1 定"文件名保留书名前缀=自包含标识·跨语境无歧义"——此前书精华是三件套里唯一漏前缀者，68 本同名"精华摘要.md"致 Obsidian 定位/wiki链/复习流歧义）。索引模板行同步。根因=命名唯一性/可定位（非语义检索召回——实测精华摘要本不是 topic 检索单元、召回亦不挤占分卡位）。存量 68 文件已另窗改名并验召回，本条管未来产出。功能级 patch 4.15.3→4.15.4。

### v4.15.3 — 2026-10-20（依赖声明跟随 daily-buddy 3.51.9）

daily-buddy 同日版本对账批抬版 3.51.8→…→3.51.10（3.51.9=概念卡二类署名批·3.51.10=本对账补件·version_truth 门禁随抬），下游声明位回扫跟至 3.51.10（升版级联收口·clock-loop v4.18.7 铁律口径，本次属 3.51.9 抬版同批未扫的补件）；功能零变更。判级 patch 4.15.2→4.15.3。

### v4.15.2 — 2026-10-20（依赖声明跟随 daily-buddy 3.51.8）

下游声明位随 daily-buddy 3.51.8 对齐；功能零变更。

### v4.15.1 — 2026-10-20（依赖声明级联：daily-buddy 3.51.7）

daily-buddy 升 3.51.7（日记根占位符化）后，本件 dependencies 声明位跟随；功能零变更。教训沿用 v4.14.2：升版轮尾必须全树 grep 下游声明位回扫。

### v4.15.0 — 2026-10-20 06:46（扫描件分支新增 A2 路：macOS 原生 Vision OCR）

起因=《毛泽东文集》第八卷蒸馏实测：本机无 RapidOCR（`--probe` 返回 `OCR_ENGINE=none`），按 v4.14.x 口径只剩 B 路人工视觉转写 461 页——不可行。改用 macOS 自带 Vision 框架（Swift `VNRecognizeTextRequest` accurate + zh-Hans + 300dpi + 4 路并行），461 页 63 分钟跑完，产出 263,052 字，引文 100% 可回查。

本批改动（minor·新增可选路径，零功能破坏）：
1. **0.1.0 能力探测二态→三态**：`rapidocr` → A 路；`none` 且 `command -v swiftc` 命中 → A2 路；都不满足 → B 路。判据是实探不是猜，⛔不把 A2 写成硬前置（`swiftc` 仅 macOS 存在，同"硬依赖让别人机器瘫"老病）。
2. **新增 A2 路段（A2.1-A2.6）**：编译/分块渲染/并发取 4 的实测依据/行序还原（Vision observation 顺序乱，须按 boundingBox 中线聚行）/结构闸复用 A 路口径 + 空页自查/已知缺陷声明。
3. **工具自包含入 Skill**：新增 `scripts/ocr_vision.swift`（2.3 KB·零第三方依赖·随包分发）。依据=Skill架构规范 §11.2 开放引用 + §11.6 自包含 litmus——若只写"用 Vision"而把工具留在工作区临时目录，换机即断链、别人跑不了。
4. **源读取方式四选一→五选一**：加 `macOS Vision OCR（Swift VNRecognizeTextRequest accurate·zh-Hans·300dpi·抽检须含正文页与注释页各一）`。
5. **如实登记 A2 短板**：注释页/小字号页单字错读率明显高于正文页（实测三例 + 一处漏字），年份数字类硬项可靠；处置边界=卡片引文只取正文页、注释类事实归碎片不产卡。
6. **修首轮引入的声明漂移**：选路说明"为什么分两条路"→"三条路"（枚举改了口径而说明未跟=文本与实盘不符）；A 路依赖声明"不装则自动走 B 路"→"退 A2 或 B 路"；A2 步骤号 `a2-1..` → `A2.1..`（与 A 路 `a2.` 撞形）。
7. 排序判据校正（自纠）：初稿写"A2 快于 A 路"，与实测相反（A2≈9 秒/页 vs RapidOCR≈8 秒/页）。改为 A 居首位是因带双跑结构闸与专名纠错表两项复利，A2 的价值在零依赖而非更快。

未做（划界）：⛔未把 Windows `Windows.Media.Ocr` / Linux 方案写进口径——无实测数据，写了就是编。待有真机数据再补。
回滚点：`SKILL.md`（0.1.0 探测块 + A2 路段 + 0.1.9/0.2 措辞 + 源读取方式 + version）/ `references/config.yaml`（依赖表 + 参数表两行）/ 删 `scripts/ocr_vision.swift`。

### v4.14.2 — 2026-10-18 11:47（下游级联随 daily-buddy 3.51.6·顺位5轮 N2 销账）

daily-buddy B-5 轮升 3.51.6 触发本件依赖声明位重新过期（Agent B N2 级联检测坐实·sucair 复评 honest_flags=依赖声明漂移）。本批跟随：deps daily-buddy 3.51.5→3.51.6。判级 patch·功能零变更。教训入队列规程：升版轮尾步必须全树 grep 下游声明位回扫（P5 提案入任务卡）。回滚点=sucair__*_preLoopDB5cascade 两件。

### v4.14.1 — 2026-10-18 11:06（署名Skill Loop顺位3·账红清零批：依赖对齐+CHANGELOG归一+卫生）

clock-loop 完整Loop（串行队列 B-3·脱节跨度最大项 4.10.3→4.14.0）逮出账红三项：①dependencies daily-buddy 声明 3.50.0 ≠ 源 3.51.5（10-13 你批 3.51.5 升版时本下游声明位漏跟·同病 L3沉淀模式1）②CHANGELOG 六条 WB/Zwork/None 端日期抬头式条目（`## 2026-10-17 · WorkBuddy：…`）对 clock-loop 机检 `### vX.Y.Z` 解析形态不可见→"语义最大版本"误读为 v4.11.0，版本史自 4.12 起机械盲区——归一×5（4.12.0/4.12.1/4.12.2/4.13.0/4.14.0·正文原文零改动·L36 v4.10.2 重复记录不归一属历史既有双记不影响语义最大判定）③scripts/__pycache__ 候选清剿（移 /tmp/trash-cleanup-20261018）。判级 4.14.0→4.14.1（patch·账面归零批·功能零变更）。回滚点=记忆琥珀/技能升级备份/sucair__*_preLoopSC3_261018_1105.bak ×4（SKILL/CHANGELOG/trigger×2·后两件系 tests 戳修前经 git HEAD 补录·Agent B N1 点名"×2 低估自身回滚资产"账面小失真当场订正；前缀命名·N6 教训操作级自适用）。

### v4.14.0 — 2026-10-17（WorkBuddy端·v4.13.0→v4.14.0 扫描件分支重构·Y级·2026-10-18 clock-loop 顺位3轮归一标题形态）
> **变更**：扫描件分支重构为「双路 + 结构闸」（皮叔令「可以改，改完用新工具测试」·L2 裁决 FU-196·seal 585614d5acecff08）。
> **⚠️ 归因纠错（本条目初稿写错，此处为更正后版本，保留过程以便复查）**：初稿断言"200dpi 会静默漏整行，必须 300dpi"。**该结论错误**——测试脚本时发现同一张 200dpi 图在 `use_cls=False` 下就能读到那一行（27 框 vs 26 框）。真凶是**方向分类器 `use_cls=True`**，不是 DPI。7 页 CER 复测：200dpi 1.45% / 300dpi 1.51%，两档相当。错因：最初四组参数对照只调了检测侧（`det_limit_side_len`），没动 `use_cls`，把 cls 阶段的干扰算到了 DPI 头上。
> **修正后的实测结论**：①`use_cls=False` 是硬参数（脚本已写死）；②DPI 300 与 200 效果相当，300 仅作余量，`--dpi 200` 可省约 30% 磁盘；③**视觉转写与机器 OCR 准确率打平**——三处争议字回原图裁决：酉皓（OCR 对／视觉错）、陈赓（OCR 错「赛/费」／视觉对）、长期合作（OCR 错「台作」／视觉对），故"换更准的工具"不成立，真正理由是**可复现 + 可重跑 + 错字可沉淀进纠错表**。
> **六处落地**：①`0.1` 重构为「先探测再选路」——新增 `0.1.0 能力探测`（`scripts/ocr_scan.py --probe`，输出 `OCR_ENGINE=rapidocr|none`），装了就 A 路、没装自动 B 路，**素裁本体保持零硬依赖**（分享给他人不装也能跑，只是慢）；②新增 `A 路`（快路）：`ocr_scan.py --pdf` 一条命令跑完转图→OCR→行序还原→归一→纠错→写 `[页 N]`→出闸表；③新增 `a4 结构闸`：**阻断项只留硬信号**（空页 / 双跑差异），缺页码·缺页眉·几何少行降为 △ 提示——因为本书半页（章节尾）天然缺页码，当阻断项会把正常页判死；④`B 路` DPI 从 200 改 300 并**写明"200 实测相当"**，不再是硬禁令；⑤`0.2 降级路径` 收紧为「A/B 两路都不可用时才启用」，并**如实标注 tesseract 在 WorkBuddy 沙箱读不了图**（PNG/JPEG 均报 `cannot be read`）；⑥熔断器成功条件与降级方案同步。
> **三次试错全部记录（v1.0.0 判据被实测否掉，不可复用）**：①「行数偏离中位数 30%」→ 7 页误报 6 页，且单行漏检仅 4.5% 偏离根本抓不到；②「双跑 300 vs 200 比差异」→ `use_cls=False` 下两档读法几乎一致，7 页零差异，抓不到单字识别错误（同一模型两次都错一样）；③「页码只认独占一行的纯数字」→ 本书偶数页页码在行首（「8毛泽东文集第六卷」）、奇数页在行尾（「…作战方针7」），误判 6/7 页缺页码。三条均已改。
> **新增件**：`scripts/ocr_scan.py` v1.1.0（引擎探测/解释器自动切换/行序还原/括号·破折号·圈码归一/专名纠错/结构闸出表）、`references/ocr-corrections.json` v1.0.0（纠错表 + `proper_nouns_watch` 抽检清单）、`config.yaml` 新增 `## dependencies` 段（含扫描件参数表，同时补上 SKILL.md 早已引用但实际不存在的 `python_dependencies` 声明位）。
> **明确不做**：不改 note_validator、不动卡片 schema、不加卡片数字上限、不把 RapidOCR 写成硬前置、纠错表只收已回原图确认的条目（凭猜测加一条=多一个错误源）。
> **两处弱点如实标注**：①结构闸只校准过 11 页（11/529=2%），阈值可能需全量跑完后回调；②纠错表目前仅 3 条，覆盖度低，靠抽检闸的 `proper_nouns_watch` 兜；③**闸表抓不到单字识别错误**——这是设计边界，不是 bug，必须靠纠错表 + 抽检硬项补。
> **版本判定**：4.13.0→**4.14.0**（Y 级·新增脚本 + 流程分支重构，行为变更非纯文本口径）。

### v4.13.0 — 2026-10-17（WorkBuddy端·v4.12.2→v4.13.0·顺位3轮归一）
> **变更**：Step 1 补「读源」定义（皮叔令「按三明治建议推进」·L2 裁决 FU-195）——真空根因：Step 1「书按原格式读」对 PDF 是无定义动词，扫描件在 Skill 里零分支，严格按 Skill 执行会在熔断器判「源不可用」直接中止（2026-10-17 毛文第六卷 529 页 FreePic2Pdf 扫描件实测：pdftotext 抽 3 字节）。**五处落地**：①新增 `0. 源可读性探测`（pdftotext 抽前 5 页字节数，≥500 直读 / ≈0 判扫描件——取 5 页因封面图版页会误判）；②新增 `0.1 扫描件分支`（pdftoppm 转图 → 分批视觉转写 → 落 `{书名}-OCR全文.txt` 保留 `[页 N]` 标记 → 抽检闸：随机 3 页对照原图，硬项=人名/地名/数字/年份，连续 2 批不过则停下报告）；③新增 `0.2 降级路径`（仅你显式要求时用 tesseract，**必须留痕** `ocr_quality: degraded` + 精华顶部声明）；④**熔断器成功条件**改为「内容长度>0 **或** 扫描件分支转写完成」——不改这条则前三条补了照样熔断；⑤C1 清单强制声明「源读取方式」（pdftotext 直读 / 视觉转写 / tesseract 降级；第四卷已有实践，升为强制项）。
> **明确不做**：不加脚本、不改 note_validator、不动 category+tags 校验、不写死抽检数字（529 页视觉转写的分批粒度未实测，写死=拍脑袋）。
> **两处弱点如实标注**：①抽检是 AI 自检自己转写的文本=自证盲区，缓解仅靠"对照原图"而非读文本自查，首批建议你亲抽 1 张；②扫描质量差异大（清晰度/竖排/表格），固定抽 3 页在异类源上可能不够。
> **版本判定**：4.12.2→**4.13.0**（Y 级·新增流程分支，行为变更非纯文本口径）。

### v4.12.2 — 2026-10-17（WorkBuddy端·v4.12.1→v4.12.2·顺位3轮归一）
> **变更**：description 触发面加固（皮叔令「符合愿景的去做处理」）——①**高频触发词前置**：平台注入侧对 description 的可见截断点约在首 30 字符，原首段为定位语「读书助手——AI替你读，系统逼你学。当用户说"读这本书/帮…」，「蒸馏」落在截断点之后=路由信号丢失；现改为「读书助手——蒸馏/读这本书/做笔记/提炼/拆解/精华/知识包。」，核心触发词全部落入首 30 字符内（定位语保留于同句尾）。②**补漏「蒸馏这本书」**：原 description 仅有"蒸馏这篇文章/蒸馏这个"，而实际高频表述「蒸馏这本书」无对应变体（铁律-017「触发词匹配失败→检查 description 是否包含该表述变体」直指此坑）→ 新增该变体，并同步正文触发表（§应该触发·书类行）+ `tests/trigger-positive.md` 用例#16。③完整触发词列表独立成行（新增「触发词：」行），信息量不减、仅重排。
> **版本判定**：4.12.1→**4.12.2**（Z 级·文本口径调整·触发面重排+变体补齐，无新增检查项/无新协议条文；判定口径同 v4.10.3）。
> **实证**：2026-10-17 你下发「蒸馏《毛泽东文集》第六卷」→ 本 Skill 未触发（AI 绕过 Skill 自行搭流程）。归因取证：`readlink ~/.workbuddy-ai/skills/sucair` 正常、Skill 在可用列表内、SKILL.md 完整 ⇒ 真因=description 截断致「蒸馏」不可见 + 「蒸馏这本书」变体缺失（两项叠加）。备份：`记忆琥珀/技能升级备份/sucair_desc前缀_261017_0924/`。

### v4.12.1 — 2026-10-15（Zwork端·v4.12.0→v4.12.1·顺位3轮归一）
> **变更**：card_id 值禁一切空白立法（皮叔令「必须规范化，且以后不能再有这个问题」）——读书卡片schema v1.3.2→v1.3.3（card_id=`{source_title 去空白}-卡片N`）；note_validator card_id 机检升 `\S+-卡片\d+` + build_card_frontmatter 源头去空白（_bn）；SKILL 模板行同步。数据面：文章卡片 12 张 card_id 去空白规范化（kb_no 不变·文件名/显示面不动·改前 tar 备份），台账重刷后 map↔卡 1272 双向零差异。背景：12 张含空格 card_id 曾致 kb_no_map 键截断互覆（9 漏配对+3 藏短键）。

### v4.12.0 — 2026-10-15（Zwork端·v4.11.0→v4.12.0·顺位3轮归一）
> **变更**：10-13 立法轮任务卡遗留②③落地——①`kb_no` 升必填（#Z四位·Z族·与 card_id 双字段制·显示面零改动）；②`build_card_frontmatter` 增 kb_no 透传；③新增 `scripts/assign_kb_no.py`（--allocate 领号 / --sync 补漏+刷台账+双向对账）；④SKILL 模板/Step2.2/Step3/自检清单/脚本索引同步。配套：读书卡片schema v1.3.1→v1.3.2、CARD_SCHEMA_VERSION 同步、test_sucair 夹具补 kb_no。⚠️ 行锚偏移：本轮模板插 1 行+§2.2 插 2 行+Step3 插 1 行，上游引用的 sucair L339/L364 锚 +1~+3（L364 card_id 行现为 L367）。来源：皮叔令「查看Skill规范和指令规范，修改Skill，之后更新新卡号码」（2026-10-15 Zwork 端·皮叔批准工作计划）。

## 2026-10-03 · None：SKILL.md v4.10.1→v4.10.2
> **变更**：commit `946c705c`「hermes: 修正两处账实脱节·awaken 8.3.0→8.3.1 + sucair 依赖声明对齐」——依赖声明账实对齐。
> ⚠️ **守卫口径校准留痕**：本轮销账时我一度用「frontmatter 首个 version 行」解析得 `1.6.2` 并判「守卫解析错」——**是我错**。该文件 frontmatter 含**多段**（`---` 出现在 0/33/42 行·0-based 计数·1-based 为 1/34/43 行）·`1.6.2` 是 `dependencies` 内的依赖版本·真版本是 line29（0-based·1-based=line30）的 `4.10.2`。**判据沉淀：解析 frontmatter 版本⛔ 不得假设 `---` 只包裹一段**。

### v4.11.0 — 2026-10-03（G2自动回归载体落地·Y级·F13销账·皮叔令「按符合愿景的最优解处理」）

> **驱动**：v4.10.3 Loop R1 finding F13——SKILL.md:219 G2条款要求"eval-set 全量回归通过"但树内无任何可执行测试文件（CHANGELOG 旧称"机检 43 tests"无实物=历史E5断链），回归依赖人工核=断链风险留原位。皮叔 2026-10-03 令按愿景最优解裁决（形态选择不再上抛）：可一键跑+改一行即复验=全自动化+越用越好解，人工核=弃。
- **落地**：新建 `scripts/test_sucair.py`——unittest 11 例（正文600定值双边界+标签保守口径坐实/题库计数不符+fail-closed/_yaml_hardcheck 裸vs引号/parse→dump→parse 往返/dedup 无第二解析器/CARD_BODY_MAX↔config 双源同数/_SOURCE_TYPE_SET 五类定值/CARD_SCHEMA_VERSION 收口锚/category/tags 必填入表）。断言全绑 note_validator 实物 API（首版两条凭形状猜的断言被实物打回后修正=写测试自身也走"断言绑实物"纪律）。
- **G2条款挂载体**：SKILL.md 完整性锁 G2 行改为绑定 `python3 -m unittest test_sucair` exit 0，人工核不再是达标形态。
- **版本判定**：4.10.3→**4.11.0**（Y级·新增自动化机制文件+条款载体化）。
- **待办销账**：交接待办文件第1条标✅已兑现（第2/3条保留原状态）。

### v4.10.3 — 2026-10-03（clock-loop E路径Loop修复批·R1独立审查14候选收口12项·Z 级）

> **驱动**：完整Loop（20项沿用+v4.10.2声明对账专项）R1独立审查判"不通过(轻微)"——20/21通过，触发词双向缺口+12处口径漂移类（E5/E6家族文本收口，无行为缺陷）。备份=记忆琥珀/技能升级备份/sucair_R2收口_261003_1424/。
- **收口12项**：F2/F7 真源反转口径全覆盖（SKILL:425+NV:8/71旧「数字源=config」改「机检真源=常量·config=投影」+_yaml_hardcheck 点名）；F3 schema v1.3.0→v1.3.1 两处；F4 complies_with 三处去版本锚（#142化）；F5 触发词双向补齐（description+5分钟精华/帮我做笔记·触发表+帮我做笔记/直呼名·tests头标×2）；F6 eval-set 19→20条；F8 R13 计数口径注（标签≈9字保守向）；F9 config 驱动口径注一行；F10 改造文件B1"去前缀"废弃留痕×1(实盘grep计数=1·审查员报的:219系转述变体)+SKILL引用注；F11 ggs 边界去版本锚+悬空归属软化为"以ggs侧声明为权威"；F12 CHANGELOG 0-based 计数标注；F14 dedup"四决策"统一为"三决策+CONFLICT共址"。
- **未收口如实登记**：F1（题库 v4.7.0 立法后实盘0产物=消费边未验证·挂起🟢待真实读书任务产生）；F13（G2 全量回归无自动化载体·路由交接待办）；F12结构子项（留痕块位于H1前=留痕数据非版本条目·降级不改版式）。
- **R3 复审通过 + 整改批（6项·并入同版本）**：R3 独立复审判"通过"（12/12收口实物验证+三链diff零漂移），附6条轻微整改：N2 config头标同步4.10.3、N3 表题权威括注（与:38驱动口径并读）、N4 description冗余"帮我做笔记"去重+tests补例2行（#14/#15）、N5 tests补元话语负例#6（直呼名≠委派）、N6 CHANGELOG留痕行加0-based/1-based基准注、N7 F13 待办落实物载体（见 待完成工作/sucair_G2自动化回归与schema锚点_待办_2026-10-03.md）。R3 复审员 py_compile 造成的 scripts/__pycache__ 3件已 trash（~/.Trash/sucair_pycache_r3_261003·非修复批产物·R3如实自报）。跨层残留（读书卡片schema.md:92 v1.3.0 自叉 + 三 schema 锚 文件格式规范v2.0.0 vs 实盘v2.6.0）登记待办交记忆蓝图侧，⛔本轮不越层改权威件。
- **版本判定**：4.10.2→**4.10.3**（Z 级·文本口径收口，判定行为/机制零变更；⛔不升Y——无新检查项无新协议条文）。

### v4.10.2 — 2026-10-03（声明-实盘对齐·依赖版本漂移修正·Z 级）

> **驱动**：布洛陀安装包 10 Skill「Loop 覆盖缺口」盘点时，跨 Skill 依赖声明扫描逮到本 Skill 声明滞后。
- **修正**：`dependencies` 中 daily-buddy 声明 `3.45.0` → **`3.50.0`**（实盘 `技能配置/daily-buddy/SKILL.md:14` frontmatter 为 3.50.0，滞后 5 个版本）。
- **为什么改声明不改源**：依 Skill架构规范 §1.1「接触法扩展·外部同步主源」——外部同步升源后声明常滞后，须先查声明 vs 源文件实际版本，⛔DO NOT 直接改源文件。本 Skill 是消费方、daily-buddy 是被消费方且已独立演进（3.46~3.50 新增月报终检脚本化/签名规范/概念卡预筛焊闸），回退 daily-buddy 属倒流。
- **消费面复核**：daily-buddy 3.45→3.50 变更集经 CHANGELOG 逐条核对，⛔未触及本 Skill 的消费边（读书笔记写入 Obsidian 知识池 → 日记/月报触发复习），故纯声明同步、无需适配代码。
- **判级**：文件同步 + 声明修正 = Z 级（版本命名规范 §2.3「文件同步」「配置调整」）。无新功能/新机制 ⛔不升 Y。
- **备份**：`记忆琥珀/技能升级备份/账实脱节修正_261003_0753/sucair_*.bak`

### v4.10.1 — 2026-09-21

> **文档侧收口（时钟Loop三连快批#3·你"继续"令）**：①references索引段8条目反引号token化+eval-set用例数声明（**36条**=T1-T11/N1-N5/R1-R20——首写35系漏数R20，机检当场纠正）②卫生：.DS_Store清除。纯修文（Z级）。机检97→**100/100**。

### v4.10.0 — 2026-09-02

> **清零批（你定调"对外发布·Loop必须彻底解决所有问题"·广授权执行·评估知识库三连评估遗留项全部清零）**。新功能（builder×2）升Y。

- **#3 题库schema权威源落地**：新建 `记忆蓝图/03_开发规范/schemas/题库schema.md` v1.0.0（frontmatter 7必填=QUIZ_FIELDS 镜像 + 每题段结构 + SM-2-lite 初值/回写权归属）——此前四处 complies_with 引用悬空（跨Skill消费契约锚点悬空·你待决项授权后落地）。
- **#10 builder 全覆盖**：`build_quizbank_frontmatter`（新增·QUIZ_FIELDS 同源自校验）+ `build_note_frontmatter` 现代化（增 title/source 参数支持精华摘要用法·向后兼容）——"⛔手写 frontmatter"禁令从 reading-card 扩展至 精华/题库 全产出物。实测：两 builder 产出过自身 validate + dump→parse 往返恒等。
- **#11 verified 字段载体**：读书卡片schema v1.3.0→**v1.3.1**（新增选填 verified·值域 unverified/verified=CONFLICT 人工复核载体）+ CARD_FIELDS 同步入机检 + CARD_SCHEMA_ACCEPTED 表保留 v1.3.0（存量卡合法·实测零违规）。schema 文件/校验器/SKILL.md 引用三处同步。
- **#8 数字真源反转**："600字·数字源=config.yaml"（名义单源·config为markdown不可机读）→ **机检真源=note_validator.CARD_BODY_MAX 常量，config.yaml 为人类可读投影（改数两处同步）**——三处 SKILL.md 措辞对齐。
- **#14 verify_index 泛化**：master 行 source_type 列不再硬编码 `book`——所有行新增"精华链接目标存在性"校验；书行继续目录卡片数双重核对（非书行⛔不套书行计数——多文共居一夹会假阳性）。**落地即抓出 15 条存量失效链接**（毛选系列 13+2 条 INDEX 错链指向 文章卡片/，实际文件在 毛选/）——全部修复，`--index-check` 60本书 exit 0。
- **#16 T5 重评**：t5-defense-assessment 停 v3.2.3 → v4.10.0 重评段（D4 外部内容攻击面因 URL 抓取升格确认=高·防线覆盖核查·综合维持高·无新增缺口）。
- **#15 fetch_source 降级②**：依赖已装但转换失败（损坏PDF/异常编码）→ .md/.txt 直读容错兜底（errors=replace·不裸 Traceback），其余格式带原因报错——补齐 v4.5.1"不裸 Traceback"意图的转换失败态。
- **验证**：skill_eval 复跑、全池 lint 1326 文件零违规、--index-check exit 0、builder 往返/负例实测全过。

> 当前版本变更记录见 SKILL.md 头部。升版本时把旧版本行移入此文件。

### v4.9.1 — 2026-09-01

> Loop评估修复批（clock-loop v3.38.x 三连评估第1棒·独立审查16候选·lead裁决采纳11/挂起5）。纯修复升Z。

- **P1·dump_frontmatter 幂等加固（note_validator.py）**：related 字符串值含 `[[ ]]`（parse 回读形态）现同样加引号输出——修前 MERGE 回写（parse→改→dump）会把合法 `related: "[[A]] [[B]]"` 裸化成非法双链（326 事故同款根因格式复现路径=官方 MERGE 流程）；同步 build_card_frontmatter 将 related 定形为规范字符串，build→dump→parse 往返 fm==fm2 恢复恒等（v4.2.0 声明因 v4.6.1 related 特判过期，本轮恢复）；复核N2追加：值内引号转义（dump 转义 `\"` + parse 对称反解），引号卡名不再产出非法 YAML。实测：回写幂等✅、往返一致✅、含引号负例合法✅、_yaml_hardcheck 放行✅。
- **P2·SKILL.md L427 序列化描述纠正**：原"builder 的 list 路径会把 related 序列化为 `related: [[A], [B]]`"与实现相反（实际=引号字符串，且 `[[A], [B]]` 恰是代码注释明令禁止形态）——防326立法段内文档漂移，未来维护者按旧文"修回"即重开事故门。
- **P2·CONFLICT 计数与措辞对齐**：Step4 确认模板补 `+ CONFLICT c` 计数位（原仅 ADD/MERGE/SKIP，与"CONFLICT 须计入完成确认"直接矛盾）；禁止行为"三选一/三种决策"措辞对齐 dedup-merge-gate ⑥ 立法本意——CONFLICT=独立立场一致性决策·非去重第4态（⛔不引入"四选一"新矛盾）。
- **P2·Step3 INDEX 模板对齐机检**：精华列 "✅" → markdown 链接（`[精华摘要]({书名}/精华摘要.md)`）——verify_index 正则以链接列提取目录名，按旧模板写 INDEX 会使 --index-check 空转通过（0 本书假阴性）。
- **P2·note-template.md 废弃标示落地**：status active→deprecated + 头部⛔不得用于生成（v4.5.1 H3 声称已修但只改了 SKILL.md 索引侧，文件自身未标——两份权威指向相反=活陷阱，本轮对齐）。
- **P2·eval-set/tests 刷新（v4.5.1/v4.2.0 → v4.9.0）**：T10/T11"把这段归档/归档到知识库"变体入集；R7 对齐三选一+CONFLICT 独立计数；新增 R12-R19 覆盖 v4.6-v4.9 六批新机制（C1清单落盘熔断/600字定值拦截/builder序列化+硬YAML闸+幂等/题库落盘 quizbank 校验/Step4 计数/R1三分法/R2费曼/R3信号门控）——修前 G2"全量回归"回归的是不含近四个版本机制的旧题。
- **P3 批**：C1 清单落盘路径补文章流口径（`文章卡片/{源标题}-C1穷举清单.md`，复核N1追加：Step2.0 熔断 Read 语句同步双口径）；Step4 出题档格式补"不出题（信息密度不足）"；config.yaml 头标 v4.7.0→v4.9.0；note_validator.py docstring 错别字"兑底"→"兜底"；YAML dependencies 同步（shall-we-talk 1.6.0→1.6.2 / daily-buddy 3.40.5→3.45.0，诚实章固化引用漂移×2 消除）。
- **挂起项（显式留账·本轮不处置）**：①题库schema v1.0.0 文档不存在（四处 complies_with 权威源悬空——新建属记忆蓝图层3域，交你裁决）②"数字源=config.yaml"名义单源（config 为 markdown 不可机读，600 实际常量在 note_validator CARD_BODY_MAX）③note/quiz-bank 无 builder（"⛔手写"禁令仅覆盖 reading-card）④verified 字段三处提及无 schema/机检载体 ⑤t5-defense-assessment 停 v3.2.3、verify_index 仅核对 book 行、fetch_source 降级仅覆盖 ImportError 态——路由评估知识库待办。

### v4.9.0 — 2026-09-01

> 读书沉淀吸收（外部矩阵 v6 单列项 R3 · 信号触发式改造）：补上 R1/R2 之后单列的 R3（读书三倍思考）。**不做生成端强制字段**——尊重立场字段"首次生成不填·信号触发追加"设计（AI 预填=代反思，违反"系统逼你学"分权）。按 Skill 架构规范 原则6 五项前置检查落地：

- **R3 三倍思考（可选复盘提示·信号门控·§2.2 立场字段追加时机后新增）**：读后复盘遇到「想对某卡加深/再加工」信号时，AI 提供三倍思考三步引导（①经验对照=落到现在哪段经历 ②反例边界=什么情况不成立、范围到哪 ③应用再加工=第一步具体做什么），由用户自主决定是否追加进卡片/复盘记录；AI 不预填内容、不主动弹出（不抢消费端控制权铁律）。与立场字段同源：**首次生成不填，"用出来"才追加**。
- **机制边界**：纯提示性注记，未新增 frontmatter/body 必填字段，`scripts/note_validator.py` schema 兼容无感；不改生成端，不碰 `build_card_frontmatter` / `dump_frontmatter`。
- **版本** v4.8.0→v4.9.0。至此 R1/R2/R3 三点读书沉淀吸收全闭环（R1 知识三分法过滤 + R2 费曼检测 + R3 三倍思考信号触发）。

### v4.8.0 — 2026-09-01

> 读书沉淀吸收（外部矩阵 v6 对账 + 童灵三角度复评 · L1 批次1 低风险项 R1/R2）：从近3天知识池卡片沉淀中吸收《费曼学习法》两项方法论。不改工作流结构、不碰立场字段（R3 单列信号触发，本次不动）。按 Skill 架构规范 原则6 五项前置检查 + 指令编写规范落地：

- **R1 知识三分法过滤（§Step2前置C1）**：穷举时给每条标注 生长/模块/碎片 类型，碎片知识单列「碎片-不产卡」区、不进入 Step 2.0 写卡范围——C1 求"全"与写卡求"精"之间设 Poka-Yoke 过滤门，防知识池堆垃圾（吸收《费曼学习法》卡片14-内容留存率与知识三分法）。
- **R2 费曼检测（§2.1.1 新增 · 精华交付前必过）**：5分钟精华生成后、进入 2.2 前，用大白话向假想读者复述 ⚔️矛盾+🎯3观点，卡壳处回 2.1 补全——保产出可消费（吸收《费曼学习法》卡片01-以教代学）。与 C3 批判三问互补：C3 查"全/漏/真"，费曼查"讲得清"。
- **自检清单**：新增「费曼检测已过」「知识三分法过滤已过」两项勾选，使两机制可验证（§一1.1 设计消除错误）。
- **规范依据**：Skill架构规范 v5.30 原则6 五项前置检查（读协议全文/查规范/路径glob/查MEMORY/公共脚本SSOT）+ 指令编写规范 §一1.1 防误优先。

### v4.7.0 — 2026-08-31

> 设计链断裂修复（朋友实测反馈·第一性原理处理·童灵全权执行）：原设计链「读书助手(卡片+题库)→日记阅读线索→Shall We Talk(复习/出题)」在消费端断裂。根因=§2.3 题库声明"AI内部维护，不单独生成文件"→ SWT 无物可消费、无复习流。按 Skill 架构规范 原则6 修改前置检查 + 指令编写规范（因果链/⛔切片拼接）落地：

- **题库落盘为跨Skill消费边（SKILL.md §2.3 + config.yaml 路径/题库节）**：题库**必须落盘** `{书名}-题库.md`（书文件夹·type:quiz-bank·frontmatter+每题段含 问题/答案/难度/关联卡片/间隔参数）；文章/论文同夹 `文章卡片/{源标题}-题库.md`。⛔DO NOT "AI内部维护不单独生成文件"——不落盘=设计链断裂（朋友实测实证）。落盘=可验证、可跨Skill传递、可间隔重复调度。
- **间隔参数(SM-2-lite)初值**：`interval=0; ease=2.5; due=创建日; lapses=0; reps=0`，由 SWT「阅读复习模式」复习判定后回写，实现间隔重复调度（愿景③自主进化）。
- **每题 `关联卡片` 指向本书已写卡片**：使 SWT 复习时可联动升级该卡 `reading_status`（L1→L2→L3），闭合「生产→消费→回写」环。
- **会话内即时自检改为「可选 OFFER」（SKILL.md Step 4）**：完成确认后主动 OFFER「用题库 2-3 题当场测一下？」（你可跳过）；⛔DO NOT 强制、⛔DO NOT 主动弹出"该复习了"——不抢控制权、不违反铁律「不负责复习」；不回写间隔参数（回写归 SWT）。
- **铁律声明补注**：澄清「生成并落盘题库文件」属生产职责（消费边由 SWT 读取），不属"复习/推送/提醒"，本Skill仍不抢控制权。
- **note_validator.py 新增 `validate_quizbank`（规则单源·E5 声明-执行一致）**：`type:quiz-bank` frontmatter 必填校验 + `question_count` 与正文 `## Q` 段数一致性校验，lint_path 按 type 派发；仅对 quiz-bank 文件生效，存量笔记/卡片机检不受影响。
- **联动**：SWT v1.6.0 新增「阅读复习模式」消费本题库（见其 CHANGELOG）；`dependencies.shall-we-talk` 1.5.2→1.6.0；sucair 知识池关系表 Shall We Talk 行同步。
- **规范依据**：Skill架构规范 v5.30 原则6 五项前置检查（读协议全文/查规范/路径glob/查MEMORY/公共脚本SSOT）+ 指令编写规范 §1.1 因果链强制 + §1.5 文件修改按行/单锚点Edit（⛔DO NOT 切片拼接）。

### v4.6.2 — 2026-08-30

- Loop马拉松修复轮（独立审查C1/C3/C4/C5/C6采纳）：触发条件表补「把这段归档/归档到知识库」变体（对齐description v4.5.2）；「指令质量要求详见上方」→下方（指针方向）；自检清单前补执行流程父节；eval-set R3 悬空引用改为分档表口径；config.yaml 头标版本同步；T5#7 悬空引用。挂账：C2 版本判级复核。

### v4.6.1 — 2026-08-24

> 根因修复（你质询"sucair 生成这么多违规格式"后第一性原理处理）：05-知识池 326 张卡片 YAML 非法（检索端 yaml.safe_load 解析即崩→整卡丢索引）。根因=两道防线同漏「YAML 整体可解析」：① 生成侧 SKILL.md 让 AI 手写 frontmatter（裸 `related: [[A]] [[B]]` 双链 + 裸引号 `title`），绕过正确序列化器；② 机检侧 lint_path 用容错解析器 parse_frontmatter，遇非法 YAML 不抛异常→脏卡放行。按 Skill 架构规范 §1.1「先问能否设计消除错误」+ 三件套（生成即自检/产物机检）落地 D 方案（C 主体接触法消除 + B 兜底定值法拦截）：

- **C 主体·强制 builder 序列化（note_validator.py + SKILL.md）**：`build_card_frontmatter` 新增 `related` 参数；`dump_frontmatter` 对 `related` 特判为**字符串** `related: "[[A]] [[B]]"`（⛔DO NOT 走 list 行内 `[...]`——`[[...]]` 是 Obsidian 双链语法，再包一层会破坏链接且 YAML 非法）；SKILL.md 落盘铁律改为「⛔DO NOT 手写 frontmatter，✅DO 用 build_card_frontmatter + dump_frontmatter」——错误在生成层被消除，AI 无机会产出裸格式。
- **B 兜底·硬 YAML 闸（note_validator.py `_yaml_hardcheck`）**：lint_path 新增权威裁判——优先用标准 `yaml.safe_load` 对整段 frontmatter 解析（零假阳性，中文冒号在值中等合法写法不误伤），不可用时降级只查裸 related 双链；非法即报违规。optional import yaml（try/except 降级），不破窗"无 yaml 硬依赖"约束。
- **验证**：build_card_frontmatter(related=[...]) 输出合法字符串双链且往返通过；_yaml_hardcheck 对裸双链/裸引号精准报违规、合法写法正确放行；lint_path 扫 05-知识池 1229 文件真实违规 0（存量已清+未来可拦截）。
- 来源：皮叔 2026-08-24 指示"读记忆蓝图 Skill 规范 + 结合愿景给第一性原理最优解"；规范依据=Skill架构规范 §1.1 三件套防错 + 原则6 修改前置检查。

### v4.6.0 — 2026-08-17

> 流程强制性加固（你质询“严格启动还是按印象执行”后第一性原理处理·AutoClaw 2026-08-17）：千面英雄蒸馏 34/39 卡正文超 600 字上限——根因=正文上限只有自检清单约束、无机器拦截（note_validator 只查 frontmatter）。按记忆蓝图 Skill 架构规范（防误>防错>事后纠错 + 三件套范式）落地：

- **正文字数定值式防错（note_validator.py）**：新增 `CARD_BODY_MAX = 600`（数字源=config.yaml）+ `check_body_length(body)` + `validate_card_full(fm, body)`——生成即自检②（写卡前 validate_card_full）与产物机检③（lint_path 对 reading-card 扫 body）双生效；负例验证通过（700字/650字卡均拦截，600字边界放行）。
- **C1 清单落盘熔断（SKILL.md Step2 前置+Step2.0）**：清单必须落盘 `05-知识池/{书名}/{书名}-C1穷举清单.md`；Step2.0 启动前 Read 该文件，读不到/为空回补——动作步序法防“清单只在对话中=不可验证”。
- **题库留痕（SKILL.md Step4）**：完成确认摘要题库行改“默写 n / 应用 n / 逻辑链 n”必填具体题数，⛔DO NOT 写“由三明智涌现”代替——题库“内部维护”不可验证（反模式 D4），具体题数是唯一留痕。
- **自检清单/定值式锚点/references 索引同步**：600 字上限标注机检兜底（check_body_length 生成自检+lint 双生效）。
- **负例证据**：check_body_length 负例（700/650 字拦截）+ 边界（600 放行）已跑通；lint 集成负例（超长卡目录扫描拦截）已跑通。
- 来源：皮叔 2026-08-17 指示“第一性原理最优处理 + 改前看 skill 规范”；规范依据=Skill架构规范 §1.1 三件套 + 指令编写规范 §5.7 Poka-Yoke。

### v4.5.2 — 2026-08-12

- desc 触发词补"归档"变体：把这段归档、归档到知识库（指令端健康检查发现"归档到知识库"不命中——desc 原只有"把这篇加进知识库"覆盖"加进"不覆盖"归档"说法）

### v4.5.1 — 2026-08-12

> Loop 评估修复（AutoClaw 2026-08-12 评估·有效层发现）：Python 运行时依赖未声明 + fetch_source 无降级路径。纯修复只升 Z（对齐版本命名规范§三口诀）。

- **声明 Python 运行时依赖（YAML 新增 `python_dependencies` 段）**：markitdown（非MD→MD 格式归一化）+ crawl4ai（URL 抓取·本地无头 Chromium）——原 SKILL.md 仅在 Step 1 正文提一句"已实测"，dependencies 字段未声明 Python 包，换环境必踩坑（2026-08-12 实测本机两包均未安装）。
- **fetch_source.py 降级路径**：`convert_file` 的 markitdown ImportError 时，`.md/.markdown/.txt` 直读降级（无需转换的源不被转换器绑架）；其他格式报错提示 `pip install markitdown`。`fetch_url` 的 crawl4ai ImportError 时友好报错提示安装，不再裸 Traceback。
- **实测验证（2026-08-12·Loop 冒烟）**：本地 .md 直读降级✅ / 非 MD 格式缺依赖报错提示✅ / URL 缺依赖报错提示✅（依赖未装场景三态全覆盖）。
- **题库节数字字面清理（并入本条目不升版本）**：SKILL.md §2.3 书档残留"默写3+应用场景3+逻辑链推导3"（v4.5.0 声称同步但磁盘残留）→ 改"题型=默写/应用/逻辑链三种（题数由三明智涌现·无硬上限——3+3+3 为典型参考非护栏，口径以 config.yaml 题库表为准）"——消除与 v4.5.0 数字护栏移除声明的并排矛盾（2026-08-12 Loop 评分核验发现）。
- **独立审查修复批（并入本条目不升版本·2026-08-12 子Agent审查 19 候选）**：
  - H1 幻影版本：dependencies shall-we-talk 4.5.0→1.5.2（磁盘真实·疑复制自家版本号）、daily-buddy 3.37.1→3.38.0（grep 校验真实版本）
  - H2 reading_status 语义跨层：SKILL.md 尾部"与 schema 一一对应"声明修正——机器真源=note_validator.py；四级语义以 SKILL.md 表为准；schema 层旧语义（L1未读/L2在读/L3精读）差异已路由待办
  - H3 note-template.md 索引标"已废弃·旧长笔记模板（v3.0 废除·仅历史存档）"，不再指向生成
  - M1 eval-set T8"5-8卡"/R9"1-3卡"数字残留清理（对齐无硬上限）
  - M2 SKILL.md §2.3 论文/长文"各取1道"（书档清理的漏网）→"题型同上·题数由三明智涌现"
  - M3 config.yaml"详见SKILL.md禁止行为#1"引用断裂→语义锚（旧版9模块名已废除）
  - M4 论证文字"文章 1-3 张卡"数字去除（SKILL.md §3 平铺论证）
  - M5 演化契约"42本"无源数字去除（43=知识池存量书数吻合 v4.3.0 全样计数，42=旧笔记数，口径不同非矛盾）
  - M6 dedup-merge-gate.md 补 SPLIT 说明（MERGE 对称动作·不单列第四态）
  - L1 config.yaml 头标 v3.x→v4.5.x；L2 eval-set 头标 v4.0.0→v4.5.1；L3 CHANGELOG v4.3.0 <10/>18 数字加划销注记；L5 GGS v0.8.x→v0.10.x；L6 dedup-merge-gate 全半角声明对齐实现（全角空格归一/全角字母不归一·实测）；L7 platform-paths 01-读书笔记补 legacy 标注；L8 note_validator.py docstring v1.2.1 残留清除；L9 SKILL.md references 索引补 tests/ 行；L10 功能定位段补文章/URL 口径
  - 挂起🟢（设计取舍·在案）：L4 "600字·⛔不硬编码"并排（SKILL.md 引用 config 值的可读性注记）；_CYEFIN_SET 拼写（改名风险>收益）
  - **schema 统一完成（皮叔 2026-08-12 第一性原理拍板）**：层3 schema（读书卡片schema.md L74 / 笔记schema.md L57）reading_status 旧语义"未读/在读/精读"清除，改为"值域 L1-L4 由 schema 约束·业务语义由写入端定义（sucair 四级表）"——schema=What，Skill=What-it-means；两侧 schema 加变更注记（不升版本·字段契约未变）；本文件尾部引用同步（"差异已在案路由"→"已统一"）
  - **挂起项第一性原理定案（皮叔 2026-08-12 拍板）**：①L4 "600字·⛔不硬编码"并排张力 → 改"600 字·数字源=config.yaml"（三处：Poka-Yoke 定值式/自检清单/禁止行为段）——"⛔不硬编码"的模糊标语（在哪不硬编码？）换成精确标注：数字单一真相源在 config，SKILL.md 保留可读性引用；②`_CYEFIN_SET` 拼写（cyefin→cynefin）改名——收益=grep"cynefin"可命中（维护一致性），风险≈0（机检 43 tests+685 文件零违规兜底）。并入本条目不升版本
  - **运行时依赖安装完成（2026-08-12·你指示"去装"）**：markitdown + crawl4ai 经 uv `--break-system-packages` 安装（Homebrew Python PEP 668 环境）；实测三态——本地 .md 直读✅ / html→md markitdown 转换✅（44字） / URL→md crawl4ai 抓取✅（example.com·1.97s·166字）；playwright chromium 浏览器已缓存（chromium-1234）。Step 1 全部路径真实可用，降级分支保留为兜底不阻塞
  - **INDEX 核对写入 Step 4（2026-08-12·成长箱反哺 SKILL-20260812-001·皮叔确认）**：完成确认增加 INDEX 核对检查——`ls 书目录卡片数` 与 INDEX.md 书目录索引行数+master 行卡片数一致，不一致回 Step 3 补更新。实证：穷查理宝典补卡后 INDEX 滞后 4 天+（卡 13-15 未同步）。并入本条目不升版本
  - **INDEX 一致性校验脚本（2026-08-12·皮叔确认遗留项第一性原理处理）**：note_validator.py 新增 `--index-check`——以 master 行为单一映射锚（链接列=目录名·书名列镜像段标题），双重核对 master 卡片数+书目录索引行数 vs 目录实际卡数；校验阻断不自动写回（防掩盖误删）。落地即抓出 3 存量问题并修复：①系统之美 master 链接指向 legacy 旧精华→书目录新精华 ②《如何写出短视频爆款文案》段标题错误（卡全是短视频爆款文案-前缀）→改《短视频爆款文案》③穷查理宝典滞后（上轮已修）。实测 43 本书 exit 0 全部一致。并入本条目不升版本

### v4.5.0 — 2026-08-11

> 第一性原理 retract：精华字数 / 题库 数字护栏同构于卡片数18上限，一并移除（用户指令「从第一性原理去处理你说的这个数字，精华字数跟题库」）

- **移除精华字数总字护栏**：config.yaml 分档表精华字数列 300/200/150/100 → 「由内容涌现·无硬上限」；保留 per-element 微护栏（定位≤30字/核心观点≤100字×3/行动≤50字）为合法结构护栏。SKILL.md 自检清单 L196 / 启动 Read L222 / 确认摘要 L461 同步改为「由内容涌现·无总字硬上限」。
- **移除题库题数护栏**：分档表题库列 9题/3题 → 「由三明智涌现·无硬上限（题型：默写/应用/逻辑链）」；article-short/thread 仍「不出题」（信息密度不足，合法结构性决策非计数护栏）。题库表 L50 题型结构保留为参考、题数去硬上限。SKILL.md L199/L255/L404/L464 同步。
- **判定依据（第一性原理）**：精华字数=内容×消费目标的涌现结果、题库题数同源——与卡片数同属「数字护栏」家族，逻辑应一致：C3 批判验证（每张卡独立原子概念+100%原文）+ 结构完整判定（⚔️矛盾+🎯3核心观点+⚡1行动）已兜底，数字上限属冗余机械锚定。保留 per-element 微护栏与题型结构（内容维度非计数维度）为合法结构护栏。
- **配套同步**：eval-set T8/R9 去 200字/100字/3题 数字硬判；config.yaml 分档立法本意注释补「精华字数/题库不设数字护栏·题型为内容维度参考」。
- **撤销 v4.4.0「保留：精华字数/题库分档」决定**（见下方 v4.4.0 条目划销）。

### v4.4.0 — 2026-08-11

> 取消卡片数数字上限（用户纠正：数量应完全由三明智评估涌现，C3 为唯一守卫，不设数字护栏）

- **移除数字分档上限**：book 10-18、各 source_type 数字卡片数 → 「由三明智涌现·无硬上限」。原 18 上限被判定为重新引入机械锚定，与「第一性原理评估能拆多少就多少」的设计意图矛盾。
- **C3 成为唯一数量守卫**：防注水/防漏拆机制 = C3 批判验证（每张卡须为 C1 枚举出的独立原子概念 + 100% 基于原文），不靠数字上限。下限同步取消（皮叔学习 8 张即合理浓缩，强塞固定数=注水）。
- **配套同步**：config.yaml 分档表卡片数列全改「由三明智涌现·无硬上限」+ 列头补「（参考·非硬上限）」+ 立法本意注释改「数字仅作参考区间非护栏」；永久卡片⛔上限行改「不设数字上下限；防注水靠 C3」；eval-set R4/R11 取消数字硬判、改判 C3 质量；SKILL.md L236/L237/L381/L417/L449/L509 六处软/硬上限表述全清。
- ~~**保留**：精华字数 / 题库 分档（格式与题量维度，非概念计数，未挑战）~~ **（已于 v4.5.0 撤销：第一性原理判定其与卡片数同构，一并改为涌现）**；保留项余：G 系列编号声明；note_validator 不数卡。

### v4.3.0 — 2026-08-11

> 三明智固化引用改造（clock-loop 范式·只取思维检查点不跑 full-flow；落地经三明智 L3 双 Agent 评估通过）

- **C1 源卡片穷举（第一性原理）**：Step 1→2.0 之间新增「源卡片穷举清单」门禁——写卡前先按第一性原理穷举全书可原子化概念（不预设数量、不被分档锚定），形成带溯源锚的候选清单；清单数 <10 重读补漏、>18 进 C3 复查。⛔DO NOT 没列清单就「按 N 张生成」。~~（数字阈值已随 v4.4.0 取消卡片数上限一并撤销——仅历史留痕·2026-08-12 划销）~~
- **C3 批判三问自检（批判验证）**：Step 2→3 之间新增写卡后闸门——对照三问（数量在band内？有无概念缺口？100%基于原文？）任一不过回对应步修正再进 Step 3。
- **C2 归并点确认**：原 Step 2.0 去重合并门即抽象建模归并点（实体归一→交集检索→ADD/MERGE/SKIP），标记化为 C2，不新增子流程。
- **分档语义软化（poka-yoke 升级）**：书档 10-15 → 10-18；「⛔DO NOT 超过分档上限」硬封死 → 「越界须 C3 复查」（>18 确认非注水可归并，<10 确认非漏拆）。分档降级为守卫带，非目标值。
- **配套同步**：config.yaml 书档 10-15→10-18 + 分档立法本意补「上限18为守卫非硬封死」+ 永久卡片⛔上限改守卫语义；eval-set R4 book=10-15→10-18 + 新增 R11（C1/C3 回归）；SKILL.md L369/L424/L484 三处分档硬语软化；L131/L197/L222/L243/L392/L482 维持指向 config（M5 单数字源治理不动）。
- **实证依据**：43 本存量全样计数——35% 超 15 张（认知觉醒21/主角18 等，标题复核非注水）、仅 1 本 <10（皮叔学习8，确为极简）；穷查理宝典现 12 张（带内）但漏双轨分析/坐等投资法/独立思想——证缺口在抽取彻底性（C1/C3 直接补），非分档上限。
- **未动项**：G 系列编号（G2/G4 启用·G1/G3 保留未启用）声明不变；note_validator.py 不数卡（保持机检只查 frontmatter 合规）。

### v4.2.0 — 2026-08-09

> **2026-08-11 复审修复留痕（并入本条目·不升版本）**：①Poka-Yoke 行引用→语义锚；②题库/张数/字数硬编码→config 引用（题类型唯一口径=config.yaml）；③Step 4 补熔断器；④references 索引补 platform-paths.md；⑤tests 补 T4/T8/5分钟精华（11 条）；⑥eval-set R4 补 book 分档限定（原裸 ≥10 误判 paper/article-long）；⑦本条目 4 处 SKILL.md 行引用改语义锚。
> **2026-08-11 复审补·续（并入本条目·不升版本）**：⑧新增 `## 🛡️ Poka-Yoke防误层（S级）` 三法防错标准化小节（接触式=实体归一+交集检索·Step2.0；定值式=分档数量≤600字以config为准⛔不硬编码·Step3-4；步序式=单线程四步强依赖·全程）；⑨完整性锁补 G 系列编号声明（G2=回归/G4=实体归一 启用；G1/G3 保留未启用·⛔不得无声明引用 G1/G3）。
规则单源修复批（Loop 评估判 B级·不通过 → 机制性硬伤修复）：
- **H3 类型契约断裂（根因修复：改 parser，不改校验器）**：`scripts/note_validator.py` 原 `parse_frontmatter` 把 frontmatter 所有值解析成 str，而 `STANCE_FIELDS` 的 `has_stance` 校验断言 `isinstance(v, bool)`——信号门控④追加 `has_stance: true` 写回后，写后机检必红（文档层自洽、运行层必然失败）。修复：新增 `_coerce_scalar()`（L268-284），未加引号的 `true/false`→bool、纯整数→int、其余→str，**加引号的一律保持 str**（YAML 语义：`'true'` 是字符串）；`dump_frontmatter`（L341-358）反向对称输出小写 `true/false`，保证 parse→dump→parse 往返不变。⛔DO NOT 改成「校验器容忍字符串 'true'」——类型转换属 I/O 边界职责，塞进校验层会让每个非字符串字段重复容错，且丢失 YAML 引号语义。
- **单一解析器兑现**：`scripts/dedup_recall.py` 原自带第二份 `parse_frontmatter`（缺类型还原、多行数组处理有 bug），与 note_validator 逻辑漂移。改为 `from note_validator import parse_frontmatter`（L18-23），召回口径与机检口径合一；`recall()` 的 tags 读取兼容 list（新解析器的行内/多行数组）与旧式逗号字符串两种形态（L46-51）。
- **H2 生成器与校验器同源**：`build_card_frontmatter` 补齐读书卡片 schema v1.3.0 全字段并在返回前自校验（Poka-Yoke·不合规抛 ValueError）；新增 `NOTE_SCHEMA_VERSION`/`CARD_SCHEMA_VERSION`/`CARD_SCHEMA_ACCEPTED` 版本单源常量（L55-64）——修复 builder 停在 schema v1.1.0 而校验器已到 v1.3.0、builder 产出过不了自己 `validate_card` 的自反矛盾。
- **M6 检索键纳入机检**：`CARD_FIELDS` 的 `category`/`tags` 由选填升必填（L120-121），SKILL.md §卡片完整性锁同步标注——原为已知盲区：验证器不检查 → 缺这两键的卡永远召不回 → 去重合并门(Step 2.0)对它静默失效。
- **验证（实测·2026-08-09）**：①`build_card_frontmatter` 产卡 → 追加 `has_stance: true` + `stance_completeness: shallow` → dump 写文件 → `note_validator.py` 机检实录输出「✅ 机检通过：扫描 1 个笔记/卡片文件，零违规」，exit=0；②内存 dict 路径与文件解析路径的 `validate_card` 均返回 `[]`，往返比对 `fm == fm2` 为 True；③`dedup_recall.py` 实跑四例（行内数组卡／多行数组卡／G4 归一变体 `agent记忆`+`AgentMemory` 命中 `Agent 记忆`+`agent memory`／空候选）全部符合预期。
- **文档/配置一致性补全（同批·修复初评 9 项台账剩余项）**：
  - **H1 状态语义统一**：SKILL.md 笔记/卡片模板 `reading_status: L1` 注释由「L1未读/L2在读/...」改为对齐 `reading_status 四级` 表（L1=AI已提炼/L2=你已阅读/L3=已应用/L4=已内化），消除与 Step 4 确认摘要表（语义锚）矛盾。
  - **M4 去重门物理阻断**：`references/dedup-merge-gate.md` 新增🔌熔断器块（成功条件含三决策计数全计入+SKIP 显式列出 / 失败处理中止 / 重试1 / 降级），与 SKILL.md Step1/2/3/4 熔断器格式对齐（原 Step 2.0 细则唯一缺此块）。
  - **M5 单数字源**：SKILL.md 自检清单（完整性锁·语义锚） + Step 1 熔断器成功条件（语义锚） + Step 3 卡片数校验（语义锚） 的硬编码分档数字全部改为指向 `references/config.yaml` 分档表（⛔不硬编码），消除与 config 漂移源（原 L348 行内仍重复书10-15等数字）。
  - **M6 config 同步**：`references/config.yaml` paths 表补「精华输出(文章)」行（与 SKILL.md §2.1 路径分流一致）；INDEX 说明「一行一书」→「一行一源」（source 泛化后文章/论文/推文串与书同列一行）；禁止规则「三级状态」→「四级状态 L1-L4」（与 SKILL.md 实际使用一致）。
  - **L7 完整性锁补全**：SKILL.md §卡片完整性锁补 frontmatter 必填段（category/tags 为去重门检索键、缺=静默失 recall；由 note_validator 机检兜底），与 v4.2.0 category/tags 升必填对齐。
  - **L8 依赖版本对齐**：SKILL.md dependencies 的 shall-we-talk 1.4.0→1.5.0、daily-buddy 3.21.0→3.37.1（grep 校验真实版本），version_uniform 检查通过。
  - **L9 解析器单源**：`scripts/dedup_recall.py` 删除自带分叉 `parse_frontmatter`，改为 `from note_validator import parse_frontmatter`；`recall()` 的 tags 读取兼容 list（新解析器行内/多行数组）与旧式逗号字符串两种形态。

### v4.1.0 — 2026-08-08
+ 文档瘦身（皮叔Skill瘦身工程·档案09）：①攻击面5维度评估表外移 `references/t5-defense-assessment.md`（新建·留引用行）②Alternatives设计决策迁CHANGELOG本条目（主文件留引用行）③来源标注删（Skill架构规范v5.15反哺标注·CHANGELOG留痕）④T5段尾双分隔线清理 ⑤安全声明简表删除（仅1项LLM09·禁止行为段Fail-Closed安全哲学已覆盖·无独特信息）⑥来源与参考表外移 `references/academic-sources.md`（新建·留引用行）⑦中间过时版本标签"读书助手 v3.2.9"删除。538→~501行。未改评估标准/方法论/维度，固化引用仅升版本号
+ 设计决策记录（原Alternatives Considered）：笔记格式=结构化模板（自由记录难检索·模板=接触式防错）/读书进度=章节追踪（页码因版本不同·章节=稳定锚点）/知识存储=独立原子卡片（单文件800行看不完）/执行模式=单线程引擎（复习由SWT触发·避免重复读）/题库存储=Skill内部数据（不破坏测试效度）/笔记格式=纯Markdown（跨平台兼容·Obsidian原生）

### v4.0.1 — 2026-08-07
改名批（独立批次·与 v4.0.0 泛化隔离，方案 D6/红线3）：
- Skill 代号 reading-assistant → **sucair（素裁）**：主源目录 `技能配置/sucair/`、name 字段、三端软链接（qoder-cn/workbuddy/trae）全部切换；中文名"读书助手"保留（产品名未变，仅工具代号变更）。
- 命名语义（皮叔 2026-08-07 定稿）：素=褪去虚饰剔水分，裁=按规则甄别取舍非物理剪裁；Sucair 与 sucai（素材）刻意拼写区隔，-air 隐喻"虚浮如空气消散，沉淀紧致实质"；slogan：素材入，素裁行，汰芜存实。
- 批量替换 38 处活跃引用（脚本执行·diff 留档 `改名批-diff记录-20260807_1032.md`），含 6 高危脚本全数同步（skill_eval.py/task-standards.json/restore-my-skills.ps1/release-sync三件套/sync-check.sh/consistency-check.sh）。
- ⛔不改：归档/成长箱/最伟大的我/历史日志/评估报告（改=篡改历史）；⏸延后：分享侧（Github发布版/加强包/产品化/HTML）。
- 验证：consistency-check.sh 零漂移✅ + skill_eval.py 实测 sucair 95/100 S级✅ + 活跃区 reading-assistant 零残留✅。

### v4.0.0 — 2026-08-07
进料口泛化：「书」→「源」（蒸馏扩大化方案 C · 三明智 L3 双Agent 评估通过 · D1-D9 全拍板）：
- **输入契约**：书籍文件路径 → 源文件路径（书/文章/论文/推文串）或 URL；触发词补「蒸馏这篇文章/提炼这篇文章/把这篇做成卡片/蒸馏这个」。
- **Step 1**：读取书籍 → 识别源类型+读取（格式归一化 markitdown/crawl4ai 本地·⛔云外发 → 字数测量判 source_type → 完整读取不提炼）。
- **Step 2.0 去重合并门（新增）**：写卡前必过——实体归一(G4) → category+tags 交集召回 → ADD/MERGE/SKIP 三选一；MERGE=原卡追加来源+source_count+1；⛔静默 SKIP。细则外置 `references/dedup-merge-gate.md`。
- **卡片模板**：按读书卡片 schema v1.3.0 泛化——source_type/source_title/source_author 必填 + source_url/source_date/source_count/trigger_scene/related 选填；book/book_author 降兼容别名（存量 551 张已回填，无条件分支）。
- **写入路径**：书不变（书文件夹）；文章/论文/推文串 → `05-知识池/文章卡片/` 平铺（聚合单位由数量决定，防目录爆炸）。INDEX 表头加类型列。
- **数量分档**：10-15 张硬上限 → source_type 分档（config.yaml 表驱动：书10-15/论文5-8/长文3-6/短文与推文串1-3），题库同步分档（书9题/论文与长文3题/短文不出题）。立法本意声明：分档=同一原则在不同量级的投影，非放宽。
- **自检清单**：新增去重门计数、note_validator 机检零违规、eval-set 全量回归（G2 条款）三项。
- **配套**：note_validator.py 迁入真源 scripts/（Wave 0）+ source_type 收紧必填（Wave 2.0）；schema v1.2.1→v1.3.0（Wave 1）；config.yaml 补分档表+修文件名前缀漂移。
- **改名（素裁/sucair）⛔本批不做**——独立批次，见方案 D6/波次2.16-2.17（批次隔离红线）。

### v3.3.1 — 2026-08-06
卡片文件名规则修正（微调级·你设计决策）：
- §2.2 文件名**保留书名前缀** `{书名}/{书名}-卡片{N}-{标题}.md`（原 v3.2.8"去书名前缀·文件夹已表意"废弃）——原因：文件名是跨上下文的原子标识（检索 grep/对话沟通/链接），去前缀后"卡片01"跨书歧义（皮叔 2026-08-06 指正"两本书都叫01号卡片矛盾"）；保留前缀=自包含标识，文件夹管浏览组织、前缀管标识，双保险不冲突。
- 附带收益：文件名不变 → 书文件夹迁移为纯物理移动，wikilink/INDEX 零修改。
- 同步《读书卡片schema》v1.2.0 → v1.2.1（§一适用范围路径定标）。

### v3.3.0 — 2026-08-06
永久卡片模板新增检索键（功能级·知识检索方案 v2 驱动）：
- §2.2 卡片模板 frontmatter 加 `category`（领域分类·知识路由表键）+ `tags`（关键词数组·BM25 检索）——来源：2026-08-06 真实演示翻车（写作任务检索命中《精力管理》而非写作方法论，教训"词面grep≠任务意图"），知识路由表需要 category/tags 作匹配键。
- 同步《读书卡片schema》v1.1.0 → v1.2.0（category 新增必填·tags 选填升必填·生成器对齐）。
- 存量迁移：《系统之美》14 卡裸字段 → v1.2.0 完整字段（含新键）。

### v3.2.9 — 2026-07-28
框架图防错位规则（微调级·你真机发现）：
- §2.1 🗺️框架图模板改为垂直单列树（├──/└──）+⛔DO NOT多列水平并排ASCII树——原因：中文字符占双宽，跨行水平对齐在不同字体/环境必错位（系统之美新版精华你阅读实测发现）；垂直树每行自包含无跨行对齐需求。同步修复存量：05-知识池/系统之美/精华摘要.md 框架图已换垂直树。

### v3.2.8 — 2026-07-28
改良四点+书文件夹结构+精华微调①打包落地（改造文件§四/§十一/§12.6·皮叔拍板 2026-07-28）：
- **⚔️主要矛盾站第一屏**（精华微调①）：§2.1 模板次序 ⚔️→📖→🎯→⚡→🗺️。依据：精华定位=认知入口（Adler检视阅读必做动作=找书在回答什么问题 + Ausubel先行组织者 + SQ3R Survey，见改造文件§12.3 三权威锚）。另议的"给3个问题"钩子经 Via Negativa 否决（防与卡片自测题重叠）。
- **书文件夹结构（§十一 B1定标落地）**：精华→`05-知识池/{书名}/精华摘要.md`（从01-读书笔记迁出）；卡片→`05-知识池/{书名}/卡片{N}-{标题}.md`（去书名前缀）；INDEX保持根级；演化契约同步"01-读书笔记=legacy停放区"；config.yaml paths表+读书卡片schema适用范围路径同步（消E6）。
- **改良四点（§四·三明智L1收敛版）**：①关系表新增 good-good-study 互斥分工行（读一本书归本Skill/领域学习归B线） ②三库联邦关系备注软引用08设计（不写死库编号） ③消费端诚实声明：live分析端仍月报，⛔不得宣称概念层已消费 ④workspace根config.yaml孤儿归档入琥珀（零读者已验证·不硬删）。
- **连带同步**：关系表 SWT 行补钩子#11质证回写；月报行补北极星·质证升级数；dependencies 版本修正（shall-we-talk "3.6.1"→"1.4.0"·原值为不存在的幻影版本；daily-buddy "3.17.2"→"3.21.0"）。
- 待办不在本次：修14张存量旧卡（新壳+自测题+author真bug）属数据层，另轮执行；存量平铺卡不动（schema已标存量兼容）。

### v3.2.7 — 2026-07-27
+ 卡片架构升级：单态渐进 + 立场扩展层（三明智 L3 双 Agent 评估驱动·S级改造立项核心交付）：
  - **废除双态**（原模式A概念理解卡 + 模式B立场依据卡）→ **单态渐进模型**：一张 Zettelkasten 卡 = 理解 body + 可选立场 frontmatter 字段组
  - **立场字段 13 个**全部 optional：浅立场(#1-3 主要矛盾/立场/推翻旧认知)+深立场(#4-9 依据链/让步条件/顶住红线/cynefin/steelman/证据等级)+碰撞溯源(#10)+反证推翻(#11)+完成度标记(has_stance/stance_completeness)
  - **信号加权门控**替代硬阈值：1次引用→浅立场、再引用/碰撞→深立场；无信号不填（防讨好式表演独立·治讨好原则承接）
  - §2.1 精华摘要 加「核心争论/未解决问题」段——库恩反常处=信息熵最高处，为后续立场升级提供认知钩子
  - 同步：读书卡片schema v1.0.0→v1.1.0（新增 §六 立场扩展层）+ note_validator.py CARD_FIELDS 追加 STANCE_FIELDS(13字段)
+ **设计依据**：三明智 L3 深度评估——Agent A 核心洞见"认识深度是连续光谱不该用二进制状态建模"+ Agent B 对抗性验证(4/5星 steelman)揭示单态需补质量门控→最终方案="单态渐进+信号加权+立场完成度标记"。原方案双态过度设计已确认，四条核心约束(依据链优先/治讨好/跨模型移植/#S002)均不违反。
+ **理论背书**：Zettelkasten(Ahrens 2017)原子化+ELM(Petty&Cacioppo 1986)中央路径加工+Cynefin(Snowden 2007)领域分诊+Forte(2022)渐进总结Layer4++

### v3.2.6 — 2026-07-27
+ 读书产出合规加固（封死「生成物不合规」缺口）：
  - §2.1 精华摘要模板 frontmatter 改为符合《笔记schema》(type: note)——补 title/type/status/version/date/summary/source/author/book_author/reading_status(L1)/template_type/complies_with，弃用旧式 `date/author:作者/reading_status:AI已提炼`
  - §2.2 永久卡片模板 frontmatter 改为符合《读书卡片schema》(type: reading-card)——补 title/status/version/date/summary/source/author/book_author/card_id/topic/card_type/reading_status(L1)/template_type/complies_with，弃用旧式裸字段
  - 新增质量保证机制说明：写入前 `note_validator.py::validate_card()` 自检 + 写后 `python note_validator.py <知识池>` 机检兜底
  - references 索引补 note-template.md / note_validator.py，并声明 `笔记schema.md`/`读书卡片schema.md` 为合规权威源（层3）
  - 同步：新建 `03_开发规范/schemas/读书卡片schema.md`（封注册表原 `⚠️ 待建`），`笔记schema` 同步 `note_validator.py` 单源

### v3.2.5 — 2026-07-13
+ v5.15 重Loop漂移修复（同型于awaken/triwich）：
  - compatibility `trae-solo`→`trae-work`（与用户确认字节智能体命名一致）
  - 来源 `Skill架构规范v5.1`→`v5.15`（L51）+ 结构合规来源 `v3.0`→`v5.15`（L420）
  - 依赖 daily-buddy `3.13.0`→`3.16.3`（🔴 drift修复，源已升）
  - 断链 `references/指令编写规范.md`：L41改指文件内「质量与证据声明」段 + L431索引行删除
  - 版本号统一：description `v3.2.2`→`v3.2.5`、footer `v3.2.1`→`v3.2.5`、YAML `3.2.4`→`3.2.5`
  - license `Proprietary`→`MIT`（与footer/项目协议一致，诚实声明）
  - 模板硬编码 `<原库路径>`→`{{OBSIDIAN_VAULT}}`（L231/L258，对齐C2改造占位符）
  - 补 动作步序法 poka_yoke 声明（接触法+定值法+动作步序法 三法齐备）

### v3.2.4 — 2026-07-12
+ 补 §2.2 MUST机制缺口：新增「🔒 卡片完整性锁」——永久卡片必填字段Schema（标题/核心概念/来源/关联），缺字段=阻断写入。生成型原样补

### v3.2.3 — 2026-07-12
+ 正文开头格式改造（v5.15 §1.6）：删除作者署名行+创建日期/版本/升级日期描述，新增设计哲学行+CHANGELOG指向。410→409行
+ T5攻击面5维度评估落地（v5.15 §二附B）：新增评估表（D1高/D2高/D3低/D4中/D5中→攻击面高→T5要求11项全填）。409→420行

### v3.2.2 — 2026-07-10
+§4.3 熔断器合规改造：3个熔断器按新规范重写（外部调用→全量五字段/内部校验→简量三字段）。配合 Skill标准规范§4.3约束式重写（2026-07-10你确认闭环防回归）。版本号由3.2.1补升（原漏升）

### v3.2.1 — 2026-07-07
+跨平台C2改造（按《9个Skill跨平台改造标准》v1.0）：config.yaml绝对路径→{{OBSIDIAN_VAULT}}/{{EBOOK_DIR}}占位符；新建references/platform-paths.md适配共享模板；Grep全目录/Users=0

### v3.2.0 — 2026-06-29
+当前版本（详见SKILL.md头部）

### v3.1.1 — 2026-06-29
+质量与证据声明（来源：Skill架构规范v5.1原则4+5）

### v3.1.0 — 2026-06-XX
+Poka-Yoke防误层补全→S级

### v3.0 — 2026-06-XX
全量重构——从"一次性生成长篇笔记"到"知识池架构"

### v2.1 — 2026-05-XX
前身版本。详见历史备份。