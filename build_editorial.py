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
# 2026-12-05 18:00 班（18 点班：生成 + 验收 + 推仓库 + 部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 35 班 / 410 条去重「已展示」标题
# （最新一批 = 2026-12-05 12:00 班）。
#
# 本轮数据：hot 5x12=60；business 池 34 / invest 池 58 / stale 19；
#   eastmoney 行情源本轮被切（Remote end closed connection），backfill_market.py
#   腾讯+新浪双源回填 7 项（恒生指数与离岸人民币仅腾讯单源）；
#   weather 上海傍晚转晴 22.2℃、体感 23.6℃、湿度 81%、白天最高 25.3℃ /
#   最低 17.5℃、白天阵雨、降水概率 55%。
#
# ★ 本轮查重与筛选结果：
#   · ★EXACT 直接撞基线 19 条：business[23] MiniMax M4 / [28] Grok Build /
#     [31] 八大巨头呼吁密码体系；
#     invest[6] 盖茨警告 / [7] 网安股暴涨 / [8] 富时100 / [11] 英伟达推迟季报 /
#     [24] 甲骨文股价 / [25] 欧盟调查智能体 / [27] 密歇根信心 / [28] 11月非农 /
#     [34] 美股23小时交易 / [37] 法国核电 / [38] 米哈游星布谷地 /
#     [43] 英伟达担保贷款 / [45] OpenAI基金会 / [48] 铠侠回购 / [50] 小包税 /
#     [51] 火山引擎Seedance / [52] 财通证券 / [56] OpenAI 500亿 → 全部 hide。
#   · 🔴 **invest 池见底**：58 条里真正「非行情综述 + 非机构情绪 + 新机制」的
#     只剩 5 条。连续多班被 hide 的同事件簇本轮全部维持 hide：
#     非农簇（[12][26][35][57]）、币价簇（[10][15][32][33][47][55]）、
#     黄仁勋簇（[4][20][21]）、OpenAI 簇（[13][32 business]）、
#     韩国/印度股市线（[22][49]，基线已 3 次）、对冲基金杠杆线（[36] 已 3 次）。
#   · 🎯 **研报筛选新口径**：研报本身不算「机构观点线」，判据是有没有
#     可核对的硬数据与机制 —— 有则留、只有方向性情绪则 hide。
#     因此留 [2] 高盛摩尔之墙（封装/供电/材料/系统设计，基线 0 命中）、
#     [3] 大摩宁德时代目标价（CATL 基线仅 2 次且都不是评级动作）、
#     [53] 东北证券 AI 次级革命论（基线 0 命中）；
#     hide [1] 法兴 Edwards 1994/1999、[40] Citadel 12月季节性、
#     [39] 美银铜价、[19] 城堡证券转中性、[42] 摩根大通交易台、[36] 杠杆结构。
#   · 🎯 **加密线第五班收手**：invest[5] P=BQP/P-256 爆料与基线已上的
#     「AI或已攻破人类密码学基石？马斯克称有所耳闻」是同一事件 → hide。
#   · 🔴 **地平线是本轮唯一出口管制新机制**：BIS 新规 2026 年 11 月生效，取消
#     国内企业设计芯片海外代工的免审通道，16nm 及以下先进制程须事先申请；
#     出口管制簇基线仅 2 次（机器人限令 + 黄仁勋复职立法）→ 可上。
#   · 🎯 **汽车出海要拆到运力层**：基线「比亚迪开始买欧洲工厂」是整车出海，
#     本条讲的是滚装海运的利润池（格罗唯视中国始发份额 12.2%）→ 不同机制。
#   · 软文/通稿/会议/招生/盘点/广告/合集/水印稿：business[1] 奥数15B（面壁通稿）、
#     [2][5][11][14][17][20][26][29][33] 爱范儿水印稿、[4] 失眠维D、[7] 黄仁勋贪婪、
#     [8][17] 早报、[10] 逐际动力、[13] 克雷数学、[16] CUDA 兼容框架（单方评测）、
#     [19] 港科大招生、[22] MiniMax 深度实测、[25][32] OpenAI 融资与增长困境、
#     [30] 孟京辉 AI 剧场、[18] AI短剧年度盘点、[3][21] 具身机器人窄门与大脑贬值、
#     [6] AI水电修路不赚钱；invest[9] 见闻历、[14] 早餐FM、[17] WHO大麻、
#     [29] 赵长江、[30] 车载AI券商、[31] FSD V14、[41] 黑五AI顾客、[44] 小鹏机器人、
#     [46][16][18][55] 行情综述、[54] 小红书门诊、[23] 高盛AI网安税 → 全 hide。
#
# ★ 保留 6 条 business（按重要性）：
#   [27] 地平线硬扛BIS新规
#   [0]  中国汽车卖向全球，谁赚走了海运的钱？
#   [12] 全世界四成的镜片出在这个县级市，一副出厂价只卖几十块
#   [15] 豆包开始卖AI同事：字节想让AI真正进入企业
#   [24] 美的陷入方洪波的冠军起跑线
#   [9]  当年被嫌弃的QQ音乐三巨头，现在成了演唱会印钞机
#
# ★ 保留 5 条 invest（按重要性）：
#   [0]  野村：美财政部或已默许日本单独干预汇市
#   [3]  大摩下调宁德时代目标价12%：降价换出清，2027年是盈利低点
#   [2]  高盛：2028年后，哪些技术瓶颈才是半导体的「黄金赛道」
#   [53] 如果AI不是第六次技术革命，泡沫破裂还会那么可怕吗？
#   [36] 11月暴跌并未充分洗出多头！对冲基金杠杆仍处高位
BUSINESS_KEEP = [
    (27, "免审通道被取消，审批1到3个月对上4到6个月库存，能等的窗口只剩一半"),
    (0, "格罗唯视中国始发运量三年从26万涨到51万辆，靠韩企订单养中国货源"),
    (12, "四亿副镜片占全国七成，1600家企业却全卡在制造段赚不到品牌溢价"),
    (15, "从个人助手升级成带部门权限的组织成员，千家企业已接进生产补货"),
    (24, "上半年只增收87亿元，下半年要补15.9%增速，5000亿目标已经悬了"),
    (9, "汪苏泷鸟巢十场近60万人次，超五成外地观众，线下成了新变现层"),
]

INVEST_KEEP = [
    (0, "开绿灯给单边干预，联合干预反而概率低，弹药只剩外汇储备自己"),
    (3, "评级仍挂大市同步，只给约7%上行空间，2027年被当作盈利低点"),
    (2, "钱不再投在把芯片做小，而是封装、供电、材料这些卡脖子的环节"),
    (53, "AI被定性为ICT体系内的次级革命，泡沫破了也只是产业内部洗牌"),
    (36, "总杠杆336%卡在历史95分位，净敞口虽降但机构并未出清完毕"),
]

OUTFIT = (
    "上海傍晚放晴，22.2℃、体感23.6℃，湿度81%，白天最高25.3℃、最低17.5℃，"
    "白天阵雨、降水概率55%。雨后湿气重，薄防水风衣配速干长袖最稳；"
    "棉质外套返潮难干，内层换亚麻衬衫透气。"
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
            print(f"        -> {comments[t]}  ({len(comments[t])}字)")


if __name__ == "__main__":
    main()
