#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
三明智结论块封口（triwich_seal v1.6.9）—— 阶段3 物理锁层 + 决策卡回访挂载

v1.6.9（2026-12-25·Qoder Desktop·皮叔令「✓」=给 `滞留处置：` 补机械读取腿）：**规则有文本无消费者＝没规则**。
  v1.6.6 立的义务「读到红行那一轮须三选一出口，仍不动则在键文件写 `滞留处置：不动，理由…`」落地至今
  **零脚本读那一行**（当场自查：`grep -rn "滞留处置" scripts/` 无命中）——红行每轮显形、每轮被人眼跳过一次，
  正是 #C0145「告警没人接」+#C091「无人消费的记录是死数据」的现形。本批改：`record` 封口前算一次当前红级卡
  （复用筛查腿同一把尺：`_pending_items`/`_stall_flags` 抽取，⛔在封口处再写一遍判据），红行没在键文件被逐张
  点名即 `STALL-DISPOSITION:FAIL` 拒绝封口并给三态出口补法；无红行 `STALL-DISPOSITION:OK red=0`。
  机器行**成功也打印**（⛔只在失败时出声＝又一沉默尺）。边界：本腿只判"点没点名"，⛔评价理由文本质量
  （理由真假靠人审+抽检，脚本装评价=造第二裁判）；⛔不动 `no-op` 到期默认（v1.4.2 安全阀），
  升的是追账强度不是代裁权限。夹具 `tests/test_triwich_stall_disposition.py` 6 例（含"理由写了但没点名"必红）。

v1.6.8（2026-12-25·Qoder Desktop·皮叔令「按三明治推荐推进」=消费面读数一致性刀）：**一个语义四套尺**。
  v1.6.7 只松了筛查腿自己那一支，实测同一份 decision-room（267 张卡头）在队集合仍分叉：
  `triwich_m3_count`/`triwich_improve_gen` 用 `状态:([^·\n]+)` 在**中点处截断**，把 FU-126「已落地·待回访验证」
  读成「已落地」→ 判 14；`triwich_metrics` 用整行＋**子串**判作废，把 FU-256「待回访（…原批量作废误杀）」
  当成作废 → 有效登记少 1、作废多 1（该误伤正是 12-24 我写复活注记时埋的，本轮自曝）。
  根治＝判据只住一处：新增 `scripts/fu_status.py`（整行捕获＋前缀排除），四个消费面一律 import；
  一致性腿进 `scripts/run.sh`（结构腿禁 `状态:(` 自定义正则、现网腿要求四方在队集合相等），分叉即红。

v1.6.7（2026-12-24·Qoder Desktop·皮叔令「怎么做是最优解，就去执行」=170 张作废卡抽验）：**状态行写注解＝卡片从筛查里消失**。
  病名=整段相等判定吞注解卡：`followup_list` 用 `状态:(\\S+) == "待回访"` 判在队，人写的任何注解（`已落地·待回访验证`、
  `待回访（抽验复活）`）都不等于该串 → 无声掉队、无告警。实证两例：FU-126（2026-10-06 登记·四件套全空·从未进过任何一轮
  筛查，也在 12-24 的 183 计数之外）、FU-256（抽验复活当场自逮）。同族消费面（`triwich_metrics/m3_count/improve_gen`）
  本就按「含关键词」判定，筛查腿是全族最严的一支——严到把要管的东西筛没了。修法：pending = 含「待回访」且非
  作废/已回访前缀；夹具 S9 + 变异体「回到整段相等」各补一条。
  ⚠️本段「同族已按含关键词判定」不完整（v1.6.8 实测纠正）：同族虽用子串，却在 `·` 处截断 token，
  FU-126 在 `m3_count`/`improve_gen` 两面当时仍不可见——只修一支＝把分叉从「相等 vs 子串」换成「截断 vs 整行」。

v1.6.6（2026-12-24·Qoder Desktop·皮叔令「那就写」=出队腿升规则层）：**显形之后必须有人对它负责**。
  病名=显形≠消费：v1.6.5 把 32.8KB 压成 2.6KB 桶表后，队列确实能被读完了，但「读完」依然不产生处置义务——
  实证：12-24 的 183→13 是靠你临时授权一次性批量裁决，`invoke_legs` 仍为 0（无任何自动腿），同型堆积三个月会长回来。
  规则层只加**追账**，不加**代裁**：⛔把价值动作写进到期默认违反 v1.4.2 安全阀（no-op 仍是唯一默认分支）。
  修法：超期卡按「跑过筛查的日期」计连击（`_stall_days`，真源=既有 followup_ledger.log·⛔另建第二本账·⛔回写卡面），
  同一张卡连续 ≥STALL_RED_DAYS(3) 个筛查日在场零处置 ⇒ 判「显形已失效」，出 `🔴滞留升级` 行 + 机器段
  `FOLLOWUP-STALL:RED|OK max_days=… overdue=… red=…`（供 Step0 前置筛查的消费者与守卫解析）；桶行同步带
  `｜最久滞留 Nd`，逐条档带 `⏳滞留Nd`（阈值以下同样显形，⛔让小积压继续静默腐烂）。三态出口固定：
  resolve 销账 / 改到期日顺延 / 头行作废（先例 FU-10）；本轮仍不动则须在本轮键文件写明不动的理由。
  夹具：tests/test_triwich_followup_buckets.py S1-S8（首轮不假红/连击必红/断击归 1/同日不膨胀/无活动日不断击/
  未到期不追/逐条档同显/留痕口径不变），变异体三条（连击恒 1、阈值虚宽 30、升级行只在桶档）各造 ≥1 红。

v1.6.5（2026-12-24·Qoder Desktop·皮叔令「按第一性原理的最优解去做」）：**显形物自己变成了噪音**。
  病名=出队侧唯一信号不可读：`followup` 前置筛查把 183 条待回访逐条铺开＝单轮 32,817 字节（实测），
  其中 170 条已超期；48 天 0 销账（末次 2026-11-06）——不是没显形，是显形到没人能读，等价于没显形。
  取证纠正了上一轮的处方：`no-op` 当「到期默认」**不是黑洞**，是 v1.4.2 明文的安全阀（⛔默认分支只允许
  no-op，禁承载发版/晋升/回滚/写规则＝价值层不自动裁决）。所以病在呈现层，不在立单层——⛔不改登记门禁。
  修法（只换形态、不删信息、不回写卡面）：超期项 >OVERDUE_DETAIL_MAX(4，口径同 core-soul 待你块
  「每轮开口项 ≤4 条」) 时出「批量裁决桶」——按到期月分桶＋序号折叠＋按端归一计数（`Qoder CN`/`qodercn`
  同端两写法规并，实测 41+30 不并则按端派单漏掉一半）；未到期/黑洞/少量超期仍逐条；`--full` 回到 v1.6.4
  全量形态。留痕 `_ledger_append` 的 seqs 口径一字未动（⛔不缩窄 mechanism 锚的覆盖面）。
  负例夹具：tests/test_triwich_followup_buckets.py（桶档必现/阈值下必逐条/--full 必回全量/留痕口径不变）。

v1.6.4（2026-11-17·Qoder Desktop·你对「audit-ledger 接进哪条自动链」批「符合愿景最优解处理」）：**读数有了消费方**。
  病名=有闸无监控（LRN-202610-02 睡眠闸上线因路径写错空转 21 天的同款病）：v1.6.3 的 `audit-ledger` 能复算读数，
  但没有任何自动链跑它——读数只在有人想起时才存在=靠人记得，违反愿景①。
  落点取证（三候选实测权衡·判据住 audit_ledger 不另立）：残余风险是慢变量（新孤儿已被 v1.6.2 登记门在写入侧关死，
  剩链被截断/台账被手改/他工具绕门）⇒ 取**日频**：`audit-watch` 作为 `growth_chain.sh` 每日棒，
  跑对账→与机器卡在册基线差分→只把**新增可疑**落成 `type: handoff` 债行，由既有管道
  `open_items_scan.py`（每 6h）派进动态状态快照「工程债」块（你每轮启动都看得见）。
  ⛔选 closeout 每轮 advisory：热路径每轮多一条=噪声埋信号，且拦的是同一批慢变量（真阳增量≈0）·
  代价却是全端收尾行为改变（跨端契约·派单卡明令需字面令）。⛔选月报轮：30 天延迟对数据完整性事故过长。
  基线唯一住所=机器卡 ⟦…⟧ 行（⛔第二份 state 文件）；报警只对「相对上次在册新增」敏感（⛔存量 4 张每天重复咬=永久红）。

v1.6.3（2026-11-17·Qoder Desktop·皮叔令「按符合愿景最优解根治处理，我只要最终无问题的结果」）：**存量可见性**。
  v1.6.2 的登记门只防「以后再造孤儿卡」，已漏在台账里的卡无人可复算——一次性 heredoc 数出来的 n=4
  明天就等于没数过。新增 `audit-ledger` 子命令（只读·⛔删卡改件）把对账变常驻机器：逐张点名
  「机制登记卡·容差内封印链无行」。判据取自存量 243 张机制卡的实测分布，三键分级（细则见 audit_ledger docstring）：
  卡上 seal 哈希命中链 ∪ 同会话行 Δ≤容差 = 强配对；仅他会话行邻近 = 弱配对（会话标签失真嫌疑·另账不充数）；
  容差内无任何行 = 可疑。⛔按「会话」串等值 join（字段形态不一，等值比误伤 106 张真卡=假阳性）；
  ⛔单靠时间邻近（链密度≈8 行/天，±1h 会把他轮封认领成本轮封=假阴性）；⛔反向对账（链行多于卡片是常态）。

v1.6.2（2026-11-17·Qoder Desktop·皮叔令「充分授权，我只要最终无问题的结果」）：**回访登记与封口脱钩洞**。
  病名：record 的「无三明智完成签名（合规放行，不记录）」分支 code=0 但 sess=None，main 里的登记门
  `if sealed or code == 0` 为真 ⇒ 台账落出一张链上没有的孤儿回访卡，且卡片「会话」字段回退成
  另一会话的标签（2026-11-17 补封事故实锤 FU-251：链上无行 + 会话=agent%3Acloud-…）。
  修法：登记门改为 `code == 0 and sess 非空`——sess 非空才等价「本轮确有可封签名」；幂等命中
  （2026-10-06 FU-129 丢卡修复所要的场景）sess 亦非空，不回归。
  负例夹具：tests/test_triwich_decision_room.py::test_负例_无签名不登记回访（旧判据下真落卡已复现）。
  同批上游根治：渲染器 v1.8 封口可达性锁（签名行按消费者判据 triwich_seal.SIG_RE 校验，缺层级=拒渲）。

v1.6.1（2026-10-21·WorkBuddy 端·皮叔令「这个问题要根治，实事求是的根治」）：**目录锁 → 文件锁**。
  根因（本轮实测取证）：WorkBuddy 沙箱路径代理层对「家目录/工作区路径」禁止 rmdir（删除目录），
  但允许 unlink（删除文件）；/private/tmp 与 /var/folders 不受限。实测矩阵：
    [记忆共享中心]/脚本中心/data  rmdir FAIL（PermissionError·errno=None·代理层重抛）
    ~/[日记仓库]      rmdir FAIL
    /private/tmp                rmdir OK
  原实现 mkdir 加锁、rmdir 释放/夺取 ⇒ 获取成功、释放必失败 ⇒ 锁永久残留 ⇒ 第二次 record 必死。
  本轮实证：seal.log.lock 残留导致 triwich_closeout.py 连跑三次全 FAIL（回执对账/seal/linkcheck 均已通过，
  只卡在锁），而 seal.log 里 20:29:17 的记录证明 seal 本体是成功的——坏的只有锁的生命周期。
  修法：锁载体由「目录」改「文件」——acquire=os.open(O_CREAT|O_EXCL)、release/stale=os.unlink，
  两动作在沙箱全域放行；旧目录锁残留不再空转超时，改为明确 WARN + 给出 rename 清锁命令
  （沙箱允许 os.rename，本轮用它把残留目录移出 scripts/ 验证通过）。

v1.5.6（2026-10-17·WorkBuddy 端·皮叔令「发现的阻塞性缺陷按符合愿景的最优解根治」）：锁获取 EEXIST 双形态归一 + 释放不再静默。
  根因：沙箱代理层（WorkBuddy sitecustomize._brokered_os_mkdir）把 host 侧 mkdir 的 EEXIST 重抛成
  PermissionError，原 `except FileExistsError` 抓不到 ⇒ 异常穿透整链 + 已持锁无人释放（2026-10-17
  09:35-09:52 实证：seal.log.lock / decision-room.md.lock 双残留，record 从第二次起必死，手工清锁 3 轮）。
  修：_acquire_path_lock 改捕 OSError 后按 FileExistsError/errno==17/"EEXIST" 字面判存在性，非"已存在"类
  错误照常 raise（不吞真故障）；_release_path_lock 失败改 stderr 告警（原 `except OSError: pass` 静默）。
  实测：五场景单测 5/5（含代理层 PermissionError 归一、真故障不吞）+ 既有回归 33/33 + record 端到端零锁残留。

v1.6.0（2026-10-21·键-链强互锁）：record 可选 --key-file——链行尾追 key_ts|key_hash 两字段（键文件内容 sha256[:16]），同键异封=拒绝（一轮一键物理化·顶包显形）；self_hash 按字段数分式（5字段老行旧式/7字段新行新式）=老链零追红（祖父化·v4.4.15 防永久红处方同族）；新增 linkcheck 子命令（键文件↔链行对账：未封口/封口后被改/一键两封三态显形）。
v1.5.5（2026-09-21·R6 尾批）：单横线已知 flag 别名旁路封死（-tool 类一律确定性拒）+ 注释落点措辞逐字对应。

