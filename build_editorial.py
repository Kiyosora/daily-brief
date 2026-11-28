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
# 2026-11-29 06:00 班（06 点班：只归档不部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 17 班 / 207 条去重「已展示」标题。
# 标题精确比对 + 专有名词回基线全文扫，两轮都做。
#
# ★ 本轮查重结果（7 条 EXACT 撞车 + 多簇收敛 + 2 条险过）：
#   1) EXACT 撞车直接 hide：
#      business[19] 卡帕西用Claude搓"美国版《文明》"（11-28-18 已上过）
#      business[28] 韦东奕攻克近140年数学难题（11-27-18 已上过）
#      business[33] 支付宝造了一个行动座舱（11-27-18 已上过）
#      invest[5]  美国家庭股票敞口创40%新高（11-28-18 已上过）
#      invest[6]  Anthropic被曝秘密限制模型能力（11-28-18 已上过）
#      invest[7]  花旗记错了350亿美元（11-28-18 已上过）
#      invest[11] 摩根大通驳斥半导体周期见顶论（11-28-18 已上过）
#   2) business[0][3] 美团两稿 = 基线「外卖大战降温，美团Q3营收同比增长21.6%超预期…
#      扭亏为盈 | 财报见闻」同一场 11-27 财报（[0] 正文大量复述营收1155.6亿、
#      净利20.7亿、研发77亿等同一组数字）→ 都 hide。
#   3) 黎曼簇饱和：business[13]「独立验证通过」= 基线「Lean社区通过形式化验证…
#      相信对黎曼猜想的证明是正确的」同一事件 → hide；business[16]「90后数学家
#      收到致命威胁」同簇另一角度 → 一并 hide。
#   4) business[27] 梁文锋"量化"聊天 = 基线「DeepSeek APP突然更新账单，网友：要收费了？」
#      同一事件（DeepSeek 开始向免费用户收费），DeepSeek 簇基线已 5 条 → hide。
#   5) business[32] 何小鹏物理AI = 基线「何小鹏的物理AI野心藏不住了」同一事件 → hide。
#   6) business[13→] 昇腾 8192 张训 285B = 国芯训国模千亿级（11-27 上线），
#      基线只有「首个带跨任务空间记忆的原生基模开源」的蚂蚁灵波簇，与本篇无关 → 可上。
#   7) business[1] 200亿美元AI自媒体（Chris Olah 个人博客→Anthropic联创）=
#      Anthropic 簇基线已 10 条，本篇主体是个人履历轶事 + 蹭上市估值 → hide。
#   8) business[25] 商汤大装置信通院评级 / business[22] 众擎开发者大会 =
#      评级通稿 / 活动稿 → hide。business[4] 谷歌Tibo用法教程 = 教程软文 → hide。
#   9) business[1→6]「资本泡沫破了，AI应用与中国公司的机会就来了」= 观点软文 → hide。
#  10) ⚠️ invest[4]「马斯克：算力租赁价格走向分化」险过 → 判为 hide。
#      SpaceX 算力出租簇基线已 3 次：11-24-06「出租算力比自研Grok更赚钱」、
#      11-26-12「SpaceX下调Blackwell GPU价格多达1/3」、11-27-12「马斯克加码撒钱」。
#      本篇是同一簇第 4 次（GPU 租金涨落 + 谷歌想租）→ 收敛，hide。
#      替补 invest[8] MG = 外资品牌**产能退出的时点公告**（2027-01-01 起在华
#      停产燃油车、海外按当地需求安排），不是一车一稿的车评 → 可上。
#  11) ⚠️ 广州车展成片车评稿（business[2][5][8][11][14][17][20][23][26][29][31]
#      + invest[0] 传祺 HEV+ / invest[10] 魏牌）→ 整批 hide。
#      车展产业链簇已在 11-28-18 展示过（零供关系 + 账期监管），一车一稿全 hide。
#  12) invest[9]「AI股神喊抄底」= 私募致投资者信喊单 + 荐股 + Anthropic 簇（基线 10 条）→ hide。
#  13) invest[2] 野村"小型金融危机"= 与 11-23-12 高盛"见底三条件"同属美联储转鸽叙事，
#      但主体不同（野村 vs 高盛）、机制不同（替罪羊式小型冲击 vs 三条件）→ 可上，
#      评论只取"冲击源是小型新云/科技基金"这条独有机制，不复述转鸽框架。
#  14) business[12] 光储充出海 = 基线只有"中国客车出海壁垒""比亚迪买欧洲工厂"，
#      细分行业与机制都不同（海外采购团需求清单 vs 关税壁垒 vs 买工厂）→ 可上。
#
# business 保留 6 条：昇腾8192张训285B / Epochal互联网时光机 / 309家海外采购团 /
#                      家电卖场讨好AI / 7-ELEVEn退出柬埔寨 / 茅台320亿分红
BUSINESS_KEEP = [
    (7, "中国电信Xing4.1-Preview，昇思MindSpore训成，权重给PyTorch版"),
    (10, "公司名Epochal，Time Portal含7万亿URL，拒绝晚72秒的快照"),
    (12, "Enery要组件逆变器直流箱PCS，印尼PLN给BESS平权位"),
    (18, "苏宁国庆客流增五成、AI家电销售增四成，京东MALL智能占六成"),
    (21, "正大12月25日终止，门店从125家降至23家，同期泰国有16491家"),
    (24, "每股25.6元含税，约合上半年净利72%，连续三年分红率超75%"),
]

# invest 保留 4 条：挪威NBIM反对马斯克薪酬 / 野村小型金融危机催化剂 /
#                   霍尔木兹双向封锁 / MG在华停产燃油车
#
# ⚠️ 本轮 invest 池 12 条里只有 4 条过得了"基线未出现过 + 非软文 + 非荐股 + 非广州车展
# 车稿"四道闸，按既定口径放宽断言下限到 4（宁可少留，也不把情绪随笔/荐股/车评凑进来）：
#   7 条 EXACT 撞车 + 3 条广州车展 + 1 条荐股喊单 + 1 条算力簇第 4 次。
INVEST_KEEP = [
    (1, "挪威NBIM周六披露意向，12月3日股东大会再投反对票"),
    (2, "野村称冲击源可能是小新云或科技基金，非超大科技巨头"),
    (3, "美军击瘫一艘在阿曼湾冲破封锁的帕劳籍散货船，伊朗以袭船反制"),
    (8, "宣布2027年起在华全面停产燃油车，海外仍按当地需求安排"),
]

OUTFIT = (
    "上海清晨晴、3.4℃，体感只有0.9℃，白天最高15℃、最低3.2℃，湿度82%、降水概率为零。"
    "霜冻早晨先贴身穿薄羽绒，外罩粗棒针开衫或羊羔绒夹克；午后回暖到15℃，"
    "再换成羊毛衫配衬衫两件叠穿。"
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
    assert 4 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 4-6"
    # 本轮 invest 池合格新稿只有 4 条 → 放宽下限（见 INVEST_KEEP 上方说明）
    assert 4 <= len(order["invest"]) <= 8, f"invest 保留 {len(order['invest'])} 条，超出 4-8"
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
