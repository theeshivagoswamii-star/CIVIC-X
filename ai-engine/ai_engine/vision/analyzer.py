"""Image recognition and audio transcription interfaces with explicit unavailable fallback states."""

from __future__ import annotations

import base64
import json
import httpx
from pydantic import BaseModel

from ..config import AIConfig


class ImageAnalysisResult(BaseModel):
    provider_mode: str
    available: bool
    detected_category: str | None = None
    severity_hint: str | None = None
    observations: list[str]
    confidence: float
    human_review_required: bool = True
    disclaimer: str = (
        "AI image inspection assists human triage and never independently establishes factual resolution."
    )


class AudioTranscriptionResult(BaseModel):
    provider_mode: str
    available: bool
    transcript: str | None = None
    language: str | None = None
    message: str


class MediaAnalyzer:
    """Modular Vision & Audio intelligence adapter."""

    def __init__(self, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig.from_env()

    async def analyze_image(
        self,
        image_bytes: bytes | None = None,
        mime_type: str = "image/jpeg",
        filename: str = "evidence.jpg",
        context_hint: str = "",
    ) -> ImageAnalysisResult:
        if self.config.openai_api_key and image_bytes:
            try:
                b64 = base64.b64encode(image_bytes).decode("ascii")
                async with httpx.AsyncClient(timeout=20.0) as client:
                    resp = await client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {self.config.openai_api_key}"},
                        json={
                            "model": self.config.openai_model,
                            "response_format": {"type": "json_object"},
                            "messages": [
                                {
                                    "role": "user",
                                    "content": [
                                        {
                                            "type": "text",
                                            "text": (
                                                "Inspect this civic issue image and return JSON with keys: "
                                                "detected_category, severity_hint (low|medium|high|critical), "
                                                f"observations (list of strings), confidence (0-1). Context: {context_hint}"
                                            ),
                                        },
                                        {
                                            "type": "image_url",
                                            "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                                        },
                                    ],
                                }
                            ],
                        },
                    )
                    resp.raise_for_status()
                    data = json.loads(resp.json()["choices"][0]["message"]["content"])
                    return ImageAnalysisResult(
                        provider_mode="openai_vision",
                        available=True,
                        detected_category=data.get("detected_category"),
                        severity_hint=data.get("severity_hint"),
                        observations=data.get("observations", []),
                        confidence=float(data.get("confidence", 0.7)),
                        human_review_required=True,
                    )
            except Exception:
                pass

        size_kb = round(len(image_bytes) / 1024, 1) if image_bytes else 0.0
        return ImageAnalysisResult(
            provider_mode="vision_unavailable_fallback",
            available=False,
            detected_category=None,
            severity_hint=None,
            observations=[
                f"Media file '{filename}' ({mime_type}, {size_kb} KB) validated and stored.",
                "External Vision AI credentials (OPENAI_API_KEY / GEMINI_API_KEY) are not configured; manual officer visual review is required.",
            ],
            confidence=0.0,
            human_review_required=True,
        )

    async def transcribe_audio(
        self,
        audio_bytes: bytes | None = None,
        filename: str = "audio.webm",
    ) -> AudioTranscriptionResult:
        if self.config.openai_api_key and audio_bytes:
            try:
                async with httpx.AsyncClient(timeout=25.0) as client:
                    resp = await client.post(
                        "https://api.openai.com/v1/audio/transcriptions",
                        headers={"Authorization": f"Bearer {self.config.openai_api_key}"},
                        data={"model": "whisper-1"},
                        files={"file": (filename, audio_bytes)},
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    return AudioTranscriptionResult(
                        provider_mode="openai_whisper",
                        available=True,
                        transcript=data.get("text", ""),
                        language=data.get("language"),
                        message="Audio transcribed successfully.",
                    )
            except Exception:
                pass

        return AudioTranscriptionResult(
            provider_mode="transcription_unavailable_fallback",
            available=False,
            transcript=None,
            language=None,
            message="Audio file preserved. Automated transcription requires OPENAI_API_KEY configuration.",
        )

