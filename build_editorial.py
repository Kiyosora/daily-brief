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
    """标题归一化：与 render.py 实时层的 normT 保持一致（压缩空白 + trim）。"""
    return re.sub(r"[\s\u3000]+", " ", s or "").strip()


# ---------------------------------------------------------------- 选题
# 2026-12-04 12:00 班（12 点班：只生成 + 验收 + 推仓库 + 归档，不部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 31 班 / 359 条去重「已展示」标题。
# ★ 12-03 的 12 点班与 18 点班均未运行；12-04 06:00 班已跑并已并入基线。
#
# 本轮数据：hot 5x12=60；business 池 34 / invest 池 60 / stale 18；
#   eastmoney 行情源本轮被切（Remote end closed connection），backfill_market.py
#   腾讯+新浪双源回填 7 项（恒生仅腾讯单源）；weather 上海 多云 21.0℃、体感 19.6℃、
#   湿度 62%、白天大毛毛雨、最高 21.0℃ / 最低 13.4℃、降水概率 27%。
#
# ★ 本轮查重与筛选结果（被基线挡下的硬撞车）：
#   · ★EXACT 直接撞 12-04-06 班已上：business[7] 创智学院 / [8] MiniMax M4 /
#     [17] 八大巨头呼吁 / [26] 豆包版 Vision Pro；invest[20] 美股回购 / [24] Meta欧盟
#     / [28] 比特币暴跌14% / [30] 美国ISM / [31] Majestic / [42] 蓝色起源120次 /
#     [47] 美债回购758亿 → 全部 hide。
#   · MiniMax 簇：business[3] 昇腾训推 + invest[10]/[56] M4 发布与股价 → 12-04-06
#     已上「MiniMax M4 3T」→ hide。
#   · 加密/密码簇连续两班重仓：invest[8]/[11]/[12]/[16]/[19]/[21]/[48]/[51]/[54]/[55]
#     + business[2]/[33] → 12-04-06 已上「八大巨头呼吁 + 比特币暴跌」两条，
#     本班不再加第三条；invest[14] 银行网络安全250亿改造同样属该簇 → hide。
#   · 英伟达簇 18 次：invest[5]/[25] 黄仁勋听证两条 → hide。
#   · 马斯克簇 17 次：invest[6]/[18] 特斯拉股东大会两条 → hide；
#     invest[23]/[37] SpaceX合并（11-30 已上）、business[13] FSD直播 → hide。
#   · 机构/存储定价线：invest[29]/[35]/[45]/[50]/[52]/[58]（花旗、法兴、贝莱德、
#     美光、闪迪、野村、德银DeepSeek毛利率）→ 基线已 6~9 次 → hide；
#     invest[0] 德银「AI见顶日」是独立主题研究、非美股展望 → 保留。
#   · DeepSeek 安全红线（business[21]）与 invest[34] DeepSeek 政策摘要、
#     invest[59] 德银昇腾毛利率同簇 → 跨板块只留 business[21] 一条。
#   · 欧元区线第 4 次（invest[43] 欧央行加息）、日元线（invest[27]，12-02-18 已上）→
#     hide。CoreWeave 43 亿贷款（invest[22]，12-01-06 已上）、AI短剧（invest[36]，
#     12-02-18 已上）、Nscale（invest[26]）、SpaceX 195倍估值 → hide。
#   · A股行情线 10 次：invest[3] 当日冲高回落稿、invest[53] 12-03 收盘稿 → hide。
#   · 车企簇 9 次：invest[32]/[38]/[39]/[40] → hide；但 business[30] 蔚来换电引入
#     吉利为独立新事件（股权+2027年量产排期）→ 保留。
#   · 软文/评测/广告/会议/报名：business[2]/[29] 早报合集、[4] 魏牌预订、[10] 太初元碁、
#     [14] 奔驰智能系统、[16] 成都名单、[19] 影视飓风、[22] 元点科技 Matrix OS、
#     [28] OmAI 融资、[31] 小艺；invest[7] 2027见闻历、[15] 早餐FM、[33] 挪瓦咖啡
#     （12-04-06 已 hide 同事件）、[38]/[52] 复述型机构稿；business[1] 沐晨科技
#     厂商展示稿、business[0] 趋动科技 CEO 专访 → 一并 hide。
#   · business[18] 品渥鲜啤、business[24] 日资餐饮 → 价值偏低，不进本轮展示。
#
# ★ 保留 5 条 business（按重要性）：
#   [30] 蔚来换电迎来首个外部大客户：吉利以易易互联+6.4亿现金换蔚来能源30%
#   [21] 梁文锋给 DeepSeek 划安全红线：12 页系统性风险管理政策，L1-L3 分级
#   [12] 中美互动剧分野：Netflix 退出，字节红果等五家大厂密集下场
#   [9]  硕世生物控制权罗生门：出资最多的 LP 被立案，有限合伙架构裂缝
#   [32] 2026 TikTok 曝光量腰斩 48%，但仍是社媒平台第一
#
# ★ 保留 8 条 invest（按重要性）：
#   [17] Salesforce 财报拖累美股软件集体承压，AI 变现焦虑加剧
#   [13] 特朗普披露与沃什通话，美联储独立性再受审视
#   [41] 美国 11 月裁员计划创四年同期新高，AI 与经济压力共推
#   [0]  德银给出 AI「见顶日」：2028 年 5 月 1 日
#   [9]  韩股七个交易日反弹超 20%，进入技术性牛市
#   [44] 美联储决议前美元波动率升破 8%，外汇市场加紧对冲
#   [2]  维密销售增 11% 却关掉 Adore Me
#   [49] 绝味 2.64 亿控股廖记棒棒鸡，切入佐餐赛道
BUSINESS_KEEP = [
    (30, "易易互联股权加6.4亿现金换蔚来能源30%，投后估值160亿，蔚来手握4300多座换电站"),
    (21, "12页政策划L1至L3风险等级，网络攻击等四域需关闭服务端防护重测，闭源或成常态"),
    (12, "Netflix把互动剧并入Games部门，字节红果、腾讯、网易、快手押注AI漫剧爆款"),
    (9, "出资71.88%的LP被立案，实控人7.99%出资却握27.53%表决权，合伙架构现裂缝"),
    (32, "3.17亿条帖子统计：视频量增72%摊薄推荐，单条曝光效率仍是Facebook的2.7倍"),
]

