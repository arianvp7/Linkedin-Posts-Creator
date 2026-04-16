from __future__ import annotations

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


def _load_env() -> None:
    load_dotenv(Path(__file__).parent.parent / ".env")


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


def _generate_with_retry(client: genai.Client, model: str, contents: str, config: types.GenerateContentConfig, retries: int = 3) -> str:
    models_to_try = [model] + [m for m in MODELS_CASCADE if m != model]

    for current_model in models_to_try:
        for attempt in range(retries):
            try:
                response = client.models.generate_content(
                    model=current_model,
                    contents=contents,
                    config=config,
                )
                print(f"Writer success with model: {current_model}")
                return response.text.strip()
            except Exception as e:
                msg = str(e)
                is_quota = "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower()
                is_retryable = "503" in msg or "UNAVAILABLE" in msg or "overloaded" in msg.lower()

                if is_quota:
                    print(f"Quota exceeded for {current_model}, trying next model…")
                    break
                elif is_retryable and attempt < retries - 1:
                    wait = 8 * (attempt + 1)
                    print(f"Writer {current_model} overloaded, retry in {wait}s…")
                    time.sleep(wait)
                else:
                    print(f"Writer {current_model} failed: {msg[:100]}")
                    break

    raise RuntimeError(
        "All Gemini models failed or hit quota limits. "
        "Please wait a few minutes and try again, or upgrade your Google AI Studio plan at https://ai.google.dev/pricing"
    )


TONE_DESCRIPTIONS = {
    "thought_leader": "authoritative, visionary, forward-thinking, backed by data and experience",
    "casual_expert": "conversational, relatable, expert knowledge delivered in everyday language",
    "educational": "clear, structured, teaching-focused, breaking down complex ideas simply",
    "corporate": "professional, formal, polished, brand-safe",
    "motivational": "inspiring, energetic, action-oriented, empowering the reader",
}


def write_posts(
    research_brief: dict,
    user_profile: dict,
    topic: str,
    post_count: int = 3,
) -> list[dict]:
    """Generate LinkedIn posts using Gemini based on research and user profile."""
    client = _gemini_client()

    custom_tone = user_profile.get("custom_tone", "").strip()
    if custom_tone:
        tone_desc = custom_tone
    else:
        tone_key = user_profile.get("tone", "thought_leader")
        tone_desc = TONE_DESCRIPTIONS.get(tone_key, tone_key)

    pillars = user_profile.get("content_pillars", [])
    if isinstance(pillars, str):
        pillars = [p.strip() for p in pillars.splitlines() if p.strip()]

    trends = research_brief.get("trends_analysis", {})
    top_posts = research_brief.get("top_posts", [])[:5]

    top_posts_text = "\n\n".join(
        f"- [{p['author']}] {p['content'][:200]}... (engagement: {p['engagement']})"
        for p in top_posts
    ) or "No competitor posts available."

    system_instruction = f"""You are a LinkedIn ghostwriter for {user_profile.get('name', 'the user')}.

Their profile:
- Role: {user_profile.get('role', 'Professional')}
- Industry: {user_profile.get('industry', 'Business')}
- Target audience: {user_profile.get('audience', 'Professionals')}
- Tone: {tone_desc}
- Content pillars: {', '.join(pillars) if pillars else 'General professional content'}

Write posts that sound authentic, human, and engaging — not AI-generated corporate fluff."""

    prompt = f"""Write {post_count} high-performing LinkedIn posts about: "{topic}"

RESEARCH INSIGHTS:
{json.dumps(trends, indent=2)}

TOP COMPETITOR POSTS FOR INSPIRATION:
{top_posts_text}

REQUIREMENTS FOR EACH POST:
- Hook: first line must stop the scroll. Use a bold statement, surprising stat, or personal story opener.
- Body: 3-8 short paragraphs. Use line breaks. No walls of text.
- CTA: end with a genuine question or clear call to action.
- Hashtags: 3-5 relevant hashtags.
- Vary the formats across posts: use story, listicle, hot_take, case_study, carousel_outline, or how_to.
- Schedule across the week for best reach.

Return ONLY a JSON array of {post_count} post objects. Each object must have exactly these keys:
- "day": posting day (e.g. "Monday", "Wednesday")
- "time": best posting time (e.g. "8:00 AM")
- "format": one of: story, listicle, hot_take, case_study, carousel_outline, how_to
- "hook": the first line / opening sentence only
- "body": full post body (without the hook line, without hashtags)
- "cta": the call-to-action sentence
- "hashtags": array of hashtag strings (with # prefix)
- "rationale": 1-2 sentences explaining why this post approach was chosen
- "competitor_note": which competitor or post inspired this, or "Original angle"

No markdown. No explanation. Just the JSON array."""

    raw = _generate_with_retry(
        client,
        model="gemini-1.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.9,
        ),
    )

    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        posts = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Gemini returned invalid JSON for posts: {e}\n\nRaw response:\n{raw[:500]}")

    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)
    (output_dir / "posts.json").write_text(json.dumps(posts, indent=2))

    return posts
