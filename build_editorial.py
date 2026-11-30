#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 editorial.json：comments / hide / order 统一以「新闻标题原文」为 key。

标题不手抄，一律按索引从 data.json 取，避免引号/标点转义错位。
带自检断言：order 去重、跨板块不串、评论全覆盖、字数区间、hide 与 order 不相交。
"""
from __future__ import annotations

import json
import pathlib
import re

BASE = pathlib.Path(__file__).parent
DATA = json.loads((BASE / "data.json").read_text(encoding="utf-8"))


def norm_ws(s: str) -> str:
    """标题归一化：与 render.py 实时层的 normT 保持一致（压缩空白 + trim）。

    同一条稿在直连 feed 里可能是单空格、在陈旧稿缓存里是双空格，字符串不等 →
    会同时进 order 和 hide → 实时层把「已展示」的那条自己过滤掉，页面上直接消失。
    """
    return re.sub(r"[\s\u3000]+", " ", s or "").strip()


# ---------------------------------------------------------------- 选题
# 2026-12-01 06:00 班（06 点班：只生成 + 归档，不部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 23 班 / 263 条去重「已展示」标题。
# 标题精确比对（含标点/引号归一化）+ 专有名词回基线全文扫 + 事件簇计数，三轮都做。
#
# 本轮数据：hot 5×12=60；business 池 34 / invest 池 12 / stale 8；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 双源回填 7 项；
#   weather 上海晴 10.4℃（体感 9.5 / high 23.4 / low 10.2 / 湿度 95% / 降水概率 0%）。
#
# ★ 本轮查重与筛选结果（3 条 EXACT + 11 条同事件/同簇 + 10 条车展车评 + 9 条软文/综述/供稿）：
#   1) EXACT 撞车（3 条，全部是上一班 11-30-18 已展示）：
#      business[16] 物原科技 TensorOrbit / business[22] 黎曼猜想升级版 AI 攻破 /
#      business[28] 3年20倍自动驾驶卡车收复利 → hide
#   2) 同事件 / 同一叙事线（关键几条）：
#      · business[19] 马斯克围观"Claude攻破RSA" → 上一班已展示「AI或已攻破RSA」→ hide
#      · business[12] 腾讯发布语音助手 → 与 business[21] 同一场 Chatterfly 发布 → 只留更深的 [21]
#      · business[4] 具身第一云 → 正文是「百度世界2026具身智能专场」全程通稿
#        （百度智能云市场份额29.6%、集团副总裁表态）→ 厂商供稿 → hide
#      · invest[0] Anthropic 破解 ML-KEM → 基线已有「AI或已攻破人类密码学基石」
#        （11-30-12 班展示）→ 同事件第 2 次 → hide；本轮只留 invest[6] 的「训练推迟」
#        这一新机制（Amodei 主动放慢研发，基线 0 次）
#      · invest[5] 高管逆势抄底 → 抄底线基线 5 次（含"散户净卖出创疫情最差"）→ 簇第 6 次 → hide
#      · invest[4] 伊拉克否认退出欧佩克 → 欧佩克+内部分歧线基线 2 次 → hide
#      · invest[8] 极氪放慢改款 → 基线「理想踩下换代改款刹车」同子线第 2 次 + 车圈内容 → hide
#      · business[3] 美团 vs 豆包 → 字节线基线 2 次 + 豆包个人智能体已上 → hide
#   3) 簇已饱和 / 综述 / 供稿 一律 hide：
#      business[1]WISE大会 / [7]百川×超算 / [10]AIoT年会 / [13]天翼云合资揭牌（全是活动通稿）、
#      [25]范式智能开源（正文署名"本文由范式智能提供"）/ [11][26]早报综述 /
#      [9]临床CRO展望稿 / [15]北汽固态电池（品牌公关）/ [32]咖啡早咖（本轮优质但优先级靠后）
#   4) 广州车展成片车评 10 条整批 hide：
#      business[14]坦克400/[17]长城HEV/[20]蔚来李斌/[23]奥迪Q9/[29]宝马i3/[31]奇瑞QQ3/
#      [33]本田冠道/[2]L3级架构(爱范儿品牌号)/[5]Claude做PPT/[8]豆包×即梦
#
# ★ 保留 6 条 business（按重要性）：
#   [27] 明阳智能终止德华芯片收购（11-27晚公告终止，历时十个月，股价自26.72元跌逾七成）
#   [30] 慧博云通29.46亿发股收购宝德计算65.47%，深交所追问整机收入确认
#   [6]  知乎15亿基金间接入股DeepSeek（穿透仅千分之几）+ 11-27 开放社区 API
#   [18] 先通医药港股上市首日破发23%，市值缩水逾三成，核药赛道八家竞对
#   [21] 腾讯 Chatterfly 首期仅6个Skill，语音输入占比已达64%
#   [24] 三星人形机器人原型曝光，折叠屏铰链工艺迁到手指关节
#
# ★ 保留 7 条 invest（按重要性）：
#   [1]  11月大宗商品收官：WTI单月-18.2%、伦铜-14%创2011年9月以来最差月度
#   [3]  OpenAI 双创始人联名提议给超级智能设能力上限（AI治理新线）
#   [6]  Anthropic 下一代模型训练从11月延至明年1月，CEO 呼吁国会立法
#   [7]  CoreWeave 43亿美元杠杆贷款，GPU 装独立实体换投资级评级（AI债信用线第2次）
#   [2]  SpaceX×Bloom 燃料电池 4.3GW，首曝于德州空气质量许可申请
#   [10] 土耳其净外储跌破零，融资成本36%→39%，12月降息押注撤回
#   [11] 伯恩斯坦测算 AI 周期转向：2027 云资本开支或降至8000亿（泡沫簇第2次，情景量化）
BUSINESS_KEEP = [
    (27, "11月27日晚公告终止，股价自26.72元高点跌去逾七成"),
    (30, "发股29.46亿收65.47%股权，标的2025净利率不足2%"),
    (6, "15亿基金穿透后仅持千分之几股权，11月27日开放社区API"),
    (18, "首日破发跌23%，到上周五市值缩水逾三成至21.65亿港元"),
    (21, "首期只做6个Skill，易观称语音输入占比已达64%"),
    (24, "折叠屏铰链工艺迁到手指关节，龟尾基地建试产线"),
]

# invest 保留 7 条：大宗商品月度 / OpenAI治理 / Anthropic减速 / CoreWeave信用 /
#   SpaceX燃料电池 / 土耳其外储 / 伯恩斯坦情景测算。
#
# ⚠️ 本轮 invest 池 12 条里 5 条过不了闸：1 条同事件（ML-KEM 密码学，第2次）+
#   1 条抄底簇第6次 + 1 条欧佩克簇 + 1 条车企改款子线 + 1 条综述稿。
# 剩 7 条合格新稿，按 5-8 区间保留，不放宽也不凑数。
INVEST_KEEP = [
    (1, "WTI主力单月跌18.2%报82.74美元，供应过剩预期压过地缘溢价"),
    (3, "Altman与Brockman联名发文，要求逐级证明具备保障措施"),
    (6, "训练节点从11月延至明年1月，部分前沿模型发布一并暂缓"),
    (7, "大摩与三菱日联牵头，GPU装进独立实体换投资级评级"),
    (2, "首次由德州空气质量许可申请披露，并非公开合作"),
    (10, "净外储转负，融资成本从36%跳至39%，降息押注撤回"),
    (11, "熊市情景下2027云资本开支降至8000亿，远低1.5万亿共识"),
]

OUTFIT = (
    "上海白天多云，午后最高23.4℃，清晨最低10.2℃，昼夜差13℃；降水概率几乎为零，"
    "但清晨湿度95%，穿久了发闷。上午升温快，棉麻短袖单穿就够；"
    "早晚转凉，用薄针织开衫或薄风衣挡风，选透气鞋别穿厚靴。"
)


def main() -> None:
    news = DATA["news"]
    comments: dict[str, str] = {}
    order: dict[str, list[str]] = {"business": [], "invest": []}

    for cat, picks in (("business", BUSINESS_KEEP), ("invest", INVEST_KEEP)):
        items = news[cat]
        for idx, comment in picks:
            title = items[idx]["title"]
            comments[title] = comment
            order[cat].append(title)

    # hide = 所有未选中的条目（order 之外的必须全部进 hide，否则仍会显示）
    selected = set(order["business"]) | set(order["invest"])
    hide = [
        r["title"]
        for cat in ("business", "invest")
        for r in news[cat]
        if r["title"] not in selected
    ]
    # 再叠加「实时层缓存里还留着、直连 feed 已下架」的陈旧稿，
    # 它们不在候选池里，但会以无点评状态在实时层复活。
    stale = DATA.get("stale_titles") or []
    selected_ws = {norm_ws(t) for t in selected}
    stale_added: list[str] = []
    for t in stale:
        # 同稿不同空白：已展示过就绝不能进 hide，否则实时层会把它整条滤掉
        if norm_ws(t) in selected_ws:
            continue
        if t not in selected and t not in hide:
            hide.append(t)
            stale_added.append(t)

    editorial = {"outfit": OUTFIT, "comments": comments, "hide": hide, "order": order}
    (BASE / "editorial.json").write_text(
        json.dumps(editorial, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # ---------------- 自检断言 ----------------
    # 本轮 business 池 34 条：3 条 EXACT + 6 条同事件/同簇 + 10 条车展车评/品牌号
    # + 8 条软文/综述/供稿 + 其余低价值 → 6 条合格新稿（4-6 常规区间内）
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池 12 条：1 条同事件 + 1 条抄底簇 + 1 条欧佩克簇
    # + 1 条车企改款子线 + 1 条综述稿 → 7 条合格新稿（5-8 常规区间内）
    assert 5 <= len(order["invest"]) <= 8, f"invest 保留 {len(order['invest'])} 条，超出 5-8"
    assert len(order["business"]) == len(set(order["business"])), "business order 有重复"
    assert len(order["invest"]) == len(set(order["invest"])), "invest order 有重复"
    assert not (set(order["business"]) & set(order["invest"])), "order 跨板块串了"
    assert len(comments) == len(order["business"]) + len(order["invest"]), "评论数与选中数不符"
    for t, c in comments.items():
        assert c.strip(), f"空评论: {t}"
        assert len(c) <= 45, f"评论超45字({len(c)}): {t} -> {c}"
        assert t not in c, f"评论复述标题: {t}"
    for t in order["business"] + order["invest"]:
        assert t in comments, f"选中但无点评: {t}"
    assert not (set(hide) & selected), "hide 与 order 有交集"
    total = sum(len(v) for v in news.values())
    # 池内未选中的数量 = 候选池条数 - 选中数（stale 不在池内，单独统计）
    stale_in_pool = [t for t in stale if t in {r["title"] for v in news.values() for r in v}]
    pool_hidden = total - len(selected)
    assert len(hide) == pool_hidden + len(stale_added), (
        f"hide 数量不匹配 {len(hide)} != {pool_hidden}+{len(stale_added)}"
    )
    assert pool_hidden + len(selected) == total, f"数量不匹配 {pool_hidden}+{len(selected)}!={total}"
    assert 80 <= len(OUTFIT) <= 140, f"outfit 字数 {len(OUTFIT)} 越界"

    print(f"[ok] editorial.json written")
    print(f"     business 保留 {len(order['business'])} / invest 保留 {len(order['invest'])}")
    print(f"     comments {len(comments)} 条, hide {len(hide)} 条, outfit {len(OUTFIT)} 字")
    print("     --- 保留项 ---")
    for cat in ("business", "invest"):
        for t in order[cat]:
            print(f"     [{cat}] {t}")
            print(f"        → {comments[t]}  ({len(comments[t])}字)")


if __name__ == "__main__":
    main()
