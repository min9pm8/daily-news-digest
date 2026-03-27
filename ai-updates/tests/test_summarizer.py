import json
from unittest.mock import patch, MagicMock

import pytest

from summarizer import summarize_articles, _extract_json, _resolve_urls, _select_candidates


SAMPLE_ARTICLES = [
    {"title": "OpenAI Releases GPT-5", "url": "https://example.com/gpt5", "source_name": "techcrunch", "published_date": "2026-03-10T08:00:00+00:00", "snippet": "OpenAI announced GPT-5."},
    {"title": "Anthropic Raises $3B", "url": "https://example.com/anthropic", "source_name": "venturebeat", "published_date": "2026-03-10T09:00:00+00:00", "snippet": "Anthropic closed a $3B funding round."},
    {"title": "Google DeepMind New Paper", "url": "https://example.com/deepmind", "source_name": "reddit_ml", "published_date": "2026-03-10T10:00:00+00:00", "snippet": "DeepMind published a new paper."},
]

MOCK_RESPONSE_JSON = [
    {"title": "OpenAI Releases GPT-5", "summary": "OpenAI announced GPT-5 with significant improvements.\nThe model shows 40% better scores.\nEarly access begins next week."},
    {"title": "Anthropic Raises $3B", "summary": "Anthropic closed a $3B funding round.\nThe company plans to use funds for safety research.\nValuation reaches $60B."},
]


def _mock_ollama_response(content):
    resp = MagicMock()
    resp.status_code = 200
    resp.raise_for_status = MagicMock()
    resp.json.return_value = {"message": {"content": content}}
    return resp


# --- _extract_json tests ---

def test_extract_json_direct():
    text = json.dumps([{"title": "Test"}])
    assert _extract_json(text) == [{"title": "Test"}]


def test_extract_json_from_code_block():
    text = '```json\n[{"title": "Test"}]\n```'
    assert _extract_json(text) == [{"title": "Test"}]


def test_extract_json_from_surrounding_text():
    text = 'Here are the results:\n[{"title": "Test"}]\nDone!'
    assert _extract_json(text) == [{"title": "Test"}]


def test_extract_json_from_dict_wrapper():
    text = json.dumps({"stories": [{"title": "Test"}]})
    assert _extract_json(text) == [{"title": "Test"}]


def test_extract_json_raises_on_invalid():
    with pytest.raises(ValueError):
        _extract_json("no json here at all")


# --- summarize_articles tests ---

@patch("summarizer.requests.post")
def test_summarize_returns_stories(mock_post):
    mock_post.return_value = _mock_ollama_response(json.dumps(MOCK_RESPONSE_JSON))

    stories = summarize_articles(SAMPLE_ARTICLES)
    assert len(stories) == 2
    assert stories[0]["title"] == "OpenAI Releases GPT-5"
    assert stories[0]["url"] == "https://example.com/gpt5"
    assert "summary" in stories[0]


@patch("summarizer.requests.post")
def test_summarize_passes_already_covered(mock_post):
    mock_post.return_value = _mock_ollama_response(json.dumps(MOCK_RESPONSE_JSON))

    summarize_articles(SAMPLE_ARTICLES, already_covered=["Old Story Title"])
    call_args = mock_post.call_args
    messages = call_args.kwargs["json"]["messages"]
    user_msg = next(m for m in messages if m["role"] == "user")
    assert "Old Story Title" in user_msg["content"]


@patch("summarizer.requests.post")
def test_summarize_empty_input(mock_post):
    stories = summarize_articles([])
    assert stories == []
    mock_post.assert_not_called()


@patch("summarizer.requests.post")
def test_summarize_retries_on_failure(mock_post):
    mock_post.side_effect = [
        Exception("Connection error"),
        _mock_ollama_response(json.dumps(MOCK_RESPONSE_JSON)),
    ]

    stories = summarize_articles(SAMPLE_ARTICLES)
    assert len(stories) == 2
    assert mock_post.call_count == 2


@patch("summarizer.requests.post")
def test_summarize_returns_empty_after_all_retries_fail(mock_post):
    mock_post.side_effect = Exception("Connection error")

    stories = summarize_articles(SAMPLE_ARTICLES)
    assert stories == []


@patch("summarizer.requests.post")
def test_summarize_handles_markdown_wrapped_response(mock_post):
    wrapped = f'```json\n{json.dumps(MOCK_RESPONSE_JSON)}\n```'
    mock_post.return_value = _mock_ollama_response(wrapped)

    stories = summarize_articles(SAMPLE_ARTICLES)
    assert len(stories) == 2


# --- _resolve_urls tests ---

def test_resolve_urls_exact_title():
    candidates = [
        {"title": "OpenAI Releases GPT-5", "url": "https://techcrunch.com/openai-gpt5"},
        {"title": "Anthropic Raises $3B", "url": "https://venturebeat.com/anthropic-funding"},
    ]
    stories = [
        {"title": "OpenAI Releases GPT-5", "summary": "Summary.", "id": 0},
    ]
    resolved = _resolve_urls(stories, candidates)
    assert resolved[0]["url"] == "https://techcrunch.com/openai-gpt5"
    assert "id" not in resolved[0]


