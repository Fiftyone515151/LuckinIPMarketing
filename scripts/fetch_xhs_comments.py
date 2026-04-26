#!/usr/bin/env python3
import argparse
import csv
import os
import sys
import time
from pathlib import Path
from typing import Dict, List


ROOT = Path(__file__).resolve().parents[1]
VENDOR_ROOT = ROOT / "vendor" / "Spider_XHS"
if str(VENDOR_ROOT) not in sys.path:
    sys.path.insert(0, str(VENDOR_ROOT))

os.chdir(VENDOR_ROOT)

from apis.xhs_pc_apis import XHS_Apis  # type: ignore  # noqa: E402
from xhs_utils.data_util import handle_comment_info  # type: ignore  # noqa: E402


def load_note_rows(path: Path, limit: int) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = [row for row in reader if row.get("link")]
    rows.sort(key=lambda row: parse_count(row.get("comments_count", "")), reverse=True)
    return rows[:limit]


def parse_count(value: str) -> int:
    raw = (value or "").strip().lower().replace(",", "")
    if not raw:
        return 0
    multiplier = 1
    if raw.endswith("万") or raw.endswith("w"):
        multiplier = 10000
        raw = raw[:-1]
    elif raw.endswith("千") or raw.endswith("k"):
        multiplier = 1000
        raw = raw[:-1]
    try:
        return int(float(raw) * multiplier)
    except ValueError:
        return 0


def flatten_comment(comment: Dict, note_row: Dict[str, str]) -> Dict[str, str]:
    pictures = comment.get("pictures") or []
    return {
        "platform": "xiaohongshu",
        "keyword": note_row.get("keyword", ""),
        "sort_type": note_row.get("sort_type", ""),
        "note_id": str(comment.get("note_id", "")),
        "comment_id": str(comment.get("comment_id", "")),
        "content": comment.get("content", ""),
        "date": comment.get("upload_time", ""),
        "likes": str(comment.get("like_count", "")),
        "link": comment.get("note_url", "") or note_row.get("link", ""),
        "user_id": comment.get("user_id", ""),
        "nickname": comment.get("nickname", ""),
        "home_url": comment.get("home_url", ""),
        "ip_location": comment.get("ip_location", ""),
        "show_tags": str(comment.get("show_tags", "")),
        "picture_count": str(len(pictures)),
    }


def write_rows(rows: List[Dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "platform",
        "keyword",
        "sort_type",
        "note_id",
        "comment_id",
        "content",
        "date",
        "likes",
        "link",
        "user_id",
        "nickname",
        "home_url",
        "ip_location",
        "show_tags",
        "picture_count",
    ]
    with output_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fetch_comments(api: XHS_Apis, note_url: str, cookies: str) -> List[Dict]:
    success, msg, comments = api.get_note_all_comment(note_url, cookies, proxies=None)
    if not success:
        raise RuntimeError(msg)
    normalized: List[Dict] = []
    for comment in comments:
        comment["note_url"] = note_url
        normalized.append(handle_comment_info(comment))
        for sub_comment in comment.get("sub_comments", []):
            sub_comment["note_id"] = comment["note_id"]
            sub_comment["note_url"] = note_url
            normalized.append(handle_comment_info(sub_comment))
    return normalized


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Xiaohongshu comments for existing note CSV rows.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    cookies = os.getenv("XHS_COOKIES") or os.getenv("COOKIES")
    if not cookies:
        raise SystemExit("Missing XHS_COOKIES in environment.")

    api = XHS_Apis()
    note_rows = load_note_rows(Path(args.input), args.limit)
    comment_rows: List[Dict[str, str]] = []
    seen = set()

    for idx, note_row in enumerate(note_rows, start=1):
        try:
            comments = fetch_comments(api, note_row["link"], cookies)
        except Exception:
            time.sleep(args.sleep)
            continue
        for comment in comments:
            comment_id = comment.get("comment_id")
            if comment_id in seen:
                continue
            seen.add(comment_id)
            comment_rows.append(flatten_comment(comment, note_row))
        write_rows(comment_rows, Path(args.output))
        print(f"progress notes_done={idx} comment_rows={len(comment_rows)}", flush=True)
        time.sleep(args.sleep)

    write_rows(comment_rows, Path(args.output))
    print(f"notes={len(note_rows)}")
    print(f"comment_rows={len(comment_rows)}")
    print(f"output={args.output}")


if __name__ == "__main__":
    main()
