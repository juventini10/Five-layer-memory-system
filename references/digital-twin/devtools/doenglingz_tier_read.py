#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# REG: family=守卫|registry=记忆蓝图/04_系统文件设计/布洛陀脚本架构设计哲学/守卫编写规范.md§3.0|board=记忆蓝图/04_系统文件设计/数字分身设计哲学/03-进度看板.md
"""doenglingz_tier_read.py — 档位取档单一真源（2026-10-28 三明治评估方案B·皮叔批准落地）

病根：读"当前档"逻辑多处各写，tier_gate_probe.tier_now 漏 session 过滤=本次被并发会话带偏的 bug。
本件=唯一取档函数，所有消费端 import，⛔各写一份。口径对齐 tsl_tree_hook.session_d_tier：
sid 非空→按 session_id 过滤取本会话最新行；sid 空→回退全局末行（向后兼容）。
失败 fail-loud：缺失/空/坏→(None,err)，⛔默认D3·⛔静默放行。
接口：read_current_tier(state_path=None, sid=None) -> (tier|None, err|None)
      read_current_row(state_path=None, sid=None) -> (row_dict|None, err|None)
      resolve_state_path() -> (path|None, err|None)

v1.2（2026-12-20·Qoder Desktop·皮叔令「那就做吧」）：
①端根改走声明链 `DLZ_INJECT_STATE > DOENGLINGZ_CONFIG_DIR > WORKBUDDY_CONFIG_DIR > 旧默认
  ~/.qoder-cn`，⛔写死单端名（对齐 06 §2.2.7 共脚本端归属纪律·同口径件＝
  `分身/doenglingz_skill_onduty_tier_promote.py::_cfg_root`）。
  实锤病因：本机三端台账并存，`~/.qoder`（本端·当日在写）／`~/.qoder-cn`（末行 12-15）／
  `~/.workbuddy`（末行 12-14），旧默认恒取 `.qoder-cn`＝他端过期态——本端 Stop 面据此取档即串端。
②补 CLI 取档（`--sid` / `--state` / `--self-test`）：旧 `__main__` 无条件跑自测并吞参数，
  人/AI 想拿一次读数拿不到，正是「仪器在位却取不到读数」（§二·六十八 省略态须显形）。
③输出带台账行 `ts`，陈旧读数当场可辨。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import io, json, os, sys

__version__ = "v1.2"

_LEGACY_STATE = os.path.expanduser("~/.qoder-cn/doenglingz_inject_state.json")


def resolve_state_path():
    """返回 (path, root_src) 或 (None, err)。root_src 显形是哪条链命中的，⛔静默。"""
    env = os.environ.get("DLZ_INJECT_STATE")
    if env:
        return env, "env:DLZ_INJECT_STATE"
    for key in ("DOENGLINGZ_CONFIG_DIR", "WORKBUDDY_CONFIG_DIR"):
        root = os.environ.get(key)
        if root:
            return os.path.join(root, "doenglingz_inject_state.json"), "env:" + key
    return _LEGACY_STATE, "legacy:~/.qoder-cn"


def _rows(p):
    if not os.path.isfile(p):
        return None, "台账不存在 %s" % p
    try:
        lines = [ln for ln in io.open(p, encoding="utf-8", errors="ignore").read().splitlines() if ln.strip()]
    except Exception as e:
        return None, "台账不可读 %s" % e
    if not lines:
        return None, "台账为空文件"
    return lines, None


def read_current_row(state_path=None, sid=None):
    """取本会话（或全局末行）的台账整行 dict——带 ts/sticky，供对账与陈旧判定。"""
    p = state_path or resolve_state_path()[0]
    if not p:
        return None, "端根未声明且旧默认不可用"
    lines, err = _rows(p)
    if err:
        return None, err
    sid = (sid or "").strip()
    if not sid:
        try:
            return json.loads(lines[-1]), None
        except Exception as e:
            return None, "末行解析失败 %s" % e
    for ln in reversed(lines):
        try:
            d = json.loads(ln)
        except Exception:
            continue
        if str(d.get("session_id", "")) == sid and d.get("d_tier"):
            return d, None
    return None, "本会话无台账行（sid=%s）" % sid


def read_current_tier(state_path=None, sid=None):
    row, err = read_current_row(state_path, sid)
    if err:
        return None, err
    return row.get("d_tier"), None


def _selftest():
    import tempfile as _tf
    def _mk(rows):
        f = _tf.NamedTemporaryFile("w", suffix=".json", delete=False)
        for r in rows:
            f.write(json.dumps(r) + chr(10))
        f.close(); return f.name
    ok = 0; tot = 0
    p = _mk([{"d_tier": "D3", "session_id": "S1"}, {"d_tier": "D1", "session_id": "S2"}]); tot += 1; ok += (read_current_tier(p, "S1")[0] == "D3")
    p = _mk([{"d_tier": "D1", "session_id": "S1"}, {"d_tier": "D3", "session_id": "S2"}]); tot += 1; ok += (read_current_tier(p, "S1")[0] == "D1")
    p = _mk([{"d_tier": "D2", "session_id": "S2"}]); tot += 1; ok += (read_current_tier(p, "")[0] == "D2")
    p = _mk([{"d_tier": "D3", "session_id": "S9"}]); r, err = read_current_tier(p, "S1"); tot += 1; ok += (r is None and bool(err))
    # T5 端根声明链：DOENGLINGZ_CONFIG_DIR 必须压过旧默认（端中性·⛔串他端台账）
    keep = {k: os.environ.get(k) for k in ("DLZ_INJECT_STATE", "DOENGLINGZ_CONFIG_DIR", "WORKBUDDY_CONFIG_DIR")}
    try:
        os.environ.pop("DLZ_INJECT_STATE", None)
        d = os.path.join(_tf.mkdtemp(), "doenglingz_inject_state.json")
        io.open(d, "w", encoding="utf-8").write(json.dumps({"d_tier": "D3", "session_id": "S1"}) + chr(10))
        os.environ["DOENGLINGZ_CONFIG_DIR"] = os.path.dirname(d)
        got, src = resolve_state_path(); tot += 1; ok += (got == d and src == "env:DOENGLINGZ_CONFIG_DIR")
        # T6 变异负例：摘掉 env 链必须回落到 legacy 而非命中本端根（证明链真的在起作用）
        os.environ.pop("DOENGLINGZ_CONFIG_DIR", None)
        os.environ.pop("WORKBUDDY_CONFIG_DIR", None)
        got2, src2 = resolve_state_path(); tot += 1; ok += (got2 == _LEGACY_STATE and src2 == "legacy:~/.qoder-cn")
    finally:
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    print("TIER_READ_SELFTEST:%s (%d/%d) %s" % ("OK" if ok == tot else "FAIL", ok, tot, __version__))
    return 0 if ok == tot else 1


def _main(argv):
    if "--self-test" in argv:
        return _selftest()
    sid, state = "", None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-h", "--help"):
            print("用法: doenglingz_tier_read.py [--sid SESSION_ID] [--state 台账路径] | --self-test")
            return 0
        if a == "--sid" and i + 1 < len(argv):
            sid = argv[i + 1]; i += 2; continue
        if a == "--state" and i + 1 < len(argv):
            state = argv[i + 1]; i += 2; continue
        print("error: 未知参数 %s（-h 看用法·⛔不静默当自测跑）" % a, file=sys.stderr)
        return 2
    row, err = read_current_row(state, sid)
    if err:
        print("TIER_READ:FAIL %s ｜root=%s" % (err, resolve_state_path()[1]), file=sys.stderr)
        return 1
    print("TIER_READ:OK tier=%s ts=%s sid=%s sticky=%s mode=%s ｜root=%s｜state=%s" % (
        row.get("d_tier"), row.get("ts"), str(row.get("session_id", ""))[:8],
        row.get("d3_sticky"), row.get("mode"),
        resolve_state_path()[1], state or resolve_state_path()[0]))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
