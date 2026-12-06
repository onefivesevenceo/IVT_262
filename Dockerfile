FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev
COPY alembic.ini .
COPY migrations ./migrations
COPY src/web/start.sh /app/start.sh
CMD ["sh", "/app/start.sh"]
