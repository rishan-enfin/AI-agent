
# app/services/embedding_service.py

import logging
from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer, util

from app.core.config import settings
from app.services.cache_service import get_cached_embedding, set_cached_embedding

logger = logging.getLogger(__name__)


@lru_cache
def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(settings.EMBEDDING_MODEL)


def generate_embedding(text: str) -> List[float]:
    cached = get_cached_embedding(text)
    if cached is not None:
        return cached

    model = get_embedding_model()
    vector = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
    result = vector.tolist()

    set_cached_embedding(text, result)
    return result


def semantic_similarity(text_1: str, text_2: str) -> float:
    model = get_embedding_model()

    emb_1 = model.encode(text_1, convert_to_tensor=True, normalize_embeddings=True)
    emb_2 = model.encode(text_2, convert_to_tensor=True, normalize_embeddings=True)

    score = util.cos_sim(emb_1, emb_2).item()
    return round(score * 100, 2)


def batch_embeddings(texts: List[str]) -> List[List[float]]:
    model = get_embedding_model()
    vectors = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return [vector.tolist() for vector in vectors]

