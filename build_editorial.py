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
# 2026-12-04 06:00 班（06 点班：只生成 + 验收 + 推仓库 + 归档，不部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 30 班 / 345 条去重「已展示」标题。
# ★ 12-03 的 12 点班与 18 点班均未运行（资料空间里没有那两班的归档，站点节点也停在
#   12-02 18:00 那版），所以基线就是最新状态，不用补并集。
#
# 本轮数据：hot 5x12=60；business 池 34 / invest 池 55 / stale 2；
#   eastmoney 行情源本轮被切（Empty reply），backfill_market.py 腾讯+新浪双源回填 7 项；
#   weather 上海 当前晴 13.2℃、体感 12.8℃、湿度 95%、白天小毛毛雨、
#   最高 20.9℃ / 最低 13.1℃、降水概率 8%。
#
# ★ 本轮查重与筛选结果（被基线挡下的硬撞车）：
#   · invest[47] 亚马逊云技术大会要点、business[25] 亚马逊首个开源模型 Amazon Ergo
#     -> 12-02-18 已上「Agent抢了模型和芯片的风头：亚马逊云科技在re:Invent 2026全栈重构」
#        与「亚马逊加码AI模型与芯片布局：推出开放权重模型Ergo」→ 一并 hide。
#   · business[6] 20年后亚马逊云科技为什么要重做云计算 -> 同一场 re:Invent 2026 → hide。
#   · invest[2] CoreWeave 下调 43 亿美元贷款成本 -> 12-01-06 已上「CoreWeave启动43亿美元
#     芯片贷款发行，以Meta合同作支撑降低融资成本」→ 同一笔贷款 → hide。
#   · invest[26] 欧央行12月加息25基点 -> 12-02-18 已上欧元区通胀稿（欧洲央行仍可能加息）
#     + 欧央行会议纪要 + 新掌门 → 欧元区政策线第 4 次 → hide。
#   · invest[8] 日元跌破160 -> 12-02-18 已上「日元跌破160关口、创7月以来新低」→ hide。
#   · invest[19] AI短剧收紧 -> 12-02-18 已上「剑指流量至上！微短剧迎来强监管」→ hide。
#   · invest[28]/[34]/[50] 美光capex / 闪迪NAND / 高盛存储多空 -> 存储定价线基线已 6 次
#     （高盛下修2028存储价格、闪迪交流会、三星长约）→ hide。
#   · invest[36]/[18]/[52]/[49] 法兴杀估值 / 花旗2027展望 / 贝莱德展望 / 美股类比2018
#     -> 机构观点线基线 9 次 → hide。
#   · invest[5]/[7]/[13] 黄仁勋听证两条 + Majestic -> 英伟达簇 17 次；Majestic 走内存路线
#     自成一派，与「挑战英伟达」标题撞车但正文是 LPDDR 新路线 → 保留。
#   · invest[3]/[20]/[44] SpaceX合并/估值195倍 -> 11-30 已上「马斯克帝国」合并稿 → hide。
#   · invest[6] Nscale IPO推迟、invest[17] DeepSeek 风险政策、invest[29] ChatGPT四周年
#     -> Anthropic/DeepSeek/OpenAI 三条线基线各 11~18 次 → hide。
#   · 事件簇跨源重复：invest[1] RSA-2048未失守 / invest[12] 加密恐慌横扫 / invest[31] 币圈
#     屠杀 / invest[14] Quantum X / invest[38] 马斯克回应 / business[31] 密码学指南
#     -> 与 business[14]、invest[9] 属同一事件簇（AI 密码学恐慌）→ 只留 2 条，
#        分别是「八大巨头联合呼吁迁移」与「比特币单日暴跌14%」两个角度。
#   · 软文/评测/通稿：b4 OmAI、b22 元点科技 Matrix OS、b10 太初元碁、b16 成都名单、
#     b19 影视飓风、b26/b29/b31/b33、b2 小艺、b32 基金周报、b23 早报合集、b9 芒果（留）、
#     b11 奔驰智能系统、b4 魏牌预订、b26 影石、b29 LibTV、b3 新里程并购、b24 顶豪妻子、
#     b17 保时捷、b7 MEET2027 报名、b21 的近邻、b27 黄仁勋女婿、b28 百度0.5B、
#     b8 钥匙扣、b12 字节AI办公、b25 阶跃、b30 合生汇、b29 字节放不下硬件（同 PICO 事件）。
#   · i32 2027见闻历广告、i10 NAND基本面、i19 AI短剧、i39 网络安全新场景、i44 巴菲特
#     87%超额收益、i33 绝味并购、b16 挪瓦咖啡、b30 上海国资投资人、b25 苹果年度App。
#
# ★ 保留 6 条 business（按重要性）：
#   [5]  MiniMax M4：3 万亿参数、几周后开源，推理效率追平千亿级开源模型
#   [14] 八大巨头联合呼吁把密码体系迁移到 NIST 后量子标准
#   [21] OceanBase 超 40 亿 A1 轮，恒生电子入局，估值望超 240 亿
#   [0]  旗滨集团 14.27 亿定增，主业亏损仍逆势上高端玻璃基板
#   [7]  上海创智学院学生半年训出 2660 亿参数开源基模
#   [23] PICO Space Pro 发布，15999 元起对标 Vision Pro
#
# ★ 保留 8 条 invest（按重要性）：
#   [9]  比特币暴跌 14%，恐慌指数创 FTX 崩盘以来最高
#   [13] Majestic 拿超 6 亿美元 AI 服务器订单，用 LPDDR 绕开 HBM
#   [0]  美股回购创纪录，但资本开支已占企业现金使用四成
#   [30] 美债回购 758 亿抢 60 亿额度，92% 申报被退回
#   [53] 中国 11 月 RatingDog 服务业 PMI 升至 51.4
#   [11] 美国 11 月 ISM 服务业 55.8，创九个月最快增速
#   [4]  Meta 被欧盟初步指控未打击诈骗广告，最高罚全球营收 6%
#   [25] 亚马逊向蓝色起源加购 120 次发射，瞄准 7000 颗卫星网络
BUSINESS_KEEP = [
    (5, "推理效率追平千亿级开源模型，价格卷到Flash档位，几周后开源"),
    (14, "亚马逊、苹果、谷歌等八家联合声明，要求尽快迁移到后量子密码标准"),
    (21, "恒生电子参与A1轮，20多家机构入场，投后估值望超240亿元创行业纪录"),
    (0, "主业亏损7.51亿仍逆势定增，6.36亿投UTG与射频玻璃基板产线"),
    (7, "学生团队半年训出2660亿参数基模，支持百万Token上下文即将开源"),
    (23, "沉寂两年后回归，264克分体式设计，双目4K Micro-OLED首销13499元"),
]

