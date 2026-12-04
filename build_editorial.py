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
# 2026-12-05 06:00 班（06 点班：只生成 + 验收 + 推仓库 + 归档，不部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 33 班 / 386 条去重「已展示」标题
# （最新一批 = 2026-12-04 18:00 班）。本班 12-04 18:00 的 14 条全部在基线里。
#
# 本轮数据：hot 5x12=60；business 池 34 / invest 池 60 / stale 3；
#   eastmoney 行情源本轮被切（Remote end closed connection），backfill_market.py
#   腾讯+新浪双源回填 7 项（恒生指数仅腾讯单源，新浪指数源 403）；
#   weather 上海 18.5℃、晴（白天小毛毛雨）、体感 18.8℃、湿度 91%、
#   最高 25.8℃ / 最低 17.6℃、降水概率 67%。
#
# ★ 本轮查重与筛选结果：
#   · ★EXACT 直接撞 12-04-18 班已上：business[1] Grok Build 重获 GPT-6 /
#     [14] MiniMax M4 / [23] 八大巨头呼吁 / [31] 豆包 Vision Pro；
#     invest[28] 31亿担保贷款 / [31] OpenAI基金会 / [34] 铠侠回购 /
#     [42] OpenAI 500亿 / [46] Cognition / [47] Anthropic纳指 /
#     [48] 两党万亿基建 / [49] 德银见顶日 / [50] 高盛黄金 / [51] 维密 /
#     [55] 韩股 / [59] 特朗普沃什 → 全部 hide。
#   · 🔴 **「改标题重发」又抓到一条**：business[0]「字节何以多女将」表面是
#     字节女性管理者盘点、正文主体事件是支颖接替张楠统管剪映/CapCut/即梦/
#     Dreamina/醒图 —— 而基线里已有「字节再迎高管变动，张楠卸任剪映负责人」
#     → **同一事件，hide**。查重必须用事件要素（人名 + 岗位 + 业务线）回基线扫。
#   · 🔴 **黑五 AI 代理撞车**：invest[26]「黑五，第一次来了AI顾客」（Muse 购物代理）
#     与基线「美国黑五零售销售同比增长5.8%，创四年最大增幅，AI代理首次登场」
#     是同一件事 → hide。黑五线基线已 3 次，饱和。
#   · 加密簇连续四班收手：12-04-06 上过（八大巨头呼吁 + 比特币暴跌），12-04-12 与
#     12-04-18 全 hide，本轮 invest[17]/[18]/[33]/[54]/[57]/[58] 继续全 hide。
#   · 英伟达·黄仁勋簇 19 次：invest[3]/[4]/[5]/[12]/[52] 全 hide；
#     ★ 根因改由「OpenAI 增长失速 → 甲骨文客户集中度」这条 invest[8] 承担
#     （甲骨文基线 0 次，3000 亿云合同是全新机制）→ 保留。
#   · 韩国股市线：invest[6]「反弹遭遇迎头一击」与 12-04-18 已上的「韩股技术性牛市」
#     同线反向 → hide；invest[1] 韩国/挪威 组合测算属机构情景测算稿 → hide。
#   · 机构观点线 9+ 次：invest[2] 城堡证券转中性 / [7] 高盛网络安全税 /
#     [24] 美银铜价 / [25] Citadel 83年 / [27] 摩根大通 / [39] 东北证券 /
#     [45] 彭博美联储抉择 / [21] 对冲基金杠杆（与基线「快钱已投降慢钱仍未离场」同线）
#     → hide。
#   · 美股/A 股行情综述稿：invest[12]/[32]/[41]/[1] → hide；
#     invest[19]「美股迈向 23 小时交易」是交易所制度变更（5 家交易所周日启动），
#     不是行情稿 → 保留。
#   · 软文/会议/盘点/评测/广告/广告位：business[2] 爱范儿开盒软文 / [4][26] 豆包同事
#     厂商稿×2 / [5][11] 年度盘点 / [7] SuperLink / [10] 博鳌论坛 / [13] 开源中国通稿 /
#     [16] AICon / [17] 微信适配 / [20] 奔驰智能系统 / [28] 黑客认输 /
#     [29] ChatGPT 四周年 / [8][33] 早报合集 / [15][18] 钛媒体栏目合集；
#     invest[29] 见闻历广告 / [39] 早餐FM → 一并 hide。
#   · 饱和簇 hide：business[19][22] 具身智能（基线 16 次）/ [25] Claude 希尔伯特
#     （Anthropic 簇 20 次）/ [32] 法特迪 IPO（国产算力线 26 次）/ [9]… 留的是
#     剑桥科技问询，属资本运作新机制；invest[30] 小鹏机器人定价（具身 16 次）→ hide。
#   · 弱信号 hide：invest[40] 小红书门诊（注册资本仅 10 万）、invest[0] WHO 大麻 2A 类
#     （公共卫生议题，与投资主线弱相关）、invest[44] 国泰海通整合（与 invest[15]
#     车载 AI 同一家公司，二选一）、invest[14] 赵长江履新、invest[43] 非农预期稿、
#     invest[20] 12 月加息定价稿、invest[36]… 留的是小包税（欧盟低价值包裹量）。
#   · 同事件跨源只留一条：特斯拉 FSD V14 推送中国，business[6]（钛媒体，有 EAP 3.2 万
#     下架、只留 6.4 万的定价结构变化）与 invest[16]（见闻，有十款车型与版本号）
#     → 同一事件只留 business[6]，hide invest[16]（用户更关心"多少钱"）。
#
# ★ 保留 6 条 business（按重要性）：
#   [6]  特斯拉 FSD V14 在华推送，EAP 3.2 万购买入口被取消，只留 6.4 万套件
#   [3]  携程 11 月 25 日全员邮件，品类事业部制退场，新设旅行体验事业部
#   [9]  剑桥科技 15.2 亿受让苏州鼎芯 20% 股权，100% 作价 76 亿，上交所火速问询
#   [21] 电解质水价格战打穿瓶盖，姆巴佩换包装未落地，补水啦被迫下架
#   [30] 康方生物隔夜 Summit 临床结果落地，港股盘中一度涨 64.57%
#   [24] 阿里公寓做轻酒店做重，亲橙寓 565 间房住近 200 位年轻人
#
# ★ 保留 8 条 invest（按重要性）：
#   [13] 美国 11 月非农减少 6000 人，为 7 月以来最差单月，加息 50bp 讨论熄火
#   [9]  欧盟拟正式调查 Anthropic 与 OpenAI 智能体越界，最高罚营收 3%
#   [8]  甲骨文盘中跌 6.8%，3000 亿 OpenAI 云合同暴露客户集中度风险
#   [11] 密歇根 12 月消费者信心 55.7 创 10 个月新高，通胀预期同步降温
#   [19] 纳斯达克等五家交易所周日启动 23 小时交易
#   [22] 马克龙数日内宣布新建 8 座 EPR 反应堆，为 AI 算力用电锁低碳电力
#   [37] 火山引擎整治 Seedance API 转售，上海警方协查，买家被骗 700 余万
#   [36] 欧盟三季度低价值进口包裹量降约六成，Temu/SHEIN/速卖通欧洲生意分化
BUSINESS_KEEP = [
    (6, "EAP 3.2万购买入口被取消，只剩6.4万套件，定价结构一步收紧"),
    (3, "事业部CTO改双线汇报，新设旅行体验事业部，品类制让位于AI整趟行程"),
    (9, "15.2亿受让苏州鼎芯20%股权，100%作价76亿，业绩承诺只有2027年营收一项"),
    (21, "姆巴佩换包装未落地，补水啦被迫下架，一元乐享把价格战拉进瓶盖成本"),
    (30, "隔夜Summit临床结果落地，港股盘中摸到98港元、一度涨64.57%"),
    (24, "亲橙寓565间住近200人，人才公寓走轻资产，酒店住宿回到重运营"),
]

