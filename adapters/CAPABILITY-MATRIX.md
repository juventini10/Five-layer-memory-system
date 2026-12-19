<!--
⛔⛔⛔ 本文件由脚本生成 —— 请勿手改 ⛔⛔⛔

生成器：references/scripts/gen_capability_matrix.py
唯一真源：adapters/<端>/capability.yaml 的 capabilities: 段
手改会在下一次生成时被覆盖，且**不留痕迹地漂移**——这正是铁律-016 的由来。

🔴 加端/改能力 ⇒ 改 `capability.yaml`（真源），⛔ 不要改本文件。
   本文件是**派生数据**，不是数据源。

重建命令：
    python3 "references/scripts/gen_capability_matrix.py"
    python3 "references/scripts/gen_capability_matrix.py" --check   # 只验不写
-->


# 适配层能力矩阵（🔴 脚本生成·勿手改）

> ✅=端声明支持 · ❌=端声明不支持 · `—<br>无声明`=**该端没有 capability.yaml**
> （不是「不支持」，是**没测过**——两者混同会诱导端 AI 去修不存在的问题）

生成时间口径：随包内 `capability.yaml` 变更即变·⛔ 不写死日期（避免二次漂移源）

## 一、能力矩阵（`capabilities` 段 × 各端）

| 能力 | Antigravity | AutoClaw | 豆包办公 | Hermes | LobsterAI | MiniMax Code | Qoder CN | Qoder Desktop | Qwen Work | teleagent | Trae CN | WorkBuddy | ZCode | Zwork（AutoClaw 新客户端） |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| hooks 事件驱动 | ✅ | ❌ | ❌ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | —<br>无声明 | ✅ | ✅ | ❌ | ❌ |
| 非标准钩子机制 | ✅ | ✅ | ❌ | —<br>无声明 | ✅ | —<br>无声明 | —<br>无声明 | —<br>无声明 | ❌ | —<br>无声明 | —<br>无声明 | —<br>无声明 | ✅ | ❌ |
| settings.json 注册 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | —<br>无声明 | ❌ | ✅ | ❌ | ❌ |
| rules/ 常驻文件注入 | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ | —<br>无声明 | ✅ | ✅ | ❌ | ❌ |
| AGENTS.md 导航 | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | —<br>无声明 | ❌ | ✅ | ✅ | ❌ |
| 自定义指令 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | —<br>无声明 | ✅ | ✅ | ✅ | ✅ |
| 钩子返回值注入 | ✅ | ❌ | ❌ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | —<br>无声明 | ✅ | ✅ | ✅ | ❌ |
| 系统提示分段注入 | —<br>无声明 | —<br>无声明 | —<br>无声明 | ✅ | —<br>无声明 | —<br>无声明 | —<br>无声明 | —<br>无声明 | ❌ | —<br>无声明 | —<br>无声明 | —<br>无声明 | —<br>无声明 | —<br>无声明 |
| 记忆支点（session 检索等） | ✅ | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ | ✅ | ✅ | —<br>无声明 | ✅ | ✅ | ❌ | ✅ |
| Skill 软链 | ❌ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | —<br>无声明 | ✅ | ✅ | ✅ | ❌ |
| 定时巡逻 | ❌ | ✅ | ✅ | ❌ | —<br>无声明 | ❌ | —<br>无声明 | —<br>无声明 | ✅ | —<br>无声明 | —<br>无声明 | —<br>无声明 | —<br>无声明 | ❌ |

## 二、端清单与声明状态

| 端 | capability.yaml | 能力键数 | 语义声明数 | config_root |
|---|:---:|:---:|:---:|---|
| Antigravity | ✅ | 10 | 10 | `~/.gemini` |
| AutoClaw | ✅ | 10 | 10 | `~/.openclaw-autoclaw` |
| 豆包办公 | ✅ | 10 | 10 | `~/.doubaowork-config` |
| Hermes | ✅ | 16 | 13 | `~/.hermes` |
| LobsterAI | ✅ | 9 | 9 | `~/Library/Application Support/LobsterAI/openclaw/state` |
| MiniMax Code | ✅ | 9 | 9 | `~/.minimax` |
| Qoder CN | ✅ | 9 | 8 | `~/.qoder-cn` |
| Qoder Desktop | ✅ | 9 | 9 | `~/.qoder` |
| Qwen Work | ✅ | 12 | 12 | `~/.qwenworkcn` |
| teleagent | 🔴 **无**（未适配/未测） | 0 | 0 | `—` |
| Trae CN | ✅ | 8 | 9 | `~/.trae-cn` |
| WorkBuddy | ✅ | 9 | 8 | `~/.workbuddy` |
| ZCode | ✅ | 9 | 9 | `~/.zcode` |
| Zwork（AutoClaw 新客户端） | ✅ | 13 | 10 | `~/Library/Application Support/AutoClaw-official` |

## 三、缺失语义（回执判红的依据）

