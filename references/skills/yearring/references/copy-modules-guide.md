# 文案模块规范（copy-modules-guide）

> 2026-12-23 立 · 你令：「卷首语、判词、翻牌这些模块，是不是也要照这个思路定一套规范，别又冒出 AI 黑话？」
> 通则：**每一项对外文案 = 人话 + 一条当年事实 + 一个可被认领的判断**。⛔ AI 黑话（`G1-plain` 全文案扫描）｜⛔ 复用心法/骨架示范句（`G2-cliche` / `G8-originality`）｜⛔ 数字堆砌代替表达。

## 1. 卷首语（`cover_headline` + `cover_lead`）

- **headline**：12~48 字，一句话。从一个具体点开（今年一个数字 / 一件小事 / 一个反差 / 一个问句）；⛔ 万能总结句（「这一年你很努力」）；⛔ 罗列 ≥3 个数字；必须呼应年度词（`G1-annual_word_link`）；⛔ AI 黑话。
- **cover_lead**：60~200 字。交代数据规模（日记 / 睡眠 / 对话 / 日志）与叙事分工（梅紫写什么、芥末金写什么）；可留一句悬念；⛔ 陈词与滥情。
- 自检：把 headline 念给不知道你系统的人听，他能复述「你这一年怎么了」吗？

## 2. 判词（长信里的「我认识的 <YYYY> 的你」）

- **第一人称明确说出**（`G1-letter_verdict` 机械阻断）：长信正文必须出现「我认识的 <YYYY> 的你」。
- ≤80 字；必须带**矛盾或代价**（硬处与软处同源）；⛔ 单面褒辞（坚持 / 努力 / 优秀）。
- 由 ≥3 件跨月事实托住（见 `letter-craft-guide.md` §七）；落点是「你是谁」，不是「你该做什么」。
- 推荐句式：「我认识的 <YYYY> 的你，是……；……，却……」。

## 3. 翻牌（`phrase_roasts`）

- **一牌一锚**：每条挂一件当年实事（日期 / 数字 / 事件），≥16 字（`G6-roast` 阻断）；从口头禅回到「他为什么总说这句」；白描冷幽默；⛔ 只复述次数 + 抖机灵；⛔ AI 黑话（`G1-plain` 扫描）。
- 细则见 `roast-craft-guide.md`。

## 4. 其余文案（同一条底线）

| 模块 | 要求 |
|:--|:--|
| `moments` | kicker 带时段与功能（峰值 / 开场 / 回尾）；title ≤16 字；desc 一句事实 + 一个数字；quote 只引档案原话 |
| `milestones` | 按 `slots-schema.md` §重要时刻标准（`G7-milestones`） |
| `blindboxes` | 两题；答案必须给实测数字；选项口语 |
| `reading_note` / `roast_banner` / `ai_recommended_preset.note` | 一句事实 + 一句人话判断；⛔ 黑话、⛔ 空泛 |

## 5. 机械闸清单

- `G1-plain`：`AI_JARGON_WORDS` 现行词表扫**全文案字段**（annual_word/note、cover、page_title、moments、milestones、phrase_roasts、reading_note、roast_banner、blindboxes、ai note、letter、signature）
- `G1-copy_modules`：moments title≤16 且 desc 含数字；blindboxes 恰 2 题且答案含实测数字、选项/正确答案合法；reading_note / roast_banner ≥15 字且含数字；ai note ≥10 字
- `G1-annual_word_link`（年度词 ≥2 次 + 封面呼应）｜`G1-letter_verdict`（判词句必在）｜`G2-cliche` / `G8-originality`（长信示范句/8-gram）｜`G6-roast`｜`G7-milestones`
