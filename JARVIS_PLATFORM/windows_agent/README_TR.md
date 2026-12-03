# Windows yardımcı uygulaması - plan ve güvenlik

Bu klasör şu an yayınlanabilir uzaktan kontrol ajanı değildir. Mevcut ZIP'teki `app.py`, Windows'ta yerel sohbet, hatırlatıcı ve yalnızca Not Defteri / Hesap Makinesi / Paint / Dosya Gezgini açma özellikleri sağlar.

Telefon uygulamasından PC kontrolü eklemek için:
1. Windows ajanı bilgisayarda kullanıcı oturumunda çalışmalı.
2. Kullanıcı telefondan eşleştirme kodu üretmeli.
3. Windows ekranında bu eşleştirme açıkça onaylanmalı.
4. Komutlar sabit izin listesiyle sınırlandırılmalı; silme, ödeme, parola ve güvenlik ayarları gibi işlemler her zaman ayrıca onay istemeli.
5. Ajan yalnızca TLS üzerinden sunucuya bağlanmalı; internete açık kontrol portu açılmamalı.

Bu nedenle bu pakette uzaktan komut çalıştıran, güvensiz bir servis eklenmemiştir.
