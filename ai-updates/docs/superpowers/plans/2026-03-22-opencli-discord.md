# OpenCLI Sources + Discord Delivery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add opencli as a generic source type, replace Reddit fetcher with opencli, add new sources (Bloomberg, Lobsters, HuggingFace, arXiv, Google News, DevTo), and deliver digests to Discord via webhooks.

**Architecture:** New `sources/opencli.py` wraps `opencli <cmd> --format json` via subprocess, mapping JSON output to standard article dicts. `discord_webhook.py` POSTs formatted markdown to per-profile webhook URLs (from env vars). `fetch.py` orchestrator gains an `opencli` branch and Discord delivery call after writing.

**Tech Stack:** Python 3, subprocess, urllib.request (Discord webhooks), existing Ollama/feedparser/requests stack unchanged.

**Prerequisite:** Cookie-based opencli commands (reddit, barchart, reuters) require the Chrome browser extension. Run `opencli doctor` to verify. Public commands (bloomberg, lobsters, hf, arxiv, devto, google news/trends) work without it.

---

## File Structure

| File | Action | Responsibility |
|------|--------|----------------|
| `sources/opencli.py` | Create | Generic opencli subprocess wrapper, JSON parsing, field mapping, keyword filtering |
| `discord_webhook.py` | Create | Discord webhook POST, markdown chunking |
| `config.py` | Modify | Add opencli sources to profiles, add DISCORD_WEBHOOKS from env vars, replace reddit entries |
| `fetch.py` | Modify | Add opencli branch in dispatcher, add Discord delivery call, remove reddit import |
| `sources/reddit.py` | Delete | Replaced by opencli reddit |
| `tests/test_opencli.py` | Create | Unit tests for opencli wrapper |
| `tests/test_discord_webhook.py` | Create | Unit tests for Discord delivery |
| `tests/test_fetch.py` | Modify | Update mocks for opencli + Discord |
| `tests/test_reddit.py` | Delete | Replaced by test_opencli.py reddit tests |

---

### Task 1: Create `sources/opencli.py` — Core wrapper with field mappings

**Files:**
- Create: `sources/opencli.py`
- Test: `tests/test_opencli.py`

- [ ] **Step 1: Write failing tests for the opencli wrapper**

Create `tests/test_opencli.py` with tests for JSON parsing across all source types:

