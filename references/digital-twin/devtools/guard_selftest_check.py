#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_selftest_check.py v0.3.12 — 守卫家族自测聚合元守卫（检测退化·报告制+差集检测+[D]包面副本）

v0.3.12（2026-12-26·ZCode·证据账改道）：子自测进程统一带 `TRANSCRIPT_EVENT_LOG=<本轮临时文件>`——
  共享读取层 `transcript_reader` 把「拿不到会话记录」记进 `脚本中心/logs/runtime/transcript_parse_events.jsonl`
  （体检 L6 量守卫空转水位用的那本账）；自测拿合成载荷跑真守卫时也会记一条＝测试噪声冒充真实空转
  （2026-12-26 实录：当天账上多出 10 条 transcript_path_missing，时间全落在本端自测窗口内）。
v0.3.11（2026-12-26·ZCode·postedit 先问后跑）：新增 `--only-classify <名>`——只做发现与三分支归类、不跑任何回归，
  打印一行 `CLASSIFY mode=empty|primitive|single hits=N name=…`。用途＝ZCode 的 PostToolUse 即时闸（zcode_config_guard
  postedit）先问后跑：公共原语退全量要十几分钟，超出宿主给这条钩子的 150 秒预算，2026-12-26 实录 `hook.run.failed
  outcome=timed_out durationMs=150000`，改一次原语白等 150 秒且反馈一条送不到。既有 `--only` 行为零改动。

v0.3.10（2026-12-03·Qoder Desktop·面执行污染闸）：本批全量 [D] 跑完在包内凭空留下 6 件运行时
  件（`references/*/[记忆共享中心]/脚本中心/logs/` 下 persona_base_missing.log ×3＋prompts_hook.jsonl ×3），
  当场把 `mirror-sync` 的**进包卫生门禁**打红、同步按失败返回（三面已写却报整体 FAIL）＝
  污染真实代价是「拦住跟源窗＋盘面积垢＋干净度检查被自己的巡检搞红」，⛔夸大成"会随包上机"——
  直读 `generate_release.py:268 ARCHIVE_EXCLUDE_DIRS` 含 `[记忆共享中心]`（:387 walk 生效）
  ＝zip 不收（他窗 D17 卡同证）；不收 ≠ 可留，运行期件留在发布树仍是债（归属见 D17）。
  新增判据（结构不取件名，⛔维护"会写文件的名单"＝第二本账）：跑 D 面前快照面所在目录、跑完做差集，
  有新增即 ①先留证到 `记忆琥珀/包面污染隔离/<ts>_<件名>/`（验字节数再原址删·空目录自下而上摘·非空只报不删）
  ②该面由 ✅ 降 ❌ 并点名新增数与样例路径（⛔只擦不报＝掩盖式修复让问题在数据上消失），正解指向既有

  `--skip 名单/自清理` 纪律。夹具 29→**34 例**（T29 结构检测／T30 留证后删／T31 无副作用零动作负例／T32 缓存分流不留证／T33 三态分档）。

  ⚠️v0.3.10b 分档（全量活体推翻一刀切）：64 面中 25 面被报污染，逐条拆＝**3 面真写件**
    （`doenglingz_inject_prompt` 三面，各留证 2 件＋缓存 1）＋**22 面纯 `__pycache__`**
    （import 时解释器固有编译产物，非该件自测设计缺陷·zip 亦按 ARCHIVE_EXCLUDE_DIRS 排除）。
    原判据把两档同权降红 ⇒ 全量红由 27 涨到 45（+18 全来自纯缓存）＝排期恒红、狼来了
    （v0.2.3 strict 恒红不可用同族教训）⇒ 改分档：写件档 🔴 且绿面降红；纯缓存档 ⚠️ 只清不判红；
    已红/SKIP 面任何档都不双计。夹具 T33 扩成三态（写件／已红／纯缓存各验一格）。
    活体：`--only guard_index_pointer` 三面纯缓存 ⇒ ✅4 ❌0 ＋ 3 行 ⚠️，跑后包内 `__pycache__` 残留 0；
    `--only doenglingz_inject_prompt` 三面写件 ⇒ 🔴（各新增 8 路径·留证 2 件）且残留 0。

v0.3.9（2026-12-03·Qoder Desktop·包面配对接投影契约＋逐面耗时显形）：
  ①[D] 名单从「硬编三目录」改为**从 `mirror-manifest.json` 的 src↔pkg 条目派生**。触发事实：
    带自测入口的包面实为 **401 件、分布在 12+ 个目录**（含 `adapters/*/hooks`、`references/scripts/buluotuo-release-sync`），
    上轮 v0.3.8 硬编的 `references/{scripts,hooks,digital-twin/devtools}` 三目录既漏（适配器钩子面
    不在射程）又是跨树第二本账——manifest 增删条目本件不随动＝「登记面落后＝假绿」在自己身上复发。
  ②manifest **fail-closed**：不可读/JSON 坏/零配对 ⇒ 记 🔴 判据失效并计入 bad，⛔降级成「⚪ 无对象算绿」；
    工具链整体不在位（装机端）才是合法的 ⚪ 无对象，两者分开计数不混。
  ③逐面计时：每面打 ⏱ 耗时，>10s 打 ⚠️ 性能回归（口径沿用 `changelog-guard/registry_guards.sh`
    的「超时须显形」，本面阈值更严）；汇总行带 面耗时合计／预算／在册／实跑／未覆盖。
  ④自检夹具 24→29 例（T17–T28 覆盖配对三态、坏 JSON、装机端无包、零配对、单件收窄、自身包面）。
  实测（同轮活体）：`--only devtools_single_source_guard` 在册 176·实跑 3·面耗时 1.0s；全量
    `--strict` 自测资产 226 项（162 源面 + 64 新跑包面），[D] 段在册 176·实跑 64·合计 **44.7s**
    ＝0.70s/件（⛔沿用单件外推的 0.33s/件 当结论——真盘已推翻）、最慢单面 9.0s、超 10s 慢面 0、
    未覆盖 112 全为窗外、分母闭合 OK。

v0.3.8（2026-12-03·Qoder Desktop·投影对守卫自身的自指损坏根治）：新增 **[D] 包面副本面**——
  病根＝三面 .py 780 件/含自测入口 298 件，直接加进 SCAN_ROOTS 会把十几分钟的现面排期引爆；
  故 [D] 名单由 [A] 已发现守卫名**派生**（⛔另写面清单＝第二本账），只跑新鲜窗（默认 72h）内的
  同名面、单轮累计耗时超预算（默认 180s）即停，窗外/超预算/无真入口一律计 **⚪ 未覆盖**
  （未测≠通过），刹车 BLUOTUO_SELFTEST_NO_FACE=1；`--only <守卫>` 不受预算限且面不参与
  「同名多副本＝公共原语」判定（否则改守卫的秒级反馈被退成全量）。自检夹具 18→24 例，
  分母改由实跑次数派生（⛔"18 例"写死）。

v0.3.7（2026-11-13·Qoder Desktop「信号自运转」补链轮）：
  ①发现面补宽 `脚本中心/守卫`——守卫恰恰住这里，此前 [A] 面只到 `脚本中心/分身`。
    实跑后果双向失真：该目录下 60 件真实注册的 --self-test 夹具从未被任何排期消费者
    跑过（假死），同时被差集报成「无 self-test」（假报警·引着人去补夹具而非修发现面）。
    补宽后 自测资产 75 → 131 项，并当场逮出 2 件（autoclaw_gateway_guard 分母双写死致
    恒红、path_landing_truth_guard 203s 撞 60s 上限致假超时）。
  ②逐项超时 60 → 300s：上限的职责是兜"挂死拖垮调用方"，不该把"慢而全绿"造成假红。

v0.3.6（2026-11-03·注册表 §12.4 空头账清偿）：新增 `--only <名>` 单件收窄三分支
  （命中1=单件秒级 · 同名多副本=公共原语退全量 · 0=⚪ 放行不判红）。
  案：registry v1.2.216 记「聚合器 v0.3.0(--only)+zcode v0.3 三分支·收窄后单件 1.6s」——
  实查主文件/.bak/发布库镜像均无此件=**文档虚报、代码欠账**；ZCode postedit 全量 --strict
  121s>宿主 60s 预算的超时吞反馈案（§12.4 实录）在代码面其实从未修复。本轮补做本体，
  zcode_config_guard v1.2 同步接 --only。单件模式不打差集（存量欠账=反馈噪声）。

v0.3.5（2026-11-03·皮叔令「建议B·愿景最优解」·pytest 覆盖底座接线）：
  病灶残留：v0.3.4 显式化了 SKIP，但可用性判据仍是**聚合解释器** `import pytest` 一票表决——
  文件本地 venv 装了 pytest 也照样被连坐 SKIP（测量条件冒充使用条件同族）。
  修法：`_has_pytest_for` 按候选解释器逐个 subprocess 直探（缓存）；候选缺则试已知回退位
  `脚本中心/.venv-pytest`（pytest-only venv·gitignore 覆盖·删目录即回滚）；仍缺才走 ⏭️ 显式。
  夹具注入位保留（_discover_c has_pytest=True/False），新增 T8/T9 覆盖回退链。

v0.3.4（2026-11-03·clock-loop 重固化轮独立观察反哺·「全绿≠全跑」fail-open 收口）：
  病灶：v0.3.2 起 [C] 批的**发现**整段挂在 `_has_pytest` 上——pytest 缺失时 17 件 test_*.py
  连发现都不发生，log_line 里承诺的「见运行报告⏭️行」在 stdout 上物理不存在（⏭️0），
  --strict 照常 exit 0=「没跑」冒充「跑过没事」。实测本案：体检分母 71→54 而读数仍全绿。
  修法（发现/分流解耦，⛔不改变有 pytest 时的既有行为）：
  ①[C] 发现不再吃 pytest 门，恒扫描；
  ②分流：pytest 在→原逻辑不变（def test_→pytest，否则 __main__→直跑）；
    pytest 缺→有 `__main__` 的脚本式件回退直跑（它们本就是自带 runner 的自测件，
    v0.3.3 注释已认定「直跑本就绿」，却被 pytest 门连坐剔除）；
    真 pytest 型（def test_ 且无 __main__）→ cmd=None 占位入列，运行期显式 ⏭️ SKIP 计数；
  ③verdict 行在 skip>0 时追加「⚠️ N 项未覆盖（❌0 仅证已跑项）」，全绿话术不再无差别；
  ④--self-test 夹具五例（正例 2+新行为例 2+错配例 1·判据 `_c_route` 各自可证伪）。
  v0.2.3 strict 口径不动（环境缺≠判据坏，SKIP 不计红不计 exit 码）——只治「不可见」。

v0.2.5（2026-09-18·Qoder CN·发现窗口根治）：`discover()` 原先只读文件头 20000 字节，
  而 Python 守卫的 `--self-test` 注册几乎都在文件尾部的 `main()` 里 ⇒ 有夹具却被差集判成
  "无 self-test"（实锤：guard_doc_consistency.py 已带 17 例夹具却连续列⚠️）。现整文件读取
  （上限 400KB）。抽象：**判据的读取窗口必须覆盖证据的实际位置**——"文件存在≠证据在窗口内"，
  与 route_source_scan 的 schema 盲区同族（仪器不测 ≠ 没有缺项）。
  同时打印位版本号收归 `SELF_VERSION` 单一常量（原三处硬编码 "v0.2" 与 docstring v0.2.4 双源）。

v0.2.4（2026-08-30·实锤律+归因律）：子进程输出改**字节捕获 + errors="replace" 解码**——
  旧写法 text=True 遇 macOS awk 多字节告警吐的裸字节会抛 UnicodeDecodeError，被
  `except Exception` 整体吞成 "❌ 夹具异常"，把聚合层自身的解码故障归因给被测夹具
  （实测 changelog-guard/tests/run_tests.sh 直跑 20/20 绿，聚合层却报红 → --strict 假红）。
  异常消息同时补上异常类型名，⛔ 不带原因的"异常"不合法。

