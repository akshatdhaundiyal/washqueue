# Use python slim image
FROM python:3.11-slim

# Install uv binary from official astral image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy pyproject config and lock file
COPY pyproject.toml uv.lock /app/

# Install python dependencies natively using uv sync
RUN uv sync --frozen --no-cache --no-dev

# Copy application code
COPY app/ /app/app/
COPY alembic.ini /app/alembic.ini
COPY alembic/ /app/alembic/

# Configure execution environment
ENV PYTHONUNBUFFERED=1
EXPOSE 8000

# Production default; docker-compose.yml overrides this with --reload for development
CMD ["uv", "run", "--no-dev", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
