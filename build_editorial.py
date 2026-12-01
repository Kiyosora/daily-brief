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
# 2026-12-01 12:00 班（12 点班：只生成 + 归档，不部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 24 班 / 276 条去重「已展示」标题。
# 标题精确比对 + 专有名词/事件要素回基线全文扫 + 事件簇计数，三轮都做。
#
# 本轮数据：hot 5×12=60；business 池 34 / invest 池 12 / stale 17；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 双源回填 7 项；
#   华尔街见闻直连 rss.xml 整段超时 → collect.py 的 rss2json 兜底生效，invest 池满 12 条；
#   weather 上海 白天阴、当前转晴 21.8℃（体感 21.6 / high 23.0 / low 10.2 / 湿度 46% / 降水概率 0%）。
#
# ★ 本轮查重与筛选结果（5 条 EXACT + 4 条今晨 06 班已判定 hide + 9 条软文/综述/供稿）：
#   1) EXACT 撞车（5 条，全部是今晨 06:00 班刚展示过的）：
#      business[22] 物原科技 TensorOrbit / business[28] 黎曼猜想升级版 AI 攻破 /
#      invest[3] 11月大宗商品全线下挫 / invest[4] Bloom Energy×SpaceX 燃料电池 /
#      invest[5] OpenAI 超级智能能力上限 / invest[8] Anthropic 训练推迟 6 周 /
#      invest[9] CoreWeave 43 亿芯片贷款（共 7 条 EXACT）→ 全部 hide
#   2) 同事件 / 同一叙事线：
#      · invest[2] Anthropic 破解 ML-KEM → 与 business[2] 同一事件；本班该簇已用
#        business[2]（官方公布+CIRG 初判现行标准未受影响）+ invest[2]（金融/加密资产角度）
#        两条不同角度封顶，business[15] CIRG 21 人名单属该簇第三篇 → hide
#      · business[25] 马斯克围观"Claude 攻破 RSA" → 与基线「AI 或已攻破人类密码学基石？
#        马斯克称'有所耳闻'」同一传闻阶段 → hide
#      · invest[6] 伊拉克否认退出欧佩克 → 基线「OPEC+ 将敲定 2027 年产量政策，伊朗战争与
#        内部分歧」是同一场会议、同一僵局 → hide（今晨 06 班也判过同一条）
#      · invest[7] 高管逆势抄底 → 与基线「美股抄底力量消失了？散户 11 月个股净卖出创疫情
#        最差纪录」是同一份 11 月资金流数据的两面 → hide（抄底线已饱和）
#      · invest[10] 极氪放慢改款 → 基线「理想踩下换代改款刹车」同子线第 2 次 → hide
#      · invest[11] 豪车换购林肯 → 广州车展车圈内容 → hide
#      · invest[0] IMF 循环融资超 1 万亿 → AI 债信用线基线已 3 次（1998 剧本 / 7050 亿 AI 债
#        信贷割裂 / CoreWeave 43 亿），本条按"第 3 次起 hide"判；但 IMF 是首个官方系统性口径、
#        且首次出现高调违约 → 机制有实质推进，本轮破例留 1 条
#      · business[12] 中国锌锭出口 → 大宗商品簇基线 7 次，但本条是实物贸易流（新品种 + 加工费
#        负值 + 欧洲冶炼减产），与基线的价格/展望稿不同时间粒度 → 可上
#      · business[3] 机器人出口限令 → 出口管制簇基线仅 1 次（且是芯片立法），本条是腿式机器人
#        首次单独管制的新政策事件 → 可上（同「英伟达暂停东南亚交付」先例）
#      · business[27] 爱奇艺跌 70% → 撞 11-27-18 班已展示的「跌破 1 美元！爱奇艺迎来 180 天
#        大考」（同一次纳斯达克退市警告通知）→ hide
#   3) 软文 / 综述 / 供稿 / 活动通稿一律 hide：
#      business[7] WISE 大会 / [10] 具身第一云（百度世界通稿）/ [13] 百川×超算 / [16] AIoT 年会 /
#      [19] 天翼云合资揭牌 / [4][5] 自变量黑客松（同一活动两稿）/ [1] 黑客松另一篇 /
#      [17] Claude 做 PPT / [20] 豆包×即梦 / [8][23] 早报 / [30] 钛晨报 / [21] 锂电大轮回（趋势综述）/
#      [24] OceanBase 发布会 / [12] 广州车展车评 [26][29][31][33] / [14] L3 级架构品牌号 /
#      [18] 二手电动自行车（消费随笔）→ hide
#   4) 广州车展成片车评 4 条整批 hide：坦克 400 / 长城 HEV / 蔚来李斌 / 奥迪 Q9
#
# ★ 保留 6 条 business（按重要性）：
#   [6]  OpenAI 警示 / 谷歌确认 / 英伟达表态：递归式自我改进从叙事变产业事实（基线 0 次）
#   [2]  Anthropic 正式公布四篇格密码学论文，CIRG 初判现行标准未受影响
#   [3]  商务部海关总署 63 号公告，腿式机器人出口管制 12-29 实施
#   [12] 中国精炼锌出口前 10 个月增 581%，欧洲冶炼产能收缩
#   [0]  力箭一号遥十七首次海上机动发射，一箭三星
#   [9]  乐乐茶十周年全线降价，一年关店 140 余家
#
# ★ 保留 3 条 invest（按重要性）：
#   [0]  IMF 估算 AI 循环融资超 1 万亿美元，三分之二靠债务支撑
#   [1]  加州 5.0 级地震致雪佛龙两大炼厂装置关停，日损失 11.8 万桶
#   [2]  ML-KEM 是 NIST 在推标准，密码学家称比特币不受影响（密码学簇第二角度）
#
# ⚠️ invest 只剩 3 条：本轮 invest 池 12 条里 7 条 EXACT（全部是今晨 06:00 班刚上的）+
#   4 条今晨已判定 hide（ML-KEM 之外的欧佩克/抄底/极氪/林肯）+ 车圈稿，
#   只剩 IMF / 加州地震 / ML-KEM 三条合格新稿 → 断言下限放宽到 3 并注明原因，
#   宁可 3 条也不塞情绪随笔、车评或荐股稿。
BUSINESS_KEEP = [
    (6, "DeepMind掌门人称七周连发四款Gemini 4系列靠的是AI自我改进"),
    (2, "四篇格密码学论文出自未发布模型，CIRG初判现行标准未受影响"),
    (3, "63号公告12月29日实施，关节扭矩超200牛米且专供受管整机才受限"),
    (12, "前10个月精炼锌出口增581%，欧洲基础金属冶炼产能减近三分之一"),
    (0, "遥十七首次海射，一箭三星送入1100公里高太阳同步轨道"),
    (9, "十周年全线降价均价降三成，过去一年关店140余家"),
]

INVEST_KEEP = [
    (0, "独立机构估循环采购8000亿至9000亿，首批高调违约已出现"),
    (1, "催化裂化与加氢裂化两套装置停运，日加工能力损失11.8万桶"),
    (2, "ML-KEM是NIST在推的抗量子标准，密码学家称比特币不受影响"),
]

OUTFIT = (
    "上海白天阴、午后转晴，最高23℃，清晨最低10.2℃，昼夜差近13℃；降水概率为零，"
    "湿度46%不算闷。中午短袖薄衬衫就够，选软糯精梳棉或天丝，别穿厚卫衣捂出汗；"
    "早晚风凉，叠一件薄针织开衫或轻薄防风外套，早出晚归把领口收紧一点。"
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
    # 本轮 business 池 34 条：7 条 EXACT + 同事件/同簇 + 4 条车展车评 + 8 条软文/综述/供稿
    # → 6 条合格新稿（4-6 常规区间内）
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # ⚠️ 本轮 invest 池 12 条：7 条 EXACT（全是今晨 06:00 班刚展示的）+ 4 条今晨已判定 hide
    # + 1 条车圈稿 → 只剩 3 条合格新稿，故下限放宽到 3（宁可少留也不凑数）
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
