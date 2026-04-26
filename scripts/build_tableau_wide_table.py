#!/usr/bin/env python3
import csv
from datetime import datetime
from pathlib import Path


ROOT = Path("/Users/mac/Desktop/luckin")
INPUT = ROOT / "data" / "processed" / "ml" / "ml_predictions.csv"
OUTDIR = ROOT / "data" / "processed" / "tableau"

LABEL_MAP = {
    "story": "剧情叙事",
    "product": "产品口味",
    "merchandise": "周边物料",
    "social_display": "社交展示",
    "brand_association": "品牌心智",
    "store_experience": "消费体验",
    "negative_feedback": "负面反馈",
}


def parse_date(value):
    raw = str(value or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d", "%a %b %d %H:%M:%S %z %Y"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def safe_float(value):
    try:
        return float(value)
    except Exception:
        return 0.0


def safe_int(value):
    try:
        return int(float(value))
    except Exception:
        return 0


def engagement_bucket(pct):
    if pct >= 0.9:
        return "Top 10%"
    if pct >= 0.75:
        return "Top 25%"
    if pct >= 0.5:
        return "Middle"
    return "Lower 50%"


def sentiment_score(label):
    return {"negative": -1, "neutral": 0, "positive": 1}.get(label, 0)


def choose_primary_topic(row):
    candidates = []
    for key in LABEL_MAP:
        pred = safe_int(row.get(f"pred_{key}", 0))
        prob = safe_float(row.get(f"prob_{key}", 0))
        if pred == 1:
            candidates.append((prob, LABEL_MAP[key]))
    if candidates:
        candidates.sort(reverse=True)
        return candidates[0][1]

    fallback = []
    for key in LABEL_MAP:
        fallback.append((safe_float(row.get(f"prob_{key}", 0)), LABEL_MAP[key]))
    fallback.sort(reverse=True)
    return fallback[0][1]


def topic_combo(row):
    labels = []
    for key, label in LABEL_MAP.items():
        if safe_int(row.get(f"pred_{key}", 0)) == 1:
            labels.append(label)
    return " / ".join(labels)


def stage_cn(stage):
    return {
        "preheat": "预热期",
        "announce": "官宣期",
        "burst": "爆发期",
        "tail": "长尾期",
        "other": "其他",
    }.get(stage, "其他")


def write_data_dictionary(path):
    rows = [
        ("post_id", "唯一内容ID"),
        ("platform", "平台"),
        ("date_norm", "标准日期 YYYY-MM-DD"),
        ("year", "年份"),
        ("year_month", "年月"),
        ("year_week", "ISO周"),
        ("stage_auto", "自动阶段"),
        ("stage_cn", "自动阶段中文"),
        ("engagement_raw", "互动总量 likes+comments+favorites"),
        ("engagement_pct", "平台内互动分位"),
        ("engagement_bucket", "互动分档"),
        ("pred_sentiment", "预测情感"),
        ("sentiment_score", "情感数值 negative=-1 neutral=0 positive=1"),
        ("primary_topic", "主要主题"),
        ("topic_combo", "命中的全部主题"),
        ("pred_story", "是否命中剧情叙事"),
        ("pred_product", "是否命中产品口味"),
        ("pred_merchandise", "是否命中周边物料"),
        ("pred_social_display", "是否命中社交展示"),
        ("pred_brand_association", "是否命中品牌心智"),
        ("pred_store_experience", "是否命中消费体验"),
        ("pred_negative_feedback", "是否命中负面反馈"),
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["field", "meaning"])
        writer.writerows(rows)


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    with INPUT.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    output_rows = []
    for row in rows:
        dt = parse_date(row.get("date_norm") or row.get("date"))
        year = dt.strftime("%Y") if dt else ""
        year_month = dt.strftime("%Y-%m") if dt else ""
        iso = dt.isocalendar() if dt else None
        year_week = f"{iso.year}-W{iso.week:02d}" if iso else ""
        pct = safe_float(row.get("engagement_pct", 0))
        out = {
            "post_id": row.get("post_id", ""),
            "platform": row.get("platform", ""),
            "date_norm": row.get("date_norm", ""),
            "year": year,
            "year_month": year_month,
            "year_week": year_week,
            "stage_auto": row.get("stage_auto", ""),
            "stage_cn": stage_cn(row.get("stage_auto", "")),
            "source_file": row.get("source_file", ""),
            "title": row.get("title", ""),
            "text": row.get("text", ""),
            "link": row.get("link", ""),
            "likes": safe_float(row.get("likes", 0)),
            "comments_count": safe_float(row.get("comments_count", 0)),
            "favorites": safe_float(row.get("favorites", 0)),
            "engagement_raw": safe_float(row.get("engagement_raw", 0)),
            "engagement_pct": pct,
            "engagement_bucket": engagement_bucket(pct),
            "pred_sentiment": row.get("pred_sentiment", ""),
            "sentiment_score": sentiment_score(row.get("pred_sentiment", "")),
            "primary_topic": choose_primary_topic(row),
            "topic_combo": topic_combo(row),
            "keyword_hit": row.get("keyword_hit", ""),
        }
        for key, label in LABEL_MAP.items():
            out[f"pred_{key}"] = safe_int(row.get(f"pred_{key}", 0))
            out[f"prob_{key}"] = round(safe_float(row.get(f"prob_{key}", 0)), 4)
            out[f"{key}_label"] = label
        output_rows.append(out)

    fields = list(output_rows[0].keys())
    with (OUTDIR / "tableau_wide_table.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output_rows)

    write_data_dictionary(OUTDIR / "tableau_wide_table_dictionary.csv")
    print(f"rows={len(output_rows)}")
    print(f"output={OUTDIR / 'tableau_wide_table.csv'}")
    print(f"dictionary={OUTDIR / 'tableau_wide_table_dictionary.csv'}")


if __name__ == "__main__":
    main()