INVEST_KEEP = [
    (17, "营收展望低于预期，盘中一度跌10.5%，Snowflake也转跌，软件股AI投入回报遭质疑"),
    (13, "与总统分歧公开化，市场预期12月8至9日议息会议加息25个基点，为今年第二次"),
    (41, "11月裁员75,321人，同比增5.6%创2022年同期新高，AI与经济压力共同施压"),
    (0, "追踪19项通用技术，AI相对大盘见顶对应起飞后5.42年，此后十年回吐一半相对涨幅"),
    (9, "自11月低点七个交易日反弹超20%，三星与SK海力士涨逾4%领涨，AI硬件成主线"),
    (44, "一周隐含波动率升破8%为4月以来首次，交易员付的美元波动保护溢价近两年最高"),
    (2, "三季净销售16.37亿美元增11%，营业利润扭亏为盈1200万，却要关掉Adore Me"),
    (49, "2.21亿收购廖记两平台各39.3%股权加4327.88万受让基金份额，持股超51%并表"),
]

OUTFIT = (
    "上海正午21℃，体感19.6℃，多云，湿度62%。白天转大毛毛雨，降水概率27%，最低13.4℃，"
    "昼夜差近8℃。选透气短袖或薄亚麻衬衫打底，外搭轻薄防泼水风衣；"
    "下身直筒长裤配防滑短靴，雨天别穿平底鞋。"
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
    # 再叠加「实时层缓存里还留着、直连 feed 已下架」的陈旧稿
    stale = DATA.get("stale_titles") or []
    selected_ws = {norm_ws(t) for t in selected}
    stale_added: list[str] = []
    for t in stale:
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
    stale_in_pool = [t for t in stale if t in {r["title"] for v in news.values() for r in v}]
    pool_hidden = total - len(selected)
    assert len(hide) == pool_hidden + len(stale_added), (
        f"hide 数量不匹配 {len(hide)} != {pool_hidden}+{len(stale_added)}"
    )
    assert pool_hidden + len(selected) == total, f"数量不匹配 {pool_hidden}+{len(selected)}!={total}"
    assert 80 <= len(OUTFIT) <= 140, f"outfit 字数 {len(OUTFIT)} 越界"

    print("[ok] editorial.json written")
    print(f"     business 保留 {len(order['business'])} / invest 保留 {len(order['invest'])}")
    print(f"     comments {len(comments)} 条, hide {len(hide)} 条, outfit {len(OUTFIT)} 字")
    print("     --- 保留项 ---")
    for cat in ("business", "invest"):
        for t in order[cat]:
            print(f"     [{cat}] {t}")
            print(f"        → {comments[t]}  ({len(comments[t])}字)")


if __name__ == "__main__":
    main()
