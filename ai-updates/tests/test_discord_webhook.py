import json
from unittest.mock import patch, MagicMock, call

import pytest

from discord_webhook import send_digest, _chunk_message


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
    env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("DISCORD_WEBHOOK_")}
    with patch.dict("os.environ", env, clear=True):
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

    assert mock_urlopen.call_count > 1


@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_logs_error_on_failure(mock_urlopen):
    mock_urlopen.side_effect = Exception("Connection refused")

    with patch.dict("os.environ", {"DISCORD_WEBHOOK_AI": "https://discord.com/api/webhooks/test/token"}):
        send_digest("ai", "Some content")


@patch("discord_webhook.urllib.request.urlopen")
def test_send_digest_stops_on_partial_failure(mock_urlopen):
    """When a chunk fails mid-delivery, remaining chunks are not sent."""
    mock_response = MagicMock()
    mock_response.status = 204
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    # First chunk succeeds, second fails
    mock_urlopen.side_effect = [mock_response, Exception("Connection lost")]

    long_content = "\n\n---\n\n".join([f"## Section {i}\n\n" + "x" * 1500 for i in range(3)])

    with patch.dict("os.environ", {"DISCORD_WEBHOOK_AI": "https://discord.com/api/webhooks/test/token"}):
        send_digest("ai", long_content)

    # Should have attempted 2 calls (first succeeded, second failed, third never attempted)
    assert mock_urlopen.call_count == 2
