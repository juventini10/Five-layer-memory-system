#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_triwich_stall_disposition.py — 红级滞留必须有出口（seal v1.6.9 · 2026-12-25 皮叔令「✓」）

病名：v1.6.6 给「滞留升级红行」写了处置义务（键文件 `滞留处置：` 行），但**零脚本读那一行**——
规则有文本无消费者＝没规则（#C0145 告警没人接≠机制没抓到 / #C091 无人消费的记录是死数据 /
#S1151 先定规则带消费方）。红行每轮显形、AI 每轮写一句理由，下一轮照样不动，账上看不出来。

本夹具把那条义务变成有牙的封口前置闸，双向取证：
报警向（缺出口必红）：S2 无行 / S4 有行不点名 / S5 点错卡号 / S8 无键文件
守恒向（合法不误伤）：S1 无红卡 / S3 点名齐 / S7 理由烂但点名（本腿只判点名，⛔不评理由质量）
自证向：S6 封口核验⛔写留痕（否则"验一次"冒充"今天筛过一轮"，污染连击计数）
        S9 筛查腿与封口腿同尺（同份卡面，两侧 red 计数必须一致）
        S11 真销账（resolve）后拦截解除——出口不是文字游戏
        S12 卡面不可达=独立状态 SKIP（⛔冒充 red=0，也⛔做成封口死锁）

