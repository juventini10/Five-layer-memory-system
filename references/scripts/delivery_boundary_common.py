#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# version: v0.1
"""
delivery_boundary_common.py — 交付边界判据·公共原语（跨端中立·⛔各面只 import 不复制）

为什么抽公共原语（2026-10-06·守卫验收六问第①问判红后根治）：
  真相（取舍词 / 声明词 / 透明交代词）原本**内联在 Stop 面与外发面两份守卫代码里**，
  且已经漂移（_EXCLUDE 顺序不同且成员差一个「但」·_DECLARE 外发面多三项）——
  这正是守卫编写规范 §三 六问①「真相内联在守卫代码里」的反面，也是
  「⛔复制=双本账漂移」的活样本。故抽本件作唯一住所，两面 import。

模式沿用既有先例（⛔不新造形态）：
  skill_health_common.py ← zcode/workbuddy 两端共用
  session_title_utils.py ← dsh/traecode/qodercn 三端共用

判据三层（判据本身在此·面只管承载）：
  ① _EXCLUDE     取舍词：改了 A 却没交代为什么不碰 B
  ② _DECLARE     声明词：说明范围/刻意/待拍板…
  ③ _TRANSPARENT 透明交代词：已说明范围（原样/已跳过/已保留/均已…）⇒ 不计静默

⚠️ 词表修改纪律：⛔只在**本件**改；两端 import 跟随（改一处·全端生效）。
   改完须同步守卫编写规范 §四登记行的词表描述（防文档与实现漂移）。
"""
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# ① 取舍词（真静默：改了 A·但没说为什么不碰 B）
EXCLUDE = [
    "除了", "保留", "未动", "跳过", "不碰", "没动", "排除", "但", "只改", "其余",
]

# ② 声明词（有交代 ⇒ 放行）
DECLARE = [
    "刻意", "范围", "声明", "待决", "如有需要", "待拍板", "未纳入", "回滚", "备份在",
    # v0.1.2 补（2026-10-06·外发面负例实证）：透明交代也属声明语义
    "原样", "已跳过", "均已",
]

# ③ 透明交代词（已说明范围 ⇒ 直接放行·不看前两层）
#   v0.1.1 起因：误把「保留/未动」当强排除 ⇒ 负例「整体保留原样」「已跳过缓存，未动数据库」被误拦。
#   v0.1.3 修正：⛔ 不收「保留未动」等自相矛盾串（保留=取舍词·未动=透明词）——透明词一律带完成标记。
TRANSPARENT = [
    "原样", "已跳过", "已保留", "未改动", "保持原", "均已", "全部已", "一概未",
]

# ④ 真静默强形态（否定前缀 + 动作核心·⛔不枚举中文异形）
#   v0.1.3 起因：枚举「没碰/不碰/未碰」时漏了「没碰」⇒ 同义异形枚举必漏。
NEG_PREFIX = ("不", "没", "未", "勿")
TOUCH_VERBS = ("碰", "动", "改")
# 纯动作词（无否定前缀歧义·单见即判真静默）
STRONG_EXCLUDE = ["排除", "只改"]


def has_silent_exclusion(text):
    """判定「未说明范围的取舍」——否定前缀 + 触碰类动作（治同义异形枚举必漏）。
    例：「没碰/不碰/未碰」「没动/不动/未动」均命中。"""
    for i, ch in enumerate(text or ""):
        if ch in NEG_PREFIX and i + 1 < len(text):
            if text[i + 1] in TOUCH_VERBS:
                return True
    return False


def judge(text, transparent=None, exclude=None, declare=None,
          strong_exclude=None, silent_checker=None):
    """→ (violated, reason)。**唯一判据实现**·各面只调它、⛔不各自重写。
    防误报优先：无取舍词或声明词在·均放行。
    参数默认取本件词表·调用方⛔不要自己覆盖（覆盖=第二份真相）。
    """
    if not text:
        return False, ""
    transparent = TRANSPARENT if transparent is None else transparent
    exclude = EXCLUDE if exclude is None else exclude
    declare = DECLARE if declare is None else declare
    strong_exclude = STRONG_EXCLUDE if strong_exclude is None else strong_exclude
    silent_checker = has_silent_exclusion if silent_checker is None else silent_checker

    # ① 透明交代优先：句中已有"已说明范围"的词 ⇒ 直接放行
    if any(w in text for w in transparent):
        return False, ""
    excl_cnt = sum(1 for w in exclude if w in text)
    strong = (excl_cnt >= 2) or any(w in text for w in strong_exclude) or silent_checker(text)
    if not strong:
        return False, ""
    if any(w in text for w in declare):
        return False, ""
    hit = [w for w in exclude if w in text][:3]
    return True, "回复含取舍词（%s）但无交代声明词" % ("/".join(hit))
