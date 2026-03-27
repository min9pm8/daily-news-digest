from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

import pytest

from sources.rss import fetch_rss


@pytest.fixture
def mock_feed_entries():
    now = datetime.now(timezone.utc)
    return {
        "entries": [
            {
                "title": "AI Breakthrough in Reasoning",
                "link": "https://techcrunch.com/ai-reasoning",
                "published_parsed": (now - timedelta(hours=2)).timetuple(),
                "summary": "A major breakthrough in AI reasoning was announced today. " * 10,
            },
            {
                "title": "New Cooking Recipe: Pasta",
                "link": "https://techcrunch.com/pasta",
                "published_parsed": (now - timedelta(hours=3)).timetuple(),
                "summary": "A delicious new pasta recipe.",
            },
            {
                "title": "OpenAI Launches New Model",
                "link": "https://techcrunch.com/openai-model",
                "published_parsed": (now - timedelta(hours=30)).timetuple(),
                "summary": "OpenAI has launched a new language model.",
            },
        ],
        "bozo": False,
    }


@patch("sources.rss.feedparser.parse")
def test_fetch_rss_returns_articles(mock_parse, mock_feed_entries):
    mock_parse.return_value = mock_feed_entries
    articles = fetch_rss(url="https://example.com/feed", source_name="techcrunch", lookback_hours=24)
    assert len(articles) == 1
    assert articles[0]["title"] == "AI Breakthrough in Reasoning"
    assert articles[0]["url"] == "https://techcrunch.com/ai-reasoning"
    assert articles[0]["source_name"] == "techcrunch"
    assert len(articles[0]["snippet"]) <= 500


@patch("sources.rss.feedparser.parse")
def test_fetch_rss_handles_empty_feed(mock_parse):
    mock_parse.return_value = {"entries": [], "bozo": False}
    articles = fetch_rss(url="https://example.com/feed", source_name="techcrunch", lookback_hours=24)
    assert articles == []


@patch("sources.rss.feedparser.parse")
def test_fetch_rss_handles_malformed_feed(mock_parse):
    mock_parse.return_value = {"entries": [], "bozo": True}
    articles = fetch_rss(url="https://example.com/feed", source_name="techcrunch", lookback_hours=24)
    assert articles == []


@patch("sources.rss.feedparser.parse")
def test_fetch_rss_truncates_snippet(mock_parse, mock_feed_entries):
    mock_feed_entries["entries"][0]["summary"] = "AI model " * 200
    mock_parse.return_value = mock_feed_entries
    articles = fetch_rss(url="https://example.com/feed", source_name="techcrunch", lookback_hours=24)
    assert len(articles) == 1
    assert len(articles[0]["snippet"]) <= 500
