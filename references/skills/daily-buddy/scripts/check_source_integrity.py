#!/usr/bin/env python3
"""check_source_integrity.py — 周/月报数据源完整性门禁（E/F 共用·脚本物理拦截）

设计定位（2026-11-16 你定·愿景最优解）：
  防误层（设计端）：报告生成前机械校验数据源（日记/周报）是否齐备。
  周报级（E）：日记缺文件/未封口 = 硬提醒（补录窗口刚关，先补再生成）；
              关键字段缺失 = 软标注（强制显形于 ❖ 质量评估，不阻塞）。
  月报级（F）：当月周报缺 = 硬闸（周报可派生补做，先补再月报）；
              当月日记缺 = 软标注（主观内容 AI 不代写·Skill 禁行#3，欠账显形）。
  例外通道：--skip-diary / --skip-weekly 有痕跳过 → 写欠账台账（可观测/可收回）。

周-月归属规则（2026-11-16 你定）：ISO 周的周日落点所在月 = 该周报归属月。
  性质：月报生成日（次月1日）前所有应得周报均已到期可补——无死锁。

exit 语义（单一真相源=本头注释·对齐 dbenv.py exit 码族）：
  0 = 齐备（或仅软标注·放行）
  1 = 参数错误
  5 = 周报级：日记缺文件/未封口（--skip-diary 有痕放行后转 0）
  6 = 月报级：当月周报缺（--skip-weekly 有痕放行后转 0）

调用：
  bash $SKILL_ROOT/scripts/dbbin.sh check_source_integrity.py --type weekly  --week 2026-WXX
  bash $SKILL_ROOT/scripts/dbbin.sh check_source_integrity.py --type monthly --month YYYY-MM
  bash $SKILL_ROOT/scripts/dbbin.sh check_source_integrity.py --selftest
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse
import datetime as dt
import json
import os
import re
import sys

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEBT_LEDGER = os.path.join(SKILL_ROOT, "data_snapshots", "integrity_debt.jsonl")
WEEKLY_DIRNAME = os.path.join("1-每日计划", "02-周报")
DIARY_DIRNAME = os.path.join("1-每日计划", "01-日记")
# 判据变体枚举（#C0127）：日记=YYYY-MM-DD.md 单一形态（create_skeleton 保证）；
# 周报=2026-WXX-周报.md（2026-11-16 历史24份已统一改名，脚本只认统一形态=零兼容负担）
RE_WEEKLY = re.compile(r"^2026-W(\d{2})-周报\.md$")


def get_paths():
    """日记/周报根目录：优先 dbenv（与 create_skeleton 同源），回落 vault 常量。"""
    sys.path.insert(0, os.path.join(SKILL_ROOT, "scripts"))
    try:
        import dbenv  # type: ignore
        diary_dir = str(dbenv.DIARY_DIR)
    except Exception:
        diary_dir = os.path.expanduser(
            os.path.join("~/[日记仓库]", DIARY_DIRNAME))
    diary_dir = os.path.expanduser(diary_dir.rstrip("/"))
    # diary_dir 末级是月份目录的父目录（.../01-日记），周报与其同级
    weekly_dir = os.path.join(os.path.dirname(diary_dir), WEEKLY_DIRNAME)
    if not os.path.isdir(weekly_dir):
        weekly_dir = os.path.expanduser(
            os.path.join("~/[日记仓库]", WEEKLY_DIRNAME))
    return diary_dir, weekly_dir


def week_dates(year: int, week: int):
    monday = dt.date.fromisocalendar(year, week, 1)
    return [monday + dt.timedelta(days=i) for i in range(7)]


def sundays_in_month(year: int, month: int):
    d = dt.date(year, month, 1)
    out = []
    while d.month == month:
        if d.weekday() == 6:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def weeks_owned_by_month(year: int, month: int):
    """归属规则：周日落点在当月 → 该 ISO 周归当月。返回 [(year,week)] 去重保序。"""
    seen, out = set(), []
    for s in sundays_in_month(year, month):
        iso = s.isocalendar()
        key = (iso[0], iso[1])
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


def check_diary_file(path):
    """返回 (exists, sealed, sleep_missing, sleep_time_missing)。"""
    if not os.path.isfile(path):
        return False, False, True, True
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    sealed = bool(re.search(r"^\s*review_sealed_sig:", text, re.M))
    # 判据变体=实际形态：achievement_data 下缩进两空格（#C0127 实测变体·⛔^顶格假设）
    m = re.search(r"^\s*sleep_duration:\s*(\S+)?", text, re.M)
    sleep_missing = (m is None) or (not m.group(1)) or m.group(1) == "null"
    m2 = re.search(r'^\s*sleep_time:\s*"?([^"\n]*)"?', text, re.M)
    sleep_time_missing = (m2 is None) or (not m2.group(1).strip())
    return True, sealed, sleep_missing, sleep_time_missing


_NO_LEDGER = False  # selftest 置 True：负例 skip 不落真实台账（运行时副作用负例 R-20261025-02）


def append_debt(entries, actor_args):
    """欠账台账原子追加（memlog 口径：一行一 JSON·带时间戳）。"""
    if not entries or _NO_LEDGER:
        return
    os.makedirs(os.path.dirname(DEBT_LEDGER), exist_ok=True)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(DEBT_LEDGER, "a", encoding="utf-8") as f:
        for e in entries:
            e["recorded_at"] = now
            e["action"] = "skip"
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def run_weekly(week_str, skip_list, diary_root):
    year, wk = int(week_str.split("-W")[0]), int(week_str.split("-W")[1])
    days = week_dates(year, wk)
    missing, unsealed, field_soft, skipped_used = [], [], [], []
    for d in days:
        p = os.path.join(diary_root, d.strftime("%Y-%m"), d.strftime("%Y-%m-%d") + ".md")
        exists, sealed, sleep_missing, st_missing = check_diary_file(p)
        tag = d.strftime("%Y-%m-%d")
        if not exists:
            missing.append(tag)
        elif not sealed:
            unsealed.append(tag)
        else:
            if sleep_missing or st_missing:
                field_soft.append(
                    {"date": tag,
                     "missing_fields": ([ "sleep_duration"] if sleep_missing else []) +
                                        (["sleep_time"] if st_missing else [])})
    skipped = [s for s in skip_list if s in missing + unsealed]
    hard = [x for x in missing + unsealed if x not in skipped]
    result = {
        "check": "weekly", "week": week_str,
        "scanned_days": len(days),
        "missing_diary": missing, "unsealed": unsealed,
        "field_soft": field_soft, "skipped_with_trace": skipped,
        "advice": ("日记缺/未封口→先走工作流C补录再生成周报；"
                   "字段缺→❖质量评估强制显形；AI⛔不代写主观内容"),
    }
    append_debt([{"type": "diary", "week": week_str, "item": s} for s in skipped], None)
    return (5 if hard else 0), result


def run_month(month_str, skip_list, diary_root, weekly_root):
    year, month = int(month_str[:4]), int(month_str[5:7])
    owned = weeks_owned_by_month(year, month)
    today = dt.date.today()
    due, missing_weekly = [], []
    for (wy, wnum) in owned:
        sunday = dt.date.fromisocalendar(wy, wnum, 7)
        wstr = f"{wy}-W{wnum:02d}"
        if sunday > today and wstr not in skip_list:
            continue  # 未到期周日不计欠（补做历史月时该月全到期，不受影响）
        due.append(wstr)
        path = os.path.join(weekly_root, f"{wy}-W{wnum:02d}-周报.md")
        if not os.path.isfile(path):
            missing_weekly.append(wstr)
    # 日记软检：当月1..月末（仅统计已过去的天）
    days_in_month = (dt.date(year + (month == 12), (month % 12) + 1, 1)
                     - dt.timedelta(days=1)).day
    diary_missing = []
    for dd in range(1, days_in_month + 1):
        d = dt.date(year, month, dd)
        if d > today:
            break
        p = os.path.join(diary_root, d.strftime("%Y-%m"),
                         d.strftime("%Y-%m-%d") + ".md")
        if not os.path.isfile(p):
            diary_missing.append(d.strftime("%Y-%m-%d"))
    skipped = [w for w in skip_list if w in missing_weekly]
    hard = [w for w in missing_weekly if w not in skipped]
    result = {
        "check": "monthly", "month": month_str,
        "weeks_due": due, "weeks_scanned": len(due),
        "diary_days_scanned": min(days_in_month, (today - dt.date(year, month, 1)).days + 1
                                  if dt.date(year, month, 1) <= today else 0),
        "missing_weekly": missing_weekly, "diary_missing_soft": diary_missing,
        "skipped_with_trace": skipped,
        "advice": ("周报缺→先走工作流E逐周补（派生文档可补做）再生成月报；"
                   "日记缺→软标注写入月报❖，AI⛔不代写"),
    }
    append_debt([{"type": "weekly", "month": month_str, "item": w} for w in skipped], None)
    return (6 if hard else 0), result


def selftest():
    """负例自测内嵌（09-编排律·S138有牙）：正例绿+负例红，跑不跑不靠人记得。"""
    global _NO_LEDGER
    _NO_LEDGER = True
    diary_root, weekly_root = get_paths()
    fails = []
    # 正例：真实存在的 W45（2026-11-02~08 日记7/7齐）
    rc, r = run_weekly("2026-W45", [], diary_root)
    if r["scanned_days"] != 7:
        fails.append(f"正例扫描基数错: {r['scanned_days']}")
    if rc not in (0, 5):
        fails.append(f"正例exit异常: {rc}")
    # 负例1：有效ISO周但日记不存在（W52=12/21-27·未来周）→ 7天全缺 → exit 5
    rc2, r2 = run_weekly("2026-W52", [], diary_root)
    if rc2 != 5 or len(r2["missing_diary"]) != 7:
        fails.append(f"负例W52未红: rc={rc2} missing={len(r2['missing_diary'])}")
    # 负例2：skip 有痕放行 → exit 转 0（_NO_LEDGER 已置位，不污染真实台账）
    rc3, r3 = run_weekly("2026-W52", r2["missing_diary"], diary_root)
    if rc3 != 0 or len(r3["skipped_with_trace"]) != 7:
        fails.append(f"skip通道未转绿: rc={rc3}")
    # 负例3：非法周号不崩（参数防御）
    try:
        rc4, _ = run_weekly("2026-W99", [], diary_root)
        fails.append(f"非法周未拦截: rc={rc4}")
    except ValueError:
        pass  # 预期：ValueError 由调用方转 exit 1
    # 归属规则回归：11月应得 W44~W48（周日落点 11/1,8,15,22,29）
    owned = [f"{y}-W{w:02d}" for (y, w) in weeks_owned_by_month(2026, 11)]
    if owned != ["2026-W44", "2026-W45", "2026-W46", "2026-W47", "2026-W48"]:
        fails.append(f"归属规则漂移: {owned}")
    print(json.dumps({"selftest": "FAIL" if fails else "PASS",
                      "cases": 4, "failures": fails}, ensure_ascii=False))
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=["weekly", "monthly"])
    ap.add_argument("--week")
    ap.add_argument("--month")
    ap.add_argument("--skip-diary", default="")
    ap.add_argument("--skip-weekly", default="")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    diary_root, weekly_root = get_paths()
    if a.type == "weekly":
        if not a.week:
            print(json.dumps({"error": "weekly 需 --week"}, ensure_ascii=False))
            return 1
        try:
            rc, r = run_weekly(a.week, [s for s in a.skip_diary.split(",") if s], diary_root)
        except ValueError as e:
            print(json.dumps({"error": f"非法周号 {a.week}: {e}"}, ensure_ascii=False))
            return 1
    elif a.type == "monthly":
        if not a.month:
            print(json.dumps({"error": "monthly 需 --month"}, ensure_ascii=False))
            return 1
        rc, r = run_month(a.month, [s for s in a.skip_weekly.split(",") if s],
                          diary_root, weekly_root)
    else:
        print(json.dumps({"error": "需 --type weekly|monthly"}, ensure_ascii=False))
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
