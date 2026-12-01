#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨班查重扫描：把本轮候选池对基线做标题比对 + 事件簇饱和度统计。

⚠️ 2026-12-01 修复：老版本读 base["displayed"] / base["pooled"]，
而 baseline_titles.json 的现行格式是 {"per_file": {...}, "all": [...]} →
   displayed 全空、簇饱和度全 0，会让人以为「从没展示过」而误上一条重复稿。
   现在统一读 base["all"]（= 实际展示过的标题并集），并保留老键兜底。
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / "data.json").read_text(encoding="utf-8"))
base = json.loads((BASE / "baseline_titles.json").read_text(encoding="utf-8"))

# 现行格式是 all/per_file；老格式是 displayed/pooled。两者都兼容。
shown = list(base.get("all") or base.get("displayed") or base.get("uniq") or [])
shown_keys = set(shown)


def norm(s: str) -> str:
    """归一化：NFKC + 去标点空白 + 小写。用于近似比对。"""
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"[\s\u3000]+", "", s)
    s = re.sub(r"[^\w一-鿿]", "", s)
    return s.lower()


shown_norm = {norm(t): t for t in shown}

# 事件簇关键词 -> 簇名（细分叙事线，用于饱和度统计；一刀切会让投资板块永远空）
CLUSTERS = {
    "黄仁勋/英伟达": ["黄仁勋", "英伟达", "nvidia"],
    "马斯克/SpaceX": ["马斯克", "spacex", "特斯拉"],
    "字节/豆包": ["豆包", "字节", "即梦"],
    "腾讯": ["腾讯", "元宝", "混元", "workbuddy", "chatterfly"],
    "阿里": ["阿里", "平头哥", "淘宝", "阿里云"],
    "Claude密码学": ["密码学", "rsa", "ml-kem", "加密", "密码"],
    "AI治理": ["超级智能", "监管", "立法", "国会", "能力上限", "治理"],
    "AI造AI/RSI": ["造ai", "自我改进", "递归", "自我进化", "rsi"],
    "机器人/具身": ["机器人", "具身", "人形", "灵巧手", "黑客松"],
    "AI算力/芯片": ["芯片", "算力", "gpu", "半导体"],
    "美股AI交易": ["纳指", "费半", "美股", "标普", "内部人", "抄底", "泡沫"],
    "A股行情": ["沪指", "创业板", "a股", "三大股指", "尾盘", "失守", "涨停"],
    "大宗商品": ["原油", "wti", "布伦特", "铜", "锌", "大宗商品"],
    "出口管制": ["出口管制", "禁运", "限令"],
    "自动驾驶": ["自动驾驶", "l3", "智驾", "robotaxi"],
    "车企/广州车展": ["广州车展", "坦克", "奥迪", "蔚来", "理想", "小鹏", "极氪", "比亚迪", "林肯"],
    "航天": ["航天", "火箭", "卫星", "星链", "发射", "星舰"],
    "锂电/新能源": ["锂电", "固态电池", "储能", "光伏"],
    "医疗/医药": ["医疗", "医药", "核药", "创新药", "cro"],
    "Apple": ["apple", "iphone", "苹果", "siri", "ios"],
    "Anthropic": ["anthropic", "claude"],
    "OpenAI": ["openai", "chatgpt", "gpt"],
    "并购重组": ["收购", "并购", "重组", "控股", "终止"],
}


def hit(title: str, keys: list[str]) -> bool:
    return any(k.lower() in title.lower() for k in keys)


print("=" * 96)
print("候选池查重（★ = 已展示过·硬红线 | ≈ = 归一化后近似）")
print("=" * 96)
for cat in ("business", "invest"):
    print(f"\n########## {cat} ##########")
    for i, it in enumerate(data["news"][cat]):
        t = it["title"]
        flags = []
        if t in shown_keys:
            flags.append("★EXACT")
        else:
            n = norm(t)
            for k, orig in shown_norm.items():
                if k and (k[:14] in n or n[:14] in k) and abs(len(k) - len(n)) < 24:
                    flags.append(f"≈近似:{orig[:30]}")
                    break
        hits = [name for name, keys in CLUSTERS.items() if hit(t, keys)]
        if hits:
            flags.append("簇:" + "/".join(hits))
        mark = "★" if t in shown_keys else " "
        print(f"[{mark}{i:2d}] {t}")
        print(f"      {it.get('source')} {it.get('published')}  {' | '.join(flags) if flags else '-'}")

print("\n" + "=" * 96)
print("事件簇在基线（已展示）中的饱和度 —— 留到第 2 条为止，第 3 次起 hide")
print("=" * 96)
for name, keys in CLUSTERS.items():
    d = sum(1 for u in shown if hit(u, keys))
    if d:
        print(f"  {name}: 已展示 {d}")
print(f"\n基线共 {len(shown)} 条 / {len(base.get('per_file', {}))} 班")
