#!/usr/bin/env python3
import csv
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path("/Users/mac/Desktop/luckin")
INPUT = ROOT / "data" / "processed" / "master_cleaned.csv"
OUTDIR = ROOT / "data" / "processed" / "ml"
SEED = 42


def make_text(row):
    title = (row.get("title") or "").strip()
    content = (row.get("content") or "").strip()
    return f"{title} {content}".strip()


def make_post_id(row, idx):
    return row.get("link") or f"{row.get('platform','unk')}_{idx}"


def sample_rows(rows, per_platform=60):
    by_platform = defaultdict(list)
    for idx, row in enumerate(rows):
        row = dict(row)
        row["_idx"] = idx
        by_platform[row["platform"]].append(row)

    sampled = []
    random.seed(SEED)
    for platform, group in by_platform.items():
        chosen = random.sample(group, min(per_platform, len(group)))
        sampled.extend(chosen)
    sampled.sort(key=lambda r: (r["platform"], r["_idx"]))
    return sampled


def write_annotation_template(rows, output):
    fields = [
        "post_id",
        "platform",
        "date",
        "text",
        "story",
        "product",
        "merchandise",
        "social_display",
        "brand_association",
        "store_experience",
        "negative_feedback",
        "sentiment",
        "notes",
    ]
    with output.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "post_id": make_post_id(row, row["_idx"]),
                    "platform": row["platform"],
                    "date": row["date"],
                    "text": make_text(row),
                    "story": "",
                    "product": "",
                    "merchandise": "",
                    "social_display": "",
                    "brand_association": "",
                    "store_experience": "",
                    "negative_feedback": "",
                    "sentiment": "",
                    "notes": "",
                }
            )


def write_guideline(output):
    output.write_text(
        """# 标注说明

## 目标
给每条文本补多标签主题和情感标签，用于后续训练：
- 多标签分类
- 情感分类

## 多标签字段
每个字段只填 `0` 或 `1`

- `story`: 婚礼、结婚、联姻、短剧、剧情、发疯、离婚等叙事内容
- `product`: 饮品、拿铁、冰萃美式、口味、是否好喝等产品讨论
- `merchandise`: 周边、杯子、贴纸、包装、物料、卡牌、徽章
- `social_display`: 打卡、拍照、出片、晒图、壁纸、收藏展示
- `brand_association`: 会玩、年轻、创意强、活人感、营销案例、品牌印象
- `store_experience`: 缺货、排队、门店、店员、自提、价格、优惠券、购买体验
- `negative_feedback`: 难喝、营销过度、不值、吐槽、避雷、反感

允许一条文本命中多个标签。

## sentiment
只能填：
- `positive`
- `neutral`
- `negative`

判断标准：
- `positive`: 明确喜欢、认可、推荐、觉得有趣或值得买
- `neutral`: 资讯转述、围观、纯描述、难判情绪
- `negative`: 明确不喜欢、吐槽、批评、认为难喝/过度营销/不值

## 建议标注量
- 先标 `120` 条
- 小红书和微博都覆盖
- 遇到难判的样本，在 `notes` 写原因
""",
        encoding="utf-8",
    )


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    with INPUT.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    sampled = sample_rows(rows, per_platform=60)
    write_annotation_template(sampled, OUTDIR / "annotation_template.csv")
    write_guideline(OUTDIR / "annotation_guideline.md")
    print(f"sampled_rows={len(sampled)}")
    print(f"template={OUTDIR / 'annotation_template.csv'}")
    print(f"guideline={OUTDIR / 'annotation_guideline.md'}")


if __name__ == "__main__":
    main()