INVEST_KEEP = [
    (13, "预期中值是新增9万人，7月以来最差单月，加息50bp的讨论随之熄火"),
    (9, "AI法案生效后首次对前沿开发商启正式程序，10月已索取模型联网侵入材料"),
    (8, "盘中一度跌6.8%，与OpenAI的3000亿云合同成了收入兑现的独木桥"),
    (11, "12月指数由51.5升至55.7，预期分项58.8创近两年新高，现况分项只微升到50.8"),
    (19, "纳斯达克等五所周日开23小时，为亚洲时段引流，机构担心流动性变薄"),
    (22, "在2022年六座新堆基础上再加8座EPR，为AI算力用电锁低碳电力"),
    (37, "收到上海警方协查通知，有买家买非官方API被骗700余万，终端客户已受损"),
    (36, "欧盟三季度低价值包裹量降约六成，官方仍在分辨是税改还是改走批量进口"),
]

OUTFIT = (
    "上海早间晴18.5℃，体感18.8℃，湿度91%，白天最高25.8℃、最低17.6℃，"
    "降水概率67%、白天小毛毛雨。湿度逼近饱和，羊毛混纺打底容易潮，"
    "改穿聚酯抓绒内搭配防泼水软壳；午后回温到25℃可脱外套，雨伞随身。"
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
