# OpenCLI Sources + Discord Delivery

## Summary

Integrate `opencli` as a new source type for the ai-updates pipeline, replacing the Reddit fetcher and adding new sources (Bloomberg, Lobsters, HuggingFace, arXiv, Google News, Reuters, Barchart, DevTo). Add Discord webhook delivery alongside the existing Obsidian output.

## Motivation

- Reddit's anonymous JSON API is increasingly rate-limited; opencli's cookie-based browser access is more reliable
- Bloomberg, Reuters, Lobsters, HuggingFace, and other high-quality sources are currently unreachable
- Discord delivery provides real-time mobile notifications without opening Obsidian

## Architecture

### New module: `sources/opencli.py`

Generic wrapper that shells out to `opencli <command> --format json` via `subprocess.run`.

**Function signature:**

```python
def fetch_articles(
    command: list[str],       # e.g., ["reddit", "subreddit", "MachineLearning", "--sort", "top"]
    source_name: str,         # e.g., "Reddit r/MachineLearning"
    keywords: list[str],      # profile keywords for post-fetch filtering
    lookback_hours: int = 24, # for date filtering (applied when date field available)
) -> list[dict]:
    """Returns list of {title, url, source_name, published_date, snippet, popularity_score}"""
```

**Responsibilities:**
- Validate `opencli` binary exists (`shutil.which("opencli")`) — log error and return empty list if missing
- Execute opencli commands with a 30-second timeout (hardcoded, sufficient for all sources)
- Parse JSON output into the standard article dict
- Map opencli output columns to article fields using a per-site field mapping dict
- Apply keyword filtering after fetch (same logic as existing fetchers)
- Apply lookback_hours date filtering when a date field is present in output; skip date filtering for sources without dates (Bloomberg RSS, Google News, etc.) since they return current content by nature
- Handle errors gracefully: `FileNotFoundError` (opencli not installed), `TimeoutExpired`, empty output, bad JSON — all return empty list with logging

**Field mappings by site:**

| Site | Title | URL | Popularity | Date field |
|------|-------|-----|-----------|------------|
| reddit | title | url | upvotes + (comments * 2) | (none — `--time day` flag handles recency) |
| bloomberg | title | link | None (RSS, no score) | pubDate |
| lobsters | title | url | score + (comments * 2) | created_at |
| hf | title | url | upvotes | (none — returns current top) |
| arxiv | title | url | None | published |
| google news | title | url | None | (none — returns current) |
| google trends | query/title | url | None | (none — returns current) |
| reuters | title | url | None | (none — search returns recent) |
| barchart | (varies) | url | volume/activity | (none — returns current) |
| devto | title | url | reactions + (comments * 2) | published_at |

### Reddit migration

- Remove `sources/reddit.py` HTTP-based fetcher
- Remove the `source["type"] == "reddit"` branch and `from sources.reddit import fetch_reddit` from `fetch.py`
- Reddit sources in config change from `type: "reddit"` to `type: "opencli"`
- Command: `["reddit", "subreddit", "<name>", "--sort", "top", "--time", "day", "--limit", "25"]`
- Cookie-based auth provides better access than anonymous JSON API
- **Fallback risk:** If opencli reddit proves unreliable, the old fetcher can be restored from git history. Accepted tradeoff — opencli's cookie auth is fundamentally more capable.

### New module: `discord_webhook.py`

Discord webhook notifier, modeled after IXLDiscord's webhook approach.

**Function signature:**

```python
def send_digest(profile_name: str, markdown_text: str) -> None:
    """POST the formatted markdown digest to the profile's Discord webhook."""
```

