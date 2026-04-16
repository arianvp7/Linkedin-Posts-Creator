from __future__ import annotations

import json
import time
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types


def _load_env() -> None:
    load_dotenv(Path(__file__).parent.parent / ".env")


def _apify_token() -> str:
    _load_env()
    token = os.environ.get("APIFY_API_KEY", "")
    if not token:
        raise ValueError("APIFY_API_KEY not set in .env")
    return token


def _gemini_client() -> genai.Client:
    _load_env()
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY not set in .env")
    return genai.Client(api_key=key)


MODELS_CASCADE = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-flash-8b",
]


def _gemini_with_retry(client: genai.Client, model: str, contents: str, config: types.GenerateContentConfig, retries: int = 3) -> str:
    """Call Gemini with retries and model cascade on quota/overload errors."""
    models_to_try = [model] + [m for m in MODELS_CASCADE if m != model]

    for current_model in models_to_try:
        for attempt in range(retries):
            try:
                # Google Search grounding only works on specific models — strip it for fallbacks
                cfg = config
                if current_model not in ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"):
                    cfg = types.GenerateContentConfig(
                        temperature=getattr(config, "temperature", None),
                        system_instruction=getattr(config, "system_instruction", None),
                    )
                response = client.models.generate_content(
                    model=current_model,
                    contents=contents,
                    config=cfg,
                )
                print(f"Success with model: {current_model}")
                return response.text.strip()
            except Exception as e:
                msg = str(e)
                is_retryable = "503" in msg or "UNAVAILABLE" in msg or "overloaded" in msg.lower()
                is_quota = "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower()

                if is_quota:
                    print(f"Quota exceeded for {current_model}, trying next model…")
                    break  # move to next model immediately
                elif is_retryable and attempt < retries - 1:
                    wait = 8 * (attempt + 1)
                    print(f"Gemini {current_model} overloaded, retry in {wait}s…")
                    time.sleep(wait)
                else:
                    print(f"Model {current_model} failed: {msg[:100]}")
                    break  # try next model

    raise RuntimeError(
        "All Gemini models failed or hit quota limits. "
        "Please wait a few minutes for your quota to reset, or upgrade your Google AI Studio plan at https://ai.google.dev/pricing"
    )


def scrape_linkedin_profiles(urls: list[str]) -> list[dict]:
    """Scrape LinkedIn profiles via Apify and return sorted posts."""
    token = _apify_token()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    payload = {"urls": [{"url": u} for u in urls]}
    with httpx.Client(timeout=30) as client:
        resp = client.post(
            "https://api.apify.com/v2/acts/supreme_coder~linkedin-profile-scraper/runs",
            headers=headers,
            json=payload,
        )
        resp.raise_for_status()
        run_data = resp.json()

    run_id = run_data["data"]["id"]
    dataset_id = run_data["data"]["defaultDatasetId"]

    with httpx.Client(timeout=30) as client:
        for _ in range(120):
            time.sleep(5)
            status_resp = client.get(
                f"https://api.apify.com/v2/actor-runs/{run_id}",
                headers=headers,
            )
            status_resp.raise_for_status()
            status = status_resp.json()["data"]["status"]
            if status == "SUCCEEDED":
                break
            if status in ("FAILED", "ABORTED", "TIMED-OUT"):
                raise RuntimeError(f"Apify run {status}")

        items_resp = client.get(
            f"https://api.apify.com/v2/datasets/{dataset_id}/items",
            headers=headers,
        )
        items_resp.raise_for_status()
        items = items_resp.json()

    posts = []
    for item in items:
        author = item.get("fullName") or item.get("name", "Unknown")
        headline = item.get("headline", "")
        for post in item.get("posts", []):
            content = (post.get("text") or "")[:500]
            likes = post.get("numLikes", 0) or 0
            comments = post.get("numComments", 0) or 0
            reposts = post.get("numShares", 0) or 0
            posts.append({
                "author": author,
                "headline": headline,
                "content": content,
                "likes": likes,
                "comments": comments,
                "reposts": reposts,
                "date": post.get("date", ""),
                "engagement": likes + comments * 3,
            })

    posts.sort(key=lambda p: p["engagement"], reverse=True)
    return posts


def research_trends(posts: list[dict], topic: str) -> dict:
    """Use Gemini with Google Search grounding to analyze trends."""
    client = _gemini_client()

    top_posts = posts[:15]
    posts_text = "\n\n".join(
        f"Author: {p['author']} ({p['headline']})\n"
        f"Engagement: {p['likes']} likes, {p['comments']} comments, {p['reposts']} reposts\n"
        f"Content: {p['content']}"
        for p in top_posts
    )

    if top_posts:
        competitor_section = f"""Here are the top {len(top_posts)} competitor posts sorted by engagement:

{posts_text}

Use these posts as inspiration for what hooks, formats, and angles perform well."""
    else:
        competitor_section = "No competitor posts were provided. Use your Google Search grounding to find what's currently trending on LinkedIn for this topic."

    prompt = f"""You are a LinkedIn content strategist. Research what makes top-performing LinkedIn posts about "{topic}" using Google Search grounding.

{competitor_section}

Analyze and research:
1. What content hooks perform best for this topic? Give specific opening line examples.
2. What post formats work best (listicles, stories, hot takes, case studies)?
3. What specific topics and themes are trending right now in this space?
4. What tone and style gets the most engagement?
5. Key actionable insights a LinkedIn creator needs to outperform others on this topic.

Return a JSON object with EXACTLY these keys:
- "summary": 2-3 sentence overall analysis of what works for this topic
- "top_hooks": list of 5-7 specific hook patterns with real examples in quotes
- "best_formats": list of 4-5 top formats with a brief explanation each
- "trending_topics": list of 5-8 specific trending topics/themes
- "tone_insights": string describing what tone and style resonates most
- "key_takeaways": list of 5 actionable insights for a creator

Return ONLY valid JSON. No markdown fences. No explanation outside the JSON."""

    raw = _gemini_with_retry(
        client,
        model="gemini-1.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
        ),
    )

    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        trends = json.loads(raw)
    except json.JSONDecodeError:
        trends = {
            "summary": raw[:500] if raw else "Research completed.",
            "top_hooks": [],
            "best_formats": [],
            "trending_topics": [],
            "tone_insights": "",
            "key_takeaways": [],
        }

    return trends


def run_research(competitor_urls: list[str], topic: str) -> dict:
    """Full research pipeline: scrape + ground. Returns research_brief dict."""
    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)

    if competitor_urls:
        posts = scrape_linkedin_profiles(competitor_urls)
    else:
        posts = []

    trends = research_trends(posts, topic)

    brief = {
        "topic": topic,
        "competitors": posts,
        "top_posts": posts[:15],
        "trends_analysis": trends,
    }

    (output_dir / "research_brief.json").write_text(json.dumps(brief, indent=2))
    return brief
