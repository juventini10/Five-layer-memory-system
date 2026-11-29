#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cross_type_collision_scan.py v1.0 — 蓝图索引卡↔立场卡跨类型碰撞扫描
职责: 基于kb_vectors.json向量缓存，计算每张蓝图索引卡与所有立场卡的余弦相似度，
      找出top-5最相关立场卡，生成跨类型碰撞候选清单。
      零模型加载，纯向量计算，秒级完成。
设计依据: 知识库设计哲学"碰撞产生洞察"——相关卡片自动碰撞→多视角评测→reconcile→回写
用法: python3 cross_type_collision_scan.py [--top N] [--threshold 0.3] [--output path]
v1.0: 蓝图索引卡↔立场卡跨类型碰撞，纯向量计算，输出Markdown碰撞候选清单。
"""
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
import sys, os, json, argparse, math
from datetime import datetime

# ==== 路径配置（端用户版（2026-10-10 腿F案入包·真源=中心引擎 scripts/（旧址 2026-10-15 C 批退役）·路径收口 _paths 零硬编码）） ====
from _paths import INSTALLED, FED, AILIB_DIR
VECTORS_FILE = os.path.join(FED, "vectors", "kb_vectors.json") if FED else None
DEFAULT_OUTPUT = (os.path.join(AILIB_DIR, "跨类型碰撞候选-蓝图索引卡↔立场卡.md")
                  if AILIB_DIR else os.path.join(os.getcwd(), "跨类型碰撞候选-蓝图索引卡↔立场卡.md"))

def cosine_similarity(v1, v2):
    """余弦相似度"""
    dot = sum(a*b for a,b in zip(v1,v2))
    norm1 = math.sqrt(sum(a*a for a in v1))
    norm2 = math.sqrt(sum(b*b for b in v2))
    if norm1 == 0 or norm2 == 0:
        return 0
    return dot / (norm1 * norm2)

def extract_card_name(path):
    """从文件路径提取卡片名称"""
    basename = os.path.basename(path)
    # 蓝图索引卡-成长箱设计哲学.md → 成长箱设计哲学
    name = basename.replace("蓝图索引卡-", "").replace(".md", "")
    # 立场卡#S001-标题.md → S001-标题
    if name.startswith("立场卡#"):
        name = name.replace("立场卡#", "")
    return name

# ── v1.1 判据批（2026-10-15 批D·台账③"cross_type 按其对象空间另立判据"挂账闭）──
# band 来源=2026-09 实测分布（蓝图↔立场均分 0.57·top1 0.65-0.74）·⚠️ 系 bge 换型前样本，
# 当前模型复核=挂观察（⛔强灌 ③批碰撞检测带——对象空间不同）。CLI --bands 可覆。
DEFAULT_BANDS = (0.70, 0.67, 0.64)  # (强共识, 互补, 潜在碰撞下限=threshold 默认)

BANDS = DEFAULT_BANDS  # main() 按 --bands 覆写


def classify_collision(score):
    """根据相似度分数分类碰撞类型（基于实测分布校准：蓝图↔立场卡平均分0.57，top1在0.65-0.74）"""
    b_hi, b_mid, b_low = BANDS
    if score >= b_hi:
        return "🔥 强共识", "立场卡与蓝图设计哲学高度一致，可互相印证（top1级别）"
    elif score >= b_mid:
        return "⚡ 互补", "立场卡补充了蓝图设计哲学的具体应用场景（top2-3级别）"
    elif score >= b_low:
        return "💡 潜在碰撞", "可能存在共识或冲突，需人工审阅（top4-5级别）"
    else:
        return "弱相关", "相似度较低，暂不推荐碰撞"

def main():
    parser = argparse.ArgumentParser(description="蓝图索引卡↔立场卡跨类型碰撞扫描")
    parser.add_argument("--top", type=int, default=5, help="每张蓝图索引卡返回top-N立场卡")
    parser.add_argument("--left", choices=("blueprint", "concept", "index"), default="blueprint", help="左池卡型（v1.2 补向：blueprint=蓝图↔立场 / concept=概念卡↔立场）")
    parser.add_argument("--threshold", type=float, default=None, help="最低相似度阈值（默认取 bands 第三档）")
    parser.add_argument("--bands", default=None, help="三档带逗号分隔如 0.70,0.67,0.64（调整须绑实测来源·⛔凭手感）")
    parser.add_argument("--self-test", action="store_true", dest="self_test")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="输出文件路径")
    args = parser.parse_args()
    if args.self_test:
        raise SystemExit(_self_test())
    global BANDS
    if args.bands:
        BANDS = tuple(float(x) for x in args.bands.split(","))
        assert len(BANDS) == 3 and BANDS[0] > BANDS[1] > BANDS[2], "--bands 须降序三档"
    thr = args.threshold if args.threshold is not None else BANDS[2]

    if not INSTALLED or not VECTORS_FILE:
        print("❌ 未安装态（记忆共享中心自推导失败）——扫描中止（v1.1：原 return 0 静默=降级无观测病名在册·现出声）", file=sys.stderr)
        raise SystemExit(2)
    if not os.path.exists(VECTORS_FILE):
        raise SystemExit(f"❌ 向量缓存不存在: {VECTORS_FILE}（先跑 build_kb_vectors.py）")

    print("📊 加载向量缓存...")
    with open(VECTORS_FILE) as f:
        data = json.load(f)
    vecs = data["vectors"]
    print(f"   总向量数: {len(vecs)}")
    
    # 分离蓝图索引卡和立场卡
    blueprint_cards = {}
    stance_cards = {}
    # v1.3 池分层（2026-11-04 你圈池成员·B案保守版）：按文件名前缀分判断级/目录级，
    #   blueprint=蓝图卡-*（判断级·单条设计判断）；index=蓝图索引卡-*（目录级·域摘要）；
    #   concept=08-概念层。混池案作废（415=45目录+370判断混排=榜语义乱）。
    #   C1清单卡（source-checklist 台账型）按名排除——它既非判断也非目录。
    import os.path as _op
    if args.left == "concept":
        _left_label = "概念卡"
        def _left_pick(_p): return "08-概念层" in _p and _p.endswith(".md") and "references" not in _p
    elif args.left == "index":
        _left_label = "蓝图索引卡（域级）"
        def _left_pick(_p): return "10-蓝图索引卡" in _p and _op.basename(_p).startswith("蓝图索引卡-")
    else:
        _left_label = "蓝图卡（判断级）"
        def _left_pick(_p):
            _b = _op.basename(_p)
            return ("10-蓝图索引卡" in _p and _b.startswith("蓝图卡-")
                    and "C1清单" not in _b and "references" not in _p and _p.endswith(".md"))
    for path, vec in vecs.items():
        if _left_pick(path):
            blueprint_cards[path] = vec
        elif "AI学习库" in path and "立场卡#" in path and path.endswith(".md"):
            stance_cards[path] = vec
    
    print(f"   {_left_label}: {len(blueprint_cards)} 张")
    print(f"   立场卡: {len(stance_cards)} 张")
    # v1.1：路径方言零命中=向量库搬迁后仪器面盲（会产假"无碰撞"报告）→ 中止
    if not blueprint_cards or not stance_cards:
        print("❌ 路径方言命中为零（%s%d/立场%d）＝面盲，中止拒出假报告" % (_left_label, len(blueprint_cards), len(stance_cards)), file=sys.stderr)
        raise SystemExit(2)
    
    # 计算相似度
    print(f"\n🔍 计算跨类型相似度（top-{args.top}，阈值{thr}）...")
    all_collisions = []
    
    for bp_path, bp_vec in blueprint_cards.items():
        bp_name = extract_card_name(bp_path)
        similarities = []
        for st_path, st_vec in stance_cards.items():
            score = cosine_similarity(bp_vec, st_vec)
            if score >= thr:
                st_name = extract_card_name(st_path)
                collision_type, description = classify_collision(score)
                similarities.append({
                    "stance_card": st_name,
                    "stance_path": st_path,
                    "score": round(score, 4),
                    "collision_type": collision_type,
                    "description": description
                })
        # 按分数排序，取top-N
        similarities.sort(key=lambda x: x["score"], reverse=True)
        top_matches = similarities[:args.top]
        if top_matches:
            all_collisions.append({
                "blueprint_card": bp_name,
                "blueprint_path": bp_path,
                "matches": top_matches
            })
    
    # 统计
    total_collisions = sum(len(c["matches"]) for c in all_collisions)
    strong = sum(1 for c in all_collisions for m in c["matches"] if "强共识" in m["collision_type"])
    complementary = sum(1 for c in all_collisions for m in c["matches"] if "互补" in m["collision_type"])
    potential = sum(1 for c in all_collisions for m in c["matches"] if "潜在碰撞" in m["collision_type"])
    
    # 生成Markdown报告
    print(f"\n📝 生成碰撞候选报告...")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    md = f"""# 跨类型碰撞候选：{_left_label}↔立场卡

