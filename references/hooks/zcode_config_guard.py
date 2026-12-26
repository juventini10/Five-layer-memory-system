#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.4
# v1.4（2026-12-26·ZCode·postedit 先问后跑）：被编件先经聚合器 `--only-classify` 判三类——单件才在线跑
#   （60 秒上限·独立进程组·到点整组杀）；公共原语（同名多副本）全量回归要十几分钟，超宿主给这条钩子的
#   150 秒预算，改转后台跑、结果写 .rc 等下一轮回报；分类拿不到退回旧法但带上限。红报告同时写 stderr
#   （本端只把 stderr 回给模型）。另：BASELINE 的 SessionStart 补 ups_receipt_check；Stop 段支持聚合器承载。
#   病历：2026-12-26 实录 `hook.run.failed outcome=timed_out durationMs=150000`，改一次 hook_protocol.py 白等 150 秒。
#   前值 v1.3（2026-12-20·ZCode·UPS 单出口聚合）：UPS 段只挂 `ups_aggregator.py --profile zcode` 时，
#   BASELINE 的十件由聚合器 ZCODE_PROVIDERS 名册承载（只读聚合器文件反推·⛔不 import·⛔不硬编码）；
#   挂的是别端 profile 或聚合器断链 ⇒ 仍判缺（不假绿）。前值 v1.2。
"""
zcode_config_guard.py — ZCode 专属守卫：配置完整性 + 钩子活性检测（防全端静默脱网）
====================================================================================
根因（2026-08-22 立·皮叔令"各端都做了特性化专属守卫·ZCode 也要"）：
  ZCode 区别于其他端的特性=客户端 GUI 管理 ~/.zcode/cli/config.json（插件启停状态
  会整体写回该文件）——hooks 配置有被客户端重写丢失的真实风险。配置丢失=ZCode 端
  12 条布洛陀守卫全部静默脱网（所有审计假绿），且无任何报警。对齐 DSH/LobsterAI/
  Trae Work 专属守卫先例（会话层异常检测），ZCode 的独有窗口=配置层+钩子活性层。

子命令：
  check     比对 config.json hooks.events 与基准 12 条（UPS 3+Stop 9）→ 缺失列表；
            exit 0=完整 / 1=有缺失（明细 stdout）
  liveness  钩子活性检测：route_audit.jsonl 是否出现过 src:zcode（钩子真触发的机械
            证据）→ 首次观测记入状态文件；超过 STALE_DAYS 天未观测→告警（exit 1）
  hook      Stop 钩子模式：跑 check+liveness，丢失/过期→stdout 告警（注入下轮对话）；
            任何异常→exit 0 放行（守卫三纪律·报告制不拦截）
  postedit  PostToolUse 即时闸（matcher Edit|Write）：目标命中守卫家族文件
            （个人AI档案/{开发工具|脚本中心|数字分身}两层内 .py/.sh · 技能配置/*/scripts/*）
            → 跑聚合器 脚本中心/守卫/guard_selftest_check.py --only <被编件名> --strict
            → 红=exit 2 当场反馈"守卫被改坏"；⚪ 无自测约定=放行有痕（§12.4 三分支）
            （把 §3.0·5 纪律②"改守卫必跑聚合器"从文字纪律变物理闸——ZCode 是唯一
            有 PostToolUse 事件能承载的端；--only 单件=60s 宿主预算内的秒级反馈，
            全量 121s 超时吞反馈案见 §12.4/v1.2 根治注记）
  --self-test  十二用例（临时 config·不碰真配置·T11/T12 真调聚合器=执行腿终测）

v1.2（2026-11-03 根治轮·皮叔令「彻底根治」）：五处同轮——①根：BASE(=~) 误当档案根，
  AGGREGATOR/ROUTE_AUDIT 指 ~/开发工具 死路径（复现 rc=1 Popen 崩）→ 新增 ARCHIVE 分根；
  ②位：聚合器迁移漏改第5形态 → 真位 脚本中心/守卫/；③域：正则漏守卫家族子目录主战场
  （脚本中心/守卫/** 等，T6 夹具 assert 红=意图源早已尖叫）；④cmd_postedit 兜底兑现
  「异常→exit 0·绝不阻塞」自宣言（断链/异常显式报警不静默）；⑤夹具补 T9 生产真路径可达
  直测 + T10 死路径负例——旧夹具只测 env 注入态，生产死根自 2026-08-22 起闸从未真跑；
  ⑥ postedit 接聚合器 --only 三分支（聚合器 v0.3.6 同轮补做——registry v1.2.216 声称
  「--only 已落地」系文档虚报，主文件/.bak/发布库镜像全无此件；不补则本闸全量 121s>60s
  宿主预算，复活即再死于超时吞反馈案）。

设计原则（先例：card_id_guard 三模式 / route_unknown_unknown 失败放行）：
  - 失败默认放行（hook/postedit 异常→exit 0·绝不阻塞对话）
  - 只检测不修改（v0.1 不自动恢复配置——丢失时报告，由 AI/你从 git 哲学文件基准重建）
  - ZCODE_CONFIG env 可覆盖配置路径（自测用）

用法：
  python3 zcode_config_guard.py check
  python3 zcode_config_guard.py liveness
  python3 zcode_config_guard.py hook            # Stop 钩子挂装入口
  python3 zcode_config_guard.py postedit        # PostToolUse 挂装入口（stdin JSON）
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
__version__ = "v1.4"  # 机器可读版本位（2026-12-26·ZCode·postedit 先问后跑·三段承载判法）·与头注 version 同源
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(os.path.expanduser("~"))
ARCHIVE = BASE / "[记忆共享中心]"  # v1.2 根修正：本文件 L46 曾把 BASE(=~) 当档案根用——~/开发工具 物理不存在，
#   AGGREGATOR/ROUTE_AUDIT 两条腿自目录迁移起恒断链（postedit 实挂但执行腿从未真跑过·复现=Popen FileNotFoundError rc=1）。
#   ~/.zcode 系路径（CONFIG_DEFAULT/_state_file/哨兵）确属 HOME 根，不动——分根不分家。
CONFIG_DEFAULT = Path.home() / ".zcode" / "cli" / "config.json"


def _config_path():
    """动态读 env——模块级求值会让自测的 ZCODE_CONFIG 覆盖无效（T2 负例实证）。"""
    return Path(os.environ.get("ZCODE_CONFIG", str(CONFIG_DEFAULT)))
ROUTE_AUDIT_DEFAULT = ARCHIVE / "脚本中心" / "logs" / "route_audit.jsonl"  # v1.1 修子路径（scripts/→logs/）·v1.2 修根（BASE→ARCHIVE）·v1.3 修域（2026-11-17 归拢遗漏根治：台账 10-07 14:36 起迁居 脚本中心/logs，原「开发工具/Skill路由引擎/logs」是 08-22→10-07 的**历史段冻结副本**——is_file() 仍真⇒T9 假绿，活性腿拿 40 天前的账判活）
# 同名台账的并存根（迁移史）：新根排前，T9c 用 mtime 表决「谁还在写」，is_file() 只证「谁存在」
LEDGER_ROOTS = (ARCHIVE / "脚本中心" / "logs",
                ARCHIVE / "开发工具" / "Skill路由引擎" / "logs",
                ARCHIVE / "脚本中心" / "Skill路由引擎" / "logs")


def newest_ledger(roots=LEDGER_ROOTS, name="route_audit.jsonl"):
    """同名台账多根并存时取 mtime 最新者——活性判据不能是"文件在"，得是"文件还在长"。"""
    cand = [(r / name, (r / name).stat().st_mtime) for r in roots if (r / name).is_file()]
    return max(cand, key=lambda kv: kv[1])[0] if cand else None
UPS_AGGREGATOR = ARCHIVE / "脚本中心" / "内容创作" / "ups_aggregator.py"  # v1.3：UPS 单出口聚合器（zcode profile）
STOP_AGGREGATOR = ARCHIVE / "脚本中心" / "守卫" / "stop_hook_aggregator.py"  # v1.4：Stop 单入口聚合器（zcode profile）
AGGREGATOR = ARCHIVE / "脚本中心" / "守卫" / "guard_selftest_check.py"  # v1.2 位修正：迁移漏改第5形态（script_family_check 已注第4形态同判据：旧位件不存在=聚合器死闸）
# v1.4 postedit 先问后跑（2026-12-26）：分类（发现面）与单件在线回归各带上限，都短于宿主给这条钩子的 150 秒，
#   这样「异常→放行」这句承诺才轮得到本件自己兑现，而不是每次都被宿主掐掉。
# 两个上限用时现读 env（自测可调）：ZCODE_POSTEDIT_CLASSIFY_TIMEOUT（默认 30）、ZCODE_POSTEDIT_INLINE_TIMEOUT（默认 60）。


def _bg_dir():
    return Path(os.environ.get("ZCODE_POSTEDIT_BG", str(Path.home() / ".cache" / "zcode_postedit")))


def _run_killable(argv, cwd, timeout):
    """起子进程（独立进程组），到点整组杀掉。subprocess.run 的超时只杀直接子进程，
    聚合器再起的自测孙进程会留着继续烧 CPU。返回 (rc 或 None, 合并输出, 是否超时)。"""
    proc = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                            start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=timeout)
        return proc.returncode, out or "", False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            proc.kill()
        try:
            out, _ = proc.communicate(timeout=5)
        except Exception:
            out = ""
        return None, out or "", True


def _spawn_bg(name):
    """公共原语的全量回归转后台：单飞（已有一次在跑就不重叠起）。返回一句可读的去向。"""
    d = _bg_dir()
    d.mkdir(parents=True, exist_ok=True)
    lock = d / "running.lock"
    if lock.exists():
        try:
            pid = int(lock.read_text(encoding="utf-8").strip() or 0)
        except Exception:
            pid = 0
        if pid and pid != os.getpid():
            try:
                os.kill(pid, 0)
                return "已有一次全量回归在跑（pid %d），这次不重叠起" % pid
            except OSError:
                pass  # 死进程留下的锁，接着往下起
    log = d / ("%s_%s.log" % (time.strftime("%Y%m%d-%H%M%S"), name))
    try:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "bgrun", name, str(log)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, close_fds=True)
    except Exception as e:
        return "后台起不来（%s）→ 这次全量回归没跑，改完请手动跑" % type(e).__name__
    return "已转后台全量回归，跑完下一轮提示时回报；日志 %s" % log


def _queue_result(name, log_path, rc):
    """后台全量回归的结果进待报告队列（~/.zcode/hooks/pending_alert_feeder.py 在下一轮提示时送达）。
    只对当轮改动负责：红项与 known_reds.json 基线做差，只报新增红；存量红记为基线不重复报，消失了的报一句。
    （2026-12-26 全量 291 项有 14 项存量红：备份件、包面副本、他端的件——不差分的话每改一次原语都报一遍别人的旧债。）
    写失败静默，不留半截。"""
    try:
        q = os.environ.get("ZCODE_PENDING_ALERTS") or str(Path.home() / ".zcode" / "pending_alerts.jsonl")
        reds = []
        try:
            for line in open(log_path, encoding="utf-8", errors="replace"):
                s = line.strip()
                if s.startswith("❌") and "::" in s:
                    reds.append(s.split("::")[0].strip())
        except Exception:
            pass
        base_path = str(_bg_dir() / "known_reds.json")  # 基线固定放后台目录（生产日志也都在这里）
        try:
            known = json.loads(open(base_path, encoding="utf-8").read()) if os.path.isfile(base_path) else None
        except Exception:
            known = None
        first = known is None
        known = set(known or [])
        new = [r for r in reds if r not in known]
        gone = sorted(known - set(reds))
        try:
            os.makedirs(os.path.dirname(base_path), exist_ok=True)
            with open(base_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(sorted(set(reds)), f, ensure_ascii=False, indent=1)
            os.replace(base_path + ".tmp", base_path)
        except Exception:
            pass
        if first and reds:
            kind, text = "green", "全量回归首次建立基线：存量红 %d 项已记录，之后只报新增。" % len(reds)
        elif new:
            kind, text = "critical", "全量回归新增红 %d 项：%s" % (len(new), " ｜ ".join(x[:170] for x in new[:5]))
        else:
            kind, text = "green", "全量回归无新增红。" + (("存量红 %d 项未变（基线）。" % len(reds)) if reds else "")
        if gone:
            text += " 存量红消失 %d 项。" % len(gone)
        if rc != 0 and not reds:
            kind, text = "critical", "全量回归 rc=%s 但没解析出红项行，见日志 %s" % (rc, log_path)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "source": "postedit_regression",
                                "name": name, "kind": kind, "rc": rc, "text": text},
                               ensure_ascii=False) + "\n")
    except Exception:
        pass


def cmd_bgrun(name, log_path):
    """后台全量回归的执行体（postedit 遇公共原语时另起·不占宿主预算）。
    结果写 <log>.rc，并进待报告队列；下一轮提示时由喂数件送达。"""
    d = os.path.dirname(log_path)
    os.makedirs(d, exist_ok=True)
    lock = os.path.join(d, "running.lock")

    def _finish(rc):
        _queue_result(name, log_path, rc)
        try:
            with open(log_path + ".rc", "w", encoding="utf-8") as f:
                f.write(str(rc))
        except Exception:
            pass
        try:
            if os.path.isfile(lock) and open(lock, encoding="utf-8").read().strip() == str(os.getpid()):
                os.remove(lock)
        except Exception:
            pass

    try:
        with open(lock, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        agg = os.environ.get("ZCODE_AGGREGATOR") or str(AGGREGATOR)  # 自测用桩覆盖
        with open(log_path, "w", encoding="utf-8") as fh:
            fh.write("[zcode_config_guard bgrun] %s 全量回归开始 name=%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), name))
            fh.flush()
            r = subprocess.run([sys.executable, agg, "--only", name, "--strict"],
                               cwd=os.path.dirname(agg), stdout=fh, stderr=subprocess.STDOUT, timeout=3600)
            _finish(r.returncode)
    except Exception as e:
        try:
            with open(log_path, "a", encoding="utf-8") as fh:
                fh.write("[zcode_config_guard bgrun] 异常 %s: %s\n" % (type(e).__name__, e))
        except Exception:
            pass
        _finish(1)
    return 0


def _route_audit():
    """动态读 env——模块级求值会让自测覆盖无效（T2 负例实证·同 _config_path 先例）。"""
    return Path(os.environ.get("ZCODE_ROUTE_AUDIT", str(ROUTE_AUDIT_DEFAULT)))


def _state_file():
    return Path(os.environ.get("ZCODE_GUARD_STATE", str(Path.home() / ".zcode" / "state" / "zcode_config_guard_state.json")))


# B1 加腿（2026-10-04·方案 v1.4 修正②·对齐 §二·十二 编排既有不新建）：活性哨兵多源
#   ①route_audit.jsonl src:zcode 记录（修路径后首次真实可用）②~/.zcode/cache/tail-inject/（session_tail 状态）
#   ③~/.zcode/cache/ttl-expiry/（ttl_expiry 状态）④~/.workbuddy/hooks/.heartbeats/（hook_protocol 心跳·
#   ⚠️ HB_DIR 硬编码 ~ 行→ZCode 五件心跳跨端共址写入 WB 目录——共享件他端在用·⛔不改只登记·其漂移绊线=guard_heartbeat_check）
SENTINEL_DIRS = [
    Path(os.environ.get("WORKBUDDY_CONFIG_DIR") or Path.home() / ".zcode") / "cache" / "tail-inject",
    Path(os.environ.get("WORKBUDDY_CONFIG_DIR") or Path.home() / ".zcode") / "cache" / "ttl-expiry",
    Path.home() / ".workbuddy" / "hooks" / ".heartbeats",
]
STALE_DAYS = 7  # 钩子活性：哨兵全静默超 N 天→过期告警（7 天内停摆=嫌疑·advisory 不拦截）

# 基准 14 条（真相源=布洛陀 01-通用规范 §二·七 13-Hook 清单的 ZCode 实挂口径·2026-08-22 部署
#   ·2026-08-29 增童灵双层 2 条：UPS 第4条=doenglingz_inject_prompt（W1/W3 注入）·Stop 第10条=doenglingz_guard_zcode（守护三查）。
#   ·2026-10-06 W1对账根治（你令SSOT归一）：Stop 第10条退役分叉改挂共脚本 doenglingz_guard.py --check --src zcode
#   （v1.2 会话级分账+transcript兜底·env双键端根~/.zcode·分叉留置不删）——本条兼作碰撞绊线：config 守卫行再被改写偏离此形态即报。
#   分身专属不计分母：分母 12 不变，实挂 13。比对用"脚本名+关键参数"子串（命令的绝对路径前缀允许变化）
#   ·2026-09-26 端修对齐（你令）：2026-09-12~09-23 增量 8 条此前只改 config 未同步 BASELINE（违升级纪律
#   "⛔只改 config 不改 BASELINE"）——按 config.json 2026-09-26 实读补录 Pre1+UPS5+Stop2，基准 14→22。
#   ·2026-09-30 补录（06 跨端适配 §1.6 挂载边界·Qoder CN 09-26 判例全端义务）：Stop 增两件档位/TSL
#   反查守卫 doenglingz_level_declare_guard + tsl_closeout_guard（此前只在 WB 挂=判据没接到本端执行链），
#   基准 22→24。分身专属不计分母口径不变。
BASELINE = {
    "PreToolUse": [
        # 2026-09-05 批6e 新增（edit_heading_guard·Edit结构行吞改拦截·4次实锤事故）
        "edit_heading_guard.py",
        # 2026-09-26 补录（Skill管辖目录写入门卫）
        "skill_write_gate_guard.py",
        # 2026-10-04 补录（A3-P0①·grep沙箱语法闸·内部记录·matcher=Bash 预过滤）
        "grep_sandbox_guard.py",
    ],
    "UserPromptSubmit": [
        "route_inject_prompt.py",
        "route_miss_feeder.py",
        "kb_inject_prompt.py",
        "doenglingz_inject_prompt.py",
        "position3_notify.py",
        # 2026-09-26 补录（2026-09-12 三层触发链 + 生态增量）
        "rule_fragment_inject.py",
        "session_tail_inject.py",
        "zcode_title_namer.py",
        "secret_key_guard.py",
        "ttl_expiry_guard.py",
        # 2026-10-02 你令退役（双树根治·设计消除）：同窗双章注入无审计价值——Stop 产树恒取
        #   last_window=上回合已呈报窗口（时序不可达本回合窗），注入恒为重复源。文件保留（他端本就未挂载）。
        # "tsl_echo_hook.py",  ← 2026-09-30 落地·2026-10-02 卸载
    ],
    "Stop": [
        "route_unknown_unknown.py",
        "audit_search_kb.py",
        "route_audit.py --src zcode",
        "route_guard_audit.py",
        # "l3_conclusion_guard.py",  ← 2026-09-05 你令永久关闭（Stop正则误判污染回复·伪确定性=反模式6/7）
        "card_id_guard.py",
        "feedback_detect.py",
        "rule_three_layer_guard.py",
        "doenglingz_guard.py --check --src zcode",  # 2026-10-06 SSOT归一换装（原 doenglingz_guard_zcode.py 分叉退役）
        # 2026-09-26 补录
        "delivery_boundary_guard.py",
        "manifest_registrar.py",
        # 2026-09-30 补录（06 §1.6 挂载边界·档位/TSL 反向对账·分身专属不计分母）
        "doenglingz_level_declare_guard.py",
        "tsl_closeout_guard.py",
        # 2026-10-02 你令退役（双树根治·设计消除·与 tsl_echo_hook 同轮）：产树文件在 echo 卸载后零消费者，
        #   且其 Stop 重跑 tsl_verify=同窗重复 stamp 行。树档案由 AI 自跑 tsl_verify 落（closeout 验真不受影响）。
        # "tsl_tree_hook.py",  ← 2026-09-30 落地·2026-10-02 卸载
        # 2026-10-04 补录（A3 接排挂载轮·附录A 接件①③：系统日志收口校验+三明智收尾三登记兜底）
        "systemlog_stophook_check.py",
        "triwich_closeout_guard.py",
        # 2026-10-04 补录（B3·Skill生态健康守卫·公共原语薄适配器·报告制）
        "zcode_skill_health_guard.py",
        # 2026-12-14 补录（跨端触发台账全量补齐·Stop自动记录触发与改判事件）
        "record_card_trigger.py",
    ],
    # 2026-10-04 补录（C1 轮·防丢面扩展：SS/Post 此前不在名册·客户端重写丢这两类无告警）
    "SessionStart": [
        "crossend_guard.py",
        "zcode_philosophy_parity_guard.py",
        "ups_receipt_check.py",  # 2026-12-26 补录（端内件·UPS 宿主收讫对账）
    ],
    "PostToolUse": [
        "zcode_config_guard.py",
    ],
    # 2026-10-04 补录（C2 失败留痕引擎·官方独有事件端内首用·愿景③）
    "PostToolUseFailure": [
        "zcode_failure_ledger.py",
    ],
}

# postedit 即时闸保护的守卫家族文件范围
#   v1.1 修存量断链（2026-10-04 全量自测翻出）：T6 夹具含 脚本中心/ 副本而正则漏该分支——
#   夹具=意图源（守卫家族全覆盖），补 脚本中心 两分支（镜像纳入闸·手工改镜像也触发聚合器回归）
#   v1.2 域修正（2026-11-03 根治轮）：守卫家族迁居子目录（脚本中心/守卫/**、脚本中心/分身/**、
#   数字分身/**、开发工具/*/）后旧正则只认 `X/直下`、`X/scripts/` 两形——主战场整体不匹配，
#   T6 夹具当场 assert 失败在案（自测 rc=1 无人见=执行腿零断言的债）。
#   新域与聚合器 [A] 发现面对齐：开发工具/脚本中心/数字分身 两层内 .py/.sh + 技能配置/*/scripts/。
GUARD_FILE_RE = re.compile(
    r"个人AI档案/((开发工具|脚本中心|数字分身)/[^/]+\.(py|sh)|(开发工具|脚本中心|数字分身)/[^/]+/[^/]+\.(py|sh)|技能配置/[^/]+/scripts/[^/]+\.(py|sh))$"
)


def load_hooks(config_path):
    try:
        d = json.loads(Path(config_path).read_text(encoding="utf-8"))
        return d.get("hooks", {}).get("events", {})
    except Exception:
        return {}


def _ups_carried(cmds):
    """UPS 段若只挂 `ups_aggregator.py --profile zcode`，从聚合器 ZCODE_PROVIDERS 名册反推被承载的脚本 basename。

    只读聚合器源文件（⛔不 import·⛔不硬编码名单——名单真源在聚合器）；聚合器断链或挂的是别端 profile → 空集（判缺，不假绿）。"""
    for c in cmds:
        m = re.search(r"([^\s'\";|&]*ups_aggregator\.py)", c or "")
        if not (m and "--profile zcode" in c):
            continue
        try:
            text = Path(os.path.expanduser(m.group(1))).read_text(encoding="utf-8", errors="replace")
            block = re.search(r"ZCODE_PROVIDERS\s*=\s*\[(.*?)\n\]", text, re.S)
            if block:
                names = re.findall(r"""["']([^"']+\.py)["']""", block.group(1))
                return {os.path.basename(p) for p in names}
        except Exception:
            pass
    return set()


def _stop_carried(cmds, agg_bn="stop_hook_aggregator"):
    """Stop 段若只挂 `stop_hook_aggregator.py --profile zcode`，从它的 ZCODE_PROVIDERS 名册反推被承载的命令串
    （脚本 basename＋关键参数）。与 _ups_carried 同一纪律：只读聚合器源文件，⛔不 import·⛔不硬编码名单；
    聚合器断链或挂的是别端 profile → 空集（判缺，不假绿）。
    v1.4 同一条腿也给工具前段用：agg_bn 换成 pretool_aggregator（它没有 --profile 参数，按文件名认）。"""
    need_profile = agg_bn == "stop_hook_aggregator"
    for c in cmds:
        m = re.search(r"([^\s'\";|&]*%s\.py)" % re.escape(agg_bn), c or "")
        if not (m and (("--profile zcode" in c) if need_profile else True)):
            continue
        try:
            text = Path(os.path.expanduser(m.group(1))).read_text(encoding="utf-8", errors="replace")
            block = re.search(r"ZCODE_PROVIDERS\s*=\s*\[(.*?)\n\]", text, re.S)
            if block:
                out = set()
                for line in block.group(1).splitlines():
                    mm = re.search(r"""["']([^"']+\.py)["']\s*,\s*\(([^)]*)\)""", line)
                    if not mm:
                        continue
                    args = re.findall(r"""["']([^"']*)["']""", mm.group(2))
                    out.add(os.path.basename(mm.group(1)) + ((" " + " ".join(args)) if args else ""))
                return out
        except Exception:
            pass
    return set()


def cmd_check():
    events = load_hooks(_config_path())
    cmds = {evt: [h.get("command", "") for e in events.get(evt, []) for h in e.get("hooks", [])]
            for evt in BASELINE}
    missing = []
    carried = _ups_carried(cmds.get("UserPromptSubmit", []))
    carried_stop = _stop_carried(cmds.get("Stop", []))
    carried_pre = _stop_carried(cmds.get("PreToolUse", []), "pretool_aggregator")
    for evt, needed in BASELINE.items():
        for sig in needed:
            if evt == "UserPromptSubmit" and sig in carried:
                continue   # v1.3：由 UPS 单出口聚合器承载（名册反推）
            if evt == "Stop" and any(sig in c for c in carried_stop):
                continue   # v1.4：由 Stop 单入口聚合器承载（名册反推·连关键参数一起比）
            if evt == "PreToolUse" and any(sig in c for c in carried_pre):
                continue   # v1.4：由工具前段单入口聚合器承载
            if not any(sig in c for c in cmds.get(evt, [])):
                missing.append(f"{evt}: {sig}")
    if missing:
        print("[ZCode配置守卫] ⚠️ hooks 缺失 " + str(len(missing)) + " 条：")
        for m in missing:
            print("  - " + m)
        print("恢复基准：见 守卫编写规范 §四 zcode_config_guard 行 / 01-通用规范 §二·七 ZCode 列")
        return 1
    total = sum(len(v) for v in BASELINE.values())
    ups = len(BASELINE["UserPromptSubmit"])
    pre = len(BASELINE.get("PreToolUse", []))
    stop = len(BASELINE["Stop"])
    via = f"（其中 UPS {len(carried)} 件由 ups_aggregator --profile zcode 承载）" if carried else ""
    n_stop = sum(1 for sig in BASELINE["Stop"] if any(sig in c for c in carried_stop))
    via_stop = f"（Stop {n_stop} 件由 stop_hook_aggregator --profile zcode 承载）" if carried_stop else ""
    n_pre = sum(1 for sig in BASELINE.get("PreToolUse", []) if any(sig in c for c in carried_pre))
    via_pre = f"（Pre {n_pre} 件由 pretool_aggregator 承载）" if carried_pre else ""
    print(f"[ZCode配置守卫] ✅ {total} 条 hooks 完整（Pre {pre} + UPS {ups} + Stop {stop}）{via}{via_stop}{via_pre}")
    return 0


def _sentinel_fresh(days=1):
    """哨兵目录任一文件 mtime < days 天 → (True, 证据路径)。"""
    cutoff = time.time() - days * 86400
    custom = os.environ.get("ZCODE_SENTINEL_DIRS", "")
    dirs = [Path(p) for p in custom.split(":") if p] if custom else SENTINEL_DIRS
    for d in dirs:
        try:
            if d.is_dir():
                for f in d.iterdir():
                    try:
                        if f.is_file() and f.stat().st_mtime >= cutoff:
                            return True, f
                    except OSError:
                        continue
        except OSError:
            continue
    return False, None


def cmd_liveness():
    # 源① route_audit 账本（src:zcode 记录·v1.1 修路径后首次真实可用）
    seen_at = None
    evidence = None
    ra = _route_audit()
    if ra.is_file():
        try:
            tail = subprocess.run(
                ["tail", "-n", "200", str(ra)],
                capture_output=True, text=True, timeout=10,
            ).stdout
            if '"src": "zcode"' in tail or '"src":"zcode"' in tail:
                seen_at = "recent"
                evidence = f"route_audit src:zcode"
        except Exception:
            pass
    # 源②③④ 哨兵目录（B1 加腿·任一文件 <24h 即在岗）
    fresh, ev = _sentinel_fresh(1)
    if fresh:
        seen_at = "recent"
        evidence = f"哨兵 {ev.parent.name}/{ev.name}"
    sf = _state_file()
    sf.parent.mkdir(parents=True, exist_ok=True)
    state = {}
    try:
        state = json.loads(sf.read_text(encoding="utf-8"))
    except Exception:
        pass
    if seen_at:
        state["last_seen"] = time.strftime("%Y-%m-%d %H:%M")
        state["last_evidence"] = evidence
        sf.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        print(f"[ZCode配置守卫] ✅ 钩子活性已实证（{evidence}·{state['last_seen']}）")
        return 0
    last = state.get("last_seen", "")
    if last:
        try:
            days = (time.time() - time.mktime(time.strptime(last, "%Y-%m-%d %H:%M"))) / 86400
            if days > STALE_DAYS:
                print(f"[ZCode配置守卫] ⚠️ 钩子活性过期：最近实证 {last}（>{STALE_DAYS}天）——查钩子是否真在跑")
                return 1
            print(f"[ZCode配置守卫] 🟡 钩子活性停摆嫌疑：全哨兵 24h 零新痕·最近实证 {last}（advisory·停摆≠休假·对齐新鲜度判据边界）")
            return 0
        except Exception:
            pass
    print("[ZCode配置守卫] 🟡 钩子活性未观测（全哨兵零记录）——新端冷启动正常·下次会话后复测")
    return 0


def cmd_hook():
    try:
        rc1 = cmd_check()
        rc2 = cmd_liveness()
        return 0  # 报告制：告警走 stdout 注入下轮，不拦截
    except Exception:
        return 0


def cmd_postedit():
    """PostToolUse 即时闸：守卫文件被编辑→自动聚合器回归→红=当场反馈。
    v1.2：兑现本文件自宣言「postedit 异常→exit 0·绝不阻塞对话」——旧实现 subprocess 裸奔，
    AGGREGATOR 死路径直接 Popen FileNotFoundError traceback rc=1（异常=阻塞且静默崩，承诺不成立）；
    现断链/异常显式报警后 return 0（⛔不静默放行——报警进 stdout）。
    v1.4（2026-12-26）：先问后跑——分类 empty 直接放行有痕；single 在线跑（带上限）；primitive 转后台；
    红报告同时写 stderr（本端只把 stderr 回给模型，只印 stdout 等于没告诉模型为什么）。"""
    try:
        if hasattr(sys.stdin, "reconfigure"): sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        return 0
    ti = payload.get("tool_input") or payload.get("toolInput") or {}
    fpath = ti.get("file_path") or ti.get("filePath") or ti.get("path") or ""
    if not GUARD_FILE_RE.search(str(fpath).replace("\\", "/")):
        return 0  # 非守卫家族文件：放行不跑（省时）
    if not AGGREGATOR.is_file():
        print(f"[ZCode守卫闸] 🚨 聚合器路径不可达：{AGGREGATOR}——闸自身断链（非守卫之罪），请核对真位后修复")
        return 0
    name = os.path.basename(str(fpath))
    argv = [sys.executable, str(AGGREGATOR)]
    cwd = str(AGGREGATOR.parent)
    rc_c, out_c, timed_c = _run_killable(argv + ["--only-classify", name], cwd,
                                         float(os.environ.get("ZCODE_POSTEDIT_CLASSIFY_TIMEOUT", "30")))
    m = re.search(r"^CLASSIFY mode=(empty|primitive|single)\b", out_c or "", re.M)
    mode = m.group(1) if m else None
    if mode == "empty":
        print(f"[ZCode守卫闸] ⚪ {name} 无在册自测夹具→放行有痕（§12.4 分支③·无自测≠测过了）")
        return 0
    if mode == "primitive":
        print(f"[ZCode守卫闸] 🧩 {name} 是公共原语（同名多副本），全量回归超宿主预算、不在线跑：{_spawn_bg(name)}")
        return 0
    if mode is None:
        why = "分类超时" if timed_c else "分类不可得"
        print(f"[ZCode守卫闸] ⚠️ {name} {why}（聚合器版本旧或异常：{(out_c or '')[-120:].strip()}）→ 退回按单件在线跑")
    inline = float(os.environ.get("ZCODE_POSTEDIT_INLINE_TIMEOUT", "60"))
    rc, out, timed_out = _run_killable(argv + ["--only", name, "--strict"], cwd, inline)
    if timed_out:
        print(f"[ZCode守卫闸] ⚠️ {name} 单件回归超 {inline:.0f} 秒，已整组终止→放行不阻塞·断言未跑完≠断言通过")
        return 0
    if rc is None:
        print(f"[ZCode守卫闸] ⚠️ 聚合器调用异常→放行不阻塞·断言未跑≠断言通过：{(out or '').strip()[-160:]}")
        return 0
    _out = out or ""
    if rc != 0:
        lines = [f"[ZCode守卫闸] 🚨 你刚编辑了守卫文件 {name}，聚合器回归红了（--only 单件）："]
        for line in _out.splitlines():
            if line.startswith("❌") or "红" in line:
                lines.append("  " + line)
        lines.append("请修复到全绿再收工（守卫编写规范 §3.0·5 纪律②·此闸为其机械化）")
        for line in lines:  # stdout 照旧；stderr 是模型真正看得到的那一路
            print(line)
            print(line, file=sys.stderr)
        return 2
    if "⚪ 单件未命中" in _out:
        print(f"[ZCode守卫闸] ⚪ {name} 无在册自测夹具→放行有痕（§12.4 分支③·无自测≠测过了）")
    else:
        print(f"[ZCode守卫闸] ✅ {name} 编辑后聚合器回归通过（--only 单件·秒级）")
    return 0


def self_test():
    import tempfile
    ok = 0
    with tempfile.TemporaryDirectory() as td:
        cfg = Path(td) / "config.json"
        # T1 完好配置→check 过（命令=sig 本身·保证子串匹配）
        good = {"hooks": {"enabled": True, "events": {
            evt: [{"hooks": [{"type": "command", "command": f"python3 /x/{sig}"}]} for sig in sigs]
            for evt, sigs in BASELINE.items()}}}
        cfg.write_text(json.dumps(good), encoding="utf-8")
        os.environ["ZCODE_CONFIG"] = str(cfg)
        assert cmd_check() == 0, "T1"
        ok += 1; print("✅ T1 完好配置过")
        # T2 缺一条（Stop 列表去尾项）→check 报
        bad = json.loads(json.dumps(good))
        bad["hooks"]["events"]["Stop"] = bad["hooks"]["events"]["Stop"][:-1]
        cfg.write_text(json.dumps(bad), encoding="utf-8")
        assert cmd_check() == 1, "T2"
        ok += 1; print("✅ T2 缺条检出")
        # T3 全丢→12 条全报
        cfg.write_text(json.dumps({"hooks": {"enabled": True, "events": {}}}), encoding="utf-8")
        rc = cmd_check()
        assert rc == 1, "T3"
        ok += 1; print("✅ T3 全丢检出")
        # T4 坏 JSON→不崩（空 events 处理）
        cfg.write_text("not-json", encoding="utf-8")
        assert cmd_check() == 1, "T4"
        ok += 1; print("✅ T4 坏配置不崩")
        # T13 v1.3 UPS 段只挂聚合器（--profile zcode）→ 十件由名册承载，不报缺
        assert UPS_AGGREGATOR.is_file(), f"T13 聚合器不可达: {UPS_AGGREGATOR}"
        agg = json.loads(json.dumps(good))
        agg["hooks"]["events"]["UserPromptSubmit"] = [{"hooks": [{"type": "command", "command":
            "python3 %s UserPromptSubmit --profile zcode --hook-protocol=json" % UPS_AGGREGATOR}]}]
        cfg.write_text(json.dumps(agg), encoding="utf-8")
        assert cmd_check() == 0, "T13"
        ok += 1; print("✅ T13 UPS 单出口聚合承载不报缺")
        # T14 负例：挂的是别端 profile → 本端十件仍判缺（⛔不拿别端名册冒充本端承载）
        other = json.loads(json.dumps(agg))
        other["hooks"]["events"]["UserPromptSubmit"][0]["hooks"][0]["command"] = \
            "python3 %s UserPromptSubmit --profile qodercn --hook-protocol=json" % UPS_AGGREGATOR
        cfg.write_text(json.dumps(other), encoding="utf-8")
        assert cmd_check() == 1, "T14"
        ok += 1; print("✅ T14 别端 profile 不冒充本端承载")
        # T15 负例：聚合器路径断链 → 名册读不到 → 仍判缺（不假绿）
        broken = json.loads(json.dumps(agg))
        broken["hooks"]["events"]["UserPromptSubmit"][0]["hooks"][0]["command"] = \
            "python3 /nonexistent/ups_aggregator.py UserPromptSubmit --profile zcode --hook-protocol=json"
        cfg.write_text(json.dumps(broken), encoding="utf-8")
        assert cmd_check() == 1, "T15"
        ok += 1; print("✅ T15 聚合器断链不假绿")
        # T21 v1.4 Stop 段只挂聚合器（--profile zcode）→ 十六条签名由名册承载，不报缺
        assert STOP_AGGREGATOR.is_file(), f"T21 聚合器不可达: {STOP_AGGREGATOR}"
        stp = json.loads(json.dumps(good))
        stp["hooks"]["events"]["Stop"] = [{"hooks": [{"type": "command", "command":
            "python3 %s --profile zcode" % STOP_AGGREGATOR}]}]
        cfg.write_text(json.dumps(stp), encoding="utf-8")
        assert cmd_check() == 0, "T21"
        ok += 1; print("✅ T21 Stop 单入口聚合承载不报缺")
        # T22 负例：Stop 聚合器断链 → Stop 判缺（不假绿）
        broken_stp = json.loads(json.dumps(stp))
        broken_stp["hooks"]["events"]["Stop"][0]["hooks"][0]["command"] = \
            "python3 /nonexistent/stop_hook_aggregator.py --profile zcode"
        cfg.write_text(json.dumps(broken_stp), encoding="utf-8")
        assert cmd_check() == 1, "T22"
        ok += 1; print("✅ T22 Stop 聚合器断链不假绿")
        # T23/T24 v1.4 工具前段只挂聚合器 → 三条签名由名册承载；断链则判缺
        PRE_AGG = ARCHIVE / "脚本中心" / "守卫" / "pretool_aggregator.py"
        assert PRE_AGG.is_file(), f"T23 聚合器不可达: {PRE_AGG}"
        prej = json.loads(json.dumps(stp))
        prej["hooks"]["events"]["PreToolUse"] = [{"matcher": "Write|Edit|Bash|MultiEdit", "hooks": [{"type": "command", "command":
            "python3 %s" % PRE_AGG, "timeoutMs": 15000}]}]
        cfg.write_text(json.dumps(prej), encoding="utf-8")
        assert cmd_check() == 0, "T23"
        ok += 1; print("✅ T23 工具前段单入口聚合承载不报缺")
        preb = json.loads(json.dumps(prej))
        preb["hooks"]["events"]["PreToolUse"][0]["hooks"][0]["command"] = "python3 /nonexistent/pretool_aggregator.py"
        cfg.write_text(json.dumps(preb), encoding="utf-8")
        assert cmd_check() == 1, "T24"
        ok += 1; print("✅ T24 工具前段聚合器断链不假绿")
        # T5 postedit 非守卫文件→放行不跑聚合器
        import io as _io
        sin = json.dumps({"tool_input": {"file_path": "/tmp/普通文件.md"}})
        old = sys.stdin; sys.stdin = _io.StringIO(sin)
        try:
            assert cmd_postedit() == 0, "T5"
        finally:
            sys.stdin = old
        ok += 1; print("✅ T5 非守卫文件放行")
        # T6 守卫文件签名匹配
        m = GUARD_FILE_RE.search("/Users/x/[记忆共享中心]/脚本中心/card_id_guard.py")
        assert m, "T6"
        m2 = GUARD_FILE_RE.search("/Users/x/[记忆共享中心]/技能配置/system-logger/scripts/systemlog_watch.sh")
        assert m2, "T6b"
        ok += 1; print("✅ T6 守卫文件正则双例匹配")
        # T7 哨兵新鲜→活性实证（B1 加腿·env 覆盖走动态读）
        sent = Path(td) / "sents"; sent.mkdir()
        (sent / "x.heartbeat").write_text("1", encoding="utf-8")
        os.environ["ZCODE_SENTINEL_DIRS"] = str(sent)
        os.environ["ZCODE_GUARD_STATE"] = str(Path(td) / "guard_state.json")
        os.environ["ZCODE_ROUTE_AUDIT"] = str(Path(td) / "no_such.jsonl")
        assert cmd_liveness() == 0, "T7"
        ok += 1; print("✅ T7 哨兵新鲜→在岗实证")
        # T8 哨兵全旧+state 在→停摆嫌疑 advisory（报告制不拦截）
        old_t = time.time() - 3 * 86400
        os.utime(sent / "x.heartbeat", (old_t, old_t))
        assert cmd_liveness() == 0, "T8"
        ok += 1; print("✅ T8 停摆嫌疑→advisory 不拦截")
        # T9 v1.2 生产态真路径可达（执行腿前置断言——旧夹具全走 env 注入态，生产死根从未被 is_file 测到）
        assert AGGREGATOR.is_file(), f"T9 聚合器不可达: {AGGREGATOR}"
        assert ROUTE_AUDIT_DEFAULT.is_file(), f"T9b route_audit 不可达: {ROUTE_AUDIT_DEFAULT}"
        # T9c（2026-11-17 归拢遗漏批次·防假绿复发）：活性腿必须指向「还在长」的那本账——
        # 旧根历史副本 is_file() 亦真，只测存在=拿 40 天前的账判活（本件 10-07→11-17 实证病形）
        _newest = newest_ledger()
        assert _newest == ROUTE_AUDIT_DEFAULT, f"T9c 活性腿指错根: 默认 {ROUTE_AUDIT_DEFAULT} ≠ 最新 {_newest}"
        ok += 1; print("✅ T9 生产真路径可达（聚合器+活性账本+最新根表决）")
        # T10 v1.2 负例：聚合器断链→报🚨并放行（兑现「异常→exit 0 不静默不崩」自宣言）
        _old_ag = globals()["AGGREGATOR"]
        globals()["AGGREGATOR"] = Path(td) / "no_such_aggregator.py"
        sin2 = json.dumps({"tool_input": {"file_path": "/Users/x/[记忆共享中心]/脚本中心/card_id_guard.py"}})
        old = sys.stdin
        sys.stdin = _io.StringIO(sin2)
        buf = _io.StringIO()
        import contextlib
        try:
            with contextlib.redirect_stdout(buf):
                rc10 = cmd_postedit()
        finally:
            sys.stdin = old
            globals()["AGGREGATOR"] = _old_ag
        assert rc10 == 0 and "路径不可达" in buf.getvalue(), "T10"
        ok += 1; print("✅ T10 死聚合路径→报警放行不崩（负例）")
        # T11/T12 v1.2 聚合器 --only 三分支真调用（执行腿终测·此前夹具只测到 regex 为止）
        _agg = str(AGGREGATOR)
        r11 = subprocess.run([sys.executable, _agg, "--only", "evidence_guard.py", "--strict"],
                             capture_output=True, text=True, timeout=120)
        assert r11.returncode == 0 and ("单件模式" in (r11.stdout or "")), f"T11 rc={r11.returncode} out={(r11.stdout or '')[:120]}"
        ok += 1; print("✅ T11 --only 单件真跑通过（聚合器执行腿实证）")
        r12 = subprocess.run([sys.executable, _agg, "--only", "zzz_no_such_guard.py", "--strict"],
                             capture_output=True, text=True, timeout=120)
        assert r12.returncode == 0 and "⚪ 单件未命中" in (r12.stdout or ""), f"T12 rc={r12.returncode}"
        ok += 1; print("✅ T12 --only 0 命中→⚪ 放行有痕（不判红不假绿）")
        # T16–T20 v1.4 先问后跑（桩聚合器按被编件名前缀回报分类，不跑真回归）
        stub = Path(td) / "stub_agg.py"
        stub.write_text(
            "import sys, time\n"
            "a = sys.argv[1:]\n"
            "flag = '--only-classify' if '--only-classify' in a else '--only'\n"
            "name = a[a.index(flag) + 1]\n"
            "if flag == '--only-classify':\n"
            "    mode = 'primitive' if name.startswith('prim') else ('empty' if name.startswith('none') else 'single')\n"
            "    print('CLASSIFY mode=%s hits=1 name=%s' % (mode, name))\n"
            "    sys.exit(0)\n"
            "if name.startswith('slow'):\n"
            "    time.sleep(30)\n"
            "if name.startswith('red'):\n"
            "    print('❌ 桩：断言红')\n"
            "    sys.exit(1)\n"
            "print('🔍 单件模式 --only ' + name)\n", encoding="utf-8")
        _old_ag2 = globals()["AGGREGATOR"]
        globals()["AGGREGATOR"] = stub
        os.environ["ZCODE_AGGREGATOR"] = str(stub)
        os.environ["ZCODE_POSTEDIT_BG"] = str(Path(td) / "bg")
        os.environ["ZCODE_POSTEDIT_INLINE_TIMEOUT"] = "2"
        zq = Path(td) / "zq.jsonl"
        os.environ["ZCODE_PENDING_ALERTS"] = str(zq)

        def _pe(fname):
            """按宿主形态喂一次 postedit：回 (rc, stdout, stderr)。"""
            old = sys.stdin
            sys.stdin = _io.StringIO(json.dumps({"tool_input": {
                "file_path": "/Users/x/[记忆共享中心]/脚本中心/" + fname}}))
            bo, be = _io.StringIO(), _io.StringIO()
            try:
                with contextlib.redirect_stdout(bo), contextlib.redirect_stderr(be):
                    r = cmd_postedit()
            finally:
                sys.stdin = old
            return r, bo.getvalue(), be.getvalue()

        try:
            r, o, _e = _pe("none_x.py")
            assert r == 0 and "无在册自测夹具" in o, f"T16 rc={r} out={o[:80]}"
            ok += 1; print("✅ T16 分类 empty→放行有痕·不跑回归")
            r, o, _e = _pe("single_x.py")
            assert r == 0 and "回归通过" in o, f"T17 rc={r} out={o[:80]}"
            ok += 1; print("✅ T17 分类 single→在线单件回归通过")
            r, o, e = _pe("red_x.py")
            assert r == 2 and "回归红了" in e, f"T18 rc={r} stderr={e[:80]}"
            ok += 1; print("✅ T18 单件回归红→exit 2 且理由进 stderr")
            t0 = time.time()
            r, o, _e = _pe("slow_x.py")
            dt = time.time() - t0
            assert r == 0 and "整组终止" in o and dt < 12, f"T19 rc={r} dt={dt:.1f} out={o[:80]}"
            ok += 1; print("✅ T19 单件超时→整组终止→放行不阻塞（实测 %.1f 秒）" % dt)
            r, o, _e = _pe("prim_x.py")
            rcfile = None
            for _ in range(40):
                cands = list((Path(td) / "bg").glob("*.rc")) if (Path(td) / "bg").is_dir() else []
                if cands and zq.is_file():
                    rcfile = cands[0]
                    break
                time.sleep(0.25)
            _rcv = rcfile.read_text(encoding="utf-8").strip() if rcfile else None
            _qr = [json.loads(l) for l in zq.read_text(encoding="utf-8").splitlines() if l.strip()] if zq.is_file() else []
            assert (r == 0 and "公共原语" in o and _rcv == "0" and len(_qr) == 1
                    and _qr[0].get("source") == "postedit_regression" and _qr[0].get("kind") == "green"), \
                f"T20 rc={r} out={o[:80]} rcfile={_rcv} queue={_qr}"
            ok += 1; print("✅ T20 分类 primitive→转后台·跑完落 .rc 并把结果送进待报告队列（不占宿主预算）")
        finally:
            globals()["AGGREGATOR"] = _old_ag2
            for k in ("ZCODE_AGGREGATOR", "ZCODE_POSTEDIT_BG", "ZCODE_POSTEDIT_INLINE_TIMEOUT", "ZCODE_PENDING_ALERTS"):
                os.environ.pop(k, None)
    for k in ("ZCODE_SENTINEL_DIRS", "ZCODE_GUARD_STATE", "ZCODE_ROUTE_AUDIT"):
        os.environ.pop(k, None)
    print(f"自测结果: {ok}/24 通过")
    return 0 if ok == 24 else 1


def main():
    sub = sys.argv[1] if len(sys.argv) > 1 else "check"
    if sub == "check":
        sys.exit(cmd_check())
    if sub == "liveness":
        sys.exit(cmd_liveness())
    if sub == "hook":
        sys.exit(cmd_hook())
    if sub == "postedit":
        sys.exit(cmd_postedit())
    if sub == "bgrun":
        sys.exit(cmd_bgrun(sys.argv[2], sys.argv[3]))
    if sub == "--self-test":
        sys.exit(self_test())
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
