import json
import time
from pathlib import Path

from config import RATE_LIMITS


class RateLimiter:
    def __init__(self, state_dir: Path | None = None):
        self.state_dir = state_dir or Path(RATE_LIMITS.get("state_dir", "~/.local/state/ai-updates")).expanduser()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.status_file = self.state_dir / "sources_status.json"

    def _load_status(self) -> dict:
        if self.status_file.exists():
            return json.loads(self.status_file.read_text())
        return {}

    def _save_status(self, status: dict) -> None:
        self.status_file.write_text(json.dumps(status, indent=2))

    def _get_source_status(self, source_name: str, status: dict) -> dict:
        if source_name not in status:
            status[source_name] = {
                "consecutive_failures": 0,
                "last_success": None,
                "last_failure": None,
            }
        return status[source_name]

    def should_fetch(self, source_name: str) -> bool:
        status = self._load_status()
        source = self._get_source_status(source_name, status)

        if source["consecutive_failures"] >= RATE_LIMITS["source_disable_threshold"]:
            if source["last_failure"] is None:
                return False
            hours_since = (time.time() - source["last_failure"]) / 3600
            if hours_since < RATE_LIMITS["source_reenable_hours"]:
                return False
            source["consecutive_failures"] = 0
            self._save_status(status)

        return True

    def record_success(self, source_name: str) -> None:
        status = self._load_status()
        source = self._get_source_status(source_name, status)
        source["consecutive_failures"] = 0
        source["last_success"] = time.time()
        self._save_status(status)

    def record_failure(self, source_name: str) -> None:
        status = self._load_status()
        source = self._get_source_status(source_name, status)
        source["consecutive_failures"] += 1
        source["last_failure"] = time.time()
        self._save_status(status)

    def get_delay(self, source_name: str, base_delay: float = 2.0, max_delay: float = 30.0) -> float:
        status = self._load_status()
        source = self._get_source_status(source_name, status)
        failures = source["consecutive_failures"]
        if failures == 0:
            return base_delay
        delay = base_delay * (RATE_LIMITS["backoff_base"] ** failures)
        return min(delay, max_delay)
