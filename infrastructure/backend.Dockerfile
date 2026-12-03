FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY ai-engine /app/ai-engine
COPY backend /app/backend

WORKDIR /app/backend
RUN uv pip install --system --no-cache -e /app/ai-engine -r pyproject.toml

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]

