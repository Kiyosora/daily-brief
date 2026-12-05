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
# 2026-12-05 12:00 班（12 点班：只生成 + 验收 + 推仓库 + 归档，不部署站点）。
#
# 跨班查重基线：仓库 baseline_titles.json 已固化 34 班 / 400 条去重「已展示」标题
# （最新一批 = 2026-12-05 06:00 班）。
#
# 本轮数据：hot 5x12=60；business 池 34 / invest 池 60 / stale 4；
#   eastmoney 行情源本轮被切（Remote end closed connection），backfill_market.py
#   腾讯+新浪双源回填 7 项（恒生指数仅腾讯单源）；
#   weather 上海 25.1℃、小毛毛雨（白天小毛毛雨）、体感 25.8℃、湿度 65%、
#   最高 25.7℃ / 最低 17.5℃、降水概率 55%。
#
# ★ 本轮查重与筛选结果：
#   · ★EXACT 直接撞基线 14 条：business[1] Grok Build / [9] 携程 / [12] 特斯拉FSD /
#     [15] 剑桥科技 / [23] MiniMax M4 / [27] 电解质水 / [30] 阿里公寓 /
#     [31] 八大巨头呼吁；
#     invest[18] 甲骨文 / [19] 欧盟调查智能体 / [21] 密歇根信心 / [22] 非农 /
#     [28] 23小时交易 / [31] 法国核电 / [37] 英伟达担保贷款 / [39] OpenAI基金会 /
#     [42] 铠侠 / [44] 小包税 / [45] 火山引擎 / [50] OpenAI 500亿 / [54] Cognition /
#     [55] Anthropic纳指 / [56] 两党万亿基建 / [57] 德银 / [58] 高盛黄金 / [59] 维密
#     → 全部 hide。
#   · 🔴 **business 池见底**（12-03 班记录的信号本轮再次坐实）：34 条里真正
#     「非厂商稿 + 新事件 + 未在基线」的只有钛媒体那 4 条（[0] 比特币热度 /
#     [3] 李飞飞 / [18] 雪榕生物 / [32] 山姆奶茶）→ 本班 business 取满 4 条下限。
#     爱范儿 12 条全部带「欢迎关注爱范儿官方微信公众号」水印 → 推广稿全 hide；
#     量子位 10 条全是厂商通稿/会议/榜单（[10] 面壁=博鳌论坛、[13] 开源中国=通稿、
#     [19] 破壳=创业宣传、[22] 腾讯自家媒体写自家成果）→ 全 hide。
#   · 🔴 **加密线本班「破冰」**：12-04-06 班上的是「八大巨头呼吁升级密码体系 +
#     比特币暴跌14%」，其后三班全 hide。本班不再讲「呼吁/迁移/币价」这套机制
#     （business[31] ★EXACT、invest[17] 高盛网安税、invest[4]/[9]/[26]/[27]/[41]
#     纯币价与机构解读全 hide），只取三个**下游新机制**：
#     business[0] 叙事热度（搜索量只剩高峰四分之一）/ invest[0] 盖茨本人罕见
#     严厉警告 / invest[1] 网安股单周涨超 18% 创历史新高。
#     → 三个对象（情绪/人物/产业结果）互不重叠，且都与 12-04-06 那两条不重复。
#   · 🔴 **英伟达簇 19 次仍留 1 条**：invest[5] 是「推迟提交 10-Q + 首次承认内控
#     存在重大缺陷 + 董事会调查出口管制合规」——事件类型=信息披露/治理合规，
#     与簇内既有的股价、财报数字、听证、担保贷款都不同，按「公司 × 事件类型 ×
#     机制」三层拆属新机制 → 保留；同簇的特朗普挺黄仁勋[14]/[15]、行情综述[10]、
#     ★EXACT 担保贷款[37] 全 hide。
#   · 非农簇全灭：invest[6] Yardeni 放弃 50bp / [20] 新美联储通讯社 / [29] 12月加息
#     定价 / [51] 今夜非农悬念，均与基线已上的「11月非农 -6000 人」同一事件 → hide。
#   · OpenAI 簇 17 次：invest[7]「上市前夕放弃拉新」与基线已上的「11月年化收入
#     500 亿少 20%」同一事件 → hide。
#   · 韩国/印度股市线（[12] [16] [43]）、A股行情综述（[40]）、美股 AI 交易综述
#     （[47] [53]）、机构观点线（[13] 城堡证券 / [33] 美银铜价 / [34] Citadel /
#     [36] 摩根大通）、大宗商品线 → hide。
#   · 软文/合集/广告/会议/盘点/评论：business[2] 中国电信 Agent / [7] SuperLink /
#     [16] AICon / [14] [20] 盘点 / [8] [17] 早报合集 / [21] 出海参考 /
#     [24] 消研所周报 / [25] Claude希尔伯特（上上班已 hide 同稿）/ [26] 微信适配 /
#     [29] 奔驰 / [6] 字节女将（上上班已 hide 同事件）/ [4] [33] 豆包同事 /
#     [11] [5] 爱范儿水印稿 / [28] 顶级黑客认输；
#     invest[3] 见闻历广告 / [8] 早餐FM / [11] WHO大麻 / [23] 赵长江 /
#     [24] 车载AI券商 / [25] FSD V14 / [35] 黑五AI顾客 / [38] 小鹏机器人 /
#     [48] 小红书门诊 / [52] 国泰海通 / [46] 财通证券 → 除外，见下。
#   · 弱信号 hide：invest[32] 米哈游星布谷地 → 保留（基线 0 命中、全球公测 +
#     Switch 2 计划 + 从战斗养成转向社交建造，是产品线转折不是公告）；
#     invest[46] 财通证券 → 保留（基线 0 命中，39.8 亿注册资本对应股权、
#     持股 21.79% 成地方 AMC 第二大股东，尚待 12/17 股东会表决，机制新）。
#
# ★ 保留 4 条 business（按重要性）：
#   [3]  李飞飞再泼冷水：只靠大语言模型永远造不出真正的机器人，空间智能才是钥匙
#   [18] 雪榕生物 4500 万跨界增资，标的成立刚满月，董事会 3:2 投票撕开内部分歧
#   [32] 山姆忙着卖 9.9 元的奶茶，奶茶品牌反向做零售
#   [0]  比特币跌到两年最低，谷歌搜索热度只剩 2 月高峰的四分之一
#
# ★ 保留 6 条 invest（按重要性）：
#   [5]  英伟达推迟提交 10-Q，首次承认内控存在重大缺陷，董事会调查出口管制合规
#   [0]  比尔·盖茨罕见严厉警告：未来几年恐怕每周都有重大网络攻击
#   [1]  美国网安股单周涨超 18% 创历史新高，量子概念股涨 24%
#   [2]  英国富时 100 突破 11000 点创历史新高，资金涌向旧经济避险
#   [46] 财通证券以股东身份入局地方 AMC，持股 21.79% 成第二大股东
#   [32] 米哈游《星布谷地》全球公测，计划 2027 年登陆 Switch 2
BUSINESS_KEEP = [
    (3, "空间智能与物理先验是另一条路径，执行端不靠语言模型直接驱动"),
    (18, "新旧阵营公开对撞，治理分歧抢在业绩承诺兑现之前引爆"),
    (32, "商超自有低价饮品与茶饮品牌反向开店，两边同时抢同一批客"),
    (0, "搜索热度只剩高峰四分之一，关注度退潮比价格跌速更早出现"),
]

INVEST_KEEP = [
    (5, "内控重大缺陷首次承认，董事会同步调查出口管制合规风险"),
    (0, "微软联合创始人以基金会主席身份下场，把风险从模型端推到攻击频次"),
    (1, "单周涨超18%创历史新高，量子概念股涨24%，三大安全股齐涨13%"),
    (2, "能源银行必选消费推动，年内涨超10%跑赢纳指，防御资金完成切换"),
    (46, "以股东身份持股21.79%切入地方AMC，尚待12月17日股东会表决"),
    (32, "研发五年首个非战斗养成产品，预下载登顶多国免费榜，主打社交建造"),
]

OUTFIT = (
    "上海正午小毛毛雨，25.1℃、体感25.8℃，湿度65%，白天最高25.7℃、最低17.5℃，"
    "降水概率55%。雨不密但黏身，薄型防泼水外套内搭速干长袖即可；"
    "午后闷热可换亚麻衬衫，厚棉吸潮别穿。"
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
