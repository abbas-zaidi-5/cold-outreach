"""
Transparent disk cache for all external API calls.

Every function that hits Apollo or OpenAI goes through here.
Cache misses in --offline mode raise CacheMissError instead of calling the API.
"""
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

import config


class CacheMissError(RuntimeError):
    pass


_offline = False


def set_offline(value: bool) -> None:
    global _offline
    _offline = value


def is_offline() -> bool:
    return _offline


def _key_hash(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def cached_call(
    namespace: str,
    key: str,
    fn: Callable[[], Any],
) -> Any:
    """
    Return cached result if available; otherwise call fn(), cache, and return.
    namespace: subdirectory under cache/ (e.g. 'apollo', 'research', 'emails')
    key: filename stem (no extension)
    """
    cache_dir = config.CACHE_DIR / namespace
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"{key}.json"

    if cache_file.exists():
        return json.loads(cache_file.read_text())

    if _offline:
        raise CacheMissError(
            f"Cache miss in offline mode: {namespace}/{key}\n"
            f"Run without --offline first to populate the cache."
        )

    result = fn()
    cache_file.write_text(json.dumps(result, indent=2))
    return result


def apollo_page_key(body: dict, page: int) -> str:
    """Stable cache key for an Apollo search page."""
    # Hash the search params (minus page number) so different filters get separate caches
    params = {k: v for k, v in body.items() if k != "page"}
    return f"p{page:03d}_{_key_hash(params)}"


def resume_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]
