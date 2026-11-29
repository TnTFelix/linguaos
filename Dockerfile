FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

# Copy standalone Web App HTML (mounted by FastAPI at /app) and API source
COPY linguaos_webapp.html /workspace/linguaos_webapp.html
COPY apps/api /workspace/apps/api

WORKDIR /workspace/apps/api

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir .

EXPOSE 8000

# Respect dynamic $PORT injected by Railway / Render / Cloud Run (defaults to 8000)
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