```python
import json
import subprocess
from unittest.mock import patch, MagicMock

import pytest

from sources.opencli import fetch_articles, FIELD_MAPPINGS


# --- Field mapping tests ---

def _mock_subprocess(json_data, returncode=0):
    """Helper to mock subprocess.run with JSON output."""
    result = MagicMock()
    result.stdout = json.dumps(json_data)
    result.returncode = returncode
    return result


@patch("sources.opencli.subprocess.run")
def test_fetch_hackernews_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"rank": 1, "title": "AI Breakthrough", "score": 200, "author": "user1", "comments": 50,
         "url": "https://example.com/ai"},
        {"rank": 2, "title": "Cooking Tips", "score": 100, "author": "user2", "comments": 30,
         "url": "https://example.com/cook"},
    ])
    articles = fetch_articles(
        command=["hackernews", "top", "--limit", "20"],
        source_name="hackernews",
        keywords=["ai", "machine learning"],
    )
    assert len(articles) == 1  # "Cooking Tips" filtered out
    assert articles[0]["title"] == "AI Breakthrough"
    assert articles[0]["url"] == "https://example.com/ai"
    assert articles[0]["popularity_score"] == 200 + 50 * 2  # score + comments*2
    assert articles[0]["source_name"] == "hackernews"


@patch("sources.opencli.subprocess.run")
def test_fetch_bloomberg_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"title": "Markets Rally", "summary": "Stocks rose sharply.",
         "link": "https://bloomberg.com/article1", "mediaLinks": []},
    ])
    articles = fetch_articles(
        command=["bloomberg", "markets"],
        source_name="bloomberg_markets",
        keywords=["stock", "market", "rally"],
    )
    assert len(articles) == 1
    assert articles[0]["url"] == "https://bloomberg.com/article1"
    assert articles[0]["snippet"] == "Stocks rose sharply."
    assert articles[0]["popularity_score"] is None


@patch("sources.opencli.subprocess.run")
def test_fetch_lobsters_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"rank": 1, "title": "AI Tool Released", "score": 45, "author": "dev",
         "comments": 15, "tags": "ai", "url": "https://lobste.rs/s/abc"},
    ])
    articles = fetch_articles(
        command=["lobsters", "tag", "ai"],
        source_name="lobsters_ai",
        keywords=["ai"],
    )
    assert len(articles) == 1
    assert articles[0]["popularity_score"] == 45 + 15 * 2


@patch("sources.opencli.subprocess.run")
def test_fetch_hf_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"rank": 1, "id": "2603.12345", "title": "Efficient AI Reasoning",
         "upvotes": 134, "authors": "Alice, Bob"},
    ])
    articles = fetch_articles(
        command=["hf", "top"],
        source_name="huggingface_papers",
        keywords=["ai", "reasoning"],
    )
    assert len(articles) == 1
    assert articles[0]["url"] == "https://huggingface.co/papers/2603.12345"
    assert articles[0]["popularity_score"] == 134


@patch("sources.opencli.subprocess.run")
def test_fetch_devto_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"rank": 1, "title": "AI Dev Tools", "author": "dev1", "reactions": 10,
         "comments": 5, "tags": "ai, devops", "url": "https://dev.to/post1"},
    ])
    articles = fetch_articles(
        command=["devto", "top"],
        source_name="devto",
        keywords=["ai"],
    )
    assert len(articles) == 1
    assert articles[0]["popularity_score"] == 10 + 5 * 2


@patch("sources.opencli.subprocess.run")
def test_fetch_google_news_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"title": "AI Policy Update - Reuters", "source": "Reuters",
         "date": "Mon, 22 Mar 2026 10:00:00 GMT",
         "url": "https://news.google.com/articles/abc"},
    ])
    articles = fetch_articles(
        command=["google", "news", "artificial intelligence"],
        source_name="google_news_ai",
        keywords=["ai", "policy"],
    )
    assert len(articles) == 1
    assert articles[0]["popularity_score"] is None


@patch("sources.opencli.subprocess.run")
def test_fetch_arxiv_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"id": "2603.99999", "title": "AI Security Framework",
         "authors": "Alice, Bob", "published": "2026-03-22"},
    ])
    articles = fetch_articles(
        command=["arxiv", "search", "AI security"],
        source_name="arxiv_ai_sec",
        keywords=["ai", "security"],
    )
    assert len(articles) == 1
    assert articles[0]["url"] == "https://arxiv.org/abs/2603.99999"


@patch("sources.opencli.subprocess.run")
def test_fetch_google_trends_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"title": "nvidia stock", "traffic": "5000+",
         "date": "Sun, 22 Mar 2026 18:20:00 -0700"},
    ])
    articles = fetch_articles(
        command=["google", "trends"],
        source_name="google_trends",
        keywords=["stock", "nvidia"],
    )
    assert len(articles) == 1
    assert "5000+" in articles[0]["snippet"]


@patch("sources.opencli.subprocess.run")
def test_fetch_bbc_maps_fields(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"title": "AI Regulation Advances", "source": "BBC",
         "date": "Mon, 22 Mar 2026 10:00:00 GMT",
         "url": "https://bbc.com/news/tech"},
    ])
    articles = fetch_articles(
        command=["bbc", "news"],
        source_name="bbc_news",
        keywords=["ai", "regulation"],
    )
    assert len(articles) == 1


# --- Keyword filtering ---

@patch("sources.opencli.subprocess.run")
def test_keyword_filtering_excludes_irrelevant(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"rank": 1, "title": "Cat Videos", "score": 500, "author": "x",
         "comments": 200, "url": "https://example.com/cats"},
        {"rank": 2, "title": "New AI Model", "score": 100, "author": "y",
         "comments": 50, "url": "https://example.com/ai"},
    ])
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai", "machine learning"],
    )
    assert len(articles) == 1
    assert articles[0]["title"] == "New AI Model"


# --- Error handling ---

@patch("sources.opencli.subprocess.run")
def test_timeout_returns_empty(mock_run):
    mock_run.side_effect = subprocess.TimeoutExpired(cmd="opencli", timeout=30)
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai"],
    )
    assert articles == []


@patch("sources.opencli.subprocess.run")
def test_bad_json_returns_empty(mock_run):
    result = MagicMock()
    result.stdout = "not valid json"
    result.returncode = 0
    mock_run.return_value = result
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai"],
    )
    assert articles == []


@patch("sources.opencli.subprocess.run")
def test_nonzero_exit_returns_empty(mock_run):
    result = MagicMock()
    result.stdout = ""
    result.stderr = "Error: something broke"
    result.returncode = 1
    mock_run.return_value = result
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai"],
    )
    assert articles == []


@patch("sources.opencli.shutil.which", return_value=None)
def test_opencli_not_installed_returns_empty(mock_which):
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai"],
    )
    assert articles == []


# --- Reddit via opencli ---

@patch("sources.opencli.subprocess.run")
def test_fetch_reddit_via_opencli(mock_run):
    mock_run.return_value = _mock_subprocess([
        {"title": "New AI Paper", "author": "researcher", "upvotes": 500,
         "comments": 120, "url": "https://reddit.com/r/MachineLearning/abc"},
    ])
    articles = fetch_articles(
        command=["reddit", "subreddit", "MachineLearning", "--sort", "top", "--time", "day"],
        source_name="reddit_ml",
        keywords=["ai", "machine learning"],
    )
    assert len(articles) == 1
    assert articles[0]["popularity_score"] == 500 + 120 * 2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest tests/test_opencli.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'sources.opencli'`

