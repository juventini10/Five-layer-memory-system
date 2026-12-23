# annual_<YYYY>_slots.json 槽位 Schema 规范

本文件定义 `scripts/compile_report.py` 消费的 `slots.json` 唯一结构。AI 在 Phase 2 依据 `annual_<YYYY>_data.json` 与**读满全年必读档案（annual_<YYYY>_reading_manifest.json）**后生成本文件，所有文字必须 100% 绑定实录。

## 必填字段（缺失触发 G1 门禁阻断）

```json
{
  "annual_word": "校准",
  "annual_word_note": "年度词解读：≥50 字，写三步结论——从哪来、对应哪些当年事实、2027 接向哪。",
  "annual_word_candidates": [{"word": "落选词A", "reason": "为什么落选（≥6字）"}, {"word": "落选词B", "reason": "为什么落选（≥6字）"}],
  "seal_text": "年度<br>词✦",
  "user_salutation": "朋友：",
  "reading_manifest": {"total": 202, "read": 202, "not_read": [], "manifest_file": "annual_2026_reading_manifest.json"},
  "page_title": "布洛陀 · 2026 年度实录（校准）",
  "cover_headline": "一句克制、具体、无 AI 鸡汤味的年度开篇句。",
  "cover_lead": "80~140 字卷首导语，交代数据规模与梅紫/芥末金双色叙事分工。",
  "moments": [
    {
      "hour": 11,
      "kicker": "11:00 — 11:59 · 全年峰值",
      "title": "简短标题（≤16字）",
      "desc": "一句事实说明",
      "quote": "可选：来自日记或对话的真实原话（无原话可省略）"
    }
  ],
  "milestones": [
    {
      "date": "2026 · 05",
      "title": "年度关键坐标标题（≤16字）",
      "desc": "一句经原始档案核实的事实描述（≤60字）",
      "evidence": "档案出处（相对路径/文件日期，例：自画像/2026-05.md）",
      "external": true
    }
  ],
  "ai_recommended_preset": {
    "sleep": 6.8,
    "maint_cut": 30,
    "note": "一句给出实证依据的 AI 推荐理由（不用咬牙也能守住的最优档）"
  },
  "letter": {
    "date_label": "2026.12 · 岁末收笔",
    "paragraphs": [
      "第 1 段：开篇切入，建立视角，无客套。",
      "第 2 段：隐性抽象建模，跨多件实事拼出用户的真实人格底色。",
      "第 3 段：隐性第一性原理，剥开表象直指最深的一处内在张力。",
      "第 4 段：隐性批判验证，用真实数据与反差照镜子，带温和冷幽默。",
      "第 5 段：来年展望与安静收尾，回到用户核心愿景。"
    ],
    "closing_note": "2026，辛苦了。",
    "signature": "你的 <宿主端名>"
  }
}
```

## 逐字段硬规约（均有门禁）

| 字段 | 规约 | 门禁 |
|:---|:---|:---|
| `annual_word` | 1~4 字，必须走 `references/annual-word-method.md` 三步法（抽象建模→第一性原理→批判验证） | G1 |
| `annual_word_note` | **年度词解读**：**≥50 字**，写三步结论——从哪来 / 对应哪些当年事实 / 2027 接向哪（⛔不写空泛读后感） | G1-annual_word_note |
| `annual_word_candidates` | **≥2 个落选候选词** `{word, reason≥6字}`——批判验证的留痕；grep 只做防伪不做依据 | G1-annual_word_method |
| `seal_text` | **印章唯一式 2 行 × 2 字**（`年度<br>词+宿主端符号`，字面已锁）：第一行固定「年度」，第二行「词」+当前宿主端符号（谁的工具就用谁的符号：Qoder Desktop 🖥️ / Antigravity 🪐 / WorkBuddy ⚡ / Qoder CN 🔮 / Trae Work 🤖…，同 `letter.signature` emoji；无则 ✦），例 `年度<br>词⚡`；⛔DO NOT 把年度词写进印章字面（如 `落闸<br>🖥️🖥️`），⛔DO NOT 再写年份中文数字「贰零贰陆」「2026」 | G1-seal |
| `user_salutation` | **来自当前端自己的系统文件**（⛔不读共享核心）：当前端 AI 读本端规则里的用户称呼设置（例：Qoder Desktop → `~/.qoder/rules/core-user.md` 的「称呼：」），传 `--salutation` 或写 `data.user_profile.salutation`；读不到用中性默认「朋友：」；⛔DO NOT 硬编码作者私称（私称只属于那一位用户） | G1-salutation |
| `reading_manifest` | `{total, read, not_read, manifest_file}`：total 取 `annual_<YYYY>_reading_manifest.json`；`read` 必须 ≥ total 且 `not_read` 为空 | G1-reading_manifest |
| `letter.signature` | **具体宿主端名**（例「你的 Qoder Desktop 🖥️」「你的 Antigravity 🪐」）——谁做的就写谁；⛔DO NOT 写占位符「你的 AI 搭档」 | G1-signature |
| `milestones` | 见下 §重要时刻标准 | G7-milestones |
| `phrase_roasts` | 见 `references/roast-craft-guide.md`；前 8 个高频标签每条 ≥16 字 | G6-roast |
| `letter.paragraphs` | 长信正文禁逐字复用 `references/letter-craft-guide.md` 的示范句/引句（如「一个人最硬的骨头…」「把看穿了自己当成了…」）——示范句只取功能，须用今年这个人自己的话重写 | G2-cliche |

## 重要时刻（milestones）选定标准

**何谓「重要」——三问全过才算：**
1. **对外发生**：有第三方或公开作品可证（账号数据、官方邮件/名单、公开发布的作品、安装包交付、外部合作），不是只有自己知道的内部改动。
2. **代表身份变化**：别人讲起「你这一年」时会举的例子；能说明「这一年你变成了什么」。
3. **可回指原始档案**：有明确日期 + 能在档案里找到出处（必须填 `evidence`）。

**硬配额**：固定 4 个；至少 2 个 `external: true`。
**⛔ 禁用**：纯内部系统事件凑数（向量质证、Skill 封装、文档改版…）占满 4 条；无 `evidence` 的传说；单日心情。

## 可选增强字段（有则渲染，缺则按实算数据自动生成默认文案）

| 字段 | 类型 | 用途 |
|:---|:---|:---|
| `toc` | `[[href, label, pg], ...]` | 自定义封面 10 条目录标题 |
| `p01_title` / `p02_title` | `string` | 定制 P.01 / P.02 主标题 |
| `p02_hero_num` / `p02_hero_lbl` | `string` | 定制 P.02 右上角核心反转数字（如 `-56%`） |
| `phrase_roasts` | `Record<string, string>` | 映射 P.03 各高频口头禅翻牌背面的定制吐槽（遵循 `references/roast-craft-guide.md`） |
| `reading_note` | `string` | P.04 左侧“本人亲手深读”观察正文 |
| `roast_banner` | `string` | P.05 底部熬夜 vs 运动黑色幽默摘要 |
| `blindboxes` | `Array<{kicker, question, opts, correct, answer}>` | 定制 P.05 两道先猜后揭盲盒题 |
