#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# qoderdesktop_rules_size_guard.py — 本端 rules 注入体积告警（Stop 链·报告制不阻断）
# version: v1.1（2026-11-11·皮叔令「待你 4 件符合愿景最优解根治处理」→ ③执法单位不再交你猜）
#   前版 v1.0（2026-11-11·皮叔令「✓」）
#
# Disease：官方 docs.qoder.com/user-guide/rules 明文「100,000 total characters across all active
#   rule files (excess content will be truncated)」——超限是**静默截断**：表现不是变慢，
#   是 AI 突然不认识你。此前无任何自动监控，只有"人记得去查"（违背愿景①）。
#   ⚠️单位陷阱（2026-11-11 本件首跑实证）：`LANG` 为空时 macOS `wc -m` 退化成字节计数，
#   本端 rules 字节 92,331 而真实 Unicode 字符仅 44,976——历史上按 `wc -m` 记的体积数全是字节。
#   官方说的是 characters，但**产品是否按字节执法无文档**。
#
# v1.1 根治：v1.0 留了开口项——"先知道执法单位是哪个，才知道这条告警算不算数"，
#   这是把不确定性留在人身上而不是机制上（违背愿景①）。改成：
#   ①两口径各自独立成线，各按自己的 100k 线取 90% 近线 / 95% 告警；
#   ②**双口径都算触限剩余天数，取更快的那个当决策口径**——无论产品按字符还是按字节执法，
#     显形都发生在真正触限之前，"单位未知"由人裁决变成机制内双保险；
#   ③三档分级：🔴 字符（官方声明单位）越 95% 线｜🟠 字节越 95% 线（口径未定但已进窗口）｜
#     🟡 任一口径进 90% 近线（每日首现·同一风险不每轮刷屏，醒目度靠稀缺不靠音量）。
#   阈值全 env 可覆盖，⛔不写死赌单边。
#
# Verdict：采样+阈值+异常才显形（监控自运转判据）。
#   ①每次 Stop 实算 ~/.qoder/rules/*.md 的字符量与字节量，追加一行历史（增速由此变成实测，⛔外推）
#   ②两口径均在近线以下：完全静默（零噪声·无产出）——但历史照记，采样与告警解耦，增速不断档
#   ③告警含双口径总量/各自余量与实测增速天数/最快口径裁定/最大单件归因。
#   恒 exit 0——提醒不阻断（#S1019）。
#
# 阈值：CHAR_ALARM/BYTE_ALARM 默认 95000（=100k 执法线的 95%·留一档人工瘦身窗口）；
#   CHAR_WARN/BYTE_WARN 默认 90000（=100k 线的 90%·近线预警）。env 覆盖名：
#   QODERDESKTOP_RULES_CHAR_MAX / _BYTE_MAX / _CHAR_WARN / _BYTE_WARN。

# 版本追溯登记（专项卡 §四 批 C·2026-12-06·Qoder Desktop）：值出处=转写本件 L4 既有声明 version: v1.1（并注前版 v1.0）；
#   本次变更＝仅把已声明版本落成机器可读位，⛔改判据⛔改 rc 契约⛔改自测逻辑。
__version__ = "v1.1"  # 登记于 2026-12-06

import io
import json
import os
import sys
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

RULES_DIR_DEFAULT = Path.home() / ".qoder" / "rules"
STATE_DEFAULT = Path.home() / ".qoder" / "state" / "rules_size_history.jsonl"
ALERT_STATE_DEFAULT = Path.home() / ".qoder" / "state" / "rules_size_alert_state.json"
CHAR_ALARM_DEFAULT = 95000
BYTE_ALARM_DEFAULT = 95000
CHAR_WARN_DEFAULT = 90000
BYTE_WARN_DEFAULT = 90000
PLATFORM_UNIT_LIMIT = 100000
SLOPE_WINDOW = 7


def _env_path(name, default):
    """动态读 env——模块级冻结会废掉夹具隔离（T2 先例）。"""
    return Path(os.environ.get(name, str(default)))


def _num(name, default):
    return int(os.environ.get(name, str(default)))


def char_alarm():
    return _num("QODERDESKTOP_RULES_CHAR_MAX", CHAR_ALARM_DEFAULT)


