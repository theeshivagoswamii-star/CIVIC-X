"""AI Civic Intelligence Engine endpoints (/api/v1/ai)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.classification.classifier import CivicClassifier
from ai_engine.config import AIConfig
from ai_engine.duplicate_detection.detector import CandidateIssue, DuplicateDetector
from ai_engine.vision.analyzer import MediaAnalyzer

from ...core.database import get_db
from ...models import CivicIssue
from ...schemas import AIClassifyRequest, AIDuplicateRequest, AISummaryRequest

router = APIRouter(prefix="/ai", tags=["AI Intelligence"])


@router.get("/status")
def ai_status():
    cfg = AIConfig.from_env()
    resolved = cfg.resolved_provider()
    return {
        "configured_provider": cfg.provider,
        "active_provider": resolved,
        "external_llm_available": resolved in {"openai", "gemini"},
        "confidence_threshold": cfg.confidence_threshold,
        "note": (
            "External LLM/Vision provider active."
            if resolved in {"openai", "gemini"}
            else "Running in transparent heuristic_fallback mode (no external API key required; human review flagged for low-confidence outputs)."
        ),
    }


@router.post("/classify")
async def classify_issue(payload: AIClassifyRequest):
    classifier = CivicClassifier()
    result = await classifier.classify(payload.title, payload.description, payload.language_hint)
    return result.model_dump()


@router.post("/detect-duplicates")
async def detect_duplicates(payload: AIDuplicateRequest, db: Session = Depends(get_db)):
    candidates = db.execute(
        select(CivicIssue).where(CivicIssue.deleted_at.is_(None)).order_by(CivicIssue.created_at.desc()).limit(50)
    ).scalars().all()
    detector = DuplicateDetector()
    matches = await detector.find_duplicates(
        title=payload.title,
        description=payload.description,
        category=payload.category,
        latitude=payload.latitude,
        longitude=payload.longitude,
        candidates=[
            CandidateIssue(
                id=c.id,
                issue_code=c.issue_code,
                title=c.title,
                description=c.description,
                category=c.category_name,
                latitude=c.latitude,
                longitude=c.longitude,
                created_at=c.created_at,
            )
            for c in candidates
        ],
    )
    return {"matches": [m.model_dump() for m in matches]}


@router.post("/analyze-image")
async def analyze_image(file: UploadFile = File(...), context: str = ""):
    content = await file.read()
    analyzer = MediaAnalyzer()
    res = await analyzer.analyze_image(
        image_bytes=content,
        mime_type=file.content_type or "image/jpeg",
        filename=file.filename or "upload.jpg",
        context_hint=context,
    )
    return res.model_dump()


@router.post("/generate-summary")
async def generate_summary(payload: AISummaryRequest):
    classifier = CivicClassifier()
    res = await classifier.classify(payload.title, payload.description)
    return {
        "summary": res.summary,
        "category": payload.category or res.category,
        "priority_recommendation": res.priority,
        "provider_mode": res.provider_mode,
        "disclaimer": res.disclaimer,
    }

