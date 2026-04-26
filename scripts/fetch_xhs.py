#!/usr/bin/env python3
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


ROOT = Path(__file__).resolve().parents[1]
VENDOR_ROOT = ROOT / "vendor" / "Spider_XHS"
if str(VENDOR_ROOT) not in sys.path:
    sys.path.insert(0, str(VENDOR_ROOT))

os.chdir(VENDOR_ROOT)

from apis.xhs_pc_apis import XHS_Apis  # type: ignore  # noqa: E402
from xhs_utils.data_util import handle_note_info, handle_comment_info  # type: ignore  # noqa: E402


def load_keywords(config_path: Path, groups: Iterable[str]) -> List[str]:
    with config_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    keywords: List[str] = []
    mapping = data.get("keywords", {})
    for group in groups:
        keywords.extend(mapping.get(group, []))
    return keywords


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


SORT_LABELS = {
    0: "general",
    1: "time_descending",
    2: "popularity_descending",
    3: "comment_descending",
    4: "collect_descending",
}


def flatten_note(note: Dict, keyword: str, sort_choice: int) -> Dict[str, str]:
    image_list = note.get("image_list") or []
    tags = note.get("tags") or []
    return {
        "platform": "xiaohongshu",
        "keyword": keyword,
        "sort_type": SORT_LABELS.get(sort_choice, str(sort_choice)),
        "note_id": str(note.get("note_id", "")),
        "title": note.get("title", ""),
        "content": note.get("desc", ""),
        "date": note.get("upload_time", ""),
        "likes": str(note.get("liked_count", "")),
        "comments_count": str(note.get("comment_count", "")),
        "favorites": str(note.get("collected_count", "")),
        "shares": str(note.get("share_count", "")),
        "link": note.get("note_url", ""),
        "note_type": note.get("note_type", ""),
        "user_id": note.get("user_id", ""),
        "nickname": note.get("nickname", ""),
        "home_url": note.get("home_url", ""),
        "ip_location": note.get("ip_location", ""),
        "tags": "|".join(tags),
        "image_count": str(len(image_list)),
        "video_addr": note.get("video_addr", "") or "",
    }


def flatten_comment(comment: Dict, keyword: str, sort_choice: int) -> Dict[str, str]:
    pictures = comment.get("pictures") or []
    return {
        "platform": "xiaohongshu",
        "keyword": keyword,
        "sort_type": SORT_LABELS.get(sort_choice, str(sort_choice)),
        "note_id": str(comment.get("note_id", "")),
        "comment_id": str(comment.get("comment_id", "")),
        "content": comment.get("content", ""),
        "date": comment.get("upload_time", ""),
        "likes": str(comment.get("like_count", "")),
        "link": comment.get("note_url", ""),
        "user_id": comment.get("user_id", ""),
        "nickname": comment.get("nickname", ""),
        "home_url": comment.get("home_url", ""),
        "ip_location": comment.get("ip_location", ""),
        "show_tags": str(comment.get("show_tags", "")),
        "picture_count": str(len(pictures)),
    }


def search_note_urls(api: XHS_Apis, keyword: str, limit: int, cookies: str, sort_choice: int) -> List[str]:
    success, msg, notes = api.search_some_note(
        keyword,
        limit,
        cookies,
        sort_type_choice=sort_choice,
        note_type=0,
        note_time=0,
        note_range=0,
        pos_distance=0,
        geo=None,
        proxies=None,
    )
    if not success:
        raise RuntimeError(f"keyword={keyword} search failed: {msg}")
    urls: List[str] = []
    for note in notes:
        if note.get("model_type") != "note":
            continue
        note_id = note.get("id")
        token = note.get("xsec_token")
        if note_id and token:
            urls.append(f"https://www.xiaohongshu.com/explore/{note_id}?xsec_token={token}")
    return urls


def fetch_note_detail(api: XHS_Apis, note_url: str, cookies: str) -> Dict:
    success, msg, payload = api.get_note_info(note_url, cookies, proxies=None)
    if not success:
        raise RuntimeError(f"note={note_url} detail failed: {msg}")
    items = payload.get("data", {}).get("items", [])
    if not items:
        raise RuntimeError(f"note={note_url} detail payload missing items")
    item = items[0]
    item["url"] = note_url
    return handle_note_info(item)


