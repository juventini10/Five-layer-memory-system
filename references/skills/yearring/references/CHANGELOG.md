# CHANGELOG — yearring（年轮）

## v1.2.16（2026-12-23）

- **`G1-copy_modules` 文案模块结构闸**：moments（title≤16、desc 含数字）、blindboxes（恰 2 题、答案含实测数字、选项/正确答案合法）、reading_note/roast_banner（≥15 字且含数字）、ai note（≥10 字）；selftest 增 S22 → **22/22**；2026 版全部过闸。

## v1.2.15（2026-12-23）

- **文案模块规范（copy-modules-guide）**：卷首语（headline 12–48 字/具体点起/呼应年度词）、判词（第一人称「我认识的 <YYYY> 的你」+ 矛盾/代价，`G1-letter_verdict` 新增机械闸）、翻牌（一牌一锚 ≥16 字，G6+G1-plain）、moments/milestones/blindboxes/reading_note 同条底线。
- **G1-plain 扩面**：从 5 个门面字段扩到**全文案字段**（moments、milestones、phrase_roasts、reading_note、roast_banner、blindboxes、ai note、letter、signature）；2026 长信「显形台账」→「显形记录」以过闸。
- selftest 增 S20（缺判词）/S21（翻牌黑话）→ **21/21**。

## v1.2.14（2026-12-23）

- **年度词↔长信联动门禁（皮叔问「关键词有没有跟信联动」）**：新增 `G1-annual_word_link`——年度词须在长信出现 ≥2 次（贯穿开篇/判词/来年/收尾）且封面 headline/lead 呼应，否则阻断；guide §十/骨架同步「母题词=年度词」；selftest 增 S19 → **19/19**；2026 长信把「算数」穿进开篇问题句/2027/收尾，封面 headline 改为「这一年你什么都要算数，唯独『停下来』这件事，还没算进去。」

## v1.2.13（2026-12-23）

- **生造词红线**：`letter-craft-guide.md` §十一 增第 6 条（⛔底档/底账这类生造词→家常词）；2026 长信首段「底档」→「留下的东西」，重编译 G1..G7+G5 PASS。

## v1.2.12（2026-12-23）

- **年度词三步法入 Skill**（你令：「三大思维都搞不定一个关键词吗」）：
  - 新增 `references/annual-word-method.md`：①抽象建模（≥5 件跨月事实→共同结构）→ ②第一性原理（剥掉工具/方法名，找最深需求与张力）→ ③批判验证（≥3 候选过五问逐个枪毙）；grep 只做防伪⛔当选择依据；附 2026 正反例（落闸/收工/住进去/较真✗ → 算数✓）。
  - 新增必填 `annual_word_candidates`（≥2 个落选词 + reason）；`annual_word_note` 门槛 20→**50 字**（写三步结论）；selftest 增 S18 → **18/18**。
  - **2026 年度词定为「算数」**并重写 `annual_word_note` / `page_title`；重编译 `G1..G7+G5 PASS`。

## v1.2.11（2026-12-23）

- **人话与温度 · 黑话防线**（皮叔令「落闸/出街这什么鬼东西」+ 去查资料）：
  - `letter-craft-guide.md` 新增 §十一：两类黑话（互联网黑话 + 本系统机制词）门面文案禁用；年度词须过**饭桌测试**、优先取日记原话里的口语词（grep 可证）、⛔ AI 自造复合词；温度来自细节/普通词/小动作，不来自大词与排比；引文豁免（用户原话含黑话放引号并说明来处）。
  - `compile_report.py` 新增 `G1-plain` 门禁（扫 annual_word / annual_word_note / cover_headline / cover_lead / page_title 的 AI_JARGON_WORDS 命中即阻断）；selftest 增 S17 → **17/17**。
  - **2026 年度词落回人话**：「落闸」→「收工」（取自 9-2 原话「22:00 收工这个规则让我没得选」），连带清掉 cover_lead/长信/翻牌里的「出街」；重编译 `G1..G7+G5 PASS`。

