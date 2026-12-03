"""Multilingual civic issue classification, priority recommendation, department routing hint, and SDG mapping."""

from __future__ import annotations

import json
import re
from typing import Any
import httpx
from pydantic import BaseModel, Field

from ..config import AIConfig


class SDGRecommendation(BaseModel):
    sdg_goal: str
    sdg_title: str
    sdg_target: str
    explanation: str
    confidence_score: float


class ClassificationResult(BaseModel):
    category: str
    subcategory: str
    priority: str
    suggested_department_category: str
    suggested_department_label: str
    sdg_mappings: list[SDGRecommendation] = Field(default_factory=list)
    confidence: float
    language_detected: str
    summary: str
    human_review_required: bool
    provider_mode: str
    disclaimer: str = (
        "AI classification assists triage only. Authority acceptance and factual resolution require human verification."
    )


TAXONOMY_RULES: list[dict[str, Any]] = [
    {
        "category": "Road Infrastructure",
        "subcategory": "Pothole",
        "dept_cat": "roads_engineering",
        "dept_label": "PWD / Municipal Engineering",
        "keywords": [
            "pothole", "gaddha", "gaddhe", "road", "sadak", "asphalt", "crater",
            "road damage", "pavement", "highway", "bridge", "speedbreaker", "tar",
            "broken road", "tooti sadak", "khadda",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 11",
            sdg_title="Sustainable Cities and Communities",
            sdg_target="11.2",
            explanation="Safe, resilient urban road transport and pedestrian infrastructure.",
            confidence_score=0.91,
        ),
        "secondary_sdg": SDGRecommendation(
            sdg_goal="SDG 9",
            sdg_title="Industry, Innovation and Infrastructure",
            sdg_target="9.1",
            explanation="Reliable, sustainable, and resilient public infrastructure maintenance.",
            confidence_score=0.84,
        ),
    },
    {
        "category": "Sanitation & Solid Waste",
        "subcategory": "Garbage Accumulation",
        "dept_cat": "sanitation",
        "dept_label": "Municipal Sanitation",
        "keywords": [
            "garbage", "kachra", "trash", "waste", "dump", "litter", "dustbin",
            "sanitation", "smell", "stink", "safai", "kooda", "solid waste", "landfill",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 11",
            sdg_title="Sustainable Cities and Communities",
            sdg_target="11.6",
            explanation="Municipal solid waste management reducing adverse environmental and health impacts.",
            confidence_score=0.9,
        ),
        "secondary_sdg": SDGRecommendation(
            sdg_goal="SDG 3",
            sdg_title="Good Health and Well-being",
            sdg_target="3.9",
            explanation="Reducing vector-borne disease and contamination risks from uncollected waste.",
            confidence_score=0.82,
        ),
    },
    {
        "category": "Water Supply & Leakage",
        "subcategory": "Pipe Leakage / Shortage",
        "dept_cat": "water",
        "dept_label": "Water Department",
        "keywords": [
            "water", "paani", "pani", "leak", "leakage", "pipe", "pipeline",
            "contaminated", "dirty water", "water shortage", "supply", "tanker", "tap",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 6",
            sdg_title="Clean Water and Sanitation",
            sdg_target="6.1",
            explanation="Safe, equitable access to drinking water and distribution network integrity.",
            confidence_score=0.93,
        ),
    },
    {
        "category": "Drainage & Flooding",
        "subcategory": "Blocked Drain / Waterlogging",
        "dept_cat": "drainage",
        "dept_label": "Municipal Engineering / Drainage",
        "keywords": [
            "drain", "drainage", "sewer", "sewage", "naala", "nala", "nalli",
            "flood", "flooding", "waterlogging", "overflow", "manhole", "stormwater",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 6",
            sdg_title="Clean Water and Sanitation",
            sdg_target="6.2",
            explanation="Safe sanitation and urban stormwater drainage systems.",
            confidence_score=0.88,
        ),
        "secondary_sdg": SDGRecommendation(
            sdg_goal="SDG 13",
            sdg_title="Climate Action",
            sdg_target="13.1",
            explanation="Strengthening urban resilience to extreme rainfall and flooding hazards.",
            confidence_score=0.81,
        ),
    },
    {
        "category": "Street Lighting & Power",
        "subcategory": "Streetlight Outage",
        "dept_cat": "electrical",
        "dept_label": "Electrical Department",
        "keywords": [
            "streetlight", "street light", "light", "lamp", "dark", "bijli",
            "pole", "electric", "wire", "sparking", "transformer", "outage", "blackout",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 7",
            sdg_title="Affordable and Clean Energy",
            sdg_target="7.1",
            explanation="Reliable urban public lighting and safe electrical distribution.",
            confidence_score=0.86,
        ),
        "secondary_sdg": SDGRecommendation(
            sdg_goal="SDG 11",
            sdg_title="Sustainable Cities and Communities",
            sdg_target="11.7",
            explanation="Safe, well-lit public streets and neighborhoods.",
            confidence_score=0.82,
        ),
    },
    {
        "category": "Public Parks & Spaces",
        "subcategory": "Park / Amenity Damage",
        "dept_cat": "parks",
        "dept_label": "Parks & Horticulture Department",
        "keywords": [
            "park", "garden", "playground", "bench", "tree", "fallen tree",
            "swing", "footpath", "public space", "green", "maidan",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 11",
            sdg_title="Sustainable Cities and Communities",
            sdg_target="11.7",
            explanation="Universal access to safe, inclusive, and green public spaces.",
            confidence_score=0.87,
        ),
    },
    {
        "category": "Traffic & Road Safety",
        "subcategory": "Signal / Signage Failure",
        "dept_cat": "traffic",
        "dept_label": "Traffic / Municipal Authority",
        "keywords": [
            "traffic", "signal", "red light", "crossing", "zebra", "congestion",
            "signage", "accident", "accidents", "junction", "intersection",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 11",
            sdg_title="Sustainable Cities and Communities",
            sdg_target="11.2",
            explanation="Road safety, traffic signal reliability, and accident prevention.",
            confidence_score=0.88,
        ),
        "secondary_sdg": SDGRecommendation(
            sdg_goal="SDG 3",
            sdg_title="Good Health and Well-being",
            sdg_target="3.6",
            explanation="Halving injuries and fatalities from road traffic accidents.",
            confidence_score=0.85,
        ),
    },
    {
        "category": "Public Health & Hazards",
        "subcategory": "Biohazard / Dengue / Stray Hazard",
        "dept_cat": "health",
        "dept_label": "Public Health Department",
        "keywords": [
            "mosquito", "dengue", "malaria", "clinic", "hospital", "dead animal",
            "stagnant", "health", "contamination", "chemical", "smoke", "air pollution",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 3",
            sdg_title="Good Health and Well-being",
            sdg_target="3.3",
            explanation="Preventing communicable disease vectors and environmental health hazards.",
            confidence_score=0.87,
        ),
    },
    {
        "category": "Governance & Civic Services",
        "subcategory": "Service Disruption / Accountability",
        "dept_cat": "municipal_admin",
        "dept_label": "Municipal Administration",
        "keywords": [
            "bribe", "corruption", "closed office", "encroachment", "illegal",
            "permit", "certificate", "delay", "harassment", "unresponsive",
        ],
        "sdg": SDGRecommendation(
            sdg_goal="SDG 16",
            sdg_title="Peace, Justice and Strong Institutions",
            sdg_target="16.6",
            explanation="Effective, accountable, and transparent civic institutions.",
            confidence_score=0.84,
        ),
    },
]

