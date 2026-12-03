"""CIVIC-X FastAPI application entry point."""

from __future__ import annotations

from collections import defaultdict
from contextlib import asynccontextmanager
import time
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.v1.router import api_v1_router
from .core.config import get_settings
from .core.database import Base, SessionLocal, engine
from .services.seed_service import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    yield


settings = get_settings()

app = FastAPI(
    title="CIVIC-X API",
    description="Civic Intelligence & Resolution Network — Modular GovTech Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory sliding window rate limiter (Redis-ready interface for multi-worker deployments)
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _RATE_BUCKETS[client_ip]
    _RATE_BUCKETS[client_ip] = [t for t in bucket if now - t < 60.0]
    if len(_RATE_BUCKETS[client_ip]) > 240:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Please retry shortly."})
    _RATE_BUCKETS[client_ip].append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(api_v1_router)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "civicx-backend", "version": "1.0.0"}


@app.websocket("/ws/civic-feed")
async def civic_feed_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        await websocket.send_json({"event": "connected", "channel": "civic-feed"})
        while True:
            msg = await websocket.receive_text()
            await websocket.send_json({"event": "heartbeat", "echo": msg})
    except WebSocketDisconnect:
        pass

