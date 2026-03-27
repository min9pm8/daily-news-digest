import json
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from rate_limiter import RateLimiter


@pytest.fixture
def state_dir(tmp_path):
    return tmp_path / "state"


@pytest.fixture
def limiter(state_dir):
    return RateLimiter(state_dir=state_dir)


def test_should_fetch_new_source(limiter):
    assert limiter.should_fetch("techcrunch") is True


def test_should_fetch_healthy_source(limiter):
    limiter.record_success("techcrunch")
    assert limiter.should_fetch("techcrunch") is True


def test_should_not_fetch_disabled_source(limiter):
    for _ in range(5):
        limiter.record_failure("techcrunch")
    assert limiter.should_fetch("techcrunch") is False


def test_disabled_source_reenables_after_timeout(limiter):
    for _ in range(5):
        limiter.record_failure("techcrunch")
    status = limiter._load_status()
    status["techcrunch"]["last_failure"] = time.time() - (25 * 3600)
    limiter._save_status(status)
    assert limiter.should_fetch("techcrunch") is True


def test_success_resets_failure_count(limiter):
    for _ in range(3):
        limiter.record_failure("techcrunch")
    limiter.record_success("techcrunch")
    status = limiter._load_status()
    assert status["techcrunch"]["consecutive_failures"] == 0


def test_get_delay_returns_backoff_on_failures(limiter):
    assert limiter.get_delay("techcrunch", base_delay=2.0) == 2.0
    limiter.record_failure("techcrunch")
    assert limiter.get_delay("techcrunch", base_delay=2.0) == 4.0
    limiter.record_failure("techcrunch")
    assert limiter.get_delay("techcrunch", base_delay=2.0) == 8.0


def test_backoff_capped_at_max(limiter):
    for _ in range(10):
        limiter.record_failure("techcrunch")
    delay = limiter.get_delay("techcrunch", base_delay=2.0, max_delay=30.0)
    assert delay <= 30.0


def test_state_persists_to_disk(state_dir):
    limiter1 = RateLimiter(state_dir=state_dir)
    limiter1.record_failure("techcrunch")
    limiter1.record_failure("techcrunch")
    limiter2 = RateLimiter(state_dir=state_dir)
    status = limiter2._load_status()
    assert status["techcrunch"]["consecutive_failures"] == 2