v1.5.4+D18（2026-09-26·Qoder CN 童灵·⛔不跳版本号，同族 v1.5.x 多端共写·抢号即造新漂移）：verify 的「链尾会话≠当前会话」分支补**口径提示**——链尾键形如「端名:文本sha1前12」＝该跳由 record --text-file 封口，而 verify 未传同一文件时拿运行时会话 id 比对，两者永不可能相等，旧文案独指「可能被删除」会把审计者推向修一条根本没发生的删除。⛔判定逻辑与退出码一字未动（只加提示串）。实测判别力：真链 62 跳中 text-file 键形 58（触发提示）／sess_ 运行时段 4（不触发），正则 ^[^:]+:[0-9a-f]{12}$ 对两类零混淆。
v1.5.4（2026-09-21·R5 终批）：缺值族确定性拒绝（--text-file/--followup 空值≠未提供·静默换源/静默蒸发双洞封死）+ 单横线未知 token 并入黑名单 + 空链二因并陈 + help 行按实现拆分。

v1.5.3（2026-09-21·R4 终批）：help 契约收窄仅首参（恒真旁路/值位假成功封死）+ resolve 序号双形态归一（FU-N/n 皆可）+ verify 三态分流（"本会话未封口"≠"链尾被删"）+ 锁超时消息附 rm -rf 恢复路径。

v1.5.2（2026-09-21·clock-loop 名单#3 Loop·v4.4.9-v4.4.11 三批收口的脚本载体版本）：decision-room/seal.log 双并发锁（_acquire_path_lock 单实现泛化）+畸形行/坏留痕显形+dispatch 修复（help 前置/未知子命令拒/list 名实/SKIP 文案三分）+端数声明去手抄。

v1.5.1（2026-09-18·Qoder CN 端·同轮自我打脸后加固）：v1.5.0 落地当天即被自己的锚抓到两处缺陷——
  ① 锚判据从「最近一行留痕」改为「24h 窗口内任一行留痕含本 seq」：只看最后一行时，任何并发写者都能
     把诚实回访打成假阴性——实测触发：本端夹具泄漏行（不含 FU-34）落在最后一行，导致 FU-34 真回访被自己的锚拒掉。
  ② 前置筛查把「无判假方式」的存量卡显形为 ⚠️无判假式（此前只认「（缺…」占位符→v1.4.1 硬门禁之前的
     老卡永远静默绿·实测 16 条待回访中 15 条命中（唯一带判假式的正是本端 FU-34））。⛔筛查只显形，不替立单端代写判据（判据属立单者
     的判断，代写＝制造第二本账）。另修夹具 env 泄漏：test_triwich_decision_room.py 未覆写 FOLLOWUP_LEDGER，
     夹具行污染真 followup_ledger.log——该泄漏由本次新加的锚自己拒单抓到（外锚顺带证明了写留痕的必要性）。

v1.5.0（2026-09-18·Qoder CN 端·皮叔令「认可方案去做吧」）：**G2「机制回访」物理锚**——resolve 的 --mechanism 原仅校验枚举 ∈{mechanism,manual,AI想起}，不校验「本卡是否真由 followup 前置筛查发起」⇒ A 值（已回访中 mechanism 占比·三账分工口径表 #2）的分子是 AI 自报字符串，与自家规范判据 13「判据制定者≠执行者·三权合一则指标必然可自我拔高」相抵（A 值曾因 FU-23 记 manual 从 1.0 掉到 0.900，可见该标记有真实权重，就更不能留自报口子）。根治三步：①followup 每次运行落一行 append-only 留痕（0 命中也落=「确实查过」的证据）②resolve 标 mechanism 须同时满足「本 seq 在最近一次留痕内」+「留痕 ≤ MECHANISM_MAX_AGE_HOURS(24h)」③缺留痕/坏行/超龄/查无此 seq 一律 FAIL-Closed 并给补法（重跑 followup，或如实改标 manual/AI想起）。留痕载体 followup_ledger.log——与 seal.log 同 .gitignore 策略（运行时态不入版本库，⛔不把台账混进 git 变第二本账）。

v1.4.2（2026-09-18·Qoder CN 端·皮叔令「给我符合愿景的最优解」）：
  ① 待决卡补「不变」态——record 新增 --deadline/--default（缺则卡上自动标 ⚠️到期不显形／⚪黑洞候选），
     followup 三态显形：未到期无标／超期 🔴超期未裁／无默认 ⚪。⛔默认分支只允许 no-op，
     禁承载价值动作（发版/晋升/回滚/写规则）——否则"到期默认"从安全阀变越权通道。
  ② 未知 flag 显式拒绝（KNOWN_FLAGS 白名单）——实跑取证：record --help 被 parse_kv 吞成未知 kv，
     走无 --text-file 回退分支后对他端老会话真写了一条封口（幻影链尾·已备份后摘除）。
v1.4.1（2026-09-18 D10·Qoder CN 端）：决策卡登记新增内容门禁 --falsify 判假方式——FU-4 实测判例：
  条件式预测把本方会做的修复当前件＝恒真预测（补了就永远不可判），回访无法计分。
  分级硬拦：FALSIFY_HARD_SINCE 前 WARN＋卡片标"（缺·弱判据）"，后 FAIL 拒绝登记（单常量可回落）。
v1.4.0（2026-09-14 全端覆盖·方案C·WorkBuddy 端·你"不管哪个端启动都能记录"）：
- record 新增 --text-file：三明智收尾时把本轮结论块+签名文本写入文件传参——任何端无需
  "读本端异构会话存储"即可封口（一次覆盖全端+未来新端；session 键=端名:文本sha1前12）。
- Fail-Loud：未提供 --text-file 且读不到会话历史 → 返回 FAIL（code=1），不再静默"跳过"
  （根治"未适配端静默放行不记录"）。--followup 仅在真封口时登记（不变）。
- 设计依据（第一性原理）：输入来源不影响痕迹锁死性 → 自包含（收尾传文本）不损防伪本质；
  且"读会话文件"路线在多会话并行下按 mtime 定位必错位（2026-09-14 实测实封他会话旧签名）。

v1.3.1（2026-09-13 首封实测语义修复·ZCode 端）：
- JSONL reader 定位规则升级：从"最后一条非空文本"改为"**最近一条含三明智签名（SIG_RE）的文本**"——
  实测依据：ZCode rollout 将每段文本（中间叙述/工具调用间文本/最终结论）拆为独立 model_io，
  回复结束后的任何时点跑 record，"最后一条文本"必是后续轮次开场白（无签名）→ 封口永远放行。
  按签名定位后语义="封最近一次三明智轮"，补封场景（下轮开头补上轮）成立，verify 对账同口径自洽。

v1.3.3（2026-09-13 端真源对齐·你令抓过时口径·ZCode 端）：
- ⛔ 端清单真源=system-logger/scripts/normalize_tool.py ALLOWLIST（端数以该文件实时为准·⛔本注释不手抄计数(v4.4.11·R3-N6：旧「18 端」实已 21)·本脚本 v1.1.0 内嵌
  6 候选=过时快照·你抓"五端六端怎么一直存在"）——本脚本探测表只是"已适配实现"，
  新端适配在此登记+decision-room 自检节同步缺口，真源变动以 ALLOWLIST 为准。
  注（v4.4.9·R1-P2-08 措辞如实化）：--tool 端名=会话来源自由文本标签，本脚本不对其做
  ALLOWLIST 校验（跨包 import 脆性>收益）；⛔端名不得直接充当按端统计口径，统计须经
  normalize_tool 归一（真源在外·此声明与实装对齐）。
- load_latest_history 文件名匹配放宽：agent%3Amain%3A → agent%3A*（agent 名任意）——
  实测 AutoClaw 实盘文件为 agent%3Aauto-designer%3A* 等，旧模式实盘恒空转。
- JSONL_SOURCES +WorkBuddy AI（~/.workbuddy-ai/projects/*/*.jsonl·实测与 WB 同构·wb reader 复用）。

v1.3.2（2026-09-13 登记会话字段传递链修复+封口幂等·ZCode 端）：
- record 返回四元组（+sess），main 将真值传 register_followup——修 FU 台账"会话"字段误取
  老端 fallback 名（首封实锤：台账记 agent%3Amain%3A3144bcb2.json 而封口链实为 sess_c6c2e093）。
- record 幂等去重：链尾已是同会话同指纹 → "已封口不重复"（v1.3.1 按签名定位的副作用：
  同轮多次 record 会重复入链·实锤链长 2 同指纹双跳）；sealed=False→--followup 亦不重复登记。
- FU-1 会话字段已按铁律-002 纠错格式手工修正留痕。

v1.3.0（2026-09-13 跨端适配·G2 全端数据收口·ZCode 端）：
- 新增 JSONL reader 双端适配（load_latest_text 三 reader 分派）：
  ① WorkBuddy（~/.workbuddy/projects/*/*.jsonl·行 {"role":"assistant","content":[{type,text}]}）
  ② ZCode（~/.zcode/cli/rollout/model-io-sess_*.jsonl·行 {"type":"model_io","response":{"text"},"sessionId"}）
  ③ 老端 json 数组（AutoClaw/QoderCN/Trae 等·原 load_latest_history 不变）
- 实探依据：v1.1.0 的 WB 探测路径 ~/.workbuddy/chat-history 实盘不存在（M2 轮实锤缺口）——
  WB 真实对话在 projects/<ws>/<uuid>.jsonl；ZCode 此前完全不在探测列表（实盘 record 必空转）。
- 测试隔离：JSONL_ENABLED 开关（测试 monkeypatch 置 False 走老路径）+ JSONL_SOURCES 可注入

v1.2.0（2026-09-13 G2 回访机制 M2 接钩子·ZCode 端）：
- record 新增 --followup 参数：封口成功且本轮有可预测结论时，同轮向 references/decision-room.md
  追加一条「待回访」登记（G2 应回访标记·封口挂载=每轮物理必经点·对齐阶段A收尾协议"必填非记得才填"）
- 新增 followup 子命令：待回访前置筛查——Step0 键铸造后跑，列出全部待回访条目（命中即先回访再分析）
- 新增 resolve 子命令：回访销账——状态翻转 待回访→已回访 + 回填"实际/偏差类型(B0-B9枚举)/归因/修正"
  四件套（缺任一拒绝·Fail-Closed；按行改写禁切片拼接·指令编写规范 §1.5）
- 登记数据唯一 source = references/decision-room.md（接口mapping红线2·防双本账）；测试用
  TRIWICH_DECISION_ROOM 环境变量隔离（对齐 TRIWICH_SEAL_LOG 模式）
- record 改返回三元组（code,msg,sealed）：--followup 仅在真封口（有签名）时挂登记，无签名不登记

v1.1.1（2026-09-05 根治对抗3删链尾放行漏洞·Trae Work端实测发现）：
- 修复 verify 对账用「链中存在当前会话记录」判走导致的删尾放行——改为要求链尾=当前会话，
  任何删尾/删中间跳/改内容/改日志都被拦截（三对抗实测：改内容FAIL/改日志FAIL/删尾FAIL）
- 实测方式：fixture(伪造含三明智签名chat-history)+TRIWICH_HIST_DIR/TRIWICH_SEAL_LOG环境变量跨工具实跑

v1.1.0（2026-09-04 跨工具通用改造）：
- 自动检测当前工具的chat-history目录（AutoClaw/Qoder CN/WorkBuddy/Trae Work等）
- 符合愿景"能通用的，就不要只绑定在一个工具上"（皮叔 2026-09-04 要求）
- 优先使用环境变量TRIWICH_HIST_DIR，否则自动检测
- 位置：从开发工具目录迁移到skill本体scripts/目录（[记忆共享中心]/技能配置/triwich/scripts/triwich_seal.py）

模式（对齐 verify_achievement_seal.py：盐+真实数据派生+独立校验器）：
- record：从最新 chat-history 提取三明智完成签名+结论块段头 → 计算 seal 追加到哈希链日志
- verify：从 chat-history 重算 seal 与日志比对 + 校验哈希链完整性（任一跳被篡改=链断裂）

v1.0.1（2026-08-12 对抗测试修复）：指纹覆盖结论块全文（段头→签名间内容）——
  只锁签名行/段头时改内容可绕过（对抗2 实测）；verify 增加"当前会话必须有记录"检查（整链删除检测）。

链设计：entry = ts|session|seal|prev_hash|self_hash
  self_hash = sha256(ts|session|seal|prev_hash)[:16]
  篡改任何一跳（改/删/插）→ self_hash 不匹配或 prev 不连续 → verify 报断裂

强度边界（诚实声明）：本地同权限环境，AI 可同时改写 chat-history 与 seal.log——
哈希链的价值 = 使"选择性篡改"不可行（改一条须重写全链）且篡改可被检测；
真正不可伪造层 = 外部快照（root 进程/远程仓库），属可选增强（需你配置）。
已知局限（对抗3 实测）：无外部参考时无法检测"链尾部被截断"——删最后一跳后链仍完整；
  解法=外部快照（cron/root 把链尾 self_hash 抓到独立位置，verify 对账）。

威胁模型：非恶意偷懒下，seal 提供"事后审计可检测输出被改过"的证据完整性。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import tempfile
import sys
import os
import json
import re
import hashlib
from datetime import datetime, timedelta