- [ ] **Step 3: Implement `sources/opencli.py`**

```python
"""Generic opencli wrapper — shells out to opencli CLI and parses JSON output."""

import json
import logging
import shutil
import subprocess

logger = logging.getLogger(__name__)

# Map opencli site → how to extract standard article fields from JSON output.
# Each mapping: {field_name: json_key} or {field_name: callable(row) -> value}
# "popularity_fn" returns popularity_score or None.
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
    # Disambiguate google subcommands that need different field mappings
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
    mapping = FIELD_MAPPINGS.get(site, FIELD_MAPPINGS.get("google"))  # default fallback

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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest tests/test_opencli.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add sources/opencli.py tests/test_opencli.py
git commit -m "feat: add generic opencli source wrapper with field mappings"
```

---

### Task 2: Create `discord_webhook.py` — Webhook delivery module

**Files:**
- Create: `discord_webhook.py`
- Test: `tests/test_discord_webhook.py`

- [ ] **Step 1: Write failing tests for Discord delivery**

Create `tests/test_discord_webhook.py`:

```python
import json
from unittest.mock import patch, MagicMock, call

import pytest

from discord_webhook import send_digest, _chunk_message


# --- Chunking tests ---

def test_chunk_short_message():
    text = "Short message"
    chunks = _chunk_message(text, max_len=2000)
    assert chunks == ["Short message"]


def test_chunk_splits_on_separator():
    section1 = "## Morning\n\n### 1. Story\nSummary\n[Source](url)"
    section2 = "## Evening\n\n### 1. Story\nSummary\n[Source](url)"
    text = f"{section1}\n\n---\n\n{section2}"
    chunks = _chunk_message(text, max_len=80)
    assert len(chunks) == 2
    assert "Morning" in chunks[0]
    assert "Evening" in chunks[1]


def test_chunk_splits_on_newline_if_section_too_long():
    lines = [f"Line {i}: " + "x" * 50 for i in range(50)]
    text = "\n".join(lines)
    chunks = _chunk_message(text, max_len=200)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 200


def test_chunk_handles_single_long_line():
    text = "x" * 3000
    chunks = _chunk_message(text, max_len=2000)
    assert len(chunks) == 2
    assert len(chunks[0]) == 2000
    assert len(chunks[1]) == 1000


# --- Webhook POST tests ---

@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_posts_to_webhook(mock_urlopen):
    mock_response = MagicMock()
    mock_response.status = 204
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)
    mock_urlopen.return_value = mock_response

    with patch.dict("os.environ", {"DISCORD_WEBHOOK_AI": "https://discord.com/api/webhooks/test/token"}):
        send_digest("ai", "## Morning\n\n### 1. AI News\nSummary.\n[Source](url)")

    mock_urlopen.assert_called_once()
    req = mock_urlopen.call_args[0][0]
    body = json.loads(req.data)
    assert body["username"] == "AI Updates"
    assert "AI News" in body["content"]


@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_skips_empty_webhook(mock_urlopen):
    with patch.dict("os.environ", {"DISCORD_WEBHOOK_AI": ""}):
        send_digest("ai", "Some content")
    mock_urlopen.assert_not_called()


@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_skips_missing_webhook(mock_urlopen):
    with patch.dict("os.environ", {}, clear=True):
        send_digest("ai", "Some content")
    mock_urlopen.assert_not_called()


@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_chunks_long_message(mock_urlopen):
    mock_response = MagicMock()
    mock_response.status = 204
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)
    mock_urlopen.return_value = mock_response

    long_content = "\n\n---\n\n".join([f"## Section {i}\n\n" + "x" * 500 for i in range(10)])

    with patch.dict("os.environ", {"DISCORD_WEBHOOK_AI": "https://discord.com/api/webhooks/test/token"}):
        send_digest("ai", long_content)

    assert mock_urlopen.call_count > 1  # Multiple chunks sent


@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_logs_error_on_failure(mock_urlopen):
    mock_urlopen.side_effect = Exception("Connection refused")

    with patch.dict("os.environ", {"DISCORD_WEBHOOK_AI": "https://discord.com/api/webhooks/test/token"}):
        # Should not raise — errors are logged, not propagated
        send_digest("ai", "Some content")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest tests/test_discord_webhook.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'discord_webhook'`

