# Antigravity Adapter

Google Antigravity 端（App 2.0 / IDE / CLI 共享 `~/.gemini/` 体系）适配器，2026-11-27 整块入包，支持 macOS / Linux（`setup.sh`）与 Windows（`setup.ps1`）双平台部署。

## 安装流程（Step0 选 `antigravity` 后）

主链：`python3 install_scripts.py --platform antigravity "<记忆共享中心>"`（Windows 下使用真实 `python.exe` 绝对路径调用），安装器按 `capabilities.install_entry` 委派本端安装脚本并部署公共资产。

| 步骤 | 承接方 | 内容 |
|:---|:---|:---|
| 1 | `setup.sh` / `setup.ps1` | 记忆中心指纹三态检测（非布洛陀目录硬拒 exit 1 / 装机中途 ⏳ 放行 / 装完仍缺判红） |
| 2 | `setup.sh` / `setup.ps1` | `~/.gemini/GEMINI.md` 全局执行总纲渲染落盘（无 YAML frontmatter，已存在不覆盖） |
| 3 | `setup.sh` / `setup.ps1` | `~/.gemini/config/rules/` 6 件规则渲染落盘（`core-identity` / `core-soul` / `core-user` / `core-memory` / `cross-end-guard` / `context-snapshot`，统一 `trigger:` 语法） |
| 4 | `setup.sh` / `setup.ps1` | K2 恒驻核组装：`templates/doenglingz-core-header.md` + `[记忆共享中心]/数字分身/K2切片蒸馏/slices/{core_slice,L6_反向约束}.md` → `config/rules/doenglingz-core.md`（切片缺=⏳显形，⛔不落空壳） |
| 5 | `setup.sh` / `setup.ps1` | 部署端专属适配器 `antigravity_hook_adapter.py`、`antigravity_title_namer.py` 与 `crossend_guard.py` 至 `~/.gemini/config/hooks/`（及 `<MC>/脚本中心/adapters/` 副本） |
| 6 | `register_antigravity.py` | 补齐/自愈 `~/.gemini/doenglingz/runtime_paths.json` 并单点原子合并写入 `~/.gemini/config/hooks.json`（4 事件统一适配器入口）与 `~/.gemini/config/skills.json`（原生直挂 `[记忆共享中心]/技能配置` + 核心白名单），不覆盖用户既有键 |
| 7 | `setup.sh` / `setup.ps1` | 读回自验证：`GEMINI.md` + `rules/*.md`（YAML `trigger:` 与字节体积检查）+ `runtime_paths.json` + `hooks.json` 4 组读回 + `skills.json` JSON 校验 |

### 命令用法

- **macOS / Linux**：`bash setup.sh [记忆共享中心绝对路径]`
- **macOS / Linux 演练（零写入）**：`DRY=1 bash setup.sh` 或 `bash setup.sh --dry-run`
- **macOS / Linux 隔离沙箱**：`DOENGLINGZ_CONFIG_DIR=/tmp/agy_cfg HOME=/tmp/agy_home bash setup.sh /tmp/agy_mc`
- **Windows PowerShell**：`powershell -ExecutionPolicy Bypass -File setup.ps1 -MemoryCenter "D:\记忆共享中心"`（演练加 `-DryRun`）
- **Windows 端沙箱**：上述 `/tmp/…` 路径按 `%TEMP%` 等价替换（如 `$env:ANTIGRAVITY_CONFIG_DIR="$env:TEMP\agy_cfg"`、`-MemoryCenter "$env:TEMP\agy_mc"`），验证口径完全一致。
- **配置根优先级**：`DOENGLINGZ_CONFIG_DIR` → `ANTIGRAVITY_CONFIG_DIR` → `ANTIGRAVITY_HOME` → `~/.gemini`；setup 与 hook adapter 同口径。

## 核心机制差异（⛔ 勿照抄 WorkBuddy / Qoder）

1. **`rules/*.md` 强制 `trigger:`**：仅认 `trigger: always_on | model_decision | glob | manual`，写入 `alwaysApply: true` 会被 Antigravity 静默丢弃；单件须 `< 24,000` 字节，常驻总预算共享 `20,000 tokens`。
2. **`skills.json` 原生多路径白名单**：不走逐件软链（与内置 Skill 天然隔离），通过 `include_only` 白名单常驻核心记忆 Skill，其余走按需读取。
3. **Hook 协议统一翻译**：Antigravity 原生 6 事件使用 camelCase protojson + `injectSteps` JSON 契约，且无 `UserPromptSubmit` / `Skill` 事件，由 `antigravity_hook_adapter.py` v1.5 统一承接：
   - `PreInvocation(invocationNum==0)` → 过 `is_hook_alert` 过滤告警续轮后，并发执行 5 共享注入器 + 标题命名器，按「档位→铁律→路由→知识」排序输出，写 `bundle_id` 到 `ups_aggregator_ledger.jsonl` 并显形关键降级
   - `PostToolUse(read_file|view_file SKILL.md)` → 技能升档事件腿（对 `0 < EndLine <= 35` 纯头部/YAML 审计节流跳过）
   - `Stop` → 11-hook 审计与分身守护链（含 `tsl_tree_hook` 只验不产；绿灯静默、真红落 `agy_stop_findings.jsonl` 在下次会话提示；fail-open 恒 exit 0）

## 退出码

- `0` = 端载体与注册面全部落位（或 dry-run 成功）
- `1` = 记忆中心指纹缺失或注册/读回校验失败
- `2` = 包内规则或模板承载件缺失（拒装残）

## 取证与判据源

- 实践记录：`[记忆共享中心]/记忆蓝图/04_系统文件设计/安装包设计哲学/附录A参考实践-Antigravity端适配记录.md`
- 端设计哲学：`[记忆共享中心]/记忆蓝图/02_设计理念/02-平台端适配类/Antigravity布洛陀设计哲学/INDEX.md`
- Windows 真机诚实边界：`setup.ps1` 采用 `Find-Python`（`where.exe` 跳 WindowsApps 别名，禁止裸 `python` / `Get-Command`）并通过 `platform_compat.py` 静态门禁；本轮沙箱实测在 macOS 完成，Windows 真机实跑待真机或 CI 补证。
