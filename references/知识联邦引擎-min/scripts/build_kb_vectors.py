#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_kb_vectors.py v0.1 — 第二刀：知识池/立场卡/读书笔记/Skill 全量 bge 向量库

与 search_kb.py 的 build_docs() 同源（BM25 索引与向量库天然对齐）：
  文档文本 = title + summary + 正文前 500 字（与 search_kb 索引文本一致）。

缓存：知识联邦引擎/vectors/kb_vectors.json
  {"model", "generated", "vectors": {path: [1024 floats]}, "hashes": {path: md5}}
增量：文档文本 md5 变化才重算单条；模型名变化 → 整体重建（仿 collision_scan D-F2）。

用法：
  python3 build_kb_vectors.py            # 构建/增量更新
  python3 build_kb_vectors.py --status   # 查看缓存状态
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import os
import sys
import json
import glob
import hashlib
try:
    import fcntl          # Unix/macOS：文件锁防并发撕裂
except ImportError:
    # Windows 无 fcntl——本件属对外发布包，必须能在 Win 导入并运行。
    # 降级守设计律②「降级不阻塞」：保 API 形状的空实现，锁变 no-op，功能不受阻；
    # 并发撕裂风险由本件自身幂等设计兜（缓存整写＋目录内建）。
    # ⚠️ 同型守卫共三处（build_kb_vectors / audit_search_kb / transcript_reader），
    #    改语义须三处一起改；platform_compat.py 的 Unix-only 检查盯回归。
    class _NoFcntl:
        LOCK_EX = LOCK_UN = LOCK_NB = 0

        @staticmethod
        def flock(fh, op):
            return None
    fcntl = _NoFcntl()
import time
from datetime import datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
try:
    import search_kb as skb  # 复用 build_docs（单一文档源）
except ImportError:
    # 端用户态：search_kb.py 扁平部署在 [MC]/脚本中心/（本件在 脚本中心/知识联邦引擎/scripts/）
    _d = _HERE
    for _ in range(6):
        _d = os.path.dirname(_d)
        if os.path.basename(_d) == "脚本中心":
            sys.path.insert(0, _d)
            break
        if _d == os.path.dirname(_d):
            break
    import search_kb as skb

FED = os.path.dirname(_HERE)  # = 引擎根（_HERE 已是 scripts 目录）
CACHE_FILE = os.path.join(FED, "vectors", "kb_vectors.json")
# ── v1.3 向量库二进制化（2026-10-06 你令·治检索"看心情"不稳）──
# 病灶（search_kb profile 实测）：_load_vectors 占 search 总耗时 79.9%（6.25s/7.80s），
#   因 70.6MB 明文 JSON 单次 json.load 6.3~7.9s；DOCS_TTL=120s 到点后每个静默期首查必重载，
#   实测 8.34s > 钩子 8s 硬截止 = 静默放行（召回成功率被钉在 ~75%）。
# 修法：同数据双写——JSON 保留（回退 + e_knife_gate/switch_model.sh/consistency_guard 仍读），
#   另写 float16 .npy + meta（6.3MB·加载 0.034s·加速 76.8×）。⛔不动模型、不动向量算法。
NPY_FILE = os.path.join(FED, "vectors", "kb_vectors.npy")
NPY_META = os.path.join(FED, "vectors", "kb_vectors_meta.json")
LOCK_PATH = os.path.join(FED, "vectors", ".build.lock")  # 进程级互斥（防 fswatch 守护/regen/自动化 并发抢写）
MODEL_NAME = os.environ.get("KB_MODEL") or "BAAI/bge-base-zh-v1.5"  # 默认已切 base（2026-09-10 eval 22/24 通过）；回滚=KB_MODEL=BAAI/bge-large-zh-v1.5  # KB_MODEL 环境覆盖（与 search_kb 同步）
# v0.3.6b 量化接入（与 search_kb 同判定）：量化目录存在→身份标签切换→缓存全量重建（防 fp32/int8 向量混搭）
QUANT_DIR = os.path.join(FED, "models", "bge-large-zh-v1.5-qint8-avx2")
# v1.2 标签诚实化（2026-10-06 你裁决留量化版）：量化产物=large 的 int8，标签如实记 large
# （原 MODEL_NAME+@qint8 在默认 base 时把 store 记成 base@qint8=误导）。与 search_kb 同源。
MODEL_EFFECTIVE = ("BAAI/bge-large-zh-v1.5@qint8-avx2" if os.path.isdir(QUANT_DIR) and
                   os.path.isfile(os.path.join(QUANT_DIR, "onnx", "model_qint8_avx2.onnx"))
                   else MODEL_NAME)

