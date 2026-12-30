import os
import time
import subprocess
import psutil
import pyudev
from usb_common import read_capacity, bytes_to_gib

def bytes_to_gb(bytes_value):
    """Bayt değerini GiB formatına çevirir."""
    return bytes_to_gib(bytes_value)

def send_notification(title, message, icon="drive-removable-media"):
    """Ubuntu masaüstüne bildirim gönderir."""
    try:
        # Arka planda veya systemd altında çalışırken masaüstü ortamına erişim için DISPLAY ayarlanır
        env = os.environ.copy()
        if "DISPLAY" not in env:
            env["DISPLAY"] = ":0"
        
        subprocess.run(
            ["notify-send", "-i", icon, title, message],
            env=env,
            check=False
        )
    except Exception as e:
        print(f"Bildirim gönderilemedi: {e}")

def get_mount_point(device_node):
    """Aygıtın bağlı olduğu dizini (mount point) bulur."""
    for part in psutil.disk_partitions(all=True):
        if part.device == device_node:
            return part.mountpoint, part.fstype
    return None, None

def handle_usb_event(device):
    device_node = device.device_node
    
    if not device_node:
        return
    time.sleep(2)
    result = read_capacity(device_node)
    mount_point, fstype = (result[0].mountpoint, result[0].fstype) if result else (None, None)

    volume_name = device.get('ID_FS_LABEL', 'İsimsiz Bellek')
    if not fstype:
        fstype = device.get('ID_FS_TYPE', 'Bilinmiyor')

    if mount_point:
        try:
            usage = result[1]
            total = bytes_to_gb(usage.total)
            used = bytes_to_gb(usage.used)
            free = bytes_to_gb(usage.free)
            percent = usage.percent

            title = f"🔌 USB Takıldı: {volume_name}"
            message = (
                f"🏷️ Dosya Sistemi: {fstype}\n"
                f"💾 Toplam: {total} GiB\n"
                f"🔴 Dolu: {used} GiB (%{percent})\n"
                f"🟢 Boş: {free} GiB"
            )
            send_notification(title, message)
        except Exception as e:
            send_notification("USB Okuma Hatası", f"Disk bilgileri okunamadı: {e}")
    else:
        send_notification("🔌 USB Takıldı", f"Aygıt: {volume_name}\nDosya Sistemi: {fstype}\n(Bağlama veya kapasite doğrulanamadı)")

def main():
    context = pyudev.Context()
    monitor = pyudev.Monitor.from_netlink(context)
    monitor.filter_by(subsystem='block', device_type='partition')

    for device in iter(monitor.poll, None):
        if device.action == 'add' and device.get('ID_BUS') == 'usb':
            handle_usb_event(device)

if __name__ == '__main__':
    main()
