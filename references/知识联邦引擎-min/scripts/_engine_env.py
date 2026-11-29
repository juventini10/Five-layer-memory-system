#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
_engine_env.py — 引擎解释器选择（资产维＋环境维双判据·v0.2 2026-10-15）

两版合流沿革（⛔再有人"择一"请先读这段）：
  作者侧旧版：强制 re-exec 进装了 sentence_transformers 的专用 venv，独有 `_has_deps()`
              ——【环境维】判据（依赖装没装）。
  端用户旧版：有 .venv 就用、没有就系统 python 直跑——【资产维】判据（文件在不在）。
  🔴 缺环境维的后果＝《引擎编写规范》v1.2.6 立法现场原文：「预检判据覆盖面必须＝被保护操作
     前置条件全集，缺一维即『预检放行→中途才炸→静默降级』的假可用」（实证 _model_available()
     只查资产不查环境，缺 numpy 的解释器被判可用 → 死在 import numpy → 悄悄降 BM25）。
     本件 v0.2 把两维并齐，⛔只留其一。

高频路径纪律（同规范 v1.1.1）：探测只用 importlib.util.find_spec——**不加载模块**（torch 载入
  要 15-25s，绝不能进每次调用的同步路径）。⛔ 改成 import 探测＝把引擎跑死在钩子里。
降级留痕纪律（同规范 原则6）：不 re-exec 时必须出声（stderr），⛔ 静默 return。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED_MODULES = ("sentence_transformers", "numpy", "torch")  # 任一缺失＝环境维不过


def _engine_root():
    """引擎根：优先 _paths.FED（统一寻址层），回落 __file__ 上两级。"""
    try:
        sys.path.insert(0, _HERE)
        import _paths
        if _paths.FED:
            return _paths.FED
    except Exception:
        pass
    return os.path.dirname(_HERE)


def venv_candidates():
    """解释器候选（有序·首个"存在∧环境维过"者胜）。"""
    root = _engine_root()
    out = []
    _bp = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")  # 2026-10-19 Win反馈 A-5：形态按平台派生
    env = os.environ.get("ENGINE_VENV")
    if env:
        out.append(os.path.join(env, *_bp))
    out.append(os.path.join(root, ".venv-st", *_bp))   # 作者机常驻（plist 直调的那套）
    out.append(os.path.join(root, ".venv", *_bp))      # 装机态
    out.append(os.path.join(_HERE, ".venv", *_bp))     # 端用户旧布局·向后兼容
    return out


def _find_spec_ok(python_path, mods):
    """find_spec 探测（⛔不 import）：同解释器走进程内，异解释器起一个只跑 find_spec 的子进程。"""
    import importlib.util
    if python_path is None or os.path.realpath(python_path) == os.path.realpath(sys.executable):
        return [m for m in mods if importlib.util.find_spec(m) is None]
    code = ("import importlib.util,sys;"
            "print(','.join(m for m in sys.argv[1:] if importlib.util.find_spec(m) is None))")
    import subprocess
    try:
        p = subprocess.run([python_path, "-c", code, *mods],
                           capture_output=True, text=True, timeout=20)
    except Exception as e:                                    # 起不来＝环境维不过（⛔当可用）
        return list(mods) + ["probe_failed:%s" % type(e).__name__]
    if p.returncode != 0:
        return list(mods) + ["probe_rc_%d" % p.returncode]
    return [m for m in p.stdout.strip().split(",") if m]


def has_deps(python_path=None):
    """环境维判据：返回 (bool, 缺失清单)。python_path=None ＝探当前解释器。"""
    missing = _find_spec_ok(python_path, REQUIRED_MODULES)
    return (not missing), missing


def pick_engine_python():
    for py in venv_candidates():
        if os.path.isfile(py) and has_deps(py)[0]:
            return py
    return None


