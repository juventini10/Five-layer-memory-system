# Qoder Desktop Adapter

桌面 IDE 国际版端（`~/.qoder`）。2026-11-13 入包——此前本端**无专属适配器**，
只能靠 qodercn 分支装机（＝同族端文档互当判据，违反 T0 铁律5）或人工手补（换代即丢）。

## 安装流程（Step0 选 qoderdesktop 后）

主链 = `python3 install_scripts.py --platform qoderdesktop "<记忆共享中心>"`，
安装器按 `capabilities.install_entry` 委派本 `setup.sh`（`setup_dispatch: setup`）+ 部署公共资产与钩子副本。

| 步骤 | 承接方 | 内容 |
|:---|:---|:---|
| 1 | setup.sh | 记忆中心指纹三态检测（非布洛陀目录=硬拒 exit 1 / 装机中途=⏳放行 / 装完仍缺=判红） |
| 2 | setup.sh | `rules/` 核心四件**实体渲染**（core-identity / core-soul / core-user / execution-guidelines）+ 记忆数据三件软链（动态快照 / 问卷答案 / 题目库）；缺承载件 → exit 2 拒装残 |
| 3 | setup.sh | K2 恒驻核组装：`templates/doenglingz-core-header.md` + 记忆中心 `slices/core_slice.md` + `L6_反向约束.md` → `rules/doenglingz-core.md`（切片缺=⏳显形，⛔不落空壳） |
| 4 | setup.sh | `AGENTS.md`（导航仪）/ `MEMORY.md`（经验积累器=capability.memory_root）落盘，已存在不覆盖 |
| 5 | setup.sh | `skills/` 软链 10 个 → 记忆中心/技能配置/ |
| 6 | **setup.sh** | `settings.json` hooks **注册**（`hooks/register_hooks.py apply`·名单/env/args 全取 capability.yaml） |
| 7 | setup.sh | 自验证：rules 四件为实体 + AGENTS/MEMORY 在位 + skills 计数 + hooks **读回**验证（`register_hooks.py check`） |
| — | 安装器 | `cross-end-guard.md` 投影（`install_end_rules()`·单点写，本脚本 ⛔ 不重复搬）、钩子**副本**部署、指纹基线 |

用法：`bash setup.sh [记忆共享中心绝对路径]`
沙盒：`DOENGLINGZ_CONFIG_DIR=/tmp/qd HOME=/tmp/home bash setup.sh /tmp/mc`
演练（零写入）：`DRY=1 bash setup.sh` 或 `bash setup.sh --dry-run`
Windows 端沙盒：上述 `/tmp/…` 路径按 %TEMP% 等价替换（`$env:TEMP\qd` 等），命令形态不变。

## 为什么 hooks 注册交端 setup（`hooks_registration: setup`）

本端实挂命令体**带参数/带 env**（`--src qoderdesktop`、`--hook-protocol=json`、`KB_HOST=qoder`、
`CARD_GUARD_HOST=qoder`、`DOENGLINGZ_CONFIG_DIR`、`WORKBUDDY_CONFIG_DIR`），而安装器标准分支的
`_hook_command()` 只拼「解释器 + 路径」，参数面唯一能带的是 env，且全包只有 2 件读 `DOENGLINGZ_SRC`
⇒ 走标准分支装机会让 `doenglingz_guard.py` 按 `_SRC` 默认值回落 `~/.qoder-cn/settings.json`
＝**签名串端**（2026-09-09 用户定红线同型）。
根治正解在共享件给 ROSTER 补 env/args 列（已登记待决），⛔不在本端 bash 里造第二套判端逻辑；
过渡期由端 setup **单点**写注册面——安装器 ③ 已跳过 ⇒ 仍单一写点，⛔双写。
升级时按 `hooks_surface.ups.remove_providers` 移除旧 provider 直挂，保留用户自建钩子，避免 UPS 与旧直挂并存。

## 能力（三层口径·⛔混层＝虚报能力）

