"""P2 路由原型 v3：引号块 + 无引号列表触发词提取(高置信) + 语义标签散列匹配(兜底)
v1.4.1 (2026-08-16 · Phase 0 施工)：
  ① 负例泄漏修复：否定语境「X不触发（如"分析代码"…）」内引号负例不再进 trig（三明智 L3 复评实证）
  ② 引号残留清理：提取 token 去除首尾残留引号（'"三明治'/'主要矛盾"' 历史残留）
  ③ 匹配面过滤：系统消息/子代理消息直拒 + 本地绝对路径成分剥离（事故机制链：路径"待评估文案"→"评估"误命中）
v3.0.0 (2026-08-24 · 根治)：
  根因：原 route() 仅做引号短语「紧挨子串匹配」，自然语言把触发词拆开（"写一个关于实践论的文案"）
        导致 scriyore 的"写文案"短语无法命中 → 返回 []。属设计层缺陷非个案。
  根治：新增 semantic_tags() 从触发短语拆出核心名词标签（"写文案"→"文案"、"口播稿"→"口播"），
        hit() 高置信短语通道未命中时，降级走语义标签散列通道（散字即命中），消除自然语言离散结构盲区。
        对齐《知识库设计通用规范》原则3·确定性触发：机制兜底替代 AI 凭记忆兜底。
v3.1.0 (2026-10-18 · 实体管理域闸)：
  根因：宽词宾语域闸只治工程施工对象，真机病例「《毛泽东书信选集》也有重复的呀…
        评估哪个是最好的，就留一个」宾语是**具体实体**（书目×留一个），对象/动作
        两词表均不在场 ⇒ 「评估」独木命中放行 triwich（QCN-20261018-001）。
  根治：新增平行闸 _entity_mgmt_veto，三条件结构同既有闸（全宽词×实体宾语×管理动作，
  复用④日记豁免/⑤自家触发面豁免），⛔不动 _broad_object_veto 老逻辑（零回归）。
v3.2.0 (2026-10-29 · 命令式前缀通道)：
  病：clock-loop description 明写「以 "循环"/"loop" 加空格开头」，规则在 SKILL.md，
      但引擎只做大小写敏感子串匹配 ⇒ 你打 "Loop"/"LOOP" 漏命中（实测 loop✅ Loop❌ LOOP❌），
      表现为「路由不知道我的意图」，实为大小写实现缺陷而非规则缺失。
  根治：_PREFIX_COMMANDS 登记表 + _prefix_command_hit()，句首前缀+分隔符+re.I。
      ⛔ 不走全局 text.lower()——实测把通用词 "Skill" 归一后 find-skills/skill-creator/
      skill-forge 在每句含"Skill"的话里全部误触发（60 条真实语料污染 10 条 = 17%）。
  验证：目标用例 4 变体全绿 + 负例 3 条不误触（三明治的文件在哪/Looping/循环播放）+
      60 条真实语料 diff=1（仅目标句，零扩散）。
v3.3.0 (2026-11-11 · 输入资格 + 强度分级 · PAT-142 三次实锤根治)：
  病：同一模式三次「弱证据 → 祈使指令」假阳性（内部记录/002/003）——
      ① `笔记本` 被子串词素 `笔记` 拽到 sucair「请调用该 Skill 执行」；
      ② 后台任务通知（[SYSTEM NOTIFICATION…]）里的 tool-use-id `call_a654140e…`
         被 description 碎片 `65`（←"10/65/25 slide ratio"）命中 hyperframes-cut-the-curve；
      ③ 你要 Three.js 页面，`学习` 词素把 good-good-study 硬指令进来。
      结构性成因两条：(a) 非用户消息只有 `[SYSTEM:`（冒号）一条，真身形态是
          `[SYSTEM NOTIFICATION`（空格）⇒ 整类后台通知漏出门槛；本端 Hook payload 实测
          只有 prompt/session_id/permission_mode/hook_event_name，拿不到 origin.kind/isMeta，
          所以输入资格只能按**文本形态**判（原"读 payload 来源字段"的判据落不了地）。
          (b) `_SEMANTIC_CORES` 69 条 ∩ `_BROAD_WORDS` 17 条 = 7 ⇒ 62 个词素产出的命中整族
          绕过宽词宾语域闸（①条件 `all(w in _BROAD_WORDS)` 恒 False 直接放行）。
  根治（四刀·分层防御·各刀独立兜底可证）：
      刀1 `_is_junk_trig` 补形态判据：无中文且 ASCII 字母 <3 的触发词（纯数字/短碎片）判垃圾。
      刀2 `_broad_object_veto` 加 weak 入参：词素通道整体按宽词送宾语域闸（⛔再往 _BROAD_WORDS 手抄）。
      刀3 通道强度位：`hit_detail()` 返回 weak（strong=整词/命令前缀，weak=词素散列），
           `route_detail()` 供注入侧分级——weak 唯一命中降级为「候选提示（非指令）」并停发格式契约。
      刀4 输入资格：`[SYSTEM:`→`[SYSTEM`（空格形态）+ `_PATH_ROOTS` 补 `var`
           （macOS /var/folders/… 的 output-file 不再以 UUID 串参与子串匹配）。
  验证：`--gate-regression` 双技能面全绿（作者面 30 条断言 / 注入面 ~/.qoder/skills 27 条，
      夹具技能不在当前面⇒⚪ 显形跳过，⛔冒充通过）；新增 X3 非用户消息组 + M5a/M5b 两层变异
      （只废前缀层⇒垃圾词闸单独兜住 / 两层全废⇒通知复活，证两层都真在被算且非单点依赖）、
      S 强度组 4 条真原话 + M4 弱通道表变异；真语料 1487 条双向 diff（注入面 34 件技能）：
      命中 801→794，总命中数 944→937，差异 7 条**全部是被删掉的假阳性**（6 条通知/引用体的
      数字碎片→hyperframes-cut-the-curve ＋ 1 条"任务卡…留读书记录"→sucair），
      无任何一条真阳被删、无新增命中（缩小/新增/扩大三类计数=0）。三条病案原话逐条复跑：
      ①③降级为非指令候选，②零注入。
  ⚠️ 诚实边界：C 组（日记类误杀=0）按构造近似恒真——④豁免使"含日记词"与"被否决"互斥，
      真·召回损失仪器是上面的语料双向 diff，不是 C 组（详见 _gate_regression 内注）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import re, os, sys, json

# 2026-10-20 SKILLS 硬编码根治（新装机静默死路由·三轮同位复发）：
#   旧表 17 名，但包内 references/skills 只发 10 件（chrold/excavator/scriyore/
#   skill-forge/热点捕手/素然启镜/win-ps1 不随包）→ get_desc 首个缺件即 FileNotFoundError
#   → 上层 except 失败放行 → 整条路由静默死（用户侧零命中，无任何报错）。
#   修法=单一真源改为「目录扫描派生」（目录含 SKILL.md 即 Skill），与安装实发集天然同源；
#   BULUOTUO_SKILLS_DIR 仅作测试隔离缝（真机验证传沙盒技能目录）。
BASE = os.environ.get("BULUOTUO_SKILLS_DIR") or os.path.expanduser("[记忆共享中心]/技能配置")


def _discover_skills():
    """目录扫描派生 SKILLS（⛔不再手抄名单）。缺目录/异常 ⇒ 空表（route 返回 []，不崩）。"""
    try:
        return sorted(
            d for d in os.listdir(BASE)
            if os.path.isfile(os.path.join(BASE, d, "SKILL.md"))
        )
    except OSError as _e:
        # 2026-10-20：目录不可用不许静默——route 返回 [] 与"零命中"不可区分（审查 ℹ️8）
        try:
            import sys as _s
            _s.stderr.write("⚠️ router: SKILLS 目录不可用 %s (%r)\n" % (BASE, _e))
        except Exception:
            pass
        return []


SKILLS = _discover_skills()

# 匹配面过滤：非用户消息前缀（防御性；Hook 层另有输入源过滤）
# v3.3.0 刀4a：`[SYSTEM:` → `[SYSTEM`——真身形态是 `[SYSTEM NOTIFICATION - NOT USER INPUT]`
#   （空格非冒号），一个冒号漏掉整类后台任务通知（内部记录 实锤：通知被硬路由）。
#   ⚠️ 本端 Hook payload 实测只有 prompt/session_id/permission_mode/hook_event_name 四字段，
#   拿不到 origin.kind/isMeta ⇒ 输入资格只能按**文本形态**判，⛔把"读 payload 来源字段"写进判据（会落不了地）。
_NON_USER_PREFIXES = ("[SYSTEM", "[Subagent", "[Inter-session", "<autoclaw-terminal-recovery>", "[Attached file:", "Background subagent")
# 本地绝对路径根：剥离后其子串（如路径中的"评估""分析"）不再参与技能匹配；
# 匹配到中文标点/行尾为止（路径目录名可含空格，如"02 待评估文案"）
# v3.3.0 刀4b：补 `var`——macOS 临时目录/后台任务 output-file 全在 /var/folders/…，
#   原表漏收导致 UUID 串整段参与子串匹配（与刀1 的 `65` 病例同链）。
_PATH_ROOTS = re.compile(r"/(?:Users|Volumes|tmp|private|var|Applications|Library|System|etc|usr|opt|dev)[^，,。；;）)]*")

# ── 系统注入块识别（2026-08-29·路由侧补齐·对齐 route_audit.strip_injected）──
# 只匹配"人话"，⛔DO NOT 拿系统注入的内容当路由信号——注入里的"记忆系统"
# 会让含"记忆"词素的 Skill（daily-buddy / awaken-memory-system）每轮双命中。
_INJECTED_BLOCK = re.compile(
    r"<system-reminder>.*?</system-reminder>"
    r"|<system[^>]*>.*?</system[^>]*>",
    re.S)
_INJECTED_LINE = re.compile(
    r"^【[^】]{0,40}】[^\n]*", re.M)          # 【路由引擎硬匹配】/【知识库激活…】/【童灵域切片…】
_MACHINE_KV = re.compile(
    r"^(?:SSOT|src_hash|命中|路径|triggers?|skills?)\s*[:：].*$", re.M)



def _sanitize(text):
    """匹配面过滤：非用户消息直拒 + 系统注入块剥离 + 本地路径成分剥离

    2026-08-29 修（daily-buddy 误命中根治）：
      原实现只剥离前缀与路径，未剥离**系统注入块**——而注入内容里含
      "布洛陀五层记忆系统"等词，其中的"记忆"是 daily-buddy 与
      awaken-memory-system 共有的 2 字词素 → 任何一轮都双命中。
      对标 route_audit.py v0.3 的 strip_injected()（审计侧早已剥离，
      路由侧漏做 → 同源失明），此处补齐：只拿**人话**去做匹配。
    """
    if text.startswith(_NON_USER_PREFIXES):
        return ""
    text = _INJECTED_BLOCK.sub(" ", text)
    text = _INJECTED_LINE.sub(" ", text)
    text = _MACHINE_KV.sub(" ", text)
    return _PATH_ROOTS.sub(" ", text)


def get_desc(skill):
    try:
        # 2026-10-20：Windows 默认 locale(cp1252) 读中文 SKILL.md 会 UnicodeDecodeError
        #（T21 真机实锤）→ 显式 UTF-8，失败按空描述处理（该 Skill 不参与路由而非整条崩）
        txt = open(os.path.join(BASE, skill, "SKILL.md"), encoding="utf-8",
                   errors="replace").read()
    except (OSError, UnicodeDecodeError):
        return ""
    m = re.search(r"^description:\s*[>|]\s*\n(.*?)^\w", txt, re.S | re.M)
    if not m:
        m = re.search(r"^description:\s*(\S.*?)(?:\n\w)", txt, re.S | re.M)
        return m.group(1).strip() if m else ""
    return re.sub(r"\n\s+", "", m.group(1)).strip()


def extract_words(desc):
    not_idx = desc.find("NOT for")
    main = desc[:not_idx] if not_idx != -1 else desc
    excl = desc[not_idx:] if not_idx != -1 else ""
    # 引号归一：所有中文/直角/英文引号统一为 "
    main = main.replace('\u201c','"').replace('\u201d','"').replace('「','"').replace('」','"').replace("'",'"')
    excl = excl.replace('\u201c','"').replace('\u201d','"').replace('「','"').replace('」','"').replace("'",'"')
    trig, excl_words = [], []
    for sec, bag in ((main, trig), (excl, excl_words)):
        # 语境限定行（"X"单独出现不触发）不参与提取
        sec = re.sub(r'"[^"]*"单独出现[^;；。]*', '', sec)
        # v1.4.1 负例泄漏修复：否定语境「不触发（如"…"）」内引号负例不参与提取
        sec = re.sub(r'不触发[^；;。]*[（(]如[^）)]*[）)]', '', sec)
        # ① 引号块
        for b in re.findall(r'"([^"]+)"', sec):
            for p in re.split(r'[/、|，,；;]', b):
                p = p.strip().strip('"').rstrip("时使用").strip()
                if p and p not in bag: bag.append(p)
        # ② 无引号短语（仅排除词段）：only when 后是触发条件非排除场景，截断
        if bag is excl_words:
            sec = re.split(r'only when|onlywhen', sec)[0]
            for seg in re.split(r'[、，,；;]', sec):
                seg = re.sub(r'[（(].*?[)）]', '', seg).strip()
                for p in re.split(r'[/、]', seg):
                    p = p.strip().strip('"').rstrip("时使用").strip()
                    if p and p not in bag: bag.append(p)
        # ② 无引号列表：触发命令/触发词/当用户说 后接的顿号列表
        m = re.search(r'(?:触发命令|触发词|当用户说|当用户提到)[：:\s]*([^。\n]+)', sec)
        if m:
            tail = re.sub(r'(时使用|时务必使用|时触发).*$', '', m.group(1))
            for p in re.split(r'[/、|，,；;]', tail):
                p = p.strip().strip('"')
                if p and p not in bag: bag.append(p)
    return trig, excl_words


# 语义核心词素表（散列兜底通道用）：覆盖各 Skill 触发短语中的名词核心
# 命中任一词素即判路由，消除"写X的文案"类自然语言离散结构盲区
_SEMANTIC_CORES = [
    "文案", "口播", "视频", "图文", "文章", "写作", "碎碎念", "配文",
    "脚本", "标题", "爆款", "借势", "主角", "故事", "共鸣", "人设", "护城河", "定位",
    "记忆", "笔记", "概念", "读书", "认知", "学习", "刻意",
    "复盘", "睡眠", "精力", "健康", "日记", "周报", "月报", "情绪",
    "评估", "决策", "判断", "风险", "分析", "对比", "验证",
    "Skill", "skill", "脚本", "架构", "开发", "工程", "钩子", "规范", "流水线",
    "记忆系统", "检索引擎", "自动化", "系统日志", "构建", "备份", "优化",
    "配色", "调色", "色", "字体",
    "邮件", "邮箱",
    "热点", "选题",
    "PPT", "演示", "幻灯片",
    "日历", "规划", "专注",
]


# 语义散列豁免表 v1（2026-10-11 队列④②段·triggers清查·内部台账）：
#   数据源=route_audit 审计账本123行全miss词频（miss≥5·词素与skill域客观错位·通道衍生类）——
#   判定层否决（router.py 2026-10-02 教训正解：不改提取·只在hit()加否决·零回归）。
#   ⚠️ 只拦**通道衍生语素**（t not in trig）；desc明写词（clock-loop×loop/win-ps1×钩子）
#   归desc批处理不走本表。skill-forge×skill曾入表后撤出（正例依赖泛词素·挂账desc补自名）。
#   你终审（2026-10-11）：system-logger×系统日志=提及即触发·保留不豁免。
_SEMANTIC_EXEMPT = {
    ("good-good-study", "评估"), ("daily-buddy", "记忆"),
    ("clock-loop", "工程"), ("素然启镜", "文案"),
    # v1.2（2026-11-09 你确认✓·误触发根治）：awaken 契约="记忆"单独不触发须配动词
    #   （SKILL.md §触发与模式路由·语境限定）；裸词素走散列兜底致"记忆点"类误命中。
    #   动词组合（唤醒记忆/检查记忆/启动记忆系统…）在 trig 短语通道不受影响（正例回归夹具）。
    ("awaken-memory-system", "记忆"), ("awaken-memory-system", "记忆系统"),
    # v1.1（2026-10-11 22:3x）：win-ps1 desc明写"钩子"单项已删（desc批处理）·
    # 剩余衍生源=长短语"Stop 钩子不触发"——通用钩子讨论仍全域命中→豁免对加回
    ("win-ps1-python-resolution", "钩子"),
}


# -- 垃圾触发词否决（2026-10-25 队列④观察期·kami 根治）--
# 病因：纯英文 description 的 skill（kami）经中文向 extract_words 切出 `.`/`or` 等
#   语法碎片当触发词 -> 任何含句点或含 or 子串的 task 被假命中并判 miss。
#   审计账本 117 行 kami 预测 100% 由 `.`(108)+`or`(40) 驱动。
# 依 router.py 血泪教训：不改 extract_words 提取逻辑，只在 hit() 判定层否决。
_EN_STOPWORDS = {"or", "and", "the", "of", "to", "in", "on", "a", "an", "is", "at", "by", "as", "be"}


def _is_junk_trig(w):
    """垃圾触发词判据：纯标点/符号（无任何字母数字汉字）、英文语法虚词（小写停用词），
    或**形态不合格**（PAT-142 取证新增·2026-11-11·v3.3.0 刀1）。

    形态闸用正向判据（含汉字 ∨ ASCII 字母 ≥3），⛔枚举坏碎片黑名单——名单必漏，
    同本文件 L223「穷举失败后换判据层」血泪教训同构（#C0125 同族：特征库穷举不全⇒改白名单式判据）。
    实证病：description 里的 `10/65/25 slide ratio` 被 extract_words 按 `/` 切成 `65` 留在 trig，
      经 `w in text` 子串匹配命中一条后台任务通知里的 `call_a654140e…`
      ⇒ 注入「请调用 hyperframes-cut-the-curve（不要绕过）」（内部记录 离线复现取证）。
      同族碎片：`10`/`25`/`or`。
    """
    if not w:
        return True
    if not re.search(r"[A-Za-z0-9\u4e00-\u9fff]", w):
        return True
    if w.lower() in _EN_STOPWORDS:
        return True
    if not re.search(r"[\u4e00-\u9fff]", w) and len(re.findall(r"[A-Za-z]", w)) < 3:
        return True
    return False


def semantic_tags(trig):
    """从触发短语 + 核心词素表生成语义标签（散列兜底通道）.
    返回：原触发短语(整词) ∪ 命中核心词素表的所有词素。
    例：trig含'写文案'→标签含'写文案'(整词)+'文案'(词素)；'口播稿'→'口播稿'+'口播'。
    """
    tags = set()
    for w in trig:
        if len(w) >= 2:
            tags.add(w)  # 整词保留（高置信短语通道失效时的退路）
    for core in _SEMANTIC_CORES:
        if core in trig_joined(trig):
            tags.add(core)
    return tags


def trig_joined(trig):
    return " ".join(trig)


# ══ 判定层增强（2026-10-02·本日两次自捕后的收敛做法）══════════════════════
# ⚠️ 教训（本日自捕三次·血泪）：⛔ 改 `extract_words()` / `get_desc()` 的**提取与过滤逻辑**
#   极其危险——任何一条正则宽一个字符就会**静默吃掉别的 Skill 的触发词**，
#   而你测的那个目标 Skill 一切正常。实证三轮误伤：
#     ①裸 `/` ⇒ meta-aletheia 10→0 / good-good-study 16→0
#     ②`{15,}` 长度过滤 ⇒ triwich 自身触发词 25→0
#   正解：**提取保持原样**（脏数据原样留着·不假装干净），
#        **只在 `hit()` 判定层加否决**——不改一行提取逻辑 ⇒ 零回归天然保证。
# ── ① 否定语境：自名提及 ≠ 自名使用 ────────────────────────────────────────
# 问题：Skill 自名（`三明治`/`三明智`）在触发词表内，任何**提及**都命中——
#   包括「三明治做好没有」这类**询问 Skill 自身状态**的句子。
#   v4.4.16 曾在 Skill 侧枚举 5 种排除形态，实测**5 种全漏**（问法无穷·枚举必败）⇒ 治本下沉。
_SELF_NAMES_CACHE = {}


def _self_names(desc):
    """自名词 = description 首行 Skill 名 + **同族别名**（同首字且等长的触发词）。

    同族判定的依据：命名习惯（`三明治`/`三明智` 首字相同）。新别名只要首字同即自动纳入，
    ⛔ 不必手改——这是穷举失败后换判据层的关键。
    """
    head = re.match(r"^\s*([\u4e00-\u9fa5A-Za-z]{2,6})[（(]", desc)
    primary = head.group(1) if head else None
    if not primary or len(primary) < 3:
        return set()
    names = {primary}
    for blk in re.findall(r'"([^"]+)"', desc):
        for w in re.split(r'[/、|，,；\n\s]+', blk):
            w = w.strip()
            if (len(w) == len(primary) and w != primary and w[0] == primary[0]
                    and all('\u4e00' <= c <= '\u9fa5' for c in w)):
                names.add(w)
    return names


# 谈论/询问 Skill 自身的中文形态标记
_MENTION_MARKERS = (
    "做好", "做完", "搞定", "好了吗", "好了没", "做完没", "完成没", "完成了吗",
    "进展", "进度", "状态", "怎么样", "如何", "咋样",
    "是啥", "是什么", "哪个", "哪些", "哪里", "在哪", "多少",
    "有没有", "能不能", "可以吗", "行不行", "好用吗", "靠谱吗",
    "改好了", "更新了", "升级了", "有没有改", "处理了",
    # 2026-10-02 补·你原话「你这一轮真的也没有启动三明治啊，为什么还是要用它的格式来回复呢？」
    #   ——问的是**使用方式/调用行为**，不是要分析。补「启动/调用/用了/用了它的格式」等。
    "启动", "调用", "用了", "用它", "用它的", "用了它", "触发", "路由", "拉起",
    "为什么还要", "为什么用", "干嘛用",
)


# ── 使用指令豁免（2026-10-07·Qoder CN 自捕「三明治评估被误判谈论」案）──
# 问题：v0.1.4 判据「自名+疑问句式即判谈论」对**指令式疑问**过杀——你原话
#   「用三明治评估怎么做才是符合愿景的最优解？」是**叫它干活**（祈使+自名+使用动词），
#   句末问号只是修辞 ⇒ triwich 被 suppress，good-good-study 经"评估"词素独中
#   ⇒ 引擎输出「硬匹配 good-good-study 请调用」的**错误指令**（2026-10-07 实测复现）。
# 修法：判定层加否决——命中**使用指令形态**（[用让帮请拿通过叫令]紧贴自名）且句中
#   无状态/元谈论标记（做好/进展/格式/为什么…）⇒ 判"使用"非"谈论"，豁免抑制。
#   ⛔ 只加豁免不动原判据（问法无穷·枚举必败教训仍有效——这里枚举的是**有限**的
#   祈使动词集，不是问法）；⛔ 不碰 extract_words/get_desc（血泪警示区）。
def _is_use_directive(text):
    m = re.search(r"(?<![不别要])[用让帮请拿通过叫令](?:我|你)?(?:个)?三明治", text)
    if not m:
        m = re.search(r"(?<![不别要])(?:叫|令|来)(?:我|你)?(?:个)?三(?:明[治智]|明(?:治|智))", text)
    if not m:
        m = re.search(r"(?:启动|开始)(?:个)?三(?:明[治智])", text)
    if not m:
        return False
    # 元谈论/状态标记出现 ⇒ 是"谈论使用行为"不是"指令使用"，不豁免。
    # ⚠️ 判据收窄（2026-10-07 负例「用三明治评估这个策略靠谱吗？」自捕）：
    #   只认**指向 Skill 自身的**强谈论信号（它的/这个设计/格式/为什么）与**状态类**
    #   标记（做好/进展/进度…）；⛔ 不再用全量 _MENTION_MARKERS——"靠谱吗/怎么样/能不能"
    #   这类标记在指令句里往往是冲着**分析对象**去的（评估这个策略靠谱吗），不是冲着自名。
    strong_meta = ("它的", "这个设计", "回复格式", "格式", "干嘛", "为什么")
    status_markers = ("做好", "做完", "搞定", "好了", "完成没", "做完没", "进展", "进度",
                      "状态", "改好了", "更新了", "升级了", "有没有改", "处理了")
    if any(x in text for x in strong_meta) or any(x in text for x in status_markers):
        return False
    return True


def _is_self_mention(text, desc):
    """text 是否在「谈论该 Skill 自身」。

    ⚠️ v0.1.4 判据重构（本引擎第三次踩同一个坑的修复）：此前要求「自名 + 状态问法标记」
    **同时命中**，形态有限而问法无穷——实测连续漏：
      「三明治做好没有？」/「三明治做完了没」/「三明治好了吗」/「三明治搞定了吗」/「三明治进展如何」
      「你这一轮真的也没有启动三明治啊，为什么还是要用它的格式来回复呢？」
      「为什么还是有这个三明治的回复格式呢？」        ← 本条又漏（说的是"回复格式"不是"用它的格式"）
    ⇒ **换判据层**：自名一旦命中，只要**同句含疑问/谈论结构**即判谈论，⛔ 不再要求"必须命中某个特定标记词"。
    判据 = 自名命中 **且**（疑问句式 **或** 状态/谈论标记）。
    边界（如实声明）：⛔ 这是形态启发——「用三明治分析这个方案」也含疑问式但**无自名**（自名在句中才触发），
    故正常祈使使用不受影响；⚠️ 「你觉得三明治这个设计怎么样」含自名+疑问式 ⇒ 判谈论（诚实的边界，
    宁可漏触发也不误触发——过度触发才是本轮要治的病）。
    """
    names = _self_names(desc)
    if not names:
        return False, []
    hitn = [n for n in names if n in text]
    if not hitn:
        return False, []
    # 否定拒用形态（2026-10-07 负例自捕「不要三明治了直接说」预存过触发）：
    #   拒绝/否定紧邻自名 ⇒ 判谈论（用户明说不要用，触发=逆着用户）。有限枚举·非问法侧。
    _neg_pat = "(?:(?:不要|不用|无需|不需|别再?|禁止)\\s*(?:再)?(?:用|调用|启动|拉起)?\\s*(?:%s))" % "|".join(sorted(names, key=len, reverse=True))
    if re.search(_neg_pat, text):
        return True, hitn + ["否定拒用"]
    # ① 疑问句式：句中有问号/疑问词尾/反问标记
    interrogative = any(x in text for x in ("?", "？", "吗", "呢", "吧？"))
    # ② 状态/谈论/使用方式标记
    markers = [m for m in _MENTION_MARKERS if m in text]
    evidence = hitn + markers
    if interrogative:
        evidence.append("疑问句式")
    if (interrogative or markers) and _is_use_directive(text):
        # 使用指令豁免：祈使+自名 ⇒ 判"使用"，不抑制（2026-10-07 根治）
        return False, evidence + ["使用指令豁免"]
    if interrogative or markers:
        return True, evidence
    return False, evidence


# ── ② 宾语限定：description 写了但引擎不执行的规则 ─────────────────────────
# 问题：description 明写「宾语是代码/文件/数据不触发」，但**路由不执行这条规则**——
#   负例 `"分析代码"` 被「不触发（如…）」正则正确剔除出排除词表 ⇒ 触发词「分析」
#   照样子串命中 ⇒「分析这段代码」误触发。实证：eval-set #6/#9/#10 改前改后同样红。
# 修法：从 description **自动解析**该句，句中命中该宾语即否决。
#   ⛔ 无此句的 Skill 返回空集 ⇒ 行为同改前（零回归保证）。
_OBJECT_NEG_RE = re.compile(r"宾语是([\w/、\s]+?)不触发")


def _object_negatives(desc):
    m = _OBJECT_NEG_RE.search(desc)
    if not m:
        return set()
    return {w for w in re.split(r"[\s/、，,]+", m.group(1))
            if len(w) >= 2 and re.match(r"^[\u4e00-\u9fa5A-Za-z]+$", w)}


# ── 疑问词裸奔防护（2026-10-02·本日第三处自捕）──
# 问题：疑问词类触发词（为什么/原因/靠谱吗/确定吗/真的吗…）是**任何提问**都会出现的。
#   实测你的原话「你这一轮真的也没有启动三明治啊，**为什么**还是要用它的格式来回复呢？」
#   ——句中**没有任何分析对象**，纯靠「为什么」把 triwich 拉起来 ⇒ 自证循环
#   （"问你为什么用三明治" ⇒ "为什么"命中三明治 ⇒ 拉起三明治）。
# 判据：疑问词**单独命中**（句中只有疑问词类触发词、无实义触发词）⇒ 不触发。
#   ⛔ 保留「为什么这个方案的风险在哪」这类——句中还有实义词，风险已覆盖。
_QUESTION_ONLY = {"为什么", "原因", "吗", "呢", "什么", "怎么", "如何", "怎么", "啥"}
# ⚠️ 「靠谱吗/确定吗/真的吗」**不入**此表——它们是**分析请求**不是纯提问
#   （实证：误杀 eval-set #2「靠谱吗？这个推论」⇒ 期望触发）


def _question_only_hit(hit_words):
    """命中的触发词是否**全部**属疑问词类（⇒ 纯提问·无分析对象）。"""
    return bool(hit_words) and all(w in _QUESTION_ONLY for w in hit_words)


# ── 宽词宾语域闸（2026-10-15·皮叔令「真要治，是在路由表给这些宽词加宾语域判定，
#    不是每次靠我自觉拒绝」·同 _QUESTION_ONLY 裸奔族的扩面）────────────────
# 病灶：事务宽词（记录进度/完成了/复盘/分析/评估…）任何工作流都会说出口，命中即拉 Skill。
#   实证本会话：修包回合说「认可，任务卡记录进度，继续推进」⇒ 硬匹配 daily-buddy（日记），
#   于是只有两条路：AI 误跑日记 Skill，或 AI 自觉拒绝（自觉=不可机械验证，Stop 侧记不下违规）。
# 判据（三条件同时成立才否决·缺一不否决，⛔不放宽成"见到工程词就一律不路由"）：
#   ① 本次命中词**全部**属宽词（存在任一实义触发词共现即放行——「记录今天的日记」不受影响）
#   ② 文本含**工程宾语**信号（被当作施工对象的物名）
#   ③ 文本含**工程动作/交付/续做**信号
#   ④ 且文本**不含日记域名词**（今天/今晚/昨天/日记/番茄…）——出现即说明"被记账的对象是这一天"
#      双向实证（真机原话·⛔转写）：
#        「认可，2、记录进度，然后继续下一张卡，启动童灵执行」 ⇒ ①②③齐·无④ ⇒ 否决 ✅
#        「今晚复盘一下，脚本改了一半」                      ⇒ 含④          ⇒ 不否决 ✅
#   ⑤ 且该 Skill 没把这些工程宾语写在自己的触发面上（写了=它的合法域，见 _domain_declared）
#      实证分歧点：「那脚本体系的搭建工作现在算完成了吗？」②③不齐（问完成状态）⇒ 记账域·不否决
# ⚠️ ②里的『下一张卡/这张卡』与④是**真机复测补入**：第一版只收了语料里的「任务卡」，
#    而真机那条原话不含任何既有工程词 ⇒ 自测全绿却没治到病＝假绿，被"拿真原话回跑"逮回。
# 标定与回归：词表由 route_audit 真语料（155 条去重 task）＋真机双向夹具标定。
#   ⛔ 改任一表须跑 `python3 router.py --gate-regression`（判据一律复用本文件函数）。
_BROAD_WORDS = frozenset({
    "记录进度", "完成了", "记账", "总结", "复盘", "分析", "对比", "分类",
    "模式", "规划", "检查", "评审", "评估", "优化", "同步", "梳理", "验证",
})
_ENG_OBJECTS = (
    "卡集", "任务卡", "下一张卡", "这张卡", "那张卡", "下一张", "修包", "安装包", "发布库",
    "manifest", "脚本", "正则", "钩子", "门禁", "守卫", "仓库", "提交", "commit",
    "装机", "部署", "验收", "回归", "字段", "参数", "接口", "用例", "自测", "夹具", "@file:",
)
_ENG_ACTIONS = (
    "根治", "修复", "修包", "改动", "改造", "推进", "执行", "落地", "部署", "装机",
    "重构", "编写", "写一版", "跑一遍", "跑完", "提交", "验收", "回归",
    "补齐", "收口", "开工", "施工", "继续",
)
# ④ 日记域名词：出现即说明"被记账的对象是这一天"，不是施工对象（双向夹具实测位）
_DIARY_DOMAIN = ("日记", "今天", "今晚", "昨天", "早上", "晨报", "早报", "晚安",
                 "番茄", "睡眠", "周报", "月报", "本月", "这周")


def _domain_declared(trig, signals):
    """该 Skill 的触发面是否自带这些工程宾语（自带=合法域，⛔不吃否决）。
    判据取数=被检对象自身的 trig，⛔不在引擎里维护"哪个 Skill 算工程域"的名单（名单必漂移）。"""
    tl = [w for w in trig if w]
    return any(any(o in w for w in tl) for o in signals)


def _broad_object_veto(hit_words, text, trig, weak=False):
    """返回否决证据（list·空=不否决）。①②③成立且④⑤不成立才否决。

    v3.3.0 刀2（PAT-142·两表不闭合根治）：①的条件由「命中词全在 `_BROAD_WORDS` 手抄 17 条」
      扩为「全在宽词表 **∨ 本次命中全来自词素散列通道**（weak）」。
      病根实测：`_SEMANTIC_CORES` 69 条 ∩ `_BROAD_WORDS` 17 条 = **仅 7 条**，
      ⇒ `笔记`/`学习`/`文案`/`记忆`/`读书`… 62 个词素产出的命中**整族绕过宽词宾语域闸**
      （`all(w in _BROAD_WORDS …)` 恒 False ⇒ 直接 return []）。
      weak 由 `hit_detail()` 按通道来源机械传入，⛔不再往 `_BROAD_WORDS` 手抄新词
      （#C0048：派生数据运行时解析源文件，⛔脚本内手抄字面表——两表不闭合就是这个病）。
    """
    if not hit_words:
        return []
    if not weak and not all(w in _BROAD_WORDS for w in hit_words):
        return []
    sig = [o for o in _ENG_OBJECTS if o in text]
    act = [a for a in _ENG_ACTIONS if a in text]
    if not sig or not act:
        return []
    if any(d in text for d in _DIARY_DOMAIN):
        return []                                   # ④ 这一天本身在被记账
    if _domain_declared(trig, sig):
        return []                                   # ⑤ 工程宾语写在该 Skill 自家触发面上
    return ["宽词%s·工程宾语%s·工程动作%s·无日记域名词" % (hit_words, sig[:3], act[:3])]


# ── ②' 实体管理域闸（v3.1.0 · QCN-20261018-001 病例根治）─────────────────
# 病：既有闸宾语表只收工程施工词，"这本书重复了留一个"类**实体管理**语句不吃。
# 结构照抄三条件：①全宽词 ②实体宾语 ③管理动作；④⑤豁免复用既有函数。
# 词表纪律：宾语=可数的具体实体标记，⛔ 不收「这份/这个」等泛化指代（误杀真分析）。
_ENTITY_OBJECTS = ("《", "这本", "那本", "这册", "两本", "几本", "多本",
                   "两份", "几份", "副本", "重复件", "同版", "书目")
_ENTITY_ACTIONS = ("留一个", "留一份", "留哪", "删掉", "删了", "清理", "清掉",
                   "查重", "去重", "归档", "合并", "移走", "改名", "重命名",
                   "核对一下", "对账")


def _entity_mgmt_veto(hit_words, text, trig):
    """实体管理域否决：全宽词 且 实体宾语 且 管理动作 ⇒ 不归分析类 Skill。"""
    if not hit_words or not all(w in _BROAD_WORDS for w in hit_words):
        return []
    sig = [o for o in _ENTITY_OBJECTS if o in text]
    act = [a for a in _ENTITY_ACTIONS if a in text]
    if not sig or not act:
        return []
    if any(d in text for d in _DIARY_DOMAIN):
        return []                                   # ④ 日记域豁免（同既有闸）
    if _domain_declared(trig, sig) or _domain_declared(trig, act):
        return []                                   # ⑤ 写在自家触发面=合法域
    return ["宽词%s·实体宾语%s·管理动作%s" % (hit_words, sig[:3], act[:3])]


# ── 命令式前缀通道（v3.2.0 · 2026-10-29）───────────────────────────────
# 病：clock-loop 的 description 明写「以 "循环"/"loop" 加空格开头」，但引擎只做**大小写敏感**
#     子串匹配 ⇒ 用户打 "Loop"/"LOOP" 直接漏命中（你实测：loop✅ / Loop❌ / LOOP❌）。
#     规则本就在 SKILL.md，缺的是实现侧让已有规则不因大小写失效。
# 判据：仅对登记在此表的 Skill 生效——句首 + 前缀词 + 分隔符，大小写不敏感。
# ⛔ 不做全局 text.lower()：实测那样会把通用词 "Skill" 一并归一，令 find-skills /
#     skill-creator / skill-forge 在每句含"Skill"的话里全部误触发（60 条真实语料污染 10 条）。
_PREFIX_COMMANDS = {"clock-loop": ("loop", "循环")}


def _prefix_command_hit(skill, text):
    """句首命令式前缀命中（空列表=未命中）。"""
    words = _PREFIX_COMMANDS.get(skill)
    if not words:
        return []
    m = re.match(r"^\s*(%s)\s+" % "|".join(words), text, re.I)
    return [m.group(1).lower()] if m else []


# 弱通道名单（v3.3.0 刀3·真源）：出现在此集合的通道 ⇒ 命中判为 weak ⇒ 下游⛔下发祈使指令。
#   为何是表不是内联常量：强度分级必须能被回归闸的变异组证明"真在被算"（#S257 检测机制靠纪律会衰减）；
#   内联布尔表达式无法被短路，M4 变异组就无从下手——分级会退化成"写在注释里的承诺"。
_WEAK_CHANNELS = {"morpheme"}


def hit_detail(skill, text):
    """判定层主函数。返回 (是否命中, 命中词, 证据, 是否弱命中)。

    强度（v3.3.0 刀3·PAT-142 强指令分级·真源=通道来源，⛔另立名单）：
      strong（weak=False）= 原生触发短语整词命中 ∨ 命令式前缀通道——你真说了该 Skill 写明的话
      weak （weak=True） = 仅语义标签散列通道命中——词素被子串匹配拽进来的（`笔记`⊂`笔记本`）
    下游消费方 = route_inject_prompt.py：strong 才下条件式调用提示，weak 一律降级为候选提示（非指令）。
    取证（2026-11-11·三条真原话离线复现）：sucair←`笔记`／good-good-study←`学习` 皆 weak 通道，
      即三次假阳性里的两次都是"弱通道 + 强指令"的错配（内部记录/003）。
    """
    desc = get_desc(skill)
    trig, excl = extract_words(desc)
    mention, m_evidence = _is_self_mention(text, desc)
    hit_words = [w for w in trig if w and not _is_junk_trig(w) and w in text]
    channel = "phrase"
    if not hit_words:
        hit_words = _prefix_command_hit(skill, text)   # 命令式前缀通道（大小写不敏感）
        if hit_words:
            channel = "command"
    if not hit_words:
        # 降级：语义标签散列通道（自然语言离散结构兜底）
        tags = semantic_tags(trig)
        hit_words = [t for t in tags if t and t in text and not _is_junk_trig(t)
                     and not (t not in trig and (skill, t) in _SEMANTIC_EXEMPT)]
        channel = "morpheme"
    weak = (channel in _WEAK_CHANNELS)
    if not hit_words:
        return False, [], [], weak
    # 「纯提问」还需**句中无实义宾语**——否则「为什么这个设计有问题」会被误杀
    #   （它命中「为什么」但宾语是"这个设计"= 有分析对象）。判据：疑问词之外还出现
    #   长度 ≥2 的中文/字母实义词 ⇒ 不是纯提问。⛔ 疑问词本身已在上面被过滤。
    if _question_only_hit(hit_words):
        residue = re.sub(r"[?？。，、！!：:；;\s]", "", text)
        residue = re.sub(r"为什么|原因|什么|怎么|如何|吗|呢|吧|啥", "", residue)
        if len(residue) < 2:            # 剥掉疑问词后几乎无内容 ⇒ 纯提问
            return False, [], hit_words, weak
    # 宽词宾语域闸（同上族·事务词裸奔）：命中全为宽词且宾语是工程施工对象 ⇒ 不归本 Skill
    #   v3.3.0 刀2：weak 通道整体按"宽词"送闸（词素表 69 ∩ 手抄宽词表 17 = 7 ⇒ 62 个词素原本绕闸）
    veto = _broad_object_veto(hit_words, text, trig, weak=weak)
    if veto:
        return False, hit_words, veto, weak
    veto2 = _entity_mgmt_veto(hit_words, text, trig)   # v3.1.0 实体管理域闸
    if veto2:
        return False, hit_words, veto2, weak
    excl_hit = [w for w in excl if w and w in text]
    if excl_hit:
        return False, hit_words, excl_hit, weak
    if mention:
        return False, hit_words, m_evidence, weak      # 自名 + 状态问法 ⇒ 谈论
    obj_neg = _object_negatives(desc)
    if obj_neg:
        hit_obj = [o for o in obj_neg if o in text]
        if hit_obj:
            return False, hit_words, hit_obj, weak      # 宾语是代码/文件/数据
    return True, hit_words, excl_hit, weak


def hit(skill, text):
    """兼容签名（route_audit.py / `--gate-regression` 依赖三元组）：⛔改返回形状=跨件破坏。
    判据只有一份（hit_detail），此处仅裁掉强度位——⛔不另写一套命中逻辑。"""
    return hit_detail(skill, text)[:3]


def route_detail(text):
    """注入侧唯一取数口：命中清单带强度，供"强指令 vs 候选提示"分级。"""
    text = _sanitize(text)
    if not text:
        return []
    out = []
    for s in SKILLS:
        ok, hw, _ev, weak = hit_detail(s, text)
        if ok and hw:
            out.append({"skill": s, "words": hw,
                        "strength": "weak" if weak else "strong"})
    return out


def route(text):
    """兼容签名：只回技能名列表（feeder/audit 依赖）。真源=route_detail，⛔两份判据。
    v3.3.0 附带收益：原实现对每个 Skill 调 hit() 两次（120k 次/千余条语料），现一次。"""
    return [d["skill"] for d in route_detail(text)]


# ── 宽词宾语域闸回归自检（`python3 router.py --gate-regression`·改三张表必跑）──────
# ⛔ 判据取数一律走本文件的 hit()/_broad_object_veto()——⛔ 在测试里另写一套否决/归一
#    （实证病：QCN-20261015-002，验证脚本自写归一函数 ⇒ 量出"33 题全不符"的假结论）。
# 四类断言：P 正例必留／N 负例必拦／C 真语料零日记类误杀／M 变异必失效（闸真在被算而非恒真）。
_CORPUS = os.path.expanduser("[记忆共享中心]/脚本中心/logs/route_audit.jsonl")
_GATE_POS = [
    ("daily-buddy", "帮我写今天的日记，晚上复盘一下", "日记＋复盘=合法域"),
    ("daily-buddy", "那脚本体系的搭建工作现在算完成了吗？", "问完成状态=记账域（②③不齐）"),
    ("daily-buddy", "今晚复盘一下，脚本改了一半", "含工程宾语但有日记域名词=④豁免"),
    ("daily-buddy", "记录进度，今天番茄 16 个", "真·进度记账（有日记域名词）"),
    ("clock-loop", "loop 安装包，检查发布包", "宾语写在自家触发面=⑤域内自声明豁免"),
    ("triwich", "分析一下这个方案的风险，靠谱吗", "宽词外还有实义词=不否决"),
    ("triwich", "帮我评估这两份方案的优劣，哪个更靠谱", "实体宾语'两份'在但无管理动作=三条件不齐·必留"),
    ("triwich", "分析一下这本书的思想脉络", "有'这本'无管理动作·必留"),
    ("awaken-memory-system", "唤醒记忆", "动词组合=契约合法域·短语通道必留"),
    ("awaken-memory-system", "启动记忆系统", "全命令=短语通道必留"),
    ("system-logger", "把这次改动记入系统日志", "写入动作=强触发"),
]
_GATE_NEG = [
    # ⛔ 用真机原话当夹具（第一版用转写「认可，任务卡记录进度」⇒ 自测全绿却漏治真病例）
    ("daily-buddy", "认可，2、记录进度，然后继续下一张卡，启动童灵执行"),
    ("daily-buddy", "记录，在任务卡记录进度之后，就启动童灵继续推进 r4"),
    ("meta-aletheia", "帮我分析一下这两个 git 提交是否还存在，存在就按愿景根治"),
    ("triwich", "《毛泽东书信选集》也有重复的呀，那你检查一下。如果是重复的，你就评估哪个是最好的，就留一个。"),
    # v3.3.0 刀2 夹具（真语料 route_audit 存证形态·截断 100 字，判据词 任务卡/执行/读书 全在窗内）：
    #   `读书` 不在手抄宽词表 17 条里 ⇒ 旧①条件恒 False ⇒ 整条闸直接放行；词素通道 69∩17=7，
    #   62 个词素产出的命中全族绕过宾语域闸——本例即"读书记录"被任务卡句借走的实况。
    ("sucair", "读 [记忆共享中心]/自定义层/待完成工作/2026-11-02-成长箱进场闸冒烟红修复与补记流程A-任务卡.md，按卡执行。\n\n先做三件事再动手：①按 §六 读完 4 份必读并在卡内留读书记录；②跑"),
]
# 垃圾触发词否决回归：含句点/英文虚词的 task 曾 100% 假命中 kami，否决后必完全不命中。
_GATE_NOHIT = [
    ("kami", "Please continue with the conversation based on the summary.", "含句点英文句不等于排版请求"),
    ("kami", "安装信息必须更新到 2.2.7，对比 GitHub 上一次发布版是否变化", "版本号句点不等于 kami"),
]
# 非用户消息回归（v3.3.0 刀4·PAT-142 实例②·真原话⛔转写）：后台任务通知曾被硬路由。
#   ⛔不并入 _GATE_NOHIT：那组只短路垃圾词闸（M2），而本类负例由**前缀层单独**即可拦住
#   （短路垃圾词后仍不命中＝M2 假红·同 v1.2 X2 组踩过的坑·归错闸必自捕）。
#   独立成组 → M5 分别短路「前缀层」「前缀+垃圾词两层」，把"两层各自兜得住 + 两层全废才复活"证清。
_GATE_NONUSER = [
    ("hyperframes-cut-the-curve",
     "[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated background-task event, NOT a message from the user.\n"
     "Do NOT interpret this as user acknowledgement, confirmation, or response to any pending question.\n\n"
     "<task-notification>\n<task-id>b1bhe8sbh</task-id>\n<tool-use-id>call_a654140e83dc4a93842bf43a</tool-use-id>\n"
     "<output-file>/var/folders/t9/yjmg45gn0z1fv1nfd_b4jx400000gn/T/qoder-cli-501/-Users-用户名-Qoder------/"
     "aeed2705-e885-4a8c-bae6-8ce594d6299e/tasks/b1bhe8sbh.output</output-file>\n<status>completed</status>\n"
     "<summary>Background command \"Locate semantic cache definition in knowledge federation engine\" "
     "completed (exit code 0)</summary>\n</task-notification>",
     "通知体数字碎片≠技能触发·内部记录"),
]
# 强度分级回归（v3.3.0 刀3）：`期望强度` 必须与 hit_detail 推出的通道一致——
#   弱通道（词素散列）⛔再拿到祈使指令；强通道（自家触发短语整词/命令前缀）保留指令，
#   否则引擎失去"无触发词也能拉活 Skill"的本业。四条夹具全部取真机原话。
_GATE_STRENGTH = [
    ("sucair", "1、我有一台年代久远的微软的suferr笔记本，不知道可否？2、你帮我看看我的配置有可以实现的项目么？3、查，我看是91%", "weak"),
    # 原话直读 /tmp/route_state.json 14:12:05 行（⛔手打转写：第一版转写漏掉"拆解资料去学习"
    #   ⇒ S 组实测 ❌「期望 weak 实得不命中」——回归闸把"夹具失真"当场逮出·内部记录 再证）
    ("good-good-study",
     "使用Three.js 创建一个完整、可交互的行星发动机拆解可视化页面，流浪地球电影里的那个：\n\ufeff\ufeff模型主体：精准还原行星发动机的外观，结构、燃料管路等核心部件，细致到一颗螺丝的程度，不懂的考官方资料和网上的拆机视频，拆解资料去学习，\n\ufeff\ufeff\ufeff交互功能：支持点击部件触发拆解动画、自由旋转缩放视角、查看部件详情、模拟点火、模拟发射\n\ufeff\ufeff\ufeff视觉风格：支持深色科技背景和浅色白模背景切换\n\ufeff\ufeff\ufeff技术要求：仅使用 Three.js、HTN\n有发光高亮效果，标注各部件名称和参数，用JavaScript，不依赖外部3D模型文件\n附加功能：包含部件清单面板和操作引导控制面板",
     "weak"),
    ("daily-buddy", "帮我写今天的日记，晚上复盘一下", "strong"),
    ("growth-box", "记到成长箱", "strong"),
    ("system-logger", "你看一下系统日志", "weak"),
]
# 豁免表回归（v1.2·2026-11-09）：裸词素负例归豁免闸，⛔混入 _GATE_NOHIT
#   （M2 变异只短路垃圾否决，混入=假红·回归闸自捕）。
_GATE_EXEMPT_NEG = [
    ("awaken-memory-system", "这个BGM太平了，5秒钟根本就没有任何记忆点。", "裸记忆词素≠契约触发·你真原话2026-11-09"),
]
_DIARY_MARKS = _DIARY_DOMAIN       # ⛔ 回归器另写一份日记词表＝两把尺子（同 QCN-20261015-002 病）


def _gate_regression():
    ok = True
    n_ck = 0

    def ck(name, cond, detail=""):
        nonlocal ok, n_ck
        n_ck += 1
        print("  %s %s%s" % ("✅" if cond else "❌", name, "" if cond else " ← " + detail))
        ok = ok and bool(cond)

    # 夹具技能∉当前 BASE 的技能面 ⇒ ⚪ 显形跳过：判"通过"=没跑过却报绿（假绿），
    #   判"失败"=不该跑的报红（假红）。作者面([记忆共享中心]/技能配置)夹具多，注入面
    #   (~/.qoder/skills·钩子实跑面)只有已装技能——两组名单天然不同，必须显形。
    have = set(SKILLS)

    def sfx(rows, tag):
        keep = [r for r in rows if r[0] in have]
        miss = sorted({r[0] for r in rows if r[0] not in have})
        if miss:
            print("  ⚪ %s 组夹具不在当前技能面（BASE=%s）·跳过：%s"
                  % (tag, BASE, "/".join(miss)))
        return keep

    pos, neg = sfx(_GATE_POS, "P"), sfx(_GATE_NEG, "N")
    nohit, exneg, nonuser = sfx(_GATE_NOHIT, "X"), sfx(_GATE_EXEMPT_NEG, "X2"), sfx(_GATE_NONUSER, "X3")
    grade = sfx(_GATE_STRENGTH, "S")

    for skill, t, why in pos:
        ck("P %s｜%s" % (skill, why), hit(skill, _sanitize(t))[0], "正例被误杀")
    for skill, t in neg:
        hit_ok, hw, ev = hit(skill, _sanitize(t))
        ck("N %s 必拦｜%s" % (skill, t[:22]), (not hit_ok) and bool(hw), "未被否决（闸失明）→ %s" % ev)

    for skill, t, why in nohit:
        hit_ok, hw, ev = hit(skill, _sanitize(t))
        ck("X %s 必不命中｜%s" % (skill, why), (not hit_ok) and (not hw),
           "垃圾触发词否决失效 -> hw=%s ev=%s" % (hw, ev))
    for skill, t, why in exneg:
        hit_ok, hw, ev = hit(skill, _sanitize(t))
        ck("X2 %s 必不命中｜%s" % (skill, why), (not hit_ok) and (not hw),
           "豁免闸失效 -> hw=%s ev=%s" % (hw, ev))
    for skill, t, why in nonuser:
        hit_ok, hw, ev = hit(skill, _sanitize(t))
        ck("X3 %s 必不命中｜%s" % (skill, why), (not hit_ok) and (not hw),
           "非用户消息层失效 -> hw=%s ev=%s" % (hw, ev))

    # S 强度分级（v3.3.0 刀3·PAT-142）：期望通道与实际通道必须一致。
    #   weak 的真义=命中只来自词素散列（`笔记`⊂`笔记本`），此时⛔下发祈使指令；
    #   strong 保留（自家短语整词/命令前缀），否则引擎失去"无触发词也能拉活 Skill"的本业。
    #   判据只从 hit_detail 的第 4 位取，⛔在测试里另算一遍通道（两把尺子病 QCN-20261015-002）。
    for skill, t, want in grade:
        ok_s, hw_s, _ev, weak_s = hit_detail(skill, _sanitize(t))
        got = "weak" if weak_s else "strong"
        ck("S %s｜期望=%s 实得=%s" % (skill, want, got),
           ok_s and bool(hw_s) and got == want,
           "期望 %s 实得 命中=%s 强度=%s 词=%s" % (want, ok_s, got, hw_s))

    if not os.path.isfile(_CORPUS):
        print("  ⚪ C 真语料回归跳过（语料不存在：%s·⛔静默当过）" % _CORPUS)
    else:
        tasks, seen = [], set()
        with open(_CORPUS, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    t = (json.loads(line).get("task") or "").strip()
                except ValueError:
                    continue
                if t and t not in seen:
                    seen.add(t)
                    tasks.append(t)
        killed_diary, vetoed = [], []
        for t in tasks:
            txt = _sanitize(t)
            for skill in SKILLS:
                was_ok, hw, _ev, weak = hit_detail(skill, txt)   # v3.3.0：取数与判据同源，weak 送进闸
                if was_ok:
                    continue
                trig = extract_words(get_desc(skill))[0]
                if hw and (_broad_object_veto(hw, txt, trig, weak=weak)
                           or _entity_mgmt_veto(hw, txt, trig)):
                    vetoed.append((skill, t))
                    if any(m in t for m in _DIARY_MARKS) and skill == "daily-buddy":
                        killed_diary.append(t)
        # ⚠️ C 组诚实边界（v3.3.0 自查发现·⛔冒充仪器）：④日记域豁免使"文本含日记词"与
        #   "被本闸否决"几乎互斥——killed_diary 只剩"日记词被 _sanitize 剥掉而原文仍有"这一条缝，
        #   属**近似恒真断言**（成长箱抗体 doctrine 的「恒真形态」）。真·召回损失的仪器是
        #   改造前后的**语料双向 diff**（/tmp/base_hits.json × 两版 router.route 逐条对比），
        #   不是本组；本组只保"改动没有在日记类语料上大面积误杀"这一粗筛信号。
        ck("C 真语料 %d 条·daily-buddy 日记类误杀=0" % len(tasks),
           not killed_diary, "误杀 %d 条：%s" % (len(killed_diary), killed_diary[:2]))
        print("     （语料内两闸共否决 %d 处·抽样：%s）"
              % (len(vetoed), "; ".join("%s‹%s›" % (s, t[:18]) for s, t in vetoed[:3])))

    orig = globals()["_broad_object_veto"]
    orig2 = globals()["_entity_mgmt_veto"]
    globals()["_broad_object_veto"] = lambda *a, **k: []      # 变异：短路双闸
    globals()["_entity_mgmt_veto"] = lambda *a, **k: []
    try:
        back = [hit(s, _sanitize(t))[0] for s, t in neg]
    finally:
        globals()["_broad_object_veto"] = orig
        globals()["_entity_mgmt_veto"] = orig2
    if neg:
        ck("M 变异（短路否决）后负例全部复活 ⇒ 否决真在被算", all(back), str(back))
    orig_j = globals()["_is_junk_trig"]
    globals()["_is_junk_trig"] = lambda w: False          # 变异：短路垃圾否决
    try:
        junk_back = [hit(s, _sanitize(t))[0] for s, t, _ in nohit]
    finally:
        globals()["_is_junk_trig"] = orig_j
    if nohit:
        ck("M2 变异（短路垃圾否决）后 kami 假命中复活，垃圾否决真在被算",
           all(junk_back), str(junk_back))
    orig_x = globals()["_SEMANTIC_EXEMPT"]
    globals()["_SEMANTIC_EXEMPT"] = {p for p in orig_x if p[0] != "awaken-memory-system"}
    try:
        exempt_back = [hit(s, _sanitize(t))[0] for s, t, _ in exneg]
    finally:
        globals()["_SEMANTIC_EXEMPT"] = orig_x
    if exneg:
        ck("M3 变异（摘 awaken 豁免）后裸词素负例复活，豁免真在被算",
           all(exempt_back), str(exempt_back))
    orig_w = globals()["_WEAK_CHANNELS"]
    globals()["_WEAK_CHANNELS"] = set()             # 变异：短路强度分级（全判 strong）
    try:
        grade_back = [hit_detail(s, _sanitize(t))[3] for s, t, w in grade if w == "weak"]
    finally:
        globals()["_WEAK_CHANNELS"] = orig_w
    if grade_back:
        ck("M4 变异（清空弱通道表）后 weak 夹具全退化成 strong，分级真在被算",
           not any(grade_back), str(grade_back))
    # M5 非用户消息层（v3.3.0 刀4）：两层防御要分别证"各自兜得住 + 全废才复活"，
    #   只证一头=不知道另一头是不是摆设（PAT-142 实例②的病例形态正是"通知体→硬指令"）。
    orig_p = globals()["_NON_USER_PREFIXES"]
    orig_j2 = globals()["_is_junk_trig"]
    nu = nonuser
    try:
        globals()["_NON_USER_PREFIXES"] = ()                     # 只废前缀层
        only_junk = [hit(s, _sanitize(t))[0] for s, t, _ in nu]
        globals()["_is_junk_trig"] = lambda w: False             # 两层全废
        both_off = [hit(s, _sanitize(t))[0] for s, t, _ in nu]
    finally:
        globals()["_NON_USER_PREFIXES"] = orig_p
        globals()["_is_junk_trig"] = orig_j2
    if nu:
        ck("M5a 只废前缀层·垃圾词闸单独兜住（非单点依赖）",
           not any(only_junk), "复活 %s" % [t for t, a in zip(nu, only_junk) if a])
        ck("M5b 两层全废后通知复活 ⇒ 两层都真在被算（夹具非恒不命中）",
           all(a for a in both_off), str(both_off))
    if n_ck == 0:                        # 防"零断言=全绿"：一条都没跑到就不许报绿
        ck("回归实际执行的断言数>0", False, "当前面 BASE=%s 无夹具可跑" % BASE)
    print("自检结论：%s（实跑断言 %d 条）" % ("全绿 ✅" if ok else "有红 ❌（改表后未过回归=不得上线）", n_ck))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--gate-regression" in sys.argv[1:]:
        sys.exit(_gate_regression())
    import json as _j
    txt = sys.stdin.read() if not sys.stdin.isatty() else ""
    print(route(txt))
