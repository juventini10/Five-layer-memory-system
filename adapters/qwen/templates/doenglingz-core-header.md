---
description: "童灵 K2 恒驻核 — 数字分身装载（常驻注入·K2 core_slice+L6·Qwen Work 端）"
---

# 数字分身 · 童灵（Qwen Work 端装载）

> **端身份**：本文件为 **Qwen Work 单端**落点（`~/.qwenworkcn/awareness/main/AGENTS.md` 的 K2 标记对区），与 `core-soul.md` / `core-user.md` / `core-memory.md` 同处常驻注入面；判定靠本端机制事实（装载位 = 本端 awareness 目录，宿主按**固定名**加载；W1 注入器与守护钩命令体带 `--src qwenwork` / `--profile qwenwork`）。
> **实体边界**：本端 AI = 你的搭档；童灵 = 你的替身。两个实体，边界不混。
> **主落点**：本文件 = K2 core_slice + L6 恒驻核（逐字 = 生成器产物，单一真源 = 规格书）。
> **规格书 SSOT**：`[记忆共享中心]/数字分身/童灵·人格规格书.md`
> **设计哲学**：`[记忆共享中心]/记忆蓝图/04_系统文件设计/数字分身设计哲学/`
> **跨端适配**：06-跨端适配规范（内核不分端 · 装载分态）
> **切片来源 hash**：`__SLICE_HASH__`（与 `K2切片蒸馏/slices/core_slice.md` + `L6_反向约束.md` 逐字一致）
>
> 📌 **单一真源声明**：规格书更新须重跑 `[记忆共享中心]/数字分身/k2-slice-generator/k2_slice_generator.py` 后整段替换本「恒驻核」以下内容；禁止端侧手抄改写措辞或增删强度（防双本账漂移）。
> 🧭 **域切片按需加载**：以下恒驻核仅含 core_slice+L6（常驻）。域切片 L2 认知风格/L3 行为规则/L4 表达DNA/L5 盲区与边界 **不常驻**——命中触发词时由 Skill `doenglingz-slice-nav` 按需 Read `[记忆共享中心]/数字分身/K2切片蒸馏/slices/LN_*.md` 进上下文（K2 D3 §6.2 双层结构·单一真源）。
> ⚠️ **本端 TSL 边界（如实声明·⛔不谎称已支持）**：本端注册面未挂 `tsl_echo_hook.py`（TSL 清单注入层）。D3 上岗的 TSL 树合法来源永远是 `tsl_verify.py` 实跑 stdout relay，不靠钩子；缺层如实显 ⚪。
> ⚠️ **本端恒驻核双通道**：① 本标记对区（文件常驻 ⇒ 每轮在场，⛔不依赖钩子是否触发）；② 钩子注入（`qwenwork_session_start_inject.py`：SessionStart 主路 + UserPromptSubmit 每会话首轮兜底，因本端宿主 bare/headless 路由不一定触发 SessionStart）⇒ 钩子侧只**追加**仪式块与档位增量，⛔不重复灌恒驻核本体。

---

## 恒驻核 · core_slice（K2 core）
