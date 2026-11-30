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
# 2026-11-30 18:00 班（18 点班：部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 22 班 / 251 条去重「已展示」标题。
# 标题精确比对（含标点/引号归一化）+ 专有名词回基线全文扫 + 事件簇计数，三轮都做。
#
# ⚠️ 本轮 collect.py 走通了 rss2json 兜底（上一班刚加的），invest 池满 12 条；
#   eastmoney 行情源本轮仍被切（Empty reply），已用 backfill_market.py 双源回填 7 项。
#
# ★ 本轮查重与筛选结果（1 条 EXACT + 9 条同事件/同簇 + 8 条车展车评 + 8 条软文/综述/广告）：
#   1) EXACT 撞车（1 条）：
#      business[28] o1之父劝辍学 → 上一班（11-30-12）已展示 → hide
#   2) 同事件 / 同一叙事线（关键几条）：
#      · business[15] 马斯克送出1200亿 → 基线「马斯克加码撒钱：每年再送全美儿童一股SpaceX」
#        是同一事件（送股），马斯克簇基线 7 次 → hide
#      · business[16] 马斯克围观"Claude攻破RSA" → 上一班已展示「AI或已攻破RSA」
#        （基线"马斯克称有所耳闻"）→ 同事件 → hide
#      · business[18] 字节腾讯阿里AI人才大迁徙 → 基线「腾讯字节又在AI办公杠上了」+
#        字节线基线已 2 次 → 本轮字节只留 business[27] → hide
#      · invest[11] 韩国救市基金确认扩容 → 基线 2 条（准备启动 / 规模翻倍至20万亿韩元）→ 第 3 次 → hide
#      · invest[10] 特朗普称英伟达推两款新芯片 → 英伟达/黄仁勋簇基线 9 次 → hide
#      · invest[6] 辜朝明"更慢但更长" → 美联储线基线 6 次（含上一班"通胀消退12月加息"）→ hide
#      · business[19] 黎曼簇基线 1 次，但本条是 9 天后 Axiom Math 公开 ERH 新证明
#        （133万行代码 + 73页报告），属"状态有实质进展"→ 保留
#   3) 与 chip 重复 / 簇饱和：
#      · invest[1] A股午后半导体涨停潮 → chip 已给创业板+4.02%、沪指+1.89% → hide
#      · invest[0] 新云巨头抗压 → 长江证券卖方稿，算力出租线基线已 3+ 次 → hide
#   4) 广州车展成片车评 8 条整批 hide：
#      business[11]坦克400/[14]长城HEV/[17]蔚来李斌/[20]奥迪Q9/[24]小马文远/[26]宝马i3/
#      [29]奇瑞QQ3/[31]本田冠道/[33]启源Q06
#   5) 软文 / 广告 / 会议 / 综述 一律 hide：
#      business[2]Claude做PPT/[5]豆包×即梦/[7]AIoT年会/[8]早报/[23]早报/[22]范式智能
#      （正文标注"本文由范式智能提供，量子位获授权转载"= 厂商供稿）/[28]已EXACT/
#      business[9]AI垃圾分析稿/[21]乐乐茶降价/[32]网红餐秀/[4]百川×超算/[10]天翼云合资/
#      [12]凯悦换帅、invest[9]2027见闻历广告
#
# ★ 保留 6 条 business（按重要性）：
#   [25] 嬴彻自动驾驶卡车（12亿公里 / 3年20倍 / 年底订单破1万台；基线 0 次）
#   [27] 豆包个人智能体小豆代打电话（11-24 公测，次日千问Go跟进；消费委托权新机制）
#   [19] Axiom Math 攻破 ERH（133万行代码 + 73页报告；黎曼簇第2次但有实质进展）
#   [0]  中石化乌兰察布绿氢（10万吨制氢 + 805公里管道 + 十五五200万吨目标）
#   [30] AI硬件融资降温（63家初创去年27家获融资→今年15家，-44%）
#   [13] 物原科技 TensorOrbit（100万可交互场景转换，闭环迭代免真机）
#
# ★ 保留 6 条 invest（按重要性）：
#   [2] 美银 GFSI 极端压力信号触发（历史16次有15次指向底部；美银线第2次）
#   [3] 中韩半导体 ETF 单日成交 433 亿创历史天量（跨境半导体新子线）
#   [8] 日本央行行长植田和男暗示 12 月加息、警告核心 CPI 破 3%（日央行线第2次，新主体）
#   [5] 美国黑五零售 +5.8% 创四年最大增幅，AI 代理首次进入下单（硬数据）
#   [4] Visa 亚太智能体支付第二阶段：发卡端推进到商户受理端（智能体支付线第2次）
#   [7] 大摩给 Kospi 2027 年底 7000 点目标并维持增持（韩国目标位，新子线）
BUSINESS_KEEP = [
    (25, "前装量产重卡运营里程10亿增至12亿公里，日均新增300万公里，年底订单破1万台"),
    (27, "小豆11月24日邀请制公测可代打电话记待办，次日千问Go跟进，委托权成新入口"),
    (19, "Axiom把证明推广到全实数域与CM域，133万行代码与73页报告同步公开"),
    (0, "中石化乌兰察布一期10万吨制氢配805公里管道，十五五绿氢目标200万吨"),
    (30, "63家AI硬件初创去年27家获融资今年降至15家，眼镜9家减至5家"),
    (13, "成立5个月融资超1亿美元，完成100万可交互场景转换，练好即部署"),
]

# invest 保留 6 条：美银GFSI / 中韩ETF / 日本央行 / 黑五 / Visa / 大摩Kospi
#
# ⚠️ 本轮 invest 池 12 条里 6 条过不了闸：1 条与 chip 重复（A股午后行情稿）+
#   1 条英伟达簇第 10 次 + 1 条韩国救市基金簇第 3 次 + 1 条美联储簇第 7 次 +
#   1 条卖方算力稿 + 1 条见闻历广告。剩 6 条合格新稿，按 5-8 区间保留，不放宽也不凑数。
INVEST_KEEP = [
    (2, "GFSI关键压力信号11月25日触发，历史16次里15次落在阶段底部附近"),
    (3, "单日成交433亿创自身纪录，资金跨境押注半导体，两市稳市信号叠加"),
    (8, "行长植田和男称核心通胀面临破3%，暗示下月会议按活动与物价定调"),
    (5, "万事达SpendingPulse初值剔除汽车汽油后增5.8%，AI代理首次进入下单"),
    (4, "第二阶段从发卡端推进到商户受理端，首批超50家收单与支付服务商参与"),
    (7, "摩根士丹利给Kospi年底目标7000点并维持增持，称韩股正迎长期重估"),
]

OUTFIT = (
    "上海今天晴，午后最高21.1℃、傍晚降到15.1℃，清晨最低只有9.1℃，昼夜差足有12℃；"
    "降水概率为零，湿度67%略微发闷。白天阳光足，棉质短袖或薄亚麻衬衫单穿即可；"
    "早晚转凉，用可脱卸的薄羽绒马甲叠在针织衫外，兼顾温差也不至于厚重。"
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
    # 本轮 business 池 34 条：1 条 EXACT + 4 条同事件/同簇 + 8 条车展车评
    # + 3 条软文/综述/供稿 + 3 条产品/会议/分析 + 若干低价值 → 6 条合格新稿（4-6 常规区间内）
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池 12 条：1 条与 chip 重复 + 1 条英伟达簇 + 1 条韩国救市簇
    # + 1 条美联储簇 + 1 条卖方算力稿 + 1 条广告 → 6 条合格新稿（5-8 常规区间内）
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
