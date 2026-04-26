#!/usr/bin/env python3
import csv
import hashlib
import itertools
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path("/Users/mac/Desktop/luckin")
INPUT_CSV = ROOT / "data" / "processed" / "master_cleaned.csv"
OUTPUT_DIR = ROOT / "data" / "processed" / "gephi"


NODE_DEFS = [
    {"id": "rui", "label": "瑞幸", "category": "brand", "patterns": [r"瑞幸", r"luckin", r"lucky"]},
    {"id": "duo", "label": "多邻国", "category": "ip", "patterns": [r"多邻国", r"多儿", r"duolingo"]},
    {"id": "wedding", "label": "婚礼", "category": "story", "patterns": [r"婚礼", r"喜酒", r"喜咖"]},
    {"id": "marriage", "label": "结婚", "category": "story", "patterns": [r"结婚", r"结芬", r"已婚", r"奉子成婚"]},
    {"id": "plot", "label": "剧情", "category": "story", "patterns": [r"剧情", r"短剧", r"连更", r"追剧", r"剧里"]},
    {"id": "crazy", "label": "发疯", "category": "story", "patterns": [r"发疯", r"疯感", r"抽象", r"离谱", r"整活"]},
    {"id": "alliance", "label": "联姻", "category": "story", "patterns": [r"联姻", r"商业联姻", r"赛博联姻"]},
    {"id": "divorce", "label": "离婚", "category": "story", "patterns": [r"离婚", r"复婚", r"婚变"]},
    {"id": "drink", "label": "饮品", "category": "product", "patterns": [r"饮品", r"咖啡", r"喜咖", r"新品"]},
    {"id": "green_latte", "label": "绿沙沙拿铁", "category": "product", "patterns": [r"绿沙沙拿铁", r"沙沙拿铁"]},
    {"id": "grape_americano", "label": "葡萄冰萃美式", "category": "product", "patterns": [r"葡萄冰萃美式", r"葡萄冰萃"]},
    {"id": "latte", "label": "拿铁", "category": "product", "patterns": [r"拿铁"]},
    {"id": "americano", "label": "冰萃美式", "category": "product", "patterns": [r"冰萃美式", r"美式"]},
    {"id": "good_taste", "label": "好喝", "category": "taste", "patterns": [r"好喝", r"爱喝", r"回购", r"白月光"]},
    {"id": "bad_taste", "label": "难喝", "category": "negative_feedback", "patterns": [r"难喝", r"不好喝", r"喝不下", r"避雷"]},
    {"id": "taste", "label": "口味", "category": "taste", "patterns": [r"口味", r"味道", r"太甜", r"太酸", r"铁锈味"]},
    {"id": "merch", "label": "周边", "category": "merchandise", "patterns": [r"周边", r"徽章", r"卡牌", r"笔记本", r"马克杯"]},
    {"id": "cup", "label": "杯子", "category": "merchandise", "patterns": [r"杯子", r"杯套", r"马克杯", r"pp杯"]},
    {"id": "sticker", "label": "贴纸", "category": "merchandise", "patterns": [r"贴纸", r"冰箱贴"]},
    {"id": "packaging", "label": "包装", "category": "merchandise", "patterns": [r"包装", r"包材", r"纸袋", r"袋子", r"物料"]},
    {"id": "checkin", "label": "打卡", "category": "social", "patterns": [r"打卡", r"拍照打卡", r"到此一游"]},
    {"id": "photogenic", "label": "出片", "category": "social", "patterns": [r"出片", r"拍照", r"壁纸", r"晒图", r"拼贴"]},
    {"id": "collect", "label": "收藏", "category": "behavior", "patterns": [r"收藏", r"想收藏", r"囤", r"收咸鱼"]},
    {"id": "fun", "label": "会玩", "category": "brand_association", "patterns": [r"会玩", r"太会玩", r"玩梗", r"整活"]},
    {"id": "young", "label": "年轻", "category": "brand_association", "patterns": [r"年轻", r"年轻人", r"活人感"]},
    {"id": "creative", "label": "创意强", "category": "brand_association", "patterns": [r"创意强", r"创意", r"脑洞", r"教科书", r"营销策略"]},
    {"id": "brainwash", "label": "洗脑", "category": "brand_association", "patterns": [r"洗脑", r"上头", r"魔性"]},
    {"id": "overmarketing", "label": "营销过度", "category": "negative_feedback", "patterns": [r"营销过度", r"过度营销", r"求断更", r"别再营销"]},
    {"id": "empty_brand", "label": "品牌空心化", "category": "negative_feedback", "patterns": [r"品牌空心化", r"空心化"]},
    {"id": "repurchase", "label": "复购", "category": "behavior", "patterns": [r"复购", r"回购", r"二刷", r"再买"]},
    {"id": "worth_buying", "label": "值得买", "category": "behavior", "patterns": [r"值得买", r"值", r"推荐买"]},
    {"id": "not_worth", "label": "不值", "category": "negative_feedback", "patterns": [r"不值", r"不值得", r"不推荐"]},
    {"id": "sold_out", "label": "缺货", "category": "store_experience", "patterns": [r"缺货", r"售罄", r"没货", r"买不到"]},
    {"id": "queue", "label": "排队", "category": "store_experience", "patterns": [r"排队"]},
    {"id": "store_exp", "label": "门店体验", "category": "store_experience", "patterns": [r"门店", r"店员", r"到店", r"自提"]},
    {"id": "coupon", "label": "优惠券", "category": "behavior", "patterns": [r"优惠券", r"券包", r"喜券包", r"优惠"]},
    {"id": "price", "label": "价格", "category": "behavior", "patterns": [r"价格", r"18\.8", r"9\.9", r"\b14\b", r"\b19\b", r"元"]},
]

