<!-- SerUP brand -->
<p align="center">
  <a href="https://serup.com.tr/">
    <img src="assets/brand/serup-badge.png" width="72" height="72" alt="SerUP amblemi">
  </a>
  <br>
  <strong><a href="https://serup.com.tr/">SerUP</a></strong>
</p>
<!-- /SerUP brand -->

# USBInfo

Linux masaüstünde takılan depolama aygıtları için kapasite ve doluluk bilgilerini bildirim olarak gösteren iki Python betiği.

## Kurulum

Ubuntu/Debian tabanlı sistemlerde, normal masaüstü oturumunuzda:

```bash
sudo apt update
sudo apt install git python3 python3-psutil python3-pyudev libnotify-bin
git clone https://github.com/suleyman2180/usbinfo.git
cd usbinfo
```

## Kullanım

- [usb_monitor.py](usb_monitor.py): USB bölüm ekleme olaylarını dinler; bağlıysa dosya sistemi, toplam, dolu ve boş alanı `notify-send` ile gösterir.
- [usbinfo.py](usbinfo.py): Blok bölümü ekleme olaylarını dinler ve bağlı bölümün kapasitesini, doluluk oranını, dosya biçimini ve bağlantı noktasını `notify-send` ile gösterir; USB dışındaki bölümler de bildirim oluşturabilir.

Betiği seçerek çalıştırın:

```bash
python3 usb_monitor.py
# veya
python3 usbinfo.py
```

USB belleği takın; durdurmak için Ctrl+C kullanın. Bildirimler için etkin masaüstü oturumu ve bildirim servisi (D-Bus) gerekir. `DISPLAY=:0` tek başına başsız sunucu desteği sağlamaz.

## Çalışma biçimi ve sınırlamalar

Her bölümün bağlanmasını ayrı ayrı yaklaşık beş saniye izler; yalnızca doğrulanmış tam aygıt/mount eşleşmesine ait kapasiteyi GiB cinsinden gösterir. Kaldırılan veya değişen bölümün bekleyen işi iptal edilir. Bağlanma doğrulanamazsa bildirime tahminî kapasite eklenmez. USB kimliği doğrudan udev özelliği veya doğrulanabilen USB atası üzerinden belirlenir. Bildirim altyapısı eksikse ya da zaman aşımına uğrarsa terminale uyarı yazılır. Fiziksel USB ve gerçek masaüstü/D-Bus testi henüz yapılmadı; betikleri normal kullanıcı ile çalıştırın. Disk biçimlendirme, bağlama ve silme işlevi yoktur.

## Test

```bash
python3 -m pip install -r requirements.txt # sanal ortam içinde
python3 -m unittest discover -s tests -v
python3 -m py_compile usb_common.py usb_monitor.py usbinfo.py
```

Python 3.8/3.12 GitHub Actions matrisi ve sentetik bölüm/olay/bildirim testleri. Ayrıntı: [KULLANIM.md](KULLANIM.md).

