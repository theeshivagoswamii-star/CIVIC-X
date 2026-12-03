"""Spatial-temporal civic risk pattern analysis and statistical hotspot estimation."""

from __future__ import annotations

from collections import Counter, defaultdict
from pydantic import BaseModel


class HistoricalIssuePoint(BaseModel):
    category: str
    city: str
    latitude: float | None = None
    longitude: float | None = None
    priority: str = "medium"
    status: str = "SUBMITTED"


class RiskHotspot(BaseModel):
    city: str
    category: str
    center_lat: float
    center_lng: float
    incident_count: int
    severity_index: float
    confidence_indicator: float
    risk_level: str  # "low" | "moderate" | "elevated" | "high"
    recommendation: str
    is_estimate: bool = True
    methodology_note: str = (
        "Statistical estimate derived from historical civic report density; not a confirmed incident."
    )


class CivicRiskAnalyzer:
    """Identifies recurring spatial-temporal civic infrastructure patterns."""

    PRIORITY_WEIGHT = {"low": 1.0, "medium": 1.5, "high": 2.2, "critical": 3.0}

    def analyze_hotspots(self, points: list[HistoricalIssuePoint]) -> list[RiskHotspot]:
        # Grid clustering (~2.2 km cells at 0.02 degrees)
        clusters: dict[tuple[str, str, float, float], list[HistoricalIssuePoint]] = defaultdict(list)
        for pt in points:
            if pt.latitude is None or pt.longitude is None:
                continue
            grid_lat = round(round(pt.latitude / 0.02) * 0.02, 4)
            grid_lng = round(round(pt.longitude / 0.02) * 0.02, 4)
            clusters[(pt.city, pt.category, grid_lat, grid_lng)].append(pt)

        hotspots: list[RiskHotspot] = []
        cat_totals = Counter(p.category for p in points)

        for (city, category, grid_lat, grid_lng), items in clusters.items():
            count = len(items)
            avg_lat = round(sum(i.latitude for i in items if i.latitude is not None) / count, 5)
            avg_lng = round(sum(i.longitude for i in items if i.longitude is not None) / count, 5)
            weighted = sum(self.PRIORITY_WEIGHT.get(i.priority, 1.5) for i in items)
            unresolved = sum(1 for i in items if i.status not in {"RESOLVED", "CLOSED"})
            severity_index = round((weighted / max(1, count)) * (1 + unresolved / max(1, count)) * min(count, 5), 2)

            if count >= 4 or severity_index >= 6.0:
                risk_level = "high"
            elif count >= 2 or severity_index >= 3.5:
                risk_level = "elevated"
            elif count == 1 and unresolved == 1:
                risk_level = "moderate"
            else:
                risk_level = "low"

            total_for_cat = max(1, cat_totals[category])
            confidence = round(min(0.95, 0.38 + (count / max(3, total_for_cat)) * 0.52), 2)

            hotspots.append(
                RiskHotspot(
                    city=city,
                    category=category,
                    center_lat=avg_lat,
                    center_lng=avg_lng,
                    incident_count=count,
                    severity_index=severity_index,
                    confidence_indicator=confidence,
                    risk_level=risk_level,
                    recommendation=self._recommendation_for(category, count, unresolved),
                )
            )

        hotspots.sort(key=lambda h: (h.severity_index, h.incident_count), reverse=True)
        return hotspots[:12]

    @staticmethod
    def _recommendation_for(category: str, count: int, unresolved: int) -> str:
        c = category.lower()
        if "road" in c:
            return f"Schedule preventive resurfacing audit ({count} reports, {unresolved} open)."
        if "drain" in c or "flood" in c:
            return f"Pre-monsoon desilting and stormwater capacity inspection recommended ({count} reports)."
        if "water" in c:
            return f"Inspect distribution mains for pressure loss or joint fatigue ({count} reports)."
        if "sanitation" in c or "waste" in c:
            return f"Increase collection frequency and deploy secondary bin capacity ({count} reports)."
        if "light" in c:
            return f"Audit feeder circuit and replace aging luminaires ({count} reports)."
        return f"Conduct preventive departmental field inspection ({count} historical reports)."

