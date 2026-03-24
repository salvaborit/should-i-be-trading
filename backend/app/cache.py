import json
import os
import time
from pathlib import Path


class FileCache:
    def __init__(self, cache_dir: str = "/app/cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, key: str) -> Path:
        safe_key = key.replace("/", "_").replace("\\", "_")
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str, ttl_seconds: int = 30) -> dict | None:
        """Return cached data if file exists and is younger than ttl_seconds."""
        path = self._cache_path(key)
        if not path.exists():
            return None

        try:
            stat = path.stat()
            age = time.time() - stat.st_mtime
            if age > ttl_seconds:
                return None

            with open(path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    def get_stale(self, key: str) -> dict | None:
        """Return cached data regardless of age, or None if no cache exists."""
        path = self._cache_path(key)
        if not path.exists():
            return None

        try:
            with open(path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    def set(self, key: str, data: dict) -> None:
        """Write data as JSON to cache_dir/key.json with current timestamp."""
        path = self._cache_path(key)
        try:
            with open(path, "w") as f:
                json.dump(data, f)
        except OSError:
            pass

    def age(self, key: str) -> float | None:
        """Return age in seconds of cached key, or None if not cached."""
        path = self._cache_path(key)
        if not path.exists():
            return None
        try:
            return time.time() - path.stat().st_mtime
        except OSError:
            return None