机制（2026-08-22 立·changelog_guard v1.10 三缺陷案反哺）：
  changelog_guard 去重自 v1.5.1 死亡半个月无人知——守卫有 --self-test 惯例但
  ①夹具散落（/tmp 用完即丢·changelog-guard 曾无 tests/）②无聚合器（没人定期全跑）
  ③无退化检测（守卫坏了只能靠皮叔追问）。本脚本补第三环：
  自动发现两类自测资产并聚合执行——
    A. 内置 --self-test 的守卫（.py/.sh 机械 grep 发现·零登记负担）
    B. tests/run*.sh 夹具（对齐 l3_conclusion_guard_tests/run.sh + changelog-guard/tests/run_tests.sh 先例）
  与 registry_guards.sh（~/.workbuddy/hooks/·changelog-guard 族 *.sh 的 --check 体检）互补：
  它聚合"登记一致性"，本脚本聚合"自测健康"。

v0.2 新增（2026-08-22·皮叔质疑"session_memory_quality_guard.py 零 self-test"后补洞）：
  差集检测（注册表登记 vs 自测清单的差=无自测守卫显形）：
    - 读取守卫编写规范注册表（[记忆共享中心]/记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md）
    - 提取所有登记的守卫文件名（| xxx.py | 或 | xxx.sh |）
    - 对比 discover() 发现的有 self-test 的守卫
    - 差集 = 注册表有但 discover 没发现的 = 无 self-test 守卫 → 显形告警
  解决 v0.1 漏洞：只发现"有自测的"对"无自测守卫"静默→§3.0·5 纪律①被跳过无人知

设计原则（守卫三纪律）：
  - 失败默认放行（exit 0 报告制）；--strict 才以红非零退出（CI/巡检承载用）
  - 逐项 timeout（默认 60s·防 self-test 挂死拖垮调用方）
  - SKIP 名单（--skip 正则）：有副作用未自清理的自测先跳过并显形，不静默
  - 明细落 logs/guard_selftest_check.log（对齐家族日志惯例）

用法：
  python3 guard_selftest_check.py                # 全家族聚合（报告制+差集检测）
  python3 guard_selftest_check.py --strict       # 任一红→exit 1（供 patrol/CI）
  python3 guard_selftest_check.py --skip fswatch # 跳过匹配正则的自测
  python3 guard_selftest_check.py --list         # 只列发现清单不执行
  python3 guard_selftest_check.py --diff-only    # 只做差集检测（不执行自测）
  python3 guard_selftest_check.py --only card_id_guard.py --strict  # 单件收窄（宿主即时闸·§12.4）
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import glob
import hashlib
import os
import re
import json
import subprocess
import shutil
import sys
import tempfile
import time
from datetime import datetime

BASE = os.path.expanduser("[记忆共享中心]")
DEV = os.path.join(BASE, "开发工具")
# 扫描根：开发工具（公共目录）+ 路由家族 scripts（注册表 v1.2.12 登记的自测守卫住址·2026-08-13 去内联化）
#   + 技能配置（各 Skill scripts/ 自带夹具，如 system-logger/install_watch.sh）
#   + 脱敏门禁（发布阻断门禁·v1.1.1 起带 F1-F10 夹具）
# ——原因是 2026-08-30 实测：新写的两个自测都住在旧扫描域外，注册表报"19 项全绿"
#    却一项没跑到 = 自测资产脱管（有自测≠有人跑）。根按目录结构声明，新增夹具自动入册。
SCAN_ROOTS = [
    DEV,
    # 2026-11-03 摘除：路由双真身归一后该分支已退役（§13.6 历史文件边界·⛔不追迁移）
    os.path.join(BASE, "技能配置"),
    os.path.join(BASE, "发布库", "五层记忆系统", "存档包", "脱敏门禁"),
    os.path.join(BASE, "数字分身", "数字分身脚本"),
    os.path.join(BASE, "数字分身", "scripts"),
    os.path.join(BASE, "脚本中心", "分身"),  # 2026-11-03 补发现面：tsl_tree_hook/tsl_closeout_guard 等分身域守卫的 --self-test 此前不在 [A] 发现面（登记自证律 §3.9·写了入口≠能被体检）
    # 🔴 2026-11-13 补守卫老家（Qoder Desktop 实跑逮出·双向失真第 6 例）：本发现面此前
    #   不含 `脚本中心/守卫`——而守卫恰恰住这里。实测后果两头都错：
    #     ①假死：该目录下 **60 件**真实注册了 --self-test/--selftest 的夹具，从未被任何
    #        排期消费者跑过（含 shell_cjk_guard 29 例）——"有自测≠有人跑"在本体最核心的
    #        载体上整块成立；
    #     ②假报警：差集把这 60 件连同其余共 **123 件**一起报成「无 self-test」，
    #        引着人去补夹具而不是去修发现面（分母错·同 §3.0 纪律①的病，病灶不同）。
    #   ⇒ 发现面按目录结构声明，新增夹具自动入册（本文件既有纪律·此前漏了最大的一块）。
    os.path.join(BASE, "脚本中心", "守卫"),
    # 🔴 2026-12-06 B-2 接线（Stop 家族体检专项卡批 A·§3.0·5「写了入口≠能被体检」）：
    #   发现面不含 `脚本中心/记忆蒸馏/`——而 Stop 链上的 feedback_detect.py 恰恰住这里。
    #   实测后果与 11-13 补「守卫老家」时同型：该目录 32 件 .py 中 9 件真实注册了
    #   --self-test/--selftest/--selfcheck（含上轮刚补的 feedback_detect E2E 入口腿），
    #   全部不在 [A] 发现面 → `--only feedback_detect` 报「⚪ 单件未命中·不判红」，
    #   腿有牙但没人看（假死）。根按目录结构声明，新增夹具自动入册（本文件既有纪律）。
    os.path.join(BASE, "脚本中心", "记忆蒸馏"),
    # 🔴 2026-12-06 B-2 同族接线（第三例＝件住在声明域里却整块不在体检面）：
    #   `脚本中心` 根目录本身此前不在 SCAN_ROOTS，而扫描域 SSOT（守卫/guard_scan_domain_ssot.py
    #   L95 DOMAINS 首项）早已把它声明为守卫载体域（"插件取件面"）。后果实测：链上 Stop 件
    #   audit_search_kb.py 与 platform_adaptation_check.py（根副本）真实注册了 --self-test 却有
    #   写无跑——`--only` 报 ⚪ 单件未命中·不判红＝假死（同 11-13 补「守卫老家」那次的病）。
    #   加根后的面数／红件数⛔不在本注释记快照数——手抄数字自己就成了第三本账（2026-12-06 独立
    #   复核实测：本注释旧值与该件两种口径的实跑读数都不符）。要现值就跑取数口，别信注释：
    #     面项数    python3 guard_selftest_check.py --list | grep -cE '^\[[ABCD]\]'
    #     分面计数  同上管道换 grep -c '^\[A\]'／'[C]'／'[D]'（[D] 受 72h 新鲜窗浮动，跨日必变）
    #     红件与因  python3 guard_selftest_check.py --strict（默认 TIMEOUT_DEFAULT=300；⛔传
    #              --timeout 30 会把慢件压成假红·已踩），逐件判定行即真值；⛔靠排除表压数（藏＝假绿）
    #   新根带出的红里含既有债（件对 HEAD 零改动，只是此前从没被跑过＝假死转显形），逐件归因
    #   以那次 --strict 输出为准，本文件不缓存结论数。
    #   聚合器自身由 realpath 自指排除（L445/454），根内软链重复项由 realpath 去重（L488-495），
    #   ⛔自跑、⛔双计（实测 `脚本中心/card_id_guard.py` 软链未另计一项）。
    #   注：本根与 [C] 面 `C_ROOTS`（L216）此前已声明的 `脚本中心` 对齐——⛔两根表口径分叉。
    os.path.join(BASE, "脚本中心"),
]
# ── [D] 包面副本面（v0.3.8·2026-12-03 投影对守卫自身的自指损坏根治）──
# 病根：包面是**变换后的副本**，其自测此前不在任何执行消费者眼里。实测
#   `devtools_single_source_guard.py` 三面因投影链把 `_DEIDENT_MAP` 明文改到定义体（「你」条
#   被换成「你」＝归一表在包内失效）＋把夹具路径折成同串，12:31 起三面 47/48 ❌ F42，
#   **持续约 20 分钟无人知**——源件全绿，而规范 §四 该聚合器挂载＝「按需」＝没有排期会跑面。
# 为什么不是「把三面目录加进 SCAN_ROOTS」：实测 references/{scripts,hooks,digital-twin/devtools}
#   共 .py 780 件、含自测入口 **298 件**，而现面 [A]+[C] 全量 162 项已需十几分钟
#   ⇒ 直接灌进扫描域＝把排期引爆（假死换了个死法）。取舍＝**新鲜窗 ＋ 单轮预算 ＋ 未覆盖显形**：
#   刚被投影改过的面风险最高（本例正是 12:31 新投影），故按 mtime 取新、跑满预算即停，
#   剩余一律计 ⚪ 未覆盖（未测≠通过，§3.0·5），⛔把「没跑」读成「已核」。
# 面配对**从投影契约派生**（v0.3.9 改法，⛔把包路径与件名硬编进本件）：mirror-manifest 的
#   src↔pkg 条目是「谁是谁的包面」的唯一真源。硬编三目录的实测代价——带自测入口的包面共
#   **401 件、分布在 12+ 个目录**（含 `adapters/antigravity/hooks`、`adapters/qodercn/hooks`、
#   `references/scripts/buluotuo-release-sync` 等），三目录既漏（适配器钩子面不在内）又是跨树
#   第二本账，且 manifest 增删条目后本件不会跟着变＝「登记面落后＝假绿」的自身复发。
TOOLCHAIN_DIR = os.path.join(DEV, "buluotuo-release-sync")
MANIFEST = os.path.join(TOOLCHAIN_DIR, "mirror-manifest.json")
FACE_FRESH_H = float(os.environ.get("BLUOTUO_SELFTEST_FACE_FRESH_H", "72"))
FACE_BUDGET_S = float(os.environ.get("BLUOTUO_SELFTEST_FACE_BUDGET_S", "180"))
# 逐面耗时告警阈值：沿用 `changelog-guard/registry_guards.sh` 的「性能回归须显形」口径
#   （该件 GUARD_TIMEOUT 默认 20s 硬预算＋超时打 ⚠️），本面按更严的 10s 先警，⛔静默变慢。
FACE_SLOW_S = float(os.environ.get("BLUOTUO_SELFTEST_FACE_SLOW_S", "10"))
FACE_OFF = os.environ.get("BLUOTUO_SELFTEST_NO_FACE") == "1"
_face_stat = {"found": 0, "stale": 0, "over_budget": 0, "ran": 0, "sec": 0.0, "noflag": 0,
              "narrowed": 0, "manifest": "unknown", "noobj": 0, "slow": 0,
              "root": None, "pollute": 0, "cache": 0}
# [C] pytest 裸夹具发现域（v0.3.2·2026-10-10 Loop反哺：17件 test_*.py 夹具因本机无执行器从未被跑=结构性静默）
C_ROOTS = [
    os.path.join(BASE, "脚本中心"),
    DEV,
    os.path.join(BASE, "技能配置"),
    os.path.join(BASE, "数字分身", "数字分身脚本"),
    os.path.join(BASE, "数字分身", "scripts"),
    os.path.join(BASE, "脚本中心", "分身"),  # 2026-11-03 同上·[C] 面同步
    # 2026-11-03 摘除：路由双真身归一后该分支已退役（§13.6 历史文件边界·⛔不追迁移）
]
_C_PY_CHOICE = {}
_PYTEST_PROBE_CACHE = {}   # v0.3.5：按候选解释器逐个探 pytest（聚合解释器一票否决=旧 fail-open 余毒——文件本地 venv 有 pytest 也被连坐 SKIP）
def _venv_python(venv_dir):
    rel = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python3")
    return os.path.join(venv_dir, *rel)


