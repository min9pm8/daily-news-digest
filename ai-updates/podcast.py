#!/usr/bin/env python3
"""Generate a NotebookLM podcast from today's news updates."""

import json
import logging
import subprocess
import sys
from datetime import date
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config import SHORTCUTS_DIR, LOG_FILE

logger = logging.getLogger(__name__)

NOTEBOOKLM = Path(__file__).parent / "venv" / "bin" / "notebooklm"
NOTEBOOK_TITLE = "AI News Daily"


def _setup_logging():
    log_path = LOG_FILE
    log_path.parent.mkdir(parents=True, exist_ok=True)

    handler = RotatingFileHandler(
        log_path, maxBytes=5 * 1024 * 1024, backupCount=3
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    ))

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    root.addHandler(logging.StreamHandler(sys.stderr))


def _run(args: list[str], check: bool = True) -> str:
    result = subprocess.run(
        [str(NOTEBOOKLM)] + args,
        capture_output=True, text=True, timeout=960,
    )
    if check and result.returncode != 0:
        logger.error(f"notebooklm {' '.join(args)} failed: {result.stderr}")
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


def _run_json(args: list[str]) -> dict:
    out = _run(args + ["--json"])
    return json.loads(out)


def _get_or_create_notebook() -> str:
    """Get the AI News Daily notebook ID, creating it if needed."""
    data = _run_json(["list"])
    for nb in data.get("notebooks", []):
        if nb["title"] == NOTEBOOK_TITLE:
            return nb["id"]

    logger.info(f"Creating notebook: {NOTEBOOK_TITLE}")
    data = _run_json(["create", NOTEBOOK_TITLE])
    return data["notebook"]["id"]


def _clear_old_sources(notebook_id: str):
    """Remove all existing sources so only today's content remains."""
    data = _run_json(["source", "list", "-n", notebook_id])
    sources = data.get("sources", [])
    for src in sources:
        src_id = src.get("id", "")
        if src_id:
            _run(["source", "delete", src_id, "-y", "-n", notebook_id])
            logger.info(f"Deleted old source: {src.get('title', src_id)}")


def _build_transcript(text_files: list[Path], today: date) -> str:
    """Combine all text files into a single transcript."""
    parts = [f"Daily News Briefing — {today.strftime('%A, %B %d, %Y')}\n"]
    for txt_file in text_files:
        content = txt_file.read_text().strip()
        if content:
            parts.append(f"\n{'='*60}\n{content}\n")
    return "\n".join(parts)


def generate_podcast(today: date | None = None) -> Path | None:
    """Bundle all text files into one transcript and generate a podcast.

    Returns:
        Path to the downloaded M4A, or None on failure.
    """
    if today is None:
        today = date.today()

    # Only pick up text files updated today (not stale from yesterday)
    # Exclude transcript.txt which is our own intermediate file
    text_files = sorted(SHORTCUTS_DIR.glob("*.txt"))
    valid_files = [
        f for f in text_files
        if f.exists() and f.stat().st_size > 0
        and f.name != "transcript.txt"
        and date.fromtimestamp(f.stat().st_mtime) == today
    ]
    if not valid_files:
        logger.warning("No text files updated today to generate podcast from")
        return None

    logger.info(f"Found {len(valid_files)} news files: {[f.name for f in valid_files]}")

    # Build combined transcript
    transcript = _build_transcript(valid_files, today)
    transcript_path = SHORTCUTS_DIR / "transcript.txt"
    transcript_path.write_text(transcript)
    logger.info(f"Combined transcript: {len(transcript)} chars from {len(valid_files)} files")

    notebook_id = _get_or_create_notebook()
    logger.info(f"Using notebook: {notebook_id}")

    # Clear yesterday's sources and upload combined transcript
    _clear_old_sources(notebook_id)
    _run([
        "source", "add", str(transcript_path),
        "--title", f"Daily News — {today}",
        "-n", notebook_id,
    ])
    logger.info("Uploaded combined transcript")

    # Generate podcast audio (no-wait, then poll with longer timeout)
    logger.info("Generating podcast audio (this may take a few minutes)...")
    gen_data = _run_json([
        "generate", "audio",
        "Deliver an engaging morning news briefing covering all the topics in depth. "
        "Discuss each story with context and analysis. Make it conversational.",
        "--format", "deep-dive",
        "--length", "default",
        "--language", "gu",
        "--no-wait",
        "--retry", "3",
        "-n", notebook_id,
    ])
    artifact_id = gen_data.get("task_id") or gen_data.get("artifact_id") or gen_data.get("id", "")
    if not artifact_id:
        raise RuntimeError(f"No artifact ID in generate response: {gen_data}")
    logger.info(f"Audio generation started: {artifact_id}")

    # Wait for completion with 15-minute timeout
    _run([
        "artifact", "wait", artifact_id,
        "--timeout", "900",
        "-n", notebook_id,
    ], check=True)
    logger.info("Audio generation completed")

    # Download the audio
    SHORTCUTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = SHORTCUTS_DIR / "AI-News-Podcast.m4a"
    _run(["download", "audio", "-a", artifact_id, "--force", "-n", notebook_id, str(output_path)])
    logger.info(f"Downloaded podcast: {output_path}")

    # Clean up transcript
    transcript_path.unlink(missing_ok=True)

    return output_path


if __name__ == "__main__":
    _setup_logging()

    result = generate_podcast()
    if result:
        logger.info(f"Podcast ready: {result}")
    else:
        logger.error("Failed to generate podcast")
        sys.exit(1)
