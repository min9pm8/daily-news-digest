"""Generic opencli wrapper — shells out to opencli CLI and parses JSON output."""

import json
import logging
import shutil
import subprocess

logger = logging.getLogger(__name__)

FIELD_MAPPINGS = {
    "hackernews": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: f"Score: {row.get('score', 0)} | Comments: {row.get('comments', 0)}",
        "popularity_fn": lambda row: row.get("score", 0) + row.get("comments", 0) * 2,
    },
    "reddit": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: f"Upvotes: {row.get('upvotes', 0)} | Comments: {row.get('comments', 0)}",
        "popularity_fn": lambda row: row.get("upvotes", 0) + row.get("comments", 0) * 2,
    },
    "bloomberg": {
        "title": "title",
        "url": "link",
        "snippet": "summary",
        "popularity_fn": lambda row: None,
    },
    "lobsters": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: f"Score: {row.get('score', 0)} | Comments: {row.get('comments', 0)} | Tags: {row.get('tags', '')}",
        "popularity_fn": lambda row: row.get("score", 0) + row.get("comments", 0) * 2,
    },
    "hf": {
        "title": "title",
        "url": lambda row: f"https://huggingface.co/papers/{row.get('id', '')}",
        "snippet": lambda row: f"Authors: {row.get('authors', '')} | Upvotes: {row.get('upvotes', 0)}",
        "popularity_fn": lambda row: row.get("upvotes", 0),
    },
    "arxiv": {
        "title": "title",
        "url": lambda row: f"https://arxiv.org/abs/{row.get('id', '')}",
        "snippet": lambda row: f"Authors: {row.get('authors', '')}",
        "popularity_fn": lambda row: None,
    },
    "google": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: row.get("source", ""),
        "popularity_fn": lambda row: None,
    },
    "google_trends": {
        "title": "title",
        "url": lambda row: "",
        "snippet": lambda row: f"Traffic: {row.get('traffic', '')}",
        "popularity_fn": lambda row: None,
    },
    "bbc": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: row.get("source", ""),
        "popularity_fn": lambda row: None,
    },
    "devto": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: f"Reactions: {row.get('reactions', 0)} | Comments: {row.get('comments', 0)} | Tags: {row.get('tags', '')}",
        "popularity_fn": lambda row: row.get("reactions", 0) + row.get("comments", 0) * 2,
    },
    "barchart": {
        "title": lambda row: row.get("symbol", row.get("title", "")),
        "url": lambda row: "",
        "snippet": lambda row: json.dumps({k: v for k, v in row.items() if k != "symbol"}, default=str),
        "popularity_fn": lambda row: None,
    },
    "reuters": {
        "title": "title",
        "url": "url",
        "snippet": lambda row: row.get("summary", row.get("description", "")),
        "popularity_fn": lambda row: None,
    },
}


def _get_site(command: list[str]) -> str:
    """Extract the site name from the opencli command.

    Most commands use the first arg (e.g., ['bloomberg', 'tech']).
    For 'google trends', use 'google_trends' to pick the right mapping.
    """
    if not command:
        return ""
    site = command[0]
    if site == "google" and len(command) > 1 and command[1] == "trends":
        return "google_trends"
    return site


def _get_field(row: dict, mapping, field_name: str) -> str:
    """Extract a field from a row using the mapping spec."""
    spec = mapping.get(field_name, "")
    if callable(spec):
        return spec(row)
    return row.get(spec, "")


def _is_related(title: str, snippet: str, keywords: list[str]) -> bool:
    """Check if article matches any keyword."""
    text = (title + " " + snippet).lower()
    return any(kw.lower() in text for kw in keywords)


def fetch_articles(
    command: list[str],
    source_name: str,
    keywords: list[str],
    lookback_hours: int = 24,
) -> list[dict]:
    """Fetch articles via opencli CLI and return standardized article dicts."""
    if not shutil.which("opencli"):
        logger.error("opencli is not installed or not in PATH")
        return []

    full_cmd = ["opencli"] + command + ["--format", "json"]

    try:
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        logger.error(f"opencli timed out for {source_name}: {' '.join(full_cmd)}")
        return []
    except (FileNotFoundError, OSError) as e:
        logger.error(f"opencli binary not available for {source_name}: {e}")
        return []

    if result.returncode != 0:
        logger.error(f"opencli failed for {source_name} (exit {result.returncode}): {result.stderr}")
        return []

    stdout = result.stdout.strip()
    if not stdout:
        logger.warning(f"opencli returned empty output for {source_name}")
        return []

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        logger.error(f"opencli JSON parse failed for {source_name}: {e}")
        return []

    if not isinstance(data, list):
        logger.warning(f"opencli returned non-list for {source_name}: {type(data)}")
        return []

    site = _get_site(command)
    mapping = FIELD_MAPPINGS.get(site, FIELD_MAPPINGS.get("google"))

    articles = []
    for row in data:
        title = str(_get_field(row, mapping, "title"))
        url = str(_get_field(row, mapping, "url"))
        snippet = str(_get_field(row, mapping, "snippet"))

        if not title:
            continue

        if not _is_related(title, snippet, keywords):
            continue

        popularity_fn = mapping.get("popularity_fn", lambda r: None)
        popularity = popularity_fn(row)

        articles.append({
            "title": title,
            "url": url,
            "source_name": source_name,
            "published_date": row.get("published", row.get("date", "")),
            "snippet": snippet[:500] if snippet else "",
            "popularity_score": popularity,
        })

    logger.info(f"Fetched {len(articles)} articles from {source_name} via opencli")
    return articles