PYTEST_VENV_FALLBACK = _venv_python(os.path.join(BASE, "脚本中心", ".venv-pytest"))  # v0.3.5 已知回退位（2026-11-03 皮叔令「建议B·愿景最优解」·gitignore **/.venv*/ 覆盖·删目录即回滚）
_C_SEEN_HASH = set()   # 2026-11-03：同内容多副本去重（54 条 CI 镜像收敛为 1）
_C_DUP_N = [0]
MISMATCH_REGISTRY = []   # 名字像测试但既无 def test_ 也无 __main__：登记错配（⛔不计❌·单独显形）
C_SKIP_SEG = ("/.venv", "/node_modules", "/_vendored/", "/site-packages", "/extensions/", "/记忆琥珀/", "/_archive/", "/归档/", "/tests/")
LOG = os.path.join(BASE, "脚本中心", "logs", "guard_selftest_check.log")  # 2026-11-03 路径同源回扫补漏：原 join(DEV,"logs") 变量拼接形态逃过字面串终扫；本件 makedirs 曾于 11:37 把已删旧目录重建（=铁律-005⑧ 现场复现）
TIMEOUT_DEFAULT = 300   # 2026-11-13 由 60 上调：发现面补宽 `脚本中心/守卫` 后首次实跑，
                        # path_landing_truth_guard --self-test 24/24 全过却耗 203s → 被 60s
                        # 上限判 ❌超时。上限只兜"挂死拖垮调用方"，不该把"慢而全绿"制造成
                        # 假红（假红仪器的代价是所有人从此不信红灯）。
SELF_VERSION = "v0.3.12"  # 打印位唯一真源（与 docstring 首行同源·⛔不在 print 里另写死）

# v0.3.6（2026-11-03·注册表§12.4 三分支落地补做）：--only <名> 单件收窄——
#   registry v1.2.216 声称「聚合器 v0.3.0(--only)+zcode v0.3 三分支」已落地，实查主文件/.bak/发布库镜像
#   均无此件=文档虚报、代码欠账（ZCode postedit 全量 121s>60s 预算超时吞反馈的案犯）。本轮补做本体。
# v0.3.5（同日·pytest 可用性逐件探测+.venv-pytest 回退位·聚合解释器一票否决废除·夹具+2 例）
# v0.3.4（同日·「没跑」冒充「跑过」fail-open 收口：[C] 发现脱离 pytest 门+缺执行器显式⏭️+verdict 注记+--self-test 夹具）
# v0.3.3（同日S8：[C]tests段off-by-one修正+第三方pip依赖域剔除·deepseek/pyJianYingDraft 8件出网）
# v0.3.2（同日①批：数字分身域入网+[C]pytest裸夹具批跑）
# v0.3.1（同日R3补刀：--selftest拼写族/R-B业务参数门/差集CJK/版本同源）
# v0.3.0（2026-10-10·clock-loop 自检接线对账 Loop 反哺·两病同治）：
#   ①结构性盲区：旧 SELFTEST_RE 只认 self[-_]test，对 --selfcheck 族全盲（实锤：候选140件中
#     45% 自检入口吃不到，position3/heartbeat/inject 族均在盲区）。现扩族 self[-_]test|selfcheck；
#     --check-only 不纳入自动执行（语义可能是产品模式非自检·P10待人工复核，宁漏不假跑）。
#   ②假发现：旧判据整文件正则把注释/函数名里的 self-test 字样当真入口（实锤：末run 3 件
#     unrecognized arguments 假红）。现收紧：旗须出现在参数解析语境行（add_argument/==/in/case/argv），
#     纯注释行剔除；执行命令按件选旗。
# 痕迹粗筛（差集检测兼容用；真入选以 detect_entry_flag 为准）
SELFTEST_RE = re.compile(r'self[-_]?test|selfcheck', re.IGNORECASE)
_SELF_FLAG_LINE = re.compile(
    # v0.3.1 R-B：add_argument 须是开关形态（带action/nargs，或120字符内无default=）——
    # 业务参数型 --selfcheck（shadow_append案：default="—"的内容字段）不再算自检入口
    r'(?:add_argument\(\s*["\']--?(?:self[-_]?test|selfcheck)["\'](?![^)]{0,120}default=)[^)]{0,120}(?:action|nargs)'
    r'|add_argument\(\s*["\']--?(?:self[-_]?test|selfcheck)["\']\s*\)'
    r'|["\']--?(?:self[-_]?test|selfcheck)["\']\s+in\s'
    r'|(?:==|!=)\s*["\']--(?:self[-_]?test|selfcheck)'
    r'|["\']--?(?:self[-_]?test|selfcheck)["\']\s*(?:==|in\b)'
    r'|\bin\s*\([^)]{0,80}--(?:self[-_]?test|selfcheck)'
    r'|argv[^\n]{0,50}--?(?:self[-_]?test|selfcheck)'
    r'|--(?:self[-_]?test|selfcheck)[^)\s]*\)'
    r'|case[^\n]{0,40}--?(?:self[-_]?test|selfcheck))', re.IGNORECASE)


def detect_entry_flag(text):
    """返回该文件真实注册的自检旗（'--self-test'/'--selfcheck'/None）；纯注释行不算。

    2026-11-03 收紧（bp_factory 假发现实证）：原只排注释行，仍把 `run([py,"x.py","--selfcheck"])`
    这类**调用点实参**当自身入口 → 送聚合器后必报 unrecognized arguments。现要求旗出现在
    argparse 注册或 argv 分支语境里（add_argument / sys.argv / argv[ / in argv）。"""
    best = None
    for ln in text.splitlines():
        if ln.lstrip().startswith("#"):
            continue
        if not re.search(r"add_argument|sys\.argv|argv\[|in argv", ln):
            continue   # 2026-11-03：非注册/判分支语境 = 调用点实参，不算自身入口
        if _SELF_FLAG_LINE.search(ln):
            low = ln.lower()
            m = re.search(r"--(?:self[-_]?test|selfcheck)", low)
            if m and "test" in m.group(0):
                return m.group(0)          # --self-test / --selftest / --self_test 原样回传
            if m:
                best = best or m.group(0)  # --selfcheck
    return best


def _pick_python(test_path, src_text):
    """2026-11-03 新增（根治"用错解释器判红"）：为测试件选解释器。
    序：①向上找 .venv*/venv 并按平台选 python3/python.exe ②源文提到 sentence_transformers/torch 时用引擎 venv
    ③回退当前解释器。选择结果写进日志，⛔不静默换解释器。"""
    d = os.path.dirname(os.path.abspath(test_path))
    for _ in range(8):
        if not (d + os.sep).startswith(BASE + os.sep):
            break   # 2026-11-03 修（实跑自暴）：无边界向上会越过仓根找到 ~/.venv-html-to-docx
                    #   等**无关项目环境**，把两个本该绿的件判红（AttributeError / No module pytest）
        try:
            for name in sorted(os.listdir(d)):
                # v0.3.6 自坑根治（本轮 --strict 实跑实锤）：.venv-pytest 是**执行器位**不是项目环境——
                # 若被上行扫描认领，脚本中心/** 全部 test 件的解释器会被切到无 PyYAML 的执行器 venv，
                # 用环境差异制造假红（实测连坐 install_scripts mini-YAML 分支缺陷显形）。
                if os.path.join(d, name) == os.path.dirname(os.path.dirname(PYTEST_VENV_FALLBACK)):
                    continue
                if name.startswith(".venv") or name == "venv":
                    py = _venv_python(os.path.join(d, name))
                    if os.path.isfile(py):
                        return py, "venv:" + os.path.join(os.path.basename(d), name)
        except Exception:
            pass
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    if any(k in src_text for k in ("sentence_transformers", "torch", "onnxruntime")):
        eng = _venv_python(os.path.join(BASE, "脚本中心", "知识联邦引擎", ".venv-st"))
        if os.path.isfile(eng):
            return eng, "engine-venv"
    return sys.executable or "python3", "system"

def _has_pytest_for(py):
    """v0.3.5：候选解释器的 pytest 可用性直探（缓存·subprocess import 判 rc，⛔不信聚合解释器）。"""
    if py not in _PYTEST_PROBE_CACHE:
        try:
            _PYTEST_PROBE_CACHE[py] = subprocess.run(
                [py, "-c", "import pytest"], capture_output=True, timeout=15).returncode == 0
        except Exception:
            _PYTEST_PROBE_CACHE[py] = False
    return _PYTEST_PROBE_CACHE[py]

def _resolve_pytest_interpreter(py, why):
    """返回 (实际执行解释器, 选择理由, pytest可用)。候选缺 pytest→试已知回退位 .venv-pytest；
    仍缺→如实报不可用（该件走 _c_route 无 pytest 分支，⛔不静默降格）。"""
    if _has_pytest_for(py):
        return py, why, True
    if os.path.isfile(PYTEST_VENV_FALLBACK) and _has_pytest_for(PYTEST_VENV_FALLBACK):
        return PYTEST_VENV_FALLBACK, why + "+pytest-venv", True
    return py, why, False

def _only_select(items, pat):
    """--only 单件收窄（v0.3.6·§12.4 三分支判据本体·TRUTH_OF 在此）：
    返回 (mode, subset)：
      empty    → 命中 0 =被编件无在册自测约定 → 调用方 ⚪ 放行（⛔不判红）
      primitive→ 命中≥2 且同名多副本 = 公共原语 → 退全量回归（§12.4 ②口径）
      single   → 否则取命中子集（秒级反馈）"""
    hits = []
    for it in items:
        b = os.path.basename(it[1])
        if b == pat or b.startswith(pat.rsplit(".", 1)[0]) or pat in it[1]:
            hits.append(it)
    if not hits:
        return "empty", []
    names = {os.path.basename(p) for _t, p, _c in hits if _t != "D"}
    # v0.3.8：[D] 是**同一个守卫的包面副本**，不参与「同名多副本＝公共原语」判定——
    #   否则 --only 某守卫（源 1 件＋面 3 件）会被误判成原语而退全量（十几分钟），
    #   恰恰废掉 §12.4 分支①「改守卫秒级反馈」的本意。
    core = [it for it in hits if it[0] != "D"] or hits
    if len(core) >= 2 and len(names) == 1:
        return "primitive", items
    return "single", hits

def _c_route(src_text, has_pytest):
    """[C] 分流判据（v0.3.4·TRUTH_OF：分流唯一在此，discover 与 --self-test 共用）：
    有 pytest：def test_→pytest；否则 __main__→直跑；两者皆无→mismatch。
    无 pytest：__main__→直跑（自带 runner 的脚本式自测件，⛔不陪 pytest 缺席一起失踪）；
              否则 def test_→skip_pytest（真 pytest 型缺执行器→cmd=None 显式 ⏭️）；
              两者皆无→mismatch。"""
    _is_pytest = bool(re.search(r"^\s*def test_", src_text, re.M))
    _has_main = "__main__" in src_text
    if has_pytest:
        if _is_pytest:
            return "pytest"
        if _has_main:
            return "direct"
        return "mismatch"
    if _has_main:
        return "direct"
    if _is_pytest:
        return "skip_pytest"
    return "mismatch"


def _c_pick(test_path, src_text, has_pytest):
    """（解释器, 选择理由, 分流）联合决定（v0.3.6 二次自坑根治）：
    pytest 回退位**只给真需要 pytest 的件用**——旧接线在分流前统一换解释器，
    把直跑型件也切到 .venv-pytest（无 PyYAML），用执行器环境差异制造假红（实锤：
    test_system_file_targets 直跑绿、聚合红）。has_pytest=None 生产态探测+按需回退；
    True/False 为夹具显式注入位（False=全域无 pytest 且不启用回退，判据可分离）。"""
    _py, _why = _pick_python(test_path, src_text)
    _av = _has_pytest_for(_py) if has_pytest is None else has_pytest
    _route = _c_route(src_text, _av)
    if _route == "skip_pytest" and has_pytest is None:
        _py2, _why2, _ok = _resolve_pytest_interpreter(_py, _why)
        if _ok:
            return _py2, _why2, "pytest"
    return _py, _why, _route

