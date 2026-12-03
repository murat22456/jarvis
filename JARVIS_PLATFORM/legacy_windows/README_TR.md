# JARVIS - Temiz Windows kurulumu

## Gereksinimler
- Windows 10/11
- Python 3.10 veya üzeri (kurulumda **Add Python to PATH** seçili olmalı)
- İnternet bağlantısı
- Google AI Studio API anahtarı

## Kurulum
1. ZIP dosyasını `C:\JARVIS_YENI` gibi kısa bir klasöre tamamen ayıkla.
2. Klasörün içindeki `install_windows.bat` dosyasına çift tıkla.
3. Kurulum tamamlanınca `.env` dosyasını Not Defteri ile aç.
4. `GEMINI_API_KEY=` satırının sağına Google AI Studio'dan aldığın yeni anahtarı yaz.
5. Kaydet ve kapat.
6. `start_windows.bat` dosyasına çift tıkla.

## Özellikler
- Gemini ile Türkçe sohbet
- SQLite üzerinde yerel konuşma hafızası
- Hatırlatıcılar
- Open-Meteo üzerinden şehir hava durumu
- Web aramasını varsayılan tarayıcıda açma
- Sınırlı ve izin listeli Windows programı açma

## Önemli güvenlik notları
- API anahtarını kimseyle paylaşma ve ekran görüntüsünde gösterme.
- Daha önce fotoğrafta görünen anahtar/token varsa Google AI Studio'dan iptal edip yenisini üret.
- Bilgisayar kontrolü sınırsız değildir. Bu sürüm yalnızca Not Defteri, Hesap Makinesi, Paint ve Dosya Gezgini açar.
- Bu paket Windows bilgisayarda çalışan masaüstü uygulamasıdır; iPhone'da bağımsız iOS uygulaması değildir.
- Gemini model erişimi, kota ve geçici servis yoğunluğu Google hesabına göre değişebilir. Program model adaylarını dener ancak API servisinin her zaman erişilebilir olacağını garanti edemez.

## Sorun giderme
- `GEMINI_API_KEY bulunamadı`: `.env` dosyasını kontrol et.
- `No module named ...`: `install_windows.bat` dosyasını tekrar çalıştır.
- 403/401: API anahtarı ve Google AI Studio erişimini kontrol et.
- 429/503: Kota veya geçici yoğunluk olabilir; biraz sonra tekrar dene.
- 404: Hesabının erişebildiği modeller listesinde uygun model olmayabilir; `.env` içindeki `GEMINI_MODEL` satırını boş bırak.

## Dosyalar
- `app.py`: uygulama
- `requirements.txt`: Python paketleri
- `.env.example`: ayar şablonu
- `install_windows.bat`: kurulum
- `start_windows.bat`: başlatma
