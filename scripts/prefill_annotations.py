#!/usr/bin/env python3
import csv
import re
from pathlib import Path


ROOT = Path("/Users/mac/Desktop/luckin")
INPUT = ROOT / "data" / "processed" / "ml" / "annotation_template.csv"
OUTPUT = ROOT / "data" / "processed" / "ml" / "annotation_prefilled.csv"


LABEL_RULES = {
    "story": [r"婚礼", r"结婚", r"联姻", r"短剧", r"剧情", r"离婚", r"复婚", r"发疯", r"偶们结婚鸟"],
    "product": [r"饮品", r"拿铁", r"美式", r"冰萃", r"咖啡", r"绿沙沙", r"葡萄冰萃", r"好喝", r"难喝", r"口味", r"配方"],
    "merchandise": [r"周边", r"杯子", r"杯套", r"贴纸", r"包装", r"物料", r"纸袋", r"徽章", r"卡牌", r"笔记本", r"马克杯"],
    "social_display": [r"打卡", r"出片", r"拍照", r"晒图", r"壁纸", r"拼贴", r"收藏", r"photo booth"],
    "brand_association": [r"会玩", r"玩梗", r"年轻", r"创意", r"活人感", r"脑洞", r"营销案例", r"教科书", r"抽象"],
    "store_experience": [r"缺货", r"售罄", r"排队", r"门店", r"店员", r"自提", r"优惠券", r"券包", r"价格", r"套餐", r"买不到"],
    "negative_feedback": [r"难喝", r"不好喝", r"吐槽", r"避雷", r"营销过度", r"不值", r"离婚", r"失望", r"别再", r"求断更"],
}

SENTIMENT_RULES = {
    "negative": [r"难喝", r"不好喝", r"避雷", r"失望", r"吐槽", r"不值", r"离婚", r"讨厌", r"反感"],
    "positive": [r"好喝", r"喜欢", r"爱喝", r"会玩", r"创意", r"值得买", r"上头", r"想要", r"太会玩", r"出片"],
}


def detect(text, patterns):
    return int(any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns))


def infer_sentiment(text):
    if detect(text, SENTIMENT_RULES["negative"]):
        return "negative"
    if detect(text, SENTIMENT_RULES["positive"]):
        return "positive"
    return "neutral"


def main():
    with INPUT.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    fields = rows[0].keys()
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            text = row["text"]
            for label, patterns in LABEL_RULES.items():
                row[label] = str(detect(text, patterns))
            row["sentiment"] = infer_sentiment(text)
            row["notes"] = "prefilled_by_rules"
            writer.writerow(row)

    print(f"rows={len(rows)}")
    print(f"output={OUTPUT}")


if __name__ == "__main__":
    main()
