# app/services/cache_service.py

import hashlib
import logging
import time
from typing import Any, Dict, Optional
from threading import Lock

logger = logging.getLogger(__name__)


class TTLCache:

    def __init__(self, max_size: int = 500, default_ttl: float = 3600.0):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._store: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self._misses += 1
                return None
            if time.monotonic() > entry["expires"]:
                del self._store[key]
                self._misses += 1
                return None
            self._hits += 1
            return entry["value"]

    def set(self, key: str, value: Any, ttl: Optional[float] = None):
        with self._lock:
            if len(self._store) >= self.max_size:
                self._evict_oldest()
            self._store[key] = {
                "value": value,
                "expires": time.monotonic() + (ttl or self.default_ttl),
                "created": time.monotonic(),
            }

    def _evict_oldest(self):
        if not self._store:
            return
        oldest_key = min(self._store, key=lambda k: self._store[k]["created"])
        del self._store[oldest_key]

    def invalidate(self, key: str):
        with self._lock:
            self._store.pop(key, None)

    def clear(self):
        with self._lock:
            self._store.clear()

    @property
    def stats(self) -> Dict[str, Any]:
        total = self._hits + self._misses
        return {
            "size": len(self._store),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(self._hits / max(total, 1) * 100, 1),
        }


def _hash_key(*args: Any) -> str:
    raw = "|".join(str(a) for a in args)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


embedding_cache = TTLCache(max_size=1000, default_ttl=7200.0)
match_cache = TTLCache(max_size=500, default_ttl=1800.0)
skills_cache = TTLCache(max_size=200, default_ttl=3600.0)


def get_cached_embedding(text: str) -> Optional[Any]:
    return embedding_cache.get(_hash_key("emb", text[:500]))


def set_cached_embedding(text: str, embedding: Any):
    embedding_cache.set(_hash_key("emb", text[:500]), embedding)


def get_cached_match(resume_text: str, job_text: str) -> Optional[Dict]:
    return match_cache.get(_hash_key("match", resume_text[:200], job_text[:200]))


def set_cached_match(resume_text: str, job_text: str, result: Dict):
    match_cache.set(_hash_key("match", resume_text[:200], job_text[:200]), result)


def get_cached_skills(text: str) -> Optional[Any]:
    return skills_cache.get(_hash_key("skills", text[:500]))


def set_cached_skills(text: str, skills: Any):
    skills_cache.set(_hash_key("skills", text[:500]), skills)
