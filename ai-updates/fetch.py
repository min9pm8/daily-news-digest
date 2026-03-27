#!/usr/bin/env python3
"""AI Updates — fetch, summarize, and write daily AI news to Obsidian."""

import argparse
import logging
import sys
import time
from datetime import datetime, date
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

# Load .env from script directory
load_dotenv(Path(__file__).parent / ".env")

from config import VAULT_PATH, NEWS_ROOT, STATE_DIR, LOG_FILE, LOOKBACK_HOURS, SHORTCUTS_DIR, PROFILES, get_profile
from rate_limiter import RateLimiter
from sources.rss import fetch_rss
from sources.hackernews import fetch_hackernews
from sources.opencli import fetch_articles as fetch_opencli
from summarizer import summarize_articles
from writer import write_updates, write_siri_copy, _get_daily_note_path, _extract_covered_titles
from discord_webhook import send_digest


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

    # Also log to stderr for manual runs
    root.addHandler(logging.StreamHandler(sys.stderr))


def _get_section_name(now: datetime | None = None) -> str:
    if now is None:
        now = datetime.now()
    if now.hour < 12:
        return "Morning (7:00 AM)"
    return "Evening (5:00 PM)"


def _fetch_all_sources(sources: list[dict], keywords: list[str], limiter: RateLimiter) -> list[dict]:
    all_articles = []
    is_first = True

    for source in sources:
        name = source["name"]

        if not limiter.should_fetch(name):
            logging.info(f"Skipping disabled source: {name}")
            continue

        if not is_first:
            delay = limiter.get_delay(name, base_delay=source.get("request_delay", 2.0))
            time.sleep(delay)
        is_first = False

        try:
            if source["type"] == "rss":
                articles = fetch_rss(
                    url=source["url"],
                    source_name=name,
                    lookback_hours=LOOKBACK_HOURS,
                    keywords=keywords,
                )
            elif source["type"] == "hackernews":
                articles = fetch_hackernews(
                    url=source["url"],
                    source_name=name,
                    max_stories=source.get("max_stories", 50),
                    lookback_hours=LOOKBACK_HOURS,
                    fallback_url=source.get("fallback_url"),
                    keywords=keywords,
                )
            elif source["type"] == "opencli":
                articles = fetch_opencli(
                    command=source["command"],
                    source_name=name,
                    keywords=keywords,
                    lookback_hours=LOOKBACK_HOURS,
                )
            else:
                logging.warning(f"Unknown source type: {source['type']}")
                continue

            if articles:
                max_art = source.get("max_articles")
                if max_art and len(articles) > max_art:
                    logging.info(f"Capping {name} from {len(articles)} to {max_art} articles")
                    articles = articles[:max_art]
                limiter.record_success(name)
                all_articles.extend(articles)
            else:
                logging.info(f"No articles from {name}")

        except Exception as e:
            logging.error(f"Failed to fetch {name}: {e}")
            limiter.record_failure(name)

    return all_articles


def run(vault_path: Path | None = None, profile_name: str = "ai"):
    _setup_logging()
    logger = logging.getLogger("fetch")

    profile = get_profile(profile_name)
    vault = vault_path or VAULT_PATH

    # All profiles write under NEWS_ROOT/<subfolder>
    vault = vault / NEWS_ROOT / profile["subfolder"]

    STATE_DIR.mkdir(parents=True, exist_ok=True)

    limiter = RateLimiter(state_dir=STATE_DIR)
    section_name = _get_section_name()
    today = date.today()

    logger.info(f"Starting {profile['name']} run — {section_name}")

    # Check what's already covered today
    note_path = _get_daily_note_path(vault, today)
    already_covered = _extract_covered_titles(note_path)

    # Fetch from all sources
    all_articles = _fetch_all_sources(
        sources=profile["sources"],
        keywords=profile["keywords"],
        limiter=limiter,
    )
    logger.info(f"Fetched {len(all_articles)} total candidates")

    if not all_articles:
        logger.warning("No articles fetched from any source")
        write_updates(vault, [], section_name=section_name, today=today,
                      failed=True, note_title=profile["name"])
        return

    # Summarize
    stories = summarize_articles(
        all_articles,
        already_covered=already_covered,
        system_prompt=profile.get("summarizer_prompt"),
    )

    if not stories:
        logger.warning("Summarizer returned no stories")
        write_updates(vault, [], section_name=section_name, today=today,
                      failed=True, note_title=profile["name"])
        return

    # Write to vault
    note_path = write_updates(vault, stories, section_name=section_name, today=today,
                              note_title=profile["name"])

    # Write plain-text copy for Siri/Shortcuts
    write_siri_copy(note_path, SHORTCUTS_DIR, profile["name"])

    # Send to Discord (send_digest handles missing/empty webhook URLs internally)
    try:
        content = note_path.read_text()
        send_digest(profile_name, content)
    except Exception as e:
        logger.error(f"Discord delivery failed for {profile_name}: {e}")

    logger.info(f"Run complete — wrote {len(stories)} stories")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch and summarize news")
    profile_choices = list(PROFILES.keys()) + ["all"]
    parser.add_argument("--profile", default="ai", choices=profile_choices,
                        help="Profile to run, or 'all' to run every profile (default: ai)")
    args = parser.parse_args()

    if args.profile == "all":
        for name in PROFILES:
            run(profile_name=name)
    else:
        run(profile_name=args.profile)