# ── 语义层解释器自路由 + 资产预检（端用户态·2026-09-30）──
# 端用户 venv 建在脚本中心内（INSTALL.md Phase C2）；作者态为 FED/.venv-st。任一存在即可重投。
_BP = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")  # 2026-10-19 Win反馈 A-6
_VENV_CANDIDATES = (
    os.path.join(FED, ".venv-st", *_BP),
    os.path.join(FED, ".venv", *_BP),
    os.path.join(FED, "scripts", ".venv", *_BP),
)
_HUB_CACHE = os.path.expanduser("~/.cache/huggingface/hub")
_ST_CACHE = os.path.expanduser("~/.cache/torch/sentence_transformers")
_MODEL_TAG = MODEL_NAME.split("/")[-1]


def _venv_python():
    for p in _VENV_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def _model_cached():
    for d in (_HUB_CACHE, _ST_CACHE):
        if os.path.isdir(d) and any(_MODEL_TAG in x for x in os.listdir(d)):
            return True
    return os.path.isdir(QUANT_DIR)


def _semantic_ready():
    """语义层就绪判据：依赖 + 模型资产（缺任一 → 跳过构建·优雅降级不阻塞调用方）"""
    import importlib.util as _ilu
    if _ilu.find_spec("sentence_transformers") is None:
        return False, "未装 sentence_transformers"
    if not _model_cached():
        return False, f"模型缓存缺失（{_MODEL_TAG}）"
    return True, ""


def acquire_lock():
    """独占锁：任意两个 build 进程（fswatch 守护进程 / regen 直接调 / 自动化）串行化，根除并发写竞争。
    根因（2026-08-16 第一性原理根治）：fswatch 监听 build 自身写出的 kb_vectors.json 会重入触发 daemon，
    与 regen 直接调用形成双 writer 竞态 → load_cache 读半成品 JSON（JSONDecodeError）/ os.replace 时目标被
    备份改名移走（ENOENT）。
    取不到锁（另一 build 进行中）= 它会在写完时顺带刷新向量，本进程安全 no-op 退出，绝不并发写。"""
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    lf = open(LOCK_PATH, "w")
    deadline = time.time() + 60
    while time.time() < deadline:
        try:
            fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return lf
        except OSError:
            time.sleep(0.5)
    print("⚠️ 另一 build 进行中且 60s 超时，跳过（向量库由它更新）")
    sys.exit(0)


def release_lock(lf):
    try:
        fcntl.flock(lf, fcntl.LOCK_UN)
    except Exception:
        pass
    try:
        lf.close()
    except Exception:
        pass


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def doc_text(d):
    """与 search_kb 索引对齐的编码文本（B' 修复：去除 [:600] 硬截，text 已优先承重字段）"""
    return d["title"] + " " + d["summary"] + " " + d["text"]


def load_cache():
    if os.path.isfile(CACHE_FILE):
        c = json.load(open(CACHE_FILE, encoding="utf-8"))
        if c.get("model") == MODEL_EFFECTIVE:
            return c
    return {"model": MODEL_EFFECTIVE, "generated": now_str(), "vectors": {}, "hashes": {}}


def _npy_fresh(cache):
    """npy 是否与 JSON 同步：两件齐 + 标签同 + 条数同 + generated 同（时间戳对齐判据）。
    任一不满足 → False（触发补写）。⛔不比较向量内容（70MB 全量比对代价高于重建）。"""
    if not (os.path.isfile(NPY_FILE) and os.path.isfile(NPY_META)):
        return False
    try:
        meta = json.load(open(NPY_META, encoding="utf-8"))
    except Exception:
        return False
    return (meta.get("model") == cache.get("model")
            and meta.get("generated") == cache.get("generated")
            and len(meta.get("paths") or []) == len(cache.get("vectors") or {}))