def fetch_note_comments(api: XHS_Apis, note_url: str, cookies: str) -> List[Dict]:
    success, msg, comments = api.get_note_all_comment(note_url, cookies, proxies=None)
    if not success:
        raise RuntimeError(f"note={note_url} comments failed: {msg}")
    normalized: List[Dict] = []
    for comment in comments:
        comment["note_url"] = note_url
        normalized.append(handle_comment_info(comment))
        for sub_comment in comment.get("sub_comments", []):
            sub_comment["note_id"] = comment["note_id"]
            sub_comment["note_url"] = note_url
            normalized.append(handle_comment_info(sub_comment))
    return normalized


def write_rows(rows: List[Dict[str, str]], output_path: Path) -> None:
    ensure_parent(output_path)
    fields = [
        "platform",
        "keyword",
        "sort_type",
        "note_id",
        "title",
        "content",
        "date",
        "likes",
        "comments_count",
        "favorites",
        "shares",
        "link",
        "note_type",
        "user_id",
        "nickname",
        "home_url",
        "ip_location",
        "tags",
        "image_count",
        "video_addr",
    ]
    with output_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_comment_rows(rows: List[Dict[str, str]], output_path: Path) -> None:
    ensure_parent(output_path)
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Xiaohongshu notes for luckin study keywords.")
    parser.add_argument("--config", default=str(ROOT / "config" / "keywords.json"))
    parser.add_argument("--groups", nargs="+", default=["core", "event", "product_merch"])
    parser.add_argument("--per-keyword", type=int, default=40)
    parser.add_argument("--sorts", nargs="+", type=int, default=[0])
    parser.add_argument("--fetch-comments", action="store_true")
    parser.add_argument("--comment-notes-limit", type=int, default=0)
    parser.add_argument("--sleep", type=float, default=1.2)
    parser.add_argument("--output", default=str(ROOT / "data" / "raw" / "xiaohongshu" / "xhs_search_results.csv"))
    parser.add_argument("--comments-output", default=str(ROOT / "data" / "raw" / "xiaohongshu" / "xhs_comments_results.csv"))
    args = parser.parse_args()

    cookies = os.getenv("XHS_COOKIES") or os.getenv("COOKIES")
    if not cookies:
        raise SystemExit("Missing XHS_COOKIES in environment.")

    api = XHS_Apis()
    keywords = load_keywords(Path(args.config), args.groups)
    rows: List[Dict[str, str]] = []
    comment_rows: List[Dict[str, str]] = []
    seen = set()
    note_meta: List[Tuple[str, str, int]] = []

    for keyword in keywords:
        for sort_choice in args.sorts:
            urls = search_note_urls(api, keyword, args.per_keyword, cookies, sort_choice)
            for note_url in urls:
                if note_url in seen:
                    continue
                seen.add(note_url)
                try:
                    detail = fetch_note_detail(api, note_url, cookies)
                except Exception:
                    time.sleep(args.sleep)
                    continue
                rows.append(flatten_note(detail, keyword, sort_choice))
                note_meta.append((note_url, keyword, sort_choice))
                time.sleep(args.sleep)
            write_rows(rows, Path(args.output))
            print(
                f"progress keyword={keyword} sort={SORT_LABELS.get(sort_choice, sort_choice)} rows={len(rows)}",
                flush=True,
            )

    write_rows(rows, Path(args.output))
    if args.fetch_comments and args.comment_notes_limit > 0:
        comment_seen = set()
        for note_url, keyword, sort_choice in note_meta[: args.comment_notes_limit]:
            try:
                comments = fetch_note_comments(api, note_url, cookies)
            except Exception:
                time.sleep(args.sleep)
                continue
            for comment in comments:
                comment_id = comment.get("comment_id")
                if comment_id in comment_seen:
                    continue
                comment_seen.add(comment_id)
                comment_rows.append(flatten_comment(comment, keyword, sort_choice))
            write_comment_rows(comment_rows, Path(args.comments_output))
            print(f"comment_progress notes_done={len(comment_seen)} comment_rows={len(comment_rows)}", flush=True)
            time.sleep(args.sleep)
        write_comment_rows(comment_rows, Path(args.comments_output))
    print(f"keywords={len(keywords)}")
    print(f"rows={len(rows)}")
    print(f"output={args.output}")
    if args.fetch_comments and args.comment_notes_limit > 0:
        print(f"comment_rows={len(comment_rows)}")
        print(f"comments_output={args.comments_output}")


if __name__ == "__main__":
    main()