def byte_alarm():
    return _num("QODERDESKTOP_RULES_BYTE_MAX", BYTE_ALARM_DEFAULT)


def char_warn():
    return _num("QODERDESKTOP_RULES_CHAR_WARN", CHAR_WARN_DEFAULT)


def byte_warn():
    return _num("QODERDESKTOP_RULES_BYTE_WARN", BYTE_WARN_DEFAULT)


def measure(rules_dir):
    chars = bytes_ = 0
    per_file = []
    for f in sorted(rules_dir.glob("*.md")):
        try:
            b = f.read_bytes()
        except Exception:
            continue
        n_chars = len(b.decode("utf-8", errors="ignore"))
        chars += n_chars
        bytes_ += len(b)
        per_file.append((f.name, n_chars, len(b)))
    per_file.sort(key=lambda x: -x[2])
    return chars, bytes_, per_file


def _slope_per_day(samples, key):
    """近窗口实测增速；样本不足或时间跨度为 0 时返回 None（⛔拿单点冒充趋势）。"""
    use = samples[-SLOPE_WINDOW:]
    if len(use) < 2:
        return None
    first, last = use[0], use[-1]
    try:
        d0 = datetime.strptime(first["ts"], "%Y-%m-%d %H:%M:%S")
        d1 = datetime.strptime(last["ts"], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None
    days = (d1 - d0).total_seconds() / 86400.0
    if days <= 0:
        return None
    return (last[key] - first[key]) / days


def _eta(headroom, slope, unit):
    """单口径触限余量文案；增速不足不冒充趋势。"""
    if headroom <= 0:
        return f"⛔已越 100,000 {unit}线（余量 {headroom:,}）"
    if slope is None:
        return f"余 {headroom:,} {unit}·增速样本不足不外推天数"
    if slope <= 0:
        return f"余 {headroom:,} {unit}·近窗口未增长"
    return f"余 {headroom:,} {unit}·按实测增速 {slope:.0f}/天约 {headroom / slope:.0f} 天触限"


def _safe_days(headroom, slope):
    if slope is None or slope <= 0:
        return None
    if headroom <= 0:
        return 0.0
    return headroom / slope


def decide(chars, bytes_):
    """返回 (level, 简述)；level="" 表示静默。阈值全走函数，夹具可用 env 改写。"""
    if chars >= char_alarm():
        return "🔴", f"字符（官方声明单位）{chars:,} ≥ 告警线 {char_alarm():,}"
    if bytes_ >= byte_alarm():
        return "🟠", f"字节 {bytes_:,} ≥ 告警线 {byte_alarm():,}（字符 {chars:,} 尚未越线）"
    if chars >= char_warn() or bytes_ >= byte_warn():
        hits = []
        if bytes_ >= byte_warn():
            hits.append(f"字节 {bytes_:,} ≥ 近线 {byte_warn():,}")
        if chars >= char_warn():
            hits.append(f"字符 {chars:,} ≥ 近线 {char_warn():,}")
        return "🟡", "｜".join(hits)
    return "", ""


def _verdict(chars, bytes_, c_slope, b_slope):
    """把「执法单位未知」变成机制内的最坏情况兜底：取更快触限的口径当决策口径。"""
    if chars >= PLATFORM_UNIT_LIMIT:
        return ("裁定：🔴 **字符口径已越官方 100,000 线**——无论产品按哪个单位执法本端都在截断风险内，"
                "需立即瘦身（先动最大单件）")
    if bytes_ >= PLATFORM_UNIT_LIMIT:
        return (f"裁定：🔴 **字节口径已越 100,000**（字符口径 {chars:,} 未越）——"
                f"执法单位若是字节则已在截断区，按字节口径瘦身")
    c_days = _safe_days(PLATFORM_UNIT_LIMIT - chars, c_slope)
    b_days = _safe_days(PLATFORM_UNIT_LIMIT - bytes_, b_slope)
    if c_days is None or b_days is None:
        return ("裁定：增速样本不足，不做两口径快慢对比——以「任一口径进窗口即显形」兜底"
                "（⛔不拿单点外推冒充趋势）")
    if abs(c_days - b_days) < 1:
        return f"裁定：双口径约同速触限（字符 {c_days:.0f} 天 / 字节 {b_days:.0f} 天）——按任一口径排瘦身即可"
    if b_days < c_days:
        faster, fd, slower, sd = "字节", b_days, "字符", c_days
    else:
        faster, fd, slower, sd = "字符", c_days, "字节", b_days
    return (f"裁定：**最快触限口径 = {faster}（约 {fd:.0f} 天）**，{slower}口径约 {sd:.0f} 天"
            f"｜⚠️官方只声明 characters、未声明执法单位，故按更快的 {faster}口径排瘦身——"
            f"两口径都在真正触限之前显形，⛔不需要先确认单位")


def build_message(level, chars, bytes_, per_file, samples, now):
    c_slope = _slope_per_day(samples, "chars")
    b_slope = _slope_per_day(samples, "bytes")
    big = per_file[0] if per_file else ("-", 0, 0)
    b_share = f"{(big[2] / bytes_ * 100):.0f}%" if bytes_ else "0%"
    title = {
        "🔴": "rules 注入体积告警（字符口径越线）",
        "🟠": "rules 注入体积告警（字节口径越线·执法单位未定）",
        "🟡": "rules 注入体积近线预警（口径未定·双保险）",
    }[level]
    return (
        f"{level} **{title}**（{now}）：本端 `~/.qoder/rules/` 双口径实测 "
        f"**{chars:,} Unicode 字符 / {bytes_:,} UTF-8 字节**（共 {len(per_file)} 件）\n"
        f"   ├ 字符口径（官方声明单位）：{_eta(PLATFORM_UNIT_LIMIT - chars, c_slope, '字符')}\n"
        f"   ├ 字节口径（未声明·若按字节执法则同风险）：{_eta(PLATFORM_UNIT_LIMIT - bytes_, b_slope, '字节')}\n"
        f"   ├ {_verdict(chars, bytes_, c_slope, b_slope)}\n"
        f"   └ 最大单件 {big[0]} = {big[1]:,} 字符 / {big[2]:,} 字节（占字节总量 {b_share}）\n"
        "   风险=静默截断（不是变慢，是注入层丢内容）。瘦身先动最大单件，⛔不裁 core-soul/core-identity。"
    )


def _load_alert_state(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_alert_state(path, state):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        pass


def main():
    rules_dir = _env_path("QODERDESKTOP_RULES_DIR", RULES_DIR_DEFAULT)
    hist = _env_path("QODERDESKTOP_RULES_HISTORY", STATE_DEFAULT)
    alert_state = _env_path("QODERDESKTOP_RULES_ALERT_STATE", ALERT_STATE_DEFAULT)
    if not rules_dir.is_dir():
        return 0

    chars, bytes_, per_file = measure(rules_dir)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    samples = []
    if hist.exists():
        for line in hist.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                rec = json.loads(line)
                samples.append({
                    "ts": rec["ts"],
                    "chars": int(rec.get("chars", rec.get("total", 0))),
                    "bytes": int(rec.get("bytes", 0)),
                })
            except Exception:
                continue
    samples.append({"ts": now, "chars": chars, "bytes": bytes_})

    # 采样与告警解耦：静默日历史照记——增速靠实测，断档就退化成外推
    hist.parent.mkdir(parents=True, exist_ok=True)
    with open(hist, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": now, "chars": chars, "bytes": bytes_,
                             "files": len(per_file)}, ensure_ascii=False) + "\n")

    level, _reason = decide(chars, bytes_)
    if not level:
        return 0

    today = datetime.now().strftime("%Y-%m-%d")
    state = _load_alert_state(alert_state)
    if level == "🟡" and state.get("yellow_day") == today:
        return 0  # 近线预警每日首现；🔴/🟠 每轮显形（越线是进行时风险，不降频）
    if level == "🟡":
        state["yellow_day"] = today
        _save_alert_state(alert_state, state)

    print(build_message(level, chars, bytes_, per_file, samples, now))
    return 0