INVEST_KEEP = [
    (9, "后量子密码恐慌引发抛售，恐慌指数创FTX崩盘以来最高，交易员看4万"),
    (13, "避开HBM改用LPDDR做推理服务器，2027下半年交付，挑战英伟达路线"),
    (0, "标普500回购创新高，11月资本开支占企业现金四成，占比自2021年首次反转"),
    (30, "财政部60亿买回额度收到758亿申报，92%被退回，为年末融资压力敲警"),
    (53, "11月升至51.4，新业务增速放缓至四个月低点，就业四个月来首降"),
    (11, "指数升至55.8创九个月高位，新订单增近五年最快，投入成本压力缓和"),
    (4, "欧盟初步调查认定其未打击诈骗广告，若违规最高罚全球营收6%"),
    (25, "追加120次New Glenn发射订单，可部署5000余颗Leo卫星，首批2029年"),
]

OUTFIT = (
    "上海清晨13.2℃，体感12.8℃，湿度95%，空气像没拧干。当前晴，但白天转小毛毛雨，"
    "最高20.9℃、最低13.1℃，昼夜差近8℃，降水概率8%。"
    "洋葱式叠穿：内层薄棉T或丝质打底，中层针织开衫，外层防风防泼水薄壳；"
    "下身直筒长裤配一双防滑短靴，地面湿滑别穿平底。"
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
