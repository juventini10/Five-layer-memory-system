#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# TRUTH_OF: 脚本中心/分身/doenglingz_inject_prompt.py   # 真源声明·派生面须软链指向本件（v1.2.227 副本声明面）
"""
doenglingz_inject_prompt.py — UserPromptSubmit 钩子：童灵完整化（W1 上岗自证 + W3 域切片注入式路由）。

设计定位（数字分身设计哲学 05-K2 §6.2 完整双层 · 06 跨端适配 v1.12）：
- WB 端兑现「完整童灵」的机制层：core+L6 已常驻 USER.md（k2_slice_generator 产物）；
  本钩子补齐 L2~L5 域切片按需注入（W3）+ 上岗自证行（W1），使 WB 从「半层恒驻」升为「完整可达」。
- W1（上岗自证）：命中童灵调用词（启动童灵/用童灵/童灵评估/童灵帮我/让童灵/唤醒童灵…）
  → 输出含 SSOT hash 的上岗行，使「启动童灵」从零响应变为可观测动作（对齐 AutoClaw W1）。
- W3（域切片路由）：命中窄集触发词 → 读取对应 slices/<Ln>.md 注入上下文。
  注入式（读 live slices/ 而非缓存）→ 新鲜度天然满足，免 W2 心跳轮询（超越 AutoClaw 文档级降级）。
- 触发词窄集对齐 AutoClaw W3 已实证口径（防噪声）；slices/manifest.json 的 strategy 为「生成期宽集」，
  运行时刻意不采用——避免 方案/验证 等高频词触发 8899 字节 L3 噪声污染。
- SSOT hash：童灵·人格规格书.md sha256 前12位，**动态计算**（每次调用读规格书算 hash）→ 规格书变更自动反映，不靠硬编码记忆（愿景①全自动化·超越 AutoClaw W1 硬编码）。
- 失败默认放行（exit 0），绝不阻断对话（守卫编写规范原则1/2）。
- `--selfcheck` 模式打印挂载注册状态 + 切片映射 + SSOT。

端感知输出（根治依据 route_inject_prompt.py 同构）：
- ZCode：必须输出 {"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":ctx}} 否则被静默丢弃。
- Qoder CN（2026-09-04 实测更正）：**裸文本 stdout 被产品判 `winner=none (no parsed
  output)` 整轮丢弃**（questWindow/hooks.log 143/143 实证）→ 本端必须走 JSON envelope。
  协议判定收敛到 `hook_protocol.py` 单一真源（本脚本不再自选形态）。
- 其他端（WorkBuddy 等）：维持 sys.stdout.write(ctx) 原形态（实测吃 text·零回归）。
- `--prompt <text>` argv 模式（2026-09-05·AutoClaw 端接入）：AutoClaw 的 buluotuo-route-inject
  插件经 execFile 转发，hook stdin 在插件链路不可靠（route_inject_prompt.py 2026-08-13 同构实证）
  → 对齐 route 家族惯例走 argv 传参；`--src <端名>` 同时标注台账端归属（state 跨端共文件）。
  `--src auto`（2026-09-30 新增）= 由运行期环境变量自识别端，供**共用同一 hooks.json 的 Trae 系双端**
  （Trae Work / TraeCode）使用——写死单端名会让另一端的台账端归属与 W1 署名双双串端。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
# ⚠️ 本件路径取持字面（⛔改 runtime_paths 出口）——2026-10-18 自纠：本件是 W1 每轮必注入
#   关键路径，rp() 缺声明即 raise DeclNotFound（其 fail-loud 设计对普通脚本正确），
#   但对注入器而言 raise＝钩子崩＝上岗声明整体消失（装机态沙箱实测 rc=1/输出 0B）。
#   故本件豁免去硬码，理由与账见迁移卡 §四 发现14／§六 V1。
import sys
import os
import json
import datetime
import hashlib

# 检索入口（2026-11-29 全链根治·真源=童灵规格书 L1§1.5「kbask 唯一入口」）：
#   POSIX 端一律走 kbask（路径稳定器·自动探测引擎真身·留 .kb_call_log 调用物证）；
#   Windows 端无 bash，保留 python 直调 search_kb.py（仪器跟随端形态·⛔一刀切）。
#   路径用「占位符 + 运行时回退」：包内副本由安装器把 [记忆共享中心] 填成用户 MC；
#   作者机无该字面目录，自动回退 ~/个人AI档案（⛔硬编码作者路径，防迁移后再断）。
_MC_AUTHOR = "[记忆共享中心]"
# 占位符只在包内副本存在；作者机必须回落真实家目录。判据加 isabs：
#   ⛔裸 isdir 会被 cwd 下同名幽灵目录命中（2026-11-29 实锤：D1/D2 注入出字面 [记忆共享中心] 死路径）。
if not (os.path.isabs(_MC_AUTHOR) and os.path.isdir(os.path.join(_MC_AUTHOR, "脚本中心"))):
    # 目录名拆成两段拼接：避免 mirror-sync 脱敏把「个人AI档案」整词改写成占位符，
    #   否则包内副本的回退分支会变成 [记忆共享中心] 的空转。
    _MC_DEFAULT_NAME = "个人" + "AI档案"
    _MC_AUTHOR = os.path.join(os.path.expanduser("~"), _MC_DEFAULT_NAME)
_KB_ENTRY = ("python3 %s/脚本中心/search_kb.py" % _MC_AUTHOR) if os.name == "nt" else \
            ("env -u PYTHONHOME -u PYTHONPATH bash %s/脚本中心/kbask" % _MC_AUTHOR)
_TSL_EMIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tsl_emit.py")


def _lib_card_count():
    """运行时读实际立场卡数（v1.x·2026-12-12 WB端2.2.36反馈#3 根治）：
    W1 契约⑧注入文案⛔硬编码张数——旧静态数随库增长即漂移=虚报；端机库空时
    义务⑧变成结构性空转，还把「未检索」错记成端用户缺口。库面候选链对齐检索
    真源 search_kb 的 _LAYOUT_ALT["AILIB_DIR"]（2026-10-12 立场卡迁入 vault·
    旧位软链 72h 缓冲）与装机默认 <MC>/知识库/AI学习库；计数判据=特征文件
    「立场卡#S」前缀（与 search_kb._LAYOUT_FEATURE["AILIB_DIR"] 同源·排
    INDEX/台账等非卡件）。返回 (状态, 数)：
      ("ok", N>0)     —— 库面在位且有卡，N=实读张数
      ("empty", 0)    —— 库面在位但 0 张（库空·义务⑧本轮豁免）
      ("unknown", None) —— 候选库面全缺失（装机异常·读数不可用·义务照旧不虚报）
    ⛔UserPromptSubmit 热路径：只 listdir 库面一层（卡平铺），无 import 无向量。
    ⛔复用本件既有 _MC_AUTHOR 判据（isabs 防幽灵目录·拆段防脱敏），不新写路径。"""
    _cands = (
        # vault 候选=HOME 级（对齐 search_kb 布局探针 _roots 首选 ~/[日记仓库]·2026-10-06 ls 实证）
        os.path.join(os.path.expanduser("~"), "[日记仓库]", "2-知识库", "09-AI学习库"),
        os.path.join(_MC_AUTHOR, "知识库", "AI学习库"),
        os.path.join(_MC_AUTHOR, "AI学习库"),
    )
    for _d in _cands:
        try:
            if os.path.isdir(_d):
                _n = sum(1 for _f in os.listdir(_d)
                         if _f.startswith("立场卡#S") and _f.endswith(".md"))
                return ("ok" if _n else "empty", _n)
        except OSError:
            continue
    return ("unknown", None)


# 输出协议单一真源（2026-09-04 根治：本端裸文本被产品判"no parsed output"整轮丢弃）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# 2026-10-23：补父目录（作者侧真源=脚本中心/·hook_protocol.py 在父目录）
#   根因：分身/ 直跑时 hook_protocol 不在 sys.path → import 失败被 except 吞成 _hp=None
#        → 走降级裸文本 → 协议留痕一行不写（成长箱 内部记录）→ L3 收讫判据恒缺
#   ⚠️ 形态零变化：import 成功后走 hook_protocol.detect()，各端既有判定逐字不变
#      （WB 指纹=text·Qoder CN argv 声明=json），stdout 与降级裸文本同形，只多回一行留痕
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 自推导：作者侧=开发工具/·装机态=hooks/（同目录件互见·两环境通用·2026-09-20 根治 devtools 手工同步）
try:
    import hook_protocol as _hp
except Exception:
    _hp = None

_PAYLOAD = {}   # 本回合 stdin 载荷（供协议判定/留痕/端归属）
_SRC_LABEL = ""  # --src argv 端标注（AutoClaw 等插件转发端·台账 src 字段用）
# 版本机械载体：06 §1.6 与 CHANGELOG 长期以"v1.7"等手写号引用本件，但盘上无版本字段可对账
# （=守卫编写规范 §3.5「版本悬空引用」同型）。自 v1.8 起版本以本常量为真源，文档引用须与之一致。
# v1.54（2026-12-31·Qoder Desktop·皮叔令「按建议顺序修到底」）：①灭假已加载——域切片正文真拼入 parts 才计入
#   _injected/已加载切片/slices_injected，且投递上限=L4-2 ≤2 片（原 10-26 后只报文件名不注正文却写已加载）；
#   ②L3 窄集剔除「是不是/能不能」等宽词，L3 瘦回通用核＋§3.5 条目 triggers 自动单条展开（≤2 条）＋§3.7 预测场景专注；
#   ③月拍派发块挂 L3 未分流候选点名（零欠账零噪声），收口经 --seal-check 内含 L3 闭环检查；自检增 _smoke_slice_delivery 与 L3 strategy 对账。
# v1.55（2026-12-31·全受众通用两态对齐）：取消 l3_prediction 专用分支与 3.5/3.7 小节编号语义；统一消费 manifest.l3_items
#   与 l3_item_groups（支持逐条 items 与共享 triggers 的整块 item，组头/组尾说明同组补注一次）；兼容旧 manifest l3_prediction 过渡读取。
__version__ = "v1.55"  # v1.53（2026-12-17·Qoder Desktop·**月拍派发段去噪**·皮叔令「去噪」）：病=每轮注入都刷「ℹ️ 月拍射程尺=…」+「本周期无到期未落账项」+「收口必跑 --seal-check 并 relay SEAL:」三件，而派发清单本身来自同一个 `seal_audit()`——尺与清单同源，每轮再跑一次是同一把尺量两次，只产噪音不产独立性（皮叔 12-17 质证「几个对话里回复都带这个东西」实为 AI 照契约逐轮 relay）。修法＝呈现分层，⛔削牙：①无到期项且非月初 → 只留一行「账面无欠账」交代，义务段与尺子行不派发；②有到期项 → 义务段/尺子行/逐项清单原样全量（2026-12-02「做完即宣布完成」病根的拦截面零弱化）；③每月1号（清单多在当日生成）即便账面空也仍派发「月初复核」＋义务段。回归：`_smoke_denoise()` 四腿入 `--selfcheck`，含**变异自证**（摘掉两处提前 return＝旧常发形态，断言必抓住）。共脚本影响六端（同源注入面·各端同享去噪）。  # v1.52（2026-11-30·Qwen Work 端接入）：_SRC_ROOTS / _END_EMBLEMS / _tsl_sources 三表补 qwenwork 端（端根 ~/.qwenworkcn·署名 Qwen Work 🐙）——此前本端 src 不在表内落占位符致 AI 自猜（签名串端红线同族），且 TSL 单生产者判不出本端；既有端逐字零影响。  # v1.51（2026-11-29·全端 TSL 单生产者）：D3 契约对所有端统一改用 tsl_emit，无 UPS 端落 local round；Stop 只验不产。前值 v1.50。  # v1.49(2026-11-29·D3启动块精简)：仅删除可见「火力全开…」与「树见末段。」两件，保留三件(档位身份/任务域判定/已加载切片)；10/10计数改落台账 w1_duties_onduty/total，TSL末段义务与后台守卫不删。前值 v1.48(2026-11-29·档位块单次呈现根治·端感知)：_inject 输出拼接处对 src=hermes 剥「照抄下方【童灵·Dx】/【仪式块】」指令句，档位块本体保留=注入侧呈现一次、回复从【意图分类】起；移到共脚本(每次subprocess现跑)根治插件常驻不重载(405实例09:52起)致改了不生效；端感知门控他端零影响(workbuddy验证照抄指令仍在)。前值 v1.47(2026-11-29·端署名映射补齐)：_END_EMBLEMS 加 hermes=(Hermes,🪶)——此前本端 src=hermes 不在表内落占位符致 AI 自猜署名(签名串端红线同族)；补后 _sig=「—— 你的 Hermes 🪶」机械注入。前值 v1.46(2026-11-29·回复尾部顺序根治)：审计区移到产出签名之前，产出签名与最终署名之间只允许一个空行；合同模板显式画出审计区位置。前值 v1.45.1(2026-11-29·修 v1.45 占位符回退假绿)：_MC_AUTHOR 回退判据加 isabs——裸 isdir 被 cwd 幽灵目录 [记忆共享中心]/脚本中心 命中，D1/D2 实注入字面死路径；改后只认绝对路径+目标子目录双条件。旧 v1.45(2026-11-29·检索入口全链根治)：注入面的两条检索指令改走 _KB_ENTRY——POSIX 端统一 `bash 脚本中心/kbask`（固定入口·自动探测引擎真身·留调用物证），Windows 端保留 python 直调（仪器跟随端形态）；D3 精确模板补 §2.1a 四段一句话律，模板头旧五要素（方案/验证）订正为（从零开始/Skill触发）。旧 v1.44(2026-11-28·单开口与使用点显形)：D3 契约补同一任务只开一次模板、铁律/知识卡在使用点就地展示。旧 v1.43(2026-11-28·同任务告警续轮根治)：hook_protocol.is_hook_alert 识别钩子告警，续轮不重复 D3 仪式块与五段模板。旧 v1.42(2026-11-28·Qoder CN·D3 精确模板补 `【📇 本轮真改判断的卡】` 与合法空出口，SSOT 指针更新到回复格式通用契约 v1.5)。旧 v1.41(2026-11-28·Qoder CN·状态回复轻量化例外接入注入指令)：D1/D2 指令补「正式任务模板头紧随其后，普通状态回复按 core-soul 轻量化例外不强制模板头」，D3 正式上岗仍强制模板头；仪式块构造不变。旧 v1.40(2026-11-01·ZCode·**D1/D2 呈现义务送达根治**·皮叔质证「第一层跟第二层也都没有」)：病根=2026-10-26 去冗收敛删 D1 照抄指令行，义务退回 06 文档层从未送达注入面（ZCode 全会话 0 照抄实证·蓝图卡「联动焊进执行位」：文档层是最弱形态）。修法三件：①D1/D2 确认块构造权收进新纯函数 d1_ritual_lines()/d2_ritual_lines()（与 d3_ritual_lines 对称·守卫自测可 import 同构断言）；②两块补照抄指令行（D3 同款·⛔不进回复·模板头紧随）；③实产物落台账 ritual_block（v1.36 仅 D3 落→三档都落）——v1.16 等值判定机器（守卫 _verbatim_check）零改动自动覆盖三档。配套：declare_guard v1.17 自测扩 D1/D2 差分。上版 v1.39(2026-11-01·ZCode·**安静态词表收窄**·你裁「现在就只有安静模式。安静模式的意思是：只有真真正正的指令，才能够启动数字分身的第三层」)：QUIET_ENTER_WORDS「闭眼执行」退出（撤销 10-28 并入批准面·持久 flag 机制与差分面机制保留·词无关），_QUIET_SHORT 同步收窄，反向词/命令词表由词表派生自动收窄；回归同步：w1_tier_regress q2/q4/q5 正转负（qn9-qn11）＋d_tier_exclusivity t6 期望翻转（闭眼执行不再打断粘滞·期望保持 D3）＋m2 代码面反转为收窄断言。回归实跑：w1_tier_regress 全绿、dryrun 全绿（见当日系统日志）。上版 v1.38(2026-10-30·Qoder CN·**D2 第四行＝人话件**·你「认可」)：D2 补一句「这单按命中的切片规矩办；要换域说一声，正式开工说「启动童灵」。」——判据＝这句话必须干前三行没干的事（给出口），⛔复述切片名（上行刚写）、⛔加感叹；与 D1 同句型（我在做什么＋你可以怎么改）。文案由你定稿（候选①），本件只落不改写。上版 v1.37(2026-10-30·Qoder CN·**D2 三行化**·皮叔拍板「切片一多就很容易一坨显示」)：D2 由甲式单行【…（命中域切片：A、B、C · 非上岗）】改为三行一件一段：【童灵·D2 切片模式· 非上岗】／任务域判定：LN·注释（多片顿号连）／已加载切片：LN_xxx（>2 片行末标 🟡执行缺口型），与 D3 同构——治两件事：①切片多了单行挤成一坨 ②判定与加载挤同一行，看不见"判了没加载"的缺口。配套：`doenglingz_guard.sh` 的 ts_l3_slice_report 观测正则改 `切片模式|命中域切片`（双名兼容·观测层非硬闸）；06 v1.179 三态呈现表与启动确认块 D2 段落同步。dryrun 24/24 未破（分段定性按段首行·三行各自成段不误判）。上版 v1.36(2026-10-30·Qoder CN·**照抄可核验**·皮叔质证「知道 D3 的准确格式为什么还一意孤行」)：仪式块实产物落台账新字段 `ritual_block`（D3 行才有·空=非 D3），使 Stop 守卫能做**逐字等值判定**——此前"照抄"只是散文义务，守卫只查六件在不在，查不出"结构齐但自己改一版"（我 12:13 那轮正是拿"我理解的 SSOT"手搓），⛔把形态的最终解释权留在 AI 手里。配套 declare_guard v1.16 `_verbatim_check`＋台账 `verbatim_alarm` 通道。上版 v1.35(2026-10-30·Qoder CN·上岗块落面分行根治·皮叔质证「还是没有独立分行，是模板问题还是什么问题」)：诊断=**呈现载体**不是模板内容——transcript 字节面实锤件间只有裸 \n 且无行尾两空格，Markdown 把单换行按 soft break 折成同一段（两轮界面糊成一段＝同一机制的两次复现，块后模板头因带空行反而分开＝判据自洽）。修法＝分隔符收进脚本单一真源 `RITUAL_SEP="\n\n"`（段落级分离是结构性保证，⛔行尾两空格依赖渲染器宽容度），D3 块与 D1 两行块同时改；指令行改口径为"原样保留空行·⛔压回单换行"；declare_guard 自测的 SSOT 同构断言同步引用 `_inj.RITUAL_SEP`（两侧同构含分隔符，⛔测的是一种排版、生产的是另一种）。配套 06 v1.177 §1.6 SSOT 行加「呈现载体注记」·CHANGELOG v2.79。上版 v1.34(2026-10-30·Qoder CN·上岗形态归真·皮叔质证「你的分身上岗信息为什么总是错的」)：D3 仪式块恢复 **六件齐**（档位标签＋身份句全文／W1 契约在位计数 N-N／任务域判定／已加载切片／树见末段·一行一件），构造权收进新纯函数 `d3_ritual_lines()`——06 §1.6「仪式块形态的 SSOT」行（2026-10-07 你定版·形态只此一条）自 v1.30 起从未回流，v1.33 反而另造了一个三行简版＝第二形态，且同一误判同时写进了 declare_guard v1.13 格B（把 SSOT 的自证行判成"机械件外溢"必红）——生产侧与反查侧一起把错的锁死。归真口径：机械件=W1 契约条款正文，⛔不含在位计数自证行与已加载切片显形行（后者=§1.6 设计判据②「判定≠加载即露馅」的载体，删了用户就看不见标签与实盘不一致）。配套：declare_guard v1.14 首段判据反转（缺件即红·外溢判据撤销）＋**同构断言**（守卫自测 import 本件 `d3_ritual_lines` 实产物喂 `_first_seg_check` 必绿＝"注入器让照抄的东西守卫不许判红"从此机械可审，⛔靠人眼）。上版 v1.33(2026-10-30·呈现分层·已被本版归真·病根与教训保留在此行防第三次犯)：D3 确认块在脚本内分【仪式块】/〔机械层〕两层——【仪式块】（档位标签＋身份句＋任务域判定＋树见末段·AI 照抄进回复）与〔机械层·⛔不进回复〕（火力全开 N/N 条在位·已加载切片），指令行同时点名「模板头须紧随仪式块之后，⛔不得省略」。病根实盘：原式把两层拼成一整块再要求"原样照抄·零改写"，照抄义务把机械件一起拖进回复，而 06 §2.2.6 条文5 早已规定有钩子端机械件由注入保证、复述＝冗余——该冲突 10-28 CHANGELOG 自曝"涉 5 端共脚本·另立项"未修，本次收口。配套：declare_guard v1.13 首段构成两格（缺模板头／机械件外溢·仅 D3 判·含 MUT5）＋`_declare_alarms` 回灌扩读 `first_seg_alarm`。v1.32(2026-10-30·Qoder CN·K007 重落·皮叔令「符合愿景最优解根治」)：①粘滞源由「仅事件腿 mode=skill_event」泛化为「事件腿 OR 词面腿 w1=True」（函数随语义改名 `_event_leg_d3_sticky`→`_d3_sticky_legs`·单调用点同步）——治 10-11 只搬半边的遗留面（词面「启动童灵」逐轮清零·本端台账 446 次词面 D3 中 181 次下轮回落实证）；②安静态进入词表声明化 `QUIET_ENTER_WORDS=("安静模式","闭眼执行")`＋反向词 `QUIET_REVERSE_WORDS`＋命令词 `QUIET_CMD_WORDS`（闭眼执行并入持久 quiet_mode.flag 降级出口＝10-28 批准面，原批从未入库）；③⛔三张词表不再内联在 _inject（内联＝加词必漏改的下一形态）。⚠️施工自曝：改名当轮调用点未同步⇒注入器 NameError 崩一轮、全端共脚本注入全线失效，由「注入器降级告警」Fail-Loud 显形（崩溃留痕 runtime/hook_crash.log）——改名类改动必须 grep 全部引用点，见本端 dryrun v1.4 与 01规范 §二·三十。配套回归：`d_tier_exclusivity_dryrun.py` v1.4 词面腿粘滞常驻组 8 例（t1-t6 行为面＋m1/m2 代码面）。v1.31(2026-10-28·D2格式统一甲式单行·你定稿)：D2段由逐层“域切片命中”行收敛为单行【童灵·D2 切片模式（命中域切片：多切片顿号·非上岗）】·多切片顿号连·>2片标🟡执行缺口型(L4-2)；对齐06三态表+契约措辞·WB/CN共注入器一处改两端生效。v1.30(2026-10-28·上岗块域判定标签对齐·5端共脚本)：启动确认仪式块「切片判定」→「任务域判定」，对齐 declare_guard L123 DECL_LAYER 正则＋本体 §2.2.6 仪式本体件②——治「块写切片判定、守卫认任务域判定」不同源（同 L22 病根自述；全挂点查无"切片判定"下游消费者·跨端一致收益）。v1.29(2026-10-26·D2收敛)：W3 切片命中由「整本切片正文灌入」收敛为「仅层标题声明」（与 D1 标签同构·声明→③→⑤）；v1.28(2026-10-26·待办B)：新增 _smoke_sticky_overwrite 回归冒烟——盯"同 session 事件腿 D3 被后续 mode=json 后写覆盖"形态（10-11 事故同型·dryrun 域外），四断言=同session仍D3/d3_sticky显式记录/标签随档/跨session+超窗负例。上版 v1.27： v1.27(2026-10-24·皮叔令「按符合愿景的最优解修正」贴错根治批)：启动确认块首因位修正——原落注入尾部（D2/D3 排在切片正文/契约长文后=注意力低谷），20:47 实案注入D2·AI首段誊成上回合D1旧块（锚定）；挪到注入最顶（Skill架构规范 v6.2 编排律L1·位置决定遵守率）。配套 declare_guard v1.10 首段贴错对账。
# v1.26(2026-10-19·V2.2.4增量Loop对抗审查根治)：安静模式进入检测四修——①反向话术豁免(关闭/退出类不得翻转成开启·审查4.1)②疑问形态豁免(≤30字问句不当命令·审查4.2)③C类机器块过滤拉平(审查4.4)④全出现位判定(审查4.5)。新增安静用例组入w1_tier_regress。
# v1.25(2026-10-19·安静模式实装·你定稿「D3只认启动童灵+事件腿不关」)：①新增quiet_mode.flag持久状态②w1_fired加安静模式门③_inject加进入检测。负例待跑：含安静模式消息不进D3/启动童灵穿透退出/成长箱事件腿不受影响。  # v1.23(2026-10-08·Hermes·皮叔质证「我没明确说启动童灵，你还是启动了」假触发根治轮)：四处判据精化——①W1_TRIGGERS 补「童灵上岗」(p7漏召实证) ②否定语境扩跨词(原只认紧贴trigger的否定⇒「不打算用童灵」漏网·加窗口内含否定字+句读隔断防跨句误豁免) ③宽松匹配⑤剔除单字动词「用/去」+只认「童灵」之后窗口(方向性：动词在前=童灵是宾语「帮我看下童灵的设计」) ④句尾直呼收紧(要求「童灵」前一字为句读/句首·宾语位「我想了解一下童灵」不再当呼唤)。预注册 6 新用例(n6-n10+p7)·回归器 11→16 全绿·原 dryrun 19/19 未破·扩展压测 38/38。
# v1.18(2026-10-07·Qoder CN·你令按三明治推荐开工)：P4「全域」fallback 改名人话化=「未命中域（仅基底）」；P3①补载义务入契约①（宣告域≠词面域须真Read切片+显形「已补载：LN」·对账=level_declare_guard v1.8）
#   v1.17（2026-10-06·你反馈「指令行太难看·没仪式感」）：确认块拆两层——AI 指令行（⛔不进回复）
#   与仪式块（用户可见·自档位标签行起零改写照抄）；meta 括注（真源/守卫留痕）全部移入指令行。
#   v1.16（2026-10-06·皮叔拍板「启动确认块·脚本拼装·AI 照抄」+三档正名）：根治档位漏贴 33 次
#   （内部记录·守卫只留痕不回灌·AI 侧显示义务全天 0 兑现）——①D1/D2/D3 三档确认块由
#   本脚本拼装（构造权移交·同 TSL 树哲学），义务=首段原样照抄；②正名：D2 域模式→**切片模式**
#   （命中域切片→命中切片·对齐视频心智「规格书蒸馏后切片」）、D3 上岗模式→**全量模式**（上岗
#   退居身份句·三档连成装备递进线：非全量→切片→全量）；③「N/N 条在位」动态计数（义务特征短语
#   在位判定·⛔裸编号防假阳性）；④任务域判定/已加载切片两行分立=标签≡实盘显形化（判定≠加载即露馅）。
#   v1.15（2026-10-06·WB 童灵·L5 MISS 根治 + relay保真律入契约）：⑨扩 relay保真条款（缓存树原样
#   零编辑·指针行与手绘同级违规·内部记录/011/012 三犯实证）；新增⑩守护三查法定痕
#   （🧪 8要素行义务入注入层·根治「义务住文档层+判据层、唯独不在契约层」的穿网结构）。


RITUAL_SEP = "\n\n"  # 仪式块件间分隔符（v1.35·唯一真源·守卫自测同引）：聊天层按 Markdown 渲染，
#   单换行是 soft break 会被折成同一段（本端实测两轮界面糊成一段），段落级空行是结构性保证；
#   ⛔不用行尾两空格（依赖渲染器宽容度·复制即失效）。


def d3_ritual_lines(identity, judge_line, slices_line, duty_labels, onduty_n, total_n):
    """D3 上岗仪式块三件（真源=06 §1.6「仪式块形态的 SSOT」行·2026-11-29 精简定稿）。

    一行一件、构造权只此一处。duty_labels/onduty_n/total_n 保留在签名中，
    确保十条 W1 契约的动态计数继续计算并落台账，但不再把内部自证铺到用户可见话术。
    """
    return [
        "【童灵·D3 全量模式】" + identity,
        "任务域判定：%s" % judge_line,
        "已加载切片：%s" % slices_line,
    ]


def d1_ritual_lines():
    """D1 常驻模式确认块两行（2026-09-13 D 轴三态·措辞你定稿「要活人感·去文绉绉」）。

    为什么抽纯函数（v1.40·2026-11-01·皮叔质证「第一层跟第二层也都没有」）：D1 呈现义务
    自 2026-10-26 去冗收敛删照抄指令行后只住文档层（06 §1.6）与注释——从未送达注入面，
    ZCode 端全会话 0 照抄实证（台账 15:53→17:14 八轮 D1 裸跑）。构造权收进本函数＝与
    d3_ritual_lines 对称（守卫自测可 import 同构断言），义务随指令行重新送达读取路径。
    """
    return [
        "【童灵·D1 常驻模式（非全量，仅人格基底）】",
        "我在。日常的事直接说；要正式开工，说「启动童灵」。",
    ]


def d2_ritual_lines(judge_line, slices_line):
    """D2 切片模式确认块四行（v1.37 三行化＋v1.38 第四行人话件·你定稿形态）。

    为什么抽纯函数（v1.40·2026-11-01）：与 d3_ritual_lines 对称——形态构造权只住一处，
    守卫自测 import 实产物做同构断言；旧式内联 join＝改形态必漏守卫同构断言。
    第四行＝人话件（v1.38·皮叔认可①）：只给出口不复述切片名，⛔扩写/⛔加感叹。
    """
    return [
        "【童灵·D2 切片模式· 非上岗】",
        "任务域判定：%s" % judge_line,
        "已加载切片：%s" % slices_line,
        "这单按命中的切片规矩办；要换域说一声，正式开工说「启动童灵」。",
    ]


def detect_end():
    """端运行期自识别（2026-09-30·判据与 host_identity_hook.sh 逐字同源）。

    为什么需要：Trae 系双端（Trae Work / TraeCode）dataFolderName 均为 `.trae-cn`，
    **物理共用同一个 hooks.json**（实证：TraeCode agent-hooks.log 有派发记录、Trae Work 全 0 字节），
    故 hooks.json 里写死 `--src traework` = 在 TraeCode 回合把端归属记成 Trae Work，
    并让 W1 注入行把 TraeCode 的署名说成「你的 Trae Work 🤖」——即 2026-09-09 你定红线的
    「签名串端」同型事故。判据改由运行期环境变量机械判定，共脚本不再携带端专属值。

    判据：ICUBE_APP_ROOT / ICUBE_PRODUCT_BRAND_NAME（实证见 host_identity_hook.sh 头注）。
    判不出 → 返回 ""（⛔不猜、⛔不默认任何端；下游按 unknown 落账，宁缺勿假）。
    """
    blob = "%s%s" % (os.environ.get("ICUBE_APP_ROOT", ""),
                     os.environ.get("ICUBE_PRODUCT_BRAND_NAME", ""))
    if "TRAE SOLO" in blob:
        return "traework"
    if "Trae CN" in blob:
        return "traecode"
    return ""


# 档位枚举＝本常量单一真源（2026-09-26 三修·治 8要素⑥"新档要同步 4 处手写点"）：
# 三态表(06 §1.6)/守卫正则/回归用例的档位集合由 d_tier_exclusivity_dryrun.py 机械对账，
# 任一处漂移即红——档位定义不再靠人记。
TIER_ORDER = ("D3", "D2", "D1")

# v1.13 多端配置根（2026-09-30 L3审计根治·B1旁路缝正式化）：
# DOENGLINGZ_CONFIG_DIR（install_scripts --platform 写进钩子命令）> WORKBUDDY_CONFIG_DIR（向后兼容缝·lobsterai 已在用）
# > --src 端根映射（2026-10-23 MiniMax Code 端接入·端隔离铁律：⛔不设 env 时旧默认 ~/.workbuddy 会把本端台账写进 WorkBuddy 目录=串端）
# > ~/.workbuddy（旧默认行为·对既有端逐字零影响）
_SRC_ROOTS = {
    "minimaxcode": os.path.expanduser("~/.minimax"),
    "qoderdesktop": os.path.expanduser("~/.qoder"),
    "antigravity": os.path.expanduser("~/.gemini"),
    "qwenwork": os.path.expanduser("~/.qwenworkcn"),  # 2026-11-30 Qwen Work（千问办公）端接入·端隔离铁律同款：⛔不设 env 时旧默认 ~/.workbuddy 会把本端台账写进 WorkBuddy 目录=串端
}  # 2026-10-23 MiniMax Code；2026-10-24 Qoder Desktop；2026-11-26 Antigravity；2026-11-30 Qwen Work


def _dlz_cfg() -> str:
    """端根推导：env 双键 > --src 端根映射 > 旧默认 ~/.workbuddy。
    ⚠️ 既有端行为逐字不变（env 优先·映射表只含 minimaxcode）·新增端只改 _SRC_ROOTS 一行。"""
    src = ""
    _a = sys.argv[1:]
    if "--src" in _a and _a.index("--src") + 1 < len(_a):
        src = _a[_a.index("--src") + 1].strip().lower()
    return (os.environ.get("DOENGLINGZ_CONFIG_DIR")
            or os.environ.get("WORKBUDDY_CONFIG_DIR")
            or _SRC_ROOTS.get(src)
            or os.path.expanduser("~/.workbuddy"))


_DLZ_CFG = _dlz_cfg()
STATE_FILE = os.path.join(_DLZ_CFG, "doenglingz_inject_state.json")
# ── 安静模式（2026-10-19 你定稿·D3 只认"启动童灵"）──────────────────────────
QUIET_MODE_FILE = os.path.join(_DLZ_CFG, "quiet_mode.flag")

def _is_quiet_mode():
    """flag 文件存在 = 安静模式激活。读不到=不激活（fail-open·Hook三纪律）。"""
    return os.path.exists(QUIET_MODE_FILE)

def _set_quiet_mode():
    try:
        os.makedirs(os.path.dirname(QUIET_MODE_FILE), exist_ok=True)
        open(QUIET_MODE_FILE, "w").close()
    except Exception:
        pass

def _clear_quiet_mode():
    try:
        os.remove(QUIET_MODE_FILE)
    except FileNotFoundError:
        pass
    except Exception:
        pass

# 安静态进入词表（声明化·单一真源）：2026-10-19 你定「安静模式」，2026-10-28 你批准「闭眼执行」并入，
# 2026-11-01 你裁「现在就只有安静模式。安静模式的意思是：只有真真正正的指令，才能够启动数字分身的第三层」
# ——闭眼执行退出安全词（10-28 批准面撤销·差分面机制保留·词无关）。
# 同一持久 flag（06 §2.2.1 粘滞降级出口；2026-10-30 本端重落——原批从未入库，见 dryrun v1.4 记）。
# ⛔正词与反词成对维护：只加正词不加反词＝"退出X"会翻转成开启（审查4.1 同型病）。
QUIET_ENTER_WORDS = ("安静模式",)
_QUIET_SHORT = {"安静模式": "安静"}
_QUIET_REV_ROOTS = ("关闭", "关掉", "退出", "取消", "停止", "解除", "离开", "结束")
_QUIET_CMD_ROOTS = ("开", "开启", "启动", "进入", "切换", "切")
# 反向话术表（命中即不当命令·退出安静态只认"启动童灵"）
QUIET_REVERSE_WORDS = tuple(
    [r + s for _w in QUIET_ENTER_WORDS for r in _QUIET_REV_ROOTS for s in (_QUIET_SHORT[_w], _w)]
    + [_w + suf for _w in QUIET_ENTER_WORDS for suf in ("关", "退出", "取消", "停", "结束")])
# 命令式动词表（长句里须带动词才认，防长段讨论误触）
QUIET_CMD_WORDS = tuple(
    [p + s for _w in QUIET_ENTER_WORDS for p in _QUIET_CMD_ROOTS for s in (_QUIET_SHORT[_w], _w)]
    + [_w + "开" for _w in QUIET_ENTER_WORDS])
_QUIET_QUESTION_MARKS = ("？", "?", "吗", "呢", "什么", "为什么", "怎么",
                         "怎样", "如何", "区别", "哪个", "会不会", "能不能")
_QUIET_QUOTE_L = ("「", "『", "“", "‘", '"', "'")
_QUIET_QUOTE_R = ("」", "』", "”", "’", '"', "'")
# 转述标记（差分面 2026-10-30 实抓：当时词表含闭眼执行，"他说了一句 闭眼执行 而已" 被当命令·机制词无关）。
# ⛔不扩 _w1_mentioned_at（那是 W1 召唤共用件·改动波及上岗判例）——本表只护"改持久 flag"这一个动作。
_QUIET_REPORT_MARKS = ("说了", "说过", "写道", "打上", "输入了", "指的是", "所谓",
                       "这句是", "那句是", "这几个字", "而已")


def _quiet_enter_hit(text):
    """安静态进入判定（纯函数·无副作用·可单测）。命中返回该安全词，否则 ''。

    四道豁免逐字承自 v1.26（2026-10-19 安静模式进入检测四修）：
      C类机器块过滤（审查4.4）／全出现位引述否定（审查4.5）／反向话术（审查4.1）／疑问讨论形（审查4.2）。
    命令式＝动词表命中 OR（≤30字 且 非疑问）。⛔把这段内联回 _inject——内联＝词表加词必漏改的下一形态，
    且无法进回归网（01规范 §二·三十：触发词表增删须同轮向 w1_tier_regress.py 追加语料）。
    真源＝06 §2.2.1「粘滞降级出口」＋quiet_mode.flag。
    """
    t = (text or "").strip()
    if not t:
        return ""
    if t.startswith("<") and ">" in t[:24]:
        return ""  # C类机器块回显（审查4.4）
    if any(q in t for q in _QUIET_QUESTION_MARKS):
        return ""  # 疑问/讨论形态（审查4.2）
    if any(v in t for v in QUIET_REVERSE_WORDS):
        return ""  # 反向话术（审查4.1）：退出只认"启动童灵"
    if any(m in t for m in _QUIET_REPORT_MARKS):
        return ""  # 转述形态（差分面实抓）：fail 向"不改状态"，你重申一次即生效
    for w in QUIET_ENTER_WORDS:
        _spans = [i for i in range(len(t)) if t.startswith(w, i)]
        # 引号包住的出现位＝在谈这个词，不是下命令（差分面 2026-10-30 实抓：「闭眼执行」引述式误触）
        # ⚠️ 本豁免只作用于"进入安静态"（会改持久 flag）。W1 召唤面的同族缝（06 v1.169 登记的
        #    "引号内引用误升 D3"）本批⛔不动——动它等于改 9-23「任一肯定式强召唤无条件上岗」判例，属你裁决面。
        _live = [i for i in _spans
                 if not ((t[i - 1] if i > 0 else "") in _QUIET_QUOTE_L
                         or (t[i + len(w)] if i + len(w) < len(t) else "") in _QUIET_QUOTE_R)
                 and not _w1_mentioned_at(t, i, w)]
        if not _live:
            continue  # 该词全部出现位都是引述/否定（审查4.5＋引号位新增）
        if any(v in t for v in QUIET_CMD_WORDS) or len(t) <= 30:
            return w
    return ""


# 事件腿粘滞窗口（分钟）：同 session 内升的 D3 在此窗口内不回落 D1/D2。
# 取 180min＝覆盖一次连续施工（实证 10-11 本轮 20:55→21:10 隔 15min），又不至于跨天误粘。
EVENT_D3_STICKY_MIN = 180


def _d3_sticky_legs(sid, now=None):
    """同 session 内若存在未超窗的 D3 笔（**事件腿 OR 词面腿**）→ 档位粘滞为 D3。

    粘滞源两腿（K007·2026-10-28 你批准，2026-10-30 本端重落·原落码从未入库）：
      ·事件腿 `mode==skill_event`（2026-10-11 那半边的根治，你底线「但凡启动成长箱⇒必 D3」）
      ·词面腿 `w1=True`（「启动童灵」写的笔是 mode=json+w1=True；原式只认 skill_event
        ⇒ 词面召唤只活一个 prompt ⇒ 逐轮清零重判，即 10-11 遗留面）
    原名 `_event_leg_d3_sticky` 已随语义改名——⛔函数名不得继续只述一半（名不符实＝下轮坑）。

    设计约束：⛔不新建第二状态源，只回读事件腿/词面腿已在写的那份 inject_state；
    ⛔sid 为空一律 False（防跨会话串档·同 06「他会话产物不顶账」同型防御）；
    读不到文件 fail-open 回落词面判定（Hook 三纪律：⛔不阻断注入）。
    安静模式（2026-10-19 你定稿；2026-11-01 你裁安全词只留安静模式·闭眼执行退出）：flag 存在时粘滞全局压制——与词面腿同步关，
    退出安静模式（"启动童灵"清 flag）后粘滞自动恢复。
    """
    if not sid:
        return False
    if _is_quiet_mode():
        return False  # 安静模式期间粘滞压制（你定稿：安静=D3全关，含粘滞残留）
    import json as _j
    import datetime as _dt
    now = now or _dt.datetime.now()
    try:
        raw = open(STATE_FILE, encoding="utf-8").read().splitlines()
    except Exception:
        return False
    for line in reversed(raw):
        line = line.strip()
        if not line:
            continue
        try:
            d = _j.loads(line)
        except Exception:
            continue
        if d.get("d_tier") != "D3":
            continue
        if d.get("mode") != "skill_event" and not d.get("w1"):
            continue
        if str(d.get("session_id", "")) != str(sid):
            continue
        try:
            ts = _dt.datetime.fromisoformat(str(d.get("ts")))
        except Exception:
            return False
        return (now - ts).total_seconds() <= EVENT_D3_STICKY_MIN * 60
    return False

SLICES_DIR = os.environ.get("DONGLINGZ_SLICES_DIR") or \
    os.path.expanduser("[记忆共享中心]/数字分身/K2切片蒸馏/slices")   # 环境变量=测试隔离缝（2026-09-26·守卫规范 §3.9 夹具须可指向空目录）
SSOT_SPEC = os.path.expanduser("[记忆共享中心]/数字分身/童灵·人格规格书.md")
SSOT_HASH_FALLBACK = "70c917662765"  # 规格书不可读时的兜底（与 AutoClaw W1 同源旧值）

def read_identity_sentence():
    """从 SSOT_SPEC 读「上岗身份声明全文」真源——治 injector 硬编码身份句与规格书/06 三源漂移（2026-10-06·你令彻底根治·PAT类多源病）。
    缺真源行则 Fail-Loud：返回可见⚠️告警串（⛔不静默回退旧硬编码=不再制造静默漂移）。"""
    try:
        with open(SSOT_SPEC, encoding="utf-8") as f:
            for ln in f:
                if "上岗身份声明全文" in ln and "：" in ln:
                    return ln.split("：", 1)[1].strip()
    except Exception:
        pass
    return "⚠️[身份真源缺失·规格书§1.1无「上岗身份声明全文」行·请补真源]童灵上岗——我是你的数字分身"

def compute_ssot_hash():
    """动态计算童灵·人格规格书.md sha256[:12]——规格书变更自动反映，不靠硬编码。"""
    try:
        with open(SSOT_SPEC, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:12]
    except Exception:
        return SSOT_HASH_FALLBACK

# W1：童灵显式调用词（上岗自证触发）
W1_TRIGGERS = [
    "启动童灵", "童灵上岗", "用童灵", "童灵评估", "童灵帮我", "让童灵",
    "童灵启动", "唤醒童灵", "童灵上线", "童灵上工", "童灵分析", "童灵判断",
    "童灵给意见", "童灵去", "童灵执行", "童灵给我",
    # 你常用动词型口令（2026-08-29 补·覆盖"童灵处理/做/安排/搞定/推进/负责/接手"等自然表达，治"有时没真启动"）
    "童灵处理", "童灵做", "童灵安排", "童灵搞定", "童灵推进",
    "童灵负责", "童灵接手", "童灵统筹", "童灵办", "童灵搞",
    # 2026-09-13 补（WP2·A 类漏召实证样本的直接修复）：
    #   "童灵怎么看？" / "童灵有何收获？" / "童灵继续推进" / "童灵你继续做"
    "童灵怎么看", "童灵有何", "童灵有什么", "童灵继续", "童灵接着", "童灵你继续",
    # 2026-10-04 补：需童灵在岗的 Skill，其触发词本身即上岗调用（你定口径「启动成长箱即上岗，上岗即有 TSL」）。
    #   词面真源=各 Skill frontmatter description 触发词（此处只收 growth-box 显式调用词·带动词义不误召）；
    #   机制化（Skill 自声明 requires_twin_on_duty → 注入层读取·全端同源）挂 数字分身专项修改工单 P1/P2。
    "启动成长箱", "成长箱晋升", "检查晋升", "记到成长箱", "计入成长箱", "记入错误",
    "错误蒸馏", "成长箱蒸馏", "月度蒸馏", "执行反哺工作", "反哺追加", "正反哺",
    # 2026-10-12 K007 接线（补 v1.3.2 纪律的机械面）：卡写明「你点名 K007 即自动等于启动 D3」，
    #   而本表 50 项无一含 K007 ⇒ 说「启动K007」机械上不可能升档（本会话 20:30:26 实盘判 D1 为证）。
    #   与 09-13 W1_SELF_WORDS 注释同族病：「规格书声明 ⊃ 实现」。取词保守：全写 K007 + 漏K形态 007卡；
    #   ⛔不收裸 "007"（会误召 2007 年/编号类文本，代价=无事升 D3 全量契约）。
    "K007", "007卡", "三源闭环",
]

# W1 宽松匹配：用户消息含"童灵"且带任一动作动词即视为显式调用（覆盖"童灵来给意见/童灵都去执行"等带衬字变体）
W1_VERBS = ["给意见", "去执行", "执行", "去", "判断", "评估", "分析", "帮我", "给我", "来给", "启动", "上线", "上工", "唤醒", "用"]

# W1 调用词（2026-08-29 补·根治零响应缺口）：直呼式之外的"身份/自述"类调用说法。
#   事故实证：'童灵，请介绍你自己' 既不命中 W1_TRIGGERS 也不命中 W1_VERBS → 钩子零输出，
#   被 route_miss_feeder 记为 miss 却无人消费 → 你侧观感＝"接入是假的"。
W1_SELF_WORDS = ["介绍", "你是谁", "自我介绍", "在吗", "在不在", "说说你", "汇报", "报告", "还记得",
                 # 2026-09-13 补（WP2）：规格书 L48 声明「童灵有什么思考/发现/想法/收获/复盘」为触发词，
                 #   而本表此前一条都没实现 ⇒ A 类漏召根因之一＝**规格书声明 ⊃ 脚本实现**（双本账）。
                 "收获", "发现", "思考", "想法", "复盘", "有何", "怎么看"]
# 宽松匹配（⑤）的两个精化常量（2026-10-08 v1.23·皮叔质证假触发根治）：
#   ⛔ 单字动词剔除集——中文高频且常处否定/无关语境（不用/借用/去哪里），
#     作为"召唤证据"精度远低于代价；指向童灵的「用童灵」已由 W1_TRIGGERS 覆盖。
_W1_VERBS_SINGLE = ("用", "去")
#   「紧邻」窗口：动词须落在「童灵」前后各 N 字内才算"指向童灵"（机械近似指向性）。
_W1_VERB_NEAR = 4

# W1 元讨论闸（B 类·2026-09-13 WP2 新增）：**提及≠调用**，命中即静默。
#   依据：对账报告_2026-08-22.md §8.6「26 条残余 miss」B 类实证（≈15 条元讨论·应继续静默）。
#   全部为**复合窄词**（须与"童灵"共现才成立）——铁律-020 禁裸高频词。
#   2026-09-13 续补（D 轴三态设计定稿）：用户讨论 D1/D2/D3 机制本身（非召唤执行）时会带 D 轴设计词，
#   若误判为上岗将强制 TSL 输出、打扰设计对话。以下词与"童灵"共现即视为元讨论静默。
W1_META_GUARDS = [
    "每次问", "都会出现", "封装成", "是不是最好", "不都可以", "聊了几句", "童灵的特性",
    # D 轴三态设计词（与"童灵"共现=在讨论机制·非召唤）：
    "D1 常驻", "D1常驻", "D2 域", "D2域", "D3 上岗", "D3上岗",
    "常驻模式", "域模式", "上岗模式", "D轴", "三态", "三档",
]

# 直呼式判定的分隔符（"童灵"后必须紧跟标点/空白或到此结尾，避免"童灵灵"式误召）
_ADDRESS_SEP = "，,、。.!！?？:：;；~～ \t\n"


def _address_call(prompt):
    """消息以"童灵"起头并跟分隔符＝直呼分身，视为显式调用（不依赖动词表，防窄集漏召）。"""
    t = prompt.lstrip()
    if not t.startswith("童灵"):
        return False
    tail = t[len("童灵"):]
    return (not tail) or tail[0] in _ADDRESS_SEP


def w1_fired(prompt):
    """W1 上岗判定（2026-09-13 WP2 升级：+C 类机器块过滤 +B 类元讨论闸 +句中直呼；
    2026-10-01 v1.14：+否定语境豁免）。

    判序（**先闸后召·闸优先**）：
      ① C 类机器块（`<...>` 回显）→ 不判
      ② 否定语境豁免（提及≠调用·B 类同源扩展）→ 全部强召唤词的**所有**出现位置
        均带否定前缀 → 压制强召唤返回与宽松匹配（直呼判定不压制——"我没启动童灵。童灵，你来"仍上岗）
      ③ B 类元讨论闸（提及≠调用）→ 静默
      ④ 显式调用词 / 句首直呼 / 句中直呼 → 上岗
      ⑤ 宽松匹配（"童灵"+动词/自述词）→ 上岗
    dry-run：19/19 过（正例 5/5 · 负例 5/5 · A 类真样本 6/6 · B 类真样本 3/3）
      + v1.14 否定判组 10/10（含 9-23 你质证判例回归）。
      工具 `数字分身/scripts/w1_vocab_dryrun.py`；预注册判据（立场卡 S875）先于改动写下。
    """
    t = (prompt or "").strip()
    if not t:
        return False
    # ① C 类·机器块过滤（<internal-error> 类回显，不该进台账）
    if t.startswith("<") and ">" in t[:24]:
        return False
    # ② 安静模式门（2026-10-19 你定稿·持久态开关）
    #    激活时 D3 只认"启动童灵"肯定式，其余一律压制。
    #    穿透时自动退出安静模式（启动童灵=解除安静+正式上岗）。
    if _is_quiet_mode():
        _qm_word = "启动童灵"
        _qm_spans = []
        _qm_start = 0
        while True:
            _qi = t.find(_qm_word, _qm_start)
            if _qi < 0:
                break
            _qm_spans.append((_qi, _qi + len(_qm_word), _w1_mentioned_at(t, _qi, _qm_word)))
            _qm_start = _qi + len(_qm_word)
        if _qm_spans and not all(m for _, _, m in _qm_spans):
            _clear_quiet_mode()  # 肯定式"启动童灵" → 退出安静 + 放行 D3
            return True
        return False  # 安静模式下其余全部关闭（事件腿不受本函数管辖）
    # ② 否定语境豁免（2026-10-01·皮叔质证「这一轮我没启动童灵，为什么还出现 D3/TSL」根治）：
    #    子串匹配不读否定语境——"我没有启动童灵"字面含"启动童灵"→误召 D3→连带 TSL 噪声。
    #    判据：所有强召唤词的全部出现都带否定前缀＝召唤证据只是"被谈论的召唤"→ 压制。
    #    保留 9-23 判例：任一**肯定式**强召唤出现 → 无条件上岗。
    _negated_only = _all_strong_calls_negated(t)
    # ③ B 类·元讨论闸：提及≠调用（先于正例判定）
    #    2026-09-23 根治（你质证「我的指令是启动童灵，不应该是D3了吗？还显示D1干嘛？」）：
    #    **强召唤词优先于元讨论词**。病根实证：你**复制上条回复的「【童灵·D1 常驻模式…】」标签**
    #    来提问 → 消息含「常驻模式」命中本闸 → 把「召唤 + 档位反馈」误判成「纯讨论机制」→ 降 D1。
    #    判据修正：命中 W1_TRIGGERS（显式召唤词）时不受本闸压制——你说「启动童灵」就是召唤，
    #    附带讨论档位不改变召唤性质；本闸只该拦**无召唤词的纯讨论**（仍拦得住"童灵的特性是不是…"）。
    _strong_call = any(x in t for x in W1_TRIGGERS)
    if not _strong_call and "童灵" in t and any(g in t for g in W1_META_GUARDS):
        return False
    if any(x in t for x in W1_TRIGGERS) and not _negated_only:
        return True
    if _address_call(t):
        return True
    # ③ 句中直呼："童灵"后紧跟分隔符（位置不限·治"那童灵，你有什么收获吗？"）
    # v1.22（10-07 假触发根治）：落在"被谈论的召唤"区间内的 童灵（如「没有说启动童灵，」
    #   的逗号属分隔符）不算直呼——直呼须是未被豁免的独立呼唤。
    _mm_spans = [s for s in _strong_call_spans(t) if s[2]]
    i = -1
    _j = -1
    while True:
        _j = t.find("童灵", _j + 1)
        if _j < 0:
            break
        if not any(a <= _j < b for a, b, _ in _mm_spans):
            i = _j
            break
    if i >= 0:
        tail = t[i + 2:]
        if (not tail) or tail[0] in _ADDRESS_SEP:
            # 尾随空尾特判（v1.14）：该"童灵"若是某强召唤词的宾语尾（如"不启动童灵"句尾），
            # 属被谈论的召唤短语而非呼唤——不按直呼上岗，交给召唤判定（含否定豁免）裁决。
            _is_trigger_tail = any(
                i + 2 - len(x) >= 0 and t[i + 2 - len(x):i + 2] == x
                for x in W1_TRIGGERS
            )
            if not (not tail and _is_trigger_tail):
                # 句尾直呼收紧（2026-10-08 v1.23·n7 实证「我想了解一下童灵」）：
                #   原判据「句尾+非trigger尾 ⇒ 直呼」把**宾语位**也当呼唤——
                #   「…了解一**下童灵**」「…看**下童灵**的设计」里「童灵」是宾语，前一字是补语（下/的）。
                #   呼唤的机械特征＝「童灵」是**独立成分**：前一字为句读或句首（那童灵，…／童灵，…）。
                #   ⚠️ 不改 p4「那童灵，你…」（tail[0]=逗号已走上面分支·不经过此）与 p1-p3（走 trigger）。
                _pre_ch = t[i - 1] if i >= 1 else ""
                if not tail and _pre_ch and _pre_ch not in _ADDRESS_SEP:
                    pass          # 宾语位·非独立呼唤 ⇒ 不直呼
                else:
                    return True
    # ⑤ 宽松匹配（2026-10-08 v1.23 精化·皮叔质证假触发根治）：
    #   原判据 `"童灵" in t and any(v in t for v in W1_VERBS + W1_SELF_WORDS)`
    #   —— 只看**句内是否同时出现**「童灵」和某个动词，**完全不验动词是否指向童灵**
    #   ⇒ 假触发病灶（实证）：
    #     ·「帮我看下童灵的设计」命中 W1_VERBS 的「帮我」→ 上岗（动词指向"我"，与童灵无关）
    #     ·「童灵暂时不用」命中单字动词「用」→ 上岗（且是**否定**语境）
    #   精化两刀：
    #     刀1 ⛔ 剔除单字动词「用/去」——它们在中文里高频且常处否定/无关语境（不用/借用/去哪里），
    #          作为"召唤证据"的精度远低于代价；指向童灵的「用童灵」已由 W1_TRIGGERS 覆盖。
    #     刀2 动词须**紧邻**「童灵」（前后 _W1_VERB_NEAR 字内）——"指向性"的机械近似：
    #          动词贴着童灵才可能是"对童灵下指令"；隔得远就是句内另一件事。
    if "童灵" in t and not _negated_only:
        _near_verbs = [v for v in W1_VERBS + W1_SELF_WORDS if v not in _W1_VERBS_SINGLE]
        for _pos in range(len(t) - 1):
            if t[_pos:_pos + 2] != "童灵":
                continue
            # 刀2-b 方向性（2026-10-08 v1.23 补·n6 实证）：动词只认落在「童灵」**之后**——
            #   「童灵+动词」＝对童灵下指令（那童灵，你有什么收获吗 ✅）；
            #   「动词+童灵」＝童灵是**宾语**（帮我看下**童灵**的设计 / 我想了解一下**童灵**）⇒ ⛔不是召唤。
            #   动词在前的合法召唤（用童灵审一下）已由 W1_TRIGGERS 覆盖，不走本闸。
            _win = t[_pos + 2:_pos + 2 + _W1_VERB_NEAR]
            if any(v in _win for v in _near_verbs):
                return True
    return False


# 否定前缀判据（2026-10-01 v1.14·皮叔质证「这一轮我没启动童灵，为什么还出现 D3/TSL」根治）：
#   子串匹配端不读否定语境——"我没有启动童灵"字面含"启动童灵"→误召 D3→连带 TSL 噪声。
#   双字否定优先（没有/不是/不用/无需），单字兜底（没/别/非/勿/未/无/不）；
#   判定窗口=触发词前 2 字（"没启动/没有启动/不是启动/未启动"全覆盖）。
_W1_NEG_BIGRAMS = ("没有", "不是", "不用", "无需")
_W1_NEG_UNIGRAMS = "没别非勿未无不"
_W1_QUOTE_VERBS = ("", "说", "提", "讲", "叫", "喊")   # 10-07 引述式豁免：「没有说启动童灵」
_W1_ASP = ("", "过")
_W1_Q_PRE = ("要", "想", "该", "需要", "是否", "要不要", "能不能", "会不会")  # 10-07 是非问句形豁免

def _w1_mentioned_at(t, i, word):
    """该触发词出现是否为「被谈论/被询问的召唤」而非召唤本身。

    两形态：①否定式（v1.14 2字窗 → v1.22 扩至 8 字容引述动词+时态：没有说X/没提过X）；
    ②是非问句形（v1.22 新增·触发词紧邻前 2 字现 要/想/该/需要/是否…且后 14 字内现
    么/吗/呢+句读 或 词后紧跟 ？）——「要启动成长箱走E流程么？」是询问不是指令。
    保守边界：肯定式（启动童灵吧/裸口令）永不豁免（09-23 判例 p3 前后无疑问框架）。
    """
    pre = t[max(0, i - 8):i]
    for neg in _W1_NEG_BIGRAMS + ("没", "非", "勿", "未", "无"):
        for q in _W1_QUOTE_VERBS:
            for a in _W1_ASP:
                if pre.endswith(neg + q + a):
                    return True
    if pre and pre[-1] in _W1_NEG_UNIGRAMS:
        return True
    # ②-b 跨词否定（2026-10-08 v1.23·皮叔质证「我没明确说启动童灵，你还是启动了」根治）：
    #   上两判据都要求否定词**紧贴**触发词（endswith）⇒ 「不打算用童灵」「暂时不用童灵」
    #   这类否定词与触发词之间隔着「打算/暂时」的形态必漏网 ⇒ 触发词在否定语境内仍上岗。
    #   修法：前 8 字窗口内**存在**否定字即算被谈论；⛔ 但窗口内含句读（。，！？；)即视为两句，
    #   否定不跨句传递（防「这方案不成立。用童灵审一下」被误豁免＝矫枉过正）。
    _clause = pre
    for _bd in "。，！？；、":
        if _bd in _clause:
            _clause = _clause.rsplit(_bd, 1)[1]
    if _clause and any(n in _clause for n in _W1_NEG_BIGRAMS + tuple(_W1_NEG_UNIGRAMS)):
        return True
    tail = t[i + len(word): i + len(word) + 14]
    if tail[:1] in ("？", "?"):
        return True
    if tail and any(("么" in tail[:3]) or ("吗" in tail[:3]) or ("呢" in tail[:3]) for _ in [0]):
        if any(tail[j] in "？?。；;，," for j in range(min(len(tail), 6)) if tail[j:j+1]) and any(p and pre.endswith(p) for p in _W1_Q_PRE):
            return True
    if any(pre.endswith(p) for p in _W1_Q_PRE) and (("么" in tail) or ("吗" in tail) or ("呢" in tail)):
        return True
    return False


def _strong_call_spans(t):
    """全部强召唤词出现 [(start,end,mentioned)]——供否定/问句豁免与直呼判定共用（单一判据源）。"""
    out = []
    for word in W1_TRIGGERS:
        start = 0
        while True:
            i = t.find(word, start)
            if i < 0:
                break
            out.append((i, i + len(word), _w1_mentioned_at(t, i, word)))
            start = i + len(word)
    return out


def _all_strong_calls_negated(t):
    """兼容壳：全部强召唤词出现均为「被谈论的召唤」→ True（v1.22 起含引述/是非问两形态）。

    任一肯定式出现 → False（保留 9-23 你质证判例：肯定式"启动童灵"无条件上岗）；
    无强召唤词 → False（不干预原有判定路径）。
    实证锚：10-01「我没有启动童灵啊」+ 10-07「没有说启动童灵」+「要启动成长箱走E流程么？」。
    """
    spans = _strong_call_spans(t)
    return bool(spans) and all(s[2] for s in spans)


# W3：域切片运行时窄集触发词（对齐 AutoClaw W3 已实证·防噪声；非 manifest 生成期宽集）
# 触发词铁律（铁律-020·改匹配先 dry-run）：
#   ⛔ 禁加裸高频词（"铁律"近7天语料166次/"规则"212次）——机械匹配端命中即注全片，
#      8899字节 L3 会被高频词打成噪声污染。复合窄词才是机械匹配端的正确粒度。
# 与 rule_fragment_inject.py 的分工（2026-09-03 童灵裁决·防后人误判为遗漏）：
#   · rule_fragment_inject（本端另一钩子）= 铁律主通道：命中 rule_triggers.yaml → 精准注入
#     该条铁律正文。提"铁律"走这条，不经过 L3。
#   · L3 切片 = 行为裁决域通道：只在「铁律 × 行为裁决」交叉场景（冲突/底线/授权）才需全片在场。
#   · 因此本表只收复合窄词，裸"铁律"不收——不是漏配，是分层。豆包端（无钩子·AI判断加载）
#     收裸词是它的机制决定的，本端不照抄。
RUNTIME_TRIGGERS = {
    "L2_认知风格": ["分析", "为什么", "本质", "底层", "第一性", "主要矛盾"],
    # 2026-12-31 去噪根治（与 k2_slice_generator.DOMAIN_TRIGGERS["L3"] 单一同步，自检对账）：
    #   剔除「是不是/能不能/边界/方案/验证」等宽词——近30天旧词表 L3 命中 23.1%，约八成由「是不是/能不能」带出。
    #   L3 只承载「通用协作裁决核（§3.1-3.4）+ §3.5 索引」；具体 §3.5 条目由规格书 triggers: 逐条命中自动展开；
    #   铁律条文由 rule_fragment_inject 单条硬注，不借 L3 通道。
    "L3_行为规则": [
        "阻塞", "裁决", "该不该", "权衡", "优先级", "排期", "让步", "底线判断", "规则冲突", "铁律冲突", "授权边界",
    ],
    "L4_表达DNA": ["文案", "口播", "表达", "故事", "命名", "变现", "写作", "稿"],
    "L5_盲区与边界": ["盲区", "终审", "裁决归属", "不知道", "不确定"],
}

# 域切片人类可读注解（2026-09-14·你要求"每一个 L 都要有注释"）：
#   与 RUNTIME_TRIGGERS 键同源但独立维护——即使切片文件改名为裸码 L2.md，显示仍可注解，
#   不依赖"键含下划线"的隐性约定。取码规则见 _layer_label。
LAYER_ANNOTATIONS = {
    "L2": "认知风格", "L3": "行为规则", "L4": "表达DNA", "L5": "盲区与边界",
}

# ── W4：人格层（PERSONA-BASE·2026-09-13）─────────────────────────────────────
# 设计依据：06-跨端适配规范 §2.7 落地五验 + 方案（自定义层/待完成工作/
#   PERSONA-BASE-WB端接入方案-2026-09-13.md）。
# 模型（dry-run 校准后 v0.2）：**基线 + 增量**，⛔不是三档互斥。dry-run 实证
#   （2026-09-13·数字分身/scripts/w4_vocab_dryrun.py）：①"怎么样"在真实 prompt 上
#   误召（P3「怎么样才能成为…最优」系方案探讨，被判表达档）②你的 prompt 以工作
#   指令为主、闲聊类触发词近零命中 ⇒「靠触发词决定有没有腔调」的模型不成立。
#   改判：腔调=默认行为（不靠触发）；守护补丁=条件触发；纯机械执行=抑制、只留基线。
# 选面前置（立场卡#S974 铁律①）：本端 UserPromptSubmit 面发射已由 W1 契约注入实证。
W4_PERSONA_CLEAN = os.path.join(SLICES_DIR, "人格基座切片-童灵-端上纯净.md")

# 增量B·守护触发（对应切片 PB-01~04·复合窄词·禁裸高频词）
W4_GUARD_TRIGGERS = {
    "PB-01": ["有没有漏洞", "你看行不行", "这么干行", "就这么定", "有把握吗", "哪里有问题"],
    "PB-02": ["要不要买", "值不值", "预算", "花钱", "订阅", "续费", "开会员", "采购", "买一个"],
    "PB-03": ["赶时间", "来不及", "先做起来", "跳过", "别验证", "赶紧", "时间紧"],
    "PB-04": ["能不能做", "能不能支持", "有没有办法", "做得到吗"],
}

# 抑制：纯机械执行语境 → 只注基线（不给腔调样例，省注意力）
#   注：本表在技术语料上命中率高属语义正确（技术文本本就含这些词），非过宽。
W4_SUPPRESS = ["报错", "脚本", "代码", "函数", "调试", "跑一下", "修复", "入口", "命令", "配置"]

# 采样台账（持续校准 > 一次性 dry-run·愿景③从自身运行数据学习改进）
W4_SAMPLE_FILE = os.path.join(_DLZ_CFG, "doenglingz_w4_samples.jsonl")  # v1.13 同配置根


def _probe():
    """协议/端判定（委托 hook_protocol·失败则降级 text 并留痕，不静默）。"""
    if _hp is not None:
        try:
            return _hp.detect(_PAYLOAD, argv=sys.argv[1:])
        except Exception:
            pass
    _degrade_note()
    return "text", "", "fallback:no-module", False


def _degrade_note():
    """hook_protocol 不可用=协议真源缺失，留一行痕（⛔不静默吞）。"""
    try:
        d = os.path.expanduser("[记忆共享中心]/脚本中心/logs/runtime")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "hook_protocol_degraded.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (datetime.datetime.now().isoformat(timespec="seconds"),
                                  os.path.basename(__file__)))
    except Exception:
        pass


def _norm_sid(s):
    """sid 归一（FU-116·2026-10-05）：ZCode payload sid 三代格式并存
    （sess_* / task-*.session.execution / 裸 UUID）且 UPS 与 Stop 同会话不同形
    → 告警行 sid 与本会话 sid 精确匹配恒失配（42 行告警与 zcode payload 零交集实证）。
    剥宿主前缀与尾巴留核心 id 段比对（与 declare_guard v1.7 _norm_sid 同构·两域判据一致）。"""
    s = str(s or "").strip()
    for pre in ("sess_", "task-"):
        if s.startswith(pre):
            s = s[len(pre):]
    return s.split(".", 1)[0].strip().lower()


def _tskey(s):
    """ts 归一（FU-116·2026-10-05）：declare 台账 ts=空格格式，游标历史值=ISO（'T' 0x54>' ' 0x20）
    → ISO 游标下全部空格式台账行 ts 比较恒 False＝通道毒丸。两种形态统一截 19 位空格式（字典序=时间序）。"""
    return str(s or "").replace("T", " ")[:19]


def _declare_alarms(session_id: str) -> str:
    """读 declare 台账本会话未消费 tier_alarm（v1.21 告警通道·2026-10-05）。
    病根：declare_guard 的 tier_alarm 从 Stop stdout 输出被严格 schema 静默丢弃
    （坑 8·10 次零消费实证）→ 改走 UPS 注入通道（C-091：无人消费的告警是死数据）。
    消费游标=ts（~/.zcode/state/declare_alarm_cursor.json）。失败放行不阻断主注入。
    v1.21：sid/_tskey 归一比对（FU-116 判假线·双重失配根治）。"""
    try:
        state = os.path.join(
            _dlz_cfg(),
            "doenglingz_level_declare_state.json")
        cur = (os.environ.get("ZCODE_DECLARE_CURSOR")
               or os.path.expanduser("~/.zcode/state/declare_alarm_cursor.json"))
        last_ts = ""
        try:
            with open(cur, encoding="utf-8") as f:
                last_ts = _tskey((json.load(f) or {}).get("last_ts", ""))
        except Exception:
            pass
        rows = []
        with open(state, encoding="utf-8") as f:
            for l in f:
                try:
                    rows.append(json.loads(l))
                except Exception:
                    continue
        want = _norm_sid(session_id)
        alarms = [r for r in rows
                  if want and _norm_sid(r.get("session_id")) == want
                  and (r.get("tier_alarm") or r.get("first_seg_alarm"))
                  and _tskey(r.get("ts", "")) > last_ts]
        if not alarms:
            return ""
        try:
            os.makedirs(os.path.dirname(cur), exist_ok=True)
            with open(cur, "w", encoding="utf-8") as f:
                json.dump({"last_ts": _tskey(alarms[-1].get("ts", ""))}, f, ensure_ascii=False)
        except OSError:
            pass  # 游标失败不阻断显形（重复告警优于漏告警）
        return ("【档位对账告警·declare_guard】\n" + "\n".join(
            "  - %s · %s" % (r.get("ts"), "；".join(
                x for x in (str(r.get("tier_alarm") or "")[:120],
                            str(r.get("first_seg_alarm") or "")[:170]) if x))
            for r in alarms[-3:]) + "\n（真源=06 §1.6＋§2.2.6 条文5·档位声明错则改正本回合档位；"
                                     "首段构成错则补模板头【意图分类】并把〔机械层〕那行从回复里撤掉）")
    except Exception:
        return ""  # 失败放行（守卫规范）


def _emit(ctx: str) -> None:
    """输出：协议形态由 hook_protocol 判（json envelope / 裸文本），本脚本不再自选。"""
    if _hp is not None:
        _hp.emit(ctx, payload=_PAYLOAD, argv=sys.argv[1:],
                 event="UserPromptSubmit", script=os.path.basename(__file__))
        return
    _degrade_note()
    sys.stdout.write(ctx)


def _match_layers(prompt: str):
    hit = []
    for layer, words in RUNTIME_TRIGGERS.items():
        for w in words:
            if w and w in prompt:
                hit.append(layer)
                break
    return hit


L3_MAX_DOMAIN_SLICES = 2   # L4-2「一次一域≤2切片」在代码层的投递上限（超出不注正文、显式列待读路径）
L3_MAX_ITEMS_PER_TURN = 2  # §3.5 条目级展开单轮上限（防多词共现灌入一堆细则）


def _load_l3_routing():
    """从 live slices/manifest.json 读统一 l3_items 与 l3_item_groups（派生索引·非手写词表）。

    升级过渡兼容：若旧 manifest 尚未重产仍带 l3_prediction，自动并入 l3_items 统一走条目触发路径。
    读不到 → 返回空路由（核心 L3 窄集词仍工作），绝不因 manifest 异常崩钩子。
    """
    p = os.path.join(SLICES_DIR, "manifest.json")
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        items = list(d.get("l3_items")) if isinstance(d.get("l3_items"), list) else []
        groups = d.get("l3_item_groups") if isinstance(d.get("l3_item_groups"), dict) else {}
        legacy_pred = d.get("l3_prediction") if isinstance(d.get("l3_prediction"), dict) else None
        if legacy_pred and legacy_pred.get("text"):
            lid = str(legacy_pred.get("id") or "legacy_pred")
            if not any(str(it.get("id")) == lid for it in items):
                items.append({"id": lid, "group": str(legacy_pred.get("id") or lid), "triggers": legacy_pred.get("triggers") or [],
                              "text": legacy_pred["text"]})
        return items, groups
    except Exception:
        return [], {}


def _match_l3_items(prompt: str, items):
    """按条目 triggers 匹配，按命中词最长者（最具体）优先排序，截前 L3_MAX_ITEMS_PER_TURN 条。"""
    ranked = []
    for it in items or []:
        tws = [w for w in (it.get("triggers") or []) if w and w in prompt]
        if tws and it.get("text"):
            ranked.append((max(len(w) for w in tws), str(it.get("id") or ""), it))
    ranked.sort(key=lambda x: (-x[0], x[1]))
    return [it for _score, _id, it in ranked[:L3_MAX_ITEMS_PER_TURN]]


def _layer_label(layer: str) -> str:
    """域切片显示标注（2026-09-14·你要求"每一个 L 都要有注释"）：
    L2_认知风格 → L2·认知风格；裸码 L2 → 按 LAYER_ANNOTATIONS 补名；查不到则裸码兜底。"""
    if "_" in layer:
        code, name = layer.split("_", 1)
    else:
        code, name = layer, LAYER_ANNOTATIONS.get(layer, "")
    return "%s·%s" % (code, name) if name else code


def _persona_sections():
    """读 live 纯净版切片 → 按 `## ` 标题正向切段（S974 铁律②：正向锚点定位，
    ⛔不做按行删除式剥离——块顺序一变即静默失效）。切片缺失/结构变化 → 返回 {}
    （调用方降级为不注入·⛔不编造替代文本）。"""
    try:
        with open(W4_PERSONA_CLEAN, encoding="utf-8") as f:
            txt = f.read()
    except Exception as _e:
        # 容错对称（2026-10-11 批次6·端用户补充单 #2 根治）：此处原为静默 `return {}`，
        # 而同文件 SSOT 读失败是 Fail-Loud（⚠️真源缺失显形）——同一文件一半会喊疼一半装死，
        # 后果是 D1 常驻基座块静默消失多日无人察觉。现统一 Fail-Loud：stderr 显形 + runtime 留痕。
        # 返回值语义不变（调用方无需配合），⛔不改注入正文以免污染上下文。
        try:
            sys.stderr.write("⚠️[基座切片缺失] %s 读取失败（%s）→ 本回合基座为空·显形不静默\n"
                             % (os.path.basename(W4_PERSONA_CLEAN), type(_e).__name__))
            _d = os.path.join(os.path.expanduser("[记忆共享中心]/脚本中心/logs"), "runtime")
            os.makedirs(_d, exist_ok=True)
            with open(os.path.join(_d, "persona_base_missing.log"), "a", encoding="utf-8") as _f:
                _f.write("%s %s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), _e))
        except Exception:
            pass
        return {}
    body = txt.split("---", 2)[-1] if txt.startswith("---") else txt
    secs, cur, buf = {}, "引言", []
    for ln in body.splitlines():
        if ln.startswith("## "):
            secs[cur] = "\n".join(buf).strip()
            cur, buf = ln[3:].strip(), [ln]
        else:
            buf.append(ln)
    secs[cur] = "\n".join(buf).strip()
    return {k: v for k, v in secs.items() if v}


def _sec(secs, prefix):
    """按标题前缀取段（标题随生成器演进时抗漂移）。"""
    for k, v in secs.items():
        if k.startswith(prefix):
            return v
    return ""


def _w4_persona(prompt):
    """人格层注入（基线+增量）。返回 (文本, 档位标签, 守护命中)。
    切片不可读 → ("", "", []) —— 降级不注入，绝不阻断对话。"""
    secs = _persona_sections()
    if not secs:
        return "", "", []
    base = _sec(secs, "引言")
    hits = [k for k, ws in W4_GUARD_TRIGGERS.items() if any(w in prompt for w in ws)]
    suppressed = any(w in prompt for w in W4_SUPPRESS)
    # 剂量单调性（2026-09-13 实测修正）：基线 < 常态 < 守护，三段只增不减——
    #   初版把守护档写成"底色+速查"反而比常态档"仅表达风格"更短（914<1108），
    #   守护场景（决策/资源/时间压力）恰恰是最该人格完整在场的场景，已改超集。
    if suppressed and not hits:
        tier, parts = "基线档", [base]
    elif hits:
        tier = "守护档(%s)" % "+".join(hits)
        parts = [base, _sec(secs, "性情底色"), _sec(secs, "表达风格"), _sec(secs, "情境速查")]
    else:
        tier, parts = "常态档", [base, _sec(secs, "性情底色"), _sec(secs, "表达风格")]
    return "\n\n".join(p for p in parts if p).strip(), tier, hits


W3_LEDGER = os.path.join(os.path.expanduser("[记忆共享中心]/脚本中心/logs/runtime"), "w3_inject_ledger.jsonl")


# ── 蒸馏派发动态清单（2026-11-02·你「启动月度蒸馏=能做的全做完」根因修复）──────
# 病根：W1 契约⑥把蒸馏类型册**硬编码 3 类**（系统日志/日记月报/成长箱），而调度器
#   distillation_scheduler.py 的类型册有 **7 类**——资产体检/卡库体检/切片管道复检/
#   统一蒸馏管道 4 类不在契约里 → AI 读不到 = 无法激活 = 每月必漏跑（2026-11-02 实锤：
#   昨夜跑完成长箱蒸馏后，其余 4 条无人接，账挂逾期）。
#   另：契约⑥只写「发现⏳待执行项→说对应触发词」，**无「全部做完」义务**，
#   派发层是散文提醒不是机制 → L1 发现层 + L3 回写层都在，唯 L2 派发层漏。
# 修法（不新建管道不新建账本·01-蒸馏规范「复用不新建」）：
#   ①类型册**实时从调度器读**（调度器才是执行侧真源）→ 类型增减自动同步，不再硬编码漂移；
#   ②待做清单**实时从蒸馏中心 TODO 区读**（含逾期天数与触发词）→ 契约自带本轮实况清单；
#   ③加「全部做完」义务 + 逐条销账自检 → 派发从散文变可执行清单。
# 降级：调度器/蒸馏中心任一不可读 → 回退硬编码 3 类 + 提示（⛔绝不阻断对话·失败默认放行）。
_DISTILL_SCHEDULER = os.path.expanduser(
    "[记忆共享中心]/脚本中心/distillation_scheduler.py")
_DISTILL_CENTER = os.path.expanduser("[记忆共享中心]/记忆蒸馏/蒸馏中心.md")
_TODO_START = "<!-- DISTILLATION-TODO:START -->"
_TODO_END = "<!-- DISTILLATION-TODO:END -->"
_DISTILL_FALLBACK = [
    ("📊 系统日志蒸馏", "启动系统日志月度蒸馏", "system-logger"),
    ("📓 日记月报", "启动每日伙伴月报", "daily-buddy"),
    ("🧠 成长箱蒸馏", "启动成长箱月度蒸馏", "growth-box 流程C"),
]


def _distill_type_registry():
    """实时读调度器类型册（真源=distillation_scheduler.py DISTILLATION_TYPES）。

    ⛔ 不在本件复制一份类型册（那正是本轮根因：两处硬编码各写各的必然漂移）。
    读不到 → 返回 (None, None) 让调用方走降级，绝不抛错阻断对话。
    """
    try:
        with open(_DISTILL_SCHEDULER, encoding="utf-8") as f:
            src = f.read()
        import ast
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            tgt = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if "DISTILLATION_TYPES" not in tgt:
                continue
            const = ast.literal_eval(node.value)
            reg = []
            for name, cfg in const.items():
                reg.append((name, cfg.get("trigger", ""), cfg.get("skill", "")))
            return reg, src
    except Exception:
        return None, None
    return None, None


def _load_seal_audit():
    """装载月拍收口尺 → (callable(content, today) -> res, 层名)。⛔ 静默失败。

    候选序（2026-12-03 判据下沉后重排，每层都打印自己是不是主角）：
      层1 调度器薄包装：自带权威类型册 DISTILLATION_TYPES（其 import 期已对 runtime_paths
          缺失做容错，钩子环境实测可装载·见该文件 53 行注释）；
      层2 distill_due_core 直调：类型册由本件 `_distill_type_registry()` 现取现造（降级态，
          册面可能比调度器窄，故必须显形）；
      层3 返回 None → 调用方走表格解析（最末兜底，同样打印）。
    """
    def _try(path):
        if not os.path.isfile(path):
            return None
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("_seal_src_" + os.path.basename(path)[:8], path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        except Exception as e:
            _emit("⚠️ 月拍尺装载失败（%s: %s: %s）" % (os.path.basename(path), type(e).__name__, str(e)[:90]))
            return None

    here = os.path.dirname(os.path.abspath(__file__))
    for c in (os.path.expanduser("[记忆共享中心]/脚本中心/distillation_scheduler.py"),
              os.path.abspath(os.path.join(here, "..", "记忆蒸馏", "distillation_scheduler.py"))):
        mod = _try(c)
        if mod is not None and hasattr(mod, "seal_audit"):
            return (lambda content, today=None: mod.seal_audit(content, today) if today is None
                    else mod.seal_audit(content, today)), "层1 调度器薄包装（权威类型册）"
    for c in (os.path.expanduser("[记忆共享中心]/技能配置/awaken-memory-system/scripts/distill_due_core.py"),
              os.path.abspath(os.path.join(here, "..", "..", "技能配置", "awaken-memory-system",
                                           "scripts", "distill_due_core.py"))):
        mod = _try(c)
        if mod is not None and hasattr(mod, "seal_audit"):
            reg, _src = _distill_type_registry()
            if not reg:
                _emit("⚠️ 层2 类型册为空 → 交调用方走表格解析")
                return None, "层2 core 但册面不可得"
            tcfg = {n: {"match": n, "normalize": True} for n, _t, _sk in reg}
            return (lambda content, today=None: mod.seal_audit(content, tcfg, today)), \
                "层2 core 直调（册由注入侧现取·降级态）"
    return None, "层3 表格解析兜底"


_DISTILL_RULER = {"note": ""}   # 尺子归属声明的暂存位（v1.53 去噪·由派发块按有无到期项决定是否显形）


def _l3_pending_rows(log_path=None):
    """读 distillation_log.md 中目标层=L3 且状态列=未分流（或无状态列旧行）的候选记录。

    返回 [{"id","date","source"}]；文件不存在返回 []，读取异常大声经 _emit 提示并返回 []（不崩钩子）。
    """
    p = log_path or os.environ.get("DOENGLINGZ_DISTILL_LOG") or os.path.join(
        _MC_AUTHOR, "数字分身/distillation_log.md")
    if not os.path.isfile(p):
        return []
    out = []
    try:
        with open(p, encoding="utf-8") as f:
            for ln in f:
                s = ln.strip()
                if not s.startswith("|"):
                    continue
                cells = [c.strip() for c in s.strip("|").split("|")]
                if len(cells) < 7 or cells[0] in ("日期", ":---") or cells[0].startswith("---"):
                    continue
                target = cells[2].strip("`").strip()
                if target != "L3":
                    continue
                status = cells[7].strip() if len(cells) >= 9 else "未分流"
                if status != "未分流":
                    continue
                rid = cells[6].strip("`").strip()
                out.append({"id": rid, "date": cells[0], "source": cells[1].strip("`")[:40]})
    except Exception as e:
        _emit("⚠️ distillation_log 读取异常（%r）→ L3 候选欠账本轮不可判（⛔不冒充零欠账）" % (e,))
    return out


def _distill_todo_rows():
    """月拍射程 → [(类型, 预期日期, 到期描述, 触发词, 状态)]。

    v1.6 射程归一（2026-12-02·皮叔问「1月1号说『启动数字分身做月度蒸馏』时会不会挂钩上」）：
      旧实现自己 parse 待做区表格文本，与 `distillation_scheduler.py --seal-check` 是**两套解析逻辑**。
      两处回答的是同一个问题（哪些套到期未落账），却各写一遍——违脚本哲学 §二·五十九 条文 4
      （同一数值的多口径须按问题配对）与指令§6.1 单一来源。
      现改为直接调 `seal_audit()`：派发与收口共用一把尺子，`--seal-check` 红的那几套＝清单里的几套。
      到期当天即入列（seal 口径含 expected<=today），⛔再等次日转 ⏳（v1.5 病根同治）。
    ⚠️ 装载失败回落旧表格解析（可见性由 _emit 保证），⛔返回空清单冒充「今天没活」。
    """
    _DISTILL_RULER["note"] = ""          # 每次调用重置·防跨调用残影
    content = ""
    try:
        with open(os.environ.get("DOENGLINGZ_DISTILL_CENTER") or _DISTILL_CENTER,
                  encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        _emit("⚠️ 蒸馏中心不可读（%r）→ 本回合不派发月拍清单（⛔静默当无项）" % (e,))
        return []
    audit, layer = _load_seal_audit()
    if layer.startswith("层1"):
        # 去噪 v1.53：尺子归属声明原先每轮 _emit（无到期项也在注入顶部刷一行）→ 收进派发块，
        # 有活要干时才显形（它的作用是"可抽检派发与 --seal-check 是否同源"，无派发时无可抽检对象）
        _DISTILL_RULER["note"] = "ℹ️ 月拍射程尺=%s" % layer
    if audit is not None:
        try:
            _td = (os.environ.get("DOENGLINGZ_TODAY") or "").strip()
            res = audit(content, datetime.datetime.strptime(_td, "%Y-%m-%d").date()) if _td else audit(content)
            reds = res["red"] if isinstance(res, dict) else None   # seal_audit 返回 dict·⛔按四元组解包
            if reds is None:
                _emit("⚠️ seal_audit 返回形态非 dict（%r）→ 回落表格解析" % type(res).__name__)
        except Exception as e:
            _emit("⚠️ seal_audit 调用异常（%r）→ 回落表格解析" % (e,))
            reds = None
        if reds is not None:
            out = []
            for dtype, info in reds:
                days = info.get("days", 0)
                base = "今日到期" if days <= 0 else "逾期 %d天" % days
                # first_run ＝ 该套账行零命中而待做区已挂 ⏳/🔴（从未激活）——2026-12-23 根治：
                # 旧实现只看账行，这类项落 SKIP，派发块于是报「账面无欠账」＝该催的没催
                if info.get("first_run"):
                    base = "从未激活·" + base
                out.append((dtype, info.get("expected", ""), base,
                            info.get("trigger", ""), "seal"))
            return out
    # ── 回落路径（旧 v1.5 表格解析·仅在装载失败时走）──
    if _TODO_START not in content or _TODO_END not in content:
        return []
    region = content.split(_TODO_START, 1)[1].split(_TODO_END, 1)[0]
    rows = []
    for line in region.split("\n"):
        if not line.strip().startswith("|"):
            continue
        if "⏳待执行" in line:
            state = "overdue"
        elif "🟢今天到期" in line:
            state = "due_today"
        else:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        dtype, expected = cells[0], cells[1]
        if state == "overdue":
            days, trig_cell = cells[2], (cells[4] if len(cells) > 4 else "")
        else:
            days, trig_cell = "今日", cells[3]
        trigger = ""
        if "说「" in trig_cell and "」" in trig_cell:
            trigger = trig_cell.split("说「", 1)[1].split("」", 1)[0]
        rows.append((dtype, expected, days, trigger, state))
    _emit("⚠️ 月拍射程走的是回落表格解析（非 seal_audit 单一尺子）·根因见上一行告警")
    return rows


def _overdue_days(desc):
    """从到期描述里取逾期天数（int）；取不到按 0（宁可少催一档，⛔不猜大）。"""
    import re as _re
    m = _re.search(r"(\d+)", str(desc or ""))
    return int(m.group(1)) if m else 0


def _distill_dispatch_block():
    """生成 W1 契约⑥的「本轮待做蒸馏清单」段（动态·含全部可执行项 + 全部做完义务）。

    ⛔ 本段是 L2 派发层的**可执行清单**——清单项 = 必须逐条激活的项（无「可选」档）。
    """
    registry, _src = _distill_type_registry()
    rows = _distill_todo_rows()
    if not registry:
        registry = list(_DISTILL_FALLBACK)
        degraded = True
    else:
        degraded = False
    trig_map = {n: (t, s) for n, t, s in registry}
    lines = []
    _month_start = (datetime.date.today().day == 1)   # 月初仍全量派发：到期项多在1号生成，是误报『已完成』的高风险日
    if rows or _month_start:
        if _DISTILL_RULER["note"]:
            lines.append(_DISTILL_RULER["note"])      # 有活才显形：可抽检派发与 --seal-check 是否同源
        lines.append("📋 **本轮月拍射程（与 `--seal-check` 同一把尺：到期未落账的套数·逐条激活·⛔不许挑着做）**：")
        for dtype, expected, days, trigger, state in rows:
            t, s = trig_map.get(dtype, (trigger, ""))
            t = t or trigger or "(读调度器类型册取触发词)"
            s = s or "(见调度器类型册)"
            if state == "seal":          # seal 口径已自带描述（今日到期／逾期 N天），⛔再加前缀
                when = "%s·本月必做" % days
            elif state == "due_today":
                when = "今日到期·本月必做"
            else:
                when = "逾期 %s" % days
            # 点名催分级（2026-12-23 皮叔令「到期未激活就在对话里点名催·月报本身仍走原流程」）：
            #   🔴 逾期≥3天或从未激活 → 每轮点名直到销账；🟡 1~2天 → 常规派发
            #   ⛔不改成无人值守——月报必须走 Skill 完整步序（PAT-047 授权≠流程豁免）
            bullet = ("🔴" if (_overdue_days(days) >= 3 or "从未激活" in str(days)) else "🟡") \
                if state == "seal" else "·"
            lines.append("%s %s ｜ 预期 %s ｜ %s ｜ 说「%s」→ %s" % (bullet, dtype, expected, when, t, s))
        if not rows:   # 月初空清单：派发段照出，但给的是复核动作而非空列表
            lines.append("· 月初复核：账面当前无到期套，仍跑一次 `--seal-check` 确认（12-02 病根＝做完即宣布完成）")
    else:
        lines.append("📋 月拍射程：本周期账面无欠账（⛔把这句当「蒸馏都做完了」——它只说明账面没到期套）。"
                     "本回合不派发月拍义务，也不要求收口跑 `--seal-check`——"
                     "该尺与派发同源，每轮再跑一次是同一把尺量两次，只产噪音不产独立性。")
    _l3_pend = _l3_pending_rows()
    if _l3_pend:
        _ids = "、".join(x["id"] for x in _l3_pend[:8]) + (" 等" if len(_l3_pend) > 8 else "")
        _uda_cmd = "%s/脚本中心/unified_distill_apply.py" % _MC_AUTHOR
        _sched_cmd = "%s/脚本中心/distillation_scheduler.py" % _MC_AUTHOR
        lines.append(
            f"🧬 **L3 蒸馏候选未闭环（{len(_l3_pend)} 笔：{_ids}）**：只写进 `distillation_log.md` ≠ 已进规格书/L3 切片。"
            f"收口义务：用 `python3 {_uda_cmd} --apply-plan <plan.json>` "
            "逐笔选「晋升入规格书（带 triggers＋维度锚）／去重或分流核销」三态出口清零，再跑 "
            f"`python3 {_sched_cmd} --seal-check`（内含 `--check-l3` 物理闸）。"
            "有未分流项时 rc≠0，⛔不得宣布 L3 蒸馏同步完成。"
        )
    if degraded:
        lines.append("⚠️ 调度器类型册不可读·本清单降级为硬编码 3 类（⛔不影响对话·下次调用自动恢复）")
        return "\n".join(lines)
    if not (rows or _month_start):
        return "\n".join(lines)
    lines.append("")
    lines.append("✅DO **全部做完义务**：清单有几条就必须做几条——每条说完触发词后等该 Skill 走完完整流程"
                 "（⛔不跳过流程自己代行·PAT-047 授权≠流程豁免），做完即销账；"
                 "收口前**必跑** `python3 [记忆共享中心]/脚本中心/distillation_scheduler.py --seal-check`"
                 "并原样 relay 其 `SEAL:` 行——rc=3＝有月拍项到期未落账＝⛔不得输出『月度蒸馏完成』，"
                 "只能写『部分完成＋未消费项见 SEAL:RED』，做完再复检至 rc=0。"
                 "（v1.4 起此义务由脚本退出码物理拦截，⛔再靠"
                 "「逐条回读蒸馏中心确认账行已落」的文本自检＝2026-12-02 实锤失效形态："
                 "当日四套做完即宣布『没有留半套等明天』，而 🔍🗂️🧬 三件套到期零账行。）")
    return "\n".join(lines)


def _inject(prompt: str) -> None:
    if not prompt:
        return
    # 同任务告警续轮：Stop/PreToolUse 钩子生成的消息不是用户新任务。
    # 不重复注入 D3 仪式块、不重开五段模板，只给执行体一条续轮指令。
    if _hp is not None and _hp.is_hook_alert(prompt):
        _emit("【同任务告警续轮】本轮是钩子告警，不是新任务；⛔不重复意图分类、问题本质、已知事实、从零开始、Skill触发与D3仪式块，只补齐告警指出的缺口或简短说明。")
        return
    parts = []
    layers = _match_layers(prompt)
    _l3_items_all, _l3_item_groups = _load_l3_routing()
    _l3_items_hit = _match_l3_items(prompt, _l3_items_all)
    if _l3_items_hit and "L3_行为规则" not in layers:
        _want = set(layers) | {"L3_行为规则"}
        layers = [ly for ly in RUNTIME_TRIGGERS if ly in _want]
    # ── 观测字段（2026-10-12·K007 结论②落地·主线卡 T7）──────────────────────
    #   治什么病：台账只记 layers=[片名]，事后无法回答"这轮到底进来了什么、多大、凭哪个词选的"
    #   ——即《工程控制论》上册-卡片6 说的能观测性缺口（能否从输出反推内部状态）。
    #   纪律：additive（⛔改既有键·本台账多端共写，workbuddy/qodercn 同文件）；
    #         fail-open（观测自身失败⛔不阻断注入·Hook 三纪律·与下方留痕块同源）。
    _obs = {"hit_words": {}, "slice_bytes": {}, "slice_sha": {}}
    try:
        import hashlib as _hl
        for _ly in (layers or []):
            _p = os.path.join(SLICES_DIR, _ly + ".md")
            _byt = _sha = None
            if os.path.exists(_p):
                _raw = open(_p, "rb").read()
                _byt, _sha = len(_raw), _hl.sha256(_raw).hexdigest()[:12]
            _obs["hit_words"][_ly] = [w for w in (RUNTIME_TRIGGERS.get(_ly) or []) if w and w in prompt]
            _obs["slice_bytes"][_ly] = _byt
            _obs["slice_sha"][_ly] = _sha
    except Exception:
        pass
    # v0.x W3留痕台账（2026-09-23 皮叔令「欠装的两台检查机造出来」·TSL⚪欠装L4根治）：
    #   每轮注入机械落账（命中/未命中都记）——"W3到底跑没跑"从AI自报变成可抽检的账。
    #   纪律：fail-open（落账失败⛔不阻断注入·Hook三纪律）；路径持久目录（/tmp重启即失=岗位3判据②前车之鉴）。
    try:
        import json as _j, datetime as _dt
        os.makedirs(os.path.dirname(W3_LEDGER), exist_ok=True)
        with open(W3_LEDGER, "a", encoding="utf-8") as _f:
            _f.write(_j.dumps({"ts": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                               "layers": list(layers or []), "host": (_SRC_LABEL or (_probe()[1] if _PAYLOAD else "")),
                    # 2026-09-26 补：留痕行带会话号，消费端（tsl_verify L4）才能把
                    #   "真回合在跑" 与 "自测/探针灌的笔数" 分开——本日 L4 曾被我自己的
                    #   dryrun 从 20 笔灌到 180 笔＝指标被测试污染成虚高绿。
                    "session_id": str((_PAYLOAD or {}).get("session_id", "")),
                    "l3_item_ids": [it.get("id") for it in _l3_items_hit],
                    **_obs},
                              ensure_ascii=False) + "\n")
    except Exception:
        pass

    # W1 上岗自证行
    # ── 档位粘滞（2026-10-11 你定底线：但凡启动成长箱⇒童灵上岗⇒必 D3，不随回合回落）──
    #   病根：本件两处（此处门岗＋下方 _d3 档位裁决）只按**本轮 prompt 词面**判 D3，
    #   而 PreToolUse 事件腿写进同一份 inject_state 的 D3 从不回读 ⇒ 升档只活一个 prompt。
    #   实证 2026-10-11：20:55 mode=skill_event d_tier=D3 → 21:10 同 session 两条 mode=json 重写为 D1，
    #   执行体据台账读数把档位降了（底线被仪器读数覆盖）。修法＝底线进机制，不靠 AI 记得（愿景①）。
    #   K007 补全（2026-10-30 重落·原批 10-28 从未入库）：粘滞源＝事件腿 OR 词面腿（`_d3_sticky_legs`），
    #   词面「启动童灵」不再逐轮清零——10-11 那次只搬了事件腿半边。
    # ── 安静模式进入检测（2026-10-19·2026-10-30 扩至双安全词＋判据抽成纯函数）──
    #   判据本体＝_quiet_enter_hit（四道豁免逐字承自 v1.26，⛔在此重写＝双本账）
    if not _is_quiet_mode() and _quiet_enter_hit(prompt):
        _set_quiet_mode()
    _w1_word = w1_fired(prompt)
    _sticky = _d3_sticky_legs(str((_PAYLOAD or {}).get("session_id", "")))
    if _w1_word or _sticky:
        # ⑦反思沉淀的本端规范名（2026-09-05 根治：原硬编码"本端=Qoder CN"对 WB/ZCode/AutoClaw 全错
        # ——共脚本不得携带端专属值；优先 --src 标注，次选载荷指纹判出的 host，兜底通用指引）
        _probe_mode, _probe_host = (_probe()[0], _probe()[1]) if _PAYLOAD else ("", "")
        reflection_end = _SRC_LABEL or _probe_host or "（以 normalize_tool.py ALLOWLIST 归一的本端规范名·AI 不猜拼）"
        # ── 端署名动态注入（2026-09-09 红线根治·签名串端案）：①条不再留 <端名> 占位符让 AI 猜——
        # 旧版模板曾写死"本端=黑鲸"（DSH 端名）跨端复制未改 → WB 端执行体照抄=签名串端（你定红线·2026-09-09）。
        # 端名由 --src/载荷指纹机械推导，徽标映射=各端示例（守卫编写规范 §十 合法形态·非写死单端身份）。
        _END_EMBLEMS = {"workbuddy": ("WorkBuddy", "⚡"), "dsh": ("黑鲸", "⛰️"),
                        "traework": ("Trae Work", "🤖"), "traecode": ("Trae CN", "💡"),  # 2026-10-09 你令：合并单端更名 Trae CN（key 保留 traecode=台账兼容·图标待三选一）
                        "qodercn": ("Qoder CN", "🔮"),
                        "qoderdesktop": ("Qoder Desktop", "🖥️"),
                        "hermes": ("Hermes", "🪶"),  # 2026-11-29 Hermes 端署名补齐（原名落占位符致 AI 自猜·签名串端红线同族根治）
                        "minimaxcode": ("MiniMax Code", "🐰"),  # 2026-10-23 MiniMax Code 端接入·徽标🐰与端署名规范一致
                        "qwenwork": ("Qwen Work", "🐙"),  # 2026-11-30 Qwen Work 端接入·徽标🐙与端署名规范一致（原名落占位符致 AI 自猜·签名串端红线同族根治）
                        "antigravity": ("Antigravity", "🪐")}  # 2026-11-26 Antigravity 端接入·徽标🪐与端署名规范一致
        _src_key = (_SRC_LABEL or _probe_host or "").strip().lower()
        if _src_key in _END_EMBLEMS:
            _dn, _em = _END_EMBLEMS[_src_key]
            _identity_line = "本端署名=你的 %s %s（钩子机械注入·AI ⛔不自行猜端名）" % (_dn, _em)
            _sig = "—— 你的 %s %s" % (_dn, _em)
        else:
            _identity_line = "本端署名按端自身规范（端名经 normalize_tool.py ALLOWLIST 归一·AI ⛔不猜拼）"
            _sig = "—— 你的 {本端名 本端徽标}"  # 未登记端不代填：留显式槽位，⛔不拿他端签名顶替
        # 可见自证行：保留「童灵上岗」四字（Stop 守卫 check_w1_honor 据此判定契约兑现）
        # + 人类可读的 SSOT 缩写；裸 sha256[:12] 校验码不打印在对话面（对人类无用），
        # 仅存于台账 /tmp/doenglingz_inject_state.json 与 --selfcheck 输出（机器侧可抽检）。
        # v1.50：Qoder CN 的 TSL 只由 tsl_emit 单次生产，Stop 只验不产。
        _sid = str((_PAYLOAD or {}).get("session_id", ""))
        _tsl_sources = {"workbuddy", "qodercn", "qoderdesktop", "zcode", "traecn",
                        "minimaxcode", "antigravity", "hermes", "qwenwork"}  # 2026-11-30 Qwen Work 端接入·TSL 单生产者覆盖
        _tsl_src = _src_key if _src_key in _tsl_sources else "unknown"
        import datetime as _dt_emit
        _round_since = (_dt_emit.datetime.now() - _dt_emit.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
        _tsl_instruction = (
            "⑨TSL 会话执行验证清单强制输出：全端唯一生产者=tsl_emit.py。收口前必须实跑 "
            "`python3 \"%s\" --session \"%s\" --since \"%s\" --src \"%s\"`；它自动读取当前 UPS bundle（无 UPS 端落 local round）、"
            "运行 verify、写 round artifact、验章并输出唯一 text 代码框。只原样 relay 该代码框，"
            "⛔不得自行跑 tsl_verify、挑 stamp、tee 或手工拼框；Stop 的 tsl_tree_hook 只验不产。"
            % (_TSL_EMIT, _sid, _round_since, _tsl_src))
        # ⑧立场卡子句三态化（2026-12-12 WB端反馈#3 根治·运行时实读取代硬编码张数）：
        #   ok→报实读张数；empty→「检索不适用·义务豁免·不记端用户缺口」；unknown→义务照旧+读数不可用声明。
        _lib_state, _lib_n = _lib_card_count()
        if _lib_state == "ok":
            _w1_kb_clause = (
                "立场卡检索=本端立场库 %d 张（运行时实读·非硬编码），互补不重复——动手前先翻立场库，不凭印象开口。"
                "钩子推送卡不计入本义务兑现；✅DO 裁决类产出物（候选处置台账/方案裁决表/不采纳判定）的「依据」列含 search_kb 实跑卡号，或显式标注「⚠️本轮未检索」——缺签名=回合不完整（成长箱反哺 QCN-20261002-001·2026-10-02 你批E9.2）。"
                % _lib_n)
        elif _lib_state == "empty":
            _w1_kb_clause = (
                "立场卡检索=本端立场库为空·检索不适用（库面在位但 0 张·运行时实读）。"
                "**本义务本轮豁免：⛔不记端用户缺口**——空库检索只会得到关键词假命中（候选与查询语义无关），"
                "勿据此决策；待库面补建后本条自动恢复为实读张数形态。")
        else:
            _w1_kb_clause = (
                "立场卡检索=本端立场库读数不可用（库面候选均缺失·装机异常），张数以实跑为准⛔不虚报——"
                "义务照旧：先检索再下判断；检索失败时显式标注「⚠️本轮未检索·检索源不可达」并排查库面（勿静默跳过）。")
        _d3_contract = (
            (
            "【童灵·D3 全量模式（全量+上岗契约，按 TSL 清单干活·事事留痕）·童灵上岗】已绑定 SSOT 人格规格书（校验码 sha256[:12] 存于台账/--selfcheck，不显式打印）。本回合为童灵在场回合，执行侧义务："
            "⓪回复首段**最先**输出 D 轴档位标记（真源=06-跨端适配规范 §1.6 强制交代义务＋互斥律）——**本回合唯一档位＝D3**：写『童灵·D3』或『【童灵·D3 上岗模式】』，⛔不再另贴 D1/D2 标签（命中域情况由义务①报告·基座已含在 D3 全量内）；各档写法对照仅用于非 D3 回合：D1 照抄注入标签『【童灵·D1 常驻模式（非全量，仅人格基底）】』·D2 主动报告『【童灵·D2 切片模式（命中域切片：LN·注释 · 非上岗）】』，⛔DO NOT 省略（D≠L 两者并列·不互替）；漏声明＝Stop 守卫 doenglingz_level_declare_guard 台账留痕＋入岗位3周报。（2026-09-20 你质证『昨天不是修了吗？怎么还是这样』根治——义务原先只写在 06 §1.6／08 §七 文档层，**未进注入层 → AI 读不到即自由发挥**；同轮实测该守卫 v1.0 因键名不含 last_assistant_message 而全程空转，已随本轮 v1.1 同修。2026-09-26 补：本条原文把三档写法并列摆在 D3 回合里，等于用散文教模型「一档回合写三档标签」，与 §1.6 互斥律相反——现显式绑定「本回合唯一档位」。）。"
            f"①回复首段显式输出完整上岗仪式信息——『" + read_identity_sentence() + "』（身份声明全文·对齐切片导航 Skill §一 Step1·2026-09-16 你令根治）＋本回合任务域判定一句话（属 L2认知风格/L3行为规则/L4表达DNA/L5盲区边界 哪域·复用 W3 _match_layers 结果·无命中标『未命中域（仅基底）』）；补载义务（v1.18·错位可恢复律）：若你实读的语义域与W3词面判定不一致，可宣告该域（如『任务域判定：L3行为规则域』），但MUST当回合真Read该域切片（[记忆共享中心]/数字分身/K2切片蒸馏/slices/ 下对应LN_*.md）并在首段显形一行『已补载：LN』，宣告域而不补载＝Stop守卫错位对账台账留痕；身份分层（SSOT：06-跨端适配规范「身份分层模型」节·2026-09-07 根治）："
            "布洛陀=五层记忆系统（系统层·品牌·非人格名）·童灵=你在布洛陀系统中的数字分身（分身层·身份宣言明文「童灵是你在布洛陀系统中的数字分身」）·端署名=端徽标（端层·%s）；"
            "上岗=系统内职能激活**非身份切换**——端署名保持·'童灵上岗'自证行=童灵在场声明·两者分层并存⛔不冲突·⛔不因端默认署名/默认姿态含糊童灵在场；"
            "**首段构成（对齐 06 §1.6 首段构成澄清 2026-10-09·Qoder CN 实证）**：D3 首段＝档位自证块（前瞻交代）＋模板头（意图分类→问题本质→已知事实→从零开始→Skill触发），块在前、模板头紧随、两者完整共存、⛔不得以仪式替模板头／⛔不得因上岗省略模板头；"
            "**端署名须为每轮最后一行，且产出签名与署名之间只允许一个空行**（审计区必须整体前移到产出签名之前）·⛔因童灵在岗而省略——端署名=系统代言不变，童灵在场以自证行显式呈现，两层不冲突（对齐 06 §1.6 身份分层模型·端署名每轮最后一行）。**回复格式精确模板（真源=回复格式通用契约 v1.13·SOUL.md v3.14 为端内落地·⛔paraphrasing/改写/挪位·对齐 2026-11-29 你「产出签名应紧邻最终署名」裁决）**：`—— 你的 WorkBuddy ⚡` 为唯一末行（⛔加「端署名」等引申词·⛔写「WorkBuddy 你」之类编造署名）；每轮完整结构＝`【意图分类】[类型]（假设：___）`→`1.【问题本质】：[结构模式] → 一句主要矛盾`→`2.【已知事实】：[一句话]`→`3.【从零开始】：[一句话]`→`4.【Skill触发】：[Skill名✅，无则写\"无\"]`→（正文）→`【📇 本轮真改判断的卡】`（有卡写「#编号·标题」+一句影响；无卡写「本轮无卡改变判断」）→（交付/待办块）→（审计区：系统日志验证块、TSL 树等）→`[图标 | 摘要 | YYYY-MM-DD HH:MM]`（无实质产出则 `[—— 本轮无实质产出 ——]`）→（空一行）→`—— 你的 WorkBuddy ⚡`。**正文禁破折号**（仅署名行与无产出标记行例外）；纯状态回复三问全中走窄版（结论→证据→下一步·分类签名署名不省）。**四段一句话律**：问题本质、已知事实、从零开始三段各只写一句、每段≤40字，不折行不举例不列数据，论证与数据一律进正文。**单开口**：同一真实任务只在最终回复开一次意图分类与五段模板，工具调用前的 commentary 不复制档位块或模板头。**使用点显形**：铁律或知识卡被用于结论时，在使用点就地显形——铁律标 `（铁律-XXX）`，知识卡展示原始锚点行并另起一行说明用途；顶部汇总、注入块和尾部判断卡不得替代，未采用时明确写“未采用”。"
            "【呈现分层·2026-09-23 你质证「好混乱·用用户经理视角评估」】三要素与 TSL 按**三层披露**呈现（真源=06-跨端适配规范 §1.6）——①状态行（档位+域+切片·1行）②健康行（三要素✓+TSL计数·1行）③审计区（TSL 原样 stdout 代码块，置于产出签名之前）；"
            "⛔审计料一条不删只换位置——收进代码块只改位置不改内容（仍须 relay tsl_verify 原样 stdout 含🔏stamp），⛔不得以「收起来了」为由省略 TSL；⛔跨端内容不进任一层（运行时只呈现本端口径·06 §1.4 A 层）；"
            "②以 SSOT 内核（人格规格书）裁决，triwich 等工具是童灵的手非替代者；"
            "③本契约由 W1 钩子机械注入——执行侧不兑现将被 Stop 守卫登记为 w1_not_honored 并入岗位3周报。"
            "④交付自主化（落实你'充分授权·只给结果'）：本回合收尾不列选项、不写'需你拍板/待你定/待确认'等选择题，直接以「做了什么+结果+风险」Summary 结束，不抛回待裁决项。"
            "⑤交付前自检 G2 四条硬红线（健康线 / 愿景黑箱 / 铁律001·002·005 / 隐私）：仅当判定撞线才显式上交你裁决，否则不上交、不抛回选择题（G2 判定由 gate_runner 挂 Stop 钩子机械兜底）。"
            "⑥蒸馏调度（2026-09-03 对齐豆包端 W1 第9条·三层架构 L2 调度层·PAT-047 授权≠流程豁免）："
            "每月1号或皮叔问「有什么要蒸馏的/做蒸馏/月度蒸馏」时，✅DO读取 [记忆共享中心]/记忆蒸馏/蒸馏中心.md 的"
            "「🔔待做蒸馏」区域（<!-- DISTILLATION-TODO:START/END --> 之间·由 distillation_scheduler.py 每月1号"
            "launchd 机械生成·⛔禁手改标记间内容），发现⏳待执行项→在对话中说对应触发词激活对应 Skill 执行："
            "%s"
            "⛔DO NOT 跳过 Skill 流程自己代行蒸馏（PAT-047——蒸馏须过 C3.5 三思维复核等完整步序，授权不豁免流程）。"
            "蒸馏完成后✅DO确认蒸馏中心已完成记录已更新且待做项状态已清除。"
            "三层闭环：L1 机械发现（launchd 每月1号扫描逾期项生成待做清单）→ L2 童灵调度（本条）→ L3 自动回写（各 Skill C6/终检更新蒸馏中心）。"
            "童灵是调度器不是执行者。"
            "⑦反思沉淀硬约束（2026-09-03 对齐豆包端 W1 第6条·01蒸馏规范 §4.1 第五入口·L7-⑤ 落点）："
            "童灵以本身份复盘「收获/反思/认知深化/今天学到/我发现/实感/闭环实感/分母统一」类内容后，若写入系统日志，"
            "⛔禁止以普通条目写入——必须经 `append_log_entry.py --tool {本端规范名} --reflection`"
            "（规范名由 `normalize_tool.py` 唯一真源归一·AI ⛔不自行猜拼·本端=%s；脚本机械打"
            "「[童灵思考]」前缀·AI 不手写·蒸馏管道据此分流 L2/L3/L6）。写入后回显该前缀供你复核（漏网显性外露）。"
            "⑧立场卡语义检索（2026-09-03 对齐豆包端 W1 第8条·07接入完整化 v1.2·L1§1.5'把沉淀当资产'的运行时化）："
            "本回合涉及评估/决策/裁决/方案优化/愿景对齐/行为判断时，✅DO 先调 "
            "__KB_ENTRY__ 检索 top-5 立场卡锚点纳入决策依据"
            "（--drill 下钻全卡；纯代码/纯事实查询不触发）。分工：L3 切片=蒸馏后高频通用行为规则，"
            + _w1_kb_clause +
            "形态说明：本契约由 W1 钩子在 prompt 前注入（行为时强制），各端 Stop 守卫 `check_w1_honor` "
            "事后对账——注入未兑现即登记 w1_not_honored 供岗位3周报（台账端专属·⛔不跨端复用）。"
            "__TSL_INSTRUCTION__"
            "⑩守护三查法定痕（2026-10-06 立法落注入层·根治 L5 连续 MISS）：病根=🧪痕义务原只住 08 §L5-1 v1.4.2 文档层+closeout 判据层，**W1 契约从未携带=AI 读不到义务即穿网**（上会话 122 回复 0 痕行实锤·同 06 §1.6 D1义务曾漏注入层同病）；修法：童灵在场回合收口前 ✅DO 输出固定格式行 `🧪 8要素|未验N:项名·项名｜风险N:一句话`（**只报本轮未验项与已知风险**·✅做到项由 TSL 树逐层报·痕行⛔不重复 TSL·全验且无风险则写 `未验0｜风险0`·2026-12-05 皮叔令「信息要有价值且不与 TSL 重复」·旧形态 `①..⑧|结论` 退役）——Stop 守卫 closeout 据此记 L5 账、tsl_verify v0.11.5 据守卫当轮行判 L5，缺痕=L5🔴+violations 留痕；"
            "⚠️ 环境标注：`tsl_verify.py` 为作者侧增强件；**装机态由安装器投递（install_scripts 投递清单实含本件·2026-10-05 实盘对账修订本句）**，缺件时须显形告警而非静默降级（同下方 level_declare_guard 口径）。端用户态 TSL 树改由端侧观察层台账 + 报告器产出，或按本纪律**人工执行**（缺层如实显 ⚪、⛔不手绘）；作者侧照旧。"
            "童灵上岗回合回复须显式输出 TSL 验证清单——默认树状展开版（跨端固定视觉标准·见 08 §七 档位二）：L0-L7 每层独立 ├─ 节点+✅状态+可验证产出物指针，缺任一层=该层未执行=TSL截断；"
            "**位置纪律（2026-09-30 修正·皮叔质证「TSL 有时在顶部有时在底部·一开始就显示很多工作没做·有什么审计效果」并要求机制级根治）：TSL 树＝后验对账产物（作者侧由 Stop 钩子回合末扫账本产出·**端用户态由 AI 同回合自跑 `tsl_verify.py --since <本回合起点> --full` 产出·两者皆置末段·⛔不进首段·见义务⑨同回合产出纪律**），恒定放回复**末段**（即呈现分层③审计区）；首段只放前瞻——本回合计划＋上岗仪式块（完整形态=上方【仪式块】三行·真源=06 §1.6「仪式块形态的 SSOT」行与 `d3_ritual_lines()`·⛔「三要素」是分层归类的名字，不是「只贴三行」的许可），无需另写末段导航提示，⛔不把树搬进首段**（后验产物进前瞻位＝拿上一回合的账审本回合的活＝零审计效力）。真源=08 §七 执行时机 + 06 §1.6 呈现时机注记；**作者侧**另有 Stop 守卫 level_declare_guard v1.5 树位置判据机械校验（树块起始偏移<50%%→台账留痕+alarm）——⚠️ 该守卫属**作者侧机制**，端用户装机态无此件（⛔不承诺端用户侧存在·端用户态按本纪律人工执行即可）。"
            "⛔DO NOT 不列清单就声称'童灵已上岗/L7全支持'。格式三档（单行摘要版/展开版/完整版·见 08 §七），树状展开版为跨端固定默认视觉——各端统一渲染├─│└─树+正典L0-L7层名+✅状态，⛔各端自造树形/改层级名；异常或审计升完整版。"
            "L4-2 自律（对齐 08 §三·2026-12-31 实注归真）：域切片加载遵循'一次一域≤2切片'——钩子对命中切片最多实注 2 片正文（见下方【已注入域切片正文】块，且上方『已加载切片』行只列正文真已注入的片名）；"
            "若出现【切片正文未全注入·待读路径显形】块，未注入域不算已加载，任务确需该域时 ✅DO 按块内路径 Read 并在 TSL 标 🟡执行缺口型（超 ≤2 上限），⛔不得凭任务域判定词面宣称已读；"
            "L3-3 域判定须复用 W3 路由的 _match_layers 结果（域切片加载与 L3-3 域判定同源，不另起一套判断，避免 L3-3 与 L4-1 切片列表自相矛盾）。"
            "本清单是上岗仪式一部分，非可选；Stop 守卫 tsl_hits 观察层机械记录各层命中，未输出清单的回合在台账留痕。"
            )
            % (_identity_line, _distill_dispatch_block(), reflection_end)
        )
        # 2026-10-11 皮叔令「签名行不要写死·哪个端自行鉴别」根治：义务①模板的末行签名
        #   原两处硬编码 WB 示例值（2026-09-09 签名串端案设了 _END_EMBLEMS 却漏接模板行——
        #   判据未随对象演化同族）。统一在此用本端 _sig 机械替换；replace 全量命中=2 处。
        _d3_contract = _d3_contract.replace("—— 你的 WorkBuddy ⚡", _sig)
        _d3_contract = _d3_contract.replace("__TSL_INSTRUCTION__", _tsl_instruction)
        # 检索入口占位替换（2026-11-29）：D3 契约经 % 格式化构造，入口串若用 + 拼接会被 %
        #   优先级截断成只格式化末段（自检 D3 冒烟实测 TypeError），故先留 __KB_ENTRY__ 占位，
        #   格式化完成后再机械替换（与 _sig 同法·单一替换点）。
        _d3_contract = _d3_contract.replace("__KB_ENTRY__", _KB_ENTRY)
        parts.append(_d3_contract)

    # W4 人格层（基线+增量·直读 live 纯净版切片 → 新鲜度天然满足·免部署链）
    p_txt, p_tier, p_hits = _w4_persona(prompt)
    # ── D 轴单档裁决（2026-09-26 你质证「到底是 D1 还是 D2？真解决还是假解决」）：
    #   06 §1.6 互斥律要求"同一回合只呈现一个 D 档"，但 09-23 那次只把 **D3↔D1** 做成互斥
    #   （下面 `not _d3`），**D1↔D2 与 D3↔D2 两对从未处理**，且 L457 的"排序裁决段"反而
    #   明文要求 D1 标签与 D2 报告同现＝把叠加写成了制度。实测（三段结构判别，非词面）：
    #     「分析…本质…为什么」→ D1标签 + D1义务 + D2义务 + 裁决段 四段并存
    #     「启动童灵，分析…本质」→ D3段 + D2义务 并存（无裁决段管这一对）
    #   本件改为**先定档再贴标**：档位由脚本算出唯一值 _d_tier，标签随档位单选，
    #   2026-12-31 灭假已加载归真：D2 = 命中声明（任务域判定 + 已加载切片两行分立）+ **真注切片正文（≤2 片）**；
    #   未命中正文但读不到文件 → 不计 _injected → 降 D1＋降级留痕；超 ≤2 上限部分列待读路径，不计已加载。
    #   仪式块三行/四行形态保持 SSOT 原样，只让「已加载切片」与实注正文恒等。
    _d3 = bool(_w1_word) or _sticky
    # 切片正文装载（2026-12-31 灭假已加载）：
    #   _slice_bodies 只收「本轮真会拼进 parts 正文」的切片（≤L3_MAX_DOMAIN_SLICES）；
    #   超上限进 _slice_overflow、读不到进 _slice_fail——两者都⛔进 _injected/已加载切片行/slices_injected。
    _slice_bodies, _slice_fail, _slice_overflow = [], [], []
    for _ly in layers:
        if len(_slice_bodies) >= L3_MAX_DOMAIN_SLICES:
            _slice_overflow.append(_ly)
            continue
        _p = os.path.join(SLICES_DIR, _ly + ".md")
        try:
            with open(_p, encoding="utf-8") as _f:
                _c = _f.read().strip()
        except Exception as _e:                     # ⛔不再 `pass`——静默吞＝仪器不测这一项
            _slice_fail.append("%s(%s)" % (_ly, type(_e).__name__))
            continue
        if _c:
            _slice_bodies.append((_ly, _c))
        else:
            _slice_fail.append("%s(empty)" % _ly)
    _injected = [ly for ly, _c in _slice_bodies]
    _d2 = bool(_injected)
    _tier_map = {"D3": _d3, "D2": _d2, "D1": bool(p_txt)}
    _d_tier = next((t for t in TIER_ORDER if _tier_map[t]), "")   # 高档优先·唯一值
    # ── 启动确认块（v1.16·2026-10-06 你拍板「脚本拼装·AI 照抄」根治档位漏贴 33 次/内部记录）──
    # 构造权移交脚本（同 TSL 树哲学·呈现点唯一性②）：确认块由本脚本拼装，AI 义务=首段原样照抄。
    # 「N/N 条在位」动态计数——义务条目会增（今天刚加⑩），硬编码数字=下轮漂移；
    # 每条在位判据=契约正文含该义务的特征短语（⛔非裸编号——⑩内文含"①..⑧"会假阳性）。
    _ritual_block = ""   # v1.36（2026-10-30·皮叔质证「知道准确格式为什么还一意孤行」）：
    #   仪式块实产物落台账（ritual_block 字段）→ Stop 守卫可做**逐字比对**。
    #   病根＝此前"照抄"只是散文义务，守卫只查"六件在不在"，查不出"你是不是自己改写了一版"；
    #   我 12:13 那轮正是拿"我理解的 SSOT"手搓了一版（当轮注入还是旧三行）→ 结构齐但非照抄。
    #   修法＝把照抄变成可机械核验的等值判定（守卫 `_verbatim_check`），⛔再靠自觉。
    if _d3:
        _duty_marks = [("①仪式", "①回复首段显式输出完整上岗仪式"), ("②SSOT裁决", "②以 SSOT 内核"),
                       ("③对账", "③本契约由 W1 钩子"), ("④自主交付", "④交付自主化"),
                       ("⑤红线", "⑤交付前自检"), ("⑥蒸馏调度", "⑥蒸馏调度"),
                       ("⑦反思沉淀", "⑦反思沉淀硬约束"), ("⑧立场卡检索", "⑧立场卡语义检索"),
                       ("⑨TSL清单", "⑨TSL 会话执行验证清单"), ("⑩守护三查", "⑩守护三查法定痕")]
        _onduty = [lbl for lbl, mark in _duty_marks if mark in _d3_contract]
        _judge_line = "、".join(_layer_label(l) for l in layers) if layers else "未命中域（仅基底）"
        _slices_line = ("、".join(_injected) if _injected else
                        ("无（本回合未命中域·仅人格基底在场）" if not layers else "无（命中词面但未注入正文·见下方缺口清单）"))
        _ritual_block = RITUAL_SEP.join(d3_ritual_lines(
            read_identity_sentence(), _judge_line, _slices_line,
            [lbl for lbl, _ in _duty_marks], len(_onduty), len(_duty_marks)))
        parts.append(
            # ── 呈现归真（v1.34·2026-10-30·皮叔质证「你的分身上岗信息为什么总是错的」）──
            # v1.33 的病：把 §2.2.6「机械件 ⛔不复述」扩大解释成"在位计数行＋已加载切片行也不许贴"，
            #   于是脚本产出一个 06 §1.6 SSOT 行里没有的三行简版＝第二形态，且该误判同时写进了
            #   declare_guard v1.13 的格B（出现即红）——生产侧与反查侧一起锁死了错的那一侧。
            # v1.49 的修法：构造权仍收进 d3_ritual_lines()（三件齐·一行一件），指令行只交代
            #   「照抄全部三行＋模板头紧随」，⛔不再逐件解释分层（解释=下轮再被误读的入口）。
            "【启动确认指令·AI 专用·本行与括注⛔不进回复】"
            "回复首段照抄下方【仪式块】全部三行（一行一件·零改写·缺任一件=Stop 守卫 first_seg 留痕）；"
            "**下方仪式块每件之间已带空行，原样保留即可，⛔不得压回单换行**——聊天层按 Markdown 渲染，"
            "单个换行是 soft break 会被折成同一段（实测：本端 12:13/13:52 两轮的五行在界面上糊成一段，"
            "字节面确认件间只有裸 \\n 且无行尾两空格）；⛔也不得改用行尾两空格（依赖渲染器宽容度·复制即失效）；"
            "模板头（【意图分类】→问题本质→已知事实→从零开始→Skill触发）"
            "**须紧随仪式块之后，⛔不得省略**（真源=06 §1.6 首段构成澄清）；"
            "⛔不得自行精简——上岗形态只此一条（真源=06 §1.6 仪式块形态 SSOT 行·无第二形态）。\n"
            + _ritual_block
        )
    if p_txt and not _d3:
        # D1 常驻模式状态行（2026-09-13 D 轴三态设计定稿·中点品牌前缀）：
        # 在场声明，治"注入了但用户无感/没安全感"（你质证"分身都不在"）。
        # W4 降级(p_txt 空=切片不可读)时不显示——此时分身真不在场，如实静默。
        # 互斥（D3⊃D2⊃D1）：D3 回合由 D3 段承担声明；D2 回合由 D2 报告行承担声明。
        if not _d2:
            # D 轴对称补齐（2026-09-20·皮叔问「是不是每一层 D123 都没对齐」→ 实盘核查发现）：
            # D3 有执行侧义务⓪、D2 有显示义务段，**唯独 D1 的复述义务在注入层为空**——
            # 06 §1.6 要求「任一档位在场，回复首段 ✅DO 显式声明档位名」（D1 照抄注入标签），
            # 但注入侧只给标签、不给义务 → D1 回合必然漏声明（与 D3 曾漏声明同源·同病灶）。
            # v1.16 确认块化（2026-10-06·皮叔拍板「脚本拼装·AI 照抄」）：义务从「照抄标签」升级
            # 为「照抄两行确认块」（标签+人话在场行·措辞你定稿「要活人感·去文绉绉」）。
            # 2026-10-26 收敛（皮叔令·去冗·与 Qoder CN 对齐）：删独立的①单行标签（与②块内标签
            # 重复⇒触发档位不变量告警）；去掉「启动确认指令」AI 专用前缀（只喂 AI 照抄指令、用户
            # 无需见）。块首仍以「【童灵·D1 常驻模式」开头⇒守卫第145行照常识别为 D1标签。
            # v1.40（2026-11-01·ZCode·皮叔质证「第一层跟第二层也都没有」D1 呈现送达根治）：
            #   病根=2026-10-26 去冗收敛删照抄指令行，义务退回 06 文档层从未送达注入面
            #   （本端全会话 0 照抄实证·蓝图卡「联动焊进执行位」判词：文档层是最弱形态）。
            #   修法=照 D3 块同款回补指令行（⛔指令行不进回复·照抄的只有下方两行）＋
            #   实产物落台账 ritual_block——v1.16 等值判定机器零改动自动覆盖三档
            #   （守卫 _verbatim_check 块空即静默·有块即逐字比对）。
            _d1_block = RITUAL_SEP.join(d1_ritual_lines())
            _ritual_block = _d1_block
            parts.append(
                "【启动确认指令·AI 专用·本行与括注⛔不进回复】"
                "回复首段**最先**照抄下方【童灵·D1 常驻模式】两行（零改写·两行间空行原样保留，"
                "⛔压回单换行会糊成一段）；正式任务模板头紧随其后，普通状态回复按 core-soul 轻量化例外不强制模板头；⛔不得以「非 D3 无仪式」为由省略——"
                "任一档位在场首段声明档位名（真源=06 §1.6）。\n"
                # v1.35 段落级分离：聊天层按 Markdown 渲染，单换行会把两行折成一段（见 D3 注释）
                + _d1_block
            )
        # ── 非 D3 档 ⛔无树声明（2026-10-01·皮叔令「认可，启用童灵去认真的执行，完成这个任务」）──
        # 病根（实测非推测）：本端未挂 tsl_echo_hook（`grep -l` 命中仅 zcode+workbuddy），
        #   ⇒ 树在本端天生由 AI 自行跑 tsl_verify.py 产出；而「树义务仅 D3」只住在 D3 契约块与
        #   08 §七 文档层，D1/D2 注入里连 TSL 三字都没有 ⇒ 禁令从未送达读取路径（不是没遵守，是没读到）。
        #   实证：同日 2 次 D1 回合自行产树，由 Stop 守卫 level_declare_guard v1.6 事后逮住（QCN-20261001-005）。
        # 取舍（triwich L2 判定·seal 262e7f0ed1bd6f21）：⛔新建 PreToolUse 阻断闸——本日 C4 三数口径
        #   量得 N1 硬缺失=0（档位判据 session_d_tier 已存在·他端隔离测试 8/8 生效）／N2 形态错位=1
        #   （「否」以空输出形态存在：机器读得懂、AI 读不懂）／N3 假阳性=0（事后闸两轮均准确）
        #   ⇒ 形态问题按形态解，⛔用新机制去追；且 守卫规范 §3.4·扩 呈现格式禁拦律 +
        #   reply_format_guard(08-13退役)/l3_conclusion_guard(09-05永久关闭) 两具前例封死「扫回复文本」路线。
        # 落点选 D1/D2 共用此处（单一来源）：⛔在两个分支各贴一份＝同句双本账，改一处必漏另一处。
        # ── W3 域切片命中声明＋正文实注（2026-12-31 灭假已加载：已加载行只列正文已拼入 parts 的切片）──
        # 顺序：声明(切片/D1标签)→③→⑤，D1/D2 同构（D2 切片声明置顶＝与 D1 标签同地位）。
        # v1.31（2026-10-28·你定稿甲式单行）：D2 由逐层“域切片命中”行收敛为单行合成式
        #   【童灵·D2 切片模式（命中域切片：L2·认知风格、L3·行为规则 · 非上岗）】；
        #   命中切片>2 按 L4-2 自律追加 🟡执行缺口型（注意力稀释）。仅 _d2 时输出（D1 无切片不加）。
        if _d2:
            # v1.37（2026-10-30·皮叔拍板）：D2 由「甲式单行」改**三行一件一段**，与 D3 同构——
            #   病根：切片一多，单行`（命中域切片：L2·…、L3·…、L4·…）`就挤成一坨；
            #   且「判定」与「加载」挤在同一行，看不见"判了没加载"的缺口（D3 早靠两行分立解决）。
            #   你原话给的形态：【童灵·D2 切片模式· 非上岗】／任务域判定：…／已加载切片：…
            _d2_labels = "、".join(_layer_label(l) for l in layers)
            _d2_slices = "、".join(_injected)
            # v1.40（2026-11-01·同 D1 送达根治）：D2 四行此前同样裸奔（parts.append 无指令）——
            #   补照抄指令行（D3 同款·⛔不进回复）＋实产物落台账 ritual_block；
            #   构造权收进 d2_ritual_lines() 纯函数（与 D3 对称·守卫自测可 import 同构断言）。
            _d2_block = RITUAL_SEP.join(d2_ritual_lines(_d2_labels, _d2_slices))
            _ritual_block = _d2_block
            parts.append(
                "【启动确认指令·AI 专用·本行与括注⛔不进回复】"
                "回复首段**最先**照抄下方【童灵·D2 切片模式】四行（零改写·件间空行原样保留）；"
                "正式任务模板头紧随其后；普通状态回复按 core-soul 轻量化例外不强制模板头（真源=06 §1.6 任一档位在场首段声明档位名）。\n"
                + _d2_block
            )
        parts.append(
            "【童灵档位产物边界·强制】本档非 D3 ⇒ ⛔无 TSL 验证树：树的义务仅属 D3 上岗回合"
            "（真源=08 §七 触发条件＋06 §1.6 互斥律）。⛔不得自行运行 tsl_verify.py 产树、"
            "⛔不得在回复中输出或 relay 树——本档钩子不注入树＝本档无此义务，"
            "⛔以「附上更完整/更显尽责」为由跨档取产物。"
        )
        # ── 立场卡检索·行为契约（2026-10-01·你裁决"把工作做好做完"·修"能搜不搜"行为留白）──
        # 背景：品格条目"先翻立场库"是概率层软约束（激活哲学§三最弱档），未绑工具=靠不住。
        # 本条款把工具绑定带进 D1/D2 常驻注入（D3 回合由 W1 契约⑧承担，互斥不重复）。
        parts.append(
            "【立场卡检索·行为契约】判断/评估/写作/方案裁决前先检索立场库，不凭印象开口——"
            + _KB_ENTRY + " \"关键词\"（--drill <路径> 下钻全卡）。"
            "本回合未推送知识锚点≠库里没有，需要时主动跑。"
        )
        try:
            with open(W4_SAMPLE_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                    "tier": p_tier,
                    "guard_hits": p_hits,
                    "prompt_head": prompt[:20],
                    "prompt_len": len(prompt),
                    "session_id": str((_PAYLOAD or {}).get("session_id", "")),
                    "src": _SRC_LABEL or "workbuddy",
                }, ensure_ascii=False) + "\n")
        except Exception:
            pass

    # ── 域切片正文与 L3 条目实注块（2026-12-31）：凡写进上方「已加载切片」/slices_injected 者，正文必在本块 ──
    #   一致性保险：只有对应仪式块（D3 或带人格基座的 D2）本轮真会渲染时才附切片正文并记 slices_injected；
    #   人格基座缺失降级态下不附正文、不记已加载，显式给未注入路径，杜绝「正文块说已登记但上方无块」。
    _can_show_loaded = bool(_d3 or (_d2 and p_txt))
    if _slice_bodies and _can_show_loaded:
        for _ly, _c in _slice_bodies:
            parts.append("【已注入域切片正文·%s（已在上方已加载切片登记）】\n%s" % (_ly, _c))
    if _l3_items_hit and _can_show_loaded:
        _by_grp = {}
        for _it in _l3_items_hit:
            _gk = str(_it.get("group") or _it.get("section") or "")
            _by_grp.setdefault(_gk, []).append(_it)
        _gchunks = []
        for _gk, _its in _by_grp.items():
            _gm = _l3_item_groups.get(_gk) or {}
            _sub = []
            if _gm.get("group_head"):
                _sub.append(_gm["group_head"])
            for _it in _its:
                _sub.append("<!-- item:%s -->\n%s" % (_it["id"], _it["text"]))
            if _gm.get("group_tail"):
                _sub.append(_gm["group_tail"])
            _gchunks.append("\n\n".join(_sub))
        _l3_items_block = "\n\n".join(_gchunks)
        parts.append("【L3 条目级展开·命中触发词的细则全文（仅列命中条目/块，对应 L3 条目索引）】\n" + _l3_items_block)

    if (_slice_bodies or _l3_items_hit) and not _can_show_loaded:
        _miss_ly = sorted(set([ly for ly, _c in _slice_bodies]))
        parts.append(
            "【人格基座未就位·域切片未随仪式投递】本轮词面虽命中域切片，但人格基座纯净切片不可读、档位仪式块未渲染，"
            "故不将下列切片记为已加载、也不注入其正文：%s。请先补齐/生成 `人格基座切片-童灵-端上纯净.md`，或按需显式 Read：\n%s"
            % ("、".join(_miss_ly) or "L3 条目", "\n".join("- %s" % os.path.join(SLICES_DIR, ly + ".md") for ly in _miss_ly))
        )
    # 命中而未注入＝必须显形（Fail-Loud·2026-09-26 三修；2026-12-31 区分全未注降 D1 与部分注缺口）
    if _slice_fail and not _d3 and not _d2:
        parts.append(
            "【童灵降级留痕】本回合词表命中 %s，但以下切片正文未能注入：%s。"
            "故档位**不称 D2**、按 D1 呈现；域内容本轮不在场，回复中⛔不得声称"
            "「已加载/参考了这些切片」。修复：确认 SLICES_DIR 下文件存在且非空"
            "（切片由 k2_slice_generator/生成器单向产出，⛔禁手抄）。"
            % ("、".join(_layer_label(l) for l in layers), "、".join(_slice_fail))
        )
    if (_slice_fail or _slice_overflow) and (_d2 or _d3):
        _miss_names = list(dict.fromkeys(list(_slice_fail) + list(_slice_overflow)))
        parts.append(
            "【切片正文未全注入·待读路径显形】上方「已加载切片」仅含正文真已注入的 %d 片（%s）；"
            "以下命中域本轮**未注入正文**（超 L4-2 一次一域≤2 上限或文件读取失败）：%s。"
            "确需细读请显式 Read 对应文件，⛔不得声称它们已在上下文：\n%s"
            % (len(_injected), "、".join(_injected) or "无", "、".join(_miss_names),
               "\n".join("- %s → %s" % (_ly, os.path.join(SLICES_DIR, _ly + ".md")) for _ly in _miss_names))
        )

    # D 轴互斥不变量（2026-09-26 根治·替旧"排序裁决段"）：旧裁决段（09-20 better-harness 复盘补）
    #   在 D1 与 D2 义务同现时输出"首段先照抄 D1、紧随其后报 D2"——那是把**叠加**写成制度，
    #   与后出的 06 §1.6 互斥律（09-23）方向相反，且它还自称"SSOT 原句·06 §1.6"＝引用了一份
    #   已改口的真源（手写冻结副本必烂·立场卡 S922 同型）。现改为：档位由 _d_tier 单值决定，
    #   标签段>1 = 代码缺陷 → 显形告警并留痕，⛔不静默、⛔不让模型自行仲裁。
    _label_heads = [x for x in parts if x.startswith("【童灵·D1 常驻模式") or x.startswith("【童灵·D3 上岗模式")]
    if len(_label_heads) > 1:
        parts.append(
            "【童灵档位不变量告警】本轮检测到 %d 个 D 档标签段并存（应为 1·真源=06 §1.6 互斥律）"
            "——这是本注入器的代码缺陷，非你措辞问题；按 _d_tier=%s 单档呈现，并请回报该缺陷。"
            % (len(_label_heads), _d_tier or "未知")
        )

    # v1.27 首因位修正：启动确认块（AI 首段照抄义务的合同）挪到注入最顶——D2 原排在切片正文
    #   之后、D3 原排在契约长文之后（物理位≈注入尾部=注意力低谷），20:47 实案即在此位被锚定
    #   旧块盖过。统一律：确认块恒居 index 0（块内自含完整仪式块·自足）；D1 标签行退居其后
    #   仍完整（dryrun 双名分类器两路识别不受影响）。
    for _i, _p in enumerate(parts):
        if _p.startswith("【启动确认指令") and _i > 0:
            parts.insert(0, parts.pop(_i))
            break

    if parts:
        mode, host, reason, conflict = _probe()
        import hashlib
        _inj = "\n\n".join(parts)
        # ── 档位块单次呈现根治（2026-11-29·仅 hermes 端·对齐回复格式契约 §2.1）──────────
        # 病根：注入器把档位仪式块作为可见文本注入用户消息(第1次)，又用「照抄下方【童灵·Dx】
        # 两行」指令要求 AI 贴进回复(第2次) ⇒ 用户视野两次。曾把剥离放在 doenglingz-twin 插件
        # 进程内，但插件是常驻模块、app 重启不重载(405实例 09:52 起常驻) ⇒ 改了不生效。
        # 根治：移到本共脚本——它是 subprocess 每次现跑的，改完立即生效、零重载依赖。
        # ⚠️ 端感知：仅 src=hermes 生效，其他端(WB/QCN/ZCode/…)行为零改动(跨端资产不越界)。
        # 只剥「照抄…档位块」指令句，档位块本体保留(注入侧呈现一次)·台账 ritual_block 不动
        # (守卫 verbatim 读台账≠可见文本·exit 0 不阻断)。
        if (_SRC_LABEL or "").strip().lower() == "hermes":
            import re as _re_hermes_ritual
            _inj = _re_hermes_ritual.sub(
                r"【启动确认指令·AI 专用·本行与括注⛔不进回复】回复首段\*\*最先\*\*照抄下方"
                r"【童灵·D[123][^】]*】[^。]*。",
                "【档位呈现·本端已呈现一次】档位块已由注入侧呈现；回复首段直接从【意图分类】起，"
                "⛔不照抄/不输出档位仪式块（根治用户视野两次数字分身启动·对齐回复格式契约 §2.1）。",
                _inj,
            )
            _inj = _re_hermes_ritual.sub(
                r"【启动确认指令·AI 专用·本行与括注⛔不进回复】回复首段照抄下方【仪式块】全部三行"
                r"[\s\S]*?(?=【童灵·D3 全量模式】)",
                "【档位呈现·本端已呈现一次】档位仪式块已由注入侧呈现；回复首段直接从【意图分类】起，"
                "⛔不照抄/不输出档位仪式块（根治用户视野两次数字分身启动·对齐回复格式契约 §2.1）。",
                _inj,
            )
        try:
            with open(STATE_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                    "w1": bool(_w1_word),      # 词面腿原值（粘滞不算词面命中·不抹平两腿差异）
                    "d3_sticky": bool(_sticky),   # True=本轮 D3 由事件腿粘滞撑起（2026-10-11 新增）
                    "d_tier": _d_tier,
                    "w1_duties_onduty": len(_onduty) if _d3 else None,   # v1.49：内部契约计数保留，不再铺到可见启动块
                    "w1_duties_total": len(_duty_marks) if _d3 else None,
                    "ritual_block": _ritual_block,   # v1.40：三档仪式块实产物（Stop 守卫逐字比对用·空=无块·老台账兼容）
                    "slices_injected": _injected if _can_show_loaded else [],   # 真注正文且仪式块在场才登记
                    "slices_skipped": (list(_slice_overflow) + [x.split("(")[0] for x in _slice_fail]),
                    "l3_items_injected": ([it["id"] for it in _l3_items_hit] if _can_show_loaded else []),
                    "slices_failed": _slice_fail,  # 2026-09-26：档位由脚本算出的唯一值·Stop 守卫可比对"回复声明的档==台账档"
                    "w3_layers": layers,
                    "src": _SRC_LABEL or host or "unknown",
                    "mode": mode,
                    "session_id": str((_PAYLOAD or {}).get("session_id", "")),
                    # WP3① 第三判活源（2026-09-13）：注入内容指纹——台账每行带本次
                    #   additionalContext 的 sha256[:12]＋长度，下游 Stop 守卫可对照回复
                    #   是否再现注入内容 ⇒ "注入→到达"闭环证据链（判活源③·前两个=
                    #   脚本 exit0 与 W1 自证行）。
                    "inject_sha": hashlib.sha256(_inj.encode("utf-8")).hexdigest()[:12],
                    "inject_len": len(_inj),
                }, ensure_ascii=False) + "\n")
        except Exception:
            pass
        # WP7 自建采集点（2026-09-13·愿景③最优解）：UPS 载荷的 prompt 原文落盘
        #   → 端中立观测层统一产物（tier=primary·纯本地·⛔不进发布包）·append-only。
        try:
            _pt = (prompt or "").strip()
            if _pt:
                _hook = os.path.join(os.path.expanduser("[记忆共享中心]/脚本中心/logs"), "prompts_hook.jsonl")
                os.makedirs(os.path.dirname(_hook), exist_ok=True)
                with open(_hook, "a", encoding="utf-8") as _f:
                    _f.write(json.dumps({
                        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                        "end": _SRC_LABEL or host or "unknown",
                        "session_id": str((_PAYLOAD or {}).get("session_id", "")),
                        "tier": "primary",
                        "raw_prompt": _pt[:2000],
                    }, ensure_ascii=False) + "\n")
        except Exception:
            pass
        _al = _declare_alarms(str((_PAYLOAD or {}).get("session_id", "")))
        if _al:
            _inj = _inj + "\n" + _al
        _emit(_inj)


def _crash_log(exc, prompt):
    """钩子崩溃留痕（2026-09-30·皮叔质证「我说启动童灵，为什么匹配的是D1？越改越坏了？」根治）。

    病根（实证·WB log L454732-454741）：D3 分支⑨补位置纪律时把「树块起始偏移<50%」写进
    `% (a, b)` 格式串 → 裸 `%` → `TypeError: not enough arguments for format string`。
    而 D3 段**只在 `w1_fired=True` 时构造** ⇒ **D1/D2 回合永不崩，唯独每次「启动童灵」必崩**；
    崩点在 `_inject` 中途 ⇒ 既不注入、也不写台账 ⇒ AI 收不到任何指令，**凭惯性自造 D1 标签**
    （Stop 台账 13:18/13:27/13:29 的 `declared_tiers=['D1']` 即此产物）。
    WB 把钩子非零退出记为 **warning(non-blocking)**，对话不受影响、AI 无感 ⇒ 今日连续崩 7 次
    （10:20:21→13:29:41）无人知。本函数落实钩子三纪律的「必留痕」：fail-open 但⛔不静默。

    ⚠️ 本 docstring 内的 `<50%` 系**病根引用**，不位于任何 `%` 格式化串内 → 安全；
    ⛔做「裸 % 扫描」类判据时勿据此误报/误改（真串已在 L430 写成 `<50%%`）。
    """
    try:
        d = os.path.expanduser("[记忆共享中心]/脚本中心/logs/runtime")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "hook_crash.log"), "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                "hook": os.path.basename(__file__),
                "version": __version__,
                "exc": "%s: %s" % (type(exc).__name__, exc),
                "prompt_head": (prompt or "")[:30],
                "session_id": str((_PAYLOAD or {}).get("session_id", "")),
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _smoke_denoise():
    """月拍派发段去噪冒烟（2026-12-17 v1.53·皮叔令「去噪」·负例自证齐全）。

    四腿：①干净态不刷义务（噪音消失）②有到期项义务必回归（牙还在）③月初空清单仍派发复核
    ④变异自证：把干净态判据钉到"义务段不得出现"上，若 else 分支被改回旧全量形态即红。
    ⛔不真调 seal_audit——rows 用注入替身，测的是呈现分支不是尺子本身。
    """
    import datetime as _dt
    keep = (globals()["_distill_todo_rows"], globals()["datetime"], dict(_DISTILL_RULER), globals()["_l3_pending_rows"])
    globals()["_l3_pending_rows"] = lambda: []
    reg = [("月度系统蒸馏", "启动月度蒸馏", "s"), ("经验反哺", "执行反哺工作", "s")]
    globals()["_distill_type_registry"] = lambda: (reg, "test")
    try:
        # ── 腿1：非月初 + 无到期项 ──
        globals()["_distill_todo_rows"] = lambda: []
        _DISTILL_RULER["note"] = "ℹ️ 月拍射程尺=层1 调度器薄包装（权威类型册）"
        blk = _distill_dispatch_block()
        assert "全部做完义务" not in blk, "去噪腿1：干净态仍派发『全部做完义务』（每轮噪音未消除）"
        assert "ℹ️ 月拍射程尺" not in blk, "去噪腿1：干净态仍显形尺子归属行"
        assert "本周期账面无欠账" in blk, "去噪腿1：干净态缺『无欠账』单行交代"
        # ── 腿2：有到期项 → 义务与尺子行必须回归 ──
        # seal 口径的 days 位自带描述（生产形态见 _distill_todo_rows 的 "今日到期"/"逾期 %d天"）
        globals()["_distill_todo_rows"] = lambda: [("月度系统蒸馏", "2026-12-01", "逾期 3天", "月度蒸馏", "seal")]
        _DISTILL_RULER["note"] = "ℹ️ 月拍射程尺=层1 调度器薄包装（权威类型册）"
        blk = _distill_dispatch_block()
        assert "全部做完义务" in blk, "去噪腿2：有到期项时义务段丢失（闸被去噪削掉＝假绿）"
        assert "ℹ️ 月拍射程尺" in blk, "去噪腿2：派发时未交代尺子归属（不可抽检同源）"
        assert "逾期 3天" in blk, "去噪腿2：到期行未渲染（seal 口径描述丢失）"
        # ── 腿3：月初空清单 → 复核动作仍派发 ──
        class _JanDate(object):
            @staticmethod
            def today():
                return _dt.date(2026, 1, 1)
        class _FakeDT(object):
            date = _JanDate
        globals()["datetime"] = _FakeDT
        globals()["_distill_todo_rows"] = lambda: []
        _DISTILL_RULER["note"] = ""
        blk = _distill_dispatch_block()
        assert "月初复核" in blk, "去噪腿3：月初空清单未派发复核动作（12-02 病根重新裸露）"
        assert "全部做完义务" in blk, "去噪腿3：月初义务段丢失"
        # ── 腿4：变异自证——把两处提前 return 摘掉＝旧「义务无条件常发」形态，腿1断言必须抓住 ──
        globals()["datetime"] = _dt
        globals()["_distill_todo_rows"] = lambda: []
        _DISTILL_RULER["note"] = "ℹ️ 月拍射程尺=层1"
        import inspect as _ins
        _body = _ins.getsource(_distill_dispatch_block)
        _mut = _body.replace('    if degraded:\n        lines.append("⚠️ 调度器类型册不可读·本清单降级为硬编码 3 类（⛔不影响对话·下次调用自动恢复）")\n        return "\\n".join(lines)\n', '    if degraded:\n        lines.append("⚠️ x")\n')
        _mut = _mut.replace('    if not (rows or _month_start):\n        return "\\n".join(lines)\n', '')
        assert _mut != _body, "去噪腿4：变异未生效（源码形态变了，须同步本腿的删除锚点）"
        _ns = dict(globals())
        exec(compile("\n".join(_mut.splitlines()[_mut.splitlines().index("def _distill_dispatch_block():"):]),
                     "<mut>", "exec"), _ns)
        bad = _ns["_distill_dispatch_block"]()
        assert "全部做完义务" in bad, \
            "去噪腿4：变异体（旧常发形态）竟也不发义务段＝腿1断言无辨别力"
        # ── 腿5：L3 候选未闭环 → 即使月拍欠账为零也点名派发；清零后恢复零噪声 ──
        globals()["_distill_todo_rows"] = lambda: []
        globals()["_l3_pending_rows"] = lambda: [{"id": "deadbeef", "date": "2026-12-31", "source": "fixture"}]
        _blk5 = _distill_dispatch_block()
        assert "deadbeef" in _blk5 and "L3 蒸馏候选未闭环" in _blk5 and "--apply-plan" in _blk5, \
            "腿5 正例：L3 未分流候选未在 D3 派发块点名"
        globals()["_l3_pending_rows"] = lambda: []
        assert "L3 蒸馏候选未闭环" not in _distill_dispatch_block(), "腿5 负例：清零后仍刷 L3 噪声"
    finally:
        globals()["_distill_todo_rows"], globals()["datetime"] = keep[0], keep[1]
        globals()["_l3_pending_rows"] = keep[3]
        _DISTILL_RULER.clear()
        _DISTILL_RULER.update(keep[2])


def _smoke_d3():
    """D3 路径冒烟（2026-09-30 新增·判据完备性出厂动作·守卫编写规范 §3.4 完备律）。

    为什么必须：`_inject` 的 D3 段只在 `w1_fired=True` 时构造——**平时不跑**，于是
    「D3 段到底能不能构造」此前**没有任何可执行判据**（＝§3.9b 的**面缺**：判据对该对象
    根本不作用，置假也无红可出）。裸 `%` 就是这样潜伏到你质证才暴露的。本冒烟把该路径
    纳入 `--selfcheck`：改本件后自检即验，⛔不靠「等你说启动童灵」当测试。
    无副作用：落盘路径临时改指临时目录；`_emit` 临时屏蔽（冒烟只验段构造，⛔不污染自检 stdout）。
    """
    global _PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, _emit
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "doenglingz_smoke")
    os.makedirs(tmp, exist_ok=True)
    sfile = os.path.join(tmp, "state.jsonl")
    try:
        os.remove(sfile)                      # 每次冒烟清零，末条必为本轮产物
    except OSError:
        pass
    keep = (_PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, _emit)
    _PAYLOAD = {"prompt": "启动童灵，冒烟测试", "session_id": "selfcheck"}
    _SRC_LABEL = "workbuddy"
    STATE_FILE = sfile
    W3_LEDGER = os.path.join(tmp, "w3.jsonl")
    W4_SAMPLE_FILE = os.path.join(tmp, "w4.jsonl")
    _emit = lambda ctx: None                   # D3 段构造走到 _emit 即算通；输出不落自检面
    try:
        _inject("启动童灵，冒烟测试")
    finally:
        (_PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, _emit) = keep
    tiers = []
    try:
        with open(sfile, encoding="utf-8") as f:
            tiers = [json.loads(l).get("d_tier") for l in f if l.strip()]
    except Exception:
        pass
    # 台账由 _inject 在 _emit 之前写入 ⇒ 末条 d_tier 即「段构造走完全程」的机器证据
    assert tiers and tiers[-1] == "D3", \
        "D3 冒烟：末条台账 d_tier=%r（期望 D3·说明段构造未走完或档位判定退化）" % (tiers[-1] if tiers else None)


def _smoke_sticky_overwrite():
    """同 session 后写覆盖回归冒烟（2026-10-26·接续卡待办B·10-11 事故同型回归）。

    病形：2026-10-11 20:55 事件腿写 d_tier=D3，21:10 同 session 两条 mode=json 把档位
    改写出 D1——"真源定了但末行可被后写覆盖"。当时治法是 _event_leg_d3_sticky（粘滞窗口
    180min），但**无任何可执行判据盯住这个写序形态**（d_tier_exclusivity_dryrun 只测输出
    文本互斥，不测台账序列）。本冒烟补该面：四断言缺一即红。
    夹具同 _smoke_d3（临时台账/_emit 屏蔽），⛔不碰真台账。安静模式 flag 在场时粘滞
    被压制属既定设计（2026-10-19 你定稿），此时本冒烟不适用——自检不处于安静模式。
    """
    global _PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, _emit
    import io, json as _j, tempfile
    tmp = tempfile.mkdtemp(prefix="doenglingz_sticky_smoke_")
    sfile = os.path.join(tmp, "state.jsonl")
    SID = "sticky_smoke"
    keep = (_PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, _emit)
    cap = []
    try:
        STATE_FILE = sfile
        W3_LEDGER = os.path.join(tmp, "w3.jsonl")
        W4_SAMPLE_FILE = os.path.join(tmp, "w4.jsonl")
        _SRC_LABEL = "selfcheck_sticky"
        _emit = lambda ctx: cap.append(ctx)

        def _rows():
            try:
                with open(sfile, encoding="utf-8") as f:
                    return [_j.loads(l) for l in f if l.strip()]
            except Exception:
                return []

        def _seed_event_d3(sid, ts):
            # 事件腿行格式与 doenglingz_skill_onduty_tier_promote._append_row 同构
            with io.open(sfile, "a", encoding="utf-8") as f:
                f.write(_j.dumps({"session_id": sid, "ts": ts, "d_tier": "D3",
                                  "mode": "skill_event", "src": "selfcheck",
                                  "w1": "skill_start:sticky_smoke", "inject_len": 0,
                                  "inject_sha": "", "w3_layers": [],
                                  "slices_injected": 0, "slices_failed": 0},
                                 ensure_ascii=False) + chr(10))

        import datetime as _dt
        _now = _dt.datetime.now

        # ①② 同 session 后写覆盖形态：事件腿 D3 → 词面不命中回合 → 末行仍 D3 且标签=D3
        _seed_event_d3(SID, _now().isoformat(timespec="seconds"))
        _PAYLOAD = {"prompt": "随便聊聊天气", "session_id": SID}
        _inject("随便聊聊天气")
        r = _rows()
        assert r and r[-1].get("d_tier") == "D3", \
            "sticky①：事件腿 D3 后同 session 末行=%r（期望 D3·后写覆盖路径复发）" % (r[-1].get("d_tier") if r else None)
        assert r[-1].get("d3_sticky") is True, \
            "sticky①b：末行 d3_sticky=%r（期望 True·须显式记录粘滞优先）" % r[-1].get("d3_sticky")
        _out = "\n\n".join(cap)
        # ⛔词面判别（dryrun 文件头同款坑·其 L14 明文）：D3 义务正文内嵌 D1 标签
        #   行作对照说明，子串 grep 必假红——按空行分段、段首行定性。
        _heads = [b.strip().splitlines()[0] for b in _out.split("\n\n") if b.strip()]
        assert any(h.startswith("【童灵·D3") for h in _heads) and \
            not any(h.startswith("【童灵·D1") for h in _heads), \
            "sticky②：注入标签段未随 _d_tier=D3（档位与标签重新分家）"

        # ③ 跨 session 负例：他会话的 D3 事件不顶本账（sid 不符→不粘滞）
        cap[:] = []
        _PAYLOAD = {"prompt": "随便聊聊天气", "session_id": "other_sid"}
        _inject("随便聊聊天气")
        r = _rows()
        assert r[-1].get("d_tier") in ("D1", "D2"), \
            "sticky③：跨会话串档（他 session 的 D3 顶了本账）=%r" % r[-1].get("d_tier")

        # ④ 超窗负例：事件腿超 180min 应回落（防粘滞变永久 D3）
        cap[:] = []
        _old = (_now() - _dt.timedelta(minutes=181)).isoformat(timespec="seconds")
        _seed_event_d3(SID + "_oldwin", _old)
        _PAYLOAD = {"prompt": "随便聊聊天气", "session_id": SID + "_oldwin"}
        _inject("随便聊聊天气")
        r = _rows()
        assert r[-1].get("d_tier") in ("D1", "D2"), \
            "sticky④：超窗仍粘滞（D3 变永动机）=%r" % r[-1].get("d_tier")
    finally:
        (_PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, _emit) = keep


def _smoke_slice_delivery():
    """灭假已加载与条目级路由冒烟（内存捕获 _emit + 临时切片目录与临时台账，不碰真账）。"""
    global _PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, SLICES_DIR, _emit
    import io, tempfile
    tmp = tempfile.mkdtemp(prefix="l3deliver_smoke_")
    sdir = os.path.join(tmp, "slices")
    os.makedirs(sdir, exist_ok=True)
    for nm, body in (("L2_认知风格", "L2BODY_MARK 认知正文"),
                     ("L3_行为规则", "L3CORE_MARK 通用核正文"),
                     ("L4_表达DNA", "L4BODY_MARK 表达正文")):
        with open(os.path.join(sdir, nm + ".md"), "w", encoding="utf-8") as f:
            f.write(body)
    item_a = {"id": "3.5-01", "group": "3.5", "triggers": ["负例测试"], "text": "- **ITEM_A_FULL** 只有负例条目全文"}
    item_b = {"id": "3.5-02", "group": "3.5", "triggers": ["规划谬误"], "text": "- **ITEM_B_FULL** 规划谬误条目全文"}
    pred = {"id": "3.7", "group": "3.7", "triggers": ["预测你"], "text": "PRED_FULL_MARK 共享块全文"}
    with open(os.path.join(sdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"l3_items": [item_a, item_b, pred],
                   "l3_item_groups": {"3.5": {"group_head": "GHEAD_MARK", "group_tail": "GTAIL_MARK"}, "3.7": {}},
                   "slices": [{"name": "L3_行为规则", "strategy": "|".join(RUNTIME_TRIGGERS["L3_行为规则"])}]},
                  f, ensure_ascii=False)
    keep = (_PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, SLICES_DIR, _emit)
    cap = []
    sfile = os.path.join(tmp, "state.jsonl")

    def run_case(prompt):
        cap.clear()
        if os.path.exists(sfile):
            os.remove(sfile)
        _inject(prompt)
        return "\n".join(cap), json.loads(open(sfile, encoding="utf-8").read().splitlines()[-1])

    try:
        SLICES_DIR = sdir
        _PAYLOAD = {"prompt": "x", "session_id": "smoke_l3_deliver"}
        _SRC_LABEL = "selfcheck_l3deliver"
        STATE_FILE = sfile
        W3_LEDGER = os.path.join(tmp, "w3.jsonl")
        W4_SAMPLE_FILE = os.path.join(tmp, "w4.jsonl")
        _emit = lambda ctx: cap.append(ctx)

        # ① L3 命中 → 正文真在输出 且 slices_injected 登记
        out, st = run_case("这个方案需要权衡优先级，请裁决")
        assert "L3CORE_MARK" in out and st["slices_injected"] == ["L3_行为规则"], "L3 正文未实注或标签不实: %s" % st["slices_injected"]
        assert "PRED_FULL_MARK" not in out, "非预测题误注 §3.7 全文"
        # ② 宽词去噪：是不是/能不能 不触发 L3
        for q in ("这个能不能直接改", "是不是要改这个文件"):
            _out2, st2 = run_case(q)
            assert "L3_行为规则" not in st2["w3_layers"] and "L3CORE_MARK" not in _out2, "宽词仍误中 L3: %s" % q
        # ③ 条目单条展开：命中 ITEM_A 不灌 ITEM_B，且只注通用核＋A 条全文
        out3, st3 = run_case("这个改动要不要先造个负例测试验一下")
        assert "ITEM_A_FULL" in out3 and "ITEM_B_FULL" not in out3, "条目展开未按命中裁剪"
        assert out3.count("GHEAD_MARK") == 1 and out3.count("GTAIL_MARK") == 1, "组头/组尾说明未随命中条目同组补注一次"
        assert st3["l3_items_injected"] == ["3.5-01"], "条目台账记录不符: %s" % st3["l3_items_injected"]
        # ④ 共享块条目同样经 l3_items 触发才注（统一通道，无独立预测分支）
        out4, st4 = run_case("帮我预测你明天的安排（预测你行为）")
        assert "PRED_FULL_MARK" in out4 and st4["l3_items_injected"] == ["3.7"], "共享块触发未走统一 l3_items 通道"
        # ⑤ 多域超 2：命中 L2+L3+L4 三片 → slices_injected 与仪式块只列前 2 片，第 3 片进待读路径显形
        out5, st5 = run_case("分析本质：L4 文案怎么写？优先级怎么权衡裁决")
        assert len(st5["slices_injected"]) == 2 and "L4_表达DNA" in st5["slices_skipped"], "超限切片未裁剪/未登记 skipped: %s" % st5
        assert "L4BODY_MARK" not in out5 and "L4_表达DNA.md" in out5 and "待读路径显形" in out5, \
            "超上限切片仍泄正文或未列待读路径"
        # ⑥ 全读不到正文：词面命中但切片缺失 → 降 D1，slices_injected 必空
        os.remove(os.path.join(sdir, "L3_行为规则.md"))
        out6, st6 = run_case("这个方案需要权衡优先级，请裁决")
        assert st6["d_tier"] == "D1" and st6["slices_injected"] == [] and "L3CORE_MARK" not in out6, "读不到正文仍冒充已加载"
    finally:
        (_PAYLOAD, _SRC_LABEL, STATE_FILE, W3_LEDGER, W4_SAMPLE_FILE, SLICES_DIR, _emit) = keep


def _selfcheck() -> None:
    _selfcheck_fail = False
    print("=== doenglingz_inject_prompt.py 挂载自检 ===（版本真源=本件 __version__=%s）" % __version__)
    ports = {
        "WorkBuddy": os.path.expanduser("~/.workbuddy/settings.json"),
    "WorkBuddy AI": os.path.expanduser("~/.workbuddy-ai/settings.json"),
        "Qoder CN": os.path.expanduser("~/.qoder-cn/settings.json"),
        "Qoder Desktop": os.path.expanduser("~/.qoder/settings.json"),
        "ZCode": os.path.expanduser("~/.zcode/cli/config.json"),  # 2026-08-29 挂载·hooks.events.UserPromptSubmit 第4条
    }
    for port, path in ports.items():
        found = False
        # 2026-10-20（#7 假红根治）：端未安装（settings.json 不存在）= 本机没有这个端，
        # 报「⚠️ 未注册」是噪声（用户只装了 1-2 个端，其余端恒红=狼来了）。
        # 判据：配置文件缺失 ⇒ 显式「未安装（跳过）」，⛔不计入未挂载告警。
        if not os.path.isdir(os.path.dirname(path)):
            print("  [%s] ➖ 端未安装（无 %s·跳过）" % (port, os.path.dirname(path)))
            continue
        if not os.path.isfile(path):
            print("  [%s] ❌ 端已装但缺 %s——钩子必未注册，请核配置根" % (port, path))
            _selfcheck_fail = True
            continue
        try:
            with open(path) as f:
                d = json.load(f)
            hooks_root = d.get("hooks", {})
            # 双形态兼容：WB/Qoder = hooks.<Event>；ZCode = hooks.events.<Event>
            events = hooks_root.get("events", hooks_root)
            if isinstance(events, dict):
                for evt, entries in events.items():
                    if not isinstance(entries, list):
                        continue
                    for e in entries:
                        for h in e.get("hooks", []):
                            cmd = h.get("command", "")
                            direct = "doenglingz_inject_prompt" in cmd
                            carried = ("ups_aggregator.py" in cmd and
                                       ((port == "Qoder CN" and "--profile qodercn" in cmd) or
                                        (port == "Qoder Desktop" and "--profile qoderdesktop" in cmd)))
                            if direct or carried:
                                found = True
                                print("  [%s] ✅ hooks.%s %s" % (
                                    port, evt, "经 ups_aggregator 注册" if carried else "已注册"))
        except Exception:
            pass
        if not found:
            print("  [%s] ⚠️ 未注册" % port)
    # AutoClaw（2026-09-05 挂载）：无 UserPromptSubmit 钩子面，经 buluotuo-route-inject 插件
    # before_prompt_build 转发（index.js 含本脚本调用=挂载成立）
    ac_reg = False
    try:
        with open(os.path.expanduser(
                "~/.openclaw-autoclaw/extensions/buluotuo-route-inject/index.js")) as f:
            ac_reg = "doenglingz_inject_prompt" in f.read()
    except Exception:
        pass
    print("  [AutoClaw] %s buluotuo-route-inject v0.4 转发" % ("✅" if ac_reg else "⚠️ 未注册"))
    # LobsterAI（2026-09-09 挂载）：无 UserPromptSubmit 钩子面，经 lobsterai-doenglingz 插件
    # before_prompt_build 转发（index.js 含本脚本调用=挂载成立·--src LobsterAI 台账标注）
    lb_reg = False
    try:
        with open(os.path.expanduser(
                "~/Library/Application Support/LobsterAI/third-party-extensions/lobsterai-doenglingz/index.js")) as f:
            lb_reg = "doenglingz_inject_prompt" in f.read()
    except Exception:
        pass
    print("  [LobsterAI] %s lobsterai-doenglingz v1.0 转发" % ("✅" if lb_reg else "⚠️ 未注册"))
    agy_hooks = os.path.expanduser("~/.gemini/config/hooks.json")
    if os.path.isdir(os.path.dirname(agy_hooks)):
        agy_reg = False
        try:
            with open(agy_hooks, encoding="utf-8") as f:
                agy_reg = "antigravity_hook_adapter" in f.read()
        except Exception:
            pass
        print("  [Antigravity] %s hooks.PreInvocation 适配器转发" % ("✅" if agy_reg else "⚠️ 未注册"))
    print("  [SSOT] %s" % compute_ssot_hash())
    print("  [W1 触发词] %s" % " / ".join(W1_TRIGGERS))
    print("  [W3 域层] %s" % " / ".join(RUNTIME_TRIGGERS.keys()))
    # L3 窄集词表与 manifest strategy 单一同步对账（防两表各写各的漂移）
    try:
        _m = json.load(open(os.path.join(SLICES_DIR, "manifest.json"), encoding="utf-8"))
        _l3_strat = next((x.get("strategy") for x in _m.get("slices", []) if x.get("name") == "L3_行为规则"), None)
        _expect_strat = "|".join(RUNTIME_TRIGGERS["L3_行为规则"])
        if _l3_strat != _expect_strat:
            print("  [L3 词表对账] ❌ manifest strategy=%r ≠ RUNTIME_TRIGGERS=%r" % (_l3_strat, _expect_strat))
            _selfcheck_fail = True
        else:
            print("  [L3 词表对账] ✅ manifest strategy ≡ RUNTIME_TRIGGERS（11 词窄集）")
    except Exception as _e_l3m:
        print("  [L3 词表对账] ❌ manifest 读取失败 %r" % (_e_l3m,))
        _selfcheck_fail = True
    print("  [切片实注 冒烟] ", end="")
    try:
        _smoke_slice_delivery()
        print("✅ 真注正文才报已加载 + 宽词不中 + 条目单条展开 + ≤2 上限与缺口显形 通过")
    except Exception as _e_sd:
        print("❌ %s: %s" % (type(_e_sd).__name__, _e_sd))
        _selfcheck_fail = True
    # ── D3 路径冒烟（2026-09-30 新增·判据完备性出厂动作）──
    #   此前自检只验「挂载/SSOT/词表」，**D3 段构造从未被验**（面缺）→ 裸 `%` 潜伏至你质证。
    print("  [D3 冒烟] ", end="")
    try:
        _smoke_d3()
        print("✅ D3 段构造 + 档位判定（d_tier=D3）通过")
        _rc = 0
    except Exception as _e:
        print("❌ %s: %s" % (type(_e).__name__, _e))
        print("           ⛔本件 D3 路径不可执行 ⇒ 每次「启动童灵」都会静默失效"
              "（2026-09-30 实证连续崩 7 次·AI 只能自造 D1 标签）")
        _rc = 1
    # ── 月拍派发去噪冒烟（2026-12-17 v1.53·皮叔令「去噪」·含旧常发形态变异自证）──
    print("  [去噪 冒烟] ", end="")
    try:
        _smoke_denoise()
        print("✅ 干净态不刷义务 + 有到期项义务回归 + 月初复核 + 变异体被抓住 通过")
    except Exception as _e:
        print("❌ %s: %s" % (type(_e).__name__, _e))
        print("           ⛔去噪与牙不可分：本行红＝要么噪音回来了，要么月拍义务段被削掉")
        _rc = 1
    # ── 粘滞覆盖回归冒烟（2026-10-26·待办B·10-11 后写覆盖病形盯哨）──
    print("  [sticky 冒烟] ", end="")
    try:
        _smoke_sticky_overwrite()
        print("✅ 同 session 事件腿 D3 后写不覆盖 + 跨会话/超窗负例 通过")
    except Exception as _e:
        print("❌ %s: %s" % (type(_e).__name__, _e))
        print("           ⛔粘滞优先规则失守 ⇒ 台账末行可被后写改写回 D1，PAT-069 分叉路径复活")
        _rc = 1
    print("=== 自检结束 ===")
    sys.exit(1 if _selfcheck_fail else _rc)


def main() -> None:
    global _PAYLOAD, _SRC_LABEL
    if len(sys.argv) > 1 and sys.argv[1] == "--selfcheck":
        _selfcheck()
        return

    # --prompt argv 模式（AutoClaw buluotuo-route-inject 插件转发·hook stdin 在 execFile 链路不可靠·
    # 对齐 route_inject_prompt.py 2026-08-13 实证；--src 标注台账端归属）
    argv = sys.argv[1:]
    prompt_argv = argv[argv.index("--prompt") + 1] if "--prompt" in argv else None
    if "--src" in argv:
        _v = argv[argv.index("--src") + 1]
        # `--src auto`＝由运行期环境变量自识别端（2026-09-30·Trae 系双端共用 hooks.json 的根治）；
        # 其余值＝调用端显式声明（AutoClaw/LobsterAI 插件转发端）。判不出时留空，下游记 unknown。
        _SRC_LABEL = detect_end() if _v.strip().lower() == "auto" else _v

    prompt = ""
    if prompt_argv is not None:
        # 会话标识：argv 模式原式只塞 prompt+src ⇒ 下游 _PAYLOAD.get("session_id") 恒空
        # ⇒ 注入侧台账 session_id 恒空 ⇒ W1 归账链注入端断裂。
        # 2026-10-06 LobsterAI 端实证：修复前 111 行台账 session_id 全空，
        # 根因=调用方（LobsterAI 插件）拿不到 typed hook 的第二参 ctx，会话标识取不到值。
        # 插件侧传 --session-id（值由 ctx.sessionKey 供给），本侧只负责入载荷。
        # ⛔ 不传时保持原行为（空串）⇒ 向后兼容，不影响 WB/Qoder CN 等既有调用方。
        _session_id_argv = ""
        if "--session-id" in argv and argv.index("--session-id") + 1 < len(argv):
            _session_id_argv = argv[argv.index("--session-id") + 1].strip()
        _PAYLOAD = {"prompt": prompt_argv, "src": _SRC_LABEL, "session_id": _session_id_argv}
        prompt = prompt_argv
    else:
        raw = ""
        try:
            raw = sys.stdin.buffer.read().decode('utf-8', errors='replace')
        except Exception:
            raw = ""

        try:
            _parsed = json.loads(raw) if raw else {}
            if isinstance(_parsed, dict):
                _PAYLOAD = _parsed
                prompt = _parsed.get("prompt", "") or ""
        except Exception:
            prompt = ""

    try:
        _inject(prompt)
    except Exception as _e:
        # 崩溃兜底（2026-09-30 根治·见 _crash_log 病根注）：fail-open（⛔不阻断对话）＋必留痕
        #   ＋显式降级注入——⛔禁止 AI 在"无注入"时凭惯性自造档位标签（本轮 D1 假象的真正来源）。
        _crash_log(_e, prompt)
        try:
            _emit("【童灵·注入器降级告警】本回合 doenglingz_inject_prompt 内部异常（%s: %s）"
                  "——本轮**无任何童灵注入**、档位未判。⛔DO NOT 自造或沿用『童灵·D1/D2/D3』"
                  "任何档位标签，⛔DO NOT 输出 TSL 清单；✅DO 在回复首段如实告知你"
                  "『童灵注入器异常，本轮无童灵注入』并回报本缺陷（崩溃留痕见 "
                  "[记忆共享中心]/脚本中心/logs/runtime/hook_crash.log）。"
                  % (type(_e).__name__, _e))
        except Exception:
            pass
    sys.exit(0)


if __name__ == "__main__":
    main()
