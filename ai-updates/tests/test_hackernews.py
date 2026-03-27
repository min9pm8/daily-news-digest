import time
from unittest.mock import patch, MagicMock

import pytest

from sources.hackernews import fetch_hackernews


def _mock_story(id, title, url, score, time_offset_hours=1):
    return {
        "id": id, "title": title, "url": url, "score": score,
        "time": int(time.time()) - (time_offset_hours * 3600),
        "type": "story", "descendants": 42,
    }


@patch("sources.hackernews.requests.get")
def test_fetch_hackernews_filters_ai_stories(mock_get):
    stories = [
        _mock_story(1, "New GPT-5 Model Released", "https://example.com/gpt5", 500),
        _mock_story(2, "Best Pizza in NYC", "https://example.com/pizza", 300),
        _mock_story(3, "Claude AI beats benchmarks", "https://example.com/claude", 400),
        _mock_story(4, "Old AI news", "https://example.com/old", 200, time_offset_hours=30),
    ]

    def side_effect(url, **kwargs):
        resp = MagicMock()
        resp.status_code = 200
        if "topstories" in url:
            resp.json.return_value = [1, 2, 3, 4]
        else:
            story_id = int(url.split("/")[-1].replace(".json", ""))
            story = next(s for s in stories if s["id"] == story_id)
            resp.json.return_value = story
        return resp

    mock_get.side_effect = side_effect
    articles = fetch_hackernews(url="https://hacker-news.firebaseio.com/v0/topstories.json", source_name="hackernews", max_stories=10, lookback_hours=24)
    titles = [a["title"] for a in articles]
    assert "New GPT-5 Model Released" in titles
    assert "Claude AI beats benchmarks" in titles
    assert "Best Pizza in NYC" not in titles
    assert "Old AI news" not in titles


@patch("sources.hackernews.requests.get")
def test_fetch_hackernews_handles_api_failure(mock_get):
    mock_get.return_value = MagicMock(status_code=500)
    articles = fetch_hackernews(url="https://hacker-news.firebaseio.com/v0/topstories.json", source_name="hackernews", max_stories=10)
    assert articles == []


@patch("sources.hackernews.feedparser.parse")
@patch("sources.hackernews.requests.get")
def test_fetch_hackernews_uses_rss_fallback_on_api_failure(mock_get, mock_parse):
    mock_get.return_value = MagicMock(status_code=500)
    mock_parse.return_value = {
        "entries": [{"title": "AI via RSS fallback", "link": "https://example.com/rss", "published_parsed": None, "summary": "Fallback story."}],
        "bozo": False,
    }
    articles = fetch_hackernews(url="https://hacker-news.firebaseio.com/v0/topstories.json", source_name="hackernews", max_stories=10, fallback_url="https://hnrss.org/newest?q=AI")
    assert len(articles) == 1
    assert articles[0]["title"] == "AI via RSS fallback"
    mock_parse.assert_called_once()


@patch("sources.hackernews.requests.get")
def test_fetch_hackernews_respects_max_stories(mock_get):
    story_ids = list(range(1, 101))
    call_count = {"items": 0}

    def side_effect(url, **kwargs):
        resp = MagicMock()
        resp.status_code = 200
        if "topstories" in url:
            resp.json.return_value = story_ids
        else:
            call_count["items"] += 1
            resp.json.return_value = _mock_story(call_count["items"], f"AI Story {call_count['items']}", "https://example.com", 100)
        return resp

    mock_get.side_effect = side_effect
    fetch_hackernews(url="https://hacker-news.firebaseio.com/v0/topstories.json", source_name="hackernews", max_stories=5)
    assert call_count["items"] == 5
