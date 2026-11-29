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
# 2026-11-30 06:00 班（6 点班：只归档，不部署）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 20 班 / 234 条去重「已展示」标题。
# 标题精确比对（含标点/引号归一化）+ 专有名词回基线全文扫 + 事件簇计数，三轮都做。
#
# ★ 本轮查重与筛选结果（13 条 EXACT + 5 条事件簇饱和 + 12 条车展车评 + 7 条软文/综述）：
#   1) EXACT 撞车直接 hide（13 条）：
#      business[7] WorkBuddy / business[12] 德佑 / business[19] Claude扒匿名审稿人 /
#      business[22] A社否认投毒 / business[27] 全球半导体TOP10 / business[30] 千亿房企保壳战 /
#      business[33] 支付宝行动座舱
#      invest[3] 下周重磅日程 / invest[6] 通胀消退美联储12月 / invest[7] 散户净卖出 /
#      invest[8] 美银叙事定价 / invest[10] AI泡沫1998剧本 / invest[11] 黄仁勋GTC撞期
#   2) 同事件 / 同公司同财报：
#      · business[15] 美团Q3三季报 → 基线 11-27-18「外卖大战降温，美团Q3营收同比增长21.6%超预期」→ hide
#      · business[10] AI股神167页内部信 → 基线 11-29-12「AI股神第五封投资者信」同一份文件 → hide
#      · business[24] 黎曼簇解读 → 基线「Lean社区形式化验证」同事件 → hide（与 18:00 班同稿同判）
#      · invest[4] A社否认（见闻版） → 与 business[22] 同事件双源 → hide
#   3) 事件簇饱和（第 3 条起 hide）：
#      · business[3] 字节豆包三人组 → 「腾讯字节 AI 赛马」线基线 1 次 + 本班 WorkBuddy 已展示 → 簇第 3 次 → hide
#      · business[4] Manifold AI 登顶 RoboDojo → 具身模型榜单线基线 3 次
#        （11-23-06 Astra 暴击具身模型 / 11-23-18 RoboChallenge Zero / 11-23-18 自变量 WALL-OSS-1.0）→ 簇第 4 次 → hide
#      · business[6] 具身终局玩家 → 具身簇基线 3 条 + 上一班已 hide → hide
#      · business[13] 诺因智能高交会展稿 → 18:00 班已 hide 同稿（展会稿）+ 具身簇饱和 → hide
#      · business[25] 200亿美元AI自媒体 → Anthropic 簇基线 11 条 → hide
#      · business[32] 国产芯片涨出历史最高 → 三个要素全在基线，仅行情数据是新的 → 综述稿 → hide
#      · business[18] 中美创投年度综述 → Anthropic IPO 段落与基线重复 + 正文 1073 亿/813 亿自相矛盾 → hide
#      · invest[9] 高盛「沃什救市」 → 等美联储叙事线基线 4 次 → hide
#   4) 广州车展成片车评 12 条整批 hide：
#      business[2][5][8][9][11][14][17][20][23][26][29][31]（坦克400 / 长城HEV / 蔚来李斌 /
#      零跑 / 奥迪Q9 / 宝马i3 / 奇瑞QQ3 / 本田冠道 / 启源Q06 / 捷途R700 / 岚图泰山 / 日产NX7）
#   5) 软文 / 教程 / 随笔 / 荐股一律 hide：
#      business[28] 谷歌Tibo教程、business[21] 董明珠随笔、invest[2] 2027见闻历广告
#
# ★ 保留 3 条 business：
#   [0] 芒果台「关系资产」深度稿（钛媒体吴怼怼 4072 字，18:00 班已判「非软文、是真稿」但没排上，
#        基线 0 次 → 本轮首秀）
#   [1] Noam Brown 劝辍学（量子位 11-29 22:27，上一班收集后才发，基线 0 次）
#   [16] 360×北大 TriPlay-RL（量子位 11-29 12:23，ACL'26 长论文，基线 0 次）
#
# ★ 保留 3 条 invest：
#   [0] SAP 源码泄露（11-29 20:38）—— 基线「OpenAI瞄上网络安全」是行业战略稿，本篇是真实入侵事件 → 新事件
#   [1] 韩国救市基金规模翻倍（11-29 19:56）—— 11-23-06 已展示「准备启动稳定基金」，
#        本轮是出资结构落地（10.76 万亿 → 近 20 万亿韩元、五大金融集团各至多 2 万亿），
#        同一政策线第 2 次 + 机制有实质进展 → 可上（对照 11-29 06:00 班 MG 停产公告的放行口径）
#   [5] 野村下调英伟达 Rubin 出货（11-29 18:44）—— 「Rubin 供给链」细分线基线 0 次；
#        SpaceX 算力簇虽饱和（基线 3-4 次），但本文中心是出货下调，点评只写供给侧不写算力
BUSINESS_KEEP = [
    (0, "「关系资产」视角：二十年综艺人物网络难以复制，几个交易日市值增两百多亿"),
    (1, "在No Limit扑克机器人赛上说AI写牌效率已提升十倍，并预言递归自我改进加速"),
    (16, "红队蓝队评估者三角色同训，14B防御模型被攻破率从25.6%降到4.6%"),
]

# invest 保留 3 条：SAP源码泄露 / 韩国救市基金翻倍 / 野村下调Rubin出货
#
# ⚠️ 本轮 invest 池 12 条只剩 3 条过得了「基线未出现过 + 非软文 + 非荐股 + 非车展车稿
# + 细分叙事线未饱和」五道闸：6 条 EXACT + A社否认同事件双源 + 见闻历广告 + 高盛沃什。
# 按既定口径下限放宽到 3，宁可 6 条点评，也不为凑数塞荐股 / 车评 / 情绪随笔。
INVEST_KEEP = [
    (0, "员工凭证被盗致GitHub源码被复制篡改，SAP称暂无客户业务数据被访问证据"),
    (1, "五大金融集团出资上限各2万亿韩元，基金承诺资本10.76万亿增至近20万亿"),
    (5, "Rubin今年出货预测下调19%至163万颗，零部件问题令部分机架推迟至2027年初交付"),
]

OUTFIT = (
    "上海今天放晴，清晨9.2℃、体感只有7.1℃，午后最高爬到21.3℃，昼夜温差12℃，湿度84%。"
    "早上出门挑一件薄羽绒或厚针织开衫当外层，到午后换成单件长袖衬衫就够；"
    "全天无雨，晴头晒在身上发暖，防晒衣可以脱下来搭在臂弯，质地选透气棉麻更松快。"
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
    # 本轮 business 池 34 条：13 条 EXACT + 12 条车展车评 + 7 条事件簇饱和/综述/软文
    # + 1 条同公司同财报 → 只剩 3 条合格新稿，按既定口径把下限放宽到 3（同 invest 先例）
    assert 3 <= len(order["business"]) <= 6, f"business 保留 {len(order['business'])} 条，超出 3-6"
    # 本轮 invest 池合格新稿只有 4 条 → 放宽下限（见 INVEST_KEEP 上方说明）
    # 本轮 invest 池合格新稿只有 3 条 → 放宽下限（理由见 INVEST_KEEP 上方）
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
