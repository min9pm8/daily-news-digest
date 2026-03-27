import json
import logging
import re
import time

import requests

from config import OLLAMA_MODEL, OLLAMA_BASE_URL

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an AI news curator. Select the top 5 most significant AI stories from the numbered candidates below.
Prioritize: product launches, breakthroughs, funding, policy changes, widely-discussed developments.

RULES:
- ONLY select stories from the provided candidates. Do NOT invent stories.
- The "title" MUST be copied exactly from a candidate. Do not rephrase or invent titles.
- The "summary" should be 3-5 lines covering what happened, why it matters, and key details.

Output ONLY valid JSON: {"stories": [{"title": "...", "summary": "..."}, ...]}"""


def _extract_json(text: str) -> list[dict]:
    """Extract JSON array from response, handling various formats."""
    text = text.strip()

    # Try direct parse
    try:
        parsed = json.loads(text)
        # Handle {"stories": [...]} or {"results": [...]} wrapper
        if isinstance(parsed, dict):
            for key in parsed:
                if isinstance(parsed[key], list):
                    return parsed[key]
            raise ValueError("JSON object has no array field")
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass

    # Try extracting from markdown code block
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        try:
            return _extract_json(match.group(1).strip())
        except (json.JSONDecodeError, ValueError):
            pass

    # Try finding array brackets
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract JSON from response: {text[:200]}")


def _normalize_story(story: dict) -> dict:
    """Normalize LLM output keys to expected format."""
    title = story.get("title", story.get("name", "Untitled"))
    summary = story.get("summary", story.get("description", story.get("content", "")))
    return {"title": title, "summary": summary}


def _resolve_urls(stories: list[dict], candidates: list[dict]) -> list[dict]:
    """Resolve story URLs by matching LLM output titles to candidate titles."""
    resolved = []
    candidate_map = [(c["title"].lower().strip(), c["url"]) for c in candidates]

    for story in stories:
        story.pop("id", None)  # discard LLM-generated id (unreliable)

        story_title = story["title"].lower().strip()
        best_match = None
        best_score = 0

        for cand_title, cand_url in candidate_map:
            story_words = set(story_title.split())
            cand_words = set(cand_title.split())
            if not story_words or not cand_words:
                continue
            shared = len(story_words & cand_words)
            score = shared / max(len(story_words), len(cand_words))
            if score > best_score:
                best_score = score
                best_match = cand_url

        if best_match and best_score > 0.3:
            logger.info(f"Resolved '{story['title']}' -> {best_match} (score={best_score:.2f})")
            story["url"] = best_match
        else:
            logger.warning(f"Could not resolve URL for '{story['title']}'")
            story["url"] = ""

        resolved.append(story)

    return resolved


MAX_CANDIDATES = 30  # Cap candidates — small LLMs hallucinate with large lists


def _select_candidates(articles: list[dict], max_total: int = MAX_CANDIDATES) -> list[dict]:
    """Select a diverse mix of candidates using proportional allocation per source.

    Each source gets a fair share of slots. Within each source, articles are
    ranked by popularity_score (Reddit/HN) or recency (RSS/arXiv).
    """
    # Group by source
    by_source: dict[str, list[dict]] = {}
    for a in articles:
        by_source.setdefault(a["source_name"], []).append(a)

    # Sort within each source: by popularity (desc), then recency (desc)
    for source_articles in by_source.values():
        source_articles.sort(
            key=lambda a: (a.get("popularity_score") or 0, a.get("published_date", "")),
            reverse=True,
        )

    num_sources = len(by_source)
    if num_sources == 0:
        return []

    # Round 1: give each source an equal base allocation
    base_per_source = max(1, max_total // num_sources)
    selected = []
    leftover_sources = []

    for source_name, source_articles in by_source.items():
        take = min(base_per_source, len(source_articles))
        selected.extend(source_articles[:take])
        remaining = source_articles[take:]
        if remaining:
            leftover_sources.append(remaining)

    # Round 2: fill remaining slots from sources that have more, picking top-scored
    remaining_slots = max_total - len(selected)
    if remaining_slots > 0:
        # Pool all leftovers, sort by popularity then recency
        pool = []
        for remaining in leftover_sources:
            pool.extend(remaining)
        pool.sort(
            key=lambda a: (a.get("popularity_score") or 0, a.get("published_date", "")),
            reverse=True,
        )
        selected.extend(pool[:remaining_slots])

    source_counts = {}
    for a in selected:
        source_counts[a["source_name"]] = source_counts.get(a["source_name"], 0) + 1
    logger.info(f"Selected {len(selected)} candidates from {num_sources} sources: {source_counts}")

    return selected


def summarize_articles(
    articles: list[dict],
    already_covered: list[str] | None = None,
    max_retries: int = 2,
    system_prompt: str | None = None,
) -> list[dict]:
    if not articles:
        return []

    # Select a diverse, popularity-ranked mix of candidates
    if len(articles) > MAX_CANDIDATES:
        logger.info(f"Selecting best {MAX_CANDIDATES} from {len(articles)} candidates")
        articles = _select_candidates(articles, MAX_CANDIDATES)

    # Build compact candidate list — URLs excluded to prevent hallucination.
    candidate_lines = []
    for i, a in enumerate(articles):
        source = a["source_name"]
        title = a["title"]
        candidate_lines.append(f"- {title}")

    candidates_text = "\n".join(candidate_lines)

    user_prompt = f"Candidates:\n{candidates_text}"

    if already_covered:
        covered_list = "\n".join(f"- {t}" for t in already_covered)
        user_prompt = f"Already covered today (do NOT repeat these):\n{covered_list}\n\n{user_prompt}"

    for attempt in range(max_retries):
        try:
            response = requests.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt or SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    "stream": False,
                    "format": "json",
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 4000,
                    },
                },
                timeout=120,
            )
            response.raise_for_status()
            text = response.json()["message"]["content"]
            stories = _extract_json(text)
            stories = [_normalize_story(s) for s in stories]
            # Filter out stories with empty title or summary
            stories = [s for s in stories if s["title"] and s["title"] != "Untitled" and s["summary"]]
            # Resolve URLs from candidate index instead of trusting the LLM
            stories = _resolve_urls(stories, articles)
            logger.info(f"Summarizer returned {len(stories)} stories")
            return stories
        except Exception as e:
            logger.error(f"Summarizer attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(5)

    logger.error("Summarizer failed after all retries")
    return []
