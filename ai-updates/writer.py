import logging
import re
import shutil
from datetime import date, datetime
from pathlib import Path

logger = logging.getLogger(__name__)


def _get_daily_note_path(vault_path: Path, today: date) -> Path:
    return vault_path / str(today.year) / f"{today.month:02d}" / f"{today}.md"


def _format_section(stories: list[dict], section_name: str, is_first: bool = False) -> str:
    if is_first:
        lines = [f"\n## {section_name}\n"]
    else:
        lines = [f"\n---\n\n## {section_name}\n"]
    for i, story in enumerate(stories, 1):
        lines.append(f"### {i}. {story['title']}")
        lines.append(story["summary"])
        lines.append(f"[Source]({story['url']})\n")
    return "\n".join(lines)


def _create_frontmatter(today: date, note_title: str = "AI Updates") -> str:
    formatted = today.strftime("%B %d, %Y").replace(" 0", " ")
    tag = note_title.lower().replace(" ", "-")
    return f"""---
date: {today}
tags: [{tag}]
---

# {note_title} — {formatted}
"""


def _extract_covered_titles(note_path: Path) -> list[str]:
    if not note_path.exists():
        return []
    content = note_path.read_text()
    return re.findall(r"^### \d+\. (.+)$", content, re.MULTILINE)


def write_updates(
    vault_path: Path,
    stories: list[dict],
    section_name: str,
    today: date | None = None,
    failed: bool = False,
    note_title: str = "AI Updates",
) -> Path:
    if today is None:
        today = date.today()

    note_path = _get_daily_note_path(vault_path, today)
    note_path.parent.mkdir(parents=True, exist_ok=True)

    if not note_path.exists():
        note_path.write_text(_create_frontmatter(today, note_title))
        logger.info(f"Created daily note: {note_path}")

    existing = note_path.read_text()
    has_sections = bool(re.search(r"^## ", existing, re.MULTILINE))
    is_first = not has_sections

    if failed:
        now = datetime.now().strftime("%H:%M")
        separator = "\n" if is_first else "\n---\n\n"
        with open(note_path, "a") as f:
            f.write(f"{separator}## {section_name}\n\n")
            f.write(f"> ⚠️ Update failed at {now}. Run manually: `python3 ~/Documents/code/claude/ai-updates/fetch.py`\n")
        return note_path

    section = _format_section(stories, section_name, is_first=is_first)

    with open(note_path, "a") as f:
        f.write(section)

    logger.info(f"Wrote {len(stories)} stories to {note_path} [{section_name}]")
    return note_path


def _markdown_to_spoken(text: str) -> str:
    """Strip markdown formatting for spoken output."""
    # Remove frontmatter
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.DOTALL)
    # Remove markdown links, keep text: [text](url) -> text
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Remove heading markers
    text = re.sub(r"^#{1,4}\s*", "", text, flags=re.MULTILINE)
    # Remove horizontal rules
    text = re.sub(r"^---\s*$", "", text, flags=re.MULTILINE)
    # Remove bold/italic markers
    text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)
    # Remove lines that are just "Source" links
    text = re.sub(r"^Source\s*$", "", text, flags=re.MULTILINE)
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def write_siri_copy(note_path: Path, shortcuts_dir: Path, profile_name: str) -> Path | None:
    """Write a plain-text copy of today's note for Siri/Shortcuts to read."""
    if not note_path.exists():
        return None

    shortcuts_dir.mkdir(parents=True, exist_ok=True)

    content = note_path.read_text()
    spoken = _markdown_to_spoken(content)

    # Write as a fixed-name file so Shortcuts always knows where to look
    safe_name = profile_name.replace(" ", "-")
    siri_path = shortcuts_dir / f"{safe_name}.txt"
    siri_path.write_text(spoken)

    logger.info(f"Wrote Siri copy: {siri_path}")
    return siri_path
