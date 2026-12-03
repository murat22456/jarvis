# JARVIS Platform - başlangıç monorepo paketi

Bu paket; iOS/Android için Flutter istemcisi ve Gemini kullanan FastAPI sunucu başlangıcını içerir. Eski Windows masaüstü uygulamanız ayrı tutulabilir; bu ZIP henüz App Store / Google Play'e yüklenmeye hazır imzalı uygulama değildir.

## İçerik
- `mobile/`: Flutter iOS + Android uygulaması. İlk açılışta ad sorar; kurulum kimliğiyle kullanıcı verisini ayırır. Türkçe konuşma tanıma ve sesli yanıt için paketler eklenmiştir.
- `server/`: FastAPI, Gemini sunucu bağlantısı, kullanıcı kaydı, konuşma geçmişi, hatırlatıcı API'si ve sürüm endpoint'i.
- `windows_agent/`: Güvenli Windows-PC eşleştirme için mimari notları.

## 1. Sunucu kurulumu
Python 3.11+ önerilir.
```bash
cd server
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
```
`.env` dosyasına yeni Gemini API anahtarını ve en az 32 karakterlik rastgele `JARVIS_SECRET` yazın. API anahtarı mobil uygulamaya konulmaz.
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```
İnternete açmadan önce HTTPS/TLS reverse proxy, güvenlik duvarı, yedekleme, rate limit, gizlilik metni, veri silme akışı ve üretim veritabanı yapılandırılmalıdır.

## 2. Mobil uygulama
Flutter SDK kurulu olmalıdır.
```bash
cd mobile
flutter pub get
flutter run --dart-define=JARVIS_API=https://YOUR_SERVER_DOMAIN
```
Android:
```bash
flutter build appbundle --release --dart-define=JARVIS_API=https://YOUR_SERVER_DOMAIN
```
iOS (macOS ve Xcode gerekir):
```bash
flutter build ipa --release --dart-define=JARVIS_API=https://YOUR_SERVER_DOMAIN
```
Mikrofon ve konuşma tanıma izin açıklamalarını AndroidManifest.xml ve iOS Info.plist içine ekleyin. Store yayınları için geliştirici hesapları, imzalama, ekran görüntüleri, yaş derecelendirmesi ve mağaza incelemesi gerekir.

## 3. İsimle giriş ve gizlilik
Kullanıcı ilk açılışta adını girer. Uygulama cihaz için rastgele kurulum kimliği üretir ve sunucudan erişim belirteci alır. Bu parola/kimlik doğrulaması değildir: cihaz kimliği kaybolursa hesabı kurtarmak mümkün olmayabilir; adı bilen biri tek başına hesabı devralmamalıdır. Gerçek herkese açık hizmette e-posta/Apple/Google ile hesap kurtarma seçeneği eklenmesi önerilir.

## 4. Güncellemeler
`/v1/app-version` sürüm ve mağaza bağlantılarını verir. iOS ve Android'de gerçek uygulama güncellemeleri App Store / Google Play üzerinden dağıtılır; sessizce mağaza dışı uygulama değiştirme yapılmaz. `APP_VERSION`, `ANDROID_STORE_URL` ve `IOS_STORE_URL` değerlerini yayın sırasında ayarlayın.

## Önemli kapsam notu
Bu bir ilk entegre geliştirme iskeletidir; üretim yayını değildir. Sunucuya deploy edilmedi, Flutter derlemesi / gerçek cihaz mikrofon testi / mağaza incelemesi yapılmadı. Uzaktan Windows kontrolü henüz uygulanmadı; güvenli eşleştirme ve onay akışı tamamlanmadan etkinleştirilmemelidir.
