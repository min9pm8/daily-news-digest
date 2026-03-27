import logging
import time
from datetime import datetime, timezone, timedelta
from time import mktime

import feedparser
import requests

from config import AI_KEYWORDS, MAX_SNIPPET_LENGTH

logger = logging.getLogger(__name__)

HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"


def _is_related(title: str, keywords: list[str]) -> bool:
    text = title.lower()
    return any(kw in text for kw in keywords)


def _fetch_via_rss_fallback(fallback_url: str, source_name: str, lookback_hours: int) -> list[dict]:
    logger.info(f"Trying HN RSS fallback: {fallback_url}")
    feed = feedparser.parse(fallback_url)
    if feed.get("bozo", False):
        logger.warning("HN RSS fallback returned malformed feed")
        return []

    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    articles = []
    for entry in feed.get("entries", []):
        parsed = entry.get("published_parsed")
        if parsed:
            published = datetime.fromtimestamp(mktime(parsed), tz=timezone.utc)
            if published < cutoff:
                continue
        else:
            published = None

        articles.append({
            "title": entry.get("title", ""),
            "url": entry.get("link", ""),
            "source_name": source_name,
            "published_date": published.isoformat() if published else None,
            "snippet": entry.get("summary", "")[:MAX_SNIPPET_LENGTH],
        })

    logger.info(f"HN RSS fallback returned {len(articles)} stories")
    return articles


def fetch_hackernews(
    url: str,
    source_name: str,
    max_stories: int = 50,
    lookback_hours: int = 24,
    request_delay: float = 0,
    fallback_url: str | None = None,
    keywords: list[str] | None = None,
) -> list[dict]:
    kw = keywords or AI_KEYWORDS
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code != 200:
            logger.error(f"HN API returned {resp.status_code}")
            if fallback_url:
                return _fetch_via_rss_fallback(fallback_url, source_name, lookback_hours)
            return []
        story_ids = resp.json()[:max_stories]
    except Exception as e:
        logger.error(f"Failed to fetch HN top stories: {e}")
        if fallback_url:
            return _fetch_via_rss_fallback(fallback_url, source_name, lookback_hours)
        return []

    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    articles = []

    for story_id in story_ids:
        try:
            resp = requests.get(HN_ITEM_URL.format(story_id), timeout=10)
            if resp.status_code != 200:
                continue
            story = resp.json()
        except Exception:
            continue

        if story is None or story.get("type") != "story":
            continue

        title = story.get("title", "")
        if not _is_related(title, kw):
            continue

        story_time = datetime.fromtimestamp(story.get("time", 0), tz=timezone.utc)
        if story_time < cutoff:
            continue

        score = story.get("score", 0)
        comments = story.get("descendants", 0)
        articles.append({
            "title": title,
            "url": story.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
            "source_name": source_name,
            "published_date": story_time.isoformat(),
            "snippet": f"Score: {score} | Comments: {comments}",
            "popularity_score": score + comments * 2,
        })

    logger.info(f"Fetched {len(articles)} AI stories from HN")
    return articles
