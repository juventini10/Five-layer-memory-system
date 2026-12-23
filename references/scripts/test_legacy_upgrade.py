#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# REG: family=发布工具|registry=记忆蓝图/04_系统文件设计/安装包设计哲学/03-进度看板.md
"""test_legacy_upgrade.py — 历史形态升级夹具（条文54 的机械承载件）

病根（2026-10-09 布洛陀2.1.0上游反馈四缺陷实证）：包侧全部判据（smoke P1-P7/干净度/
账实对账）测的都是「账与结构」，没有一条测「安装器对历史文件形态的升级行为」——
四条 P0/P1 缺陷（无标记段plain双份注入、手工维护yaml被冲、双名并存误报、旧名残留）
全部藏在行为面，打包时全绿零拦截。本夹具把「用户机上真实存在过的文件形态」固化为
常驻用例：三负例（必拦截）+ 两正例（必放行），修复不配套本件=条文54违例。

用法：python3 test_legacy_upgrade.py            # 自动定位包根
      python3 test_legacy_upgrade.py --pkg-root <包根绝对路径>
退出码：0=全过；1=任一用例失败（输出逐条 ✅/❌）。⛔恒零形态禁止（抗体判据同源）。
源机可跑性（条文53）：包根四级探测 env BULUOTUO_PKG_ROOT → 自我定位（本件位于
<root>/references/scripts/ 上两级）→ 发布库默认 → 全不可得 rc=1 显形报
「包根不可定位」，⛔不静默假绿。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import argparse, contextlib, datetime, hashlib, io, json, os, re, shutil, sys, tempfile
import importlib.util

def _detect_pkg_root():
    env = os.environ.get("BULUOTUO_PKG_ROOT")
    if env and os.path.isfile(os.path.join(env, "install_scripts.py")):
        return env
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.normpath(os.path.join(here, "..", ".."))  # references/scripts 上两级=包根
    if os.path.isfile(os.path.join(cand, "install_scripts.py")):
        return cand
    default = os.path.expanduser(
        "[记忆共享中心]/发布库/五层记忆系统/布洛陀-多平台安装包")
    if os.path.isfile(os.path.join(default, "install_scripts.py")):
        return default
    return None


def _load_isroot(pkg):
    spec = importlib.util.spec_from_file_location(
        "iscript_rootfix", os.path.join(pkg, "install_scripts.py"))
    IS = importlib.util.module_from_spec(spec)
    sys.modules["iscript_rootfix"] = IS
    spec.loader.exec_module(IS)
    return IS


def _md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg-root", default=None)
    a = ap.parse_args()
    pkg = a.pkg_root or _detect_pkg_root()
    if not pkg:
        print("❌ 包根不可定位（env/自我定位/默认三级全空）——显形不静默")
        return 1
    IS = _load_isroot(pkg)
    TL = os.path.join(pkg, "references/templates/用户基本规则-铁律版.md")

    results = []
    def ck(name, cond, extra=""):
        results.append((name, bool(cond), extra))

    tmp = tempfile.mkdtemp(prefix="legacy-upg-")
    try:
        mc = os.path.join(tmp, "mc")
        os.makedirs(os.path.join(mc, "记忆规则"))
        # fill 上下文与安装器同 mc（占位符展开一致·否则等价判定假红，夹具自身先中条文53的坑）
        filled = IS._fill_text(open(TL, encoding="utf-8").read(), mc)
        # 历史形态＝早一次装机写下的正文：TTL 已按那次的安装日解析成绝对日期，与本次
        # 安装解析出的日期天然错位。⛔拿「安装日+N」占位当旧文件（那不是任何用户机上
        # 存在过的形态），N1 会退化成"字节相同"的弱测（2026-12-01 V2.2.35 夹具 P8 实测）。
        _legacy = (IS._ttl_base_resolve(
                       filled, base=datetime.date.today() - datetime.timedelta(days=30))[0]
                   if hasattr(IS, "_ttl_base_resolve") else filled)
        PLAIN = "\n".join(l for l in _legacy.splitlines()
                          if not l.strip().startswith("<!-- BULUOTUO:"))
        dst = os.path.join(mc, "记忆规则/用户基本规则-铁律版.md")

        # 负例N1：无标记段 plain 旧文件（幂等覆盖时代产物）→ 必拦（全等价不注入）
        open(dst, "w", encoding="utf-8").write(PLAIN)
        b1 = _md5(dst)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            out = IS.install_rule_files(mc)
        seg = [o for o in out if o[0].endswith("铁律版.md")][0]
        ck("N1 plain旧文件→PRECHECK_SKIP且不写盘",
           seg[1] == "PRECHECK_SKIP" and _md5(dst) == b1 and "全等价" in seg[2], seg[2][:48])

        # 负例N1b：裸拷旧文件（占位符未本地化，TTL 仍是「安装日+N」）→ 必判全等价，
        #   ⛔不得报「号位冲突/上游新增」把每机时钟差当内容分歧甩给用户裁决
        #   （2026-12-01 V2.2.35 夹具 P8 实测：等价比较含 TTL 日期行 → 43 条假冲突）。
        RAW = "\n".join(l for l in filled.splitlines()
                        if not l.strip().startswith("<!-- BULUOTUO:"))
        open(dst, "w", encoding="utf-8").write(RAW)
        b1b = _md5(dst)
        buf1b = io.StringIO()
        with contextlib.redirect_stdout(buf1b):
            out1b = IS.install_rule_files(mc)
        seg1b = [o for o in out1b if o[0].endswith("铁律版.md")][0]
        ck("N1b 裸拷TTL占位→全等价非假冲突且不写盘",
           seg1b[1] == "PRECHECK_SKIP" and "全等价" in seg1b[2] and _md5(dst) == b1b,
           seg1b[2][:48])

        # 负例N2：号位错开+同号异文（外部用户定制形态）→ 必拦且冲突行显形
        cu = re.sub(r"(### 铁律-013[^\n]*\n)", r"\g<1>【定制：脱敏红线】\n", PLAIN)
        open(dst, "w", encoding="utf-8").write(cu)
        b2 = _md5(dst)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            out = IS.install_rule_files(mc)
        seg = [o for o in out if o[0].endswith("铁律版.md")][0]
        ck("N2 同号异文→拦截+文件未动",
           seg[1] == "PRECHECK_SKIP" and _md5(dst) == b2, seg[2][:48])
        ck("N2b 冲突行显形", "同号异文" in buf.getvalue())

        # 负例N3：外部维护声明 yaml → 必 SKIP 保留
        yd = os.path.join(mc, "记忆规则/rule_triggers.yaml")
        open(yd, "w", encoding="utf-8").write(
            "# ⛔ 本机不引入 gen_rule_triggers.py 编译器（手工维护）\nx: 1\n")
        b3 = _md5(yd)
        with contextlib.redirect_stdout(io.StringIO()):
            rd = IS.install_rule_data(mc)
        ck("N3 手工维护声明→SKIP未覆盖",
           any("SKIP" in x for x in rd) and _md5(yd) == b3, str(rd))

        # 正例P1：全新安装（无历史文件）→ 照常 CREATED 写入
        open(dst, "w", encoding="utf-8").write(
            "# 铁律版\n\n> 版本：v8.30 |（占位）\n")
        with contextlib.redirect_stdout(io.StringIO()):
            out = IS.install_rule_files(mc)
        seg = [o for o in out if o[0].endswith("铁律版.md")][0]
        ck("P1 新装→CREATED不被预检误伤", seg[1] == "CREATED", seg[1])

        # 正例P2：已有标记段复装 → 常规路径（UNCHANGED/UPDATED），预检不重复介入
        with contextlib.redirect_stdout(io.StringIO()):
            out = IS.install_rule_files(mc)
        seg = [o for o in out if o[0].endswith("铁律版.md")][0]
        ck("P2 有段复装→常规状态", seg[1] in ("UNCHANGED", "UPDATED"), seg[1])

        # Q-11：旧 SHADOW 无 frontmatter → 只补七键，正文逐字保留
        shadow_dir = os.path.join(mc, "潜意识层")
        os.makedirs(shadow_dir, exist_ok=True)
        shadow = os.path.join(shadow_dir, "SHADOW.md")
        shadow_body = "# SHADOW\n\n用户正文·不得改写\n"
        open(shadow, "w", encoding="utf-8").write(shadow_body)
        with contextlib.redirect_stdout(io.StringIO()):
            n_shadow = IS.ensure_shadow_frontmatter(mc)
        shadow_new = open(shadow, encoding="utf-8").read()
        ck("Q11a SHADOW 补七键", n_shadow == 1 and IS.shadow_frontmatter_ok(mc))
        ck("Q11b SHADOW 正文逐字保留", shadow_new.endswith(shadow_body))
        h_shadow = _md5(shadow)
        with contextlib.redirect_stdout(io.StringIO()):
            n_shadow2 = IS.ensure_shadow_frontmatter(mc)
        ck("Q11c SHADOW 迁移幂等", n_shadow2 == 0 and _md5(shadow) == h_shadow)

        # Q-12：只替换明确包版本，模板/内容 v1.x 版本不动
        cfg = os.path.join(tmp, "cfg")
        os.makedirs(cfg)
        core = os.path.join(mc, "核心层", "CORE.md")
        snap = os.path.join(mc, "情境层", "动态状态快照.md")
        ident = os.path.join(cfg, "IDENTITY.md")
        os.makedirs(os.path.dirname(core), exist_ok=True)
        os.makedirs(os.path.dirname(snap), exist_ok=True)
        open(core, "w", encoding="utf-8").write("> 布洛陀2.2.9 | 内容版本 v1.0\n")
        open(snap, "w", encoding="utf-8").write("> 包版本：2.2.9 | 模板版本：v1.1\n")
        open(ident, "w", encoding="utf-8").write("> 版本：v1.0 | 布洛陀安装包 v2.2.9\n")
        pkgver = IS._package_version()
        with contextlib.redirect_stdout(io.StringIO()):
            n_ver = IS.migrate_system_file_versions(mc, cfg, {})
        core_new = open(core, encoding="utf-8").read()
        snap_new = open(snap, encoding="utf-8").read()
        ident_new = open(ident, encoding="utf-8").read()
        ck("Q12a 三文件包版本迁移", n_ver == 3 and ("布洛陀" + pkgver) in core_new
           and ("包版本：" + pkgver) in snap_new and ("v" + pkgver) in ident_new)
        ck("Q12b 内容/模板版本不动", "内容版本 v1.0" in core_new
           and "模板版本：v1.1" in snap_new and "版本：v1.0" in ident_new)
        h_core = _md5(core)
        with contextlib.redirect_stdout(io.StringIO()):
            n_ver2 = IS.migrate_system_file_versions(mc, cfg, {})
        ck("Q12c 版本迁移幂等", n_ver2 == 0 and _md5(core) == h_core)

        # 反馈#3（2026-12-23）：user-profile:// 端（WB）根层 USER.md 与用户档并存，
        #   system_file_targets 只解析出用户档 ⇒ 根层旧版本戳漏迁。根层必须入迁移集，
        #   且历史叙述/模板自身版本/非 md 件不动（负例双向）。
        prof = os.path.join(cfg, "user-abc12345-personal")
        os.makedirs(prof, exist_ok=True)
        cap_prof = {"system_file_paths": {"USER.md": "user-profile://USER.md"},
                    "system_file_profile_glob": "user-*-personal"}
        root_user = os.path.join(cfg, "USER.md")
        prof_user = os.path.join(prof, "USER.md")
        custom_ord = os.path.join(cfg, "自定义指令")
        open(root_user, "w", encoding="utf-8").write(
            "> 布洛陀版本：2.2.38\n> 版本：v2.5\n"
            "> 2026-07-21 已合并官方布洛陀 V1.2.1\n")
        open(prof_user, "w", encoding="utf-8").write("> 布洛陀版本：2.2.38\n")
        open(custom_ord, "w", encoding="utf-8").write("> 布洛陀版本：2.2.38\n")
        with contextlib.redirect_stdout(io.StringIO()):
            n_prof = IS.migrate_system_file_versions(mc, cfg, cap_prof)
        root_after = open(root_user, encoding="utf-8").read()
        ck("F3a 根层 USER.md 与用户档同迁",
           n_prof == 2 and ("> 布洛陀版本：" + pkgver) in root_after
           and ("> 布洛陀版本：" + pkgver) in open(prof_user, encoding="utf-8").read())
        ck("F3b 历史叙述/模板版本/非md不动",
           "已合并官方布洛陀 V1.2.1" in root_after and "> 版本：v2.5" in root_after
           and "> 布洛陀版本：2.2.38" in open(custom_ord, encoding="utf-8").read())

        # 反馈#4（2026-12-23）：Windows ROSTER 源名 .sh，_hook_command 改写为同名 .ps1；
        #   find_hook 按 .sh 判重 ⇒ 每次升级追加一条（2→3）。修后须收敛到 1 且幂等，
        #   用户自造 Hook 不得误并（负例）。
        class _FakeNTOS:
            name = "nt"
            def __getattr__(self, k):
                return getattr(os, k)
        wcfg = os.path.join(tmp, "win_cfg")
        whooks = os.path.join(wcfg, "hooks")
        os.makedirs(whooks)
        for n in ("run_registry_guards.sh", "run_registry_guards.ps1"):
            open(os.path.join(whooks, n), "w", encoding="utf-8").write("# fixture\n")
        wcmd = ("powershell -NoProfile -ExecutionPolicy Bypass -Command "
                "\"$env:BULUOTUO_RUNTIME_PATHS='C:/u/.workbuddy/doenglingz/runtime_paths.json';"
                "$env:MSYS_NO_PATHCONV='1';& 'C:/u/.workbuddy/hooks/run_registry_guards.ps1'\"")
        wsettings = os.path.join(wcfg, "settings.json")
        json.dump({"hooks": {"Stop": [
            {"hooks": [{"type": "command", "command": wcmd}]},
            {"hooks": [{"type": "command", "command": wcmd}]},
            {"hooks": [{"type": "command", "command": "python3 /my/user_stop.py"}]},
        ]}}, open(wsettings, "w", encoding="utf-8"), ensure_ascii=False)
        _saved_os = IS.os
        _saved_cap = getattr(IS, "_CAP", None)
        _saved_globals4 = (IS._PLATFORM_ID, IS.HOOKS_ROOT, IS.SETTINGS, IS._CFG_ROOT_ABS)
        IS.os = _FakeNTOS()
        IS._CAP = {}
        IS._PLATFORM_ID = "workbuddy"
        IS.HOOKS_ROOT = whooks
        IS.SETTINGS = wsettings
        IS._CFG_ROOT_ABS = wcfg
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                IS.register_hooks([
                    ("Stop", "run_registry_guards.sh", "references/scripts", "run_registry_guards.sh"),
                ], dry=False)
            wdata = json.load(open(wsettings, encoding="utf-8"))
            wcmds = [h.get("command", "") for g in wdata["hooks"]["Stop"]
                     for h in g.get("hooks", [])]
            ck("F4a Windows 2条重复收敛到1",
               sum("run_registry_guards.ps1" in c for c in wcmds) == 1)
            ck("F4b 用户自造Hook保留",
               sum("user_stop.py" in c for c in wcmds) == 1)
            with contextlib.redirect_stdout(io.StringIO()):
                r4 = IS.register_hooks([
                    ("Stop", "run_registry_guards.sh", "references/scripts", "run_registry_guards.sh"),
                ], dry=False)
            wdata2 = json.load(open(wsettings, encoding="utf-8"))
            wcmds2 = [h.get("command", "") for g in wdata2["hooks"]["Stop"]
                      for h in g.get("hooks", [])]
            ck("F4c 二次升级幂等不增条",
               r4 == (0, 0, 1) and len(wcmds2) == len(wcmds))
        finally:
            IS.os = _saved_os
            IS._CAP = _saved_cap
            (IS._PLATFORM_ID, IS.HOOKS_ROOT, IS.SETTINGS, IS._CFG_ROOT_ABS) = _saved_globals4

        # Q-09：Qoder CN 旧 provider 直挂收敛，但用户自造 Hook 必须保留
        qsettings = os.path.join(cfg, "settings.json")
        json.dump({"hooks": {
            "UserPromptSubmit": [{"hooks": [
                {"type": "command", "command": "python3 /old/rule_fragment_inject.py"},
                {"type": "command", "command": "python3 /old/user_ups.py"}]}],
            "Stop": [{"hooks": [
                {"type": "command", "command": "python3 /old/route_guard_audit.py"},
                {"type": "command", "command": "python3 /old/user_stop.py"}]}],
        }}, open(qsettings, "w", encoding="utf-8"), ensure_ascii=False)
        _saved_globals = (IS._PLATFORM_ID, IS.HOOKS_ROOT, IS.SETTINGS, IS._CFG_ROOT_ABS,
                          getattr(IS, "MC_PATH", ""))
        IS._PLATFORM_ID = "qodercn"
        IS.HOOKS_ROOT = os.path.join(cfg, "hooks")
        IS.SETTINGS = qsettings
        IS._CFG_ROOT_ABS = cfg
        IS.MC_PATH = mc
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                IS.register_hooks([
                    ("UserPromptSubmit", "ups_aggregator.py", "references/scripts", "ups_aggregator.py"),
                    ("Stop", "stop_hook_aggregator.py", "references/scripts", "stop_hook_aggregator.py"),
                ], dry=False)
        finally:
            (IS._PLATFORM_ID, IS.HOOKS_ROOT, IS.SETTINGS, IS._CFG_ROOT_ABS, IS.MC_PATH) = _saved_globals
        qdata = json.load(open(qsettings, encoding="utf-8"))
        def _qcmds(ev):
            return [h.get("command", "") for g in qdata.get("hooks", {}).get(ev, [])
                    for h in g.get("hooks", [])]
        qups, qstop = _qcmds("UserPromptSubmit"), _qcmds("Stop")
        ck("Q09a UPS 单聚合且旧 provider 清除",
           sum("ups_aggregator.py" in c for c in qups) == 1
           and not any("rule_fragment_inject.py" in c for c in qups))
        ck("Q09b Stop 单聚合且旧 provider 清除",
           sum("stop_hook_aggregator.py" in c for c in qstop) == 1
           and not any("route_guard_audit.py" in c for c in qstop))
        ck("Q09c 用户自造 Hook 保留",
           any("user_ups.py" in c for c in qups) and any("user_stop.py" in c for c in qstop))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    fails = [r for r in results if not r[1]]
    for name, ok, extra in results:
        print("%s %s%s" % ("✅" if ok else "❌", name, (" | " + str(extra)) if extra else ""))
    print("被测包根：%s" % pkg)
    print("RESULT: %d/%d 通过" % (len(results) - len(fails), len(results)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
