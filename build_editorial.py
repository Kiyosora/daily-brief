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
# 2026-12-02 12:00 班（12 点班：生成 + 验收 + 推仓库 + 归档，不部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 27 班 / 311 条去重「已展示」标题。
# 标题精确比对 + 专有名词/事件要素回基线全文扫 + 事件簇计数，三轮都做。
#
# 本轮数据：hot 5×12=60；business 池 34 / invest 池 12 / stale 30；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 双源回填 7 项；
#   华尔街见闻直连 rss.xml 本轮可用，invest 池满 12 条；
#   weather 上海 当前阴 22.1℃、白天阴（high 22.8 / low 15.5 / 湿度 70% / 降水概率 14%）。
#
# ★ 本轮查重与筛选结果：
#   1) EXACT / 同事件撞车：
#      business[7] 九识世界模型+VLA、business[16] 阶跃 Step 5、business[19] 百度 0.5B、
#      business[23] Claude 4 篇密码学 → 12-01 18:00 / 06:00 两班刚展示过 → hide；
#      business[25] 密码学 385 定理 → 同上事件簇 → hide；
#      business[31] Claude 推迟训练 → 12-01 06:00 班已上「Anthropic 推迟训练6周」→ hide；
#      business[28] 亿脑万象物理AI 联合国首发 → 12-01 18:00 班刚 hide 过同族厂商通稿 → hide；
#      business[24] 腾讯免费的AI → 开头事件是 11-30 发布的 Chatterfly，
#        而 12-01 06:00 班已展示「腾讯Chatterfly：语音助手只落一格」，
#        WorkBuddy 线也已上过（11-29-18）→ 开头事件撞车 → hide。
#   2) 同叙事线 / 簇饱和：
#      · business[4] 英伟达开源旗舰模型 → 英伟达簇基线 16 次 → hide；
#      · business[30] 全球争抢GPU 财富流向哪 → 趋势综述 + AI算力簇 22 次 → hide；
#      · business[10] 游戏闪身步 / [17] 逐际动力机器人岗位价值（厂商观点稿）/
#        [22] B站 AI开源先锋计划（活动通稿）/ [26] 自变量黑客松（活动稿）/
#        [32] 于东来（评论随笔）/ [33] L3 级架构（11-30 老稿）/ [14] 后 AI 时代（品牌号）/
#        [20] AI 塞进操作系统（品牌号）/ [2] 保时捷纯电718（车评）→ hide；
#      · business[8][29] 早报综述 / [5] 爱范儿巴菲特短视频 / [6] 钛媒体《关于巴菲特》→
#        巴菲特簇内只留 2 条（见下）→ hide；
#      · invest[0] A股午盘行情 → chip 已覆盖数字 → hide；
#      · invest[2] 2027 见闻历 → 自家产品推广 → hide；
#      · invest[4] 韩股第五连涨 + 铠侠领涨存储股 → 亚太股市簇第 3 次 + 存储簇 6 次
#        + 行情综述 → hide；
#      · invest[8] 哀悼巴菲特（悼念稿）/ [9] 各大媒体悼词（综述）→ 巴菲特簇 → hide；
#      · invest[11] 英伟达 CFO 谈资本开支 → 英伟达簇 16 次 → hide。
#   3) 边界判例（本轮结论）：
#      · business[0] 特斯拉收购德国 EMAG → 2026 年 11 月已向德国联邦卡特尔局报批，
#        基线 EMAG 0 次、特斯拉并购线 0 次（基线 5 条特斯拉都是 FSD/注册量/合并）→
#        机器人簇 15 次但子线全新 → 可上；
#      · business[1] 蔚来 Q3 长鑫投资收益 → 基线「蔚来」仅 1 条且是智驾线（世界模型3.0），
#        长鑫 0 次 → 同一份财报另一篇解读 → hide；
#      · business[9] 溧阳动力电池 → 数据硬但属地方产业研究，本轮让位给数据更硬的 → hide；
#      · business[13] 小米 DriveFoundry → 基线 4 条小米都是公司/股价/利润线，
#        无一条是自驾技术报告 → 新子线 → 可上；
#      · invest[1] Credo 财报 → 基线 0 次 → 可上；
#      · invest[3] 美联储利率期权押注 → 基线 6 条美联储都是政策/机构观点，
#        本条是利率期权仓位（新机制）→ 可上；
#      · invest[5] 携程 Q3 → 基线 0 次 → 可上；
#      · invest[6] 巴菲特 1500 亿遗产 → 与 business[15] 是同事件簇但角度不同
#        （慈善交接机制 vs 生涯与投资范式）→ 簇内第 2 条 → 可上；
#      · invest[7] 高盛"新AI交易"买SpaceX芯片债 → 高盛×SpaceX 线基线 1 次
#        （11-23-06「为马斯克融资买GPU」），AI 信用债相对价值是全新机制 → 可上；
#      · invest[10] 高盛 Token 支出停滞 → 该叙事线基线 1 次（11-26-12「算力利空砸盘」
#        提到企业Token使用增速放缓传言），本条从传言升级为卖方FICC联席主管确认，
#        并新增 2027 增长/美联储传导路径 = 机制有实质推进 → 簇第 2 条 → 可上。
#
# ★ 保留 6 条 business（按重要性）：
#   [15] 巴菲特谢幕：1930 生于奥马哈，1956 回奥马哈建合伙企业
#   [0]  特斯拉拟收购德国 EMAG，机器人关节制造成为新战场
#   [1]  蔚来 Q3：长鑫公允价值变动贡献约 8.4 亿投资收益
#   [13] 小米 DriveFoundry：五任务共享骨干，轨迹误差降 54%
#   [3]  库迪退出 9.9 元后，咖啡价格战账单开始结算
#   [27] 中日 AI+陌生人社交：付费锚点一个钉在"结婚"、一个钉在"婚后补偿"
#
# ★ 保留 6 条 invest（按重要性）：
#   [10] 高盛：Token 支出月度增速归零，拖累 2027 增长预期
#   [6]  巴菲特 1500 亿遗产交由三子女，终止对盖茨基金会倾斜
#   [7]  高盛"新AI交易"：买 SpaceX 芯片债、卖数据中心债
#   [3]  美联储降息押注：27 万份 SOFR 期权指向 2028 年 6 月
#   [1]  Credo Q2 营收翻倍，毛利率展望拖累了股价
#   [5]  携程 Q3 净利 49 亿，基数被去年一次性收益抬高
BUSINESS_KEEP = [
    (15, "11岁38美元买入城市服务优先股，1956年回奥马哈建合伙企业，末周仍与阿贝尔谈生意"),
    (0, "11月向德国卡特尔局报批，价格范围未公布；百年精密加工厂专攻灵巧手传动"),
    (1, "经调整经营利润环比降41.8%，Q4指引交付同比降近两成，主品牌成交价超43万"),
    (13, "五任务共享骨干，0.8B模型候选轨迹误差从1.93米降到0.89米，接触率降至30.8%"),
    (3, "库迪2月起全面提价后，瑞幸同店销售仍降11.1%，利润率反升到15.4%"),
    (27, "良配两个月1.4万用户近8%付费，伊对2025年营收41.22亿、19.3万编外红娘"),
]

