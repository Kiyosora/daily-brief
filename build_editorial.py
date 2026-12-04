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
# 2026-12-04 18:00 班（18 点班：生成 + 验收 + 推仓库 + 部署站点 + 归档）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 32 班 / 372 条去重「已展示」标题。
# ★ 12-03 的 12 点班与 18 点班均未运行；12-04 06:00 与 12:00 两班已跑并已并入基线。
#
# 本轮数据：hot 5x12=60；business 池 34 / invest 池 60 / stale 24；
#   eastmoney 行情源本轮被切（Remote end closed connection），backfill_market.py
#   腾讯+新浪双源回填 7 项（恒生仅腾讯单源，新浪指数源 403）；weather 上海 18.3℃、
#   晴间多云（白天阴）、体感 18.3℃、湿度 80%、最高 20.7℃ / 最低 13.4℃、降水概率 27%。
#
# ★ 本轮查重与筛选结果（被基线挡下的硬撞车）：
#   · ★EXACT 直接撞 12-04-06 / 12-04-12 班已上：business[14] MiniMax M4 /
#     [23] 八大巨头呼吁；invest[22] 德银AI见顶日 / [24] 维密 / [28] 韩股 /
#     [32] 特朗普沃什 / [36] Salesforce / [39] 美股回购 / [43] Meta欧盟 /
#     [47] 比特币暴跌14% / [49] 美国ISM / [50] Majestic → 全部 hide。
#   · 加密簇已连续两班重仓（12-04-06 上「八大巨头呼吁 + 比特币暴跌」，12-04-12 全 hide）：
#     invest[5]/[27]/[30]/[31]/[33]/[35]/[38]/[40]/[47] + business[23] → hide。
#   · 英伟达·黄仁勋簇 18 次、马斯克簇 17 次：invest[25]/[44] 黄仁勋国会听证、
#     [26]/[37] 特斯拉股东大会、[42]/[56] SpaceX合并 → hide；
#     ★ 但 business[1] OpenAI 撤回断供、Grok Build 重获全系 GPT-6 属
#     「供应商断供后和解」全新机制，与英伟达股价/财报/听证不同线 → 保留。
#   · 美股行情稿：invest[2] 全球股市集体跳水 / [4] A股放量调整（A股行情线 10 次）
#     / [13] 全球市场变天 → hide；只保留根因 invest[14] OpenAI 营收失速。
#   · 机构观点线 9+ 次：invest[0] Citadel 83年季节性 / [11] 东北证券研报 /
#     [17] 彭博美联储抉择 / [54] 花旗展望 → hide。
#   · 存储价格定价线 6 次：invest[48] NAND基本面 → hide；
#     invest[6] 铠侠回购+筹备赴美上市属公司资本运作（基线铠侠 0 次）→ 保留。
#   · 印度股市线基线 2 次、欧元区/日元线 12-02-18 已上：invest[7] 印度拐点 /
#     [46] 日元160 → hide。CoreWeave 43亿贷款（12-01-06 已上）、Nscale、
#     AI短剧（12-02-18 已上）、DeepSeek 政策摘要（12-04-12 已上「安全红线」）、
#     车企簇 ×4、长安启源/通用南美/本田印度 → hide。
#   · 软文/会议/盘点/评测/广告：business[0] T-EDGE议程 / [2] 爱范儿软文 /
#     [5][11] 年度盘点 / [7] SuperLink / [10] 博鳌论坛 / [13] 开源中国D轮通稿 /
#     [16] AICon / [17] 微信适配 / [20] 奔驰智能系统 / [26][4] 豆包工作同事厂商稿 ×2 /
#     [27] 性别话题 / [28] 黑客认输软文 / [29] ChatGPT四周年 / [30] Personal Agent观点 /
#     [31] 豆包Vision Pro（EXACT）/ [8][33] 早报合集；invest[18] 见闻历 / [34] 早餐FM
#     → 一并 hide。
#   · 饱和簇 hide：business[18][19][22] 具身智能（基线 16 次）/
#     [25] Claude 攻克希尔伯特问题（Claude数学簇基线 3 次）→ hide。
#   · 同事件跨源只留一条：business[4]/[26] 豆包工作AI同事（同一事件两稿）→ 全 hide。
#   · 存储涨价线基线已 6 次：business[32] 扫地机（存储芯片涨价压毛利）→ hide；
#     invest[48] NAND 基本面 → hide；invest[6] 铠侠回购+筹备赴美上市属公司
#     资本运作、铠侠基线 0 次 → 保留。
#   · 小红书簇基线 2 次（AI探店博主、野村流量追踪）：business[12] 小红圈（社交
#     产品线新事件）与 invest[12] 小红书门诊（注册资本仅 10 万、信号弱，
#     且大厂医疗线基线已有）非同一事件 → 留 business[12]、hide invest[12]。
#
# ★ 保留 6 条 business（按重要性）：
#   [1]  OpenAI 撤回对 Grok Build 的断供，GPT-6.2 Astra 等全系模型重新接入
#   [21] AI 服务器板挤占汽车、医疗、军工产线，交期以月计
#   [24] GSK 启动 Shingrix 全球 III 期，检验能否降低心梗与中风
#   [6]  山西首单储能 REITs 获上交所无异议函，打通民资退出通道
#   [3]  四通股份摘帽不到两月拟收购胜创光电 51% 跨界光通信
#   [12] 小红书小红圈正式推开，官方私信拉人建兴趣社区
#
# ★ 保留 8 条 invest（按重要性）：
#   [14] OpenAI 11 月年化收入 500 亿美元，比内部目标低近两成
#   [1]  31 亿美元英伟达担保贷款停摆，银团分销一个月未完成
#   [20] Anthropic 12 月 21 日纳入纳斯达克 100，被动买盘超 120 亿美元
#   [19] Cognition 新一轮融资超 30 亿美元，估值 480 亿升至 780 亿美元
#   [3]  OpenAI 基金会净资产 1670 亿美元，超盖茨基金会成美国最大慈善机构
#   [21] 美国两党罕见共识，许可改革法案为万亿级能源基建提速
#   [6]  铠侠拟回购最多 25% 股份，同步筹备赴美上市
#   [23] 高盛交易台：黄金看跌期权十年来首次贵过看涨，靠空头回补推动
BUSINESS_KEEP = [
    (1, "8月因600亿收购Anysphere翻脸，11月底更名时演示仍抹去OpenAI"),
    (21, "北美PCB订单增56.1%出货仅13.3%，佳能医疗影像影响预估从450亿翻至900亿日元"),
    (24, "三期入组16390人追踪心梗中风，2025年销售35.58亿英镑占集团营收11%"),
    (6, "2.77亿全国第二单机构间储能REITs，山西在库173.49GWh落地率不足15%"),
    (3, "标的51%股权未定价，创始人5.55亿受让16.8%，置出资产贡献去年99.2%营收"),
    (12, "小红圈告别内测官方私信拉人，手帐圈1小时增上万人，球迷圈已有932万人"),
]

INVEST_KEEP = [
    (14, "11月年化500亿与9月底持平，比公司自己设的Q4目标低近两成，上市前压力陡增"),
    (1, "印尼Zankore的31亿美元贷款原定10月底完成分销，五家承销行或被迫超配"),
    (20, "12月21日开盘前生效，纳斯达克新规下预计带来逾120亿美元被动买盘"),
    (19, "估值三月内从480亿升至780亿，年化营收从近9亿激增至14亿以上"),
    (3, "纽约时报税务文件显示其净资产超盖茨与礼来基金会成美国第一大慈善机构"),
    (21, "环境审查设定两年目标期限，为AI电力与工厂需求松开审批瓶颈"),
    (6, "股价自高点跌逾七成，回购上限2.2万亿日元约合25%自有股份"),
    (23, "实物买盘确有回流，但十年来首次的期权结构显示推手是空头平仓"),
]

OUTFIT = (
    "上海傍晚18.3℃，晴间多云转阴，体感18.3℃，湿度80%，白天最高20.7℃、最低13.4℃，"
    "降水概率27%。羊毛混纺薄针织打底，外搭防风夹克，午后升温可脱；"
    "下身直筒长裤配防滑短靴，阴雨天别穿平底鞋。"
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