## v1.2.10（2026-12-23）

- **结构共享 / 语句不照搬（你认可）**：
  - **心法与骨架去范句化**：`letter-craft-guide.md` §六/七/九/十 删去可照抄的示例子与引句，改成「占位＋类型菜单＋反面提示」；`letter-skeleton.md` 去掉所有示例句（含引号内句子），只留位置与功能。
  - **新增 `G8-originality` 门禁**：当篇长信与 `letter-craft-guide.md`＋`letter-skeleton.md`＋往年 `annual_*_slots.json` 的连续 8 汉字片段取交集，命中即阻断（防抄心法、防跨年重复自己）；与 `G2-cliche`（14 条显式黑名单）互补；selftest 增 S16 → **16/16**。
  - **2026 长信清重叠**：改掉 4 处撞黑名单/共享片段（「我在三个地方停了很久」「这份较真不只对着文案」「只肯被真东西说服」「三个地方停过…」），重编译后 G2-cliche=0、G8-originality=0，`COMPILED_OK G1..G7+G5 PASS`。
- **发布面脱敏收口（Qoder Desktop·并入本段不单独立版）**：`scripts/year_reading_manifest.py` 的 `--memory-root` 默认值原写死 `Path.home()/"[记忆共享中心]"`，被出包内容门禁 `personal_path_new_file` 判红（作者机恰好这么叫，不是判据）。改复用 `extract_annual` 的同一把尺（`_find_memory_root` 结构指纹探测 + `resolve_path` 占位符回落），⛔另写第二套回落；本机实测默认/占位符两种调用都解析到同一根目录、清单 202 件不变。

## v1.2.9（2026-12-23）

- **印章改唯一式（你定：年度词不落字面）**：`seal_text` 唯一合法式 = `年度<br>词<宿主端符号>`（例 `年度<br>词⚡`），`G1-seal` 由「只验形制」升级为「锁字面」（第一行必须「年度」，第二行「词」+符号），⛔旧式 `落闸<br>🖥️🖥️` 直接阻断；selftest 增 S14 负例（式①写年度词字面→阻断）。
- **长信禁逐字复用写作心法示范句（`G2-cliche`）**：你质证「为什么和其他的很像」实锤——共享同一份 `letter-craft-guide.md` 时两端长信会撞出同一句模板话。新增 `LETTER_FORBIDDEN_CLICHES` 黑名单（普遍句垫场句/反重力引句等），命中即阻断编译；SKILL.md Phase 2 第 4 条与 slots-schema 规约表同步加禁令；selftest 增 S15 负例。
- **本轮实跑**：自测 15/15 全绿；WB 端 2026 年报（年度词「出街」）按新门禁重写两处示范句并把印章改为 `年度<br>词⚡`，重编译 G1..G7+G5 全绿。

## v1.2.8（2026-12-23）

- **长信骨架规则沉淀**：新增 `references/letter-skeleton.md`（一页速查：九段骨架表／粘合三则／骨架硬门禁／写完六问）；SKILL.md Phase 2 第 4 条改为「先照骨架排段再写」；依赖清单同步。

## v1.2.7（2026-12-23）

- **联系三则**：`letter-craft-guide.md` 新增 §十——首尾回环／段间钩子／句间指代＋贯穿母题；长信按此重排衔接（三个地方→前两处→第三处→把这几处放回整年→下一页从停写起→三个地方停过）。

## v1.2.6（2026-12-23）

- **不指责的写法**：`letter-craft-guide.md` 新增 §九（普遍句垫场/软化词/中性动词/先讲机制/体谅词/证据自己开口/删「你」自检）；长信 P5 按此重写，去掉「你看见了自己，就以为已经改好了」式判词。

## v1.2.5（2026-12-23）

- **措辞与结构校准**：长信禁用「终点」二字（`G1-letter_word` 门禁 + selftest S13）；2027 必须独立成段，不得并进 2026 收束段；guide §八 第 2 条同步改写。