CORE_NODE_IDS = {"rui", "duo"}


def build_text(row):
    title = (row.get("title") or "").strip()
    content = (row.get("content") or "").strip()
    return f"{title} {content}".strip()


def parse_date(raw):
    raw = (raw or "").strip()
    if not raw:
        return ""
    for fmt in ("%Y-%m-%d", "%a %b %d %H:%M:%S %z %Y"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw


def make_post_id(row):
    if row.get("link"):
        return row["link"]
    payload = f"{row.get('platform','')}|{row.get('date','')}|{row.get('title','')}|{row.get('content','')}"
    return hashlib.md5(payload.encode("utf-8")).hexdigest()


def extract_keywords(text):
    lowered = text.lower()
    matched = []
    for node in NODE_DEFS:
        if any(re.search(pattern, lowered, flags=re.IGNORECASE) for pattern in node["patterns"]):
            matched.append(node["id"])
    return sorted(set(matched))


def platform_hint(counter):
    active = [platform for platform, count in counter.items() if count > 0]
    if len(active) >= 2:
        return "all"
    return active[0] if active else "all"


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    with INPUT_CSV.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    node_lookup = {node["id"]: node for node in NODE_DEFS}
    node_frequency = Counter()
    node_platforms = defaultdict(Counter)
    edge_weight = Counter()
    edge_platforms = defaultdict(Counter)
    post_keyword_rows = []

    for row in rows:
        text = build_text(row)
        if not text:
            continue
        keywords = extract_keywords(text)
        if len(keywords) < 2 and not any(node_id in CORE_NODE_IDS for node_id in keywords):
            continue

        platform = row.get("platform") or "all"
        date = parse_date(row.get("date", ""))
        post_id = make_post_id(row)
        labels = [node_lookup[node_id]["label"] for node_id in keywords]
        post_keyword_rows.append(
            {
                "post_id": post_id,
                "platform": platform,
                "date": date,
                "keywords": ";".join(labels),
                "keyword_ids": ";".join(keywords),
                "link": row.get("link", ""),
                "source_file": row.get("source_file", ""),
            }
        )

        for node_id in keywords:
            node_frequency[node_id] += 1
            node_platforms[node_id][platform] += 1

        for source, target in itertools.combinations(sorted(keywords), 2):
            edge_weight[(source, target)] += 1
            edge_platforms[(source, target)][platform] += 1

    nodes_rows = []
    for node in NODE_DEFS:
        freq = node_frequency[node["id"]]
        if freq == 0:
            continue
        nodes_rows.append(
            {
                "Id": node["id"],
                "Label": node["label"],
                "Category": node["category"],
                "Frequency": freq,
                "PlatformHint": platform_hint(node_platforms[node["id"]]),
            }
        )

    edges_rows = []
    for (source, target), weight in sorted(edge_weight.items(), key=lambda item: (-item[1], item[0][0], item[0][1])):
        if weight < 2:
            continue
        edges_rows.append(
            {
                "Source": source,
                "Target": target,
                "Weight": weight,
                "EdgeType": "cooccurrence",
                "PlatformHint": platform_hint(edge_platforms[(source, target)]),
            }
        )

    write_csv(
        OUTPUT_DIR / "post_keywords.csv",
        ["post_id", "platform", "date", "keywords", "keyword_ids", "link", "source_file"],
        post_keyword_rows,
    )
    write_csv(OUTPUT_DIR / "nodes.csv", ["Id", "Label", "Category", "Frequency", "PlatformHint"], nodes_rows)
    write_csv(
        OUTPUT_DIR / "edges.csv",
        ["Source", "Target", "Weight", "EdgeType", "PlatformHint"],
        edges_rows,
    )

    print(f"posts={len(post_keyword_rows)}")
    print(f"nodes={len(nodes_rows)}")
    print(f"edges={len(edges_rows)}")
    print(f"output_dir={OUTPUT_DIR}")


if __name__ == "__main__":
    main()
