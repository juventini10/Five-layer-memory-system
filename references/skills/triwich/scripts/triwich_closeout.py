#!/usr/bin/env python3
# REG: skip triwich Skill 包内收尾编排件（非脚本中心守卫族）·版本纪律走本 Skill CHANGELOG·先例=triwich_scan.py 同口径
# -*- coding: utf-8 -*-
"""
triwich_closeout.py — 三明智收尾四合一编排器（F10 减法主线 S1·皮叔2026-10-21批）
病根：收尾三登记+系统日志=四次分开作业，每次交接都是漏登/踩坑/摩擦点
     （实证：2026-09-17 漏FU登记、2026-09-15 采样漏行靠你点名、今日路径探路×2、
      今日 L1 轮封口链摩擦≈4min 占本轮 60%）。
原则：动作→证据是副产品，不是事后第二次作业；任一落点失败整链显形并盘点已完成面。

一条命令四落点+一道前置闸：
  ⓪ 翻页回执对账（page_receipt_guard·V3·缺回执在 seal 之前判红——伪造走不了封口）
  ① seal record（triwich_seal.py，同轮 --followup 等参数=FU卡登记，原生绑定复用）
  ② 采样台账追加一行（阶段A·§三）
  ③ 系统日志条目（append_log_entry.py --tool，8字段体自动生成）
用法：
  python3 triwich_closeout.py --tool Qoder CN --block-file /tmp/结论块.txt \
    --key-file steps/step0-determination-<ts>.md \
    --seal-args "--followup xx --predict xx --falsify xx --deadline 2026-11-30 --default no-op --window 30天 --depth L1" \
    --sampling "任务简述|卡点|深度匹配|需回访|已回访" --log-summary "一句话结论" [--dry-run]
约定：block-file 首版即须含签名行（今日教训内化：seal 拒无签名文本）。
--key-file：本轮键文件路径；`none:<理由>`=显式豁免（留痕可抽检，⛔静默放行）；
  缺省=自动取 cwd/steps/ 最新键文件——auto 兜"忘了传"，不兜"故意绕"（键根可由 TRIWICH_KEY_ROOT 覆盖·测试夹具隔离用·R0② 2026-10-21）。
--dry-run：全部落点指临时区（v1.10 起本开关**自己改道**：采样文件/系统日志目录/seal.log/followup 账/decision-room
  全部落到本次临时目录并覆盖调用方传入的 --sampling-file/--logdir；seal 侧走 os.environ 继承，
  调用方已显式设的 TRIWICH_* env 仍优先——夹具可自持隔离）。真盘零写入由 tests T4 负例钉住。
退出码：0=四落点全成；2=参数缺；3+=某落点失败（stderr 盘点已完成面，⛔静默半提交）。

版本 v1.10（2026-12-21 Qoder Desktop·本轮自犯实证）：`--dry-run` 从**空头开关**改为真改道。
  病名=参数定义了但代码零引用，而 docstring 承诺"全部落点指临时区"——按文档干跑一次即把
  seal 链（真链第 380 位）、FU 账（FU-265）、采样台账（两条同刻行）三处真盘写脏，
  与 PAT-038 同根（声明与实物之间缺一次回读）。回归钉=tests/test_triwich_closeout.py T4
  （显式传真路径 + --dry-run → 断言两文件字节不变且干跑盘点行显形）。
版本 v1.9（2026-12-02 Qoder Desktop 皮叔令「按符合愿景最优解彻底处理完毕」）：F7-a 阶段戳
  改落同目录 `stage_stamps.jsonl`，⛔再不动已封口键文件。病名=closeout 在 seal 记录键哈希
  之后 append 键文件，自己把刚验过的 linkcheck 改红（164847/171611/171109 三轮实测：closeout
  当场打印 OK，事后 linkcheck 恒 FAIL「封口后被改动」）——恒红判据会把真篡改淹成噪音。
  回归钉=tests/test_key_link.py K7（closeout 之后复跑 linkcheck 必须仍 OK）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys, os, re, json, glob, subprocess, datetime, tempfile, argparse

HOME = os.path.expanduser("~")
_SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = _SKILL_ROOT  # 2026-10-23 P10 根治：自我定位改 __file__ 推导；原拼 HOME/个人AI档案，包内脱敏成 [记忆共享中心] 后必失效
SEAL = os.path.join(SKILL, "scripts", "triwich_seal.py")
RECEIPT_GUARD = os.path.join(SKILL, "scripts", "page_receipt_guard.py")
SAMPLING_DEFAULT = os.path.join(os.path.expanduser("[记忆共享中心]"), "自定义层", "待完成工作", "阶段A采样清单-三明智4.0.md")
def _find_append_log():
    """2026-10-23 P10：system-logger 宿主件候选探测——未安装态（包内无此件）返回 None，由调用处降级直写。"""
    for c in (
        os.path.join(os.path.expanduser("[记忆共享中心]"), "技能配置", "system-logger", "scripts", "append_log_entry.py"),
        os.path.join(os.path.expanduser("[记忆共享中心]"), "脚本中心", "system-logger", "scripts", "append_log_entry.py"),
    ):
        if os.path.isfile(c):
            return c
    return None

APPEND_LOG = _find_append_log()

# ── 采样台账 seal 凭据自动化（v1.1.0·2026-10-25·MiniMax Code 端根治 S1 告警） ──
# 病：closeout 写采样行时**不带 seal 指纹** ⇒ triwich_closeout_guard 的 S1
#     （强凭据判定：台账须含本轮 seal 指纹）恒判 miss ⇒ 每轮真告警，
#     而手工补行＝每轮靠人记得 ⇒ 违背愿景①全自动化。
# 治法：closeout 写行时**自动带凭据** —— 指纹取 seal stdout（唯一权威），
#       链长取 seal.log 中本轮行的位次（与 guard._seal_identity 同口径：非空行计数）。
#       ⛔ 不编造：指纹取不到 ⇒ 不写凭据且显形（不填假 hex）。
SEAL_LOG = os.environ.get("TRIWICH_SEAL_LOG") or os.path.join(SKILL, "scripts", "seal.log")
_SEAL_HEX_RX = re.compile(r"seal=([0-9a-f]{16})")


def _seal_credential(seal_stdout):
    """返回 (hex, chain_len) 或 (None, None)。

    hex 权威源＝seal record 的 stdout（`已记录 seal=<16hex>（链长 N）`）。
    chain_len 取 seal.log 中**本轮那一行**的位次（非空行计数·与 guard 同口径），
    而非 stdout 里的链长 —— 后者按「已解析条目数」计，畸形行会与之产生偏差。
    本轮不是链尾时（他端并发封口），仍写本轮指纹 + 本轮位次 ⇒ 不冒领他人凭据。
    """
    m = _SEAL_HEX_RX.search(seal_stdout or "")
    hexv = m.group(1) if m else None
    if not hexv or not os.path.isfile(SEAL_LOG):
        return None, None
    try:
        lines = [l for l in open(SEAL_LOG, encoding="utf-8", errors="replace").read().split("\n") if l.strip()]
    except (IOError, OSError):
        return hexv, None
    for i, ln in enumerate(lines):
        parts = ln.split("|")
        if len(parts) >= 3 and parts[2] == hexv:
            return hexv, i + 1
    return hexv, None


def fail(step, done, msg):
    print("CLOSEOUT:FAIL @%s —— 已完成面: %s ｜%s" % (step, "→".join(done) or "无", msg), file=sys.stderr)
    sys.exit(3)

def resolve_key_file(arg):
    """返回 (路径|None豁免, 说明)；找不到且未显式豁免 → None+None 由调用方判红"""
    if arg:
        if arg.startswith("none:"):
            return None, "豁免(%s)" % arg[5:35]
        return arg, "显式键文件"
    # R0②（2026-10-21 卡轮28）：键根可 env 覆盖——此前夹具跑在真实工作区 cwd 时自动踩真盘最新键，
    #   T1/T3 随 cwd 红绿漂移（非竞态）。隔离面与 TRIWICH_SEAL_LOG/DECISION_ROOM 同族；缺省=生产语义 cwd 不变。
    root = os.environ.get("TRIWICH_KEY_ROOT") or os.getcwd()
    pat = os.path.join(root, "steps", "step0-determination-*.md")
    files = sorted(glob.glob(pat))
    if files:
        return files[-1], "auto取最新(%s)" % os.path.basename(files[-1])
    return "NOTFOUND", ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True)
    ap.add_argument("--block-file", required=True)
    ap.add_argument("--key-file", default="", help="本轮键文件；none:<理由>=显式豁免；缺省=cwd/steps 自动取最新（TRIWICH_KEY_ROOT 可改键根·夹具隔离用）")
    ap.add_argument("--seal-args", default="")
    ap.add_argument("--sampling", default="none", help="采样台账行内容（|分隔）；none=本轮不采（灰度豁免须 --no-sampling-reason）")
    ap.add_argument("--no-sampling-reason", default="")
    ap.add_argument("--log-summary", required=True, help="系统日志结论字段一句话")
    ap.add_argument("--sampling-file", default=SAMPLING_DEFAULT)
    ap.add_argument("--logdir", default="")
    ap.add_argument("--dry-run", action="store_true",
                    help="全部落点改指临时区（seal.log/decision-room/followup-ledger/采样/系统日志），真盘零写入；2026-12-21 起为真开关")
    a = ap.parse_args()
    done = []
    seal_stdout = ""

    # v1.10 干跑可达性锁（2026-12-21·Qoder Desktop·LRN-20261221-00x 自犯实证）：
    #   病名=「--dry-run 是空头开关」——本文件曾定义该参数却零引用（`grep -n a.dry_run` 无命中），
    #   docstring 第 24 行却承诺"全部落点指临时区"。调用方按文档行事 → seal 链/FU 账/采样台账
    #   三处真盘被"预演"写脏（实证：12-21 10:23 干跑入真链 380 位并留两条同刻采样行）。
    #   与 PAT-038 同根：文档声明与实物行为之间缺一次回读。修法=把承诺接到实现上，⛔改文档删承诺
    #   （承诺本身是对的，失效的是实现）。seal 侧靠 env 继承：subprocess.run 未显式传 env，改 os.environ 即达。
    if a.dry_run:
        _tmp = tempfile.mkdtemp(prefix="closeout_dryrun_")
        a.sampling_file = os.path.join(_tmp, "sampling.md")
        a.logdir = _tmp
        os.environ["TRIWICH_SEAL_LOG"] = os.path.join(_tmp, "seal.log")
        os.environ["TRIWICH_FOLLOWUP_LEDGER"] = os.path.join(_tmp, "followup.log")
        _dr = os.path.join(_tmp, "decision-room.md")
        if not os.environ.get("TRIWICH_DECISION_ROOM"):
            os.environ["TRIWICH_DECISION_ROOM"] = _dr
        _drp = os.environ["TRIWICH_DECISION_ROOM"]
        if not os.path.isfile(_drp):
            with open(_drp, "w", encoding="utf-8") as f:
                f.write("# 台账（干跑临时区）\n\n## 三、条目区\n")
        done.append("干跑隔离→%s" % _tmp)

    if not os.path.isfile(a.block_file):
        fail("block-file", done, "读不到 %s" % a.block_file)
    block = open(a.block_file, encoding="utf-8").read()
    if "三明智" not in block or "✅" not in block and "❌" not in block:
        fail("签名预检", done, "block-file 未含三明智签名行（✅/❌）——今日教训：seal 拒无签名文本，首版即带")

    # ⓪ 翻页回执对账（V3 接线：缺回执/指纹不符 → 在 seal 之前判红，done 面停在预检）
    kf, note = resolve_key_file(a.key_file)
    _kf_for_seal = kf if (kf and kf != "NOTFOUND") else None
    if kf == "NOTFOUND":
        fail("回执对账", done, "cwd/steps/ 无键文件且未显式传 --key-file——真载轮必有键；确属无键场景传 none:<理由> 留痕")
    if kf is None:
        done.append("回执对账:" + note)
    else:
        rg = [sys.executable, RECEIPT_GUARD, "--key-file", kf]
        r0 = subprocess.run(rg, capture_output=True, text=True)
        receipt = re.fullmatch(r"RECEIPT:(OK|SKIP-legacy) [^\r\n]+", r0.stdout.strip())
        if r0.returncode == 0 and receipt is not None:
            done.append("回执对账(%s·%s)" % (receipt.group(1), note))
        else:
            fail("回执对账", done, "键文件 %s ｜%s" % (kf, (r0.stderr or r0.stdout)[:220]))

    # ① seal record（FU 同轮绑定复用原生参数面；v1.2 键-链强互锁：--key-file 入链）
    cmd = [sys.executable, SEAL, "record", "--tool", a.tool, "--text-file", a.block_file]
    if _kf_for_seal is not None:
        cmd += ["--key-file", _kf_for_seal]
    if a.seal_args:
        import shlex
        cmd += shlex.split(a.seal_args)  # v1.0.1 自纠：手写 regex 拆参对含空格值必错拆，换标准库
    r = subprocess.run(cmd, capture_output=True, text=True)
    if "SEAL:OK" not in r.stdout and "已记录" not in r.stdout:
        fail("seal", done, (r.stdout + r.stderr)[:200])
    if "--followup" in a.seal_args and "FOLLOWUP:FAIL" in r.stdout:
        fail("FU登记", done, "seal 链已进但 FU 卡被拒：" + [l for l in r.stdout.splitlines() if "FOLLOWUP" in l][0][:160] + "（夹具环境须预置 TRIWICH_DECISION_ROOM 文件或去掉 --seal-args 中的 --followup）")
    seal_line = [l for l in r.stdout.splitlines() if "SEAL" in l or "FOLLOWUP" in l]
    seal_stdout = r.stdout  # v1.1.0：供采样行凭据提取（指纹唯一权威源）
    done.append("seal" + ("+FU" if "--followup" in a.seal_args else ""))

    # ①b 键-链互锁回读自证（v1.2·结果导向：linkcheck 现算==链载才认封）
    if _kf_for_seal is not None:
        rl = [sys.executable, SEAL, "linkcheck", "--key-file", _kf_for_seal]
        r1b = subprocess.run(rl, capture_output=True, text=True)
        if r1b.returncode != 0:
            fail("键链回读", done, "seal 已入链但 linkcheck 判红：" + (r1b.stdout + r1b.stderr)[:200])
        done.append("键链回读(linkcheck OK)")

    # ② 采样台账
    if a.sampling != "none":
        fields = a.sampling.count("|")
        if fields < 4:
            fail("sampling", done, "采样行须 ≥5 段（|分隔·任务|卡点|深度匹配|需回访|已回访），实得 %d 段" % (fields + 1))
        ts = datetime.datetime.now().strftime("%m-%d %H:%M")
        # v1.1.0（2026-10-25）：采样行**自动带 seal 凭据**（指纹+链长）
        # ⇒ triwich_closeout_guard S1 强凭据判定（台账须含本轮 seal 指纹）可命中
        # ⇒ 根治「每轮手工补行」的靠人记得结构（愿景①）。
        cred = ""
        hexv, clen = _seal_credential(seal_stdout)
        if hexv and clen:
            cred = " · seal %s（链长%d）" % (hexv, clen)
        elif hexv:
            cred = " · seal %s" % hexv
        # 末格并入（⛔不新增列：既有关数与 8 列表头的既存不一致不在本轮扩大）
        row = "| %s | %s%s |\n" % (ts, a.sampling, cred)
        with open(a.sampling_file, "a", encoding="utf-8") as f:
            f.write(row)
        # 落点自证：行数必须真+1
        now_n = sum(1 for _ in open(a.sampling_file, encoding="utf-8"))
        done.append("采样台账(+1行·总%d%s)" % (now_n, ("·带凭据" if cred else "·⚠无凭据")))
    else:
        if not a.no_sampling_reason:
            fail("sampling", done, "本轮不采须给 --no-sampling-reason（防静默漏登·0915/0917 判例）")
        done.append("采样豁免(%s)" % a.no_sampling_reason[:30])

    # ③ 系统日志（8字段体自动生成——工具字段留空由 append 机械补规范名）
    depth = re.search(r"三明智 (L[123])", block)
    body = "- **类型**：三明智收尾\n- **涉及文件**：%s\n- **结论**：%s\n- **来源**：🟢验证（closeout 一条命令四落点·回执可 grep）\n- **置信度**：🟢A\n" % (
        a.block_file, a.log_summary)
    if depth:
        body = "### 三明智 %s 收尾轮\n" % depth.group(1) + body
    # v1.0.3 判定改结果导向（夹具逮出：子脚本回执行不在其 stdout/stderr 任一流，读流判定必假红/假绿）
    lg_dir = a.logdir or os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "工作日志", "系统日志")
    lg_file = os.path.join(lg_dir, "系统日志_%s.md" % datetime.date.today().strftime("%Y-%m-%d"))
    mark = a.log_summary[:12]
    tail = ""
    if APPEND_LOG:
        cmd3 = [sys.executable, APPEND_LOG, "--tool", a.tool]
        if a.logdir:
            cmd3 += ["--logdir", a.logdir]
        r3 = subprocess.run(cmd3, input=body, capture_output=True, text=True)  # v1.0.2 修 text 模式 input 类型冲突（夹具 T1 逮出）
        tail = (r3.stdout + r3.stderr)[-120:]
    else:
        # 2026-10-23 P10：未安装态降级直写——system-logger 宿主件未随包，装机后自动走正式通道
        try:
            os.makedirs(lg_dir, exist_ok=True)
            prev = open(lg_file, encoding="utf-8").read() if os.path.isfile(lg_file) else ""
            with open(lg_file, "a", encoding="utf-8") as f:
                f.write(("\n" if prev and not prev.endswith("\n") else "") + body)
            tail = "（降级直写·system-logger 未就位）"
        except Exception as e:
            tail = "降级直写异常: %s" % e
    if not (os.path.isfile(lg_file) and mark in open(lg_file, encoding="utf-8").read()):
        fail("系统日志", done, "回读未见结论标记@%s ｜子进程尾:%s" % (lg_file, tail))
    done.append("系统日志(回读证实)")

    # F7-a（v4.10.0）：L3 耗时自动读数（v1.9 起落独立台账，⛔回写键文件）
    dur_note = ""
    if _kf_for_seal:
        _m = re.search(r"(\d{8})_(\d{6})", os.path.basename(_kf_for_seal))
        if _m:
            _st = datetime.datetime.strptime(_m.group(1) + _m.group(2), "%Y%m%d%H%M%S")
            _mins = int((datetime.datetime.now() - _st).total_seconds() // 60)
            # 病名（2026-12-02 Qoder Desktop 实测）：旧写法把阶段戳 append 回键文件，
            #   而 seal 链载的键哈希在 append 之前算好——closeout 自己打印「linkcheck OK」
            #   之后才把键文件改红，日后任何 linkcheck 对每一轮都恒判 FAIL（篡改报警自伤）。
            # 根治：戳落同目录 stage_stamps.jsonl（append-only·按 ts 可回查），键文件封口后一字节不动。
            try:
                _sp = os.path.join(os.path.dirname(os.path.abspath(_kf_for_seal)), "stage_stamps.jsonl")
                with open(_sp, "a", encoding="utf-8") as _f:
                    _f.write(json.dumps({"ts": _m.group(0),
                                         "closeout_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                         "minutes": _mins}, ensure_ascii=False) + "\n")
            except Exception:
                pass
            dur_note = " ｜用时=%dmin（F7a 自动读数·戳落 stage_stamps.jsonl）" % _mins
    print("CLOSEOUT:OK %s%s" % (" → ".join(done), dur_note))
    for l in seal_line: print("  ", l)
    return 0

if __name__ == "__main__":
    sys.exit(main())