| 层 | 本端实测（2026-11-28） |
|:--|:--|
| 声明面 | `adapters/qoderdesktop/capability.yaml` |
| 注册面 | 作者机 `~/.qoder/settings.json` = 6 事件 / 22 命令；包内交付 = 4 事件 / 20 命令（另 2 个权限探针不入包） |
| 派发面 | 探针账本 17 类；`SubagentStop` 已派发（2026-11-11 11:55:27） |

- **rules**: ✅ 语义=「目录内**全件常驻**」——`alwaysApply` **不是**本端注入门（与 qodercn 同键不同义）
- **AGENTS**: ✅ global_context 全文注入
- **hooks**: ✅ Stop / UserPromptSubmit / PreToolUse / SessionStart / PermissionRequest / PermissionDenied
- **custom_directive**: ✅ 走 rules/ 通道 = `rules/execution-guidelines.md`（App 设置面无「自定义指令」字段——检索未命中＝证据缺失，故不声明该形态）
- **plugins_delivered**: ❌ `~/.qoder/plugins` 是端应用自建目录，本包从不装它
- **memory_root**: `~/.qoder/MEMORY.md`（经验积累器，与 App 原生 `~/.qoder/memory/` 不互写）

## 退出码

`0`=端载体落好（或 dry）｜`1`=真缺失/注册失败｜`2`=rules 承载件缺（拒装残）
⛔ 不用 `3`：安装器把 3 播报成「仅 extensions/patrol 注册待手动收尾」（取静态默认值），
本端钩子走 settings.json 且注册正是本脚本干的活——那等于把一句失败换成一句假话。

## 取证与判据源

`[记忆共享中心]/记忆蓝图/04_系统文件设计/安装包设计哲学/附录A参考实践-Qoder Desktop端适配记录.md`
（四值 rules 注入语义 / hooks 事件面 / config_root / display_name·emoji 逐条本端实测，⛔抄 Qoder CN）

## 已知缺口（`hooks_surface.gaps`·如实可见，不判 FAIL）

hook 派发探针（PermissionRequest / PermissionDenied）是作者侧取证件，刻意不入包；
其余端专属标题适配器、rules 体积告警、Skill 架构规范闸、`handoff_label_guard`、
`delivery_readback_guard` 已整族入包。包内交付 4 事件 20 条，作者机含两个探针共 6 事件 22 条。

## 判据面缺口（2026-12-01 已收口·原记录保留）

`synthesis_assert.py` 判据B（占位符清零）的 `SPEC`/`SYNTHETIC` 按 WorkBuddy 形态列平台目录根的
`SOUL.md / USER.md / IDENTITY.md / MEMORY.md`，**不含本端 `rules/core-*.md`**
⇒ 本端答题占位符（`{称呼}` 等）填没填，**没有跨端机械追**，只有 `setup.sh [待填]` 行显形 + 端 AI 手填。

✅ **收口（工单件②·`synthesis_assert.py` v1.1）**：判据新增 `--platform <端ID>`，落点改由
`adapters/qoderdesktop/capability.yaml: system_file_paths` 按端解析（复用安装器
`system_file_targets()`，⛔第二套落点判定）。装机后跑：

```bash
python3 synthesis_assert.py --memory-center "<记忆共享中心>" \
    --platform-dir "$HOME/.qoder" --platform qoderdesktop
```

本端 `rules/core-soul.md / core-identity.md / core-user.md / MEMORY.md /
rules/execution-guidelines.md` 五件即进判据A（模板段在位）＋判据B（占位符清零）覆盖面；
`--selftest` 第三向用该真实形态验正例过＋留占位符被抓。
根治设计（工单件②·待批准后改共享件，⛔不在端 bash 里造第二套判端逻辑）：
`synthesis_assert` 消费 `capability.yaml` 的 `system_file_paths`（本端已声明 5 键映射）按端解析落点，
替代硬写 WB 名单——一处改，13 端同受益（实盘口径：`ls -d adapters/*/` = 13 个端目录·2026-11-13）。