- [ ] **Step 3: Implement `discord_webhook.py`**

```python
"""Discord webhook delivery for daily news digests."""

import json
import logging
import os
import urllib.request

logger = logging.getLogger(__name__)

# Profile name → display name for webhook username
PROFILE_DISPLAY_NAMES = {
    "ai": "AI Updates",
    "aisec": "AI Security Updates",
    "stocks": "Stock Market Updates",
    "finance": "Finance & Investment Updates",
    "tech": "Technology Updates",
}


def _get_webhook_url(profile_name: str) -> str:
    """Get Discord webhook URL from environment variable."""
    env_key = f"DISCORD_WEBHOOK_{profile_name.upper()}"
    return os.environ.get(env_key, "")


def _chunk_message(text: str, max_len: int = 2000) -> list[str]:
    """Split text into chunks that fit Discord's message limit.

    Strategy: split on section separators (---) first, then on newlines,
    then hard-cut if a single line exceeds max_len.
    """
    if len(text) <= max_len:
        return [text]

    # First try splitting on section separators
    sections = text.split("\n\n---\n\n")
    if len(sections) > 1:
        chunks = []
        current = ""
        for section in sections:
            candidate = f"{current}\n\n---\n\n{section}" if current else section
            if len(candidate) <= max_len:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                # If this single section fits, start a new chunk with it
                if len(section) <= max_len:
                    current = section
                else:
                    # Section itself is too long, split by newlines
                    chunks.extend(_split_by_newlines(section, max_len))
                    current = ""
        if current:
            chunks.append(current)
        return chunks

    # No section separators — split by newlines
    return _split_by_newlines(text, max_len)


def _split_by_newlines(text: str, max_len: int) -> list[str]:
    """Split text on newline boundaries to fit max_len."""
    lines = text.split("\n")
    chunks = []
    current = ""
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) <= max_len:
            current = candidate
        else:
            if current:
                chunks.append(current)
            # If a single line exceeds max_len, hard-cut it
            if len(line) <= max_len:
                current = line
            else:
                while line:
                    chunks.append(line[:max_len])
                    line = line[max_len:]
                current = ""
    if current:
        chunks.append(current)
    return chunks


def send_digest(profile_name: str, markdown_text: str) -> None:
    """POST the formatted markdown digest to the profile's Discord webhook."""
    webhook_url = _get_webhook_url(profile_name)
    if not webhook_url:
        logger.debug(f"No Discord webhook configured for {profile_name}")
        return

    display_name = PROFILE_DISPLAY_NAMES.get(profile_name, profile_name)
    chunks = _chunk_message(markdown_text)

    for i, chunk in enumerate(chunks):
        payload = json.dumps({
            "username": display_name,
            "content": chunk,
        }).encode("utf-8")

        req = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req) as resp:
                logger.debug(f"Discord chunk {i+1}/{len(chunks)} sent for {profile_name} (status {resp.status})")
        except Exception as e:
            logger.error(f"Discord delivery failed for {profile_name} chunk {i+1}: {e}")
            return  # Don't send remaining chunks if one fails
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest tests/test_discord_webhook.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add discord_webhook.py tests/test_discord_webhook.py
git commit -m "feat: add Discord webhook delivery module"
```

