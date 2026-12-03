"""Semantic text embeddings and cosine similarity with zero-dependency local n-gram fallback."""

from __future__ import annotations

import hashlib
import math
import re
import httpx

from ..config import AIConfig


class TextEmbedder:
    """Produces normalized vectors for semantic similarity."""

    def __init__(self, config: AIConfig | None = None, dim: int = 128) -> None:
        self.config = config or AIConfig.from_env()
        self.dim = dim

    async def embed(self, text: str) -> tuple[list[float], str]:
        if self.config.resolved_provider() == "openai" and self.config.openai_api_key:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        "https://api.openai.com/v1/embeddings",
                        headers={"Authorization": f"Bearer {self.config.openai_api_key}"},
                        json={"model": self.config.openai_embedding_model, "input": text},
                    )
                    resp.raise_for_status()
                    return resp.json()["data"][0]["embedding"], "openai_embeddings"
            except Exception:
                pass
        return self.embed_local(text), "local_hashed_ngram"

    def embed_local(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        cleaned = re.sub(r"[^a-z0-9\s\u0900-\u097f]", " ", text.lower())
        tokens = cleaned.split()
        features: list[str] = list(tokens)
        for tok in tokens:
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    features.append(tok[i : i + 3])
        for feat in features:
            digest = int(hashlib.blake2b(feat.encode("utf-8"), digest_size=4).hexdigest(), 16)
            idx = digest % self.dim
            vec[idx] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    @staticmethod
    def cosine_similarity(a: list[float], b: list[float]) -> float:
        if len(a) != len(b) or not a:
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        return max(0.0, min(1.0, round(dot, 4)))

