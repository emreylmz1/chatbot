FROM python:3.10-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Docker'da CPU yeterli (Linux'ta GPT4All CPU destekler)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY config.py main.py ./
COPY src/ src/
COPY web/ web/
COPY documents/ documents/
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENV PYTHONUNBUFFERED=1 \
    LLM_DEVICE=cpu \
    WEB_HOST=0.0.0.0 \
    WEB_PORT=7860 \
    HF_HOME=/root/.cache/huggingface

RUN mkdir -p /app/data/logs

EXPOSE 7860

VOLUME ["/app/documents", "/app/data", "/root/.cache"]

ENTRYPOINT ["/entrypoint.sh"]
