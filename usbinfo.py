import time
import psutil
import pyudev
import notify2
from usb_common import read_capacity, bytes_to_gib

# Bildirim servisini başlat
notify2.init("USB/SD Depolama Bildirici")

def format_bytes(bytes_num):
    """Bayt değerini GiB cinsine dönüştürür."""
    return bytes_to_gib(bytes_num)

def handle_mount(device_path):
    """Cihaz bağlandığında (mount edildiğinde) alan bilgilerini alıp bildirim gönderir."""
    # İşletim sisteminin cihazı otomatik mount etmesi için kısa bir bekleme süresi
    time.sleep(2)
    
    result = read_capacity(device_path)
    if result is None:
        return
    partition, usage = result
    title = "💾 Yeni Depolama Cihazı Takıldı"
    message = (
        f"Bağlantı Noktası: {partition.mountpoint}\n"
        f"Dosya Biçimi: {partition.fstype or 'Bilinmiyor'}\n"
        f"Toplam Kapasite: {format_bytes(usage.total)} GiB\n"
        f"Doluluk Oranı: %{usage.percent}"
    )
    n = notify2.Notification(title, message, "drive-removable-media")
    n.set_urgency(notify2.URGENCY_NORMAL)
    n.show()


def main():
    context = pyudev.Context()
    monitor = pyudev.Monitor.from_netlink(context)
    # Yalnızca blok cihazlardaki 'add' (ekleme) olaylarını dinle
    monitor.filter_by(subsystem='block', device_type='partition')
    
    print("USB ve SD Kart takılma olayları dinleniyor... (Durdurmak için Ctrl+C)")
    
    for device in iter(monitor.poll, None):
        if device.action == 'add':
            device_node = device.device_node
            if device_node:
                handle_mount(device_node)

if __name__ == '__main__':
    main()
