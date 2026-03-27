import logging
from datetime import datetime, timezone, timedelta
from time import mktime

import feedparser

from config import AI_KEYWORDS, MAX_SNIPPET_LENGTH

logger = logging.getLogger(__name__)


def _is_related(title: str, summary: str, keywords: list[str]) -> bool:
    text = (title + " " + summary).lower()
    return any(kw in text for kw in keywords)


def _parse_published(entry) -> datetime | None:
    parsed = entry.get("published_parsed")
    if parsed is None:
        return None
    try:
        return datetime.fromtimestamp(mktime(parsed), tz=timezone.utc)
    except (ValueError, OverflowError):
        return None


def fetch_rss(url: str, source_name: str, lookback_hours: int = 24,
              keywords: list[str] | None = None) -> list[dict]:
    kw = keywords or AI_KEYWORDS
    feed = feedparser.parse(url)

    if feed.get("bozo", False):
        logger.warning(f"Malformed feed from {source_name}: {url}")
        return []

    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    articles = []

    for entry in feed.get("entries", []):
        published = _parse_published(entry)
        if published is not None and published < cutoff:
            continue

        title = entry.get("title", "")
        summary = entry.get("summary", "")

        if not _is_related(title, summary, kw):
            continue

        snippet = summary[:MAX_SNIPPET_LENGTH] if summary else ""

        articles.append({
            "title": title,
            "url": entry.get("link", ""),
            "source_name": source_name,
            "published_date": published.isoformat() if published else None,
            "snippet": snippet,
        })

    logger.info(f"Fetched {len(articles)} articles from {source_name}")
    return articles