## v1.2.4（2026-12-23）

- **分量 · 温度 · 希望**：`letter-craft-guide.md` 新增 §八（分量律/终点→起点/温度来自准确不来自形容词/给人希望/不如意年份的写法）；`compile_report.py` 新增 `G1-letter_weight` 硬门禁（正文 <600 字 或缺 2027/明年 即阻断）；self-test 增 S12 负例。

## v1.2.3（2026-12-23）

- **年度信重量五条**：`letter-craft-guide.md` 新增 §七——「我知道的 2026 的你」第一人称认识句必写／人格判断带矛盾或代价／「我」至少两处在场／每条判断垫原话日期数字／2027 落回同一底色；拆出反重力版四个承重动作。

## v1.2.2（2026-12-23）

- **长信心法补「共情五则」**：`references/letter-craft-guide.md` 新增 §六——并置留白（不宣告本质）／可被认领的事实句／骨头与软肋同源／不评判的看见／唯一性细节／体谅式收尾；并据此重写 P.10 岁末长信（2026 总段 + 2027 段 + 总分总结构）。

## v1.2.1（2026-12-23）

- **印章两式标准化**：`seal_text` 合法两式——①年度词+宿主符号 `落闸<br>🖥️🖥️` ②印章标记式 `年度<br>词🖥️`；均 2 行×2 字、禁年份中文数字，`G1-seal` 只验形制不锁字面。
- **印章符号改用宿主端符号**：`seal_text` 第二行 = 当前宿主端署名 emoji（Qoder Desktop 🖥️ / Antigravity 🪐 / WorkBuddy ⚡ / Qoder CN 🔮 / Trae Work 🤖…，无则 ✦），两枚凑满 2×2；`G1-seal` 改用字形计数（剔 VS16/ZWJ，`🖥️🖥️` 计 2 字）。
- **harness 台账外置可扩展**：新增 `assets/harness_catalog.json`（harness_apps 22 款含 Claude/Cursor/Windsurf/ChatGPT/Codex/Ollama 等 + harness_browsers + aliases + known_tools），扫描 `/Applications` 与 `~/Applications`；其他用户/新端只需在 catalog 加一行即可被识别，不在台账里不猜、如实标识别不到。
- **称呼只认当前端系统文件**：`extract_user_profile` 删除共享核心 `记忆规则/共享核心/core-user.md` 读取；改为 ① `--salutation` 由当前端 AI 读本端规则后传入（首选）② 环境可辨识时读本端配置目录（`QODER_CONFIG_DIR/rules/core-user.md` 等）。实测 source=`$QODER_CONFIG_DIR/rules/core-user.md` → 你。
- **模板补齐新内容渲染**：milestone 卡显示 `external` 标记（对外可证）与 `evidence` 出处行；透明审计抽屉新增 真实对话源 / harness 盘点（现役+浏览器单列+已退役数）/ 必读档案覆盖 / 未标注脚注；已退役 chip 改用 `.tag-item.retired` 既有样式；署名 fallback 去占位符。
- **杜绝规则不执行**：每条硬规则配机械门禁＋负例自测——selftest 扩至 **11/11**（S5–S11 逐条对撞 G1-seal / G1-signature / G1-reading_manifest / G6-roast / G7-milestones / annual_word_note / G1-salutation 全阻断）；SKILL.md 接触法新增「无门禁不写硬规则」条款（依据 Skill设计模式 L3 自动化型）。

## v1.2.0（2026-12-23）

