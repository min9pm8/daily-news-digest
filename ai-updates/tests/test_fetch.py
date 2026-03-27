from datetime import datetime, date
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from config import NEWS_ROOT
from fetch import run, _get_section_name


def test_get_section_name_morning():
    morning = datetime(2026, 3, 10, 7, 0)
    assert _get_section_name(morning) == "Morning (7:00 AM)"


def test_get_section_name_evening():
    evening = datetime(2026, 3, 10, 17, 0)
    assert _get_section_name(evening) == "Evening (5:00 PM)"


def test_get_section_name_afternoon():
    afternoon = datetime(2026, 3, 10, 14, 0)
    assert _get_section_name(afternoon) == "Evening (5:00 PM)"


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