def _discover_c(items, c_roots, has_pytest, seen):
    """[C] 裸夹具发现+分流（v0.3.4：恒扫描——「没跑」与「跑过没事」分码；
    v0.3.5：has_pytest=None 生产态逐件探测解释器 pytest 可用性（含 .venv-pytest 回退），
    True/False 为夹具显式注入位）。"""
    for cr in c_roots:
        if not os.path.isdir(cr):
            continue
        for dirpath, dirnames, filenames in os.walk(cr):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("__pycache__", "node_modules", "logs", "cache")]
            # v0.3.3：tests 段判定修正——dirpath 恰以 /tests 结尾时旧写法漏剔（off-by-one·
            # 本行缺陷由 [C] 首跑逮住：deepseek-harness sdk/tests 第三方件入网=仪器自犯其病·登记自证律实证）
            _dp = dirpath + "/"
            if any(seg in _dp for seg in ("/.venv", "/node_modules", "/_vendored/", "/site-packages", "/extensions/", "/记忆琥珀/", "/_archive/", "/归档/", "/tests/", "/deepseek-harness/", "/video-shotcraft", "/jianying-export/", "/blt-win-ci-")):
                # 2026-11-03：blt-win-ci-* 入豁免——CI 演练区的副本是**脱敏派生面**（含 [日记仓库] 等
                #   占位路径），物理不可执行，测它只会永红；活体同名件仍在册（覆盖不丢）。
                continue
            for f in filenames:
                if re.match(r"^(test_.+|.+_test|.+_selftest)\.py$", f):
                    _fp = os.path.join(dirpath, f)
                    # 2026-11-03 根治（体检红账 70 条定性结论）：[C] 面原按文件名一律送 pytest，
                    #   而实测 17 个 test_*.py 里 def test_ 全为 0——它们是自带 __main__ 的
                    #   **脚本式自测件**（直跑本就绿），被 pytest 判"no tests ran/SystemExit"
                    #   ⇒ 长期假红。现按形态分流：pytest 型→pytest；脚本型→直跑；两者皆非→登记错配。
                    try:
                        _src = open(_fp, encoding="utf-8", errors="replace").read()
                    except Exception:
                        _src = ""
                    _h = hashlib.sha256(_src.encode("utf-8", "replace")).hexdigest()
                    if _h in seen:
                        _C_DUP_N[0] += 1
                        continue
                    seen.add(_h)
                    _py, _pywhy, _route = _c_pick(_fp, _src, has_pytest)
                    _C_PY_CHOICE[_fp] = _pywhy
                    if _route == "pytest":
                        items.append(("C", _fp, [_py, "-m", "pytest", "-q", "-p", "no:cacheprovider", _fp]))
                    elif _route == "direct":
                        items.append(("C", _fp, [_py, os.path.basename(_fp)]))
                    elif _route == "skip_pytest":
                        # 真 pytest 型且本机无 pytest=环境缺≠判据坏：入列 cmd=None，
                        # 运行期显式 ⏭️ 计数+明细（v0.3.2 log_line 空头承诺「见运行报告⏭️行」的兑现位）
                        items.append(("C", _fp, None))
                    else:
                        MISMATCH_REGISTRY.append(_fp)


_CHILD_EVENT_LOG = None


def _child_env():
    """v0.3.12：子自测进程的环境——证据账改道到本轮临时文件（自测的账与生产的账分开）。

    共享读取层 transcript_reader 的 EVENT_LOG 认环境变量 TRANSCRIPT_EVENT_LOG（缺省才是生产账）。
    自测用合成载荷跑真守卫，守卫如实记一条 transcript_path_missing，读账的人分不出这是测试。
    ⛔ 不去改生产账里已有的行：账是 append-only，谁来手改都是第二本账。
    """
    global _CHILD_EVENT_LOG
    if _CHILD_EVENT_LOG is None:
        _CHILD_EVENT_LOG = os.path.join(tempfile.mkdtemp(prefix="gst_events_"), "transcript_parse_events.jsonl")
    env = dict(os.environ)
    env["TRANSCRIPT_EVENT_LOG"] = _CHILD_EVENT_LOG
    return env


def discover():
    """返回 [(类型, 路径, 执行命令)]：A=内置 self-test 守卫；B=tests/run*.sh 夹具。
    ⛔ 排除自身（docstring 提及 self-test 会自指误发现·2026-08-22 首跑实证）。"""
    self_real = os.path.realpath(__file__)
    items = []
    # A. 内置 self-test 守卫（各扫描根两层深度：根 + 子目录 scripts/）
    candidates = []
    for root in SCAN_ROOTS:
        for pat in ("*.py", "*.sh", "*/*.py", "*/*.sh", "*/*/*.py", "*/*/*.sh"):
            candidates.extend(glob.glob(os.path.join(root, pat)))
    for p in sorted(set(candidates)):
        rp = os.path.realpath(p)
        if rp == self_real:
            continue
        if "/tests/" in p or "/__pycache__/" in p or ".bak" in p or "/logs/" in p:
            continue
        try:
            with open(p, encoding="utf-8", errors="ignore") as f:
                # 整文件读取：Python 守卫的 --self-test 注册在 main()（文件尾部），
                # 原先只读头 20000 字节 ⇒ 有夹具却被判"无自测"（实锤 guard_doc_consistency.py 17 例）。
                # 读窗根治（2026-12-13 A/B）：400000 只是把同一缺陷推远到 1.28× 余量——
                # 在册最大件 312552 字节（skill_eval.py，持续增长），越线后"有夹具却判无自测"复发。
                # 存在性判据全集＝整件（守卫规范 §十五 律一①），且本件已整读，窗未省任何 IO。
                text = f.read()
        except Exception:
            continue
        if not SELFTEST_RE.search(text):
            continue
        flag = detect_entry_flag(text)
        if not flag:
            continue  # 入口语境收紧：注释/函数名字样不再算发现（v0.3.0 假发现根治）
        if p.endswith(".py"):
            items.append(("A", p, ["python3", p, flag]))
        else:
            items.append(("A", p, ["bash", p, flag]))
    # B. tests 夹具（run*.sh）
    for p in sorted(glob.glob(os.path.join(DEV, "**", "tests", "run*.sh"), recursive=True)):
        items.append(("B", p, ["bash", p]))
    # B'. 家族先例：l3 夹具目录无 tests/ 子层（本体即夹具目录）
    l3 = os.path.join(DEV, "l3_conclusion_guard_tests", "run.sh")
    if os.path.isfile(l3):
        items.append(("B", l3, ["bash", l3]))
    # C. pytest 裸夹具（v0.3.2 入网·v0.3.4 发现脱离 pytest 门·v0.3.5 可用性逐件探测，聚合解释器不再一票否决）
    _discover_c(items, C_ROOTS, None, _C_SEEN_HASH)
    _skipn = sum(1 for _t, _p, _c in items if _c is None)
    if _skipn:
        log_line(f"[C] {_skipn} 件真 pytest 型候选解释器均无 pytest=运行期显式 ⏭️（直跑型不受影响·v0.3.5 口径）")
    # D. 包面副本（v0.3.8·名单由 [A] 派生＋新鲜窗＋预算在主循环兜，见 _discover_d）
    _discover_d(items)
    # 去重
    seen, out = set(), []
    for t, p, cmd in items:
        rp = os.path.realpath(p)
        if rp in seen:
            continue
        seen.add(rp)
        out.append((t, p, cmd))
    return out


def face_pairs_from_manifest(path=None, base=None):
    """从投影契约 `mirror-manifest.json` 取 src→[pkg…] 配对（[D] 面的唯一派生源）。

    返回 (status, pairs)，status 三态语义**必须分流**（⛔混档＝把判据失效读成无对象）：
      "ok"    → 正常，pairs 可用
      "n_a"   → 投影工具链整体不在位（装机端/异机·该目录本就不随包）＝⚪ 无对象，不计绿不计红
      "error:…" → 文件在却读不出/JSON 坏/零条目＝**判据失效**，调用方须计 🔴（⛔默默当无对象算绿）
    路径归一：manifest 的 src/pkg 混用绝对与 `~/` 两种形态、个别含 `//`，一律 expanduser+normpath。
    """
    p = path or MANIFEST
    toolchain = os.path.dirname(p)
    base = base or BASE
    if not os.path.isdir(toolchain) and not os.path.isfile(p):
        return "n_a", {}                       # 作者侧发布者工具目录未随包＝形态性不涉及
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return "error: %s" % type(e).__name__, {}
    entries = (data or {}).get("entries") or []
    pairs = {}
    for e in entries:
        s, n = e.get("src"), e.get("pkg")
        if not s or not n:
            continue
        sp = os.path.normpath(os.path.expanduser(s))
        if not sp.startswith(base + os.sep):
            continue                           # 他仓/他端条目不属本域
        pairs.setdefault(sp, []).append(os.path.normpath(os.path.expanduser(n)))
    if not pairs:
        return "error: 零配对", {}
    # 包面根 = 所有 pkg 条目的公共祖先（从契约派生，⛔按「安装包」字样猜路径＝第二本账）
    try:
        _face_stat["root"] = os.path.commonpath([f for v in pairs.values() for f in v])
    except ValueError:
        _face_stat["root"] = None
    return "ok", pairs


# ── 面执行污染闸（v0.3.10·2026-12-03 本批实证反哺）──
# 病灶：包面自测**会往包内写运行时件**。本轮全量 [D] 跑完，`references/{hooks,scripts,
#   digital-twin/devtools}/[记忆共享中心]/脚本中心/logs/` 下凭空多出 6 件
#   （persona_base_missing.log ×3 ＋ prompts_hook.jsonl ×3，mtime 与跑面时刻同秒），
#   `pkg_cleanliness_check.py` 随即把「进包卫生」判红——真实代价＝mirror-sync 进包卫生腿
#   打红、同步按失败返回（面已写却整体 FAIL，拦住跟源窗）＋发布树盘面积垢。
#   ⛔说成"污染会随安装包上机"：直读 `generate_release.py:268 ARCHIVE_EXCLUDE_DIRS` 含
#   `[记忆共享中心]`（:387 walk 生效）＝zip 不收（他窗 D17 卡同证）；不收 ≠ 可留。
# 判据取结构不取名词（⛔维护"会写文件的件名单"＝第二本账且必漂）：
#   「本面跑完后，面所在目录树新增了路径」＝该面自测有副作用。
# 处置＝隔离＋判红，⛔只擦不报（掩盖式修复会让问题在数据上消失）：
#   新件 cp 到 `记忆琥珀/包面污染隔离/<ts>/` 验字节数一致后原址删除（备份先行·⛔mv 冒充备份·
#   ⛔无留痕 rm），空目录自下而上摘除；该面由 ✅ 降 ❌ 并在明细点名件数与样例路径，
#   正解指向既有纪律（改件自清理，或经 `--skip` 显形——见本文件 §设计原则「SKIP 名单」）。
def _tree_snapshot(root):
    """目录树路径集合（含目录，目录以分隔符结尾）——跑面前后做差集用。"""
    out = set()
    if not root or not os.path.isdir(root):
        return out
    for dp, dn, fn in os.walk(root):
        # ⛔剪 __pycache__：跑面会在包内编译出 hook_protocol.cpython-311.pyc（实测 3 件），
        #   那正是 `pkg_cleanliness_check` 判红的同款污染——剪掉它＝检测腿自带盲区。
        dn[:] = [d for d in dn if d not in (".git", "node_modules", ".venv")]
        out.add(dp + os.sep)
        for f in fn:
            out.add(os.path.join(dp, f))
    return out


def _quarantine(new_paths, face_root, ts_dir):
    """把跑面新增的件搬进记忆琥珀留证，验字节数后原址删除；空目录自下而上摘除。

    返回 (moved, failed, kept_dirs)。⛔删前先备份；大小不符即保留原件并计入 failed。
    """
    moved = failed = caches = 0
    # 先摘 __pycache__ 子树：纯字节码派生件（删后由 .py 自动重生成）＝无需留证，整体 rmtree
    _cache_dirs = set()
    for x in new_paths:
        seg = x.rstrip(os.sep).split(os.sep)
        if "__pycache__" in seg:
            _cache_dirs.add(os.sep.join(seg[:seg.index("__pycache__") + 1]))
    for cd in sorted(_cache_dirs):
        if os.path.isdir(cd):
            shutil.rmtree(cd, ignore_errors=True)
            caches += 1
    for p in sorted(new_paths):
        if p.endswith(os.sep) or not os.path.isfile(p) or "__pycache__" in p.split(os.sep):
            continue
        rel = os.path.relpath(p, face_root)
        dst = os.path.join(ts_dir, rel)
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(p, dst)
            if os.path.getsize(p) == os.path.getsize(dst):
                os.remove(p)
                moved += 1
            else:
                failed += 1
        except OSError:
            failed += 1
    kept = 0
    for d in sorted((p for p in new_paths if p.endswith(os.sep)), reverse=True):
        try:
            os.rmdir(d.rstrip(os.sep))
        except OSError:
            kept += 1            # 非空（里面有他窗在飞件）＝保留不动，只报不删
    return moved, failed, kept, caches


