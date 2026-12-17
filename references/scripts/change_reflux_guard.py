#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v1.3.0（2026-12-12 WB端反馈#14·MAP_FILE 双候选+缺失显形自报）
"""change_reflux_guard.py — 改前回流指路守卫（PreToolUse Hook·advisory 不阻断）

职责：检测到即将 Edit/Write 一个"触发件"（Skill / 脚本 / 安装包 / 哲学 / 铁律 …）时，
      输出该触发件对应的"必回流清单"（读自 变更回流映射表.md），把"你人肉提醒"换成"机制提示"。

第一性原理（2026-09-19·你质询"为什么老要我记得同步"根治）：
  病根 = "改X→回流Y"的映射只住在你脑子里 → 只有你记得 → 你当人肉指路针。
  治法 = 映射外化为文件（立场卡#S1007"真相源不能依赖记忆"）+ 改前机制提示。

设计纪律（守卫家族·Hook 三条）：
  - 只提示不拦截：任何情况 exit 0（⛔不阻断你的操作）
  - 失败放行：解析失败 / 映射表缺失 / 任何异常 → 静默 exit 0
  - 保守判定：命中才提示，宁漏勿误（避免告警疲劳）

用法（PreToolUse Hook）：
  echo '{"tool_name":"Edit","tool_input":{"file_path":".../SKILL.md"}}' | python3 change_reflux_guard.py

职责边界（2026-09-19 收敛·对齐 ZCode 端）：
  本守卫 = 「回流指路」advisory——只提示"改了 X 还要同步 Y/Z"，⛔不阻断。
  同族 skill_write_gate_guard.py = 「写入门禁」——exit2 硬拦"未启动 Skill 就写管辖目录"。
  两者互补不同职：一个防"漏同步"，一个防"绕流程"；⛔不合并、不互替（01-通用规范 §补充节）。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys as _sys, os as _os; _SCROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _SCROOT in _sys.path or _sys.path.insert(1, _SCROOT)  # sc-rootfix-20261014 域搬补路
import json
import os
import re
import sys

_MAP_CANDIDATES = (
    # v1.4（2026-12-12 remediation·P1-1①）：第一候选改拆段构造——⛔写成连续字面
    #   "[记忆共享中心]/记忆蓝图/04_系统文件设计/…" 会被 relocate 的脚本根匹配整段改写成
    #   [记忆共享中心]/脚本中心/…（包内件两候选坍缩成同一死路径·端机假缺失实证·评审 P1-1）。
    #   拆段后 relocate 不命中、作者机/装机语义不变（装机候选1=<MC>/记忆蓝图/04_系统文件设计/
    #   变更回流映射表.md·安装器落位腿交付）。
    os.path.join(os.path.expanduser("~"), "[记忆共享中心]", "记忆" + "蓝图",
                 "04_系统文件设计", "变更回流映射表.md"),
    os.path.expanduser("[记忆共享中心]/脚本中心/变更回流映射表.md"),
)
def _map_candidates(mc=None):
    """生产候选构造（v1.5·remediation P1-1 复检阻断项1 承重化）：
    self-test 直读本函数（⛔自造 _cand 列表=断言无牙·复检实证变异回坍缩仍 3/3 PASS）。
    mc=None → 模块级 _MAP_CANDIDATES（作者/包内同源构造）；mc 给定 → 装机填充态
    （[记忆共享中心] → mc·模拟 _fill）。"""
    if mc is None:
        return list(_MAP_CANDIDATES)
    _seg = "记忆" + "蓝图"
    return [
        os.path.join(mc, _seg, "04_系统文件设计", "变更回流映射表.md"),
        os.path.join(mc, "脚本中心", "变更回流映射表.md"),
    ]


MAP_FILE = next((p for p in _MAP_CANDIDATES if os.path.isfile(p)), "")

# 触发件 → 回流清单（与映射表 §二 同源；命中任一 pattern 即提示）
RULES = [
    (r"/技能配置/[^/]+/(SKILL\.md|scripts/|references/)",
     "改 Skill", "Skill架构规范 + 指令编写规范 + 该Skill references/CHANGELOG.md"),
    (r"/skills/[^/]+/(SKILL\.md|scripts/|references/)",
     "改 Skill", "Skill架构规范 + 指令编写规范 + 该Skill references/CHANGELOG.md"),
    (r"/(开发工具|changelog-guard|脚本中心)/.+\.(py|sh)$",  # v1.2 补 脚本中心（2026-12-02 母卡 长期记忆链路 回流自查·runtime 阶段从根部署副本收口回真源）：
     #   病名=表说「布洛陀脚本（guard/引擎/开发工具·含嵌套子目录）」，脚本却只认 开发工具|changelog-guard 两个前缀
     #   ⇒ 住在 脚本中心/ 的脚本（含 记忆蒸馏/、守卫/）零指路，self-test 两例当场红：
     #      「单层脚本命中脚本行 want=1 got=0」「嵌套知识库脚本 want=2 got=1」。
     #   表/脚本不对齐正是本表 §三 自己警告过的「只改表不改脚本=纸面覆盖」。
     "改布洛陀脚本", "布洛陀脚本架构设计哲学 + 对应家族设计哲学"),
    (r"/发布库/.*布洛陀-安装包/",
     "改安装包", "安装包设计哲学(01通用规范+03进度看板) + 发布包编写规范"),
    (r"/(hook|hooks)/|core_slice|k2_slice|doenglingz_inject",
     "改注入链", "注入机制设计哲学"),
    (r"知识联邦引擎|search_kb",
     "改知识库/检索", "知识库设计哲学 + 检索设计哲学"),
    (r"/(SOUL|IDENTITY)\.md$|童灵·人格规格书|/数字分身/",
     "改品格/分身", "品格设计哲学 + 数字分身设计哲学(含11-发布判据)"),
    (r"用户基本规则-(铁律版|摘要版|详解存档版)",
     "改铁律/规则三层", "铁律治理与落地规范 + 三层版本号一起升"),
    (r"/(SHADOW|00_动态状态快照)\.md$",
     "改记忆层", "MEMORY设计哲学"),
    (r"/记忆蓝图/04_系统文件设计/",
     "改设计哲学", "本域自身 + 变更回流映射表自身（新增域要登记）"),
]
# ── 布洛陀发布包·路径覆盖层 ──────────────────────────────────
# 装包时安装器生成本机实况的 path_override.py，把上面这些
# **作者态落点**（"[记忆共享中心]/…"）改成本机值或哨兵路径。
# ⛔ 本块必须留在**所有模块级常量之后**——插早了会被后面的定义覆盖回去。
# 作者侧运行（开发工具/ 下）时 path_overlay 不可达 ⇒ ImportError ⇒ 原样运行。
try:
    from path_overlay import apply_override
    apply_override(globals())
except ImportError:
    pass


def main():
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip().startswith("{") else {}
    except Exception:
        return  # 失败放行

    tool = str(payload.get("tool_name", ""))
    if tool not in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        return

    ti = payload.get("tool_input") or {}
    fp = str(ti.get("file_path", "") or "").replace("\\", "/")
    if not fp:
        return

    hits = []
    for pat, label, targets in RULES:
        try:
            if re.search(pat, fp):
                hits.append((label, targets))
        except Exception:
            continue
    if not hits:
        return

    # 输出回流提示（advisory）
    lines = [f"🔁 [改前回流指路] 检测到「{hits[0][0]}」变更 → 除本次目标外，请核对是否需同步："]
    for _, t in hits:
        lines.append(f"   • {t}")
    lines.append("   • 通例: 变更日志.md(changelog_append.py) + 系统日志")
    if MAP_FILE:
        lines.append("   （全表: 记忆蓝图/04_系统文件设计/变更回流映射表.md）")
    else:
        # v1.3：两处都缺 → 显式自报缺失并降级（⛔静默——"全表指路行永不打印"即本守卫失明的旧病灶形态）
        lines.append(
            "   ⚠️ 变更回流映射表缺失（候选均不存在: 记忆蓝图/04_系统文件设计/ 与 脚本中心/）"
            "——请从包内 templates/记忆蓝图/04_系统文件设计/ 恢复到 <MC>/记忆蓝图/04_系统文件设计/；"
            "本轮指路降级为上方 RULES 内联（本提示行即缺失自报）")
    print("\n".join(lines))


def _selftest():
    """v1.1 双向夹具：一条路径变更应命中全部在册行（跨家族联动=并集非单选）。"""
    cases = [
        ("/Users/x/[记忆共享中心]/脚本中心/知识联邦引擎/scripts/scan_stale_l1.py", 2,
         "嵌套知识库脚本=脚本族+知识库族双命中（联动主证）"),
        ("/Users/x/[记忆共享中心]/脚本中心/foo_guard.py", 1, "单层脚本命中脚本行"),
        ("/Users/x/[记忆共享中心]/记忆琥珀/开发工具/x.py.bak", 0, "琥珀备份树不误报"),
    ]
    # P1-1①（remediation 2026-12-12）：装机填充态候选断言——模拟安装器 _fill 后的包内件
    #   （[记忆共享中心] 占位）+ 装机落点（<MC>/记忆蓝图/04_系统文件设计/ 在位），MAP_FILE
    #   第一候选必须命中（旧缺陷=两候选被 relocate 坍缩成 脚本中心 → 永远自报缺失）。
    import tempfile as _tf
    with _tf.TemporaryDirectory() as _mc:
        _mbp = os.path.join(_mc, "记忆蓝图", "04_系统文件设计")
        os.makedirs(_mbp, exist_ok=True)
        open(os.path.join(_mbp, "变更回流映射表.md"), "w", encoding="utf-8").write("# 模拟装机映射表\n")
        # v1.5（remediation 复检阻断项1 承重化）：直读生产 _map_candidates（⛔自造列表=无牙）
        #   断言①候选1含「记忆蓝图」段（防 relocate 坍缩复发）；②装机填充态命中落点。
        _real_cands = _map_candidates()
        _cands_filled = _map_candidates(mc=_mc)
        assert "记忆蓝图" in _real_cands[0], \
            "真实候选1不含记忆蓝图段: %r" % _real_cands[0]  # v1.6：⛔宽松「or 记忆」放行旧坍缩形态（[记忆共享中心] 含「记忆」）——评审 07 实证
        _hit = next((q for q in _cands_filled if os.path.isfile(q)), "")
        assert _hit == os.path.join(_mc, "记忆蓝图", "04_系统文件设计", "变更回流映射表.md"), \
            "装机填充态第一候选未命中: %r" % _hit
        # 变异自证（复检阻断项1·评审 07 最小修复）：候选改回**真实旧坍缩串**
        #   [记忆共享中心]/脚本中心/…（含「记忆」在 [记忆共享中心] 里——旧宽松 or 判据放行的正是它）⇒ 断言必红
        _mutated = [
            os.path.join(_mc, "脚本中心", "变更回流映射表.md"),
            os.path.join(_mc, "脚本中心", "变更回流映射表.md"),
        ]
        assert not ("记忆蓝图" in _mutated[0]), "变异自证前提失效（坍缩串含蓝图段）"
        _hit_m = next((q for q in _mutated if os.path.isfile(q)), "")
        assert not _hit_m, "变异态候选文件在位=夹具污染（临时 MC 不应有脚本中心映射表）"
    print("  ✅ MAP:真实候选含记忆蓝图段 + 装机填充态命中 + 变异坍缩形态必红（P1-1 承重回归钉）")
    ok = total = 0
    for fp, want, note in cases:
        got = sum(1 for pat, _l, _t in RULES if re.search(pat, fp))
        total += 1
        if got == want:
            ok += 1
            print(f"  PASS {note} got={got}")
        else:
            print(f"  FAIL {note} want={want} got={got}")
    print(f"reflux self-test {ok}/{total} " + ("PASS" if ok == total else "FAIL"))
    # P0-1 三真律④（2026-12-13·§3.9j）：MUT 对账标记——变异腿=真实历史坍缩串
    #   [记忆共享中心]/脚本中心/变更回流映射表.md（来源=06 行 21-25/07 行 14-31 事故原文·MUT-REAL-HISTORY），
    #   断言严格（⛔or 宽兜底·07 实证 or "记忆" 让旧坏形态通过）。聚合器 guard_selftest_check 对账。
    print("MUT:OK" if ok == total else "MUT:FAIL")
    print("MUT-REAL-HISTORY: [记忆共享中心]/脚本中心/变更回流映射表.md（来源 06/07 P1-1 事故原文全形）")
    return 0 if ok == total else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(_selftest())
    try:
        main()
    except Exception:
        pass
    sys.exit(0)   # 恒定放行·⛔不阻断