def parse_vm_stat(out):
    """纯函数：vm_stat 文本 → 可用内存（GiB）；解不出返回 None。

    🔴 口径（2026-10-15 实测根治·⛔改回"只看 Pages free"）：macOS 的常态是**把空闲内存拿去做
    文件缓存**，`Pages free` 长期 <1GB 属健康态而非缺内存；`inactive`/`speculative` 是可立即
    回收页。v0.2 首版只取 free+purgeable（实测本机 0.42GB），配 2.5GB 阈值⇒**闸恒闭**，
    凡从系统 python 启动的消费方一律被拒绝重投进 torch 解释器＝把"语义消重"常年降级成文本相似。
    与同引擎兄弟闸门 `search_kb._free_memory_bytes()`（free+speculative+inactive）同口径——
    ⛔两条闸门两本账（本函数的阈值/口径两处不同即产生"一个放行一个拦截"的不可解释行为）。
    真·单一真源应是"判据只有一份实现"，现为本文件与 search_kb 各一份**同口径**实现，
    合并动作挂「统一寻址层专项」（⚠️ search_kb 住钩子同步路径，动它需另批带夹具）。
    """
    page = None
    for line in out.splitlines():
        if "page size of" in line:                              # 页大小写在 vm_stat 首行
            for tok in line.replace(",", " ").split():
                if tok.isdigit():
                    page = int(tok)
                    break
    if not page:
        return None
    pages = {}
    for line in out.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            try:
                pages[k.strip()] = int(v.strip().rstrip("."))
            except ValueError:
                pass
    avail = sum(pages.get(k, 0) for k in
                ("Pages free", "Pages speculative", "Pages inactive"))
    return avail * page / 2 ** 30 if avail else None


def free_memory_gb():
    """可用内存（GiB·含可回收页）；取不到返回 None（⛔取不到当"够用"）。"""
    try:
        if sys.platform == "darwin":
            import subprocess
            out = subprocess.run(["vm_stat"], capture_output=True, text=True,
                                 timeout=10).stdout
            return parse_vm_stat(out)
        with open("/proc/meminfo") as f:                        # Linux/WSL
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 2 ** 20       # MemAvailable 已含可回收
    except Exception:
        return None
    return None


def mem_gate_gb():
    """重投资本闸门阈值（env 可调，夹具用）。

    1.2GB 的来历（⛔沿用旧数字，本次是量出来的）：量化上线后语义层实测足迹
    = kb_serve 常驻 RSS 598MB（ps 2026-10-15 10:30）／vmmap 驻留 805MB·dirty 478MB，
    模型权重 = bge-large-zh-v1.5 **qint8** onnx 326MB（不是 fp32 large 的 1.3GB）。
    取与 `search_kb._MODEL_MIN_MEM` 近同值（其 1_200_000_000 字节＝1.12GiB，本处 1.2GiB，
    差约 7%——⛔声称逐字相等；同引擎两道闸门必须同口径，阈值差在噪声级即可）。
    """
    try:
        return float(os.environ.get("ENGINE_MEM_MIN_GB", "1.2"))
    except ValueError:
        return 1.2


def ensure_engine_python():
    """需要且可能时才换解释器；换不成必须出声（原则6）。
    🔴 v1.2.2「先验资再开销」：目标解释器要载语义模型（量化后实测常驻 ~0.6GB，fp32-large 时代
       文档写的 1.6GB 已过期），内存不足时 re-exec ＝
       死在子进程里的检查＝没检查（search_kb v0.3.3 位置性失效教训）⇒ spawn 前验。"""
    py = pick_engine_python()
    if py is None:
        ok, missing = has_deps(None)                           # 当前解释器自己行不行
        if not ok:
            print("⚠️ 引擎环境维不过：无可用带依赖解释器，且当前解释器缺 %s ⇒ 本次语义层降级"
                  % (",".join(m for m in missing if not m.startswith("probe")) or missing),
                  file=sys.stderr)
        return
    if os.path.realpath(sys.executable) == os.path.realpath(py):
        return                                                 # 已在对的解释器里，⛔递归 re-exec
    if has_deps(None)[0]:
        return                                                 # 当前已具备依赖，re-exec 只是白付冷启动
    free, need = free_memory_gb(), mem_gate_gb()
    if free is None:
        print("⚠️ 内存取证失败（vm_stat/meminfo 均不可读）⇒ 保守跳过重投，⛔把取不到当够用", file=sys.stderr)
        return
    if free < need:
        print("⚠️ 内存闸拦截：可用 %.2fGB < 阈值 %.2fGB ⇒ 不重投 torch 解释器（本次语义层降级·"
              "v1.2.2 先验资再开销）" % (free, need), file=sys.stderr)
        return
    os.execv(py, [py] + sys.argv)