def _face_pollution_verdict(details, idx, rel, n_new, moved, caches, failed, kept, qdir):
    """污染记账（v0.3.10b 分两档，判据＝新增件是不是**只能由该件自己负责**的写物）：

    ⚠️ 纯缓存档（moved=0 且 failed=0，只有 `__pycache__`）＝Python 解释器 import 时的固有
       编译产物（非该件自测设计缺陷；zip 亦按 ARCHIVE_EXCLUDE_DIRS 排除）⇒ 照清、照报，
       **⛔降红**——否则 22 个面每轮排期恒红＝狼来了（v0.2.3 strict 恒红不可用的同族教训）。
    🔴 写件档（留证 N>0 或隔离失败）＝该件自测往包内写日志/状态件且不自清理（真缺陷）
       ⇒ 原本 ✅ 的面**降 ❌**（⛔只擦不报＝掩盖式修复会让问题在数据上消失）。
    返回 (ok_delta, bad_delta)；原本已红/SKIP 的面不重复计红（一面一行红·防双计）。
    """
    _hard = bool(moved or failed)
    details.append(f"{'🔴' if _hard else '⚠️'} [D] {rel} 自测写包面：新增 {n_new} 路径"
                   f"（留证 {moved} 件＋缓存子树 {caches}·失败 {failed}·非空保留 {kept}）"
                   f"→ {os.path.relpath(qdir, BASE)}{'（写件＝降红）' if _hard else '（纯缓存＝只清不判红）'}")
    if _hard and 0 <= idx < len(details) and details[idx].startswith("✅ [D]"):
        details[idx] = details[idx].replace("✅ [D]", "❌ [D]", 1) + f" ＋🔴自测写包面 {n_new} 路径"
        return -1, 1
    return 0, 0


def _discover_d(items, stat=None, fresh_h=None, pairs=None, slow_s=None):
    """[D] 包面副本：面由 manifest 配对派生（⛔硬编目录·⛔另写清单＝第二本账）。

    只验「src 侧已在 [A] 判定为有自测」的件（入口语境复用 [A] 结论，⛔在此重判一次分叉口径）；
    [A] 排除运行中的自身是防 docstring 自指误发现，那条判据不动，但**自己的包面必须验**，
    故把自身路径补进候选（v0.3.8b 实测：不补时 `--only guard_selftest_check` 报 ⚪ 未命中，
    而它三面带着 T9/T16 预存红＝工具查不到自己）。三态计数：noobj（条目在册但落点缺／读不出）
    ＝ ⚪ 无对象；stale（窗外）／noflag（无真入口）＝ 未覆盖，⛔任一计过。
    """
    if FACE_OFF:
        return []
    stat = _face_stat if stat is None else stat
    fresh_h = FACE_FRESH_H if fresh_h is None else fresh_h
    if pairs is None:
        st, pairs = face_pairs_from_manifest()
        stat["manifest"] = st
        if st != "ok":
            return []
    elif stat.get("manifest") == "unknown":
        stat["manifest"] = "ok"
    srcs = {}
    for t, p, _c in items:
        if t == "A" and p.endswith(".py"):
            srcs.setdefault(os.path.normpath(os.path.abspath(p)), p)
    selfp = os.path.normpath(os.path.abspath(__file__))
    if selfp not in srcs and os.path.isfile(selfp):
        srcs[selfp] = selfp
    cand = []
    for sp in srcs:
        for face in (pairs.get(sp) or []):
            if not os.path.isfile(face):
                stat["noobj"] += 1             # 在册未落地＝该面无对象（⚪ 计数，⛔判红也⛔计绿）
                continue
            if os.path.realpath(face) == os.path.realpath(sp):
                continue                       # 软链＝单一真相源，源跑过即已覆盖
            try:
                age_h = (time.time() - os.path.getmtime(face)) / 3600.0
                with open(face, encoding="utf-8", errors="ignore") as f:
                    # 同上（2026-12-13 读窗 A/B 根治）：判的是「该面夹具是否注册」＝存在性命题，
                    # 上限窗只把假绿推迟到文件超 400KB 那天（实测最大 312552·余量 1.28×）。
                    text = f.read()
            except OSError:
                stat["noobj"] += 1
                continue
            stat["found"] += 1
            if age_h > fresh_h:
                stat["stale"] += 1             # 窗外＝未跑，⛔读成已核
                continue
            flag = detect_entry_flag(text) if SELFTEST_RE.search(text) else None
            if not flag:
                stat["noflag"] += 1            # 注释/调用点字样不算资产（与 [A] 同源收紧）
                continue
            cand.append((age_h, face, flag))
    cand.sort()                                # 新鲜投影先跑（改坏的风险面在最前）
    added = []
    for _age, p, flag in cand:
        cmd = ["python3", p, flag]
        items.append(("D", p, cmd))
        added.append((p, cmd))
    return added


def log_line(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} {msg}\n")
    except Exception:
        pass


def extract_registry_guards():
    """
    从守卫编写规范注册表提取所有登记的守卫文件名（v0.2 差集检测）
    
    Returns:
        set of 守卫文件名（如 {'session_memory_quality_guard.py', 'dsh_session_anomaly_guard.py', ...}）
    """
    registry_path = os.path.join(
        BASE, "记忆蓝图", "04_系统文件设计", "布洛陀脚本架构设计哲学", "守卫编写规范.md"
    )
    guards = set()
    try:
        with open(registry_path, encoding="utf-8") as f:
            for line in f:
                # 匹配注册表行：| xxx.py | 或 | xxx.sh |
                # 注册表格式：| 守卫文件名 | 辖区 | ...
                m = re.match(r'^\|\s*([a-zA-Z0-9_\u4e00-\u9fff-]+\.(?:py|sh))\s*\|', line)
                if m:
                    guards.add(m.group(1))
    except Exception as e:
        log_line(f"[WARN] 读取注册表失败: {e}")
    return guards


def fixture_covered_guards(items):
    """B 类夹具所覆盖的守卫文件名（v0.2.2·§3.0·5 二选一语义闭环：夹具也算已自测）。

    v0.2.1 缺陷：discovered 只收夹具脚本 basename（run_tests.sh），不映射到它覆盖的守卫
    （changelog_guard.sh），导致有夹具的守卫被误报"无 self-test 违反"。
    推导规则：夹具目录及其父目录内的 .py/.sh 守卫，文件名（kebab↔snake 归一后）
    与目录名互相包含即视为该夹具覆盖——changelog-guard/tests/ → changelog_guard.sh ✓，
    l3_conclusion_guard_tests/ → ~~l3_conclusion_guard.py~~ ✓（该守卫 2026-09-12 已全端下线·上例仅示匹配规则），同目录无关脚本不收。
    """
    covered = set()
    for t, p, cmd in items:
        if t != "B":
            continue
        d = os.path.dirname(os.path.realpath(p))
        for root in (d, os.path.dirname(d)):
            try:
                names = os.listdir(root)
            except OSError:
                continue
            dir_norm = re.sub(r"[\W_]", "", os.path.basename(root)).lower()
            if not dir_norm:
                continue
            for n in names:
                if not (n.endswith(".py") or n.endswith(".sh")):
                    continue
                if n.startswith("run") or ".bak" in n:
                    continue
                stem_norm = re.sub(r"[\W_]", "", n.rsplit(".", 1)[0]).lower()
                if not stem_norm:
                    continue
                if stem_norm in dir_norm or dir_norm in stem_norm:
                    covered.add(n)
    return covered


