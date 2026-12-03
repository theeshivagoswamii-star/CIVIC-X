"""Configuration for CIVIC-X AI Engine."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class AIConfig:
    provider: str = "auto"
    confidence_threshold: float = 0.72
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    @classmethod
    def from_env(cls) -> "AIConfig":
        return cls(
            provider=os.getenv("AI_PROVIDER", "auto").lower(),
            confidence_threshold=float(os.getenv("AI_CONFIDENCE_THRESHOLD", "0.72")),
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
            openai_embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small").strip(),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip(),
        )

    def resolved_provider(self) -> str:
        if self.provider == "fallback":
            return "heuristic_fallback"
        if self.provider == "openai" and self.openai_api_key:
            return "openai"
        if self.provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.provider == "auto":
            if self.openai_api_key:
                return "openai"
            if self.gemini_api_key:
                return "gemini"
        return "heuristic_fallback"

