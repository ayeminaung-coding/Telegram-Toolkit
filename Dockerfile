FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY tgmerger ./tgmerger
RUN pip install --no-cache-dir ".[mcp]"

RUN useradd --create-home --uid 1000 bot \
    && mkdir -p /app/data /app/downloads \
    && chown -R bot:bot /app
USER bot

ENV DATA_DIR=/app/data DOWNLOAD_DIR=/app/downloads PYTHONUNBUFFERED=1
CMD ["python", "-m", "tgmerger"]
