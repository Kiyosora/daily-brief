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
# 2026-12-02 18:00 班（18 点班：生成 + 验收 + 推仓库 + 部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 28 班 / 323 条去重「已展示」标题。
# 标题精确比对 + 专有名词/事件要素回基线全文扫 + 事件簇计数，三轮都做。
#
# 本轮数据：hot 5×12=60；business 池 34 / invest 池 59 / stale 21；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 双源回填 7 项；
#   weather 上海 当前多云 20.3℃、白天小毛毛雨（high 23.8 / low 15.5 / 湿度 73% / 降水概率 14%）。
#
# ★ 本轮池子扩容（collect.py 改动，已推仓库）：
#   华尔街见闻直连 rss.xml 本轮恢复可达，但 rss2json 兜底缓存落后约 6 小时
#   （rss2json 最新条目 12:09，直连最新 17:33）→ invest 池只有 12 条且全是上午稿，
#   而 12:00 班刚把其中 6 条展示过。改动两处：
#   ① rss 直连优先 + 失败重试一次（timeout 20→30），避免一次超时就掉进 6 小时前的缓存；
#   ② depth_by_key = {"invest": 60}，pool_cap 36→60 → invest 池 12 → 59 条，
#      拿到 15:00-17:45 的一批下午新稿。
#
# ★ 本轮查重与筛选结果：
#   1) 标题被改过重发的老稿（靠事件要素回基线全文才抓到，纯标题比对全部漏掉）：
#      invest[39] 迈威尔 Q3 → 基线「迈威尔…Q4指引超预期」（12-02 06:00 班）→ hide；
#      invest[29] 英伟达 CFO → 基线「英伟达CFO：增长路线未受管理层风波影响」→ hide；
#      invest[46] 美国数据中心建设支出首破1000亿 → 12-02 06:00 班已上 → hide；
#      invest[42] 美国网络周购物 2.2 亿人 → 12-02 06:00 班已上 → hide；
#      invest[45] OpenAI 现金消耗 450 亿 → 12-02 06:00 班已上 → hide；
#      invest[48] 谷歌 CellGemma → 12-02 06:00 班已上 → hide；
#      invest[41] 特斯拉欧洲注册量 → 12-02 06:00 班已上 → hide；
#      invest[40] 亚马逊 Ergo / Trainium3SR → 12-02 06:00 班已上 → hide；
#      business[1] 量子位「云计算一哥」首个开源大模型 = 同一个 Amazon Ergo 事件 → hide。
#   2) 开头事件撞车 → 整篇让位：
#      business[33] 鸿蒙 AI 塞进操作系统，开头就是「鸿蒙终端破一亿」，
#        而基线已展示「华为发布折叠屏，但 1 亿鸿蒙设备才是最大亮点」→ hide。
#   3) 簇饱和 / 同事件让位：
#      · business[13] 英伟达 GTC 开源旗舰 → 英伟达簇基线 16 次 → hide；
#      · business[15] 68 万客诉实测（WorkBuddy/豆包工作/千问办公/百度搭子）
#        → 与基线「800万对1000万，腾讯字节又在AI办公杠上了」同一事件簇第 3 次 → hide；
#      · business[12] 大模型研发放缓两派 → 与基线「Anthropic 推迟训练 6 周」
#        「OpenAI 能力上限」同一事件簇第 3 次 → hide；
#      · business[4] OmAI 联汇融资 → 正文末尾写明「本文由OmAI联汇提供，量子位获授权转载」
#        → 厂商供稿 → hide；
#      · business[0][21][24][27] AI四周年/AI变现收银台/ERP 两篇 → 综述稿 + SaaS 通稿 → hide；
#      · business[2][17][8][10][16][22][25][28] 密码学/巴菲特×3/阶跃×2/蔚来/九识/
#        小米 DriveFoundry/百度 0.5B → 已上或簇内 → hide；
#      · business[5][11][14][18][23][26][29][31] 钥匙扣/骁龙/保时捷/大湾区置业/影石/
#        LibTV/后AI时代/逐际动力 → 评测、品牌合作、置业软文 → hide；
#      · invest[1] 铠侠 NAND 长协价格下限 → 存储定价线基线 2 次 → 第 3 次 → hide；
#      · invest[44] Token 价格暴跌 → Token 叙事线基线 2 次 → 第 3 次 → hide；
#      · invest[8][37][2][47][38] 科创50午后/英伟达三连涨/黄仁勋听证盘前/
#        黄仁勋被拷问/Cerebras → 行情稿 + 英伟达簇 16 次 → hide；
#      · invest[43] 微软墨西哥能源投资 → 与基线「同一度电，1 美元 vs 1000 美元」
#        数据中心电力线第 3 次 → hide；
#      · invest[52] 亚马逊 130 亿可转债 → 亚马逊簇内让位 → hide；
#      · invest[0][41][53][54][56][3][7] 西贝出海/特斯拉欧洲/吉利出海/深蓝月销/仰望/
#        赛力斯/汉兰达 → 车企簇 9 次 + 出海簇 2 次 → hide；
#      · invest[9] SpaceX 4.3GW 燃料电池 → 12-01 06:00 班已上同一事件 → hide；
#      · invest[10] DeepSeek 昇腾 950DT 实测 → 与 business[30] 是同一事件（DeepInfer
#        开源昇腾生产级推理代码）跨板块重复 → 只留 business[30]；
#      · invest[15][16][33][6][34] Elad Gil 情绪随笔/彭博衰退框架/Okta 财报/
#        见闻历广告/早餐FM → hide；
#      · invest[19] 字节张楠卸任剪映 → 字节人事线，本轮让位给更硬的流量格局稿；
#      · invest[4] 宁德五菱换电 → 宁德簇 2 次，本轮让位；
#      · invest[18] 470 亿机械买盘 → 美股 AI 交易簇 17 次 → hide；
#      · invest[32][58] 贝莱德看涨美股 / 看多美债 → 资管机构观点线基线已有大摩、摩根大通 → hide。
#
# ★ 保留 4 条 business（按重要性）：
#   [32] AWS re:Invent 2026：Agent 是云计算新一代超级用户
#   [30] 华强北 B300 整机 2400 万 + DeepSeek 摊开国产推理算力经济账
#   [6]  乐清 1940 亿家底：低压电气份额 65% 但利润几乎不增
#   [19] 影眸 Hyper3D：AI 接管 3D 减面与自动绑骨
#
# ★ 保留 7 条 invest（按重要性）：
#   [14] OpenAI 谈 SB Energy 部署约 300 兆瓦自研芯片
#   [17] 野村 App 流量追踪：字节 42.8% / 腾讯 28.3%
#   [36] 日元跌破 160，创 7 月新低，干预警报再响
#   [30] 广电总局微短剧八项强监管
#   [12] 京东个人智能体 JoyAI 邀请制公测
#   [50] 美国 10 月 JOLTS 职位空缺 774 万创两年多新高
#   [55] 欧元区 11 月通胀回落至 3.7%，五个月来首降
BUSINESS_KEEP = [
    (32, "CEO称Agent是云计算新一代超级用户，突发流量下百G带宽实例数是通用集群三倍"),
    (30, "8卡B300整机报价2400万，昇腾每卡每小时折算收入117.9元、约为对照竞品37%"),
    (6, "低压电气占全国份额65%以上，但规上利润总额只涨1.1%、剔除投资仍是负的"),
    (19, "影眸推出低模生成与自动绑骨，200万面机甲几十秒重拓扑到8000面"),
]

