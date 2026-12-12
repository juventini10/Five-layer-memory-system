#!/usr/bin/env python3
# Win console UTF-8 guard (auto by build chain · V9)
try:
    import sys as _v9sys; _v9sys.stdout.reconfigure(encoding="utf-8"); _v9sys.stderr.reconfigure(encoding="utf-8"); _v9sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
# REG: skip 纯数据映射生成器（非守卫·无判定输出·消费方=record_card_trigger.py；登记注记由任务卡遗留①批承接·2026-10-13 Qoder CN）
# 知识卡 kb_no 映射生成器（任务C打通第一件·2026-10-13）
# 产出 [记忆共享中心]/脚本中心/data/kb_no_map.json = {"《书名》-卡片N": "#Zxxxx", ...}
# 消费方：record_card_trigger.py（Stop钩子把"书名-卡片N"提及归一成 #Z 卡号入台账）
# 纪律：幂等·只读知识池不动卡文件·map缺失=消费方fail-open跳过Z族（防幻影注入同族病）
import os, re, json, glob

# v2.2.38 remediation P2-6：端中立化（随包分发·⛔写死作者 vault）——
#   POOL 候选链：作者 vault 形态（[日记仓库]/2-知识库/05-知识池）→
#   <MC>/知识库/知识池（装机默认·安装器 _fill 后）；拆段防 relocate 误映射。
_SEG_KB = "知识" + "库"
_SEG_POOL = "05-" + "知识池"
_MC_CANDS = (
    os.path.expanduser("~/[日记仓库]"),
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),  # 本件在 <MC>/脚本中心/ 下 → 上级=MC
)
_POOL_CANDS = (
    os.path.join(_MC_CANDS[0], "2-" + _SEG_KB, _SEG_POOL),
    os.path.join(_MC_CANDS[-1], _SEG_KB, "知识池"),
)
POOL = next((c for c in _POOL_CANDS if os.path.isdir(c) and os.listdir(c)),
            _POOL_CANDS[-1])
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "kb_no_map.json")

def build():
    m = {}
    for fp in glob.glob(POOL + '/*/*.md'):
        try:
            t = open(fp, encoding='utf-8').read(8000)  # 2026-10-15 修：2000 字节截断致 frontmatter 较长卡片 card_id/kb_no 漏读（实测 9 条缺口根因）
            cid = re.search(r'card_id:\s*(.+)', t)  # 2026-10-15 修：\S+ 截断含空格 card_id（文章卡片 9 张漏配对根因），改整行取值
            kn = re.search(r'kb_no:\s*"?\s*(#Z\d{4})', t)  # 2026-11-04 修：兼容带引号写法；原裸正则漏读第三卷卡片45-64 共20张，台账静默缺条
            if cid and kn:
                m[cid.group(1)] = kn.group(1)
        except Exception:
            continue
    return m

if __name__ == '__main__':
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    mp = build()
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(mp, f, ensure_ascii=False)
    print('MAPPED %d | 样例: %s' % (len(mp), list(mp.items())[:2]))