---

### Task 3: Update `config.py` — Add opencli sources and Discord webhook config

**Files:**
- Modify: `config.py:1-575`

Discord webhook URLs are handled internally by `discord_webhook.py` via `os.environ.get()` — no config.py changes needed for webhooks.

- [ ] **Step 1: Replace reddit sources with opencli in AI profile**

Replace the three reddit source entries in the `ai` profile (lines 132-155) with:

```python
            {
                "name": "reddit_artificial",
                "type": "opencli",
                "command": ["reddit", "subreddit", "artificial", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_ml",
                "type": "opencli",
                "command": ["reddit", "subreddit", "MachineLearning", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_localllama",
                "type": "opencli",
                "command": ["reddit", "subreddit", "LocalLLaMA", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
```

- [ ] **Step 2: Add new opencli sources to AI profile**

After the reddit entries, add:

```python
            # --- opencli sources ---
            {
                "name": "huggingface_papers",
                "type": "opencli",
                "command": ["hf", "top", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "arxiv_opencli",
                "type": "opencli",
                "command": ["arxiv", "search", "artificial intelligence", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "lobsters_ai",
                "type": "opencli",
                "command": ["lobsters", "tag", "ai", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_ai",
                "type": "opencli",
                "command": ["google", "news", "artificial intelligence", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "bloomberg_tech",
                "type": "opencli",
                "command": ["bloomberg", "tech", "--limit", "10"],
                "request_delay": 3.0,
            },
```

- [ ] **Step 3: Replace reddit and add opencli sources to aisec profile**

Replace the reddit entry (lines 259-265) and add new sources:

```python
            {
                "name": "reddit_aisafety",
                "type": "opencli",
                "command": ["reddit", "subreddit", "aisafety", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "lobsters_security",
                "type": "opencli",
                "command": ["lobsters", "tag", "security", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "arxiv_aisec",
                "type": "opencli",
                "command": ["arxiv", "search", "AI security", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_aisec",
                "type": "opencli",
                "command": ["google", "news", "AI security", "--limit", "10"],
                "request_delay": 3.0,
            },
```

