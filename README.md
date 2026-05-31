# Yerel Bilgi Asistanı

Kendi `.txt` dosyalarınızı öğrenen ve sorularınıza cevap veren tamamen yerel (offline) bir sistem.

## Nasıl çalışır?

1. **Öğrenme**: Metinleriniz küçük parçalara bölünür ve vektör veritabanına kaydedilir.
2. **Soru sorma**: Sorunuzla en alakalı parçalar bulunur.
3. **Cevap**: Yerel LLM (Qwen 2.5 3B) sadece o parçalara dayanarak cevap üretir.

8-10 KB'lık küçük dosyalar için idealdir. Fine-tuning gerekmez.

## Kurulum

```powershell
cd c:\Users\Emre\Desktop\llm
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

İlk çalıştırmada otomatik indirilir:
- Embedding modeli (~470 MB)
- LLM modeli (~2 GB)

## Kullanım

### 1. Belgeleri ekle

`.txt` dosyalarınızı `documents/` klasörüne koyun.

### 2. Öğren

```powershell
python main.py ogren
```

### 3. Soru sor

```powershell
python main.py sor "TeknoSoft'un çalışma saatleri nedir?"
```

veya sohbet modu:

```powershell
python main.py sohbet
```

## Komutlar

| Komut | Açıklama |
|-------|----------|
| `python main.py ogren` | Belgeleri indeksle |
| `python main.py ogren --temizle` | Eski veriyi sil, yeniden öğren |
| `python main.py sor` | Tek soru sor |
| `python main.py sohbet` | Sürekli soru-cevap |

## Donanım

GTX 1080 (8 GB) ile test edilmiştir. GPU kullanılır; yoksa CPU'ya düşer.

## Notlar

- Sadece `.txt` dosyaları desteklenir (UTF-8).
- Yeni belge ekledikten sonra `python main.py ogren` tekrar çalıştırın.
- Model bilgileri `data/` klasöründe saklanır.
