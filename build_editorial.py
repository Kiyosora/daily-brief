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
# 2026-12-01 18:00 班（18 点班：生成 + 验收 + 推仓库 + 部署新站点 + 归档）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 25 班 / 285 条去重「已展示」标题。
# 标题精确比对 + 专有名词/事件要素回基线全文扫 + 事件簇计数，三轮都做。
#
# 本轮数据：hot 5×12=60；business 池 34 / invest 池 12 / stale 28；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 双源回填 7 项；
#   华尔街见闻直连 rss.xml 本轮可用，invest 池满 12 条；
#   weather 上海 当前晴 16.7℃、白天阴（high 23.1 / low 10.2 / 湿度 75% / 降水概率 0%）。
#
# ★ 本轮查重与筛选结果：
#   1) EXACT / 同事件撞车（全部是今天 06:00 / 12:00 两班刚展示过的）：
#      business[10][11][18] Claude 密码学三稿 + [20][27] Anthropic 推迟训练 / RSI 长文
#        → 密码学簇基线 3 次、Anthropic 簇 18 次 → 全 hide；
#      business[24] 腿式机器人出口管制 → 12:00 班刚上「机器人出口限令」→ hide；
#      business[17][31] 早报综述 → hide。
#   2) 同叙事线（簇已饱和）：
#      · business[25] 70+机器人公司投出具身第一云 = 百度世界 2026 具身智能专场通稿
#        （29.6% 份额 + 集团副总裁侯震宇）→ 今晨 06 班刚 hide 过同族 → hide；
#      · business[13] 亿脑万象 IIINNOW 联合国工发组织 60 周年大会首发 → 厂商通稿
#        （自家 CEO 商业化主旨演讲 + "唯一获邀" + 官方合作伙伴）→ hide；
#      · business[28] 百川智能 × 国家超算济南中心 → 正文末尾「本文由百川智能提供，
#        量子位获授权转载」= 厂商供稿 → hide；
#      · business[5] 逐际动力 LIMX DAY 提出机器人净值 RNV → 自办大会 + 自家产品 +
#        自家概念的标准厂商稿 → hide；
#      · business[26] Claude 做 PPT / [29] 豆包×即梦 / [22] WISE2026 大会 / [19] AI 游戏
#        武汉（会议通稿） / [8] AI 塞进操作系统（品牌号） → hide；
#      · invest[11] SemiAnalysis 网络安全"疫情时刻" → 锚点是 MIT 格密码研讨会 + RSA
#        被攻破传闻 = 密码学簇第 4 次 → hide（只留 invest[7] FBI 防御行动）；
#      · invest[0] 申万宏源铜价"三座大山" → 卖方展望稿 + 大宗商品簇 8 次 → hide；
#      · invest[2] 极狐 11 月销量 → 广州车展/车企簇 8 次，12:00 班刚 hide 过极氪车稿 → hide；
#      · invest[3][6] 美股期货回吐 / A股收盘行情稿 → 当日行情，chip 已覆盖数字 → hide；
#      · invest[4] 2027 见闻历 → 广告 → hide；
#      · business[33] 坦克 400 上市 / [23] L3 级架构 → 广州车展车评与品牌号 → hide；
#      · business[32] AI 收入三本账 → 趋势综述、无单一事件锚点 → hide；
#      · business[16][14] 自变量黑客松两稿（同场活动）→ 具身簇 14 次 → hide；
#      · business[6] 白酒卷向女性 → 开头即基线已上的「茅台收回销售计划，永辉参股 12 年
#        的代理公司拟清算」，本文新意只在女性增量 → 本轮让位给数据更硬的养老院稿 → hide。
#   3) 边界判例（本轮结论）：
#      · business[4] 百度文心 Unlimited SVG → 基线有「文心 5.5 Flash Preview 开源」，
#        同为文心开源线但机制不同（0.5B 激活参数做矢量重绘 vs 通用模型开源）→ 簇第 2 次，可上；
#      · business[30] 中国插混出口 → 汽车出口/地缘线基线 0 次（车企簇 8 次里都是车评）→ 可上；
#      · invest[5] 印度卢比 → 基线 2 条印度都是**股市**线（外资流入 + 11 月领涨），
#        本条是**汇率**子线（升破 92 关口 + 油价回落）→ 细分子线 0 次，可上；
#      · invest[1] 大摩重构量化选股 → 基线 2 条大摩都是策略观点/年度展望，本条是量化团队
#        复盘动量因子崩塌 → 新机制，可上；
#      · invest[8] OpenAI 融资遇冷 → OpenAI 簇 7 次，但"估值从 1.4 万亿下调到 1.25 万亿"
#        是全新子线 → 可上。
#
# ★ 保留 6 条 business（按重要性）：
#   [4]  百度开源 0.5B 激活参数模型，位图转可编辑矢量
#   [1]  阶跃 Step 5 旗舰基座模型发布，智能与能效双升
#   [9]  小红书 AI 探店号批量起号，单条算力成本 9.6 元
#   [21] 转转保密递表港交所，二手手机份额仅领先对手 0.1 点
#   [30] 中国插混前 10 个月出口 177 万辆，巴西混动前六全是中国品牌
#   [3]  养老机构前三季净减 1365 家，入住率仅 45%
#
# ★ 保留 6 条 invest（按重要性）：
#   [8]  OpenAI 估值从 1.4 万亿下调至 1.25 万亿，募资目标腰斩
#   [10] 埃森哲拟收购 IAV 七成股权，大众持股降至 30%
#   [7]  FBI 启动 Countershift，防御关口前移至事前预防
#   [5]  印度卢比 11 月升值近 3%，创八年来最佳单月
#   [1]  大摩重构量化选股，剥离价格信号转向盈利修正
#   [9]  11 月汽车经销商库存预警指数 68.2%，需求分指数反而回落
BUSINESS_KEEP = [
    (4, "文心新模型仅0.5B激活参数，位图转可编辑矢量，放大32倍不糊"),
    (1, "600B总参27B激活，AA智能指数升11分到40分，评测输出Token降53%"),
    (9, "AI工具大类增速超500%，4张图9.6元算力出一条，批量团队月流水800万"),
    (21, "彭博称已保密递表拟募资最高5亿美元，二手手机份额8.2%仅领先对手0.1点"),
    (30, "前10个月插混出口177万辆同比增122%，巴西混动销量前六全是中国品牌"),
    (3, "前三季净减1365家、日均5家退出，入住率仅45%远低于60%盈亏平衡线"),
]