- [ ] **Step 4: Replace reddit and add opencli sources to stocks profile**

Replace the reddit entries (lines 336-350) and add new sources:

```python
            {
                "name": "reddit_stocks",
                "type": "opencli",
                "command": ["reddit", "subreddit", "stocks", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_wallstreetbets",
                "type": "opencli",
                "command": ["reddit", "subreddit", "wallstreetbets", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "bloomberg_markets",
                "type": "opencli",
                "command": ["bloomberg", "markets", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_trends_stocks",
                "type": "opencli",
                "command": ["google", "trends"],
                "request_delay": 3.0,
            },
            {
                "name": "reuters_stocks",
                "type": "opencli",
                "command": ["reuters", "search", "stock market", "--limit", "10"],
                "request_delay": 3.0,
            },
```

Note: `reddit_investing` renamed to `reddit_wallstreetbets` per design spec. Barchart flow requires browser extension — add later when available.

- [ ] **Step 5: Replace reddit and add opencli sources to finance profile**

Replace the reddit entries (lines 437-451) and add new sources:

```python
            {
                "name": "reddit_personalfinance",
                "type": "opencli",
                "command": ["reddit", "subreddit", "personalfinance", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_economics",
                "type": "opencli",
                "command": ["reddit", "subreddit", "economics", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "bloomberg_economics",
                "type": "opencli",
                "command": ["bloomberg", "economics", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "bloomberg_markets_finance",
                "type": "opencli",
                "command": ["bloomberg", "markets", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "reuters_finance",
                "type": "opencli",
                "command": ["reuters", "search", "economy finance", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_finance",
                "type": "opencli",
                "command": ["google", "news", "finance economy", "--limit", "10"],
                "request_delay": 3.0,
            },
```

- [ ] **Step 6: Replace reddit and add opencli sources to tech profile**

Replace the reddit entries (lines 536-551) and add new sources:

```python
            {
                "name": "reddit_technology",
                "type": "opencli",
                "command": ["reddit", "subreddit", "technology", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            {
                "name": "reddit_programming",
                "type": "opencli",
                "command": ["reddit", "subreddit", "programming", "--sort", "top", "--time", "day", "--limit", "25"],
                "request_delay": 3.0,
            },
            # --- opencli sources ---
            {
                "name": "lobsters_hot",
                "type": "opencli",
                "command": ["lobsters", "hot", "--limit", "15"],
                "request_delay": 3.0,
            },
            {
                "name": "bloomberg_tech_general",
                "type": "opencli",
                "command": ["bloomberg", "tech", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "devto_top",
                "type": "opencli",
                "command": ["devto", "top", "--limit", "10"],
                "request_delay": 3.0,
            },
            {
                "name": "google_news_tech",
                "type": "opencli",
                "command": ["google", "news", "technology", "--limit", "10"],
                "request_delay": 3.0,
            },
```

- [ ] **Step 7: Run all tests to check nothing is broken**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest -v`
Expected: All existing tests still pass (reddit tests may fail — that's expected, they'll be removed next)

- [ ] **Step 8: Commit**

```bash
git add config.py
git commit -m "feat: add opencli sources and Discord webhook config to all profiles"
```

---

### Task 4: Update `fetch.py` — Add opencli dispatch and Discord delivery

**Files:**
- Modify: `fetch.py:1-186`

- [ ] **Step 1: Update imports in `fetch.py`**

Replace line 21 (`from sources.reddit import fetch_reddit`) with:

```python
from sources.opencli import fetch_articles as fetch_opencli
```

Add after line 23:

```python
from discord_webhook import send_digest
```

- [ ] **Step 2: Add opencli branch to `_fetch_all_sources`**

Replace the `elif source["type"] == "reddit":` block (lines 86-93) with:

```python
            elif source["type"] == "opencli":
                articles = fetch_opencli(
                    command=source["command"],
                    source_name=name,
                    keywords=keywords,
                    lookback_hours=LOOKBACK_HOURS,
                )