纪律同 test_key_link：全部落点 env 隔离，真链/真台账/真卡面零污染（S10 断言）。
末行措辞受 run.sh 绿正则约束（须含「N/N 通过」）。
"""
try:
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass
import sys, os, subprocess, tempfile, json
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, ".."))
SEAL = os.path.join(SKILL, "scripts", "triwich_seal.py")
PY = sys.executable
REAL_CHAIN = os.path.join(SKILL, "scripts", "seal.log")
REAL_LEDGER = os.path.join(SKILL, "scripts", "followup_ledger.log")
ROOM_SRC = os.path.join(SKILL, "references", "decision-room.md")
FAIL = 0
TOTAL = 0

CARD = """## FU-263 · 状态:{status}
- 任务：夹具卡·验证红级滞留出口（⛔现网数据）
- 预测：本腿只对点名，不对理由
- 回访窗口：7天
- 判假方式：若键文件未点名仍能封口＝判据失效
- 到期日：{deadline}
- 到期默认：no-op（停·等人工）
- 登记：2026-12-18 10:00 · 会话:Qoder Desktop:fixture · 深度L1
"""


def day(offset):
    return (datetime.now() + timedelta(days=offset)).strftime("%Y-%m-%d")


def build(tmp, deadline_off=-5, ledger_offs=(-4, -3, -2), seq="263"):
    """隔离三件套：卡面（超期）+ 留痕（连续在场）+ 空链。ledger_offs=[] 则无滞留史。"""
    room = os.path.join(tmp, "dr.md")
    with open(room, "w", encoding="utf-8") as fh:
        fh.write(CARD.format(status="待回访（超期未裁·夹具）", deadline=day(deadline_off)))
    ledger = os.path.join(tmp, "fl.log")
    with open(ledger, "w", encoding="utf-8") as fh:
        for off in ledger_offs:
            fh.write(json.dumps({"ts": "%sT09:00:00" % day(off), "count": 1,
                                 "seqs": [seq]}, ensure_ascii=False) + "\n")
    return room, ledger, os.path.join(tmp, "s.log")


def mkkey(tmp, ts, extra=""):
    p = os.path.join(tmp, "steps", "step0-determination-%s.md" % ts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("- **本轮键**:`%s`\n- **装载回执**:已读 pages/p05-assumption-gates.md @fixture\n%s内容A\n"
                 % (ts, extra))
    return p


def mkblock(tmp, name):
    p = os.path.join(tmp, name + ".txt")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("## L1 x 结果\n内容甲\n[🧠 三明智 L1 (批判验证) ✅ | %s | %s]\n" % (name, day(0)))
    return p


def run(tmp, args):
    env = dict(os.environ)
    env.update({"TRIWICH_SEAL_LOG": os.path.join(tmp, "s.log"),
                "TRIWICH_DECISION_ROOM": os.path.join(tmp, "dr.md"),
                "TRIWICH_FOLLOWUP_LEDGER": os.path.join(tmp, "fl.log"),
                "TRIWICH_HIST_DIR": os.path.join(tmp, "nohist")})
    r = subprocess.run([PY, SEAL] + args, capture_output=True, text=True, env=env)
    return r.returncode, r.stdout + r.stderr


def chain_rows(path):
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as fh:
        return len([x for x in fh if x.strip()])


def check(name, cond, note=""):
    global FAIL, TOTAL
    TOTAL += 1
    print(("PASS" if cond else "FAIL") + " " + name + ((" ← " + note) if (note and not cond) else ""))
    FAIL += (not cond)


def fp(path):
    import hashlib
    try:
        return hashlib.md5(open(path, "rb").read()).hexdigest()
    except OSError:
        return "MISSING"


def main():
    # 跑任何 subprocess 之前先取真档指纹（S10 的对照基线）
    snapshot = [(p, fp(p)) for p in (REAL_CHAIN, REAL_LEDGER, ROOM_SRC)]
    cases = [
        # (名称, 键文件附加行, 留痕天数, rc, 必现机器行, 是否期望入链)
        ("S1 无红卡（未超期）→ 放行且 red=0", "", [], None, "STALL-DISPOSITION:OK red=0", True, -60),
        ("S2 红卡+键文件无处置行 → 拒封", "", None, 1, "STALL-DISPOSITION:FAIL red=1 未点名=FU-263", False, -5),
        ("S3 红卡+点名 → 放行且已点名", "滞留处置：FU-263 不动，理由：等 FU-266 自然 Stop 观察\n", None,
         0, "STALL-DISPOSITION:OK red=1 已点名", True, -5),
        ("S4 有行但不点名（一句理由挡红）→ 仍拒", "滞留处置：不适用，理由：本轮任务与该卡无关\n", None,
         1, "未点名=FU-263", False, -5),
        ("S5 点了别的卡号 → 仍拒（⛔拿他卡冒充）", "滞留处置：FU-999 已 resolve\n", None,
         1, "未点名=FU-263", False, -5),
        ("S7 理由质量烂但已点名 → 放行（本腿只判点名）", "滞留处置：FU-263 不动，理由：懒得看\n", None,
         0, "已点名", True, -5),
    ]
    for name, extra, ledger_offs, want_rc, want_line, want_chain, deadline_off in cases:
        tmp = tempfile.mkdtemp(prefix="stalldisp_")
        offs = (-4, -3, -2) if ledger_offs is None else ledger_offs
        _, _, chain = build(tmp, deadline_off=deadline_off, ledger_offs=offs)
        before = chain_rows(chain)
        rc, out = run(tmp, ["record", "--tool", "Qoder Desktop",
                            "--text-file", mkblock(tmp, "case"),
                            "--key-file", mkkey(tmp, "20990101_00000" + str(TOTAL + 1), extra)])
        ok = (want_rc is None or rc == want_rc) and want_line in out and chain_rows(chain) == before + (1 if want_chain else 0)
        check(name, ok, "rc=%d 链+%d 输出=%s" % (rc, chain_rows(chain) - before, out.strip().replace("\n", " | ")[:150]))

    # S8 无键文件 + 有红卡 → 拒封（红行出口无法核验）
    tmp = tempfile.mkdtemp(prefix="stalldisp_")
    _, _, chain = build(tmp)
    rc, out = run(tmp, ["record", "--tool", "Qoder Desktop", "--text-file", mkblock(tmp, "nokey")])
    check("S8 红卡+无 --key-file → 拒封", rc == 1 and "无键文件可核" in out and chain_rows(chain) == 0,
          "rc=%d %s" % (rc, out.strip()[:120]))

    # S6 封口核验⛔写留痕：record 之后 fl.log 行数不变
    tmp = tempfile.mkdtemp(prefix="stalldisp_")
    _, ledger, chain = build(tmp)
    rows_before = chain_rows(ledger)
    rc, out = run(tmp, ["record", "--tool", "Qoder Desktop", "--text-file", mkblock(tmp, "noleak"),
                        "--key-file", mkkey(tmp, "20990101_000009", "滞留处置：FU-263 不动，理由：夹具\n")])
    check("S6 封口核验不污染留痕（fl.log 行数不变）",
          rc == 0 and chain_rows(ledger) == rows_before,
          "rc=%d 留痕 %d→%d" % (rc, rows_before, chain_rows(ledger)))

    # S9 两侧同尺：筛查腿 FOLLOWUP-STALL red 计数 == 封口腿 STALL-DISPOSITION red 计数
    tmp = tempfile.mkdtemp(prefix="stalldisp_")
    _, _, chain = build(tmp)
    rc_f, out_f = run(tmp, ["followup"])
    rc_r, out_r = run(tmp, ["record", "--tool", "Qoder Desktop", "--text-file", mkblock(tmp, "s9"),
                            "--key-file", mkkey(tmp, "20990101_000010")])
    f_red = ("red=" in out_f) and ("FOLLOWUP-STALL:RED" in out_f)
    r_red = "STALL-DISPOSITION:FAIL red=1 未点名=FU-263" in out_r
    check("S9 筛查腿与封口腿同数同一张卡", rc_f == 0 and f_red and rc_r == 1 and r_red,
          "followup rc=%d %s / record rc=%d" % (rc_f, [x for x in out_f.splitlines() if "FOLLOWUP-STALL" in x][:1], rc_r))

    # S11 真销账解除拦截（出口不是文字游戏）：拒封 → resolve → 同一键文件重跑即放行
    tmp = tempfile.mkdtemp(prefix="stalldisp_")
    room, ledger, chain = build(tmp)
    key = mkkey(tmp, "20990101_000011")
    blk = mkblock(tmp, "s11")
    rc1, out1 = run(tmp, ["record", "--tool", "Qoder Desktop", "--text-file", blk, "--key-file", key])
    rc_r, out_r = run(tmp, ["resolve", "263", "--bias", "B0", "--actual", "预测未破·卡已过期",
                            "--cause", "夹具卡无真实待办", "--fix", "登记即销", "--mechanism", "manual"])
    rc2, out2 = run(tmp, ["record", "--tool", "Qoder Desktop", "--text-file", blk, "--key-file", key])
    card_now = open(room, encoding="utf-8").read()
    check("S11 resolve 销账后拦截解除（红卡出队）",
          rc1 == 1 and "未点名=FU-263" in out1 and rc_r == 0
          and rc2 == 0 and "STALL-DISPOSITION:OK red=0" in out2
          and "状态:已回访" in card_now and chain_rows(chain) == 1,
          "rc1=%d resolve rc=%d %s / rc2=%d %s" % (rc1, rc_r, out_r.strip()[:60], rc2, out2.strip()[:90]))

    # S12 卡面不可达 = 独立状态名 SKIP（⛔冒充 red=0，也⛔把环境缺失做成封口死锁）
    tmp = tempfile.mkdtemp(prefix="stalldisp_")
    room, _, chain = build(tmp)
    os.remove(room)
    rc, out = run(tmp, ["record", "--tool", "Qoder Desktop", "--text-file", mkblock(tmp, "s12"),
                        "--key-file", mkkey(tmp, "20990101_000012")])
    check("S12 卡面缺失 → SKIP room-missing（非 OK red=0）且不误堵封口",
          rc == 0 and "STALL-DISPOSITION:SKIP room-missing" in out
          and "STALL-DISPOSITION:OK" not in out and chain_rows(chain) == 1,
          "rc=%d %s" % (rc, out.strip()[:130]))


    # S10 真档零污染：真链/真留痕/真卡面逐字节不变（所有 subprocess 都带 env 覆写才敢断言）
    now = {p: fp(p) for p, _ in snapshot}
    drift = [os.path.basename(p) for p, h in snapshot if now[p] != h]
    check("S10 真链/真留痕/真卡面逐字节未变", bool(snapshot) and not drift, "漂移=%s" % drift)

    print("%d/%d 通过" % (TOTAL - FAIL, TOTAL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
