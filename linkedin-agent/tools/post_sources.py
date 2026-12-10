"""Reference posts for the research step, from data the user supplies.

This replaces the earlier third-party LinkedIn profile scraper. LinkedIn's User
Agreement forbids scraping, so the pipeline only reads posts the user already
has a right to use:

1. **Your own LinkedIn data export** (Settings & Privacy -> Data privacy ->
   Get a copy of your data). Its ``Shares.csv`` lists your own posts. The
   export has no engagement counts, so likes/comments/reposts are 0 unless you
   add them.
2. **A CSV or JSON file you compile yourself**: posts you wrote, or posts you
   copied by hand from your feed with the visible like/comment counts, kept
   for your own analysis.

Nothing here makes a network request.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

# Accepted header names (case- and space-insensitive) for each field.
ALIASES: dict[str, tuple[str, ...]] = {
    "author": ("author", "name", "fullname", "full_name", "creator"),
    "headline": ("headline", "title", "role"),
    "content": ("content", "text", "post", "body", "sharecommentary", "share_commentary", "commentary"),
    "likes": ("likes", "reactions", "numlikes", "num_likes"),
    "comments": ("comments", "numcomments", "num_comments"),
    "reposts": ("reposts", "shares", "numshares", "num_shares", "reshares"),
    "date": ("date", "posted", "posted_at", "created", "created_at"),
    "url": ("url", "link", "sharelink", "share_link", "post_url"),
}

MAX_CONTENT = 500  # characters kept per post, same as the old scraper


def _key(header: str) -> str:
    return "".join(ch for ch in header.strip().lower() if ch.isalnum() or ch == "_")


def _field_map(headers: list[str]) -> dict[str, str]:
    """Map our field names to the actual header names present."""
    normalized = {_key(h): h for h in headers}
    found: dict[str, str] = {}
    for field, names in ALIASES.items():
        for name in names:
            if _key(name) in normalized:
                found[field] = normalized[_key(name)]
                break
    return found


def _count(value: object) -> int:
    """Parse an engagement count: '1,204' -> 1204, '1.2K' -> 1200, blank -> 0."""
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return max(int(value), 0)
    text = str(value).strip().replace(",", "").lower()
    if not text:
        return 0
    multiplier = 1
    if text.endswith("k"):
        multiplier, text = 1_000, text[:-1]
    elif text.endswith("m"):
        multiplier, text = 1_000_000, text[:-1]
    try:
        return max(int(float(text) * multiplier), 0)
    except ValueError:
        return 0


def normalize(record: dict, default_author: str = "You") -> dict | None:
    """Turn one raw record into the post shape the writer expects, or None if it has no text."""
    fmap = _field_map(list(record.keys()))
    content = str(record.get(fmap.get("content", ""), "") or "").strip()
    if not content:
        return None
    likes = _count(record.get(fmap.get("likes", "")))
    comments = _count(record.get(fmap.get("comments", "")))
    reposts = _count(record.get(fmap.get("reposts", "")))
    return {
        "author": str(record.get(fmap.get("author", ""), "") or "").strip() or default_author,
        "headline": str(record.get(fmap.get("headline", ""), "") or "").strip(),
        "content": content[:MAX_CONTENT],
        "likes": likes,
        "comments": comments,
        "reposts": reposts,
        "date": str(record.get(fmap.get("date", ""), "") or "").strip(),
        "url": str(record.get(fmap.get("url", ""), "") or "").strip(),
        # same weighting the original scraper used
        "engagement": likes + comments * 3,
    }


def parse_text(text: str, default_author: str = "You") -> list[dict]:
    """Parse pasted CSV or JSON (a list of objects, or {"posts": [...]})."""
    text = (text or "").strip()
    if not text:
        return []
    if text[0] in "[{":
        data = json.loads(text)
        records = data.get("posts", []) if isinstance(data, dict) else data
        if not isinstance(records, list):
            raise ValueError("JSON must be a list of posts or an object with a 'posts' list")
    else:
        records = list(csv.DictReader(io.StringIO(text)))
    posts = [p for r in records if isinstance(r, dict) and (p := normalize(r, default_author))]
    posts.sort(key=lambda p: p["engagement"], reverse=True)
    return posts


def load_file(path: str | Path, default_author: str = "You") -> list[dict]:
    """Load posts from a .csv/.json file, including LinkedIn's own Shares.csv export."""
    p = Path(path)
    return parse_text(p.read_text(encoding="utf-8-sig"), default_author)
