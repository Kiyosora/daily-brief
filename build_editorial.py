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
# 2026-11-29 18:00 班（18 点班：验收全绿后推 GitHub，再部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 19 班 / 225 条去重「已展示」标题。
# 标题精确比对 + 专有名词回基线全文扫，两轮都做。
#
# ★ 本轮查重与筛选结果（7 条 EXACT + 4 条事件簇收敛 + 12 条车展车评 + 8 条软文/荐股）：
#   1) EXACT 撞车直接 hide：
#      business[25] 昇腾8192张训285B / business[28] 互联网时光机 / business[33] 支付宝行动座舱
#      business[4] AI股神167页内部信（与 invest[7] 同事件）
#      invest[5] 美银1998剧本AI债 / invest[6] 黄仁勋GTC撞期 / invest[7] AI股神第五封信
#      invest[8] 下周重磅日程 / invest[10] NBIM反对马斯克薪酬 / invest[11] 野村小型金融危机
#   2) 同公司同财报 / 同机构同报告：
#      business[15] 美团Q3三季报 → 基线 11-28-18「外卖大战降温，美团Q3营收同比增长21.6%超预期」→ hide
#      business[19] 200亿美元AI自媒体（Chris Olah 履历 + Anthropic IPO 估值）→ Anthropic 簇 11 条
#      + 个人履历轶事 → hide（与上一班判断一致）
#   3) 事件簇收敛：
#      · business[24] 黎曼簇解读 → 基线「Lean社区形式化验证」同事件 → hide
#      · business[6] 具身智能终局玩家 → 具身簇基线 3 条（GPT-6.2 Astra 评测 / 48小时三笔融资 /
#        自变量 WALL-OSS-1.0）+ 上一班 hide 的反方解读稿 → 第 4 次 → hide
#      · business[32] 国产芯片涨出历史最高 → 三个要素全部在基线（11-27-18 英伟达东南亚断供、
#        11-27-12 马云芯片、摩根大通驳斥见顶），仅行情数据是新 → 综述稿 → hide
#      · business[3] 字节豆包三人组 → 主题即「腾讯字节 AI 赛马」，基线「800万对1000万」已上 1 次，
#        本班若与 business[1] 同留即该叙事线第 3 次 → 按「留到第 2 条为止」只留 business[1]
#      · business[16] A社否认投毒 → 反内鬼簇基线 1 次（「年薪百万，硅谷大厂急招反内鬼专家」）→ 第 2 次 → 可留
#   4) 广州车展成片车评 12 条（business[2][5][8][9][11][14][17][20][23][26][29][31]）
#      + invest[9] 传祺 HEV+ → 整批 hide（车展产业链簇 11-28-18 已展示）
#   5) 软文 / 教程 / 随笔 / 荐股一律 hide：
#      business[22] 谷歌Tibo教程（上一班已 hide 同稿）、business[21] 董明珠随笔、
#      business[18] 中美创投年度综述（Anthropic IPO 段落与基线重复、正文 1073 亿/813 亿自相矛盾）、
#      business[7] 诺因智能高交会展稿、invest[3] 高盛「沃什救市」（上一班已 hide + 等美联储叙事线第 3 次）、
#      invest[4] 见闻历广告
#
# business 保留 6 条：WorkBuddy商业化 / 德佑湿厕纸IPO / Claude扒匿名审稿人 /
#                      A社否认投毒研究 / 全球半导体TOP10 / 千亿房企保壳战
BUSINESS_KEEP = [
    (1, "三季度收入环比增5倍，近7天毛收入年化超5亿美元；日活破千万、日耗百亿Token"),
    (12, "广发证券辅导，2027年3-4月验收；2024年营收24.59亿，湿厕纸市占四成"),
    (13, "15136份匿名审稿意见猜出55.4%作者，长篇意见达68%，Reddit马甲69%"),
    (16, "前员工发帖指控后A社否认；开发者实测Claude训24000步不如Gemini的4000步"),
    (27, "英伟达Q3营收1158亿美元首破千亿，三星半导体赚106.5万亿韩元而终端亏0.8万亿"),
    (30, "连续20日低于1元即终止上市；金科抛1.5-3亿回购，前三季营收同比-93.88%"),
]

# invest 保留 3 条：通胀消退/美联储12月 / 散户净卖出创疫情最差 / 美银叙事定价
#
# ⚠️ 本轮 invest 池 12 条只剩 3 条过得了「基线未出现过 + 非软文 + 非荐股 + 非车展车稿
# + 细分叙事线未饱和」五道闸：7 条 EXACT + 传祺车稿 + 见闻历广告 + 高盛沃什（叙事线第 3 次）
# + 美银 AI 债（上一班同机构同报告已上）。按既定口径把下限放宽到 3，
# 宁可 9 条点评，也不为凑数塞荐股 / 车评 / 情绪随笔。
INVEST_KEEP = [
    (0, "布伦特原油11月跌约两成、零售汽油月跌15%，11月CPI环比或转负首次"),
    (1, "剔除两巨头后11月散户净卖出14亿美元创疫情最差，英伟达与Anthropic吸走44亿"),
    (2, "中期选举次日涨、次日跌，同一监管收紧被正反解读；美银写入2027年展望报告"),
]

OUTFIT = (
    "上海放晴，10.7℃、体感只有7.9℃，白天最高14.9℃、清晨最低2.8℃，湿度68%、降水概率为零。"
    "昼夜温差12℃，白天单层长袖加薄针织开衫就够，清晨出门仍需一件厚羊绒外套，风一吹还是凉；"
    "全天无雨不用带伞，午后阳光足，浅色长裤配软底皮鞋走一天不磨脚。"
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
    # 本轮 invest 池合格新稿只有 3 条 → 放宽下限（理由见 INVEST_KEEP 上方）
    assert 3 <= len(order["invest"]) <= 8, f"invest 保留 {len(order['invest'])} 条，超出 3-8"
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
