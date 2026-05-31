#!/bin/sh
set -e

echo "==> Belgeler kontrol ediliyor..."
python - <<'PY'
import os
from src.ingest import ingest_documents
from src.store import document_count

count = document_count()
reingest = os.getenv("REINGEST", "false").lower() == "true"

if count == 0 or reingest:
    print("Belgeler indeksleniyor...")
    result = ingest_documents(clear=reingest)
    print(result)
else:
    print(f"Veritabanı hazır ({count} parça)")
PY

echo "==> Web servisi başlatılıyor (port ${WEB_PORT:-7860})..."
exec python -c "from web.app import run; run()"