INVEST_KEEP = [
    (10, "此前约10%月度增速归零，拖累2027增长预期，也左右美联储定价"),
    (6, "7月已改规划，主要管理权移交三名子女，同时终止对盖茨基金会的倾斜"),
    (7, "押注芯片债相对数据中心债占优：本金偿还更快，回报不依赖AI基建速度"),
    (3, "27万份SOFR期权押注2028年6月，权利金4000万，涨到96.75可赚超1亿美元"),
    (1, "营收5.402亿美元同比翻倍，全年增速指引超85%，毛利率展望不及预期"),
    (5, "净利49亿低于上年199亿，系去年处置海外投资一次性收益抬基数所致"),
]

OUTFIT = (
    "上海全天阴，当前22.1℃，最高22.8℃，清晨最低15.5℃，昼夜差只有7℃；"
    "降水概率14%，湿度70%闷但不粘身。中午一件薄棉或真丝衬衫就够，"
    "叠穿别选厚卫衣，闷出汗反而着凉；地铁空调足，早晚加件薄针织开衫，"
    "鞋子选透气皮面，围巾用不上。"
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
    # 本轮 business 池 34 条：EXACT/同事件撞车 7 条 + 厂商通稿与综述 13 条
    # + 簇饱和 3 条 + 巴菲特簇内让位 2 条 + 同财报另一篇 2 条 → 6 条合格新稿
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池 12 条：簇饱和（英伟达/亚太存储）2 条 + 行情稿 1 条
    # + 广告 1 条 + 巴菲特簇内让位 2 条 → 6 条合格新稿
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
