#!/usr/bin/env python3
import argparse
import csv
import json
import re
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional


OUTPUT_FIELDS = [
    "platform",
    "date",
    "title",
    "content",
    "likes",
    "comments_count",
    "favorites",
    "link",
    "mention_rui",
    "mention_duolingo",
    "mention_product",
    "mention_merchandise",
    "mention_story",
    "mention_price",
    "mention_store_exp",
    "mention_taste",
    "mention_repurchase",
    "mention_shortage",
    "sentiment",
    "motivation",
    "value_judgment",
    "brand_association",
    "repurchase_intent",
    "keyword_hit",
    "stage",
    "keywords_manual",
    "source_file",
]


def normalize_text(value: str) -> str:
    value = (value or "").replace("\u3000", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_number(value: str) -> str:
    if value is None:
        return ""
    raw = normalize_text(str(value)).lower().replace(",", "")
    if not raw:
        return ""
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([wk万千]?)", raw)
    if not match:
        return raw
    number = float(match.group(1))
    unit = match.group(2)
    multiplier = {
        "k": 1000,
        "w": 10000,
        "万": 10000,
        "千": 1000,
    }.get(unit, 1)
    result = int(number * multiplier)
    return str(result)


def normalize_date(value: str) -> str:
    raw = normalize_text(value)
    if not raw:
        return ""
    candidates = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M",
    ]
    for fmt in candidates:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw


def load_keywords(config_path: Path) -> Dict[str, List[str]]:
    with config_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    flat_keywords: List[str] = []
    for values in data.get("keywords", {}).values():
        flat_keywords.extend(values)
    return {"all": flat_keywords}


def infer_platform(path: Path) -> str:
    for part in path.parts:
        lowered = part.lower()
        if lowered in {"xiaohongshu", "weibo", "dianping"}:
            return lowered
    return ""


def match_keyword(text: str, keywords: Iterable[str]) -> str:
    normalized = normalize_text(text)
    for keyword in keywords:
        if keyword in normalized:
            return keyword
    return ""


def flag_from_terms(text: str, terms: Iterable[str]) -> str:
    normalized = normalize_text(text)
    return "1" if any(term in normalized for term in terms) else "0"


def build_row(row: Dict[str, str], source_file: Path, keywords: Dict[str, List[str]]) -> Dict[str, str]:
    title = normalize_text(
        row.get("title")
        or row.get("note_title")
        or row.get("post_title")
        or row.get("微博正文标题")
        or ""
    )
    content = normalize_text(
        row.get("content")
        or row.get("desc")
        or row.get("text")
        or row.get("正文")
        or row.get("review")
        or ""
    )
    text = f"{title} {content}".strip()
    result = OrderedDict((field, "") for field in OUTPUT_FIELDS)
    result["platform"] = row.get("platform") or infer_platform(source_file)
    result["date"] = normalize_date(
        row.get("date")
        or row.get("publish_time")
        or row.get("created_at")
        or row.get("time")
        or ""
    )
    result["title"] = title
    result["content"] = content
    result["likes"] = normalize_number(row.get("likes") or row.get("like_count") or row.get("点赞") or "")
    if not result["likes"]:
        result["likes"] = normalize_number(row.get("attitudes_count") or "")
    result["comments_count"] = normalize_number(
        row.get("comments_count") or row.get("comment_count") or row.get("评论") or ""
    )
    result["favorites"] = normalize_number(
        row.get("favorites") or row.get("favorite_count") or row.get("收藏") or ""
    )
    result["link"] = normalize_text(row.get("link") or row.get("url") or row.get("note_url") or "")

    result["mention_rui"] = flag_from_terms(text, ["瑞幸", "luckin"])
    result["mention_duolingo"] = flag_from_terms(text, ["多邻国", "duolingo", "多儿"])
    result["mention_product"] = flag_from_terms(text, ["绿沙沙拿铁", "葡萄冰萃美式", "拿铁", "美式"])
    result["mention_merchandise"] = flag_from_terms(text, ["杯子", "贴纸", "周边", "纸袋", "包装"])
    result["mention_story"] = flag_from_terms(text, ["婚礼", "结婚", "联姻", "剧情", "文案"])
    result["mention_price"] = flag_from_terms(text, ["价格", "券", "优惠", "9.9", "折扣"])
    result["mention_store_exp"] = flag_from_terms(text, ["门店", "店员", "排队", "到店", "缺货"])
    result["mention_taste"] = flag_from_terms(text, ["好喝", "难喝", "口味", "甜", "酸", "苦"])
    result["mention_repurchase"] = flag_from_terms(text, ["回购", "复购", "再买", "二刷"])
    result["mention_shortage"] = flag_from_terms(text, ["抢购", "缺货", "断货", "买不到", "售罄", "收藏"])
    result["keyword_hit"] = match_keyword(text, keywords["all"])
    result["source_file"] = source_file.name
    return result


def is_valid_sample(row: Dict[str, str]) -> bool:
    text = f"{row['title']} {row['content']}".strip()
    if len(text) < 8:
        return False
    if row["mention_rui"] != "1" and row["mention_duolingo"] != "1":
        return False
    signal_fields = [
        "mention_product",
        "mention_merchandise",
        "mention_story",
        "mention_price",
        "mention_store_exp",
        "mention_taste",
        "mention_repurchase",
        "mention_shortage",
    ]
    return any(row[field] == "1" for field in signal_fields) or bool(row["keyword_hit"])


def dedupe_key(row: Dict[str, str]) -> str:
    if row["link"]:
        return row["link"]
    compact_text = re.sub(r"\W+", "", f"{row['title']}{row['content']}")
    return compact_text[:120]


def iter_csv_rows(path: Path) -> Iterable[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            yield row


def collect_input_files(raw_dir: Path) -> List[Path]:
    return sorted(raw_dir.rglob("*.csv"))


def write_csv(rows: List[Dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge and clean luckin collaboration raw CSV files.")
    parser.add_argument(
        "--raw-dir",
        default=str(Path(__file__).resolve().parents[1] / "data" / "raw"),
        help="Directory containing platform subfolders with CSV exports.",
    )
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parents[1] / "config" / "keywords.json"),
        help="Keyword configuration file.",
    )
    parser.add_argument(
        "--output",
        default=str(Path(__file__).resolve().parents[1] / "data" / "processed" / "master_cleaned.csv"),
        help="Output CSV path.",
    )
    args = parser.parse_args()

    raw_dir = Path(args.raw_dir)
    keywords = load_keywords(Path(args.config))
    input_files = collect_input_files(raw_dir)

    cleaned_rows: List[Dict[str, str]] = []
    seen = set()
    for input_file in input_files:
        for raw_row in iter_csv_rows(input_file):
            row = build_row(raw_row, input_file, keywords)
            if not is_valid_sample(row):
                continue
            key = dedupe_key(row)
            if not key or key in seen:
                continue
            seen.add(key)
            cleaned_rows.append(row)

    write_csv(cleaned_rows, Path(args.output))
    print(f"input_files={len(input_files)}")
    print(f"valid_rows={len(cleaned_rows)}")
    print(f"output={args.output}")


if __name__ == "__main__":
    main()