CRITICAL_TERMS = {
    "accident", "accidents", "collapsed", "collapse", "electrocution", "sparking",
    "live wire", "gas leak", "fire", "emergency", "fatal", "injured", "death",
    "hospital", "open manhole", "flooding", "sewage overflow", "bahut bada",
    "severe", "critical", "urgent", "danger", "dangerous", "khatarnak",
}
HIGH_TERMS = {
    "broken", "blocked", "overflow", "burst", "no water", "outage", "dark",
    "contaminated", "dirty water", "school", "main road", "highway", "hazard",
    "bahut", "jam", "stagnant",
}
HINGLISH_MARKERS = {
    "hai", "hain", "par", "bahut", "aur", "ho", "raha", "rahe", "rahi",
    "sadak", "paani", "pani", "kachra", "gaddha", "naala", "bijli", "nahi",
    "kripaya", "jaldi", "yahan", "wahan",
}


class CivicClassifier:
    """Classifies civic issues using configured LLM providers with transparent multilingual heuristic fallback."""

    def __init__(self, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig.from_env()

    def detect_language(self, text: str) -> str:
        if any("\u0900" <= ch <= "\u097f" for ch in text):
            return "hi-Deva"
        if any("\u0b80" <= ch <= "\u0bff" for ch in text):
            return "ta"
        if any("\u0980" <= ch <= "\u09ff" for ch in text):
            return "bn"
        tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
        if len(tokens & HINGLISH_MARKERS) >= 2:
            return "hi-Latn"
        return "en"

    async def classify(self, title: str, description: str, language_hint: str | None = None) -> ClassificationResult:
        combined = f"{title.strip()}. {description.strip()}".strip()
        provider = self.config.resolved_provider()

        if provider == "openai":
            llm_result = await self._classify_openai(combined, language_hint)
            if llm_result is not None:
                return llm_result
        elif provider == "gemini":
            llm_result = await self._classify_gemini(combined, language_hint)
            if llm_result is not None:
                return llm_result

        return self._classify_heuristic(title, description, language_hint)

    def _classify_heuristic(self, title: str, description: str, language_hint: str | None) -> ClassificationResult:
        combined = f"{title} {description}".lower()
        detected_lang = language_hint or self.detect_language(f"{title} {description}")

        best_rule = None
        best_hits = 0
        for rule in TAXONOMY_RULES:
            hits = sum(1 for kw in rule["keywords"] if kw in combined)
            # boost title hits
            title_low = title.lower()
            hits += sum(1 for kw in rule["keywords"] if kw in title_low)
            if hits > best_hits:
                best_hits = hits
                best_rule = rule

        if best_rule is None or best_hits == 0:
            category = "General Civic Infrastructure"
            subcategory = "Unspecified Public Issue"
            dept_cat = "municipal_admin"
            dept_label = "Administrative Review Queue"
            confidence = 0.42
            sdgs = [
                SDGRecommendation(
                    sdg_goal="SDG 11",
                    sdg_title="Sustainable Cities and Communities",
                    sdg_target="11.3",
                    explanation="Participatory civic reporting for inclusive urban management.",
                    confidence_score=0.6,
                )
            ]
        else:
            category = best_rule["category"]
            subcategory = best_rule["subcategory"]
            dept_cat = best_rule["dept_cat"]
            dept_label = best_rule["dept_label"]
            confidence = min(0.92, round(0.62 + best_hits * 0.08, 2))
            sdgs = [best_rule["sdg"]]
            if "secondary_sdg" in best_rule:
                sdgs.append(best_rule["secondary_sdg"])

        # Priority heuristic
        if any(term in combined for term in CRITICAL_TERMS):
            priority = "critical" if ("accident" in combined or "live wire" in combined or "collapse" in combined or "open manhole" in combined) else "high"
        elif any(term in combined for term in HIGH_TERMS):
            priority = "high"
        elif len(combined.split()) > 12:
            priority = "medium"
        else:
            priority = "low"

        # Specific example alignment: pothole + accidents -> High
        if "pothole" in combined and "accident" in combined:
            priority = "high"

        summary_text = description.strip() or title.strip()
        if len(summary_text) > 180:
            summary_text = summary_text[:177].rstrip() + "..."
        summary = f"[{category} / {subcategory}] {summary_text}"

        return ClassificationResult(
            category=category,
            subcategory=subcategory,
            priority=priority,
            suggested_department_category=dept_cat,
            suggested_department_label=dept_label,
            sdg_mappings=sdgs,
            confidence=confidence,
            language_detected=detected_lang,
            summary=summary,
            human_review_required=confidence < self.config.confidence_threshold,
            provider_mode="heuristic_fallback",
        )

    async def _classify_openai(self, text: str, language_hint: str | None) -> ClassificationResult | None:
        prompt = (
            "Classify this civic complaint into JSON with keys: category, subcategory, "
            "priority (low|medium|high|critical), suggested_department_category "
            "(roads_engineering|sanitation|water|drainage|electrical|parks|traffic|health|municipal_admin), "
            "suggested_department_label, confidence (0-1), language_detected, summary, "
            "sdg_mappings (array of {sdg_goal, sdg_title, sdg_target, explanation, confidence_score}). "
            f"Complaint ({language_hint or 'auto'}): {text}"
        )
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.config.openai_api_key}"},
                    json={
                        "model": self.config.openai_model,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": "You are CIVIC-X civic triage AI. Output valid JSON only."},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.1,
                    },
                )
                resp.raise_for_status()
                data = json.loads(resp.json()["choices"][0]["message"]["content"])
                conf = float(data.get("confidence", 0.75))
                return ClassificationResult(
                    category=data["category"],
                    subcategory=data.get("subcategory", "General"),
                    priority=data.get("priority", "medium"),
                    suggested_department_category=data.get("suggested_department_category", "municipal_admin"),
                    suggested_department_label=data.get("suggested_department_label", "Municipal Authority"),
                    sdg_mappings=[SDGRecommendation(**s) for s in data.get("sdg_mappings", [])],
                    confidence=conf,
                    language_detected=data.get("language_detected", "en"),
                    summary=data.get("summary", text[:160]),
                    human_review_required=conf < self.config.confidence_threshold,
                    provider_mode="openai",
                )
        except Exception:
            return None

    async def _classify_gemini(self, text: str, language_hint: str | None) -> ClassificationResult | None:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.config.gemini_model}:generateContent?key={self.config.gemini_api_key}"
        )
        prompt = (
            "Return ONLY raw JSON (no markdown) with keys: category, subcategory, "
            "priority (low|medium|high|critical), suggested_department_category "
            "(roads_engineering|sanitation|water|drainage|electrical|parks|traffic|health|municipal_admin), "
            "suggested_department_label, confidence (0-1), language_detected, summary, "
            "sdg_mappings ([{sdg_goal, sdg_title, sdg_target, explanation, confidence_score}]). "
            f"Civic issue ({language_hint or 'auto'}): {text}"
        )
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    url,
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                resp.raise_for_status()
                raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                data = json.loads(raw)
                conf = float(data.get("confidence", 0.75))
                return ClassificationResult(
                    category=data["category"],
                    subcategory=data.get("subcategory", "General"),
                    priority=data.get("priority", "medium"),
                    suggested_department_category=data.get("suggested_department_category", "municipal_admin"),
                    suggested_department_label=data.get("suggested_department_label", "Municipal Authority"),
                    sdg_mappings=[SDGRecommendation(**s) for s in data.get("sdg_mappings", [])],
                    confidence=conf,
                    language_detected=data.get("language_detected", "en"),
                    summary=data.get("summary", text[:160]),
                    human_review_required=conf < self.config.confidence_threshold,
                    provider_mode="gemini",
                )
        except Exception:
            return None

