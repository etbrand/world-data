# Generated copy of py-common/worlddata_core/cache.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Caches shared by every session (r-shiny/R/api_utils.R): in memory for API
responses, and on disk, for a day, for the country list."""

import hashlib
import os
import pickle
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

import platformdirs

from .errors import log

T = TypeVar("T")

_MISSING = object()


class MemoryCache:
    """Values kept for `max_age` seconds. Thread-safe, as Dash serves
    requests on several threads."""

    def __init__(self, max_age: float):
        self.max_age = max_age
        self._items: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str, default: Any = _MISSING) -> Any:
        with self._lock:
            item = self._items.get(key)
            if item is None or time.monotonic() - item[0] > self.max_age:
                self._items.pop(key, None)
                return default
            return item[1]

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._items[key] = (time.monotonic(), value)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


# The data behind these APIs changes at most daily, so an hour keeps requests
# low without showing stale data for long
api_cache = MemoryCache(max_age=60 * 60)

# World Bank indicators change yearly, and a cold request to the API can take
# tens of seconds, so keep them for a day
wb_cache = MemoryCache(max_age=24 * 60 * 60)


def cached(key: str, fetch: Callable[[], T], cache: MemoryCache = api_cache) -> T:
    """The cached value for `key`, or `fetch()`'s result, then cached. Errors
    are not cached, so a failed request is retried next time."""
    value = cache.get(key)
    if value is not _MISSING:
        return value
    value = fetch()
    cache.set(key, value)
    return value


# Daily disk cache -------------------------------------------------------------
#
# The country list behind every page takes several slow requests to build (the
# World Bank, then a Wikidata query that can take tens of seconds), so it's
# kept on disk: it survives app restarts and is shared by every process on the
# machine. Set WORLDDATA_CACHE_DIR to store it somewhere else (the tests use a
# temporary folder).


def disk_cache_dir() -> Path:
    return Path(os.environ.get("WORLDDATA_CACHE_DIR") or platformdirs.user_cache_dir("worlddata-py", appauthor=False))


def _disk_path(key: str) -> Path:
    return disk_cache_dir() / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".pickle")


def cached_daily(key: str, fetch: Callable[[], T], max_age: float = 24 * 60 * 60) -> T:
    """Like cached(), but on disk: refetches a value once it's older than
    `max_age` seconds, and keeps using the old copy if that fails (e.g. the
    API is down). Raises only when there's no copy at all."""
    path = _disk_path(key)
    entry: Optional[dict] = None
    try:
        with path.open("rb") as f:
            entry = pickle.load(f)
    except (OSError, pickle.UnpicklingError, EOFError, AttributeError):
        entry = None

    if entry is not None and time.time() - entry["fetched_at"] < max_age:
        return entry["value"]

    try:
        value = fetch()
    except Exception as e:
        if entry is None:
            raise
        log.warning(
            "Couldn't refresh cached data (%s); using the copy from %s.",
            e,
            datetime.fromtimestamp(entry["fetched_at"]).strftime("%Y-%m-%d %H:%M"),
        )
        return entry["value"]

    path.parent.mkdir(parents=True, exist_ok=True)
    # Write then rename, so another process never reads half a file
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    with tmp.open("wb") as f:
        pickle.dump({"fetched_at": time.time(), "value": value}, f)
    os.replace(tmp, path)
    return value
