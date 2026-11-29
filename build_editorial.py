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
# 2026-11-29 12:00 班（12 点班：只归档不部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 18 班 / 217 条去重「已展示」标题。
# 标题精确比对 + 专有名词回基线全文扫，两轮都做。
#
# ★ 本轮查重与筛选结果（9 条 EXACT + 5 条事件簇收敛 + 11 条车展车评 + 8 条软文/榜单）：
#   1) EXACT 撞车直接 hide：
#      business[7] 8192张昇腾训285B / business[10] 互联网时光机 /
#      business[19] 卡帕西搓《文明》 / business[28] 韦东奕获奖 /
#      business[33] 支付宝行动座舱（11-29-06 及更早班已展示）
#      invest[7] NBIM反对马斯克薪酬 / invest[8] 野村小型金融危机 /
#      invest[9] 霍尔木兹双向封锁 / invest[11] 美国家庭40%敞口（11-29-06 / 11-28-18 已展示）
#   2) 事件簇收敛：
#      · 黎曼簇（business[13] 独立验证、business[16] 致命威胁）→ 11-22-18 已上 → hide
#      · 马云芯片（business[6]「马云芯事」）→ 11-27-12「马云，走进芯片时代」→ hide
#      · OpenAI诉苹果（business[15]）→ 11-28-06 已上 → hide
#      · 算力租赁（invest[10]）→ 11-24-06 / 11-26-12 / 11-27-12 三次，第 4 次 → hide
#      · Anthropic（business[1] AI自媒体）→ 簇内已 10 条 + 个人履历轶事 → hide
#   3) 广州车展成片车评稿 11 条（business[2][5][8][11][14][17][20][23][26][29][31]）
#      + invest[6] 传祺 HEV+ → 整批 hide（车展产业链簇 11-28-18 已展示）
#   4) 软文 / 活动 / 榜单 / 荐股一律 hide：
#      business[4] Tibo教程、business[22] 众擎开发者大会、business[25] 商汤信通院评级、
#      business[21] 私募基金评级榜单、business[32] 涨停板价值判断（荐股）、
#      business[18] 秒回消息随笔、business[27] 财经峰评随笔、invest[1] 见闻历广告
#   5) ⚠️ business[0] 袁记水饺IPO 险过 → 判为 hide。
#      基线 11-28-12 已有「袁记云饺一边招股，一边开出堡店首店」= 同公司同上市进程，
#      按 §H#3（SHEIN 同公司同财报先例）宁少留一条，不重复占用读者注意力。
#   6) ⚠️ invest[0] 高盛「沃什救市」→ hide。
#      「等美联储救市」叙事线基线已 2 次：11-23-12 高盛见底三条件、11-29-06 野村转鸽催化剂，
#      本篇是第 3 次 → 按「同一叙事线留到第 2 条为止」收敛。
#      其「沃什看跌期权」（换帅看跌期权）确属新机制，但同班已有美银更硬的看空数据。
#   7) ⚠️ invest[3] 黄仁勋 GTC 撞期 → 险过后保留。
#      基线黄仁勋簇虽有 8 条，但全是「复职 / 回归 / 复辟 / 股价 / 立法」；
#      本篇讲的是 12-01 GTC 主题演讲与众议院三委员会闭门质询撞期、12-03 参议院银行委
#      公开听证、主题演讲改派副总裁 Ian Buck、首次在华盛顿办 GTC → 新叙事线（国会计询）。
#      与 invest[5] 下周日历是两个角度：一个是日程冲突本身，一个是整周宏观日历。
#   8) invest[4] AI股神第五封投资者信 → 11-29-06 曾 hide 过同事件（旧版），
#      按「hide ≠ 上过」口径本轮可上；评论只取净值 / 规模 / 页数等硬事实，不带荐股。
#   9) business[24] 与 business[30] 是同一份 PS 估值研究（巴伦版 vs 消研所版）
#      → 只留正文披露了完整数字序列的 [24]。
#
# business 保留 4 条：电商三巨头三季报 / 理想单季回暖+换代刹车 /
#                      A股一级行业五年PS位移 / 中国零售自有品牌转型
BUSINESS_KEEP = [
    (3, "阿里经营利润增443%、AI云增53%，京东扭亏赚52亿，拼多多营收仅增0.1%"),
    (9, "单季归母仍亏3亿，前三季亏43亿；更新周期由一年改两年，2027只补1至2款"),
    (24, "五年营收年化5.5%、市值仅3.3%，净利率降到4.5%，中位PS累计跌8.1%"),
    (12, "零售商集体从卖货架转向做商品，胖东来自有品牌贡献超三成销售额"),
]

# invest 保留 4 条：美银1998剧本AI债 / 黄仁勋GTC撞期 / AI股神第五封信 / 下周重磅日程
#
# ⚠️ 本轮 invest 池 12 条里只有 4 条过得了「基线未出现过 + 非软文 + 非荐股 + 非广州车展
# 车稿 + 叙事线未饱和」五道闸：9 条 EXACT + 传祺车稿 + 见闻历广告 + 算力簇第 4 次 +
# 高盛沃什（第 3 次等美联储叙事线）。按既定口径下限 4，不为凑数塞荐股 / 车评 / 随笔。
INVEST_KEEP = [
    (2, "美银：超大云厂2027年自由现金流转负1310亿美元，另有2150亿表外债务"),
    (3, "12月1日GTC主题演讲撞上众议院闭门质询，演讲改由副总裁代讲"),
    (4, "单季净值暴跌65%、7月单月-67%，规模自400亿美元高点缩水"),
    (5, "非农新增预期从16.5万降至9万，是议息前最后一份就业报告"),
]

OUTFIT = (
    "上海正午放晴，14.3℃、体感11.4℃，白天最高15℃、清晨最低2.8℃，湿度34%、降水概率为零。"
    "昼夜温差近12℃，早晚得裹薄羽绒或粗针织马甲，中午只留单层衬衫配薄开衫，"
    "包里塞件防风外套应付傍晚降温，别一上来就厚穿捂汗。"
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
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池合格新稿只有 4 条 → 放宽下限（见 INVEST_KEEP 上方说明）
    assert 4 <= len(order["invest"]) <= 8, f"invest 保留 {len(order['invest'])} 条，超出 4-8"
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