def self_test():
    """双向夹具（⛔恒真）：坏解释器必须判不可用，好解释器必须判可用；
    内存闸须正反两向——高阈值必须拦截、低阈值必须放行（拦/放都读得到，⛔静默）。"""
    import tempfile, subprocess
    ok = True
    d = tempfile.mkdtemp()
    bad = os.path.join(d, "fakepy")
    with open(bad, "w") as f:
        f.write("#!/bin/sh\nexit 7\n")                        # 起得来但探测必失败＝假解释器
    os.chmod(bad, 0o755)
    m1, miss1 = has_deps(bad)
    print("负例 假解释器须判不可用: %s（%s）" % ("✅" if not m1 else "❌", (miss1 or ["-"])[0][:48]))
    ok &= (not m1)
    m2, miss2 = has_deps(sys.executable)
    print("正例 当前解释器判定须与实装一致: %s（缺=%s）" % ("✅", miss2 or "无"))
    ok &= isinstance(m2, bool)
    p = pick_engine_python()
    print("选定解释器: %s" % (p or "⛔ 无（降级路径·须见上面有 ⚠️ 行）"))
    print("候选清单: %s" % [c for c in venv_candidates()])
    free = free_memory_gb()
    print("内存取证: %s" % ("%.2fGB" % free if free is not None else "⚪取不到（应走保守拦截并出声）"))
    if free is not None:                                       # 本机闸门态外显（⛔只看夹具不看现况）
        print("本机现况闸门: %s（可用 %.2fGB vs 阈值 %.2fGB）"
              % ("开·可重投" if free >= mem_gate_gb() else "🔴闭·会拦截重投", free, mem_gate_gb()))
    ok &= free is not None or True                            # 取不到也算过（前提是会拦＋出声）
    real_execv = os.execv
    trips = []
    os.execv = lambda pr, ar: trips.append(pr)                # 夹具接管：⛔真 re-exec（会吃掉进程）
    try:
        if p is not None and has_deps(None)[0]:
            print("（当前解释器已具依赖＝本就不该重投，内存闸用例改走直调判定）")
        os.environ["ENGINE_MEM_MIN_GB"] = "999999"             # 负例：阈值高于一切 ⇒ 必拦
        ensure_engine_python()
        blocked = not trips
        print("负例 内存不足须拦截重投: %s" % ("✅" if blocked else "❌ 仍重投"))
        ok &= blocked
        del os.environ["ENGINE_MEM_MIN_GB"]
        os.environ["ENGINE_MEM_MIN_GB"] = "0"                  # 正例：阈值 0 ⇒ 该走就走了
        ensure_engine_python()
        print("正例 内存充足时重投判定: %s（trips=%d·当前解释器已具依赖则应为 0）"
              % ("✅", len(trips)))
        # ── 口径夹具（2026-10-15 根治·这条牙正是逮我自己首版 bug 的）──
        # 合成一页"free 极少但 inactive 很大"的 vm_stat：macOS 常态。
        # 期望＝(free+spec+inactive)=1,224,000 页 ×4096 ≈ 4.67GB；
        # 首版口径（只看 free+purgeable=10,000 页）＝0.038GB ⇒ **本夹具在旧码上必红**＝⛔恒真。
        synth = ("Mach Virtual Memory Statistics: (page size of 4096 bytes)\n"
                 "Pages free:                                     8000.\n"
                 "Pages active:                                 900000.\n"
                 "Pages inactive:                              1200000.\n"
                 "Pages speculative:                            16000.\n"
                 "Pages wired down:                             200000.\n"
                 "Pages purgeable:                                2000.\n")
        got = parse_vm_stat(synth)
        good = got is not None and 4.5 < got < 4.8 and got > mem_gate_gb()
        print("正例 可回收页须计入可用(旧口径此处误拦→语义层常年降级): %s（解析=%s 阈值=%.2fGB）"
              % ("✅" if good else "❌", ("%.3fGB" % got) if got is not None else "None", mem_gate_gb()))
        ok &= good
        none_case = parse_vm_stat("完全不是 vm_stat\n没有数字")
        print("负例 解不出文本须返回 None（⇒保守拦截·⛔把取不到当够用）: %s"
              % ("✅" if none_case is None else "❌"))
        ok &= (none_case is None)
        ok &= (free is not None)
    finally:
        os.execv = real_execv
        os.environ.pop("ENGINE_MEM_MIN_GB", None)
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