def selftest():
    """夹具端到端正例+负例，分母实算；全部跑在 tempfile，生产态零副作用。"""
    import tempfile

    checks = []
    keys = ["QODERDESKTOP_RULES_DIR", "QODERDESKTOP_RULES_HISTORY",
            "QODERDESKTOP_RULES_ALERT_STATE", "QODERDESKTOP_RULES_CHAR_MAX",
            "QODERDESKTOP_RULES_BYTE_MAX", "QODERDESKTOP_RULES_CHAR_WARN",
            "QODERDESKTOP_RULES_BYTE_WARN"]
    saved = {k: os.environ.get(k) for k in keys}
    tmp = Path(tempfile.mkdtemp(prefix="rules_guard_selftest_"))
    rules = tmp / "rules"
    rules.mkdir()
    hist = tmp / "hist.jsonl"
    os.environ.update({
        "QODERDESKTOP_RULES_DIR": str(rules),
        "QODERDESKTOP_RULES_HISTORY": str(hist),
        "QODERDESKTOP_RULES_ALERT_STATE": str(tmp / "alert.json"),
    })

    def set_sizes(target_chars, target_bytes):
        """构造双口径体积：cn 个汉字(3字节) + ascii 补位 → 字符=cn+pad，字节=3cn+pad。"""
        cn = (target_bytes - target_chars) // 2
        pad = max(0, target_chars - cn)
        (rules / "probe.md").write_bytes(("a" * pad + "错" * cn).encode("utf-8"))

    def run():
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main()
        return rc, buf.getvalue()

    try:
        # 1. 两口径均在近线以下 → 完全静默
        set_sizes(1000, 1200)
        rc, out = run()
        checks.append(("silent_below_warn", rc == 0 and out.strip() == ""))

        # 2. 字节进 90% 近线、字符远未进 → 🟡，且带口径裁定行
        set_sizes(40000, 92000)
        rc, out = run()
        checks.append(("yellow_byte_nearline", rc == 0 and out.startswith("🟡") and "裁定" in out))

        # 3. 同日同风险再跑 → 🟡 去重不刷屏
        rc, out = run()
        checks.append(("yellow_dedup_same_day", rc == 0 and out.strip() == ""))

        # 4. 静默/去重轮次里历史仍逐轮 +1（采样与告警解耦·3 轮 3 行）
        checks.append(("sampling_never_stops",
                       len(hist.read_text(encoding="utf-8").splitlines()) == 3))

        # 5. 字节 ≥ 95% 告警线、字符未越 → 🟠（不冒充已超限，也不因单位未定而静默）
        set_sizes(80000, 96000)
        rc, out = run()
        checks.append(("orange_byte_alarm",
                       rc == 0 and out.startswith("🟠") and not out.startswith("🔴")))

        # 6. 字符 ≥ 95% → 🔴，优先级高于 🟠（本例字节 99,000 也已进 🟠 区）
        set_sizes(96000, 99000)
        rc, out = run()
        checks.append(("red_char_alarm_wins", rc == 0 and out.startswith("🔴")))

        # 7. 负例：目录不存在 → 静默 exit 0
        os.environ["QODERDESKTOP_RULES_DIR"] = str(tmp / "nope")
        rc, out = run()
        checks.append(("missing_dir_silent", rc == 0 and out.strip() == ""))

        # 8. 负例：历史被清空（无增速样本）时不得外推天数（🟠 档不去重，必显形）
        os.environ["QODERDESKTOP_RULES_DIR"] = str(rules)
        hist.write_text("", encoding="utf-8")
        set_sizes(80000, 96000)
        rc, out = run()
        checks.append(("no_slope_no_eta_claim", "样本不足不外推天数" in out))
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    passed = sum(1 for _, ok in checks if ok)
    bad = [n for n, ok in checks if not ok]
    print(f"SELFTEST {'PASS' if not bad else 'FAIL'} ({passed}/{len(checks)})"
          + (f" failed={bad}" if bad else ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        try:
            sys.exit(selftest())
        except Exception:
            if os.environ.get("QODERDESKTOP_GUARD_DEBUG") == "1":
                raise
            print("SELFTEST CRASHED")
            sys.exit(1)
    try:
        sys.exit(main())
    except Exception:
        # 生产态 fail-open（⛔不因自身故障阻断 Stop 链）；夹具/自检置 1 以显形真错
        if os.environ.get("QODERDESKTOP_GUARD_DEBUG") == "1":
            raise
        sys.exit(0)
