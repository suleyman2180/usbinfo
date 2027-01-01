# usbinfo — Teknik devir ve iş planı

27 Aralık 2026 · İncelemeye hazır · [İncelenen master sürümü](https://github.com/suleyman2180/usbinfo/commit/70a0aab611670907d0d8e1096de14babcf1f9bd7) · Çalışma dalı `handoff/repo-review-20261227-7750`

## Mevcut durum ve kanıtlar

`usb_monitor.py` Linux üzerinde pyudev ile `block` alt sisteminin `partition` olaylarını dinliyor. `add` ve USB koşulu sağlanınca iki saniye bekliyor, psutil ile bağlama noktasını buluyor ve `notify-send` çağırıyor. Tam eşleşme bulunamazsa `startswith` ile ikinci arama yapılıyor. README kökte bulunamadı.

## İlk adım

Fiziksel disk kullanmadan `psutil.disk_partitions` sonucunu taklit et. Olay `/dev/sdb1` için geldiğinde yalnızca `/dev/sdb10` bağlı olsun. Bildirimde diğer bölümün kapasitesinin görünmediğini kontrol et.

## Öncelikli işler ve kabul ölçütleri

- [ ] **P1 — Doğru bölümü eşleştir** Önek kontrolünü tam aygıt kimliğiyle değiştir. `device_node` yoksa olayı güvenle atla. Benzer adlar, etiketsiz bellek ve birden çok bölüm için yanlış kapasite gösterilmemeli.

- [ ] **P2 — Olayları bekletme** `handle_usb_event` içindeki sabit `time.sleep(2)` yerine süre sınırı olan tekrar kontrolü tasarla. Geç bağlanma, hızla çıkarma ve arka arkaya iki aygıt takma durumlarını dene. Bir olay diğerini engellememeli ve geçersiz bildirim kalmamalı.

- [ ] **P3 — Kurulum ve hata bildirimi** README içine pyudev, psutil, notify-send ve masaüstü oturumu gereksinimlerini yaz. `send_notification` içindeki `check=False` nedeniyle dönüş kodunu ayrıca incele. Bildirim servisi yoksa anlaşılır uyarı verip dinlemeyi sürdür.

## Doğrulama ve teslim

`python3 -m py_compile usb_monitor.py` ve `command -v notify-send` ile başla. `bytes_to_gb(1073741824)` için beklenen değer 1 ve ikili birim etiketi GiB. Taklit olay testlerinden sonra izinli bir Linux masaüstünde tek bildirim ve doğru boş alan değerini doğrula.

Bu devirde yalnızca belge değişti. Bulgular seçili dosyaların statik incelemesine dayanıyor. Çalışma zamanı testleri yapılmadı. İşleri kapatırken denenen sürümü, ortamı ve beklenen sonuçla gerçekleşen sonucu kaydet.

## 30 Aralık 2026 — P1 kontrol noktası
- [x] P1: iki betik de yalnızca tam aygıt yolunu kabul ediyor. Eksik düğüm atlanıyor, mount kimliği kapasite okumadan önce/sonra kontrol ediliyor, psutil'in boş alan değeri korunuyor. Eşleşme doğrulanamazsa kapasite gösterilmiyor. GiB birimi düzeltildi.
- Beş sentetik regresyon: önce 2 yanlış eşleşme, eksik düğüm istisnası ve 2 eksik ortak yardımcı hatası; sonra 5/5 başarılı. Fiziksel aygıt/masaüstü bildirim testi yapılmadı.
- P2/P3 sırada. Master'da ayrı README eklendi (10905222346aa3c89f4b70e011cc268c2b9fd9f1); bağımsız README eklenmeyecek.

## 30 Aralık 2026 — P2/P3 kontrol noktası
- [x] P2: iki gerçek komut satırı giriş noktası aynı olay döngüsünü kullanıyor. 250 ms boş poll dinlemeyi sonlandırmıyor; her bölüm ayrı 5 saniyelik süre, ekleme/çıkarma sıra numarası ve düğüm/sistem yolu ile takip ediliyor. Çıkarma veya yeniden ekleme, kapasite okuması sırasında gelen olaylar da dahil, eski bekleyen bildirimi iptal ediyor.
- [x] P3: iki betik de `notify-send` kullanıyor. Bildirim yardımcı işlemleri ana döngüde beklenmeden izleniyor; hata kodu, eksik ikili, kuyruk sınırı ve üç saniye zaman aşımı anlaşılır uyarıyla ele alınıyor. Gerçek masaüstü/USB erişimi kullanılmadı.
- Kurulum, dependencies, etkin masaüstü/D-Bus, GiB, bilinen sınırlamalar ve test komutları [KULLANIM.md](KULLANIM.md) içinde. Master'da zaten ayrı README bulunduğu için aynı yolda ekleme yapılmadı; birleştirmeden sonra mevcut README'nin yeni ortak bildirim altyapısına uyarlanması gerekir.
- Doğrulama: P1 öncesindeki beş regresyon, P2/P3'te on yeni başarısız test, ek iki yarış durumu testi (önce başarısız, düzeltme sonrası başarılı); tüm 20 test başarılı ve py_compile geçti. Gerçek fiziksel aygıt, gerçek masaüstü bildirim servisi ve çekirdek seviyesinde engellenen disk sorgusu doğrulanmadı. Kullanıcı onayı olmadan master'a birleştirme/çalışan servis değiştirme yok.


## 1 Ocak 2027 — Birleştirme sonrası regresyon ve kullanım

- 30 Aralık iki kod commit'i, sahibin onayıyla master'a PR #1 olarak birleştirildi: [5bcca0e](https://github.com/suleyman2180/usbinfo/commit/5bcca0e71363fa703e47dd48508853c5d93948b3). Devir dalı bu sürüme fast-forward edildi; mevcut README korundu.
- Erişim reddedilen bir mount aynı aygıtın başka doğrulanabilir bağlama noktasını artık gizlemiyor. Sıra numarası eksik yinelenen olay ile farklı sysfs yolundan gelen eski çıkarma olayı güvenle ele alınıyor. Udev'in doğrudan bus alanı yoksa yalnız pozitif USB atası kabul ediliyor. Yoğun olay kuyruğunda yardımcı işlem temizliği sürüyor.
- 26 sentetik test, Python 3.8/3.12 [CI 53122615826](https://github.com/suleyman2180/usbinfo/actions/runs/53122615826) başarılı. Bağımlılık listesi ve yok sayma kuralları eklendi. README ve KULLANIM güncellendi.
- Fiziksel USB, gerçek D-Bus bildirimi, çekirdek disk sorgusu gecikmesi hâlâ canlı donanımda test edilmedi. Bu oturumda master, masaüstü ayarları veya fiziksel cihazlar değiştirilmedi.
