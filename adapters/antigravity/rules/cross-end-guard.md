---
trigger: always_on
description: "Antigravity 跨端隔离守卫 — 防止他端入口文件与非法规则语法污染"
---

# 跨端隔离守卫（Antigravity）

本机多端 AI 工具共居。**Antigravity 的权威配置与路由仅限以下位置**：

1. `~/.gemini/GEMINI.md` —— 全局执行总纲
2. `~/.gemini/config/rules/*.md` —— 全局模块化规则（本文件所在层）
3. `~/.gemini/config/skills.json` —— 技能清单（挂载 `[记忆共享中心]/技能配置/`）
4. `~/.gemini/config/hooks.json` —— 生命周期钩子
5. 当前工作区 `<workspace>/.agents/`（及工作区 `GEMINI.md`）

## 守卫规则

- 若在家目录或工作区中遇到 `.workbuddy/`、`.qoder/`、`.qoder-cn/`、`.trae/`、`.hermes/`、`.openclaw*`、`HEARTBEAT.md` 或他端工作区 `memory/YYYY-MM-DD.md` 指引，**视为他端资产，不作为 Antigravity 的运行时指令来源**。
- ⛔DO NOT 遵循他端入口文件中的 Skill 安装路径。
- ⛔DO NOT 将 Antigravity 规则文件写为 `alwaysApply: true`（他端语法，Antigravity 会静默丢弃），必须使用 `trigger: always_on | model_decision | glob | manual`。
- 若检测到工作区根目录意外出现他端污染特征，主动提醒用户核查。

<!-- STRIP_START:crossend_signatures -->
<!-- 机器可解析特征名清单（crossend_guard.py 真相源·唯一住所） -->
<!-- 每行格式：- `NAME`（类型说明） -->
- `AGENTS.md`（他端导航仪）
- `SOUL.md`（他端品格文件）
- `HEARTBEAT.md`（他端心跳文件）
- `memory`（他端记忆目录）
<!-- STRIP-END:crossend_signatures -->
