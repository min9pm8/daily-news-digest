import json
import subprocess
from unittest.mock import patch, MagicMock

import pytest

from sources.opencli import fetch_articles, FIELD_MAPPINGS


def _mock_subprocess(json_data, returncode=0):
    """Helper to mock subprocess.run with JSON output."""
    result = MagicMock()
    result.stdout = json.dumps(json_data)
    result.returncode = returncode
    return result


# All subprocess-based tests also mock shutil.which so they pass
# on machines where opencli is not installed.

@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_hackernews_maps_fields(mock_run, mock_which):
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
    assert len(articles) == 1
    assert articles[0]["title"] == "AI Breakthrough"
    assert articles[0]["url"] == "https://example.com/ai"
    assert articles[0]["popularity_score"] == 200 + 50 * 2
    assert articles[0]["source_name"] == "hackernews"


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_bloomberg_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_lobsters_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_hf_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_devto_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_google_news_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_arxiv_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_google_trends_maps_fields(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_bbc_maps_fields(mock_run, mock_which):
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

@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_keyword_filtering_excludes_irrelevant(mock_run, mock_which):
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

@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_timeout_returns_empty(mock_run, mock_which):
    mock_run.side_effect = subprocess.TimeoutExpired(cmd="opencli", timeout=30)
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai"],
    )
    assert articles == []


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_bad_json_returns_empty(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_nonzero_exit_returns_empty(mock_run, mock_which):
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


@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_file_not_found_returns_empty(mock_run, mock_which):
    """Binary disappears between shutil.which check and subprocess.run."""
    mock_run.side_effect = FileNotFoundError("No such file: opencli")
    articles = fetch_articles(
        command=["hackernews", "top"],
        source_name="hn",
        keywords=["ai"],
    )
    assert articles == []


# --- Reddit via opencli ---

@patch("sources.opencli.shutil.which", return_value="/usr/local/bin/opencli")
@patch("sources.opencli.subprocess.run")
def test_fetch_reddit_via_opencli(mock_run, mock_which):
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