# v1.6.8（2026-12-25·消费面读数一致性刀）：卡头「状态」解析改指唯一真源 fu_status.py。
# 本件 v1.6.7 只修了自己这一支（筛查腿），实测同族另两面仍各写各的尺：`triwich_m3_count`／
# `triwich_improve_gen` 用 `状态:([^·\n]+)` 在中点处截断 → FU-126「已落地·待回访验证」读成「已落地」，
# 三者对同一份台账的在队集合分叉。判据外置＝⛔再在此处写第二条状态正则。
sys.dont_write_bytecode = True  # 直跑本件会现生 scripts/__pycache__/*.pyc（杂物闸判「随包分发的编译缓存」＝仪器自污染）；run.sh 的 export 只覆盖经 run.sh 的那条路
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fu_status import FU_HEAD_RX, is_pending, is_resolved  # noqa: E402

SEAL_SALT = "triwich-seal-v1"
_SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 2026-10-23 P10：自我定位改 __file__ 推导
LOG_PATH = os.path.join(_SKILL_ROOT, "scripts", "seal.log")  # 2026-09-04随guard迁移：器官随Skill走（历史日志留原开发工具目录）
# 自动检测当前工具的chat-history目录（跨工具通用·符合愿景"能通用的，就不要只绑定在一个工具上"）
def detect_chat_history_dir():
    """自动检测当前工具的chat-history目录"""
    candidates = [
        ("~/.openclaw-autoclaw/autoclaw/chat-history", "AutoClaw"),
        ("~/Library/Application Support/QoderCN/chat-history", "Qoder CN"),
        ("~/.workbuddy/chat-history", "WorkBuddy"),
        ("~/.trae/work/chat-history", "Trae Work"),
        ("~/.qoder-cn/chat-history", "Qoder CN IDE"),
        ("~/.qoderworkcn/chat-history", "QoderWork CN"),
    ]
    for path, tool in candidates:
        expanded = os.path.expanduser(path)
        if os.path.isdir(expanded):
            return expanded, tool
    return None, None

# 优先使用环境变量，否则自动检测
HIST_DIR_ENV = os.environ.get("TRIWICH_HIST_DIR")
if HIST_DIR_ENV:
    HIST_DIR = os.path.expanduser(HIST_DIR_ENV)
    TOOL_NAME = "环境变量指定"
else:
    HIST_DIR, TOOL_NAME = detect_chat_history_dir()
    if HIST_DIR is None:
        HIST_DIR = os.path.expanduser("~/.openclaw-autoclaw/autoclaw/chat-history")
        TOOL_NAME = "AutoClaw (default fallback)"
LOG_PATH = os.environ.get("TRIWICH_SEAL_LOG", LOG_PATH)
# 决策卡台账（G2 回访闭环唯一 source）——环境变量仅测试隔离用
DECISION_ROOM_PATH = os.environ.get("TRIWICH_DECISION_ROOM") or os.path.join(
    _SKILL_ROOT, "references", "decision-room.md")

# —— G2「机制回访」物理锚（v1.5.0·2026-09-18 Qoder CN·L2 裁决）——
# 病灶：resolve 的 --mechanism 仅校验枚举，不校验「这张卡是否真由 followup 前置筛查发起过」
#   ⇒ A 值（已回访中 mechanism 占比·三账分工口径表 #2）的分子可被 AI 自报，与自家规范判据 13
#   「判据制定者≠执行者·三权合一则指标必然可自我拔高」相抵（A 值曾因 FU-23 记 manual 从 1.0 掉到 0.900）。
# 根治：followup 每次运行落一行 append-only 留痕；resolve 标 mechanism 时须在该留痕里查得到本 seq。
# 载体取 .log 后缀 —— 运行时状态不入版本库（triwich/.gitignore 具名两条 .log（seal/followup）+ **/*.lock 通配 · 假想新 .log 由仓库根 **/*.log 兜底·v4.4.14·R6② 措辞与实盘文件逐字对应），
#   ⛔ 不把台账数据混进 git（那是另一本账）。
FOLLOWUP_LEDGER = os.environ.get("TRIWICH_FOLLOWUP_LEDGER") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "followup_ledger.log")
MECHANISM_MAX_AGE_HOURS = 24  # 留痕新鲜度上限：筛查与销账须在同一工作时段内（防"半年前跑过一次"长期有效）

BIAS_ENUM = {f"B{i}" for i in range(0, 10)}  # B0 待归类 + B1-B9（决策卡schema定稿 §二·⛔不现场造枚举）
# JSONL 端探测源（v1.3.0·顺序即优先级）：(工具名, 根目录, glob pattern, 行格式kind)
# v1.3.3：⛔ 端清单真源=normalize_tool.py ALLOWLIST（端数实时为准·v4.4.11 R3-N6 去手抄）——本表=已适配实现；待适配端清单见 decision-room.md 自检节
JSONL_SOURCES = [
    ("WorkBuddy", "~/.workbuddy/projects", "*/*.jsonl", "wb"),
    ("WorkBuddy AI", "~/.workbuddy-ai/projects", "*/*.jsonl", "wbai"),  # 国际版·type:message 行结构（非同构 WB）
    ("ZCode", "~/.zcode/cli/rollout", "model-io-sess_*.jsonl", "zcode"),
]
JSONL_ENABLED = True  # 测试隔离开关：monkeypatch 置 False 强制走老 load_latest_history 路径

SIG_RE = re.compile(r'\[🧠\s*三明智\s*L[123][^\]]*[✅🟡❌][^\]]*\]')  # v1.5.6: 🟡入列——SSOT 状态符号三态(✅/🟡/❌)原正则只认两态，🟡结论轮封不了口=审计证据缺(2026-10-12 实测)
BLOCK_RE = re.compile(r'^## L[123][^\n]* 结果\s*$', re.M)


def load_latest_history():
    if not os.path.isdir(HIST_DIR):
        return None, None
    files = [f for f in os.listdir(HIST_DIR)
             if f.startswith("agent%3A") and f.endswith(".json")]  # v1.3.3：agent 名任意（实测 AutoClaw=agent%3Aauto-designer%3A*）·旧模式仅 main 恒空转
    if not files:
        return None, None
    latest = max(files, key=lambda f: os.path.getmtime(os.path.join(HIST_DIR, f)))
    try:
        with open(os.path.join(HIST_DIR, latest), encoding="utf-8") as fh:
            msgs = json.load(fh)
    except Exception:
        return None, None
    return latest, msgs


def extract_last_assistant(msgs):
    for m in reversed(msgs or []):
        if m.get("role") == "assistant":
            return m.get("content") or ""
    return ""