**Responsibilities:**
- Receives the same markdown text that was written to Obsidian (from `writer.py`'s formatting)
- Chunk messages at 2000 chars: split on section boundaries (`---`) first, then on newlines
- Set webhook username to profile display name (e.g., "AI Updates")
- Best-effort delivery: errors logged but don't block pipeline
- No retry logic (webhooks are reliable enough)

### Config changes

New source entries use `type: "opencli"` with a `command` field:

```python
{
    "name": "Bloomberg Tech",
    "type": "opencli",
    "command": ["bloomberg", "tech"],
    "request_delay": 3.0,
}
```

Existing RSS sources in all profiles are **retained** alongside new opencli sources. The only sources being replaced are Reddit (`type: "reddit"` → `type: "opencli"`).

Discord webhook URLs loaded from environment variables (not committed to config.py):

```python
import os

DISCORD_WEBHOOKS = {
    "ai": os.environ.get("DISCORD_WEBHOOK_AI", ""),
    "aisec": os.environ.get("DISCORD_WEBHOOK_AISEC", ""),
    "stocks": os.environ.get("DISCORD_WEBHOOK_STOCKS", ""),
    "finance": os.environ.get("DISCORD_WEBHOOK_FINANCE", ""),
    "tech": os.environ.get("DISCORD_WEBHOOK_TECH", ""),
}
```

Webhook URLs stored in `.env` (already gitignored) and loaded via existing dotenv setup in `fetch.py`.

### Pipeline integration in `fetch.py`

- Source-fetching loop: when `source["type"] == "opencli"`, call `sources.opencli.fetch_articles(command, source_name, keywords, lookback_hours)`
- Remove `from sources.reddit import fetch_reddit` and the `type == "reddit"` branch
- After `writer.write_note()`, call `discord.send_digest(profile_name, formatted_markdown)` if webhook configured (non-empty URL)
- Rate limiter still applies to opencli sources — subprocess failures trigger `record_failure`, successes trigger `record_success`
- `request_delay` in source config continues to mean inter-source sleep delay (not subprocess timeout)
- Everything else unchanged: summarizer, writer, candidate selection

## Source Mapping by Profile

### AI Profile
| Source | Command | Strategy |
|--------|---------|----------|
| HuggingFace top papers | `hf top` | public |
| arXiv search | `arxiv search "<keywords>"` | public |
| Lobsters (ai tag) | `lobsters tag ai` | public |
| Google News | `google news` | public |
| Bloomberg Tech | `bloomberg tech` | public |
| Reddit r/MachineLearning | `reddit subreddit MachineLearning --sort top --time day` | cookie |
| Reddit r/artificial | `reddit subreddit artificial --sort top --time day` | cookie |
| Reddit r/LocalLLaMA | `reddit subreddit LocalLLaMA --sort top --time day` | cookie |
| *(plus all existing RSS sources retained)* | | |

### AI Security Profile
| Source | Command | Strategy |
|--------|---------|----------|
| Lobsters (security tag) | `lobsters tag security` | public |
| arXiv search | `arxiv search "<keywords>"` | public |
| Google News | `google news` | public |
| Reddit r/aisafety | `reddit subreddit aisafety --sort top --time day` | cookie |
| *(plus all existing RSS sources retained)* | | |

### Stocks Profile
| Source | Command | Strategy |
|--------|---------|----------|
| Bloomberg Markets | `bloomberg markets` | public |
| Barchart flow | `barchart flow` | cookie |
| Google Trends | `google trends` | public |
| Reuters search | `reuters search "<keywords>"` | cookie |
| Reddit r/stocks | `reddit subreddit stocks --sort top --time day` | cookie |
| Reddit r/wallstreetbets | `reddit subreddit wallstreetbets --sort top --time day` | cookie |
| *(plus all existing RSS sources retained: CNBC, MarketWatch, WSJ, etc.)* | | |

### Finance Profile
| Source | Command | Strategy |
|--------|---------|----------|
| Bloomberg Economics | `bloomberg economics` | public |
| Bloomberg Markets | `bloomberg markets` | public |
| Reuters search | `reuters search "<keywords>"` | cookie |
| Google News | `google news` | public |
| Reddit r/finance | `reddit subreddit finance --sort top --time day` | cookie |
| Reddit r/economics | `reddit subreddit economics --sort top --time day` | cookie |
| *(plus all existing RSS sources retained)* | | |

### Tech Profile
| Source | Command | Strategy |
|--------|---------|----------|
| Lobsters hot | `lobsters hot` | public |
| Bloomberg Tech | `bloomberg tech` | public |
| DevTo top | `devto top` | public |
| Google News | `google news` | public |
| Reddit r/technology | `reddit subreddit technology --sort top --time day` | cookie |
| Reddit r/programming | `reddit subreddit programming --sort top --time day` | cookie |
| *(plus all existing RSS sources retained)* | | |

### Unchanged sources (kept as-is)
- All RSS feeds (existing `type: "rss"` sources remain in all profiles)
- Hacker News Firebase API (existing `type: "hackernews"` remains)

### Google News keyword usage

For profiles where generic Google News would return mostly irrelevant results, the command includes a query parameter: `["google", "news", "--query", "<profile-specific-term>"]`. For example:
- AI profile: `["google", "news", "--query", "artificial intelligence"]`
- Stocks: `["google", "news", "--query", "stock market"]`
- Post-fetch keyword filtering still applies as a second pass.

## Testing Strategy

- **`tests/test_opencli.py`** — Mock `subprocess.run`, verify JSON parsing, field mapping for each site type, error handling (timeout, bad JSON, empty output, opencli not installed), keyword filtering, rate limiter integration (failures trigger `record_failure`)
- **`tests/test_discord.py`** — Chunking logic (under 2000 chars, section splitting, long section splitting), mock webhook POST (`unittest.mock.patch` on `urllib.request`), error handling (bad URL, HTTP errors)
- **Update `tests/test_fetch.py`** — Add opencli source type to end-to-end mocks, verify Discord delivery call, remove reddit-specific test paths
- **Remove or rewrite `tests/test_reddit.py`** — Test opencli reddit path instead
- **No live integration tests** — Depend on browser state, too flaky

## Out of scope

- Twitter/X integration (requires browser intercept, flaky for headless automation)
- Discord bot (webhooks are simpler and sufficient)
- Retry logic for Discord delivery
- Interactive Discord features (reactions, threads)
- HN via opencli (Firebase API works well, no reason to change)
