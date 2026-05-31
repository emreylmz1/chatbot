# Docker ile Sunucuda Çalıştırma

## Gereksinimler

- Docker + Docker Compose
- Sunucuda en az **8 GB RAM** (ilk açılışta modeller indirilir ~2.5 GB)
- `documents/` içine `.txt` dosyalarınız

## Hızlı başlangıç

```bash
# 1) Projeyi sunucuya kopyala
cd /opt/belge-asistani   # veya proje klasörün

# 2) txt dosyalarını documents/ içine koy
ls documents/

# 3) Build + çalıştır
docker compose up -d --build

# 4) Logları izle (ilk seferde model indirme 5-15 dk sürebilir)
docker compose logs -f belge-asistani
```

Tarayıcı: `http://SUNUCU-IP:7860`

## Yeni belge ekledikten sonra

```bash
REINGEST=true docker compose up -d --build
```

veya:

```bash
docker compose exec belge-asistani python -c "from src.ingest import ingest_documents; print(ingest_documents(clear=True))"
```

## İnternet linki (Cloudflare tünel)

Arkadaşınız farklı evdeyse:

```bash
docker compose --profile public up -d --build
docker compose logs -f cloudflared
```

Logda `https://....trycloudflare.com` linkini görürsünüz.

## Ortam değişkenleri (.env dosyası)

Proje kökünde `.env` oluşturabilirsiniz:

```env
PORT=7860
LLM_DEVICE=cpu
HF_TOKEN=hf_xxxx
REINGEST=false
```

## Soru logları

```bash
cat data/logs/questions.jsonl
```

Volume ile host'ta kalır: `./data/logs/questions.jsonl`

## Durdurma

```bash
docker compose down
```

## GPU (opsiyonel, NVIDIA sunucu)

`docker-compose.yml` içinde `LLM_DEVICE=cuda` ve NVIDIA runtime gerekir.
CPU modu çoğu sunucu için yeterlidir (daha yavaş ama stabil).