| 端 | required | optional | n_a |
|---|---|---|---|
| Antigravity | agents_full_inject, custom_directive, hook_stdout_inject, hooks_alternative, hooks_event, rules_inject | awareness | launchd_patrol, settings_json, skill_symlink |
| AutoClaw | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_alternative, hooks_event, launchd_patrol, settings_json, skill_symlink | — |
| 豆包办公 | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_alternative, hooks_event, launchd_patrol, settings_json, skill_symlink | — |
| Hermes | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_event, launchd_patrol, launchd_patrol_note, parity_guard, settings_json, skill_symlink, system_prompt_section, twin_section_split | — |
| LobsterAI | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_alternative, hooks_event, settings_json, skill_symlink | — |
| MiniMax Code | agents_full_inject, custom_directive, hook_stdout_inject, hooks_event | awareness, skill_symlink | launchd_patrol, rules_inject, settings_json |
| Qoder CN | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_event, settings_json, skill_symlink | — |
| Qoder Desktop | custom_directive, hook_stdout_inject, hooks_event, rules_inject, settings_json | agents_full_inject, awareness, skill_symlink | plugins_delivered |
| Qwen Work | custom_directive, hook_stdout_inject, hooks_event, rules_inject, settings_json | agents_full_inject, awareness, launchd_patrol, skill_symlink | hooks_alternative, plugins_delivered, system_prompt_section |
| teleagent | — | — | — |
| Trae CN | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_event, settings_json, skill_symlink | launchd_patrol |
| WorkBuddy | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_event, settings_json, skill_symlink | — |
| ZCode | custom_directive, rules_inject | agents_full_inject, awareness, hook_stdout_inject, hooks_alternative, hooks_event, settings_json, skill_symlink | — |
| Zwork（AutoClaw 新客户端） | awareness, custom_directive | agents_full_inject, hook_stdout_inject, hooks_alternative, hooks_event, launchd_patrol, rules_inject, settings_json, skill_symlink | — |

> **怎么读这张表**（端 AI）：能力项显示 `—<br>无声明` ⇒ **不要报红**，
> 去查该端是否有 `capability.yaml`；没有就说明该端**尚未适配**，
> 这本身是缺口，但**不是本端的缺陷**。
>
> 判红只认两种：① `missing_semantics` 判 `required` 却未装上 ② 组件落点缺失。
> 两者都由 `install_receipt.py` 实测产出 ⛔ 不靠本表推断。

## 四、平台承诺边界

| 端 | 自动承载面（能力声明） | 强校验承诺边界 | 残留暴露 |
|---|---|---|---|
| Antigravity | 标准事件（hooks_event=true）；替代机制（hooks_alternative=true） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；替代机制不能证明同步阻断；若采用巡检，则为事后检查，不等价同步阻断 |
| AutoClaw | 替代机制（hooks_alternative=true） | 声明不等于实际阻断，需本端真实负例验证 | 替代机制不能证明同步阻断；若采用巡检，则为事后检查，不等价同步阻断；无 hook 时校验可能不执行 |
| 豆包办公 | 无自动事件（hooks_event=false；hooks_alternative=false） | 无自动事件；提示/手动或巡检不能替代已验证的同步阻断 | 无 hook 时校验可能不执行 |
| Hermes | 标准事件（hooks_event=true）；未声明（hooks_alternative） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；缺少布尔声明，不能推断自动执行或拒绝生效 |
| LobsterAI | 替代机制（hooks_alternative=true） | 声明不等于实际阻断，需本端真实负例验证 | 替代机制不能证明同步阻断；若采用巡检，则为事后检查，不等价同步阻断；无 hook 时校验可能不执行 |
| MiniMax Code | 标准事件（hooks_event=true）；未声明（hooks_alternative） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；缺少布尔声明，不能推断自动执行或拒绝生效 |
| Qoder CN | 标准事件（hooks_event=true）；未声明（hooks_alternative） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；缺少布尔声明，不能推断自动执行或拒绝生效 |
| Qoder Desktop | 标准事件（hooks_event=true）；未声明（hooks_alternative） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；缺少布尔声明，不能推断自动执行或拒绝生效 |
| Qwen Work | 标准事件（hooks_event=true） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效 |
| teleagent | 未声明（hooks_event、hooks_alternative）；无 capability.yaml | 声明不等于实际阻断，需本端真实负例验证 | 缺少布尔声明，不能推断自动执行或拒绝生效；无 hook 时校验可能不执行 |
| Trae CN | 标准事件（hooks_event=true）；未声明（hooks_alternative） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；缺少布尔声明，不能推断自动执行或拒绝生效 |
| WorkBuddy | 标准事件（hooks_event=true）；未声明（hooks_alternative） | 声明不等于实际阻断，需本端真实负例验证 | 标准事件注册不能证明调用/拒绝生效；缺少布尔声明，不能推断自动执行或拒绝生效 |
| ZCode | 替代机制（hooks_alternative=true） | 声明不等于实际阻断，需本端真实负例验证 | 替代机制不能证明同步阻断；若采用巡检，则为事后检查，不等价同步阻断；无 hook 时校验可能不执行 |
| Zwork（AutoClaw 新客户端） | 无自动事件（hooks_event=false；hooks_alternative=false） | 无自动事件；提示/手动或巡检不能替代已验证的同步阻断 | 无 hook 时校验可能不执行 |
