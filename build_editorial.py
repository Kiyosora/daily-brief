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
# 2026-12-03 06:00 班（06 点班：只生成 + 验收 + 推仓库 + 归档，不部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 29 班 / 334 条去重「已展示」标题。
# 本轮做了三轮查重：标题精确比对 + 专有名词/事件要素回基线全文扫 + 事件簇计数。
#
# 本轮数据：hot 5×12=60；business 池 34 / invest 池 57 / stale 2；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 双源回填 7 项；
#   weather 上海 当前阴 16.2℃、体感 16.2℃、湿度 86%、白天最高 20.3℃ / 清晨最低 13.3℃、
#   降水概率 7%。C3.ai 一条是 06:00 刚出的新稿，是本轮 invest 池最靠前的一条。
#
# ★ 本轮查重与筛选结果（被基线挡下的硬撞车，均为近两班已展示）：
#   · business[10] 蔚来投资长鑫多赚 8.4 亿、business[16] 九识世界模型上车、
#     business[19] 怪兽闪身步、business[1] Amazon Ergo → 基线 EXACT 命中；
#   · invest[43] 京东 JoyAI、invest[45] OpenAI 300 兆瓦自研芯片、
#     invest[48] 野村流量追踪、invest[51] Credo 财报、invest[54] 携程 Q3、
#     invest[52] 美联储降息期权、invest[56] 高盛 SpaceX 芯片债 → 均在 12-02 班已上。
#   · 事件簇撞车：i1 白宫加密声明（密码学线基线 4 次）、i2 欧央行 Kocher（欧元区通胀稿 12-02 已上）、
#     i5 俄柴油油轮（欧洲柴油储备稿 11-23 已上）、i6 谷歌 170 亿数据中心（数据中心线 4 次）、
#     i12 特斯拉 SpaceX 合并 Terafab（"马斯克帝国"合并稿 11-30 已上）、
#     i17 美国 ADP 就业（JOLTS 职位空缺稿 12-02 已上）、i19 司法部传票 + i9 英伟达 SOC 联盟
#     （英伟达/黄仁勋簇基线 10+ 次）、i11 黄仁勋听证行情稿、i21 2027 GDP 预测（机构观点线 9 次）、
#     i22 对冲基金仓位（AI 交易仓位线 3 次）、i25 具身智能挖机（具身簇 10+ 次）、
#     i37 沐曦国产 GPU（国产算力线 6 次）、i46 Elad Gil、i47 彭博衰退框架。
#   · 同事件跨源重复：i42 ChatGPT 四周年（business[0] AI 四周年综述）→ 一并 hide。
#   · 软文/评测/行情稿：b2 小艺、b7 MEET2027 报名、b8 钥匙扣、b14 骁龙年赛、b17 保时捷、
#     b26 影石评测、b29 LibTV、b31 后 AI 时代、b33 逐际动力、b4 OmAI 厂商供稿、
#     b5 密码学指南、b12 顶豪妻子、b24 茅台张雪、b30 合生汇餐饮、b3 通用电梯并购（并购簇 8 次）、
#     b9 刘强东不下牌桌（京东簇 12-02-18 已上 JoyAI）、b21 的近邻 b11/b25 阶跃、b27 黄仁勋女婿、
#     b28 百度 0.5B、b13 英伟达 GTC、b15 蔚来李斌夫妇、b20/b32 巴菲特簇、b23 早报合集；
#     i20 Qoder 实测、i24 见闻历广告、i26 Meta 299 美元硬件（与 b8 钥匙扣同题）、
#     i29 百亿私募荐股周报、i34 铠侠 NAND 长协（存储定价线第 3 次）、i35 赛力斯销量、
#     i36 宁德换电、i38 汉兰达、i39/i53 行情稿、i41 DeepSeek 昇腾（与上轮 business 同事件）、
#     i40 SpaceX 燃料电池、i44 巴菲特、i45/i47/i48/i49/i50/i55 等。
#
# ★ 保留 4 条 business（按重要性）：
#   [0]  阳光电源：储能溢价退潮，估值锚从「储能确定性」切到「AIDC 兑现节奏」
#   [18] 四年前的 H100 续租价翻倍、B300 租金涨六成，A股算力租赁涨停
#   [6]  TikTok Shop 试水 9.99 美元付费会员，向老客要增长
#   [21] 四家面板厂集体送测阔直板，安卓排期最快明年上半年
#
# ★ 保留 7 条 invest（按重要性）：
#   [0]  C3.ai 二财季收入同比降 29%，撤回全年指引，盘后重挫 16%
#   [10] 欧洲天然气库存降至 64.5%，十年最快消耗，高盛警告气价破 100 欧元
#   [3]  美财政部明年或发万亿美元短债，华尔街警告融资成本上升
#   [13] 福特 2028 年 6 月停德国科隆整车生产，约 2300 个岗位
#   [16] 英国拟扩大 BBC 税，订流媒体不看 BBC 也要年缴 180 英镑
#   [23] 11 月券业罚单密集落地，湘财证券被罚并暂停开户
#   [50] 字节剪映系组织调整，张楠转任内部顾问
BUSINESS_KEEP = [
    (0, "发改委定十五五储能3亿千瓦，前三季全球出货增73%，股价距高点跌逾七成"),
    (18, "H100续租价最高翻倍、B300租金涨六成，次日A股算力租赁近十股涨停"),
    (6, "会员月费9.99美元，上半年美国站GMV增103%，社交购物用户增速首次降至个位数"),
    (21, "华为阔直板5999元起66天破百万，四家面板厂送测后安卓排期最快明年上半年"),
]

INVEST_KEEP = [
    (0, "GAAP净亏损收窄至8411万美元，订阅收入占到总营收95%"),
    (10, "冬季过半库存已降至64.5%，远低于十年均值85.5%，全球LNG供应中断加剧抢货"),
    (3, "美银称短债发行或达万亿美元，融资成本上升将外溢至整个融资市场"),
    (13, "欧洲乘用车亏损超十年，2028年6月停科隆整车生产涉2300岗位"),
    (16, "特许经营权续期压力下，看不看BBC都要缴，Netflix等流媒体在列"),
    (23, "湘财证券经纪违规被罚29万并暂停开户3个月，总裁个人再罚20万"),
    (50, "剪映、CapCut、即梦等并入支颖统管，模型算法改向曾妍汇报"),
]

OUTFIT = (
    "上海现在阴天16.2℃，体感16.2℃，湿度86%湿冷黏人；白天最高20.3℃，清晨最低13.3℃，"
    "昼夜差7℃，一天像过两季。降水概率不到一成，但阴天光色发闷。"
    "中午穿府绸衬衫或薄针织就够，外套备一件防风羊毛混纺挡早晚凉；"
    "下身换厚一点直筒长裤，别一身纯棉厚卫衣焐出汗，鞋选透气的。"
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
