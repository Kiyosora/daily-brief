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
# 2026-11-30 12:00 班（12 点班：只归档，不部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 21 班 / 240 条去重「已展示」标题。
# 标题精确比对（含标点/引号归一化）+ 专有名词回基线全文扫 + 事件簇计数，三轮都做。
#
# ⚠️ 本班先修了一个真问题：**华尔街见闻直连 RSS 整段超时 → invest 候选池 0 条**。
#   已在 collect.py 加 fetch_via_rss2json 兜底（直连失败自动走 rss2json 代理，
#   与浏览器端实时层同源），本班 invest 池恢复 12 条。collect.py 已改，必须推回仓库。
#
# ★ 本轮查重与筛选结果（5 条 EXACT + 5 条同事件 + 13 条车展车评 + 6 条软文/综述/广告）：
#   1) EXACT 撞车直接 hide（5 条）：
#      business[4] o1之父劝辍学（11-30-06 已展示） / business[10] 腾讯AI赛马WorkBuddy（11-29-18）/
#      business[19] 360×北大安全训练（11-30-06）/ business[22] Claude扒匿名审稿人（11-29-18）/
#      business[25] A社否认投毒研究（11-29-18）
#      invest[10] SAP源码泄露（11-30-06 已展示）
#   2) 同事件 / 同一份文件 / 同公司同上市进程：
#      · business[3] DeepSeek成本账单 → 基线 11-28-18「DeepSeek APP突然更新账单」同一功能 → hide
#      · business[12] 红果下一块屏 → 基线 11-28-06「用电视看短剧，红果开抢下一块屏？」→ hide
#      · business[13] AI股神167页内部信 → 基线「AI股神第五封投资者信」是同一份文件 → hide
#        （连着两班在池里被 hide，本轮才查出来它其实 11 月更早就展示过 → 关键词回基线全文搜救了这条）
#      · business[28] 200亿美元AI自媒体 → Anthropic 簇基线已多条 + 同公司同上市进程 → hide
#      · business[18] DeepSeek限流后梦女 → DeepSeek C端线基线已 2 次（账单+限额）→ 簇第 3 次 → hide
#      · invest[2] 摩根大通2027全球展望 → 基线 11-26-18「摩根大通展望2027年A股」是同一份 96 页报告 → hide
#      · invest[4] + invest[11] 韩国稳定基金翻倍 → 11-30-06 班已展示（今天早上那班！）→ 一并 hide
#   3) 事件簇饱和 / 综述稿：
#      · business[0] 物理AI落地拷问 / business[6] 车企造机器人鸿沟 → 均为趋势综述/深度推演，
#        物理AI 线基线已 2 次、机器人线已 9 次 → 综述稿 hide
#      · business[7] Manifold AI 登顶 RoboDojo → 具身模型榜单线基线 3 次 → 簇第 4 次 → hide
#      · business[16] 诺因智能三折叠 → 具身/机器人线基线 9 次，饱和 → hide
#      · business[30] 临洮小草种成金疙瘩 → 县域产业宣传稿（钛媒体「区县那点事」）→ hide
#      · business[1] 嬴彻自动驾驶卡车 → 数据够硬但整篇是单家公司的里程宣传，
#        且物理AI 线基线已 2 次 → 本轮让位给同样硬且基线 0 次的航天具身线 → hide
#      · invest[1] A股早盘稿 → 早盘线基线已 3 次（簇第 4 次）+ 与行情 chip 数据重复 → hide
#   4) 广州车展成片车评 13 条整批 hide：
#      business[2]早报/[5]坦克400/[8]长城HEV/[11]蔚来李斌/[14]奥迪Q9/[17]早报/[20]宝马i3/
#      [23]奇瑞QQ3/[26]本田冠道/[29]启源Q06/[31]捷途R700/[33]岚图泰山（另 [12][15][16][21][24]
#      非车展，见下）
#   5) 软文 / 广告 / 随笔 一律 hide：
#      business[28] 200亿美元AI自媒体、business[30] 临洮产业稿、
#      invest[6] 2027见闻历企业定制广告、invest[9] 华尔街见闻早餐FM
#
# ★ 保留 6 条 business（按重要性）：
#   [27] ChatGPT广告年化10亿 + 字节紧急澄清（11-26 事件今天发酵；ChatGPT/三人行/Aleph/巨量引擎
#        在基线 0 次；与基线「谷歌广告放缓」不是同一条线）
#   [21] 中国神华换帅 + 67.44 亿港元配售（A 股公司硬动作，数字全）
#   [9]  能建阿布扎比 16.87 亿美元 EPC vs 哈萨克斯坦萨乌兰持股 70%（机制解释型硬稿）
#   [15] 欧洲自动驾驶订阅时代（德国首个含城市道路的 L2 获批 + 硬件二次收费争议）
#   [24] 人形机器人与太空的十五年（Teledroid 进 ISS；航天线基线 0 次，知识增量高）
#   [32] 2026 羽绒服哑铃型市场（双11 1.68 万亿 + 价位带数据，且与今日天气联动）
#
# ★ 保留 5 条 invest（按重要性）：
#   [8] 特斯拉与 SpaceX 接近全股票合并（约 3.4 万亿美元，史上最大并购；基线 0 次）
#   [5] 中国 11 月官方制造业 PMI 49.4（今日发布硬数据；基线只有美国 PMI）
#   [7] AI 或已攻破 RSA 密码学基石（黑天鹅警告 + 马斯克称"有所耳闻"，未经证实）
#   [0] 高盛：AI 焦虑"冻结"美国劳动力市场（劳动力线基线 0 次）
#   [3] 谷歌 DeepMind 新帅 Kavukcuoglu（AGI 北极星表态；基线谷歌仅 1 次且是广告）
BUSINESS_KEEP = [
    (27, "字节称三人行合作仅常规代理；OpenAI广告年化10亿，Aleph独家44个市场"),
    (21, "张长岩补上20个月空缺；38.10港元配售募67.44亿港元，九成用于还境内债务"),
    (9, "哈萨克斯坦项目持股70%押25年售电，阿布扎比2.6GW燃气站仅做16.87亿美元EPC"),
    (15, "德国放行首个含城市道路的L2；奔驰硬件装车却要二次付费，宝马2023年已叫停"),
    (24, "俄制人形机器人随货运飞船抵达ISS；2011年Robonaut 2上天却未走出空间站"),
    (32, "双11羽绒成交1.68万亿增8.2%，401-600元档占35.7%，千元价格带持续承压"),
]