def _dump_npy(cache):
    """写 float16 .npy + meta（paths 顺序 = 行号，单一真源=meta.paths）。

    ⚠️ 顺序敏感：paths 与 M 的行必须严格同序，故先固化 paths 再按同一 list 建 M。
    原子写：npy 走 .tmp + os.replace（半截文件被 search_kb 读到 = 静默降级 BM25）。
    """
    import numpy as np
    vecs = cache.get("vectors") or {}
    if not vecs:
        return 0
    paths = list(vecs.keys())
    M = np.empty((len(paths), len(vecs[paths[0]])), dtype=np.float16)
    for i, p in enumerate(paths):
        M[i] = np.asarray(vecs[p], dtype=np.float16)
    meta = {"model": cache.get("model"), "generated": cache.get("generated"),
            "paths": paths, "shape": list(M.shape), "dtype": "float16",
            "note": "v1.3 二进制向量库·float16；search_kb._load_vectors_npy 读此件（JSON 为回退）"}
    os.makedirs(os.path.dirname(NPY_FILE), exist_ok=True)
    tmp = NPY_FILE + ".tmp.npy"
    with open(tmp, "wb") as f:
        np.save(f, M, allow_pickle=False)
    tmpj = NPY_META + ".tmp"
    with open(tmpj, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    # ⚠️ 背靠背双 replace（2026-10-11 kb_serve 毛刺根治·任务卡队列②）：
    #    旧序 npy replace→meta dump(378KB·几十ms)→meta replace 留窗口，
    #    daemon TTL reload 撞上 = 读到 新npy+旧meta → 校验失败回落 76MB JSON = 8s 毛刺。
    os.replace(tmp, NPY_FILE)
    os.replace(tmpj, NPY_META)
    return M.shape[0]


def build():
    docs = skb.build_docs()
    print(f"📚 文档源: {len(docs)} 条（知识池/立场卡/读书笔记/概念卡/Skill）")

    cache = load_cache()
    todo, keep = [], {}
    for p, d in docs.items():
        h = hashlib.md5(doc_text(d).encode("utf-8")).hexdigest()
        # PAT-080 根治：增量"已建"判定须同时验产物非空——旧只验 hash，null 向量连同 hash 写入后被永久误跳过=静默烂数据（输入指纹≠产物存在）
        if cache["hashes"].get(p) == h and cache["vectors"].get(p):
            keep[p] = cache["vectors"].get(p)  # 未变 → 复用
        else:
            todo.append((p, doc_text(d)))
    if keep:
        print(f"♻️  复用 {len(keep)} 条（未变）| 🔄 需重算 {len(todo)} 条")

    if not todo:
        # C-2 库容治理修补（2026-10-17·模块C专项卡）：旧早退分支只比 hash 不收口集合缩小——
        # 白名单排除/文件删除后条目变少但余者未变 → todo 空 → 残留向量永久滞留（排除落空）。
        live = set(docs.keys())
        _stale = {k for k in cache["vectors"] if k not in live} | {k for k in cache["hashes"] if k not in live}
        if _stale:
            for k in _stale:
                cache["vectors"].pop(k, None); cache["hashes"].pop(k, None)
            cache["generated"] = now_str()
            _atomic_dump(cache)
            n = _dump_npy(cache)
            print(f"🧹 清理集合缩小残留向量 {len(_stale)} 条（C-2 白名单排除生效）→ 现 {len(cache['vectors'])} 条 | npy {n} 条")
            return 0
        # 无变化=不碰文件：原实现会改写 kb_vectors.json → 触发 fswatch 无限重建循环 + 并发写竞争
        # （2026-08-16 第一性原理根治：改写即被 fswatch 捕获→重入 daemon→再改写→死循环）
        print(f"✅ 无变化，缓存已是最新（未改写，避免 fswatch 重入）: {CACHE_FILE}")
        # v1.3：npy 是派生物（JSON 的镜像）——JSON 已最新而 npy 缺失/不符时补写（不改 JSON·不触发 fswatch）
        if not _npy_fresh(cache):
            n = _dump_npy(cache)
            print(f"🔁 已补写二进制向量库（npy 缺失/过期）: {n} 条 → {NPY_FILE}")
        else:
            print(f"✅ 二进制向量库已是最新: {NPY_FILE}")
        return 0

    from sentence_transformers import SentenceTransformer
    if os.path.isdir(QUANT_DIR):
        print(f"🧠 加载量化模型 {QUANT_DIR}（int8 onnx）...")
        model = SentenceTransformer(QUANT_DIR, backend="onnx",
                                    model_kwargs={"file_name": "onnx/model_qint8_avx2.onnx",
                                                  "provider": "CPUExecutionProvider"},
                                    local_files_only=True)
        # v1.1（2026-10-06）：强制 CPU EP——macOS CoreML EP 在本机 Intel 工具链跑 attention 节点必崩
        # （v1.16 node132 墙·STAGE4 17:26 实弹复现），崩=向量库重编中断。CPU int8 速度可接受。
    else:
        print(f"🧠 加载模型 {MODEL_NAME} ...")
        model = SentenceTransformer(MODEL_NAME, local_files_only=True)  # 纯本地，不走 huggingface 联网检查
    texts = [t for _, t in todo]
    print(f"⚙️  编码 {len(texts)} 条（首次较慢，之后增量极快）...")
    vecs = model.encode(texts, normalize_embeddings=True, batch_size=32)

    new_hashes = dict(cache["hashes"])
    new_vectors = dict(keep)
    for (p, t), v in zip(todo, vecs):
        new_hashes[p] = hashlib.md5(t.encode("utf-8")).hexdigest()
        new_vectors[p] = [float(x) for x in v]
    # 清理已删除文档的残留向量
    live = set(docs.keys())
    for p in [k for k in new_vectors if k not in live]:
        new_vectors.pop(p, None); new_hashes.pop(p, None)

    cache.update({"generated": now_str(), "vectors": new_vectors, "hashes": new_hashes})
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    _atomic_dump(cache)
    n = _dump_npy(cache)
    print(f"✅ 向量库已更新: {len(new_vectors)} 条 | {CACHE_FILE}")
    print(f"✅ 二进制向量库已同步: {n} 条 | {NPY_FILE}（float16·加载 ~0.03s）")
    return 0


def _atomic_dump(cache):
    """原子写：临时文件 + os.replace——⛔直接写目标文件=重建期间中间态损坏
    （2026-08-16 体检实证：kb_vectors.json 写入中被 search_kb 读到 JSONDecodeError→降级纯 BM25）
    makedirs 内置：根除「vectors/ 目录不存在」崩溃路径（原仅在 if todo 分支建目录，
    if not todo 分支调本函数时目录缺失即 FileNotFoundError；2026-08-16 第一性原理修复）"""
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    tmp = CACHE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    os.replace(tmp, CACHE_FILE)


def status():
    if not os.path.isfile(CACHE_FILE):
        print("向量库不存在（先跑 build_kb_vectors.py）"); return 0
    c = json.load(open(CACHE_FILE, encoding="utf-8"))
    print(f"模型: {c['model']} | 生成: {c['generated']} | 向量数: {len(c['vectors'])}")
    # v1.3：JSON 与 npy 双面状态并列（npy 缺失不阻断——search_kb 自动回落 JSON）
    if os.path.isfile(NPY_FILE) and os.path.isfile(NPY_META):
        m = json.load(open(NPY_META, encoding="utf-8"))
        ok = (m.get("model") == c.get("model") and m.get("generated") == c.get("generated")
              and len(m.get("paths") or []) == len(c["vectors"]))
        print(f"二进制: {'✅ 同步' if ok else '⚠️ 与 JSON 不同步（跑一次 build 自动补写）'} | "
              f"{os.path.getsize(NPY_FILE)/1048576:.1f}MB | shape={m.get('shape')}")
    else:
        print("二进制: ❌ 缺失（跑一次 build_kb_vectors.py 自动补写）")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--status":
        sys.exit(status())
    # 语义层自路由：当前解释器缺依赖/资产 → 重投候选 venv（作者态 .venv-st / 端用户态脚本中心内 venv）。
    # 重投后仍不就绪（venv 内也没装）→ realpath 相等不再重投 → 显式跳过，⛔不阻塞调用方（regen check=False）。
    _ok, _why = _semantic_ready()
    if not _ok:
        _vp = _venv_python()
        if _vp and os.path.realpath(sys.executable) != os.path.realpath(_vp):
            os.execv(_vp, [_vp, os.path.abspath(__file__)] + sys.argv[1:])
        print(f"⚠️ 语义层不可用（{_why}）→ 跳过向量库构建（检索降级纯 BM25）")
        sys.exit(0)
    lf = acquire_lock()
    try:
        sys.exit(build())
    finally:
        release_lock(lf)
