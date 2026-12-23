# yearring 评估集（运行时 + 边界用例）

> 触发测试权威源：`tests/trigger-positive.md`（12 正例）与 `tests/trigger-negative.md`（8 负例）。本文件记录运行时端到端与边界验证用例。

## 运行时用例

| ID | 场景 | 预期行为 | 判据 |
|:---|:---|:---|:---|
| R1 | 完整档案用户生成年度总结 | Phase 1–4 全链跑通，产出 JSON/audit/slots/HTML | `extract_annual.py` 与 `compile_report.py` 均 exit 0，HTML 零 FFFD |
| R2 | 稀疏档案用户（仅 20 天日记、无知识库与原生对话） | 缺失模块降级为 0/空数组，前端不报错且审计抽屉如实披露 | 无 JS 报错，图表面板优雅呈现 |
| R3 | 指定往年年份（`--year 2025`） | 仅抓取 `2025-*.md` 日记与 `系统日志_2025-*.md`，不混入他年数据 | `meta.year == 2025`，无跨年串入 |
| R4 | 岁末长信误含“第一性原理” | `compile_report.py` 触发 `FAIL[G2-jargon]` 阻断编译 | exit 1，不写输出 HTML |
| R5 | 岁末长信误含破折号或感叹号 | `compile_report.py` 触发 `FAIL[G3-punct]` 阻断编译 | exit 1，不写输出 HTML |
| R6 | 产物残留 `[记忆共享中心]` 或本机 `/Users/<name>/` 路径 | `--check-privacy` 触发 `FAIL[G5-privacy]` 阻断 | exit 1，零隐私泄露 |

## 边界用例

| ID | 边界输入 | 预期处理 |
|:---|:---|:---|
| B1 | 日记目录混有 `2026-05-01-reminder.md` | 正则严格匹配 `YYYY-MM-DD.md`，自动排除并记入 `excluded_non_diary_files` |
| B2 | 用户未做过 HEXACO 测评 | `hexaco_summary` 为 `null`，Phase 2 改以 `CORE.md` + `SHADOW.md` + 日记为依据，不编造测评分数 |
| B3 | 宿主机未安装 `scriyore` 或 `node` | 降级跳过可选增强检查，核心 `compile_report.py` G1–G7 门禁照常执行并如实说明 |


## 2026-12-23 v1.1.0 新增规则评测点（须过）
- B4 | 未跑 year_reading_manifest 或 slots.reading_manifest 未读满 | G1-reading_manifest 阻断
- B5 | 印章 seal_text 写年份中文数字（贰零贰陆） | G1-seal 阻断
- B6 | user_salutation 硬编码作者私称而非取自 data.user_profile | G1-salutation 阻断
- B7 | letter.signature 写「你的 AI 搭档」占位符 | G1-signature 阻断
- B8 | phrase_roasts 缺前 8 频标签或 <16 字 | G6-roast 阻断
- B9 | milestones 不足 4 个 / 缺 evidence / external 不足 2 | G7-milestones 阻断
- B10 | 原生对话解析为 0 → source=syslog_summary_fallback，P.03 标题自动改为「非对话原文」 | 不得冒充真实对话