# invest 保留 5 条：SpaceX特斯拉合并 / 中国PMI / AI破RSA / 高盛劳动力 / DeepMind新帅
#
# ⚠️ 本轮 invest 池 12 条里 7 条过不了闸：2 条 EXACT + 2 条韩国救市基金（今天早上那班已上）
# + 1 条摩根大通同一份报告 + 1 条 A 股早盘稿（早盘线基线 3 次 + 与行情 chip 重复）
# + 1 条见闻历广告 + 1 条早餐 FM。剩 5 条合格新稿，按 5-8 区间下限保留，不再放宽也不凑数。
INVEST_KEEP = [
    (8, "全股票合并约3.4万亿美元，双方已聘高盛等投行，核心争议在换股比例与股东溢价"),
    (5, "高技术制造业PMI 50.9、连续22个月扩张，综合产出指数回到50，出厂价46.3"),
    (7, "数学家警告OpenAI或已能多项式时间破RSA，马斯克称听到2048位破解传言"),
    (0, "高盛研究：AI采用率越高的行业人员流动降幅越大，工资涨幅被不安全感压住"),
    (3, "Kavukcuoglu称前沿是零号优先级、AGI为北极星；Hassabis已于8月卸任"),
]

OUTFIT = (
    "上海今天晴，现在19.7℃、午后最高21.1℃，早晚却只有9.1℃，昼夜差12℃；"
    "降水概率为零、湿度48%不黏腻。中午阳光足，短袖配一件薄防晒衫就够；"
    "早晚转凉，选可脱卸的薄羽绒或软壳外套叠穿，棉质打底加防风外层，比厚大衣轻省得多。"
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
    # 本轮 business 池 34 条：5 条 EXACT + 5 条同事件/同文件 + 13 条车展车评
    # + 4 条综述/簇饱和 + 2 条软文/宣传稿 → 6 条合格新稿（在 4-6 常规区间内，无需放宽）
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池 12 条：2 条 EXACT + 2 条韩国救市基金（06:00 班已上）+ 1 条摩根大通同一份报告
    # + 1 条 A 股早盘稿 + 1 条见闻历广告 + 1 条早餐 FM → 5 条合格新稿（在 5-8 常规区间内）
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