- **定规则治偏移（用户裁定：不是重做，是把要求写进 Skill 规则+门禁）**：把首版年度总结暴露的 10 类偏移逐条固化为硬规则：
  - **年度必读全量**：新增 `scripts/year_reading_manifest.py`（2026 年清单 = 202 件）；Phase 2 必须逐件读完（CORE 全文 / SHADOW 全文 / 人格向量全文 / 最伟大的我 全量 / 未知未知 显形台账+断言台账 / 铁律版 / LEARNINGS）；`slots.reading_manifest` 未读满 → `G1-reading_manifest` 阻断。废止「自画像最新 2~3 个月」抽样口径。
  - **年度词解读必填**：`annual_word_note` ≥20 字 → `G1-annual_word_note`；封面渲染。
  - **印章改年度词**：`seal_text` 固定 2 行×2 字（年度词+符号，⛔年份中文数字）→ `G1-seal`。
  - **真对话数据源修复**：Antigravity transcript 改按 `type==USER_INPUT & source==USER_EXPLICIT` 解析（旧实现误用 `role=user` → 永远 0 条）；补齐 WorkBuddy / Qoder Desktop / Qoder CN 三端原生会话扫描；新增 `local_sessions_fingerprint.source`（native_transcript｜syslog_summary_fallback），回落时模板自动改 P.03 标题，不得冒充真实对话。
  - **工具端 = agent harness**：/Applications 改 harness 目录台账（15 款，修 5 漏 5 错）；AI 浏览器单列 `installed_ai_browsers`；`retired_harnesses` = 系统日志工具字段出现过但本机已无对应 harness（7 个；不再手写退役名单）；`未标注` 不进搭档榜与趋势 top5。
  - **星图 BUG 修复**：番茄解析键补 `fm.get("tomato")`（日记 YAML 实际键；旧代码只读 tomato_count/pomodoro）→ 全年 4052.5 恢复。
  - **翻牌吐槽入规范**：新增 `references/roast-craft-guide.md`（一牌一锚 / 从口头禅回到人 / 冷幽默白描）+ `G6-roast`（前 8 标签每条 ≥16 字）。
  - **重要时刻定标准**：slots-schema 新增 §重要时刻标准（对外发生 / 代表身份变化 / 可回指档案）+ `G7-milestones`（固定 4 个、每个 evidence+external、≥2 external=true）。
  - **称呼读系统档**：extract 新增 `user_profile.salutation`（读 core-user「称呼：」行）；`user_salutation` 必须取自该字段 → `G1-salutation`。
  - **署名写实**：`letter.signature` 必须写具体宿主端名，⛔占位符「你的 AI 搭档」→ `G1-signature`。
  - **模板**：封面新增年度词解读段；P.02 caption 改 harness 口径并展示浏览器/曾用；`top_tool_names` 过滤「未标注」。
  - 编译门禁 5→7 道；自测夹具扩（4/4 绿）；抽取器自测 7/7 绿；旧版 slots 被新门禁阻断 11 条（实测）。

## v1.1.2（2026-12-23）

- **Phase 3 验收片段去单平台假设**（`platform_compat.py` 检查⑩ 判红 2 项后修）：原片段把校验用的
  JS 临时文件写死 `/tmp/yearring_check.js` 并用 `command -v node` 探测——Windows 端无 `/tmp`
  且该 shell 链不适用。改为 `tempfile.gettempdir()` ＋ `shutil.which("node")` 双端探测，
  校验后 `unlink(missing_ok=True)`；无 node 时显式打印 `skipped(本机无node)`，⛔静默当通过。
- **验证**：`grep -c "/tmp/" SKILL.md` = 0；`platform_compat.py` 检查⑩ 复跑待绿。

## v1.1.1（2026-12-23）

- **去作者侧目录名**（发布内容门禁 `personal_path_new_file` 判红后定性根治，⛔走白名单豁免）：
  `scripts/extract_annual.py` 的记忆中心回落原为硬编码 `home / "[记忆共享中心]"`——那只是"作者机恰好
  这么叫"，不是判据。改为结构指纹探测 `_find_memory_root()`：扫描 home 下含
  `情境层/动态状态快照.md`（L4 件·各端同名）的目录。本机实测仍解析到真实记忆中心，
  行为不变而发布面不再带作者目录名；docstring 示例同步改 `[记忆共享中心]`。