def self_test():
    """v0.3.4 自检夹具（负例证据验收·§原则3）：正例 2＋新行为例 2＋错配例 1＋端到端 3＋变异分辨 1。
    判据源=_c_route/_discover_c 本体（⛔夹具不复写逻辑）。"""
    import shutil
    import tempfile
    fails = []
    skips = []              # 2026-12-06 第三态：前置不可评估的例（⏭️·⛔不计绿⛔不计红）
    ran = [0]
    def check(cid, cond, note):
        print(("  ✅ " if cond else "  ❌ ") + cid + " " + note)
        ran[0] += 1                      # 分母派生自实跑次数（⛔"18 例"写死——旧写法在增腿后
        if not cond:                     # 就是分母双写死，报数与实物不符·同 autoclaw_gateway_guard
            fails.append(cid)            # 「分母双写死致恒红」同族）
    def skip_case(cid, note):
        """第三态（承 v0.3.4「没跑」与「跑过没事」分码同律·2026-12-06）：⏭️ 计入 ran（判定
        分支确实跑了），单列 skips，⛔进 fails、⛔不计绿——判定行必须把跳过数显形出来。"""
        print("  ⏭️ " + cid + " " + note)
        ran[0] += 1
        skips.append(cid)
    # 夹具前置可评估性（2026-12-06 包面三面 T9/T16 假红根治·⛔放宽断言/⛔删用例）：
    #   本文件 L147 `BASE = os.path.expanduser("[记忆共享中心]")`；包面三镜像是投影副本，同一行
    #   被改写成装机时才展开的占位符 `[记忆共享中心]`（实测镜像 L147 即此形，12-03 旧版镜像同形
    #   ⇒ 红非本轮引入）。作者机上跑镜像 ⇒ BASE 目录不可达 ⇒ PYTEST_VENV_FALLBACK
    #   （=BASE/脚本中心/.venv-pytest/bin/python3）恒 isfile=False ⇒ T9/T16 报的是**仪器前置**的红，
    #   不是被检逻辑的红。判据取真实语义（⛔匹配占位符字面串＝代理信号不占判据位）：
    #   BASE 不可达 且 回退位不在盘 ⇒ 该两例前置不可评估 → ⏭️ 显形跳过；
    #   BASE 可达而回退位缺 ⇒ 照判 ❌（保住「删 .venv-pytest 即回滚」这条真信号，⛔把真缺当跳过）。
    _fb_unevaluable = (not os.path.isdir(BASE)) and (not os.path.isfile(PYTEST_VENV_FALLBACK))
    # T1/T2 对照正例（pytest 在=既有行为原样）
    check("T1", _c_route("def test_a():\n    pass\n", True) == "pytest", "有pytest+def test_→pytest（对照·行为不变）")
    check("T2", _c_route('if __name__ == "__main__":\n    pass\n', True) == "direct", "有pytest+仅__main__→直跑（对照·行为不变）")
    # T3/T4 v0.3.4 新行为（旧版这两形态=整段脱面，⏭️0 假绿）
    check("T3", _c_route('if __name__ == "__main__":\n    pass\n', False) == "direct", "无pytest+仅__main__→直跑（不再陪 pytest 失踪）")
    check("T4", _c_route("def test_a():\n    pass\n", False) == "skip_pytest", "无pytest+真pytest型→显式SKIP（非静默）")
    check("T5", _c_route("x = 1\n", False) == "mismatch", "两者皆无→错配登记")
    # T6 端到端：tmp 树三件，无 pytest 分流
    tmpd = tempfile.mkdtemp(prefix="gst_selftest_")
    _saved_seen, _saved_mm, _saved_dup = set(_C_SEEN_HASH), len(MISMATCH_REGISTRY), _C_DUP_N[0]
    try:
        io_direct = os.path.join(tmpd, "test_directgst.py")
        io_pytest = os.path.join(tmpd, "test_pytestgst.py")
        io_odd = os.path.join(tmpd, "test_oddgst.py")
        for fn, body in ((io_direct, 'if __name__ == "__main__":\n    print("ok")\n'),
                         (io_pytest, "def test_a():\n    assert True\n"),
                         (io_odd, "HELPER = 1\n")):
            with open(fn, "w", encoding="utf-8") as f:
                f.write(body)
        _out = []
        _discover_c(_out, [tmpd], False, set())
        byname = {os.path.basename(p): cmd for _t, p, cmd in _out}
        check("T6a", byname.get("test_directgst.py") and "pytest" not in byname["test_directgst.py"], "端到端：直跑型=直跑cmd（非pytest）")
        check("T6b", "test_pytestgst.py" in byname and byname["test_pytestgst.py"] is None, "端到端：真pytest型=cmd None→运行期⏭️")
        check("T6c", io_odd in MISMATCH_REGISTRY[_saved_mm:], "端到端：错配型入 MISMATCH_REGISTRY")
    finally:
        _C_SEEN_HASH.clear(); _C_SEEN_HASH.update(_saved_seen)
        del MISMATCH_REGISTRY[_saved_mm:]
        _C_DUP_N[0] = _saved_dup
        shutil.rmtree(tmpd, ignore_errors=True)
    # T7 变异分辨（自证夹具不糊弄）：把 v0.3.4 的无 pytest 分支回退成 v0.3.3（一律送 pytest=有 __main__ 也判 skip）
    def _route_v033(src_text):
        return "pytest" if re.search(r"^\s*def test_", src_text, re.M) else ("pytest" if "__main__" in src_text else "mismatch")
    _old_missing = [_route_v033(s) for s in ('if __name__ == "__main__":\n pass\n', "def test_a():\n pass\n")]
    _new_missing = [_c_route(s, False) for s in ('if __name__ == "__main__":\n pass\n', "def test_a():\n pass\n")]
    check("T7", _old_missing != _new_missing and _new_missing[0] == "direct" and _new_missing[1] == "skip_pytest",
          "变异对照：v0.3.3 分流面必与 v0.3.4 不同（分辨条件在场·夹具非恒真）")
    # T8-T10 v0.3.5 回退链（probe 缓存注入·⛔不真起子进程保确定性）
    _saved_cache = dict(_PYTEST_PROBE_CACHE)
    try:
        _PYTEST_PROBE_CACHE.clear()
        _PYTEST_PROBE_CACHE["fake/withpytest"] = True
        _py, _why, _av = _resolve_pytest_interpreter("fake/withpytest", "system")
        check("T8", _av and _py == "fake/withpytest", "候选解释器自带 pytest→不回退")
        _PYTEST_PROBE_CACHE["fake/without"] = False
        _PYTEST_PROBE_CACHE[PYTEST_VENV_FALLBACK] = True
        _py, _why, _av = _resolve_pytest_interpreter("fake/without", "system")
        if _fb_unevaluable:   # 包面镜像态：回退位不可得是 BASE 占位符所致，非逻辑坏（见上判据注）
            skip_case("T9", "候选缺→.venv-pytest 回退命中（⏭️前置不可评估：BASE 不可达且回退位不在盘"
                            "·作者机 BASE 可达时照判 ❌/✅）")
        else:
            check("T9", _av and _py == PYTEST_VENV_FALLBACK and "+pytest-venv" in _why, "候选缺→.venv-pytest 回退命中")
        _PYTEST_PROBE_CACHE[PYTEST_VENV_FALLBACK] = False
        _py, _why, _av = _resolve_pytest_interpreter("fake/without", "system")
        check("T10", (not _av) and _py == "fake/without", "回退位也缺→如实报不可用（⛔不静默降格/不冒充核过）")
    finally:
        _PYTEST_PROBE_CACHE.clear(); _PYTEST_PROBE_CACHE.update(_saved_cache)
    # T11-T13 v0.3.6 --only 三分支（纯函数合成清单·⛔不依赖真盘）
    _fake = [("A", "/x/scripts/evidence_guard.py", ["c"]),
             ("A", "/y/scripts/orchestration_gate.py", ["c"]),
             ("A", "/p/hooks/anchor_reach_check.py", ["c"]),
             ("A", "/q/hooks/anchor_reach_check.py", ["c"])]
    _m, _s = _only_select(_fake, "evidence_guard.py")
    check("T11", _m == "single" and len(_s) == 1, "--only 单命中→single 子集（秒级反馈）")
    _m2, _s2 = _only_select(_fake, "anchor_reach_check.py")
    check("T12", _m2 == "primitive" and len(_s2) == len(_fake), "--only 同名多副本→primitive 退全量")
    _m3, _s3 = _only_select(_fake, "zzz_no_such.py")
    check("T13", _m3 == "empty" and _s3 == [], "--only 0 命中→empty（调用方 ⚪ 放行·⛔不判红）")
    # T14 v0.3.6 执行器位不认项目环境（自坑负例：脚本中心/.venv-pytest 曾被上行扫描认领，
    # 把 脚本中心/** 全体 test 件解释器切到无 PyYAML 的执行器 venv=环境差异造假红）
    _pyT14, _whyT14 = _pick_python(os.path.join(BASE, "脚本中心", "守卫", "any_test_x.py"), "")
    check("T14", PYTEST_VENV_FALLBACK != _pyT14 and ".venv-pytest" not in _whyT14,
          "_pick_python 跳过执行器位 .venv-pytest（候选=" + _whyT14 + "）")
    # T15-T16 v0.3.6 二次自坑负例：直跑型不得被 pytest 回退位换解释器（聚合红/直跑绿案复现防御）
    _saved_cache2 = dict(_PYTEST_PROBE_CACHE)
    try:
        _PYTEST_PROBE_CACHE.clear()
        _PYTEST_PROBE_CACHE[sys.executable] = False
        _PYTEST_PROBE_CACHE[PYTEST_VENV_FALLBACK] = True
        _tmpf = "/tmp/gst_fixture_anchor/test_x.py"
        _pyd, _whyd, _rd = _c_pick(_tmpf, 'if __name__ == "__main__":\n    pass\n', None)
        check("T15", _rd == "direct" and _pyd == sys.executable, "直跑型保持原解释器（⛔不陪回退位连坐换环境）")
        _pyq, _whyq, _rq = _c_pick(_tmpf, "def test_a():\n    pass\n", None)
        if _fb_unevaluable:   # 同 T9：包面镜像态显形跳过（⛔把前置缺失误读成逻辑坏／⛔计绿）
            skip_case("T16", "真 pytest 型→回退位生效（⏭️前置不可评估：BASE 不可达且回退位不在盘）")
        else:
            check("T16", _rq == "pytest" and _pyq == PYTEST_VENV_FALLBACK, "真 pytest 型→回退位生效")
    finally:
        _PYTEST_PROBE_CACHE.clear(); _PYTEST_PROBE_CACHE.update(_saved_cache2)
    # ── T17–T27 v0.3.9 [D] 包面副本面（manifest 派生＋三态＋耗时）──
    _d_tmp = tempfile.mkdtemp(prefix="gst_face_")
    _src_d = os.path.join(_d_tmp, "src"); _f1 = os.path.join(_d_tmp, "scripts")
    _f2 = os.path.join(_d_tmp, "hooks"); _f3 = os.path.join(_d_tmp, os.path.join("digital-twin", "devtools"))
    for _dd in (_src_d, _f1, _f2, _f3):
        os.makedirs(_dd, exist_ok=True)
    _good = ('import argparse\np = argparse.ArgumentParser()\n'
             'p.add_argument("--self-test", action="store_true")\nprint("ok 3/3 通过")\n')
    _bad = ('import argparse\np = argparse.ArgumentParser()\n'
            'p.add_argument("--self-test", action="store_true")\nprint("结果: 2/3 通过")\n'
            'raise SystemExit(1)\n')
    _cmt = '# 这里提到 --self-test 只是注释，没有真入口\nprint("x")\n'
    _sp = os.path.join(_src_d, "gA.py")
    with open(_sp, "w", encoding="utf-8") as _fh:
        _fh.write(_good)
    _p1 = os.path.join(_f1, "gA.py")          # 新鲜好面
    _p2 = os.path.join(_f2, "gA.py")          # 新鲜坏面
    _p3 = os.path.join(_f3, "gA.py")          # 窗外面
    for _x, _txt in ((_p1, _good), (_p2, _bad), (_p3, _good)):
        with open(_x, "w", encoding="utf-8") as _fh:
            _fh.write(_txt)
    os.utime(_p3, (time.time() - 400 * 3600, time.time() - 400 * 3600))
    _nop = os.path.join(_f1, "gB.py")         # 仅注释含旗
    with open(_nop, "w", encoding="utf-8") as _fh:
        _fh.write(_cmt)
    with open(os.path.join(_src_d, "gB.py"), "w", encoding="utf-8") as _fh:
        _fh.write(_good)
    _di = [("A", _sp, ["python3", _sp, "--self-test"]),
           ("A", os.path.join(_src_d, "gB.py"), ["python3", os.path.join(_src_d, "gB.py"), "--self-test"])]
    _st = {"found": 0, "stale": 0, "over_budget": 0, "ran": 0, "sec": 0.0, "noflag": 0,
           "narrowed": 0, "manifest": "ok", "noobj": 0, "slow": 0}
    _pr = {os.path.normpath(os.path.abspath(_sp)): [_p1, _p2, _p3],
           os.path.normpath(os.path.abspath(os.path.join(_src_d, "gB.py"))): [_nop]}
    _added = _discover_d(_di, stat=_st, fresh_h=24, pairs=_pr)
    check("T17", _st["found"] == 4 and len(_added) == 2 and all(_t[0] == "D" for _t in _di[-2:]),
          f"[D] 面由 manifest 配对派生：在册计数与新鲜面带真入口旗（found={_st['found']} added={len(_added)}）")
    check("T18", _st["stale"] == 1 and _p3 not in [x for x, _c in _added],
          f"[D] 新鲜窗外只计未覆盖不跑（stale={_st['stale']}）")
    check("T19", _st["noflag"] == 1 and _nop not in [x for x, _c in _added],
          f"[D] 仅注释含旗的面不算资产（noflag={_st['noflag']}）")
    _rc_bad = subprocess.run(["python3", _p2, "--self-test"], capture_output=True, timeout=60).returncode
    with open(_p2, "w", encoding="utf-8") as _fh:
        _fh.write(_good)
    _rc_ok = subprocess.run(["python3", _p2, "--self-test"], capture_output=True, timeout=60).returncode
    check("T20", _rc_bad != 0 and _rc_ok == 0, f"[D] 端到端：坏面 rc={_rc_bad}≠0／同面改好 rc={_rc_ok}（红有牙·非恒红）")
    _saved_off = globals().get("FACE_OFF", False)
    try:
        globals()["FACE_OFF"] = True
        _st2 = dict(_st, found=0, stale=0, noflag=0, narrowed=0, noobj=0)
        check("T21", _discover_d([("A", _sp, ["c"])], stat=_st2, fresh_h=24, pairs=_pr) == []
              and _st2["found"] == 0, f"[D] 刹车停用→整面不跑且不计数（found={_st2['found']}）")
    finally:
        globals()["FACE_OFF"] = _saved_off
    # T24 配对源＝manifest（构造临时清单，⛔依赖真包路径）
    _mt_dir = os.path.join(_d_tmp, "toolchain"); os.makedirs(_mt_dir, exist_ok=True)
    _mt = os.path.join(_mt_dir, "mirror-manifest.json")
    with open(_mt, "w", encoding="utf-8") as _fh:
        json.dump({"entries": [{"id": "x", "src": _sp, "pkg": _p1},
                               {"id": "y", "src": _sp, "pkg": _p2},
                               {"id": "nope", "src": _sp, "pkg": os.path.join(_d_tmp, "gone.py")}]}, _fh)
    _st4 = {"found": 0, "stale": 0, "over_budget": 0, "ran": 0, "sec": 0.0, "noflag": 0,
            "narrowed": 0, "manifest": "unknown", "noobj": 0, "slow": 0}
    _a4 = _discover_d([("A", _sp, ["c"])], stat=_st4, fresh_h=24,
                      pairs=face_pairs_from_manifest(_mt, base=_d_tmp)[1])
    check("T24", _st4["found"] == 2 and len(_a4) == 2 and _st4["noobj"] == 1,
          f"[D] 配对取自 manifest 条目（found={_st4['found']} added={len(_a4)} noobj={_st4['noobj']}）")
    # T25 fail-closed：manifest 在但内容坏 ⇒ error（⛔读成无对象算绿）
    with open(_mt, "w", encoding="utf-8") as _fh:
        _fh.write("{ 这不是合法 JSON")
    _s5, _p5 = face_pairs_from_manifest(_mt, base=_d_tmp)
    check("T25", _s5.startswith("error") and _p5 == {}, f"[D] manifest 坏→判据失效而非无对象（status={_s5}）")
    # T26 n_a：工具链目录整体不在位 ⇒ ⚪ 不计红
    _s6, _p6 = face_pairs_from_manifest(os.path.join(_d_tmp, "no_such_dir", "mirror-manifest.json"),
                                        base=_d_tmp)
    check("T26", _s6 == "n_a", f"[D] 工具链不在位（装机端）→n_a ⚪（status={_s6}）")
    # T27 零条目亦属判据失效（在册却一条都配不上＝契约空转）
    with open(_mt, "w", encoding="utf-8") as _fh:
        json.dump({"entries": []}, _fh)
    _s7, _p7 = face_pairs_from_manifest(_mt, base=_d_tmp)
    check("T27", _s7.startswith("error"), f"[D] manifest 零配对→error（status={_s7}）")
    # T28 自身包面可查：[A] 排除自身时仍按配对验自己（v0.3.8b 结论在新机制下复验）
    _selfp = os.path.normpath(os.path.abspath(__file__))
    _st8 = {"found": 0, "stale": 0, "over_budget": 0, "ran": 0, "sec": 0.0, "noflag": 0,
            "narrowed": 0, "manifest": "ok", "noobj": 0, "slow": 0}
    _a8 = _discover_d([], stat=_st8, fresh_h=72, pairs={_selfp: [_p1]})   # 空 [A] 只靠自身名
    check("T28", len(_a8) == 1, f"[D] [A] 排除自身仍验自己的包面（added={len(_a8)}）")
    shutil.rmtree(_d_tmp, ignore_errors=True)
    # T22 --only 遇「源件＋同名多面」不得被误判成公共原语退全量（否则秒级反馈被废）
    _mf = [("A", "/s/guard.py", ["c"]), ("D", "/pkg/scripts/guard.py", ["c"]),
           ("D", "/pkg/hooks/guard.py", ["c"])]
    _mm, _ms = _only_select(_mf, "guard.py")
    check("T22",
          _mm == "single" and len(_ms) == 3, f"--only 单守卫含包面副本→single（mode={_mm} 命中={len(_ms)}）")

    # ── T29–T31 v0.3.10 面执行污染闸（本批实证反哺：跑面把 6 件运行时日志写进包内）──
    _pd = os.path.join(tempfile.mkdtemp(prefix="gsc_pollute_"), "face")
    os.makedirs(os.path.join(_pd, "keep"))
    with open(os.path.join(_pd, "keep", "tracked_ish.py"), "w", encoding="utf-8") as f:
        f.write("# 跑面前就存在的件，⛔被隔离腿碰掉\n")
    _p0 = _tree_snapshot(_pd)
    # 模拟一次「有副作用的自测」：写日志＋建运行时目录（与包内实测形态同构）
    os.makedirs(os.path.join(_pd, "[记忆共享中心]", "脚本中心", "logs", "runtime"), exist_ok=True)
    with open(os.path.join(_pd, "[记忆共享中心]", "脚本中心", "logs", "runtime", "x.log"), "w", encoding="utf-8") as f:
        f.write("2026-12-03T13:28:11 boom\n")
    with open(os.path.join(_pd, "[记忆共享中心]", "脚本中心", "logs", "prompts_hook.jsonl"), "w", encoding="utf-8") as f:
        f.write('{"k":1}\n')
    _p1n = _tree_snapshot(_pd) - _p0
    check("T29", len(_p1n) == 6 and any(x.endswith(".log") for x in _p1n),
          f"[D] 污染检测取结构不取件名（新增路径={len(_p1n)}）")
    _qd = os.path.join(_pd, "_quarantine_out")
    _mv, _fa, _kp, _ca = _quarantine(_p1n, _pd, _qd)
    _gone = not os.path.exists(os.path.join(_pd, "[记忆共享中心]"))
    _kept = os.path.isfile(os.path.join(_pd, "keep", "tracked_ish.py"))
    _evid = (os.path.isfile(os.path.join(_qd, "[记忆共享中心]", "脚本中心", "logs", "runtime", "x.log"))
             and os.path.isfile(os.path.join(_qd, "[记忆共享中心]", "脚本中心", "logs", "prompts_hook.jsonl")))
    check("T30", _mv == 2 and _fa == 0 and _gone and _evid,
          f"[D] 污染件先留证后原址删（moved={_mv} failed={_fa} 空链已摘={_gone} 证据在盘={_evid}）")
    # 负例腿（必不红）：无副作用的跑面不得被误伤——既有件一个都不能动
    _p2 = _tree_snapshot(_pd)
    _mv2, _fa2, _kp2, _ca2 = _quarantine(_p2 - _p2, _pd, os.path.join(_pd, "_none"))
    # T32 缓存分流：__pycache__ 子树整体摘除且**不留证**（纯派生件，删后由 .py 重生成）
    _cd = os.path.join(_pd, "__pycache__")
    os.makedirs(_cd, exist_ok=True)
    with open(os.path.join(_cd, "hook_protocol.cpython-311.pyc"), "wb") as f:
        f.write(b"x")
    _p3 = {os.path.join(_cd, "")} | {_cd + os.sep}
    _mv3, _fa3, _kp3, _ca3 = _quarantine(_p3, _pd, os.path.join(_pd, "_none2"))
    check("T32", _ca3 == 1 and not os.path.isdir(_cd) and not os.path.isdir(os.path.join(_pd, "_none2")),
          f"[D] pycache 走缓存分流（caches={_ca3} 子树已摘={not os.path.isdir(_cd)} 未建留证目录）")
    # T33 分档降级腿：写件档（留证>0）⇒ 绿面降红；纯缓存档（只 __pycache__）⇒ 只清不判红；
    #        原本已红的面 ⇒ 任何档都不重复计红（防双计）
    _dl = ["✅ [D] a.py :: 全过", "❌ [D] b.py rc=1 :: 红", "✅ [D] c.py :: 全过"]
    _o1, _b1 = _face_pollution_verdict(_dl, 0, "a.py", 8, 2, 1, 0, 0, _pd)      # 写件档
    _o2, _b2 = _face_pollution_verdict(_dl, 1, "b.py", 3, 1, 0, 0, 0, _pd)      # 已红面
    _o3, _b3 = _face_pollution_verdict(_dl, 2, "c.py", 2, 0, 2, 0, 0, _pd)      # 纯缓存档
    _hard_line = _dl[3].startswith("🔴") and "写件＝降红" in _dl[3]
    _cache_line = _dl[5].startswith("⚠️") and "纯缓存＝只清不判红" in _dl[5]
    check("T33", _o1 == -1 and _b1 == 1 and _dl[0].startswith("❌ [D]") and _hard_line
          and _o2 == 0 and _b2 == 0 and _dl[1].startswith("❌ [D]")
          and _o3 == 0 and _b3 == 0 and _dl[2].startswith("✅ [D]") and _cache_line
          and sum(1 for x in _dl if x.startswith("❌ [D]")) == 2,
          f"[D] 写件降红/纯缓存不判红/已红不双计（写件 ok{_o1}·已红 bad+{_b2}·缓存 ok{_o3}）")
    check("T31", _mv2 == 0 and _fa2 == 0 and _kept and not os.path.isdir(os.path.join(_pd, "_none"))
          and len(_tree_snapshot(_pd) - _p2) == 0,
          f"[D] 无新增即零动作·既有件未被牵连（moved={_mv2} 留证未建 且 keep 件在盘={_kept}）")

    if fails:
        _vd = f"❌ self-test 失败 {len(fails)} 例: {', '.join(fails)}"
    elif skips:   # 有例被跳过时⛔写「全过」（那是把没验的当验了）——改报「无红＋跳过清单」
        _vd = f"✅ self-test 无红（{ran[0]} 例·跳过 {len(skips)}：{', '.join(skips)}·⏭️不计绿）"
    else:
        _vd = "✅ self-test 全过（%d 例）" % ran[0]
    print("判定：" + _vd)
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description="守卫家族自测聚合元守卫（v0.2·差集检测）")
    ap.add_argument("--strict", action="store_true", help="任一红→exit 1（默认报告制 exit 0）")
    ap.add_argument("--skip", default="", help="跳过路径匹配此正则的自测（显形计数·不静默）")
    ap.add_argument("--list", action="store_true", help="只列发现清单不执行")
    ap.add_argument("--timeout", type=int, default=TIMEOUT_DEFAULT, help="单项超时秒数")
    ap.add_argument("--diff-only", action="store_true", help="只做差集检测（不执行自测）")
    ap.add_argument("--self-test", dest="self_test", action="store_true", help="自检夹具（例数由实跑计数在判定行打印·⛔此处不写死＝分母双写死同族）")
    ap.add_argument("--only", default="", help="单件收窄（§12.4 三分支：命中1=单件·同名多副本=退全量·0=⚪放行·供宿主即时闸用）")
    ap.add_argument("--only-classify", default="", help="只判 --only 的三分支归类不跑回归（打印 CLASSIFY mode=… hits=…·ZCode postedit 先问后跑用·v0.3.11）")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    items = discover()

    if args.only_classify:
        # v0.3.11（2026-12-26·ZCode）：即时闸先问分类再决定跑不跑。公共原语退全量要十几分钟，
        # 超过宿主给 PostToolUse 的预算，先问清楚才不会被宿主掐掉、反馈一条也送不到。
        _cm, _cs = _only_select(items, args.only_classify)
        print(f"CLASSIFY mode={_cm} hits={len(_cs)} name={args.only_classify}")
        return 0

    # v0.3.6：--only 三分支（即时闸秒级反馈·ZCode postedit 承载）
    only_mode = False
    if args.only:
        _mode, _subset = _only_select(items, args.only)
        if _mode == "empty":
            print(f"[guard_selftest_check {SELF_VERSION}] ⚪ 单件未命中（--only {args.only}：在册自测 0 项=无自测约定·§12.4 分支③·不判红）")
            log_line(f"[OK] --only {args.only} 未命中=⚪放行")
            return 0
        if _mode == "primitive":
            print(f"[guard_selftest_check {SELF_VERSION}] 🧩 公共原语（--only {args.only} 同名多副本）→ 退全量回归（§12.4 分支②）")
        else:
            print(f"[guard_selftest_check {SELF_VERSION}] 🔍 单件模式 --only {args.only}（命中 {len(_subset)} 项·即时反馈）")
        _d_before = sum(1 for _t, _p, _c in items if _t == "D")
        _d_after = sum(1 for _t, _p, _c in _subset if _t == "D")
        _face_stat["narrowed"] += _d_before - _d_after   # v0.3.8：单件收窄丢掉的面必须记账
        items = _subset
        only_mode = True

    # v0.2 差集检测：注册表登记 vs 自测清单的差=无自测守卫显形
    # v0.2.2 修正：--self-test 与 tests/ 夹具二选一（§3.0·5 原文）——夹具覆盖的守卫不算违反
    registry_guards = extract_registry_guards()
    discovered_guards = {os.path.basename(p) for t, p, cmd in items}
    no_selftest = registry_guards - discovered_guards - fixture_covered_guards(items)
    
    if args.diff_only:
        if no_selftest:
            print(f"[guard_selftest_check {SELF_VERSION}] 差集检测：{len(no_selftest)} 个守卫无 self-test")
            for g in sorted(no_selftest):
                print(f"  ⚠️ {g}")
        else:
            print(f"[guard_selftest_check {SELF_VERSION}] 差集检测：全部守卫均有 self-test ✅")
        return 1 if no_selftest else 0
    
    if args.list:
        for t, p, cmd in items:
            _cmd = ' '.join(cmd[1:]) if cmd else "(需 pytest·本机无执行器=运行期⏭️)"
            # 2026-12-06 补「真身」尾列（派工清单与面清单两本账的根治）：面内条目常以**软链路径**
            #   在册（如 脚本中心/tsl_closeout_guard.py → 分身/、~/.qoder/hooks/x → 守卫/），
            #   拿软链名去派工会把「真身已在册」误读成「漏检」（12-06 一轮 4 件点名里 2 件即此形）。
            #   ⛔动既有两列语义：`[面] 路径 → 命令` 逐字不变，只在**软链/父目录含软链**的行尾追加
            #   `  ≡真身 <绝对路径>`；非软链行尾串为空 ⇒ 旧输出逐字兼容（实跑比对：无尾串行数不变）。
            _rp = os.path.realpath(p)
            _tail = "" if _rp == os.path.abspath(p) else f"  ≡真身 {_rp}"
            print(f"[{t}] {os.path.relpath(p, DEV)}  →  {_cmd}{_tail}")
        print(f"共发现 {len(items)} 项自测资产")
        if _C_PY_CHOICE:
            _cnt = {}
            for _v in _C_PY_CHOICE.values():
                _cnt[_v.split(":")[0]] = _cnt.get(_v.split(":")[0], 0) + 1
            print("🧰 [C] 解释器选择：" + " · ".join(f"{k}={v}" for k, v in sorted(_cnt.items())))
        if _C_DUP_N[0]:
            print(f"📎 [C] 同内容多副本已去重 {_C_DUP_N[0]} 项（同一文件在包/CI 区多份镜像·计 1 不重复计红）")
        if MISMATCH_REGISTRY:
            print(f"📎 登记错配 {len(MISMATCH_REGISTRY)} 项（名字像测试但无 def test_ 且无 __main__·⛔不计入 ❌·需改名或补测试）：")
            for _m in MISMATCH_REGISTRY[:10]:
                print("    -", os.path.relpath(_m, BASE))
        if no_selftest:
            print(f"\n⚠️ 差集检测：{len(no_selftest)} 个守卫无 self-test（注册表有但自测清单无）")
            for g in sorted(no_selftest):
                print(f"  ⚠️ {g}")
        return 0

    skip_re = re.compile(args.skip) if args.skip else None
    ok = bad = skip = 0
    details = []
    for t, p, cmd in items:
        rel = os.path.relpath(p, DEV)
        if cmd is None:
            # v0.3.4：真 pytest 型且本机无 pytest=环境缺≠判据坏——显式 ⏭️，⛔不静默脱面
            skip += 1
            details.append(f"⏭️ [{t}] {rel} SKIP(真 pytest 型·本机无 pytest=未执行，非通过)")
            continue
        if skip_re and skip_re.search(rel):
            skip += 1
            details.append(f"SKIP [{t}] {rel}")
            continue
        # v0.3.8 [D] 单轮预算：跑满 FACE_BUDGET_S 即停剩余面，且**计 ⚪ 未覆盖**（⛔不脱面不计过）。
        #   --only 单件模式不受预算限（改守卫的人要的是自己那件的三面结论）。
        if t == "D" and not only_mode and _face_stat["sec"] >= FACE_BUDGET_S:
            _face_stat["over_budget"] += 1
            details.append(f"⚪ [D] {rel} 未跑（面预算 {_face_stat['sec']:.0f}s≥{FACE_BUDGET_S:.0f}s·未测≠通过）")
            continue
        # v0.3.10 污染闸：跑 D 面前先快照面所在目录（实测 1755 路径 walk=0.025s，可忽略）
        _pre = _tree_snapshot(os.path.dirname(p)) if t == "D" else None
        _di = len(details)
        _t0 = time.monotonic()
        try:
            # v0.2.4（实锤律+归因律）：字节流捕获 + errors="replace"，⛔ 不用 text=True。
            # 病根：macOS awk 多字节告警往 stderr 吐裸字节，text=True 严格解码抛
            # UnicodeDecodeError → 被下面 except 吞成 "❌ 异常" = 把聚合层自己的解码故障
            # 记在夹具头上（夹具实跑 20/20 绿）。假红比没门禁更糟。
            r = subprocess.run(cmd, capture_output=True, timeout=args.timeout, cwd=os.path.dirname(p), env=_child_env())
            out = (r.stdout or b"").decode("utf-8", "replace")
            errb = (r.stderr or b"").decode("utf-8", "replace")
            rc, tail = r.returncode, out.strip().splitlines()[-1:]
            tail = tail[0][:80] if tail else ""
            if rc == 77:
                # 2026-11-03 新增（根治"环境不具备被判红"）：约定 rc=77=SKIP（如需要本地服务/专用依赖），
                #   与"断言失败"分开计——环境缺 ≠ 判据坏（C259 能力边界写进读数·⛔不冒充核过）。
                skip += 1
                details.append(f"⏭️ [{t}] {rel} SKIP(rc=77·环境不具备) :: {tail}")
            elif rc == 0:
                # P0-1 三真律④ MUT 对账（2026-12-13·§3.9j）：stdout 含 MUT:FAIL ⇒ 即便 rc=0 判红
                #  （假绿防线·§3.9j ④「MUT:FAIL 供聚合器对账」）；无 MUT 行=⚪ 存量过渡（§3.9j 落地后
                #  新写回归钉逐步带标记·⛔存量无标记守卫一刀红=假红爆炸·v0.3.10b 分档同训）。
                #  MUT-REAL-HISTORY 标记（变异串=事故原文）同帧抓取供报告显形。
                if "MUT:FAIL" in out:
                    bad += 1
                    details.append(f"❌ [{t}] {rel} MUT 对账红：stdout 含 MUT:FAIL（rc=0 不可顶替·§3.9j 三真律④）")
                elif "MUT-REAL-HISTORY" in out:
                    ok += 1
                    _mh = next((l for l in out.splitlines() if "MUT-REAL-HISTORY" in l), "")[:80]
                    details.append(f"✅ [{t}] {rel} :: {tail} ｜ {_mh}")
                else:
                    ok += 1
                    details.append(f"✅ [{t}] {rel} :: {tail}")
            else:
                bad += 1
                err = (errb or out).strip().splitlines()
                errtail = err[-1][:120] if err else ""
                # P1-7 三分诊字段显形（2026-12-13·22 报告）：失败项报告必须带两对照字段——
                #   control_old_sha=旧件同机对照 / fill_state_rc=装机填充态对照；缺对照=「未定性」⛔结案「不是 bug」。
                details.append(f"❌ [{t}] {rel} rc={rc} :: {errtail}")
                details.append(
                    f"   ⚠️ 三分诊字段 [P1-7·§3.9j 同族纪律] {rel}: control_old_sha=未对照 fill_state_rc=未对照 "
                    "⇒ 定性=未定性（⛔「不是 bug」结案须补两对照证据）")
        except subprocess.TimeoutExpired:
            bad += 1
            details.append(f"❌ [{t}] {rel} 超时(>{args.timeout}s)")
        except Exception as e:
            bad += 1
            details.append(f"❌ [{t}] {rel} 异常: {type(e).__name__}: {str(e)[:120]}")
        if t == "D":
            _dt = time.monotonic() - _t0
            _face_stat["sec"] += _dt
            # v0.3.10 面执行污染闸：本面跑完，面所在目录树新增路径＝该面自测写包内
            _new = (_tree_snapshot(os.path.dirname(p)) - _pre) if _pre is not None else set()
            if _new:
                _qdir = os.path.join(BASE, "记忆琥珀", "包面污染隔离",
                                     datetime.now().strftime("%Y%m%d-%H%M%S") + "_" +
                                     os.path.splitext(os.path.basename(p))[0])
                _mv, _fa, _kp, _ca = _quarantine(_new, os.path.dirname(p), _qdir)
                _face_stat["pollute"] += 1
                _face_stat["cache"] += _ca
                _od, _bd = _face_pollution_verdict(details, _di, rel, len(_new), _mv, _ca, _fa, _kp, _qdir)
                ok += _od
                bad += _bd
            _face_stat["ran"] += 1
            # 逐面耗时读数（规范「验收必含耗时读数」＋registry_guards.sh 性能回归告警口径）
            if _dt > FACE_SLOW_S:
                _face_stat["slow"] += 1
                details.append(f"⚠️ [D] {rel} 耗时 {_dt:.1f}s 超预算阈值 {FACE_SLOW_S:.0f}s"
                               "——性能回归，须优化或移出本面（⛔静默变慢把省下的时间变成没人跑）")
            else:
                details.append(f"⏱ [D] {rel} 耗时 {_dt:.1f}s")

    # v0.3.8 [D] 面读数显形（含未覆盖，⛔只报跑过的数＝把没跑读成已核）
    _mst = _face_stat["manifest"]
    if FACE_OFF:
        print(f"🧭 [D] 包面副本：⏭️ 刹车 BLUOTUO_SELFTEST_NO_FACE=1 停用（本轮包面退化无人验·账要记在这行）")
    elif _mst == "n_a":
        print("🧭 [D] 包面副本：⚪ 无对象（投影工具链 `buluotuo-release-sync` 不在位＝装机端/异机"
              "形态，该目录不随包）——不计绿也不计红")
    elif _mst != "ok":
        bad += 1
        details.append(f"🔴 [D] 面配对判据失效（manifest {_mst}）⇒ 包面本轮**未被检查**，"
                       "⛔默默当无对象算绿（fail-closed）")
        print(f"🔴 [D] 包面副本：判据失效（manifest {_mst}）——已计入红项，不 credit")
    else:
        _uncov = (_face_stat["stale"] + _face_stat["over_budget"] + _face_stat["noflag"]
                  + _face_stat["narrowed"])   # noobj 不入未覆盖分母：它是"无对象"不是"该跑没跑"
        _closed = (_face_stat["found"] == _face_stat["ran"] + _uncov)
        print(f"🧭 [D] 包面副本：在册 {_face_stat['found']} 件·实跑 {_face_stat['ran']}"
              f"（面耗时 {_face_stat['sec']:.1f}s／预算 {FACE_BUDGET_S:.0f}s·新鲜窗 {FACE_FRESH_H:.0f}h"
              f"·配对源=mirror-manifest·{_mst}·超 {FACE_SLOW_S:.0f}s 慢面 {_face_stat['slow']}"
              f"·污染面 {_face_stat['pollute']}（含缓存子树 {_face_stat['cache']}）"
              f"·隔离根=记忆琥珀/包面污染隔离）"
              f"·未覆盖 {_uncov}（窗外 {_face_stat['stale']}·超预算 {_face_stat['over_budget']}"
              f"·无真入口 {_face_stat['noflag']}·单件收窄未跑 {_face_stat['narrowed']}"
              f"·条目在册而落点缺 {_face_stat['noobj']}）")
        if not _closed:   # 分母闭合自检：在册数必须等于「实跑＋各类未覆盖」之和
            print(f"   🔴 [D] 分母不闭合：在册 {_face_stat['found']} ≠ 实跑 {_face_stat['ran']}"
                  f"＋未覆盖 {_uncov}（差 {_face_stat['found'] - _face_stat['ran'] - _uncov} 件去向不明）")
        if _face_stat["stale"] or _face_stat["over_budget"] or _face_stat["narrowed"]:
            print("   ⚪ 未覆盖＝未测≠通过（§3.0·5）：放宽用 BLUOTUO_SELFTEST_FACE_FRESH_H / _BUDGET_S，"
                  "⛔把「没跑」写进结论")
        log_line(f"[D] 包面 在册{_face_stat['found']} 实跑{_face_stat['ran']} "
                 f"窗外{_face_stat['stale']} 超预算{_face_stat['over_budget']} "
                 f"无入口{_face_stat['noflag']} 收窄{_face_stat['narrowed']} "
                 f"闭合={'OK' if _face_stat['found'] == _face_stat['ran'] + _face_stat['stale'] + _face_stat['over_budget'] + _face_stat['noflag'] + _face_stat['narrowed'] else 'BAD'} "
                 f"面耗时{_face_stat['sec']:.1f}s")
    total = ok + bad
    if bad:
        verdict = f"{bad} 项红"
    elif skip:
        # v0.3.4：全绿话术带覆盖注记——「❌0」只证明跑过的项，⛔不证明发现面全部跑过
        verdict = f"全绿（⚠️ {skip} 项未跑·{skip} 项 SKIP≠已核·读数勿读成全覆盖）"
    else:
        verdict = "全绿"
    print(f"[guard_selftest_check {SELF_VERSION}] 自测资产 {len(items)} 项：✅{ok} ❌{bad} ⏭️{skip} —— {verdict}")
    for d in details:
        print("  " + d)
    
    # v0.2 差集检测结果（v0.3.6：单件模式不打差集——121 项存量欠账刷屏=秒级反馈的噪声反例·§12.4 相关性；
    #   日志仍全量留痕，差集独立通道 --diff-only 不受影响）
    if no_selftest and not only_mode:
        print(f"\n⚠️ 差集检测：{len(no_selftest)} 个守卫无 self-test（§3.0·5 纪律①违反）")
        for g in sorted(no_selftest):
            print(f"  ⚠️ {g}")
    
    log_line(f"[{'OK' if bad == 0 else 'BAD'}] 自测聚合 {len(items)} 项：✅{ok} ❌{bad} ⏭️{skip}")
    log_line("  " + " | ".join(details))
    if no_selftest:
        log_line(f"[WARN] 差集检测：{len(no_selftest)} 个守卫无 self-test: {', '.join(sorted(no_selftest))}")
    
    # v0.2 严格模式：差集非空也视为失败
    # v0.2.3 修正（ZCode·postedit 闸反哺）：strict 只看**执行红**（bad）——差集是历史欠账
    # （49 个存量无自测），计入 strict=欠账清零前 --strict 恒红=所有依赖方（zcode_config_guard
    # postedit 闸等）永久误报=闸不可用（狼来了）。差集显形已有独立通道（--diff-only 退出码）。
    return (1 if bad else 0) if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
