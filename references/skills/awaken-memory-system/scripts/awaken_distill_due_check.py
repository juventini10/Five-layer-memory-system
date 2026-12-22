#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""awaken-memory-system 8.0 阶段③ — 蒸馏待办三级阈值检测（patrol.md §2 逻辑·脚本化）

输入：蒸馏中心.md 路径（默认 [记忆共享中心]/记忆蒸馏/蒸馏中心.md·可用位置参数覆盖）
输出：每行一条待办 DUE|<级别>|<蒸馏类型>|<预期下次>|<说明>；无待办输出 NONE
      v8.5.4：0 可解析行（格式漂移/空文件）≠ 无待办——stdout 契约仍为 NONE（消费者
      patrol.py/SKILL V3 只认该字面），但 stderr 显形 NO_ROWS 警告，静默假绿通道关闭。
退出码：0=检测成功（含无待办）；1=文件缺失/读取失败
设计约束：⛔不硬编码蒸馏类型（动态解析·未来新增类型自动支持·patrol.md §2）；
          ⛔只读不写（检测不越界写入·跨 Skill 边界）。
"""
# Win console UTF-8 guard (auto by clock-loop 1.7.2)
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception: pass
import datetime
import sys
from pathlib import Path

DEFAULT_CENTER = Path('[记忆共享中心]') / "记忆蒸馏" / "蒸馏中心.md"
TODAY = datetime.date.today()

LEVEL_ORDER = {"🔴严重逾期": 0, "🟡已逾期": 1, "🔵即将到期": 2}


class EmptyCenterError(ValueError):
    pass


def _core():
    """加载公共口径模块 distill_due_core.py（与本脚本同目录·随 Skill 自分发）。

    🔴 2026-10-03 位置根治：原为 `Path.home()/"[记忆共享中心]"/"开发工具"/...` 硬编码绝对路径
       ⇒ ① 开发工具/ 是作者侧资产·不入包 ⇒ 端用户装完必然 ModuleNotFoundError
       ② 依赖记忆中心目录名叫「个人AI档案」，换名即失效。
       现改为同目录相对解析 —— 本脚本与 core 同住 awaken/scripts/，随 Skill 走·到哪都能加载。
       判据依据：triwich L2 裁决「逻辑中立 / 物理位置 / 路径解析」三属性正交：
       中立性由「双方消费同一份代码」保证，不依赖代码躺在哪个目录。
    """
    import importlib.util
    p = Path(__file__).resolve().parent / "distill_due_core.py"
    if not p.exists():
        raise FileNotFoundError(
            f"蒸馏判定公共口径模块缺失: {p} —— 本 Skill 自包含件，请检查 awaken/scripts/ 是否完整"
        )
    spec = importlib.util.spec_from_file_location("distill_due_core", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def expected_from_center(path: Path):
    """读取账行并委托公共核心取每种类型最后一条预期日期。"""
    content = path.read_text(encoding="utf-8")
    core = _core()
    rows = core.seal_rows(content)
    if not rows:
        raise EmptyCenterError(str(path))
    types = {row[1]: {"match": row[1], "normalize": True} for row in rows}
    expected = core.extract_expected(content, types)
    for typ, date in expected.items():
        try:
            datetime.date.fromisoformat(date)
        except ValueError as exc:
            raise ValueError(f"{path}: {typ} 的预期日期非法: {date}") from exc
    return expected


def classify(nxt: datetime.date):
    """三级阈值（patrol.md §2）·口径真源 = distill_due_core.classify（FU-81 丙方案落地 2026-10-10）。

    原实现为本文件私有一份，与 core.classify 同构（同一逻辑双写）——
    口径=分桶+取行+阈值三要素，10-02 v8.3.1 只上了前两者，阈值是残留的结构欠账
    （改一处阈值另一处必漂）。本次落地=三要素全链单真源；
    dashboard（awaken_health_dashboard 经 ddc.classify）自动随本行同口径。
    """
    return _core().classify(nxt.isoformat(), TODAY)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CENTER
    try:
        expected = expected_from_center(path)
    except EmptyCenterError:
        print("⚠️ NO_ROWS: 蒸馏中心解析出 0 条账行（格式漂移或空文件？须人工查表头/列序）: %s" % path,
              file=sys.stderr)
        print("NONE")
        return
    except (OSError, ValueError) as exc:
        print(f"ERROR 蒸馏取数失败: {path}: {exc}", file=sys.stderr)
        sys.exit(1)
    due = []
    for typ, exp_s in expected.items():
        level, detail = classify(datetime.date.fromisoformat(exp_s))
        if level:
            due.append((LEVEL_ORDER[level], f"DUE|{level}|{typ}|{exp_s}|{detail}"))
    if not due:
        print("NONE")
        return
    for _, line in sorted(due, key=lambda x: (x[0], x[1])):
        print(line)


if __name__ == "__main__":
    main()
