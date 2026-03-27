# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Does

Automated news aggregator that fetches articles from RSS feeds, Hacker News, and opencli (Bloomberg, Lobsters, HuggingFace, arXiv, Google News/Trends, DevTo, Reddit, Reuters), summarizes them using a local Ollama LLM (qwen3:8b), and writes daily digest notes to an Obsidian vault. Optionally delivers digests to Discord via webhooks. Runs daily (including weekends) via macOS launchd (7 AM and 5 PM). Supports multiple topic profiles (AI, AI Security, Stock Market, Finance, Technology) writing to `AutoUpdated News/<profile>/` in the vault.

## Commands

```bash
# Activate venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the fetcher (default "ai" profile)
python fetch.py

# Run with a specific profile (ai, aisec, stocks, finance, tech)
python fetch.py --profile stocks

# Run all profiles
python fetch.py --profile all

# Run all tests
pytest

# Run a single test file
pytest tests/test_summarizer.py

# Run a single test
pytest tests/test_summarizer.py::test_summarize_articles_success
```

## Architecture

The pipeline flows: **fetch.py** (orchestrator) → **sources/** (fetchers) → **summarizer.py** (LLM) → **writer.py** (Obsidian output).

- **fetch.py** — Entry point and orchestrator. Parses CLI args (`--profile`), iterates sources with rate limiting, calls summarizer, writes output. Contains `run()` which is the main pipeline function.
- **config.py** — All configuration: profiles (each with sources list, keywords, and summarizer prompt), Ollama settings, vault path, rate limit params. Five profiles: `ai`, `aisec`, `stocks`, `finance`, `tech`.
- **sources/** — Each module (`rss.py`, `hackernews.py`, `opencli.py`) fetches and filters articles by keyword relevance. HN articles include `popularity_score` for ranking. HN has an RSS fallback if the API fails.
- **sources/opencli.py** — Generic wrapper for the `opencli` CLI tool. Shells out via subprocess, parses JSON output, maps fields to standard article dicts. Supports: reddit, hackernews, bloomberg, lobsters, hf (HuggingFace papers), arxiv, google news/trends, reuters, barchart, devto.
- **discord_webhook.py** — Discord webhook delivery. POSTs formatted digests to per-profile webhook URLs (from env vars `DISCORD_WEBHOOK_<PROFILE>`). Chunks messages at 2000 chars. Best-effort (errors logged, not fatal).
- **summarizer.py** — Sends candidate articles to Ollama, extracts JSON from the response (handles markdown code blocks, wrapper objects), normalizes keys, and resolves URLs back to candidates via fuzzy title matching (not trusting LLM-generated URLs/IDs). Caps candidates at 30 to avoid hallucination.
- **writer.py** — Writes/appends to daily Obsidian notes at `AutoUpdated News/<profile>/YYYY/MM/YYYY-MM-DD.md`. Creates frontmatter on first write, appends sections with `---` separators.
- **rate_limiter.py** — Tracks per-source success/failure in `~/.local/state/ai-updates/sources_status.json`. Disables sources after 5 consecutive failures, re-enables after 24 hours. Applies exponential backoff.
- **launchd/** — macOS plist files for scheduled runs (weekdays only).

## Key Design Decisions

- URLs are resolved by fuzzy-matching LLM output titles back to candidate titles (word overlap > 0.3 threshold) — the LLM is never given URLs to prevent hallucination.
- Candidate selection uses proportional allocation across sources to ensure diversity, then fills remaining slots by popularity score.
- The summarizer prompt is per-profile (stored in config.py), not hardcoded in summarizer.py.
- Articles already covered in the same day's note are passed to the LLM as exclusions to avoid repeats between morning/evening runs.
- opencli sources use a single generic wrapper with per-site field mappings rather than individual fetcher modules per source. Adding a new opencli source is just a config entry.
- Discord webhook URLs are stored in environment variables (.env), not committed to config.py, since they are secrets.
- Cookie-based opencli commands (reddit, barchart, reuters) require the Chrome browser extension (`opencli doctor` to check). Public commands (bloomberg, lobsters, hf, arxiv, devto, google) work without it.