> **生成时间**：{now}
> **扫描范围**：{len(blueprint_cards)}张{_left_label} × {len(stance_cards)}张立场卡
> **算法**：BAAI/bge-base-zh-v1.5 余弦相似度（768维向量·2026-09-10 统一单模型，纯向量计算零token）
> **参数**：top-{args.top}，阈值≥{thr}
> **碰撞总数**：{total_collisions}组（🔥强共识{strong} / ⚡互补{complementary} / 💡潜在碰撞{potential}）

---

## 碰撞类型说明

| 类型 | 相似度区间 | 含义 |
|:---|:---|:---|
| 🔥 强共识 | ≥0.70 | 立场卡与蓝图设计哲学高度一致，可互相印证（top1级别） |
| ⚡ 互补 | 0.67-0.70 | 立场卡补充了蓝图设计哲学的具体应用场景（top2-3级别） |
| 💡 潜在碰撞 | 0.64-0.67 | 可能存在共识或冲突，需人工审阅（top4-5级别） |

---

"""
    for collision in all_collisions:
        md += f"## 📌 {collision['blueprint_card']}\n\n"
        for i, m in enumerate(collision["matches"], 1):
            md += f"### {i}. {m['collision_type']} | {m['stance_card']} (相似度: {m['score']})\n\n"
            md += f"- **立场卡路径**：`{m['stance_path']}`\n"
            md += f"- **碰撞说明**：{m['description']}\n"
            md += f"- **建议动作**：Read立场卡全文，判断是共识/冲突/互补，产出碰撞卡或回写\n\n"
        md += "---\n\n"
    
    # 写入文件
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(md)
    
    print(f"\n✅ 完成！")
    print(f"   {_left_label}: {len(blueprint_cards)} 张")
    print(f"   立场卡: {len(stance_cards)} 张")
    print(f"   碰撞候选: {total_collisions} 组")
    print(f"   🔥 强共识: {strong} | ⚡ 互补: {complementary} | 💡 潜在碰撞: {potential}")
    print(f"   输出文件: {args.output}")


def _self_test():
    """合成夹具（⛔无夹具不进闸·不碰真向量库）。返回 0 绿/1 红。"""
    global BANDS
    ok = []
    BANDS = DEFAULT_BANDS
    ok.append(("分档·强共识", classify_collision(0.72)[0] == "🔥 强共识"))
    ok.append(("分档·互补", classify_collision(0.68)[0] == "⚡ 互补"))
    ok.append(("分档·潜在", classify_collision(0.65)[0] == "💡 潜在碰撞"))
    BANDS = (0.9, 0.8, 0.75)
    ok.append(("变异负例·覆写生效", classify_collision(0.72)[0] != "💡 潜在碰撞"))
    BANDS = DEFAULT_BANDS
    import subprocess as _sp
    r = _sp.run(["python3", os.path.abspath(__file__), "--bands", "0.9,0.8,0.85"], capture_output=True, text=True)
    ok.append(("变异负例·非降序三档被拒", r.returncode != 0))
    # 自纠两条（台账 D-7）：①原"递归自测壳"断言＝指数 fork 雷·已删——上面 --bands 子进程用例均有界（不回填 --self-test 参数）；②原"无递归雷"文本自指断言恒假（尾部含断言自身）·删。
    print("\n".join(("  ✅ " if v else "  ❌ ") + k for k, v in ok))
    return 0 if all(v for _, v in ok) else 1


if __name__ == "__main__":
    main()
