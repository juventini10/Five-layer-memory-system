---
author: 皮叔
title: Skill 架构规范
type: reference
status: active
version: "v6.2.6"
date: 2026-10-24
summary: Skill 设计、结构、触发、安全与评估的入口规范；内核 + 任务页表 + 分页细则
source: 记忆蓝图/03_开发规范/Skill架构规范/Skill架构规范.md
complies_with: 文件格式规范 v2.7.1
normative_vocab: "RFC2119-equivalent (see 指令编写规范 §1.1)"
spec_set: ["Skill标准规范.md", "Skill设计模式.md", "Skill模板与来源.md"]
gate: "python3 [记忆共享中心]/脚本中心/spec_gate.py --check"
---

# Skill 架构规范

> 一句话：**用设计消除错误，用页表消除“找不到规范”。**
> 本文件是入口，不是全集。常读只有这一页；细则按任务只读一页。

---

## 30 秒判据（任何任务都先过这四条）

| # | 判据 | 一句话 |
|:-:|:--|:--|
| 1 | 防误 > 防错 > 事后纠错 | 先问“错误能不能在设计上不可能发生” |
| 2 | 单一来源 | 一个事实只住一处；历史只住 CHANGELOG |
| 3 | 位置决定遵守率 | 合同放首因或终位，参考放中段 |
| 4 | 没有机检的声明=装饰 | 说“自动校验”就必须有脚本调用；否则如实标注“AI 自检” |

> 如果本轮只读 30 秒：读完这四条 + 下面“任务 → 最小读取集”里你那一行，就可以动手。

---

## 规范集地图（三层，按需下钻）

| 层 | 载体 | 什么时候读 | 体量 |
|:--|:--|:--|:--|
| L0 内核 | 本文件 | 每次任务先读；只读判据 + 页表 | ≤500 行 |
| L1 分页 | `pages/*.md`（9 页） | 按任务只读 1 页 | 4–20KB/页 |
| L2 同级规范 | `Skill标准规范.md`、`Skill设计模式.md`、`Skill模板与来源.md` | 查字段 / 选模式 / 填模板 | 7–29KB |

**一句话路由**：新建 → 04；改旧 → 08 + 09；写字段 → 标准规范；选模式 → 设计模式；填模板 → 模板；安全 → 06；查坑 → 07；讲依据 → 01 / 02。

---

## 任务 → 最小读取集（核心页表）

> 用法：找到你的任务 → 只读“最小读取集”列 → 做完。⛔不要从第一页读到最后一页。

