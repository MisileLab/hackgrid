# Stage 1: Build React Frontend
FROM node:20-alpine AS frontend
WORKDIR /app
RUN corepack enable && corepack prepare yarn@4.12.0 --activate
COPY frontend/package.json frontend/yarn.lock ./
RUN yarn install
COPY frontend/ ./
RUN yarn build

# Stage 2: Python Backend
FROM python:3.14-slim
WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app"
COPY backend/ ./backend/
COPY --from=frontend /app/dist ./static

ENV PORT=8080
CMD ["sh", "-c", "python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT"]
