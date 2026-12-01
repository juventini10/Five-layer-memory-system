# qwen adapter — Qwen Work（千问办公）端

> 本目录是 **Qwen Work 端**在布洛陀全平台安装包里的适配层。
> 端形态：`settings.json` hooks 端（注册面 = `~/.qwenworkcn/settings.json` 的 `hooks` 键），
> 配置根 `~/.qwenworkcn/`，注入面 = `~/.qwenworkcn/awareness/main/` 的**固定四个文件名**。

## 端特性速览（⛔四值取自本端实测，非同族端文档）

| 维度 | 本端值 | 说明 |
|:--|:--|:--|
| 注入面 | `awareness/main/{SOUL,AGENTS,MEMORY,USER}.md` | ⛔**固定四文件名**常驻注入，⛔不是 `rules/` 目录全件常驻（那是 Qoder Desktop 的语义）；⛔未取证宿主是否 glob 同目录其他 `.md` |
| hooks 事件面 | 声明面 8 事件 / 注册面 3 事件 14 命令 | 声明面＝宿主 runtime schema；注册面＝本机 `settings.json`；派发面＝实测（UPS 11 provider 缺件 0）——⛔三层口径不得混用 |
| stdout→模型 | **仅 `SessionStart` / `UserPromptSubmit`** | 宿主白名单源码实证；⛔Stop 的输出只落盘不进上下文 |
| 多钩子 stdout | **拼接**（`o.join("\n")`） | 不覆盖、可共存；⛔WorkBuddy 的 envelope 同 key 覆盖行为**不可外推**到本端 |
| Skill 通道 | `~/.qwenworkcn/skills/` 软链 | ⛔实体文件优先，`setup.sh` 不覆盖用户自建实体 |
| 数字分身 | K2 恒驻核**双通道** | ① `AGENTS.md` K2 标记对区（文件常驻）② `qwenwork_session_start_inject.py`（SessionStart 主路 + UPS 每会话首轮兜底，因本端 bare/headless 路由不一定触发 SessionStart） |

## 目录内容

| 路径 | 说明 |
|:--|:--|
| `capability.yaml` | 端能力声明（**唯一真源**：能力键 / 落点 / hooks_surface / 缺失语义） |
| `setup.sh` | 端部署 7 步（指纹检测 → awareness 三件 → K2 标记对区 → skills 软链 → hooks 注册面单点写 → 自验证 → 收口） |
| `hooks/register_hooks.py` | `settings.json` hooks **单点写 + 读回验证**（端中立件，名单只认 `capability.yaml`） |
| `rules/core-soul.md` | SOUL 承载模板（⛔母本正文由 `references/templates/SOUL.md` **机械投影**，禁手抄） |
| `rules/core-user.md` | USER 承载模板（同上，母本 `references/templates/USER.md`） |
| `rules/core-memory.md` | MEMORY 承载模板（同上，母本 `references/templates/MEMORY.md`） |
| `templates/AGENTS.md` | 三合一承载件（IDENTITY 角色 + 执行准则 + **K2 恒驻核标记对区**） |
| `templates/doenglingz-core-header.md` | K2 恒驻核头模板（`__SLICE_HASH__` 占位） |

## 用法

```bash
# 端部署（记忆中心绝对路径）
bash setup.sh /path/to/记忆共享中心

# 演练零写入
DRY=1 bash setup.sh /path/to/记忆共享中心
```

退出码：`0`=落好 ｜ `1`=真缺失/注册失败 ｜ `2`=承载件缺（拒装残）。⛔不用 3（安装器会把 3 播报成「仅 patrol 待手动收尾」＝把失败换成假话）。

## 校验

```bash
python3 install_scripts.py --verify --platform qwen "<记忆共享中心>"
```

## 诚实边界

- **Windows**：本适配当前只交付 `setup.sh`（macOS 形态），⛔**未**交付 `setup.ps1` ⇒ Win 真机待补证。
- **注册面单点写**：`hooks_registration: setup` ⇒ 安装器 ③ 跳过注册，由本端 `setup.sh` 写（⛔双写点）；根治正解在共享件补 `DOENGLINGZ_SRC` 支路（工单件①续条）。
- **TSL 清单注入层**（`tsl_echo_hook.py`）本端**未挂载**，按 gap 显形 ⛔不谎称已支持。
- **L3「注入被产品收下」**按 text 形态记 🟡（同 WorkBuddy）：宿主源码已证 stdout 进模型上下文，但机械判据对 text 形态端恒记「待人工确认」。

---

实践底稿：`记忆蓝图/04_系统文件设计/安装包设计哲学/附录A参考实践-Qwen Work端适配记录.md`
