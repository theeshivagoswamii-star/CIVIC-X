"""Duplicate civic issue detection using geographic proximity, semantic text similarity, category, and time proximity."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from pydantic import BaseModel

from ..embeddings.embedder import TextEmbedder


class CandidateIssue(BaseModel):
    id: str
    issue_code: str
    title: str
    description: str
    category: str
    latitude: float | None = None
    longitude: float | None = None
    created_at: datetime


class DuplicateMatch(BaseModel):
    master_issue_id: str
    master_issue_code: str
    confidence_score: float
    distance_meters: float | None
    text_similarity: float
    category_match: bool
    time_proximity_score: float
    recommended_action: str  # "admin_review" | "high_confidence_link" | "ignore"


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class DuplicateDetector:
    """Finds potential duplicate reports without auto-merging uncertain matches."""

    def __init__(self, embedder: TextEmbedder | None = None) -> None:
        self.embedder = embedder or TextEmbedder()

    async def find_duplicates(
        self,
        title: str,
        description: str,
        category: str,
        latitude: float | None,
        longitude: float | None,
        candidates: list[CandidateIssue],
        reference_time: datetime | None = None,
    ) -> list[DuplicateMatch]:
        now = reference_time or datetime.now(timezone.utc)
        target_vec, _ = await self.embedder.embed(f"{title} {description}")
        matches: list[DuplicateMatch] = []

        for cand in candidates:
            cand_vec = self.embedder.embed_local(f"{cand.title} {cand.description}")
            # If external embeddings were used for target_vec (length != 128), recompute local for consistent comparison
            if len(target_vec) != len(cand_vec):
                target_vec_local = self.embedder.embed_local(f"{title} {description}")
                text_sim = self.embedder.cosine_similarity(target_vec_local, cand_vec)
            else:
                text_sim = self.embedder.cosine_similarity(target_vec, cand_vec)

            dist_m: float | None = None
            geo_score = 0.35
            if latitude is not None and longitude is not None and cand.latitude is not None and cand.longitude is not None:
                dist_m = round(haversine_meters(latitude, longitude, cand.latitude, cand.longitude), 1)
                if dist_m <= 100:
                    geo_score = 1.0
                elif dist_m <= 300:
                    geo_score = 0.85
                elif dist_m <= 750:
                    geo_score = 0.55
                elif dist_m <= 2000:
                    geo_score = 0.25
                else:
                    geo_score = 0.0

            cat_match = category.lower() == cand.category.lower()
            cat_score = 1.0 if cat_match else 0.2

            cand_dt = cand.created_at
            if cand_dt.tzinfo is None:
                cand_dt = cand_dt.replace(tzinfo=timezone.utc)
            days_apart = abs((now - cand_dt).total_seconds()) / 86400.0
            time_score = max(0.0, round(1.0 - (days_apart / 30.0), 3))

            confidence = round(
                0.38 * text_sim + 0.34 * geo_score + 0.18 * cat_score + 0.10 * time_score,
                3,
            )
            if confidence >= 0.55:
                action = "high_confidence_link" if confidence >= 0.82 else "admin_review"
                matches.append(
                    DuplicateMatch(
                        master_issue_id=cand.id,
                        master_issue_code=cand.issue_code,
                        confidence_score=confidence,
                        distance_meters=dist_m,
                        text_similarity=text_sim,
                        category_match=cat_match,
                        time_proximity_score=time_score,
                        recommended_action=action,
                    )
                )

        matches.sort(key=lambda m: m.confidence_score, reverse=True)
        return matches[:5]