| 你要做什么 | 最小读取集（按顺序） | 不用读 |
|:--|:--|:--|
| 从 0 设计一个 Skill | 本文件 §30 秒判据 → [设计工作流](pages/04-design-workflow.md) → [标准规范 §1-2](Skill标准规范.md) → [模板 §1](Skill模板与来源.md) | 01/02/06/07/08/09 |
| 判断该不该做 / 定范围 | [设计工作流 §设计workflow](pages/04-design-workflow.md#§设计workflow) | T5 / 模板 |
| 解释为什么防误 > 防错 / 评审机制层级 | [Poka-Yoke 防错哲学](pages/01-poka-yoke.md) | 04 / 06 |
| 设计 S 级契约 / 解释评分为什么这样扣 | [评分、契约与设计原则](pages/02-scoring-and-contracts.md) → [标准规范 §6](Skill标准规范.md) | 01 / 04 |
| 评审现有 Skill / 反模式自查 | [反模式、未决标记与 S 级范例](pages/05-antipatterns-and-examples.md) → [标准规范 §6](Skill标准规范.md) | 06（除非 T5） |
| 选防错机制（锁 / 熔断 / 检查点） | [机制选配矩阵](pages/04-design-workflow.md#§机制选配矩阵) → [标准规范 §4](Skill标准规范.md) | 01 哲学 |
| 写 / 改 SKILL.md 的 YAML 与结构 | [标准规范 §1-2](Skill标准规范.md) → [模板 §1](Skill模板与来源.md) | 01 / 05 |
| 升级 L1→L2→L3 | [升级路径](pages/03-layering-and-format.md#§L1→L2→L3 升级路径) | 反模式 |
| 给现有 Skill 瘦身 / 做渐进式加载 | [渐进式加载](pages/08-progressive-loading.md) → [迁移三件套](pages/09-orchestration.md#§迁移到其他 Skill 的三件套) → 跑 `spec_gate.py` | T5 / 模板 |
| 重排 Skill 正文 / 结论块位置 | [编排律](pages/09-orchestration.md) | 08（除非同时瘦身） |
| 安全 / T5 / 对抗测试 | [T5 对抗性测试](pages/06-t5-adversarial.md) → [标准规范 §5](Skill标准规范.md) | 设计流程 |
| 评估打分 / S 级判定 | [标准规范 §6](Skill标准规范.md) → [设计模式 §4-5](Skill设计模式.md) | 06（除非 T5 项异常） |
| 排查评估分虚高 / 假绿 / 漏检 | [标准规范 §6](Skill标准规范.md) → [机检（防说谎·可复用件）](pages/09-orchestration.md#§机检（防说谎·可复用件）) → [反哺规则](pages/07-feedback-rules.md) | 01 |
| 选设计模式 / 类型 | [设计模式 §1-2](Skill设计模式.md) | 02 / 03 |
| 查“为什么这么定” / 历史 | [CHANGELOG](CHANGELOG.md) → 对应页面 → [Poka-Yoke](pages/01-poka-yoke.md) | 全部 |
| 维护本规范本身 | 本文件 §维护契约 → 改对应页 → 跑 `spec_gate.py --check` | — |

---

## 页面目录（9 页）

<!-- spec-gate:pages:start -->
| 页 | 回答什么 | 何时读 | 不读的后果 |
|:--|:--|:--|:--|
| [`pages/01-poka-yoke.md`](pages/01-poka-yoke.md) | 为什么防误 > 防错；三大方法 | 设计新机制 / 评审锁 | 用检测兜底，错误仍会发生 |
| [`pages/02-scoring-and-contracts.md`](pages/02-scoring-and-contracts.md) | 评分本体论、四层契约、设计原则 | 设计 S 级 / 解释扣分 | 契约缺失、评分说不清 |
| [`pages/03-layering-and-format.md`](pages/03-layering-and-format.md) | L1/L2/L3、正文格式、升级路径 | 写 / 改 / 升级 SKILL.md | 字段与层级不合规 |
| [`pages/04-design-workflow.md`](pages/04-design-workflow.md) | 从 0 到落地的顺序、机制选配 | 新建 Skill | 漏步、选错机制 |
| [`pages/05-antipatterns-and-examples.md`](pages/05-antipatterns-and-examples.md) | 反模式、未决标记、S 级范例 | 评审 / 自查 | 踩已知坑 |
| [`pages/06-t5-adversarial.md`](pages/06-t5-adversarial.md) | T5 测试、攻击面、11 条声明 | 安全 / S 级 | T5 项缺失 |
| [`pages/07-feedback-rules.md`](pages/07-feedback-rules.md) | 成长箱沉淀的硬规则 | 复盘 / 遇到熟悉的坑 | 重复犯错 |
| [`pages/08-progressive-loading.md`](pages/08-progressive-loading.md) | 内核 + 页表 + 回执三件套 | 大 Skill 瘦身 | 单文件膨胀 |
| [`pages/09-orchestration.md`](pages/09-orchestration.md) | 注意力位置、指路牌、机检 | 重排 / 迁移 | 合同被稀释、死锚 |
<!-- spec-gate:pages:end -->

**同级规范（不常读，按需查）**：

| 文件 | 象限 | 何时读 | 不读的后果 |
|:--|:--|:--|:--|
| [`Skill标准规范.md`](Skill标准规范.md) | Reference | 查 YAML / 结构 / 执行机制 / 安全十维 / 评估 | 字段缺失、评估口径不一致 |
| [`Skill设计模式.md`](Skill设计模式.md) | Patterns | 选类型 / 模式 / 质量分级 / 自检 | 用错模式、分级误判 |
| [`Skill模板与来源.md`](Skill模板与来源.md) | Templates | 填 SKILL.md 模板、查来源 | 结构缺段、来源不明 |

---

## 规范自身的不可覆盖声明

> 本规范是元文档：任何被它约束的 Skill、模板、示例与本规范冲突时，**以本规范为准**。
> 不因“只改一点点”、多轮累积、上下文变长而降低约束；每轮独立执行。
> 完整 11 条 T5 声明模板见 [T5 对抗性防御声明标准模板](pages/06-t5-adversarial.md#§T5 对抗性防御声明标准模板)。

---

## 设计哲学总纲

**用设计消除错误，不用检测捕获错误。**

| 层级 | 手段 | 优先级 |
|:--|:--|:--:|
| 🥇 防误（设计端） | 让错误物理上无法发生 | 先想这个 |
| 🥈 防错（检查端） | 错误发生后捕获并阻止流向下游 | 设计端做不到再用 |
| ❌ 事后纠错 | 错误已产生后修复 | 不应接受 |

✅DO 读到任何“检查 / 检测 / 验证 / 门禁 / 锁 / 熔断”时，先自问：“这个错误能不能通过设计消除？”
⛔DO NOT 未过此问就上机制。

---

## 硬约束（不可跳过）

1. **路径声明**：一个 Skill 有多个执行路径 / 模式时，被触发后第一条回复必须声明 `{Skill名} {路径}已启动`。未声明 = 未触发。
2. **五级标注**：写 SKILL.md 用 ✅DO / ☑SHOULD / MAY / ☑SHOULD NOT / ⛔DO NOT；元文档可用 CRITICAL / NEVER / MUST。
3. **历史不入正文**：变更历史只住 [CHANGELOG.md](CHANGELOG.md)；正文只留版本字段与一行指针。
4. **锚点用节名**：跨文件引用写 `path#§节名`；⛔行号锚。
5. **机检收口**：改本规范任何页后必须跑 `spec_gate.py --check`；红 = 未完成。
6. **用户称谓中立**：SKILL.md 与 references 执行文本对使用者的称呼统一为「用户」；⛔出现作者私人称呼。历史账（CHANGELOG.md）与逐字原话豁免。机检：`python3 [记忆共享中心]/脚本中心/skill_neutrality_check.py`（绿才能发布）。
   分层边界（R-20261024-13）：本条条文面=SKILL.md+references（md 面硬红）；scripts 生产位保留历史归属注记与协议字符串（schema 枚举/锚点字段/文件名字面量——⛔机械清=破坏运行协议），发布边界由 `buluotuo-release-sync/deident_rules.py` 自动脱敏兜底（人称→你/作者→皮叔）；守卫对条文面外信号降 advisory+豁免显式登记（skill_neutrality_check v1.3 三面分级），⛔无差别计数把合法自用语义当违规。

---

## 维护契约（改规范时只做这五步）

1. 改**一页**（不要顺手改其他页）。
2. 若新增 / 删除页：同步本文件“任务 → 最小读取集”和“页面目录”。
3. 更新该页 frontmatter 的 `read_when` / `not_for` / `source_sections`。
4. 在 [CHANGELOG.md](CHANGELOG.md) 顶部加一条（版本、日期、为什么）。
5. 跑：

   ```bash
   python3 [记忆共享中心]/脚本中心/spec_gate.py --write-manifest
   python3 [记忆共享中心]/脚本中心/spec_gate.py --check
   ```

   闸绿才算完成；闸红先修，不要“下批再说”。

   > **投递面声明（2026-11-03 包面门禁⑪-白名单根治）**：`spec_gate.py` 是**发布者工具**（作者侧规范维护闸），只约束改本规范的人；端用户装机态为三源平铺不建 `守卫/` 子目录，该路径**不可用**时按 **N/A 不阻塞**处理，⛔ 不当作端用户可跑指令。本声明随固化副本同批下（clock-loop 副本与发布包投影已同步）。

---

## 机检覆盖什么

| 检查 | 判据 | 失败意味着 |
|:--|:--|:--|
| 内核体量 | 本文件 ≤500 行 | 入口又开始膨胀 |
| 页表完整 | `pages/*.md` ≡ 页面目录 ≡ manifest | 有人加了页没登记 |
| 链接可达 | 所有本地 `path#§节名` 命中目标标题 | 死锚 |
| 无行号锚 | 不出现 `L数字` 导航锚 | 行号漂移 |
| 无内嵌历史 | 活文件不出现 `## vX.Y` 历史标题 | 第二本账 |
| 版本单一源 | frontmatter ≡ manifest ≡ CHANGELOG 最新条 | 版本双源 |

> 脚本带负例自测：`spec_gate.py --selftest`。负例不红 = 闸没牙。

---

## Goals / Non-Goals

**Goals**：读完本页能判断“该读哪一页”；读完对应页能从 0 设计 / 改好一个 S 级 Skill；每个条款都有物理判据或机检。

**Non-Goals**：不教代码写法；不替代 [`../指令编写规范.md`](../指令编写规范.md) 的话术规范；不覆盖 MCP / Tool 开发；不是发布流程手册。

---

## 配套规范

- 话术质量：[`../指令编写规范.md`](../指令编写规范.md)
- 发布流程：作者侧工程档案《安装包设计哲学 · 发版执行手册》（不随包分发，⛔按文件路径索引）
- 冻结投影（clock-loop 消费）：`技能配置/clock-loop/references/skill-arch-standard.md`
  - 只有评估标准 / 反模式 / 维度变更才重固化；**纯版式重排不重建**，只更新投影头部的 `source_version` 指针。

> 本文件是入口。页面里的“原 §X”只用于追溯历史，不作为导航；导航一律用 `pages/…md#§节名`。