- **验证**：`--self-test` SELFTEST OK(7/7)；`_find_memory_root(Path.home())` 实跑命中记忆中心。

## v1.1.0（2026-12-23）

- **中文名定为「年轮」**（皮叔令「yearring 是英文名，中文名是不是年轮了，如果不是就改」）：
  本 Skill 内部本就以此词为年度词缺省值（`compile_report.py` 的 `annual_word or "年轮"`）与
  印章文案（`template_v4.html` 的 `seal-stamp`、「24 小时人机作息年轮」），画面词与本体同源，
  不是另起隐喻。
- **锁步范围＝只改中文名声明位，⛔动触发词**：`SKILL.md` description 首词、
  `技能配置/SKILL名册.md` 中文名列、本 CHANGELOG 标题、设计哲学 `INDEX.md`（summary/定位/tags）、
  `01-yearring设计通用规范.md` summary 共 7 处；「布洛陀年度总结」等**触发词与裸词表原样保留**
  （那是用户嘴里说的话，不是本件的显示名）。全档案 `年度总结` 命中 20 个文件，逐件判过后
  只动上述声明位——⛔全局替换（铁律-020：改匹配先 dry-run 看命中范围）。
- **验证**：`grep -c 年轮` 源侧 SKILL.md=2／名册=1／设计哲学 INDEX=3；Skill 注册表已读到新
  description（运行态生效，非仅文件级）。

## v1.0.1（2026-12-23）

- **触发词收「布洛陀」前缀（消歧裁定）**：裸词 `年度总结/年终总结/年度报告/年终报告/年鉴/年度回顾/年终信/盘点这一年` 与年报 PPT、kami 长文、guizang PPT、周报月报共用词面，易误接管 → 主触发词全部改为 `布洛陀` 前缀形态（`yearring` 英文 id 保留，本身无歧义）。
- **裸词降级为确认态**：命中裸词不再自动进 Phase 1 全链实算，先确认是否指本 Skill；新增判据见 SKILL.md §1.1「裸词消歧」行。
- **同步四处**：SKILL.md（description / §1.1 触发词表 / §防误·语义不变性声明）、`技能配置/SKILL名册.md` 触发口令保留项列、`技能配置/skill-lookup/aliases.cn.md` 触发词列、`tests/trigger-positive.md`（12 例改写）与 `tests/trigger-negative.md`（8→9 例，补裸词负例）。
- **验证**：`rg -l "aliases\.cn"` 全档案零命中 → 别名表无机械消费者，加粗标注安全；`skill_name_registry_check.py` 改后复跑结果见当日系统日志。

## v1.0.0（2026-12-23）

- **首发建项**：将经实盘多轮打磨验证的布洛陀年度交互年鉴（v4.3 典藏版）封装为 100% 通用、脱敏、可复刻的独立 Skill `yearring`（中文现行名：**年度总结**）。
- **离线数据引擎**：交付 `scripts/extract_annual.py`（Python 标准库零依赖、多年度参数化、优雅降级空源、内置 7/7 合成夹具 `--self-test`）。
- **冻结典藏模板**：交付 `assets/template_v4.html` + 离线 `assets/echarts.min.js`（Look 90/8/2 单次暖棉纸转深炭黑、梅紫×暖芥末金无黑边双色阶、衬线字库、11 屏单屏一意、3D 翻牌、双轨标尺矩阵、3 步睡眠星图、AI 推荐校准台与落印封存）。
- **物理质量门禁**：交付 `scripts/compile_report.py`（内置 G1 槽位完整 / G2 隐性三思维反套版 / G3 零破折号零感叹号 / G4 零占位符零 FFFD / G5 隐私防泄漏 5 道硬闸及 4/4 正负例 `--self-test`）。
- **写信方法论沉淀**：交付 `references/letter-craft-guide.md` 与 `references/slots-schema.md`，固化“实证人格底色优先、三大思维化入字里行间、零 AI 味机械质检”的岁末长信法则。
