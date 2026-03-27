"""Discord webhook delivery for daily news digests."""

import json
import logging
import os
import urllib.request

logger = logging.getLogger(__name__)

PROFILE_DISPLAY_NAMES = {
    "ai": "AI Updates",
    "aisec": "AI Security Updates",
    "stocks": "Stock Market Updates",
    "finance": "Finance & Investment Updates",
    "tech": "Technology Updates",
}


def _get_webhook_url(profile_name: str) -> str:
    """Get Discord webhook URL from environment variable."""
    env_key = f"DISCORD_WEBHOOK_{profile_name.upper()}"
    return os.environ.get(env_key, "")


def _chunk_message(text: str, max_len: int = 2000) -> list[str]:
    """Split text into chunks that fit Discord's message limit."""
    if len(text) <= max_len:
        return [text]

    sections = text.split("\n\n---\n\n")
    if len(sections) > 1:
        chunks = []
        current = ""
        for section in sections:
            candidate = f"{current}\n\n---\n\n{section}" if current else section
            if len(candidate) <= max_len:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                if len(section) <= max_len:
                    current = section
                else:
                    chunks.extend(_split_by_newlines(section, max_len))
                    current = ""
        if current:
            chunks.append(current)
        return chunks

    return _split_by_newlines(text, max_len)


def _split_by_newlines(text: str, max_len: int) -> list[str]:
    """Split text on newline boundaries to fit max_len."""
    lines = text.split("\n")
    chunks = []
    current = ""
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) <= max_len:
            current = candidate
        else:
            if current:
                chunks.append(current)
            if len(line) <= max_len:
                current = line
            else:
                while line:
                    chunks.append(line[:max_len])
                    line = line[max_len:]
                current = ""
    if current:
        chunks.append(current)
    return chunks


def send_digest(profile_name: str, markdown_text: str) -> None:
    """POST the formatted markdown digest to the profile's Discord webhook."""
    webhook_url = _get_webhook_url(profile_name)
    if not webhook_url:
        logger.debug(f"No Discord webhook configured for {profile_name}")
        return

    display_name = PROFILE_DISPLAY_NAMES.get(profile_name, profile_name)
    chunks = _chunk_message(markdown_text)

    for i, chunk in enumerate(chunks):
        payload = json.dumps({
            "username": display_name,
            "content": chunk,
        }).encode("utf-8")

        req = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "ai-updates-bot/1.0",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req) as resp:
                logger.debug(f"Discord chunk {i+1}/{len(chunks)} sent for {profile_name} (status {resp.status})")
        except Exception as e:
            logger.error(f"Discord delivery failed for {profile_name} chunk {i+1}: {e}")
            return
