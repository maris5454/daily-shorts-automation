# Daily Shorts Automation

GitHub Actions her gün Türkiye saatiyle 20:00'de dikey bilgi videosu üretip YouTube'a yüklemek üzere ayarlanmıştır.

## YouTube bağlantısı
Otomatik yayın için Google Cloud'da YouTube Data API v3 etkinleştirilmiş OAuth istemcisi ve kanalınıza ait refresh token gerekir. GitHub deposunda **Settings → Secrets and variables → Actions** bölümüne şu Actions secrets değerlerini ekleyin:

- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

Bu bilgiler olmadan YouTube'a otomatik yükleme yapılamaz. Gizli anahtarları koda yazmayın.

## Çalıştırma
**Actions → Daily YouTube Shorts → Run workflow** ile elle başlatılabilir. Zamanlanmış çalışma 17:00 UTC (Türkiye'de 20:00).

İlk sürüm sabit aile dostu bilgi listesinden Türkçe seslendirme ve İngilizce metinli görsel üretir. Henüz canlı trend araştırması yapmaz veya kanal analitiğine göre en iyi saati hesaplamaz.
