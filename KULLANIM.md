# USBInfo — Kurulum ve kullanım (devir dalı)

Linux masaüstünde yeni bağlanan depolama bölümlerinin bilgilerini görüntüler.
Takip etmek istediğiniz cihazlara göre **yalnızca bir** betiği açın.

## Ubuntu/Debian

Normal kullanıcı olarak, bir masaüstü terminalinde:

```bash
sudo apt install python3 python3-psutil python3-pyudev libnotify-bin
python3 usb_monitor.py
# veya, USB dışındaki blok bölümleri de dahil:
python3 usbinfo.py
```

İki betik de ortak `usb_common.py` içindeki izleyiciyi ve `notify-send`
aracını kullanır (artık `notify2` gerekmez). Python 3.8+ hedeflenir.
Etkin masaüstü oturumu ve çalışan D-Bus bildirim servisi gerekir.
`DISPLAY=:0` atamak tek başına başsız ortamda bildirim sağlamaz.
Dinleyiciyi Ctrl+C ile durdurabilirsiniz.

## Davranış

- Yalnızca tam bölüm düğümü eşleşir; `/dev/sdb1` ile `/dev/sdb10` karışmaz.
- Her bölümün otomatik bağlanması yaklaşık beş saniye boyunca ayrı ayrı
  kontrol edilir. Bağlama kimliği doğrulanamadığında kapasite yerine uyarı
  gösterilir. Çıkarma veya yeniden ekleme olayı bekleyen eski işi iptal eder.
- Kapasite birimi GiB (1 GiB = 1.073.741.824 bayt); boş değer psutil'in
  kullanıcıya açık boş alanıdır.
- Bildirim yardımcı işlemi dönüş kodu ve üç saniyelik zaman aşımı ile
  takip edilir. Eksik araç/servis ve dolu bildirim kuyruğu terminalde
  uyarı oluşturur; izleyici çalışmaya devam eder.
- Udev veya işletim sistemi tarafından iletilmeyen olaylar yakalanamaz.
  Donanımsal olarak takılı kalan bir dosya sistemi çekirdek seviyesindeki
  kapasite sorgusunu geciktirebilir. Gönderilmiş bir masaüstü bildirimi
  çıkarma sonrasında otomatik olarak geri çekilmez.

## Test

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile usb_common.py usb_monitor.py usbinfo.py
```

Testler sentetik bölüm/bağlama, pyudev benzeri olaylar ve taklit bildirim
işlemleriyle yürütülür. Fiziksel USB, gerçek masaüstü D-Bus hizmeti ve
çekirdek/udev olaylarının gerçek zamanlı davranışı ayrıca test edilmelidir.
README ve kurulum adımları artık ortak bildirim altyapısıyla uyumlu.
Sanal ortamda `python3 -m pip install -r requirements.txt` kullanılabilir.