def load_jsonl_last(root, pattern, kind):
    """JSONL 端读取：root 下按 pattern 取 mtime 最新文件，解析最后一条 assistant 文本（v1.3.0）。
    kind=wb：行 {"role":"assistant","content":[{type,text}...]}
    kind=zcode：行 {"type":"model_io","response":{"text":...},"sessionId":...}（tool-calls 轮 text 为空·跳过只取真文本轮）
    无匹配文件/无 assistant 文本 → (None, None)"""
    import glob as _glob
    files = [f for f in _glob.glob(os.path.join(root, pattern)) if os.path.isfile(f)]
    if not files:
        return None, None
    latest = max(files, key=os.path.getmtime)
    sess, text = None, ""
    try:
        with open(latest, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    o = json.loads(ln)
                except Exception:
                    continue
                if kind == "wb" and o.get("role") == "assistant":
                    c = o.get("content")
                    t = "".join(i.get("text", "") for i in c if isinstance(i, dict)) if isinstance(c, list) else (c or "")
                    if t and SIG_RE.search(t):  # v1.3.1：按签名定位（最近一次三明智轮）——"最后一条文本"在多轮拆段流里必是后续开场白
                        text, sess = t, os.path.basename(latest)
                elif kind == "wbai" and o.get("type") == "message" and o.get("role") == "assistant":
                    # v1.3.3：WB-AI 行结构 type:"message"（非顶层 role）·content 同 WB·行内 sessionId
                    c = o.get("content")
                    t = "".join(i.get("text", "") for i in c if isinstance(i, dict)) if isinstance(c, list) else (c or "")
                    if t and SIG_RE.search(t):
                        text = t
                        sess = o.get("sessionId") or os.path.basename(latest)
                elif kind == "zcode" and o.get("type") == "model_io":
                    resp = o.get("response") or {}
                    t = resp.get("text") or ""
                    if isinstance(resp, dict) and t and SIG_RE.search(t):  # v1.3.1 同上
                        text = t
                        sess = o.get("sessionId") or os.path.basename(latest)
    except Exception:
        return None, None
    return (sess, text) if (sess and text) else (None, None)


def load_latest_text(tool=None):
    """统一取 (session_key, 最后一条 assistant 文本)——三 reader 分派（v1.3.0）：
    ① TRIWICH_HIST_DIR 显式指定或 JSONL 开关关闭 → 老路径（测试兼容）
    ② JSONL 端（WB/ZCode）——tool 指定时只探测该端源（多端并行防错位封口：mtime 最新≠当前端）
    ③ 兜底老端探测（AutoClaw/QoderCN/Trae 等 json 数组）
    无可用源 → (None, None)"""
    tool_n = tool.casefold() if tool else None
    if os.environ.get("TRIWICH_HIST_DIR") or not JSONL_ENABLED:
        sess, msgs = load_latest_history()
        return (sess, extract_last_assistant(msgs)) if sess else (None, None)
    for name, root, pat, kind in JSONL_SOURCES:
        if tool_n and name.casefold() != tool_n:
            continue
        sess, text = load_jsonl_last(os.path.expanduser(root), pat, kind)
        if sess:
            return sess, text
    if tool_n:
        return None, None  # v1.3.3：定向指定端未命中→不落无差别兜底（防他端会话误配给该端·实锤于 WB-AI 首测）
    sess, msgs = load_latest_history()
    return (sess, extract_last_assistant(msgs)) if sess else (None, None)


def compute_seal(session_id, text):
    """指纹 = 会话ID + 签名行 + 结论块全文（段头→签名之间的内容）+ 盐。
    无三明智完成签名 → None。⛔ 指纹必须覆盖结论块内容本身——只锁签名行/段头，
    改内容但保留签名即可绕过（2026-08-12 对抗测试 2 实测缺陷，v1.0.1 修复）。"""
    sig_m = SIG_RE.search(text)
    if not sig_m:
        return None
    block_m = BLOCK_RE.search(text)
    if block_m and block_m.start() < sig_m.start():
        block_content = text[block_m.start():sig_m.start()].strip()
    else:
        block_content = ""
    seed = session_id + "|" + sig_m.group(0) + "|" + block_content + "|" + SEAL_SALT
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


def read_chain():
    if not os.path.exists(LOG_PATH):
        return []
    chain = []
    with open(LOG_PATH, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln:
                continue
            parts = ln.split("|")
            if len(parts) >= 5:
                chain.append(parts)
            else:
                # v4.4.10·R2-N3：畸形行静默跳过→显形（撕裂并发写/手工误改此前不可见；仍不计入链）
                print(f"⚠️ seal.log 跳过畸形行({len(parts)}字段): {ln[:40]}…（显形不封口·建议人工核对是否并发撕裂）", file=sys.stderr)
    return chain


def self_hash(ts, session, seal, prev):
    return hashlib.sha256(f"{ts}|{session}|{seal}|{prev}".encode("utf-8")).hexdigest()[:16]

def self_hash_v2(ts, session, seal, prev, key_ts, key_hash):
    # v1.6.0 键-链强互锁：新式行把键身份压进自哈希——改键/换键/删键字段任一必致 self_hash 不匹配
    return hashlib.sha256(f"{ts}|{session}|{seal}|{prev}|{key_ts}|{key_hash}".encode("utf-8")).hexdigest()[:16]

def key_fields(key_file):
    """从键文件取 (key_ts, key_hash)；文件名时间戳不可解析→None（调用方确定性拒绝，⛔不静默跳过）。"""
    import re as _re
    base = os.path.basename(os.path.expanduser(key_file))
    m = _re.search(r"step0-determination-(\d{8}_\d{6})", base)
    if not m:
        return None, None
    try:
        with open(os.path.expanduser(key_file), "rb") as fh:
            data = fh.read()
    except Exception:
        return m.group(1), "UNREADABLE"
    return m.group(1), hashlib.sha256(data).hexdigest()[:16]


def record(tool=None, text_file=None, key_file=None):
    """封口。v1.4.0（方案C 全端覆盖）：优先 --text-file（收尾传文本·不依赖读会话存储）；
    未提供则回退旧探测；两者皆无 → FAIL（Fail-Loud·不再静默跳过）。"""
    if text_file:
        try:
            with open(os.path.expanduser(text_file), encoding="utf-8") as fh:
                text = fh.read()
        except Exception as e:
            return 1, f"--text-file 读取失败（{text_file}）：{e}", False, None
        if not text.strip():
            return 1, f"--text-file 内容为空（{text_file}）——拒绝封口（Fail-Closed·空文本不可封）", False, None
        # session 键 = 端名:文本sha1前12（稳定·幂等去重；--text-file 路径下不依赖会话文件）
        sess = f"{(tool or 'unknown')}:{hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]}"
    else:
        sess, text = load_latest_text(tool)
        if not sess:
            return 1, "无会话历史且未提供 --text-file——封口失败（v1.4.0 Fail-Loud：改用 --text-file 传本轮结论块，勿依赖读会话存储）", False, None
    seal = compute_seal(sess, text)
    if seal is None:
        return 0, "无三明智完成签名（合规放行，不记录）", False, None
    # v1.6.9 读取腿（皮叔令「✓」）：v1.6.6 的 `滞留处置：` 义务至今零消费者——红行每轮显形却没人读，
    # 正是 #C0145「告警没人接≠机制没抓到」与 #C091「无人消费的记录是死数据」的现形。缺出口即拒封。
    red_now, room_state = stall_red_now()
    d_ok, d_line, d_hint = stall_disposition(key_file, red_now, room_state)
    print(d_line)  # 机器行成功也出声：run.sh/守卫与接手方都要能解析，⛔只在失败时打印=又一沉默尺
    if not d_ok:
        return 1, d_hint, False, None
    if not _acquire_path_lock(LOG_PATH + ".lock"):  # v4.4.10·R2根治：读链→算prev→append 临界区（24并发分叉实测复现——v4.4.9只锁了DR锁没锁链=修面不修链第五实例·本Loop自逮）
        return 1, (f"seal.log 锁获取超时——本次封口拒绝，请重试（Fail-Closed·防链分叉）"
                   f"；若锁残留且目录非空(持锁者崩溃于写入前)人工恢复：rm -rf '{LOG_PATH}.lock'（v4.4.12·R4-TW-05）"), False, None
    try:
        chain = read_chain()
        if chain and chain[-1][1] == sess and chain[-1][2] == seal:
            return 0, f"已封口（同会话同指纹·链尾即本轮）不重复入链", False, sess
        key_ts = key_hash = None
        if key_file:
            key_ts, key_hash = key_fields(key_file)
            if key_ts is None:
                return 1, f"--key-file 文件名无法解析时间戳（{os.path.basename(str(key_file))}）——拒绝封口（Fail-Closed·⛔不静默降级成无键封）", False, None
            for e0 in chain:  # 一键一封：同键已有链行且封的不是同一结论 → 顶包/重封显形
                if len(e0) >= 7 and e0[5] == key_ts and e0[2] != seal:
                    return 1, (f"键-链互锁拒绝：本轮键 {key_ts} 已存在另一封口 seal={e0[2]}——"
                               f"同一轮键二次封不同结论=违规（一轮一键·v1.6.0），退回核对是否拿错键/该重铸键"), False, None
        prev = chain[-1][4] if chain else "GENESIS"
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if key_ts:
            entry = f"{now}|{sess}|{seal}|{prev}|{self_hash_v2(now, sess, seal, prev, key_ts, key_hash)}|{key_ts}|{key_hash}"
        else:
            entry = f"{now}|{sess}|{seal}|{prev}|{self_hash(now, sess, seal, prev)}"
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(entry + "\n")
    finally:
        _release_path_lock(LOG_PATH + ".lock")
    return 0, f"已记录 seal={seal}（链长 {len(chain) + 1}）", True, sess


def linkcheck(key_file):
    """v1.6.0 键-链强互锁对账：键文件 ↔ 链行三态显形（封口后被改/未封口/正常）。"""
    if not key_file:
        return 1, "linkcheck 需要 --key-file（⛔无键可对账）"
    key_ts, key_hash = key_fields(key_file)
    if key_ts is None:
        return 1, f"键文件名无法解析时间戳：{os.path.basename(str(key_file))}"
    if key_hash == "UNREADABLE":
        return 1, f"键文件不可读：{key_file}"
    hits = [e for e in read_chain() if len(e) >= 7 and e[5] == key_ts]
    if not hits:
        legacy = [e for e in read_chain() if len(e) >= 7]
        if not legacy:
            return 1, f"键 {key_ts} 无链上互锁行——链尚无 v1.6.0 后封口（老链祖父化态）或未封口，无法区分；请核对封口时间"
        return 1, f"LINKCHECK:FAIL 键 {key_ts} 未入链（链上已有新式行而这轮没有=本封未封/无键封）——封口义务缺口显形"
    bad = [e for e in hits if e[6] != key_hash]
    if bad:
        return 1, (f"LINKCHECK:FAIL 键 {key_ts} 封口后被改动：链载 {bad[0][6]} ≠ 现算 {key_hash}"
                   f"（seal={bad[0][2]}）——已封口结论的判定依据变了，违反『封口后⛔改内容』锁")
    return 0, f"LINKCHECK:OK 键 {key_ts} ↔ seal={hits[0][2]} 互锁一致（hash {key_hash} 现算==链载）"


# 台账↔链对账容差（秒）。record→register_followup 同进程相邻两行，211/243 张卡实测 Δ≤5s；
# 默认放宽到 1h 只为容纳「幂等命中后补登记」「多端时钟差」两类合法距离。
# ⛔把容差当主判据：链密度≈8 行/天，容差越大越会把别轮的封认领成本轮的封（假阴性方向）——
# 强配对优先走哈希/同会话两个精确键，时间邻近只做兜底（audit_ledger 分级说明）。
LEDGER_TOL_DEFAULT = 3600
_MECH_HOW = "机制封口"  # 发起方式含此串＝本卡主张由封口机制登记，须能在链上找到配对


def _norm_card_session(line):
    """从登记行取会话标签：`会话:` 之后按 ` · ` 分段取首段，剥掉尾部混装注记。
    实测多端把 seal 哈希/链长/补封说明直接续在会话字段里
    （`hermes:653… · seal 046…`、`…json · 链尾seal=… · 会话:Qoder CN:…`），
    不剥后缀则同一轮也等值不上——⛔把字段失真当未封口报。"""
    m = re.search(r"会话[:：](.*)$", line)
    if not m:
        return ""
    return m.group(1).strip().split(" · ")[0].strip()


def audit_ledger(tol=LEDGER_TOL_DEFAULT, detail=None):
    """v1.6.3 台账↔封印链对账（只读·⛔删卡改件）。v1.6.2 的新锁只防以后，
    已漏在台账里的卡必须可复算——否则「n=4」只活在我这一次 heredoc 里=印象不是账。

    三键分级（2026-11-17 存量 243 张机制卡取证·下列数字=本批一次取证快照，⛔当实时读数用——每次运行自带读数）：
      强配对 = 卡上 seal 哈希命中链（4 张带哈希，3 命中）∪ 同会话行 Δ≤容差（216 张，其中 211 张 Δ≤5s）
      弱配对 = 同会话无行、但容差内链上另有行（22 张全为 agent%3Acloud-… cohort ⇒ 会话标签失真嫌疑，非未封口）
      可疑   = 容差内链上无任何行（4 张：FU-172/173/202/212，最近行距 2h~9.4h）
    ⛔单一时间邻近当唯一判据：链密度≈8 行/天，±1h 窗口会把他轮封认领成本轮封=假阴性；
    ⛔单一只看会话等值：字段形态不一会把 106 张真卡误判成孤儿=假阳性。判据从实测分布来。
    链行多于卡片是常态（不是每轮都登记回访）⇒⛔反向对账。退出码只对「可疑」敏感，
    弱配对/不可判显形不阻断（不同病种，各自立账，⛔混一个口径造成假绿或永久红）。"""
    rows = []
    for e in read_chain():
        try:
            rows.append((datetime.strptime(e[0], "%Y-%m-%d %H:%M:%S"), e[1], e[2]))
        except Exception:
            continue
    if not os.path.exists(DECISION_ROOM_PATH):
        return 1, f"AUDIT:FAIL 台账不存在（{DECISION_ROOM_PATH}）——无从对账"
    with open(DECISION_ROOM_PATH, encoding="utf-8") as fh:
        text = fh.read()
    seals = {r[2] for r in rows}
    by_sess = {}
    for ts, sess, _ in rows:
        by_sess.setdefault(sess, []).append(ts)
    need = strong = weak = exempt = unverifiable = 0
    suspects, weak_list, unverified = [], [], []

    def _near(ts_list, ct):
        return min((abs((x - ct).total_seconds()) for x in ts_list), default=None)

    def _label(line):
        s = _norm_card_session(line)
        return s or "(无会话字段)"

    for blk in text.split("\n## FU-")[1:]:
        seq_m = re.match(r"(\d+)", blk)
        if not seq_m:
            continue
        seq = "FU-" + seq_m.group(1)
        line_m = re.search(r"^- 登记：(.*)$", blk, re.M)
        if not line_m:
            unverifiable += 1
            unverified.append(f"{seq}(无登记行)")
            continue
        line = line_m.group(1)
        how_m = re.search(r"发起方式[:：]\s*([^\s·]+)", line)
        if _MECH_HOW not in (how_m.group(1) if how_m else ""):
            exempt += 1
            continue
        need += 1
        hash_m = re.search(r"seal\s*[:：]?\s*([0-9a-f]{16})", line)
        if hash_m and hash_m.group(1) in seals:
            strong += 1
            continue
        ts_m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
        if not ts_m:
            unverifiable += 1
            unverified.append(f"{seq}(登记时间无秒级·哈希亦不可寻)")
            continue
        ct = datetime.strptime(ts_m.group(1), "%Y-%m-%d %H:%M:%S")
        sess = _label(line)
        d_sess = _near(by_sess.get(sess, []), ct)
        if d_sess is not None and d_sess <= tol:
            strong += 1
            continue
        d_any = _near([r[0] for r in rows], ct)
        if d_any is not None and d_any <= tol:
            weak += 1
            weak_list.append((sess, seq, d_any))
        else:
            suspects.append((sess, seq, d_any))
    head = (f"机制登记卡需配对 {need}·强配对 {strong}·弱配对 {weak}·可疑 {len(suspects)}"
            f"｜豁免(非机制发起) {exempt}·不可判 {unverifiable}｜容差 {tol}s·链长 {len(rows)}")
    if detail is not None:
        # v1.6.4 程序化出口：判据唯一住本函数，机器消费方（audit_ledger_watch）取结构化数据，
        # ⛔让消费方去解析自己的输出字符串（解析即第二本账·格式一改就静默失灵）。
        detail.update({"need": need, "strong": strong, "weak": weak, "exempt": exempt,
                       "unverifiable": unverifiable, "unverified": list(unverified),
                       "suspects": [s for _, s, _ in suspects],
                       "suspect_rows": list(suspects), "head": head, "tol": tol})

    def _grouped(items, with_gap=True):
        """按会话标签归组（同 cohort 的卡标签相同·逐条重贴=噪声）；组内按卡号序。"""
        out = []
        buckets = {}
        for sess, seq, d in items:
            buckets.setdefault(sess, []).append((seq, d))
        for sess, entries in buckets.items():
            names = ", ".join(f"{s}({_human_gap(d) if with_gap and d is not None else '链为空'})"
                              for s, d in sorted(entries, key=lambda x: int(x[0].split("-")[1])))
            out.append(f"[会话 {_trunc(sess)}] {names}")
        return out
    notes = ""
    if suspects:
        notes += "\n🔴可疑: " + " ｜ ".join(_grouped(suspects))
    if weak_list:
        notes += ("\n⚠️弱配对（不计红·另账：链上有邻近行但会话标签不同名＝标签失真，"
                  "⛔不当已配对充数）: " + " ｜ ".join(_grouped(weak_list)))
    if unverified:
        notes += ("\n⚠️不可判: " + ", ".join(unverified)
                  + "（登记行不含秒级时间且无哈希可验，本件不猜其真伪）")
    if suspects:
        return 1, ("AUDIT:FAIL 台账有卡·封印链无行（同类脱钩存量·逐张判归属后再处置，"
                   f"⛔批量删卡）\n{head}{notes}")
    return 0, f"AUDIT:OK {head}{notes}"


# ── v1.6.4 audit-ledger 的自动消费方（派单卡③落点·皮叔令「符合愿景最优解处理」2026-11-17）──
# 主要矛盾：读数有人生产、没人消费＝有闸无监控（LRN-202610-02 睡眠闸空转 21 天同款病）。
# 但新孤儿在写入侧已被 v1.6.2 登记门（code==0 ∧ sess 非空）关死，残余风险是慢变量
# （链被截断／台账被手改／他工具绕门登记）⇒ 频率取「日」，落点取「已有读者的显形面」：
#   open_items_scan.py 每 6 小时把 `type: handoff` 卡里含「到期」列的表格行派进动态状态快照
#   「工程债」块（你每轮启动都看得见）——本件只生产这张机器卡，⛔不改那条已验证的管道。
# ⛔挂 triwich_closeout 每轮热路径：各端每轮多一条 advisory＝噪声把信号埋了，
#   且热路径拦到的也是同一批慢变量（真阳增量≈0），代价却是全端行为改变（跨端收尾契约）。
LEDGER_WATCH_CARD = os.path.expanduser(
    "[记忆共享中心]/自定义层/待完成工作/工程债-台账封印链新孤儿-机器卡.md")
LEDGER_WATCH_DUE_DAYS = 7
_WATCH_BASE_RE = re.compile(r"^\|[^\n|]*在册基线[^\n|]*\|\s*⟦([^⟧]*)⟧\s*\|", re.M)


def _watch_seq_key(seq):
    """FU 号按数字序排（FU-9 < FU-172）；非规范号退到字面序，⛔不因此崩。"""
    m = re.match(r"FU-(\d+)$", str(seq))
    return (0, int(m.group(1))) if m else (1, str(seq))


def _watch_read_baseline(path=LEDGER_WATCH_CARD):
    """取上次在册可疑集。基线就住在机器卡里——⛔另存第二份 state 文件（两本账必漂）。
    返回 (status, set)：status ∈ first/ok/broken。
    broken=卡存在但 ⟦…⟧ 标记解析不出 ⇒ 调用方如实重筑基线且⛔不报警
    （把"读不出基线"当成"有新孤儿"＝误报；把误报藏起来＝假绿，两头都不干）。"""
    if not os.path.exists(path):
        return "first", set()
    try:
        text = open(path, encoding="utf-8").read()
    except Exception:
        return "broken", set()
    m = _WATCH_BASE_RE.search(text)
    if not m:
        return "broken", set()
    return "ok", {x.strip() for x in m.group(1).split(",") if x.strip()}


def _watch_render(detail, added, removed, status, now, due):
    """机器卡整表渲染（纯函数·夹具可直接断言·⛔测试不靠跑真链）。"""
    suspects = sorted(detail["suspects"], key=_watch_seq_key)
    verdict = ("✅ 无新增（存量另账，⛔每天重复咬同一批）" if not added else
               f"🔴 新增可疑 {len(added)} 张：{', '.join(sorted(added, key=_watch_seq_key))}")
    if status in ("first", "broken"):
        verdict += f"（{'首跑筑基线' if status == 'first' else '基线不可解析·重筑'}·本轮不报警）"
    lines = [
        "---",
        "type: handoff",
        "status: 常驻机器卡·⛔手改",
        f"date: {now:%Y-%m-%d}",
        "tool: Qoder Desktop",
        "topic: 台账↔封印链对账·新增可疑自动显形",
        "related:",
        "  - 技能配置/triwich/scripts/triwich_seal.py（生产方 audit_ledger_watch·判据住 audit_ledger）",
        "  - 脚本中心/记忆蒸馏/open_items_scan.py（消费方·每 6 小时派进快照「工程债」块）",
        "  - 自定义层/待完成工作/2026-11-17-台账孤儿卡归属-派单卡.md（存量归属另账·人工处置）",
        "---",
        "# 台账封印链新孤儿 · 机器卡（⚙️ 脚本派生·整表由脚本重写·⛔手改）",
        "",
        "> 生产方：`triwich_seal.py audit-watch`（作者侧运行链 `growth_chain.sh` 每日棒）。",
        "> 判据唯一住所 = `audit_ledger()`，本卡只投影读数，⛔不另立判据、⛔不在别处存第二份基线"
        "（基线=下表「在册基线」那一行的机器锚，重跑即更新；⛔正文别复写该锚形——占位形态污染机器锚＝LRN-202606-02 老病）。",
        "> 报警口径 = **相对上次在册新增的可疑**；存量另立归属派单卡，⛔混一个口径造成永久红。",
        "",
        "## 一、最近实跑（读回回执＝「有闸≠有监控」的监控腿·LRN-202610-02）",
        "",
        "| 项 | 值 |",
        "|:---|:---|",
        f"| 实跑时刻 | {now:%Y-%m-%d %H:%M:%S} |",
        f"| 读数 | {detail['head']} |",
        f"| 在册基线 | ⟦{', '.join(suspects)}⟧ |",
        f"| 本次判定 | {verdict} |",
        f"| 消解 | {'，'.join(sorted(removed, key=_watch_seq_key)) + ' 已回到配对（本轮不再点名）' if removed else '无'} |",
        "",
        "## 二、新增可疑（债表·open_items_scan.py 按「到期」列消费）",
        "",
        "| 编号 | 事项 | 执行方 | 到期 | 状态 | 默认动作（到期未闭时机器怎么咬） |",
        "|:---|:---|:---|:---|:---|:---|",
    ]
    if not added:
        lines.append("| — | 无新增可疑（存量已另账·本卡不重复咬） | — | — | ✅ 无债 | — |")
    else:
        for sess, seq, d_any in detail["suspect_rows"]:
            if seq not in added:
                continue
            lines.append(
                f"| {seq} | 机制登记卡·封印链容差内无行（会话 {_trunc(sess)}·"
                f"最近行距 {_human_gap(d_any) if d_any is not None else '链为空'}）"
                f"｜发现 {now:%Y-%m-%d} | 端 AI | {due:%Y-%m-%d} | ⬜ 待处置 | "
                f"逐张判归属写入归属派单卡 §三；⛔批量删卡（删卡＝销毁证据）；"
                f"到期未闭→open_items_scan 每 6 小时在快照「工程债」块显形 |")
    lines += [
        "",
        "## 三、复现",
        "",
        "```",
        "cd [记忆共享中心]/技能配置/triwich && python3 scripts/triwich_seal.py audit-ledger   # 读数",
        "cd [记忆共享中心]/技能配置/triwich && python3 scripts/triwich_seal.py audit-watch    # 对账+本卡重写",
        "```",
        "",
    ]
    return "\n".join(lines)


def _watch_write(path, content):
    """原子落盘（tmp + os.replace）·返回 (ok, 说明)。⛔半截写=下次基线读不出。"""
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp, path)
        return True, ""
    except Exception as e:
        try:
            os.unlink(path + ".tmp")
        except Exception:
            pass
        return False, f"{type(e).__name__}: {e}"


def audit_ledger_watch(tol=LEDGER_TOL_DEFAULT, card_path=None, force_now=None):
    """v1.6.4 台账对账的自动消费方：跑 audit_ledger → 与机器卡在册基线差分 → 只把
    **新增可疑**落成债行（open_items_scan 每 6 小时派进快照「工程债」块），并重写本卡。
    退出码：新增可疑>0 → 1；机器卡落盘失败 → 1（监控断链＝有闸无监控，⛔静默失灵）；
    其余（首跑筑基线／基线不可解析重筑／存量未变）→ 0。
    ⛔本函数不改 audit_ledger 的判据与退出码语义；⛔不删卡、⛔不碰 seal.log、⛔不动别人的卡。
    card_path/force_now 为夹具注入口（测试用临时目录，⛔不赌真机路径）。"""
    detail = {}
    code, msg = audit_ledger(tol, detail)
    if not detail:  # 台账缺失/不可读——原样上报，⛔不猜基线
        return code, msg
    path = card_path or LEDGER_WATCH_CARD
    now = force_now or datetime.now()
    status, prev = _watch_read_baseline(path) if os.path.exists(os.path.dirname(path)) \
        else ("missing-dir", set())
    suspects = set(detail["suspects"])
    added = [] if status in ("first", "broken", "missing-dir") else sorted(
        suspects - prev, key=_watch_seq_key)
    removed = [] if status in ("first", "broken", "missing-dir") else sorted(
        prev - suspects, key=_watch_seq_key)
    due = now + timedelta(days=LEDGER_WATCH_DUE_DAYS)
    content = _watch_render(detail, added, removed, status, now, due)
    if status == "missing-dir":
        ok, err = False, f"显形落点目录不在位（{os.path.dirname(path)}）——⛔不往未知目录创建"
    else:
        ok, err = _watch_write(path, content)
    head = detail["head"]
    tag = ("AUDIT:WATCH:BASELINE" if status == "first" else
           "AUDIT:WATCH:RESET" if status == "broken" else
           "AUDIT:WATCH:SKIP" if status == "missing-dir" else
           "AUDIT:WATCH:ALERT" if added else "AUDIT:WATCH:OK")
    out = (f"{tag} {head}\n基线 {len(prev)}→{len(suspects)}"
           f"｜新增 {len(added)}{'（' + ', '.join(added) + '）' if added else ''}"
           f"｜消解 {len(removed)}{'（' + ', '.join(removed) + '）' if removed else ''}")
    out += f"\n机器卡：{'已重写 ' + path if ok else '⛔未落盘 ' + err}"
    if not ok:
        return 1, out + "\n（显形断链＝有闸无监控·LRN-202610-02 病型·请查落点权限）"
    return (1 if added else 0), out



def _trunc(s, head=20, tail=16):
    """会话标签限长：中间省略、头尾都留。
    ⛔只截尾部——存量 cloud-sbf cohort 的标签前 38 字符完全相同，区分量在尾巴
    （`…%3A7c96071b.json` vs `…%3Acron%3A3503…json`），截尾会让三组输出看着一模一样。"""
    if len(s) <= head + tail + 1:
        return s
    return s[:head] + "…" + s[-tail:]


def _human_gap(seconds):
    """时距白话化（秒/分/天三档）——对账输出给人判量级用，⛔不精确到无意义的位数。"""
    s = abs(seconds)
    if s < 90:
        return f"{int(s)}s"
    if s < 7200:
        return f"{s / 60:.0f}min"
    return f"{s / 3600 / 24:.1f}d"


def verify(tool=None, text_file=None):
    """校验（v1.4.0·与 record 同口径）：--text-file 优先（收尾传文本·session 派生同 record），
    否则回退会话探测。两者口径一致才能对账成功。"""
    if text_file:
        try:
            with open(os.path.expanduser(text_file), encoding="utf-8") as fh:
                text = fh.read()
        except Exception as e:
            return 1, f"--text-file 读取失败（{text_file}）：{e}"
        if not text.strip():
            return 1, f"--text-file 内容为空（{text_file}）"
        sess = f"{(tool or 'unknown')}:{hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]}"
    else:
        sess, text = load_latest_text(tool)
        if not sess:
            return 1, "无会话历史"
    seal = compute_seal(sess, text)
    if seal is None:
        return 0, "最新消息无三明智完成签名（无需校验）"
    chain = read_chain()
    if not chain:
        # v4.4.13·R5-N6：TW-07 分流漏做的第 4 支——新机器/新端首跑（seal.log 运行时态不入库，clone 后必空）
        # 旧版单方指控"可能被清空"=对无害常态的假指控同型复发。二因并陈，⛔不选边。
        return 1, "seal.log 为空但检测到三明智签名——二因并陈：本机从未封口（seal.log 运行时态不入库·换机/新端重起链=常态，跑 record 即起链）或既有链被清空（若本机曾封口=事故，查备份+mtime）；链自身不可分辨（v4.4.13·R5-N6）"

    # 链完整性逐跳校验
    for i, entry in enumerate(chain):
        ts, session, s, prev, h = entry[:5]
        exp_prev = chain[i - 1][4] if i > 0 else "GENESIS"
        # v1.6.0 字段数分式：5=老式（祖父化不追红）；7=新式含键字段；6=撕裂行按断裂报
        if len(entry) >= 7:
            exp_h = self_hash_v2(ts, session, s, prev, entry[5], entry[6])
        elif len(entry) == 6:
            return 1, f"链撕裂 @{i}：6字段半提交行（键字段只落一半）——该条被改写或并发撕裂"
        else:
            exp_h = self_hash(ts, session, s, prev)
        if prev != exp_prev:
            return 1, f"链断裂 @{i}：prev 不连续（{prev} ≠ {exp_prev}）——日志被篡改/删除过"
        if h != exp_h:
            return 1, f"链断裂 @{i}：self_hash 不匹配（{h} ≠ {exp_h}）——该条被改写"

    # 最新会话指纹对账——根治对抗3（删链尾放行漏洞 v1.1.1）：
    # 不能用「链中存在当前会话记录」判走（会放行删尾），必须要求当前会话记录=链最后一条，
    # 任何删尾/删中间跳都会使「最后一条≠当前会话」或中断 prev/self_hash 而拦截。
    tail = chain[-1]
    if tail[1] != sess:
        # v4.4.12·R4-TW-07：三态分流——旧版把"本会话根本没封口"也报成"链尾可能被删除"，
        # 完好链上跑裸 verify 的只读审计者被指控删档（R4 实测 68 跳完好链中招即为证）。
        if not any(t[1] == sess for t in chain):
            # 二因并陈不选边：链上无本会话记录，"没封过口"与"封过但被删(链尾/中间跳)"同态——
            # 旧版武断报"可能被删除"=对未封口者假指控(R4-TW-07 本体)；反向只报"未封口"=稀释删档警报(对抗3考题抓住的过冲)。
            return 1, f"链完整（{len(chain)} 跳）但链中无当前会话记录——二因并陈：本会话未封口（无害·跨会话对账请 --tool 指名或先 record）或本会话记录已从链上被删除（若此前已封口=事故，链尾/他跳删档皆此态，查备份+mtime）；链自身不可分辨此二态，⛔不假称定论（v4.4.12·R4-TW-07 中性化）"
        _txt_key = re.match(r'^[^:]+:[0-9a-f]{12}$', str(tail[1]))
        _hint = ('；⚠️口径不同源（非删除）：链尾键形如「端名:文本sha1前12」＝该跳由 record --text-file 封口，'
                 '而本次 verify 未传同一文件＝用运行时会话 id 比对，两者永不相等；'
                 '要复现一致请 `verify --text-file <同一文件>`（D18·v4.4.13 只补文案·判定与退出码未变）'
                 ) if _txt_key else ''
        return 1, f"链完整（{len(chain)} 跳）但链尾会话 {tail[1]} ≠ 当前会话 {sess}——当前会话记录不在链尾（可能被删除/被他会话后来居上）{_hint}"
    if tail[2] != seal:
        return 1, f"当前会话指纹与日志不一致——输出被改过（记录值 {tail[2]} ≠ 重算值 {seal}）"
    return 0, f"链完整（{len(chain)} 跳）且链尾=当前会话指纹一致 ✅"


# ---------- 决策卡回访挂载（v1.2.0 · G2 回访机制 M2 工具层） ----------

# v1.4.2 实跑取证：`record --help` 被 parse_kv 当成未知 kv 吞掉 → 走无 --text-file 的回退分支
# → 对探测到的**他端老会话**真写了一条封口（幻影链尾）。未知 flag 必须显式拒绝，⛔不猜测。
KNOWN_FLAGS = {"tool", "text-file", "followup", "predict", "falsify", "deadline",
               "default", "window", "depth", "bias", "actual", "cause", "fix", "mechanism",
               "key-file", "tolerance", "full"}


def parse_kv(args):
    """解析 --key value 参数对（轻量·不引 argparse 保持脚本极简）。"""
    kv, i = {}, 0
    while i < len(args):
        tok = args[i]
        if tok.startswith("--"):
            kv[tok[2:]] = args[i + 1] if i + 1 < len(args) else ""
            i += 2
        elif tok.startswith("-") and len(tok) > 1:
            # v4.4.13·R5-N5：单横线 token 旧版被 else 静默跳过——`record --tool X -h --text-file f`
            # 曾 rc=0 照常写链（-h 吞进跳过通道），与 :390"未知 flag 必须显式拒绝·⛔不猜测"不自洽。
            # v4.4.14·R6①补全：lstrip 后直接做键会被已知 flag 别名旁路（`-tool W` 剥出 tool 键→
            # 躲过黑名单、值被吞、tool 降级空值走 mtime 探测=削弱多端定向保证）。
            # 现统一加"·"前缀成永不合法键——单横线无论是否已知 flag 别名，一律确定性拒绝。
            kv["·" + tok.lstrip("-")] = ""
            i += 1
        else:
            i += 1
    return kv


def _dr_lock_path():
    return DECISION_ROOM_PATH + ".lock"


def _acquire_path_lock(lp, timeout_s=5.0):
    """路径级原子锁（v1.6.1·文件锁·WorkBuddy 沙箱根治）。

    载体=文件，acquire 用 os.open(O_CREAT|O_EXCL) 原子创建，release/stale 用 os.unlink。
    ⛔DO NOT 改回 os.mkdir/os.rmdir 目录锁——原因是 WorkBuddy 沙箱对家目录/工作区路径禁止
    rmdir（代理层 PermissionError·errno=None），mkdir 成功而 rmdir 必失败=锁永久残留，
    第二次 record 必死（2026-10-21 实证：closeout 连跑三次全 FAIL，seal 本体却已写入）。
    沙箱实测：rmdir 仅 /private/tmp、/var/folders 放行；unlink 与 rename 全域放行。

    v1.5.6（2026-10-17）保留条款：EEXIST 双形态归一——沙箱代理层会把 host 侧 EEXIST
    重抛成 PermissionError，故用 errno==17 / "EEXIST" 字面判存在性，非"已存在"类错误照常抛。
    """
    import time as _t
    deadline = _t.time() + timeout_s
    while True:
        try:
            fd = os.open(lp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            os.close(fd)
            return True
        except OSError as e:
            is_exists = (
                isinstance(e, FileExistsError)
                or getattr(e, "errno", None) == 17
                or "EEXIST" in str(e)
            )
            if not is_exists:
                raise
            # 旧版目录锁残留：沙箱禁 rmdir，无法自愈 → 明确报错，⛔不静默空转到超时
            if os.path.isdir(lp):
                print(
                    f"WARN: 旧版目录锁残留 {lp}（沙箱禁 rmdir，无法自愈）。清锁："
                    f"python3 -c \"import os;os.rename(r'{lp}', r'%s/stale_lock_$$')\"" % tempfile.gettempdir(),  # v1.5.x·2026-12-12 /tmp 归一（清锁提示随系统临时目录·⛔macOS 专用 /private/tmp 字面）
                    file=sys.stderr,
                )
                return False
            try:
                if _t.time() - os.path.getmtime(lp) > 30:
                    os.unlink(lp)
                    continue
            except OSError:
                pass
            if _t.time() > deadline:
                return False
            _t.sleep(0.05)


def _release_path_lock(lp):
    """释放路径锁（v1.6.1：unlink 释放，兼容旧目录锁；失败不再静默）。"""
    try:
        os.unlink(lp)
    except FileNotFoundError:
        pass  # 已被 stale 夺取或从未创建，属正常路径
    except IsADirectoryError:
        # 旧版目录锁：沙箱禁 rmdir，尽力尝试，失败给出 rename 清锁指引
        try:
            os.rmdir(lp)
        except OSError as e:
            print(f"WARN: 旧版目录锁释放失败 {lp}: {e}（沙箱禁 rmdir，用 os.rename 清锁）",
                  file=sys.stderr)
    except OSError as e:
        print(f"WARN: 锁释放失败 {lp}: {e}（下次获取可能 EEXIST）", file=sys.stderr)


def _acquire_dr_lock(timeout_s=5.0):
    """decision-room 锁（v4.4.9·R1-P1-01）。"""
    return _acquire_path_lock(_dr_lock_path(), timeout_s)


def _release_dr_lock():
    _release_path_lock(_dr_lock_path())


def next_seq():
    """扫描现有 FU-{seq} 最大值 +1（缺号不回填——台账序号只增不重排）。
    ⛔调用方必须先持 _acquire_dr_lock()（v4.4.9·R1-P1-01：扫描与追加须同一临界区）。"""
    mx = 0
    if os.path.exists(DECISION_ROOM_PATH):
        with open(DECISION_ROOM_PATH, encoding="utf-8") as fh:
            for ln in fh:
                m = re.match(r"^## FU-(\d+)", ln.strip())
                if m:
                    mx = max(mx, int(m.group(1)))
    return mx + 1


# 判假方式（可证伪性）硬拦起点 = 工单 §六 D10 到期日。起点前只 WARN，
# 起点后缺字段拒绝登记——多端收尾契约不当场打断，但欠账有明确到期。改此一行即可回落。
FALSIFY_HARD_SINCE = "2026-09-25"


def register_followup(kv, session=None):
    """向 decision-room.md 追加一条「待回访」登记（G2 应回访标记·封口时机械落账）。
    Fail-Closed：台账缺失→拒绝（不静默造头部，防脚本头与文档版漂移）；任务简述为空→拒绝。"""
    if not os.path.exists(DECISION_ROOM_PATH):
        return 1, f"decision-room.md 不存在（{DECISION_ROOM_PATH}）——先建台账再登记"
    task = kv.get("followup", "").strip()
    if not task:
        return 1, "--followup 任务简述为空——拒绝登记（缺字段=退回）"
    if session is None:
        sess, _ = load_latest_history()
        session = sess or "未知会话"
    deadline = kv.get("deadline", "").strip() or "（未填·⚠️到期不显形，只能靠人记得）"
    default = kv.get("default", "").strip() or "（无·⚠️黑洞候选：无默认分支=未裁定时系统不知道该干什么）"
    falsify = kv.get("falsify", "").strip()
    warn = ""
    if not falsify:
        if datetime.now().strftime("%Y-%m-%d") >= FALSIFY_HARD_SINCE:
            return 1, ("--falsify 判假方式缺失——拒绝登记（自 " + FALSIFY_HARD_SINCE +
                       " 起硬拦）。写清『出现什么观测结果即证明本预测错了』——"
                       "FU-4 判例：条件式预测把本方会做的修复当前件＝恒真预测，不可回访计分")
        falsify = "（缺·弱判据·" + FALSIFY_HARD_SINCE + " 起缺则拒绝登记）"
        warn = " ⚠️弱判据（未写判假方式）"
    # ── 幂等去重（2026-10-06 修复·FU-129 丢卡根因 L2）──
    # 病根：register_followup 本无去重 ⇒ N 次重跑 = N 条垃圾卡（实测 3 次→3 条）。
    # 键 = 会话 + 任务 + 预测 + 判假方式（四元组·语义身份）
    # ⛔ 只用"任务名"作键实测翻车（同任务名+不同预测的两张真卡被误吞成 1 条·误吞比造垃圾更隐蔽）
    # 降级：历史空占位卡（"- 预测：（未填）"/"- 判假方式：（缺"）走任务名键；
    #       ⛔ 降级条件须严格，"含任务名即命中"会让误吞回归（实测翻车二次）。
    try:
        with open(DECISION_ROOM_PATH, "r", encoding="utf-8") as fh:
            _dr_text = fh.read()
        _pv = kv.get("predict", "").strip()
        if task:
            for _blk in _dr_text.split("\n## FU-"):
                if f"- 任务：{task}" not in _blk or f"会话:{session}" not in _blk:
                    continue
                _blk_pv_empty = ("- 预测：（未填）" in _blk) or ("- 判假方式：（缺" in _blk)
                if _blk_pv_empty:
                    _hit = True          # 历史空占位卡：任务名+会话 足以判同一条
                else:
                    _hit = (f"- 预测：{_pv}" in _blk) and (f"- 判假方式：{falsify}" in _blk)
                if _hit:
                    return 0, "已登记过（幂等命中·四元组或降级键·不重复建卡）"
    except OSError:
        pass
    if not _acquire_dr_lock():  # v4.4.9·R1-P1-01：next_seq→append 原子临界区起点
        return 1, (f"decision-room 锁获取超时——本次登记拒绝，请重试（Fail-Closed，不产同秒双序号）"
                   f"；残留非空锁人工恢复：rm -rf '{DECISION_ROOM_PATH}.lock'（v4.4.12·R4-TW-05）")
    seq = next_seq()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    depth = kv.get("depth", "").strip() or "未标"
    entry = (
        f"\n## FU-{seq} · 状态:待回访\n"
        f"- 任务：{task}\n"
        f"- 深度：{depth}\n"
        f"- 预测：{kv.get('predict', '').strip() or '（未填）'}\n"
        f"- 到期日：{deadline}\n"
        f"- 到期默认：{default}\n"
        f"- 判假方式：{falsify}\n"
        f"- 回访窗口：{kv.get('window', '').strip() or '（未填）'}\n"
        f"- 登记：{now} · 发起方式:机制封口自动登记 · 会话:{session}\n"
        f"- 实际：（待回访）\n"
        f"- 偏差类型：（待回访）\n"
        f"- 归因：（待回访）\n"
        f"- 修正动作：（待回访）\n"
    )
    try:
        with open(DECISION_ROOM_PATH, "a", encoding="utf-8") as fh:
            fh.write(entry)
    finally:
        _release_dr_lock()  # 临界区终点：seq扫描+落盘成对（R1-P1-01）
    return 0, f"已登记 FU-{seq}（待回访）{warn}"


def _ledger_append(seqs, count):
    """followup 留痕：追加一行 {ts, count, seqs}。写失败不炸筛查，但把原因回传供显形。"""
    try:
        with open(FOLLOWUP_LEDGER, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                                 "count": count, "seqs": list(seqs)}, ensure_ascii=False) + "\n")
        return ""
    except Exception as e:
        return "%s: %s" % (type(e).__name__, str(e)[:100])


