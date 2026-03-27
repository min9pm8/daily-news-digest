from datetime import date
from pathlib import Path

import pytest

from writer import write_updates, _get_daily_note_path, _format_section, _extract_covered_titles


@pytest.fixture
def vault_dir(tmp_path):
    return tmp_path / "vault"


def test_get_daily_note_path(vault_dir):
    path = _get_daily_note_path(vault_dir, date(2026, 3, 10))
    assert path == vault_dir / "2026" / "03" / "2026-03-10.md"


def test_format_section_morning():
    stories = [
        {"title": "Story One", "summary": "Summary of story one.\nMore details.", "url": "https://example.com/1"},
        {"title": "Story Two", "summary": "Summary of story two.", "url": "https://example.com/2"},
    ]
    section = _format_section(stories, "Morning (7:00 AM)", is_first=True)
    assert "## Morning (7:00 AM)" in section
    assert "### 1. Story One" in section
    assert "### 2. Story Two" in section
    assert "[Source](https://example.com/1)" in section
    assert "Summary of story one." in section
    assert "---" not in section  # First section has no separator


def test_format_section_evening_has_separator():
    stories = [{"title": "Story", "summary": "Summary.", "url": "https://example.com"}]
    section = _format_section(stories, "Evening (5:00 PM)", is_first=False)
    assert "---" in section


def test_write_updates_creates_new_note(vault_dir):
    stories = [
        {"title": "Test Story", "summary": "A test summary.", "url": "https://example.com"},
    ]
    path = write_updates(vault_dir, stories, section_name="Morning (7:00 AM)", today=date(2026, 3, 10))
    assert path.exists()
    content = path.read_text()
    assert "date: 2026-03-10" in content
    assert "# AI Updates \u2014 March 10, 2026" in content
    assert "## Morning (7:00 AM)" in content
    assert "### 1. Test Story" in content
    assert "---\n\n## Morning" not in content  # First section, no separator


def test_write_updates_appends_evening_section(vault_dir):
    morning_stories = [
        {"title": "Morning Story", "summary": "Morning summary.", "url": "https://example.com/am"},
    ]
    path = write_updates(vault_dir, morning_stories, section_name="Morning (7:00 AM)", today=date(2026, 3, 10))

    evening_stories = [
        {"title": "Evening Story", "summary": "Evening summary.", "url": "https://example.com/pm"},
    ]
    path = write_updates(vault_dir, evening_stories, section_name="Evening (5:00 PM)", today=date(2026, 3, 10))

    content = path.read_text()
    assert "## Morning (7:00 AM)" in content
    assert "## Evening (5:00 PM)" in content
    assert "Morning Story" in content
    assert "Evening Story" in content
    assert "---" in content  # Evening has separator


def test_extract_covered_titles(vault_dir):
    stories = [
        {"title": "First Story", "summary": "Summary.", "url": "https://example.com"},
        {"title": "Second Story", "summary": "Summary.", "url": "https://example.com"},
    ]
    path = write_updates(vault_dir, stories, section_name="Morning (7:00 AM)", today=date(2026, 3, 10))
    titles = _extract_covered_titles(path)
    assert "First Story" in titles
    assert "Second Story" in titles


def test_write_updates_failure_placeholder(vault_dir):
    path = write_updates(vault_dir, [], section_name="Morning (7:00 AM)", today=date(2026, 3, 10), failed=True)
    content = path.read_text()
    assert "Update failed" in content
    assert "⚠️" in content


def test_write_updates_custom_note_title(vault_dir):
    stories = [
        {"title": "Sec Story", "summary": "A security summary.", "url": "https://example.com"},
    ]
    path = write_updates(vault_dir, stories, section_name="Morning (7:00 AM)",
                         today=date(2026, 3, 10), note_title="AI Security Updates")
    content = path.read_text()
    assert "# AI Security Updates" in content
    assert "tags: [ai-security-updates]" in content


def test_extract_covered_titles_no_file(tmp_path):
    titles = _extract_covered_titles(tmp_path / "nonexistent.md")
    assert titles == []
