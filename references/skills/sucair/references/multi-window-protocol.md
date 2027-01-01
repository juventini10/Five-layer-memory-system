---
name: multi-window-protocol
description: 素裁大书多窗口/子代理执行附则与内容质量 A 线契约（flow-read C3/Step4 物理拦截配套）
version: v1.0.0
normative_vocab: "RFC2119-equivalent (see 指令编写规范 §1.1)"
---

# 多窗口/子代理执行附则（A 线）

> 装载时机：单书源文本 >10 万字、需切窗口或派子代理并行时，与 `references/flow-read.md` 同轮加载。
> 根因：v4.20.6 执行本体只规定单线程 Step1-4，未规定窗口切分与子代理写入权限；多窗口执行时质量约束散落在对话提示词中，无法继承、不可审计，导致同类偏差反复发生。

## 一、权限分界（硬约束）

| 角色 | 允许 | 禁止 |
|:---|:---|:---|
| 子代理 | 读窗口源文本、出草案 JSON | 写知识池、领 #Z 号、改 INDEX、改台账 |
| 主代理 | 解析草案、引文回源、去重、领号、builder 落库、机检、INDEX、台账、日志 | 把未回源草案直接落库 |

窗口必须携带：源文本绝对路径、页码/段锚范围、该窗口对应 `--corpus` 可回源语料。禁止子代理凭记忆写引文。

## 二、A 线七项（C3 与 Step4 物理拦截判据）

**规则唯一真源＝`references/a-gate-rules.md`**（总触发条件、A0 前置、六条总拒机规则、A1—A7 逐项拒机口径、FAIL 输出契约、自验契约）。本件不复写判据细节，⛔不另立第二本账。

命令：`python3 scripts/card_quality_gate.py --dir <书夹> --corpus <源文本文件或目录>`。

## 三、受控高频标签（全池 top80 实跑核定）

每卡从下表取 ≥1 个词，保留原有专名标签不删。目标复用率 ≥20%。

统一战线 / 组织 / 政策 / 谈判 / 调查 / 证据 / 教育 / 群众 / 决策 / 底线 / 时机 / 立场 / 批评 / 监督 / 执行 / 动员 / 分析 / 宣传 / 条件 / 比例 / 典型 / 判断 / 文风 / 政权 / 知识分子 / 官僚主义 / 独立自主 / 策略 / 准备 / 斗争 / 团结 / 转化

## 四、去重凭证（读书主线补齐蓝图卡 B2 同款）

多窗口写卡前，主代理对每批草案跑 `scripts/dedup_recall.py` 并落盘 `<书夹>/.dedup_evidence.json`，含 `batch` / `time` / `checked` / `ADD` / `MERGE` / `SKIP` / `CONFLICT` 计数与逐卡决策；未落凭证或某窗口缺决策=Step4 判未完成。⛔子代理报「已去重」不算凭证。

## 五、领取号与落库顺序（防并发撞号）

1. 主代理按最终 ADD 数一次性 `assign_kb_no.py --allocate N`
2. 逐卡 `build_card_frontmatter(...)` + `validate_card_full(fm, body)` + `dump_frontmatter(...)`
3. 写盘后 `card_quality_gate.py`（A1—A7 全绿）
4. 更新 INDEX → `assign_kb_no.py --sync` → ledger/台账 → 系统日志

⛔两窗口各自扫 max+1 领号，⛔子代理直写卡片文件。