INVEST_KEEP = [
    (8, "FT称9月原拟1.4万亿估值募300亿，需求疲软后降至1.25万亿只求200亿"),
    (10, "大众持股由50%降至30%仍留作重要客户，交易待监管批准未披露价格"),
    (7, "Countershift专项行动联合多部门，防御关口从事后调查前移至事前预防"),
    (5, "升破92关口，经济增长超预期、外资回流与油价回落三者共振"),
    (1, "量化团队复盘10月动量因子崩塌，剥离价格信号转向盈利修正与研发"),
    (9, "同比升12.6个百分点仍高于50%荣枯线，需求与日销量分指数反而回落"),
]

OUTFIT = (
    "上海白天阴、傍晚转晴，最高23℃，清晨最低10.2℃，昼夜差近13℃；降水概率为零，"
    "湿度75%偏闷。中午短袖衬衫就够，选透气棉麻或天丝，别套厚卫衣捂出汗；"
    "早晚风凉，叠一件薄针织开衫或轻薄防风外套，衣摆收短一点。"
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
    # 本轮 business 池 34 条：同事件撞车（今日两班展示过的 6 条）+ 厂商通稿/供稿 6 条
    # + 综述/早报/车评 8 条 + 簇饱和 8 条 + 已上的白酒稿 → 6 条合格新稿
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池 12 条：簇饱和（铜价/极氪/ SemiAnalysis）3 条 + 行情稿 2 条
    # + 广告 1 条 = 6 条 hide，剩 6 条合格新稿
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