def test_resolve_urls_second_candidate():
    candidates = [
        {"title": "OpenAI Releases GPT-5", "url": "https://techcrunch.com/openai-gpt5"},
        {"title": "Anthropic Raises $3B", "url": "https://venturebeat.com/anthropic-funding"},
    ]
    stories = [
        {"title": "Anthropic Raises $3B", "summary": "Summary.", "id": 1},
    ]
    resolved = _resolve_urls(stories, candidates)
    assert resolved[0]["url"] == "https://venturebeat.com/anthropic-funding"


def test_resolve_urls_fuzzy_match():
    candidates = [
        {"title": "Anthropic Closes $3 Billion Funding Round", "url": "https://venturebeat.com/anthropic"},
    ]
    stories = [
        {"title": "Anthropic Raises $3B in Funding", "summary": "Summary.", "id": None},
    ]
    resolved = _resolve_urls(stories, candidates)
    assert resolved[0]["url"] == "https://venturebeat.com/anthropic"


def test_resolve_urls_no_match_gives_empty():
    candidates = [
        {"title": "Completely Unrelated Article", "url": "https://example.com/unrelated"},
    ]
    stories = [
        {"title": "OpenAI Releases GPT-5", "summary": "Summary.", "id": None},
    ]
    resolved = _resolve_urls(stories, candidates)
    assert resolved[0]["url"] == ""


def test_resolve_urls_ignores_bad_id_uses_title():
    candidates = [
        {"title": "OpenAI Releases GPT-5", "url": "https://techcrunch.com/openai-gpt5"},
    ]
    stories = [
        {"title": "OpenAI Releases GPT-5", "summary": "Summary.", "id": 999},
    ]
    resolved = _resolve_urls(stories, candidates)
    assert resolved[0]["url"] == "https://techcrunch.com/openai-gpt5"


# --- _select_candidates tests ---

def test_select_candidates_proportional():
    """Each source gets fair representation."""
    articles = []
    for i in range(20):
        articles.append({"title": f"TC {i}", "url": f"https://tc.com/{i}", "source_name": "techcrunch", "published_date": f"2026-03-10T{i:02d}:00:00+00:00"})
    for i in range(20):
        articles.append({"title": f"Reddit {i}", "url": f"https://reddit.com/{i}", "source_name": "reddit_ml", "published_date": f"2026-03-10T{i:02d}:00:00+00:00", "popularity_score": 100 - i})
    for i in range(10):
        articles.append({"title": f"arXiv {i}", "url": f"https://arxiv.org/{i}", "source_name": "arxiv_cs_ai", "published_date": f"2026-03-10T{i:02d}:00:00+00:00"})

    selected = _select_candidates(articles, max_total=15)
    assert len(selected) == 15

    # Each source should have at least some representation
    sources = {a["source_name"] for a in selected}
    assert "techcrunch" in sources
    assert "reddit_ml" in sources
    assert "arxiv_cs_ai" in sources


def test_select_candidates_popularity_order():
    """Within a source, higher popularity articles are selected first."""
    articles = [
        {"title": "Low score", "url": "https://r.com/1", "source_name": "reddit_ml", "published_date": "2026-03-10T08:00:00+00:00", "popularity_score": 5},
        {"title": "High score", "url": "https://r.com/2", "source_name": "reddit_ml", "published_date": "2026-03-10T09:00:00+00:00", "popularity_score": 500},
        {"title": "Mid score", "url": "https://r.com/3", "source_name": "reddit_ml", "published_date": "2026-03-10T10:00:00+00:00", "popularity_score": 50},
    ]
    selected = _select_candidates(articles, max_total=2)
    assert selected[0]["title"] == "High score"
    assert selected[1]["title"] == "Mid score"


def test_select_candidates_fewer_than_max():
    """When total articles < max, all are returned."""
    articles = [
        {"title": "A", "url": "https://a.com", "source_name": "src1", "published_date": "2026-03-10T08:00:00+00:00"},
        {"title": "B", "url": "https://b.com", "source_name": "src2", "published_date": "2026-03-10T09:00:00+00:00"},
    ]
    selected = _select_candidates(articles, max_total=30)
    assert len(selected) == 2


def test_select_candidates_leftover_slots_go_to_popular():
    """Leftover slots after base allocation go to highest-popularity articles."""
    articles = [
        {"title": "Only TC", "url": "https://tc.com/1", "source_name": "techcrunch", "published_date": "2026-03-10T08:00:00+00:00"},
        {"title": "Reddit hot", "url": "https://r.com/1", "source_name": "reddit_ml", "published_date": "2026-03-10T08:00:00+00:00", "popularity_score": 999},
        {"title": "Reddit warm", "url": "https://r.com/2", "source_name": "reddit_ml", "published_date": "2026-03-10T09:00:00+00:00", "popularity_score": 500},
        {"title": "Reddit cold", "url": "https://r.com/3", "source_name": "reddit_ml", "published_date": "2026-03-10T10:00:00+00:00", "popularity_score": 10},
    ]
    # 2 sources, max 3 → base=1 each, 1 leftover → goes to highest remaining
    selected = _select_candidates(articles, max_total=3)
    assert len(selected) == 3
    titles = {a["title"] for a in selected}
    assert "Only TC" in titles      # base slot for techcrunch
    assert "Reddit hot" in titles    # base slot for reddit (highest)
    assert "Reddit warm" in titles   # leftover slot (next highest)