def _ledger_rows():
    """读全部留痕行 → [(ts_str, seqs_list)]；坏行跳过、文件缺失/不可读 → []（由调用方朝拒不放行）。"""
    rows = []
    try:
        with open(FOLLOWUP_LEDGER, encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    d = json.loads(ln)
                except Exception:
                    # v4.4.11·R3-N7：留痕坏行从静默跳过改显形（与 seal.log 畸形行显形同族口径·仍 Fail-Closed 不放行）
                    print(f"⚠️ followup 留痕跳过坏行: {ln[:40]}…（显形不封口·mechanism 判定不受影响）", file=sys.stderr)
                    continue
                if isinstance(d, dict) and d.get("ts"):
                    rows.append((str(d["ts"]), [str(x) for x in d.get("seqs", [])]))
    except Exception:
        return []
    return rows


def _mechanism_anchored(seq):
    """判「本 seq 是否由机制发起的回访」：新鲜度窗内**任一次** followup 留痕命中该 seq。
    返回 (bool, 说明)。缺留痕/全坏行/无一新鲜/查无此 seq → 一律 False（Fail-Closed·⛔不静默放行）。
    为何取"窗内任一行"而不是"仅最近一行"：多端多窗并发下，别人一次不同范围的筛查不得把自己的
    锚点挤掉（实锤：本端夹具漏隔离，写进实盘留痕后把真筛查那行盖掉→真卡被误拒）。
    ⛔ 但新鲜度仍是硬条件，不得退化成"历史上出现过一次就算"。"""
    rows = _ledger_rows()
    if not rows:
        return False, ("无可用 followup 留痕（%s 不存在/为空/全坏行）——标 mechanism 无外部锚。"
                       "先跑 `python3 scripts/triwich_seal.py followup` 再由机制发起回访；"
                       "若本次确由人工/记忆发起，请如实改填 --mechanism manual 或 AI想起" % FOLLOWUP_LEDGER)
    now = datetime.now()
    min_age, hit, fresh = None, False, 0
    for ts, seqs in rows:
        try:
            age = (now - datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S")).total_seconds() / 3600.0
        except Exception:
            continue
        if age > MECHANISM_MAX_AGE_HOURS:
            continue
        fresh += 1
        if min_age is None or age < min_age:
            min_age = age
        if str(seq) in seqs:
            hit = True
    if hit:
        return True, "留痕锚定 OK（%.1f 小时前有筛查命中本 seq·窗内新鲜留痕 %d 行）" % (min_age, fresh)
    if min_age is None:
        return False, ("留痕 %d 行无一在 %dh 新鲜度窗内——该 seq 的 mechanism 声明缺当期外部锚，"
                       "重跑 followup 后再销账（或如实改标 manual/AI想起）"
                       % (len(rows), MECHANISM_MAX_AGE_HOURS))
    return False, ("FU-%s 不在窗口内任一次 followup 留痕的命中列表内（最近一次筛查于 %.1f 小时前·新鲜留痕 %d 行）——"
                   "未经前置筛查的销账不得标 mechanism（或如实改标 manual/AI想起）"
                   % (seq, min_age, fresh))


OVERDUE_DETAIL_MAX = 4  # 超期项逐条显形的上限——口径同 core-soul 待你块「每轮开口项 ≤4 条」：
# 超过 4 条时逐条列＝没列（实测 183 条全量逐条＝32.8KB/轮，48 天 0 处置），改出「批量裁决桶」行。
STALL_RED_DAYS = 3      # 同一张超期卡连续出现在 ≥3 个「跑过筛查的自然日」而零处置 ⇒ 判「显形已失效」升红。
# 单位取「有留痕的不同自然日」而非日历日/轮次：日历日会让周末无跑轮时虚高，轮次会让同一天双跑（dry-run+实跑）
# 把连击吹起来。一天最多算一次处置机会=48 天 0 销账那种堆积在第 3 个有活动的日子就必红。
END_TOP_N = 6           # 按端行只列前 6 类：实测 170 条超期散在 20 种会话形态上（含 12 类各 1 条的长尾），
                        # 全列等于把噪音从「逐条」搬到「按端」——长尾折成一条计数，明细走 --full。


def _stall_days(seq, rows, today):
    """这张卡已连续在多少个「跑过筛查的日期」里在场而没被处置（含本轮·算到 STALL_RED_DAYS 即止）。
    真源=既有 `followup_ledger.log` 留痕（⛔为滞留另建第二本账）：每行 seqs=当轮全部待回访。
    先按天折叠再走连击——同一天多行（dry-run+实跑）只算一次处置机会；某天完全没跑轮则跳过不算断
    （无活动日≠错过处置）；某天跑了但没这张卡 ⇒ 当时已被销账/作废 ⇒ 连击断
    （⛔不断的话，一张 48 天没人动的卡反而永远算不出滞留）。"""
    by_day = {}
    for ts, seqs in rows:
        d = str(ts)[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d) or d > today:
            continue  # 坏行/未来行不污染计数
        by_day[d] = by_day.get(d, False) or (seq in seqs)
    n = 1  # 本轮：调用方只喂当前在场的超期卡，今天必然算一次处置机会
    for d in sorted(by_day, reverse=True):
        if d >= today:
            continue
        if not by_day[d]:
            break
        n += 1
        if n >= STALL_RED_DAYS:
            break
    return n


def _norm_end(raw):
    """端名形态归一：只用于显示层分桶键，⛔不回写卡面（卡面文本是六端共写的历史账）。
    构造事实：record --text-file 路径的会话键 = `端名:文本sha1前12`（:391）⇒ 首段即端名；
    旧形态无冒号（尾部直接跟哈希）与探测回退形态（`agent%3A…%3A….json`，未定向）各自折叠/归未标端。
    实测同一端两种写法（`Qoder CN` 41 / `qodercn` 30、`workbuddy` 12 / `WorkBuddy` 11），
    不归一则任何「按端派单/按端统计」漏掉近一半 CN 项。"""
    s = (raw or "").replace("%3A", ":").replace("%3a", ":")
    if ":" in s and s.split(":", 1)[0].strip().lower() in ("", "agent"):
        return "未标端"          # 探测回退形态=会话 id 不是端名，不许冒充一个端
    s = s.split(":", 1)[0]
    s = re.sub(r"[0-9a-f]{12,}.*$", "", s)  # 无冒号旧形态：折叠尾部哈希尾巴
    return re.sub(r"[^a-z0-9]", "", s.lower()) or "未标端"


def _seq_ranges(seqs):
    """序号折叠：['1','2','3','7'] → '1-3,7'。桶的抓手是序号不是任务文本（批量裁决按号点名）。"""
    ns = sorted({int(s) for s in seqs if str(s).isdigit()})
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append(str(ns[i]) if i == j else "%d-%d" % (ns[i], ns[j]))
        i = j + 1
    return ",".join(out)


def _followup_marks(it, today):
    """单卡显形标记（v1.5.1 三态 + v1.4.1 弱判据族）——返回 (超期?, 标记串)。
    ⛔筛查只显形，不替立单端代写判据（判据属立单者的判断，代写=制造第二本账）。"""
    weak = ""
    if not it["falsify"]:
        weak += " ⚠️无判假式(回访无法计分·请立单端自补·v1.4.1 起 record 已硬拒此类)"
    elif it["falsify"].startswith("（缺"):
        weak += " ⚠️弱判据"
    md = re.match(r"^(\d{4}-\d{2}-\d{2})", it["deadline"].strip())
    overdue = bool(md and md.group(1) < today)
    if overdue:
        weak += " 🔴超期未裁(到期%s)" % md.group(1)
    elif not it["default"] or it["default"].startswith("（无"):
        # 存量卡根本没有"- 到期默认："行（解析成空串）时同样必须显形——
        # 只认新格式占位符＝老卡永远静默绿，正是本机制要根治的那个洞（2026-09-18 自查抓到）
        weak += " ⚪无到期默认(黑洞候选)"
    return overdue, weak


def _pending_items():
    """读 decision-room 全部「在队」卡的字段（纯读·⛔不留痕——留痕是 followup 筛查腿的动作）。
    判定本体一律在 fu_status（唯一住所），本函数只搬运不判定（v1.6.9 抽取：封口核验腿与筛查腿
    必须共用同一把尺，否则又长成"一个语义两套读"——FU-126 隐身 79 天就是这么来的）。"""
    if not os.path.exists(DECISION_ROOM_PATH):
        return []
    items, cur = [], None
    with open(DECISION_ROOM_PATH, encoding="utf-8") as fh:
        for ln in fh:
            s = ln.strip()
            m = FU_HEAD_RX.match(s)
            if m:
                # v1.6.7 状态判定放宽：按「含待回访」而非整段相等——实证两类卡被精确相等静默吞掉：
                # FU-126「已落地·待回访验证」（2026-10-06 登记，四件套至今未回填，从未进过任何一轮筛查）、
                # FU-256「待回访（2026-12-24 抽验复活）」（人写的注解=卡片从队列消失，且无任何告警）。
                # v1.6.8 判据本体迁至 fu_status.is_pending（作废/已回访按前缀排除，整行不截断）。
                cur = {"seq": m.group(1),
                       "pending": is_pending(m.group(2)),
                       "task": "", "predict": "", "window": "", "falsify": "",
                       "deadline": "", "default": "", "reg": ""}
                if cur["pending"]:
                    items.append(cur)
            elif cur and cur["pending"]:
                for pre, key in (("- 任务：", "task"), ("- 预测：", "predict"),
                                 ("- 回访窗口：", "window"), ("- 判假方式：", "falsify"),
                                 ("- 到期日：", "deadline"), ("- 到期默认：", "default"),
                                 ("- 登记：", "reg")):
                    if s.startswith(pre):
                        cur[key] = s[len(pre):].strip()
    return items


def _stall_flags(overdue, today):
    """给超期卡打「连续在场零处置」计数并划出红级，返回红卡列表（真源=followup_ledger.log 留痕）。"""
    rows = _ledger_rows()
    for it in overdue:
        it["stall"] = _stall_days(it["seq"], rows, today)
    return [it for it in overdue if it["stall"] >= STALL_RED_DAYS]


def stall_red_now():
    """封口核验用的当前红级卡（只读）。⛔顺手 `_ledger_append` 留痕——那会把「验了一次」冒充
    「今天筛过一轮」，直接污染滞留计数（连击判据的前提是留痕=处置机会在场）。
    返回 (红卡列表, 台账态)：台账态 ∈ {"ok","room-missing","room-unreadable"}——
    ⛔把「卡面不可达」混进「红=0」（#C440 边界态出独立状态名，判据同 `fu_status.read_pending`：
    不可达≠0 条；静默当 0 就是 FU-126 那类"某一面看不见"的复读）。"""
    if not os.path.exists(DECISION_ROOM_PATH):
        return [], "room-missing"
    try:
        items = _pending_items()
    except OSError:
        return [], "room-unreadable"
    if not items:
        return [], "ok"
    today = datetime.now().strftime("%Y-%m-%d")
    for it in items:
        it["overdue"], it["weak"] = _followup_marks(it, today)
    return _stall_flags([it for it in items if it["overdue"]], today), "ok"


# v1.6.9 读取腿：键文件红行出口行（格式真源=pages/p-mechanism.md 回访锁段·⛔在别处另写一份判据）
DISPOSE_RX = re.compile(r"滞留处置\s*[:：]\s*([^\n]*)")
FU_SEQ_RX = re.compile(r"FU-(\d+)")


def stall_disposition(key_file, red, state="ok"):
    """红行必须有出口——v1.6.6 规则只写在文本里，2026-12-25 实测零消费者（皮叔令「✓」补这条腿）。
    只判「键文件有没有逐张点名」，⛔评价理由文本质量（那是人审面，脚本装评价=第二次本账）。
    卡面不可达 → SKIP（⛔冒充 red=0，也⛔把环境缺失做成封口死锁——拒封只针对"有红卡却没出口"）。
    返回 (ok, 机器行, 补法说明)。"""
    if state != "ok":
        return True, "STALL-DISPOSITION:SKIP %s（判定面缺失·⛔读作 red=0/已验证）" % state, ""
    if not red:
        return True, "STALL-DISPOSITION:OK red=0", ""
    ids = {it["seq"] for it in red}
    if not key_file:
        return False, "STALL-DISPOSITION:FAIL red=%d 无键文件可核" % len(ids), (
            "有 %d 张红级滞留卡，但本次封口没带 --key-file——红行出口无法核验，"
            "拒绝封口（Fail-Closed·带上本轮键文件重跑）" % len(ids))
    path = os.path.expanduser(key_file)
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except Exception as e:
        return False, "STALL-DISPOSITION:FAIL red=%d 键文件不可读" % len(ids), (
            "键文件 %s 读不到（%s）——红行出口无法核验，拒绝封口（Fail-Closed）" % (path, e))
    stated = set()
    for seg in DISPOSE_RX.findall(text):
        stated |= set(FU_SEQ_RX.findall(seg))
    missing = sorted(ids - stated, key=int)
    if missing:
        named = "、".join("FU-" + m for m in missing)
        return False, "STALL-DISPOSITION:FAIL red=%d 未点名=%s" % (len(ids), named), (
            "本轮有 %d 张红级滞留卡（连续 ≥%d 个筛查日在场零处置），键文件 `滞留处置：` 行未点名 %s。\n"
            "       三态出口任一：① `triwich_seal.py resolve <seq>` 销账 ② 改卡面到期日顺延 ③ 头行作废（先例 FU-10）；\n"
            "       本轮确要不动 → 在键文件写一行：`滞留处置：%s 不动，理由：<一句话>`"
            "（理由质量归人审，本腿只判点名）" % (len(ids), STALL_RED_DAYS, named, named))
    return True, "STALL-DISPOSITION:OK red=%d 已点名" % len(ids), ""


def followup_list(full=False):
    """待回访前置筛查：列出全部状态含「待回访」的条目（Step0 键铸造后跑·命中即先回访再分析）。
    无待回访也 exit 0（筛查本身不阻塞，命中后的处置由步序约束）。
    v1.6.5 显形分档：超期项 >OVERDUE_DETAIL_MAX 条时出「批量裁决桶」（按月×序号段＋按端归一计数），
    其余（未到期/黑洞/少量超期）仍逐条；--full 回到 v1.6.4 全量逐条形态（⛔不删信息只换形态）。
    v1.6.6 滞留连击：超期项带「连续几个筛查日在场零处置」计数，≥STALL_RED_DAYS 升红并给三态出口；
    两种档位都出 FOLLOWUP-STALL 机器段（滞留显形⛔只挂桶档）。"""
    if not os.path.exists(DECISION_ROOM_PATH):
        return 0, "decision-room.md 不存在——无待回访（台账未建）"
    items = _pending_items()
    if not items:
        _ledger_append([], 0)  # 空结果同样留痕=「这次确实查过」的证据
        return 0, "无待回访条目（0 条）"
    today = datetime.now().strftime("%Y-%m-%d")
    for it in items:
        it["overdue"], it["weak"] = _followup_marks(it, today)
        m2 = re.search(r"会话:(.+)$", it["reg"])
        it["end"] = _norm_end(m2.group(1).rsplit(":", 1)[0] if m2 else "")
    parts = [f"{len(items)} 条待回访"]

    def _detail(it):
        st = " ⏳滞留%dd" % it["stall"] if it.get("stall", 0) >= 2 else ""
        return f"FU-{it['seq']}「{it['task']}」默认:{it['default'][:26]}{it['weak']}{st}"

    overdue = [it for it in items if it["overdue"]]
    # v1.6.6 滞留连击：显形≠消费——同一张超期卡连着几天被摆出来而没人动，说明"摆出来"这个动作
    # 已经不再产生处置（48 天 0 销账实证）。计数器只读既有留痕，⛔新增第二本账、⛔不改卡面。
    red = _stall_flags(overdue, today)  # v1.6.9 抽取：筛查腿与封口读取腿共用同一把尺（⛔两处各算一遍）
    worst = max(overdue, key=lambda x: (x["stall"], -int(x["seq"])), default=None)
    if full or len(overdue) <= OVERDUE_DETAIL_MAX:
        for it in items:
            parts.append(_detail(it))
    else:
        rest = [it for it in items if not it["overdue"]]
        by_mon, by_end = {}, {}
        for it in overdue:
            by_mon.setdefault(it["deadline"][:7], []).append(it)
            by_end[it["end"]] = by_end.get(it["end"], 0) + 1
        nolaw = sum(1 for it in overdue if "无判假式" in it["weak"] or "弱判据" in it["weak"])
        parts.append("🔴超期未裁 %d 条 → 批量裁决桶（超 %d 条逐条＝没列·回「桶名+处置」即可整桶裁；--full 看逐条）"
                     % (len(overdue), OVERDUE_DETAIL_MAX))
        for mon in sorted(by_mon):
            grp = by_mon[mon]
            parts.append("桶[%s到期] %d 条: %s ｜最久滞留 %dd"
                         % (mon, len(grp), _seq_ranges([g["seq"] for g in grp]),
                            max(g["stall"] for g in grp)))
        ends = sorted(by_end.items(), key=lambda x: (-x[1], x[0]))
        head, tail = ends[:END_TOP_N], ends[END_TOP_N:]
        seg = " / ".join("%s×%d" % (e, n) for e, n in head)
        if tail:
            seg += " / 其余 %d 类共 %d 条" % (len(tail), sum(n for _e, n in tail))
        parts.append("按端: " + seg)
        if nolaw:
            parts.append("桶内 ⚠️无判假式/弱判据 %d 条（销账时无法计分）" % nolaw)
        for it in rest:
            parts.append(_detail(it))
    if red:
        parts.append("🔴滞留升级 %d 张：连续 ≥%d 个筛查日在场零处置（最久 %dd·FU-%s）"
                     "→ 三态出口：resolve 销账 / 改到期日顺延 / 头行作废（先例 FU-10）；"
                     "本轮仍不动则须在本轮键文件写明不动的理由"
                     % (len(red), STALL_RED_DAYS, worst["stall"], worst["seq"]))
    parts.append("FOLLOWUP-STALL:%s max_days=%d overdue=%d red=%d"
                 % ("RED" if red else "OK", worst["stall"] if worst else 0,
                    len(overdue), len(red)))
    warn = _ledger_append([it["seq"] for it in items], len(items))
    if warn:
        parts.append("⚠️followup 留痕写入失败(%s)——本次销账将无法标注 mechanism（A 值口径依赖留痕）" % warn)
    return 0, " · ".join(parts)


def resolve(seq, kv):
    """回访销账：按 FU-{seq} 定位，状态翻转 待回访→已回访 + 回填四件套（实际/偏差/归因/修正）。
    按行改写（readlines→改行→writelines·指令编写规范 §1.5 禁切片拼接）；重复销账拒绝。"""
    # v4.4.12·R4-TW-01：序号双形态兼容——help/文档/台账展示均为 FU-N，实现内部曾是裸数字，
    # "文档教你按它走它拒你"+错误消息 FU-FU 双前缀=同一函数体三处口径打架。归一后三种写法皆可用。
    seq = str(seq).strip()
    if seq.upper().startswith("FU-"):
        seq = seq[3:]
    if not os.path.exists(DECISION_ROOM_PATH):
        return 1, "decision-room.md 不存在——无从销账"
    bias = kv.get("bias", "").strip()
    if bias not in BIAS_ENUM:
        return 1, f"偏差类型 {bias!r} 不在 B0-B9 枚举内——拒绝销账（Fail-Closed·防现场造枚举）"
    actual, cause, fix = kv.get("actual", "").strip(), kv.get("cause", "").strip(), kv.get("fix", "").strip()
    if not (actual and cause and fix):
        return 1, "缺 actual/cause/fix 任一项——拒绝销账（回访四件套须齐全·对齐决策卡schema）"
    mech = kv.get("mechanism", "manual").strip()
    if mech not in ("mechanism", "manual", "AI想起"):
        return 1, f"发起方式 {mech!r} 非法（mechanism/manual/AI想起）——拒绝（A 统计口径依赖此标记如实）"
    if mech == "mechanism":
        ok, why = _mechanism_anchored(seq)
        if not ok:
            return 1, "mechanism 声明被拒（G2 A 值物理锚）：" + why
    if not _acquire_dr_lock():  # v4.4.9·R1-P1-01：销账读改写与登记追加互斥
        return 1, (f"decision-room 锁获取超时——本次销账拒绝，请重试（Fail-Closed）"
                   f"；残留非空锁人工恢复：rm -rf '{DECISION_ROOM_PATH}.lock'（v4.4.12·R4-TW-05）")
    try:
        with open(DECISION_ROOM_PATH, encoding="utf-8") as fh:
            lines = fh.readlines()
        head = f"## FU-{seq} · "
        _hits = sum(1 for ln in lines if ln.startswith(head))
        if _hits > 1:
            # 锁前时代的历史碰撞善后（防线二）：同序号多卡=无法定向，⛔绝不前缀全量改写（一次销账双翻转）
            return 1, (f"存在 {_hits} 张 FU-{seq}（锁前时代碰撞遗留）——拒绝按序号全量翻转；"
                       "请人工把其中一张的卡号改为带后缀（如 FU-4b）消歧后重试（v4.4.9·R1-P1-01）")
        in_scope, hit = False, False
        today = datetime.now().strftime("%Y-%m-%d")
        out = []
        for ln in lines:
            if ln.startswith(head):
                _h = FU_HEAD_RX.match(ln.strip())
                if _h and is_resolved(_h.group(2)):
                    return 1, f"FU-{seq} 已销过账——拒绝重复销账"
                hit, in_scope = True, True
                out.append(f"## FU-{seq} · 状态:已回访({today}) · 发起方式:{mech}\n")
                continue
            if in_scope and ln.startswith("## "):
                in_scope = False  # 进入下一节——停止回填
            if in_scope:
                if ln.startswith("- 实际："):
                    ln = f"- 实际：{actual}\n"
                elif ln.startswith("- 偏差类型："):
                    ln = f"- 偏差类型：{bias}\n"
                elif ln.startswith("- 归因："):
                    ln = f"- 归因：{cause}\n"
                elif ln.startswith("- 修正动作："):
                    ln = f"- 修正动作：{fix}\n"
            out.append(ln)
        if not hit:
            return 1, f"FU-{seq} 不存在——检查序号"
        with open(DECISION_ROOM_PATH, "w", encoding="utf-8") as fh:
            fh.writelines(out)
    finally:
        _release_dr_lock()
    return 0, f"FU-{seq} 已销账（发起方式:{mech}·偏差:{bias}）"


def main():
    args = sys.argv[1:]
    mode = args[0] if args else "verify"
    # v4.4.12·R4-TW-03/06：help 契约收窄为「仅首参」——旧版 ("--help" in args) 全行扫描 + `or True` 恒真式
    # 制造两类假成功：①`bogus --help` 中性化白名单闸 ②值位混入 -h/--help → rc=0 但动作没做。
    # 非首参的 --help/-h 现按未知参数确定性拒绝（bad-flag 消息附"用法=首参--help"指引）。
    # （旧注释里"未知 flag 拒绝不等于把 --help 也拒了"的诉求由首参通道满足，不再以旁路实现。）
    if mode in ("--help", "-h"):
        print(__doc__.strip().split("\n\n")[0])
        print("用法：triwich_seal.py record|verify --tool 端名 --text-file 结论文本文件 "
              "[--followup 任务 --predict 预测 --falsify 判假方式 --deadline YYYY-MM-DD --default no-op：… "
              "--window 窗口 --depth L1|L2|L3]")
        print("       triwich_seal.py followup [--full]| list | resolve 序号(裸数字或 FU-N 均可·如 3 / FU-3) --bias B? --actual … --cause … --fix … [--mechanism …]")
        print("       triwich_seal.py linkcheck --key-file 本轮键文件   (v1.6.0 键-链对账三态)")
        print("       triwich_seal.py audit-ledger [--tolerance 秒=3600]   (v1.6.3 台账↔封印链对账·只读)")
        print("       triwich_seal.py audit-watch  [--tolerance 秒=3600]   (v1.6.4 对账→相对基线差分→机器卡显形·日频自动链棒)")
        return 0
    if mode not in ("record", "verify", "followup", "list", "resolve", "linkcheck",
                    "audit-ledger", "audit-watch"):
        # v4.4.11·缝合修复：TW-3 help 闸上移时白名单闸被融丢（=R3-N2 修面不修链当场复发·被抓现行）——两闸并存：help 先给用法，未知子命令仍拒
        print(f"SEAL:FAIL 未知子命令 {mode!r}（可选 record/verify/followup/list/resolve/linkcheck/"
              f"audit-ledger/audit-watch·--help 看用法）")
        return 2
    kv = parse_kv(args[2:] if mode == "resolve" else args[1:])
    bad = sorted(set(kv) - KNOWN_FLAGS)
    if bad:
        print(f"SEAL:FAIL 未知参数 {bad}——拒绝执行（不猜拼错的 flag·⛔不静默写入·用法=首参 --help）")
        return 1
    if mode in ("record", "verify") and "text-file" in kv and not kv["text-file"].strip():
        # v4.4.13·R5-N1（P2·缺值族）：已知 flag 缺值/空值旧版 ≡ 未提供 → record/verify 静默换源
        # 封/对账了他会话（R5 实锤 `record --tool T --text-file`漏值→rc0 封进 agent%3Amain%3Aoldsession
        # =v1.4.2 幻影链尾同伤害级）。空值≠未提供：未提供才允许回退会话探测，空值=传参事故，确定性拒绝。
        print("SEAL:FAIL --text-file 给了值位但值为空——拒绝执行（空值≠未提供·⛔不静默换源；未提供时才回退会话探测·v4.4.13·R5-N1）")
        return 1
    if mode == "record":
        if "tool" in kv and not kv["tool"].strip():
            print("⚠️ --tool 空值=未定向（多端并发下将走 mtime 探测·跨会话错位封口面）——本次继续但请补端名（v4.4.13·R5-N1 显形）", file=sys.stderr)
        code, msg, sealed, sess = record(kv.get("tool"), kv.get("text-file"), kv.get("key-file"))
        out = f"SEAL:{'OK' if code == 0 else 'FAIL'} {msg}"
        if "followup" in kv and not str(kv["followup"]).strip():
            # v4.4.13·R5-N1：--followup 空值旧版被 if kv.get() 真值门整体吞掉=回访登记静默蒸发
            # （SKILL 宣称"任务简述为空=FAIL 退回补填"位于 register_followup 内，旧结构永远到不了那行）
            out += "\nFOLLOWUP:FAIL --followup 给了参数但值为空——退回补填（空值≠未提供·登记是收尾义务，⛔静默丢失=A值分母失真）"
            code = code or 1
        elif kv.get("followup"):
            # v4.12.36（2026-11-17 Qoder Desktop）：判据由 `sealed or code == 0` 收到 `code == 0 and sess 非空`。
            # 病名=「无完成签名（合规放行）」分支 code 也是 0 ⇒ 旧判据为它开门，登记出一张链上没有的
            # 孤儿回访卡（台账与封口链分叉=双本账，2026-11-17 补封事故实锤 FU-251）。
            # sess 非空才等价"本轮确有可封签名"；幂等命中（FU-129 当年要的正是这条）sess 亦非空 → 不回归。
            if code == 0 and sess is not None:
                # 2026-10-06 修复（FU-129 丢卡根因 L1）：原判据 sealed=False 有三来源
                # （无签名/幂等命中/锁失败），把"FU 不登记"一律挂在它上面 ⇒ 幂等重跑必丢卡。
                # 语义应取"链已闭合"= code==0；register_followup 已幂等（见上），重复调用不再建卡。
                fcode, fmsg = register_followup(kv, session=sess)  # v1.3.2：session 用 record 真值（修台账会话字段误取老端 fallback）
                out += f"\nFOLLOWUP:{'OK' if fcode == 0 else 'FAIL'} {fmsg}"
                code = code or fcode  # 登记是收尾义务·任一失败→非零（Fail-Closed）
            else:
                # v4.4.11·R3-N8：sealed=False 有三来源（无签名/链尾即本轮幂等命中/锁超时失败），旧文案一律说"无封口签名"=失真
                out += f"\nFOLLOWUP:SKIP 本轮未入链·不登记（原因见上一行：{msg[:40]}）"
    elif mode in ("followup", "list"):
        # v4.4.11·R3-N2：list 曾列 allow-list 却无 dispatch=静默落 verify（P3-08"消息错位"同型残留）——名实对齐
        code, msg = followup_list(full="full" in kv)
        out = f"FOLLOWUP-LIST:{'OK' if code == 0 else 'FAIL'} {msg}"
    elif mode == "resolve":
        code, msg = resolve(args[1] if len(args) > 1 else "", kv)
        out = f"RESOLVE:{'OK' if code == 0 else 'FAIL'} {msg}"
    elif mode == "linkcheck":
        code, msg = linkcheck(kv.get("key-file"))
        out = msg if msg.startswith("LINKCHECK") else f"LINKCHECK:{'OK' if code == 0 else 'FAIL'} {msg}"
    elif mode in ("audit-ledger", "audit-watch"):
        tol = LEDGER_TOL_DEFAULT
        if "tolerance" in kv:
            raw = str(kv["tolerance"]).strip()
            try:
                tol = int(raw)
            except ValueError:
                print(f"SEAL:FAIL --tolerance 非整数（{raw!r}）——拒绝执行（⛔不静默回退默认值·判据参数写错≠没给参数）")
                return 1
            if tol < 0:
                print("SEAL:FAIL --tolerance 为负——拒绝执行（容差=时间距离上限，负值无意义）")
                return 1
        code, msg = (audit_ledger_watch(tol) if mode == "audit-watch" else audit_ledger(tol))
        out = msg if msg.startswith("AUDIT") else f"AUDIT:{'OK' if code == 0 else 'FAIL'} {msg}"
    else:
        code, msg = verify(kv.get("tool"), kv.get("text-file"))
        out = f"SEAL:{'OK' if code == 0 else 'FAIL'} {msg}"
    print(out)
    return code


if __name__ == "__main__":
    sys.exit(main())
