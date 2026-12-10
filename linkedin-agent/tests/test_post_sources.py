"""Offline tests for the user-supplied reference posts (no network, no API keys)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools import post_sources as ps  # noqa: E402

LINKEDIN_EXPORT = (
    "Date,ShareLink,ShareCommentary,SharedUrl,MediaUrl,Visibility\n"
    '2026-03-01 10:00:00,https://www.linkedin.com/feed/update/urn:li:share:1,"First post, with a comma",,,MEMBER_NETWORK\n'
    "2026-03-05 09:00:00,https://www.linkedin.com/feed/update/urn:li:share:2,,,,MEMBER_NETWORK\n"
)


def test_linkedin_export_shares_csv_is_read_and_empty_rows_dropped():
    posts = ps.parse_text(LINKEDIN_EXPORT)
    assert len(posts) == 1
    p = posts[0]
    assert p["content"] == "First post, with a comma"
    assert p["author"] == "You"
    assert p["url"].endswith("share:1")
    assert (p["likes"], p["comments"], p["reposts"], p["engagement"]) == (0, 0, 0, 0)


def test_hand_compiled_csv_with_aliases_and_k_counts_sorted_by_engagement():
    text = "Name,Text,Reactions,Comments,Shares\nAna,low,10,0,0\nBo,high,1.2K,\"1,000\",5\n"
    posts = ps.parse_text(text)
    assert [p["author"] for p in posts] == ["Bo", "Ana"]
    assert posts[0]["likes"] == 1200 and posts[0]["comments"] == 1000 and posts[0]["reposts"] == 5
    assert posts[0]["engagement"] == 1200 + 3 * 1000  # same weighting as the original scraper


def test_json_list_and_posts_object_and_truncation():
    long = "x" * 900
    a = ps.parse_text(json.dumps([{"content": long, "likes": 3}]))
    b = ps.parse_text(json.dumps({"posts": [{"text": "hi", "likes": "-4"}]}))
    assert len(a[0]["content"]) == ps.MAX_CONTENT
    assert b[0]["likes"] == 0  # negative or junk counts never go below zero


def test_bad_input():
    assert ps.parse_text("") == []
    assert ps._count("n/a") == 0
    with pytest.raises(ValueError):
        ps.parse_text('{"posts": "nope"}')


def test_load_file_handles_bom(tmp_path):
    f = tmp_path / "Shares.csv"
    f.write_text("﻿" + LINKEDIN_EXPORT, encoding="utf-8")
    assert len(ps.load_file(f)) == 1


def test_no_scraper_or_network_code_left():
    root = Path(__file__).resolve().parent.parent
    code = "\n".join(p.read_text() for p in (root / "tools").glob("*.py"))
    assert "apify" not in code.lower()
    assert "linkedin-profile-scraper" not in code


def test_run_research_uses_supplied_posts(monkeypatch, tmp_path):
    from tools import research

    seen = {}

    def fake_trends(posts, topic):
        seen["posts"], seen["topic"] = posts, topic
        return {"top_hooks": [], "best_formats": [], "trending_topics": [], "tone_insights": "", "key_takeaways": []}

    monkeypatch.setattr(research, "research_trends", fake_trends)
    monkeypatch.setattr(research, "Path", lambda *_: tmp_path / "tools" / "research.py")
    brief = research.run_research("author,content,likes\nAna,hello,5\n", "AI PM")
    assert seen["topic"] == "AI PM" and seen["posts"][0]["author"] == "Ana"
    assert brief["top_posts"][0]["content"] == "hello"
    assert (tmp_path / "output" / "research_brief.json").exists()
