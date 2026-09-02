"""Tests for the disk cache store."""
import json
import pytest
from pathlib import Path

from app.core.cache import CacheMissError, cached_call, set_offline, is_offline, _key_hash, apollo_page_key, resume_hash


class TestCachedCall:
    def test_cache_miss_calls_fn(self, tmp_path, monkeypatch):
        monkeypatch.setattr("app.core.cache.config.CACHE_DIR", tmp_path)
        calls = []

        def fn():
            calls.append(1)
            return {"hello": "world"}

        result = cached_call("ns", "key1", fn)
        assert result == {"hello": "world"}
        assert len(calls) == 1

    def test_cache_hit_skips_fn(self, tmp_path, monkeypatch):
        monkeypatch.setattr("app.core.cache.config.CACHE_DIR", tmp_path)
        ns_dir = tmp_path / "ns"
        ns_dir.mkdir()
        (ns_dir / "key2.json").write_text(json.dumps({"cached": True}))

        calls = []
        result = cached_call("ns", "key2", lambda: calls.append(1) or {})
        assert result == {"cached": True}
        assert calls == []

    def test_cache_miss_in_offline_raises(self, tmp_path, monkeypatch):
        monkeypatch.setattr("app.core.cache.config.CACHE_DIR", tmp_path)
        set_offline(True)
        try:
            with pytest.raises(CacheMissError):
                cached_call("ns", "missing", lambda: {})
        finally:
            set_offline(False)

    def test_cache_writes_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr("app.core.cache.config.CACHE_DIR", tmp_path)
        cached_call("ns", "key3", lambda: {"written": True})
        assert (tmp_path / "ns" / "key3.json").exists()

    def test_set_offline_flag(self):
        set_offline(True)
        assert is_offline() is True
        set_offline(False)
        assert is_offline() is False


class TestHelpers:
    def test_apollo_page_key_stable(self):
        body = {"per_page": 100, "person_titles": ["CEO"], "page": 1}
        k1 = apollo_page_key(body, 1)
        k2 = apollo_page_key(body, 1)
        assert k1 == k2
        assert k1.startswith("p001_")

    def test_apollo_page_key_excludes_page(self):
        body = {"per_page": 100, "page": 5}
        # Same params, different page numbers → same hash suffix
        k1 = apollo_page_key(body, 1)
        k2 = apollo_page_key(body, 2)
        assert k1[5:] == k2[5:]   # hash portion is identical
        assert k1[:4] == "p001"
        assert k2[:4] == "p002"

    def test_resume_hash_deterministic(self):
        assert resume_hash("hello") == resume_hash("hello")
        assert resume_hash("hello") != resume_hash("world")
        assert len(resume_hash("x")) == 12