INVEST_KEEP = [
    (14, "自研芯片代号Jalapeno，建设贷利率谈在十几个百分点高位，远超投资级基准"),
    (17, "Top50应用时长份额字节42.8%、腾讯降至28.3%，抖音团购日活首次环比下滑"),
    (36, "盘中最大跌幅0.8%至160.90，上次同水平是7月下旬，日美曾联手干预"),
    (30, "广电总局部署八项举措，年底前全量取消看剧送现金，今年已下线19.5万部次"),
    (12, "定位能办事的AI分身，代下单需用户确认购买，安卓版已上架、iOS在审"),
    (50, "职位空缺774万个创2024年5月新高，裁员人数降至两年多最低，离职率回落至2.1%"),
    (55, "核心通胀降至2.4%回到冲突前水平，但决策者仍警惕能源成本向物价传导"),
]

OUTFIT = (
    "上海当前多云20.3℃，体感21℃，白天最高23.8℃、清晨最低15.5℃，昼夜差8℃；"
    "降水概率14%，白天有零星小毛毛雨，湿度73%偏闷。中午穿真丝或府绸衬衫就够，"
    "薄羊毛混纺开衫留给早晚叠穿；脚下选透气皮面，淋雨也不打滑，伞记得带，"
    "别捂一身纯棉厚卫衣出汗。"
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
    # 本轮 business 池 34 条：改标题重发的老稿 1 + 开头事件撞车 1 + 簇饱和/同事件 8
    # + 厂商供稿与综述 8 + 软文评测 8 → 4 条合格新稿
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池 59 条（12:00 班已吃掉 6 条 + 改标题重发 8 条）→ 7 条合格新稿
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
