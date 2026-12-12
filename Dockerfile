FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
FROM ghcr.io/astral-sh/uv:0.11.33 AS uv
FROM python:3.13-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 UV_PYTHON_DOWNLOADS=never PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
COPY backend/ ./backend/
COPY scripts/verify_evidence.py ./scripts/verify_evidence.py
COPY migrations/ ./migrations/
RUN uv sync --frozen --no-dev && useradd -u 10001 -m sentinel && mkdir /app/data && chown sentinel /app/data
COPY --from=ui /ui/dist ./frontend/dist/
USER sentinel
HEALTHCHECK --interval=15s --timeout=4s CMD ["python","-c","import urllib.request;urllib.request.urlopen('http://127.0.0.1:8765/api/v1/health',timeout=2)"]
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8765","--no-access-log"]