```

- [ ] **Step 3: Add Discord delivery to `run()` function**

After the `write_siri_copy` call (line 169), add:

```python
    # Send to Discord (send_digest handles missing/empty webhook URLs internally)
    try:
        content = note_path.read_text()
        send_digest(profile_name, content)
    except Exception as e:
        logger.error(f"Discord delivery failed for {profile_name}: {e}")
```

- [ ] **Step 4: Update `tests/test_fetch.py` to mock opencli and Discord**

Update all three test functions to add the `send_digest` mock (needed since `fetch.py` now imports it). Add `@patch("fetch.send_digest")` as the outermost decorator to each test:

```python
from unittest.mock import patch, MagicMock, call

@patch("fetch.send_digest")
@patch("fetch.write_siri_copy")
@patch("fetch.write_updates")
@patch("fetch.summarize_articles")
@patch("fetch._fetch_all_sources")
@patch("fetch._extract_covered_titles")
def test_run_end_to_end(mock_extract, mock_fetch_all, mock_summarize, mock_write, mock_siri, mock_discord, tmp_path):
    mock_extract.return_value = []
    mock_fetch_all.return_value = [
        {"title": "AI News", "url": "https://example.com", "source_name": "test", "snippet": "Test"},
    ]
    mock_summarize.return_value = [
        {"title": "AI News", "summary": "Summary.", "url": "https://example.com"},
    ]
    note = tmp_path / "note.md"
    note.write_text("test content")
    mock_write.return_value = note

    run(vault_path=tmp_path, profile_name="ai")

    mock_fetch_all.assert_called_once()
    mock_summarize.assert_called_once()
    mock_write.assert_called_once()
    write_call = mock_write.call_args
    assert write_call.kwargs.get("note_title") == "AI Updates"


@patch("fetch.send_digest")
@patch("fetch.write_siri_copy")
@patch("fetch.write_updates")
@patch("fetch.summarize_articles")
@patch("fetch._fetch_all_sources")
@patch("fetch._extract_covered_titles")
def test_run_writes_failure_when_no_sources(mock_extract, mock_fetch_all, mock_summarize, mock_write, mock_siri, mock_discord, tmp_path):
    mock_extract.return_value = []
    mock_fetch_all.return_value = []
    mock_summarize.return_value = []
    mock_write.return_value = tmp_path / "note.md"

    run(vault_path=tmp_path, profile_name="ai")

    write_call = mock_write.call_args
    assert write_call.kwargs["failed"] is True


@patch("fetch.send_digest")
@patch("fetch.write_siri_copy")
@patch("fetch.write_updates")
@patch("fetch.summarize_articles")
@patch("fetch._fetch_all_sources")
@patch("fetch._extract_covered_titles")
def test_run_aisec_profile(mock_extract, mock_fetch_all, mock_summarize, mock_write, mock_siri, mock_discord, tmp_path):
    mock_extract.return_value = []
    mock_fetch_all.return_value = [
        {"title": "AI Sec News", "url": "https://example.com", "source_name": "test", "snippet": "Test"},
    ]
    mock_summarize.return_value = [
        {"title": "AI Sec News", "summary": "Summary.", "url": "https://example.com"},
    ]
    note = tmp_path / "AI_Sec" / "note.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("test content")
    mock_write.return_value = note

    run(vault_path=tmp_path, profile_name="aisec")

    mock_fetch_all.assert_called_once()
    write_call = mock_write.call_args
    assert write_call.kwargs.get("note_title") == "AI Security Updates"
```

- [ ] **Step 5: Run all tests**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add fetch.py tests/test_fetch.py
git commit -m "feat: integrate opencli sources and Discord delivery in pipeline"
```

---

### Task 5: Clean up — Remove old reddit module and tests

