# USBInfo

Linux masaüstünde takılan depolama aygıtları için kapasite ve doluluk bilgilerini bildirim olarak gösteren iki Python betiği.

## Kurulum

Ubuntu/Debian tabanlı sistemlerde, normal masaüstü oturumunuzda:

```bash
sudo apt update
sudo apt install git python3 python3-psutil python3-pyudev libnotify-bin python3-notify2
git clone https://github.com/suleyman2180/usbinfo.git
cd usbinfo
```

## Kullanım

- [usb_monitor.py](usb_monitor.py): USB bölüm ekleme olaylarını dinler; bağlıysa dosya sistemi, toplam, dolu ve boş alanı `notify-send` ile gösterir.
- [usbinfo.py](usbinfo.py): Blok bölümü ekleme olaylarını dinler ve bağlı bölümün kapasitesini, doluluk oranını, dosya biçimini ve bağlantı noktasını `notify2` ile gösterir; USB dışındaki bölümler de bildirim oluşturabilir.

Betiği seçerek çalıştırın:

```bash
python3 usb_monitor.py
# veya
python3 usbinfo.py
```

USB belleği takın; durdurmak için Ctrl+C kullanın. Bildirimler için etkin masaüstü oturumu ve bildirim servisi (D-Bus) gerekir. `DISPLAY=:0` tek başına başsız sunucu desteği sağlamaz.

## Mevcut sınırlamalar

İki betik de otomatik bağlanmayı yaklaşık iki saniye bekler. Geç bağlanan, çıkarılan veya otomatik bağlanmayan aygıtlarda bilgi gösterilmeyebilir; mevcut bölüm eşleştirme kodunun benzer cihaz adlarında yanlış eşleşme riski vardır. Fiziksel cihaz testi henüz doğrulanmamıştır. Betikleri normal kullanıcı ile çalıştırın; kaynakta disk biçimlendirme veya dosya silme işlevi yoktur.