**Files:**
- Delete: `sources/reddit.py`
- Delete: `tests/test_reddit.py`

- [ ] **Step 1: Verify no remaining imports of `sources.reddit`**

Run: `grep -r "from sources.reddit" /Users/paavan/Documents/code/claude/ai-updates/ --include="*.py"`
Expected: No output (already removed from fetch.py in Task 4)

- [ ] **Step 2: Delete the files**

```bash
git rm sources/reddit.py tests/test_reddit.py
```

- [ ] **Step 3: Run all tests to verify nothing breaks**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest -v`
Expected: All PASS

- [ ] **Step 4: Commit**

```bash
git commit -m "chore: remove old reddit fetcher (replaced by opencli)"
```

---

### Task 6: Add `.env` template and update CLAUDE.md

**Files:**
- Create: `.env.example`
- Modify: `CLAUDE.md`

- [ ] **Step 1: Create `.env.example` with Discord webhook placeholders**

```
# Discord webhook URLs for daily digest delivery
# Create webhooks in Discord: Server Settings → Integrations → Webhooks
DISCORD_WEBHOOK_AI=
DISCORD_WEBHOOK_AISEC=
DISCORD_WEBHOOK_STOCKS=
DISCORD_WEBHOOK_FINANCE=
DISCORD_WEBHOOK_TECH=
```

- [ ] **Step 2: Update CLAUDE.md architecture section**

Add to the Architecture section after the `rate_limiter.py` entry:

```markdown
- **sources/opencli.py** — Generic wrapper for the `opencli` CLI tool. Shells out via subprocess, parses JSON output, maps fields to standard article dicts. Supports: reddit, hackernews, bloomberg, lobsters, hf (HuggingFace papers), arxiv, google news/trends, reuters, barchart, devto.
- **discord_webhook.py** — Discord webhook delivery. POSTs formatted digests to per-profile webhook URLs (from env vars). Chunks messages at 2000 chars. Best-effort (errors logged, not fatal).
```

Add to Key Design Decisions:

```markdown
- opencli sources use a single generic wrapper with per-site field mappings rather than individual fetcher modules per source. Adding a new opencli source is just a config entry.
- Discord webhook URLs are stored in environment variables (.env), not committed to config.py, since they are secrets.
- Cookie-based opencli commands (reddit, barchart, reuters) require the Chrome browser extension (`opencli doctor` to check). Public commands (bloomberg, lobsters, hf, arxiv, devto, google) work without it.
```

- [ ] **Step 3: Verify .env is in .gitignore**

Run: `grep -q "\.env" /Users/paavan/Documents/code/claude/ai-updates/.gitignore && echo "OK" || echo "MISSING"`
If MISSING, add `.env` to `.gitignore`.

- [ ] **Step 4: Commit**

```bash
git add .env.example CLAUDE.md
git commit -m "docs: update CLAUDE.md and add .env.example for Discord webhooks"
```

---

### Task 7: End-to-end smoke test

- [ ] **Step 1: Run the full test suite**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -m pytest -v`
Expected: All tests pass

- [ ] **Step 2: Test a dry run with a public-only opencli source**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python -c "from sources.opencli import fetch_articles; print(fetch_articles(['bloomberg', 'tech', '--limit', '3'], 'bloomberg_tech', ['ai', 'tech']))"`
Expected: List of article dicts from Bloomberg Tech

- [ ] **Step 3: Test the full pipeline with a profile**

Run: `cd /Users/paavan/Documents/code/claude/ai-updates && python fetch.py --profile tech`
Expected: Fetches from all sources (opencli public ones succeed, cookie ones may fail if extension not connected), summarizes, writes to Obsidian vault. Discord delivery skipped if webhooks not configured.

- [ ] **Step 4: Commit any fixes**

If any adjustments were needed:

```bash
git add -u
git commit -m "fix: address issues found during smoke testing"
```
