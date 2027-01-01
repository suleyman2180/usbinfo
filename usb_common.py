"""Shared, read-only Linux storage helpers."""
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from html import escape

import psutil


def bytes_to_gib(value):
    return round(value / (1024 ** 3), 2)


def _unescape(field):
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), field)


def mount_identity(part):
    """Return an exact mount identity, or None if absent/ambiguous.

    Do not infer a filesystem's identity from its block node's st_dev:
    e.g. a filesystem can span multiple devices.
    """
    matches = []
    try:
        with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as stream:
            for line in stream:
                left, separator, right = line.partition(" - ")
                fields, extra = left.split(), right.split()
                if not separator or len(fields) < 6 or len(extra) < 2:
                    continue
                if _unescape(fields[4]) == part.mountpoint:
                    matches.append((fields[0], fields[2], fields[3], extra[0], _unescape(extra[1])))
    except OSError:
        return None
    if len(matches) == 1 and matches[0][-1] == part.device:
        return matches[0]
    return None


def read_capacity(device_node):
    """Read only a stable exact mount, never the parent filesystem."""
    if not device_node:
        return None
    try:
        parts=psutil.disk_partitions(all=True)
    except (OSError, RuntimeError):
        return None
    for part in parts:
        if part.device != device_node:
            continue
        try:
            before = mount_identity(part)
            if before is None:
                continue
            usage = psutil.disk_usage(part.mountpoint)
            if part in psutil.disk_partitions(all=True) and mount_identity(part) == before:
                return part, usage
        except (OSError, RuntimeError):
            # The same partition may have another valid mount point.
            continue
    return None


def warn(message):
    print(message, file=sys.stderr, flush=True)


class Notifications:
    """Bounded, nonblocking notify-send helpers in the existing desktop session."""

    def __init__(self, clock=time.monotonic, timeout=3.0, max_children=16):
        self.clock = clock
        self.timeout = timeout
        self.max_children = max_children
        self.children = []

    def send(self, key, title, body):
        self.tick()
        if len(self.children) >= self.max_children:
            warn("Bildirim kuyruğu dolu; dinleme sürüyor.")
            return
        try:
            child = subprocess.Popen(
                ["notify-send", "-i", "drive-removable-media", "--", title, escape(body, quote=False)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            self.children.append((key, child, self.clock() + self.timeout))
        except OSError as exc:
            warn(f"Bildirim gönderilemedi: {exc}. Masaüstü/D-Bus ve libnotify-bin gerekli.")

    @staticmethod
    def _kill(child):
        try:
            child.kill()
        except OSError as exc:
            warn(f"Bildirim işlemi durdurulamadı: {exc}")

    def tick(self):
        remaining = []
        for key, child, deadline in self.children:
            code = child.poll()
            if code is not None:
                if code and deadline is not None:
                    warn(f"Bildirim gönderilemedi (çıkış kodu {code}); dinleme sürüyor.")
                continue
            if deadline is not None and self.clock() >= deadline:
                warn("Bildirim servisi zaman aşımına uğradı; dinleme sürüyor.")
                self._kill(child)
                deadline = None
            remaining.append((key, child, deadline))
        self.children = remaining

    def cancel(self, key):
        remaining = []
        for child_key, child, deadline in self.children:
            if child_key == key and deadline is not None and child.poll() is None:
                self._kill(child)
                deadline = None
            remaining.append((child_key, child, deadline))
        self.children = remaining

    def close(self):
        for _, child, _ in self.children:
            if child.poll() is None:
                self._kill(child)
            try:
                child.wait(timeout=0.1)
            except (subprocess.TimeoutExpired, OSError):
                warn("Bir bildirim işlemi henüz sonlanmadı.")
        self.children.clear()


@dataclass
class Pending:
    node: str
    path: str
    seq: int
    label: str
    fstype: str
    deadline: float
    next_check: float



def is_usb_partition(device):
    """Use the explicit bus, or positive USB ancestry when udev omits it."""
    bus = device.get("ID_BUS")
    if bus:
        return bus == "usb"
    try:
        return any(parent.get("ID_BUS") == "usb" or getattr(parent, "subsystem", None) == "usb"
                   for parent in getattr(device, "ancestors", ()))
    except (OSError, LookupError):
        return False


class EventLoop:
    """One deadline per partition; idle polls and unrelated events never end monitoring."""

    def __init__(self, *, usb_only=True, notifier=None, clock=time.monotonic,
                 reader=read_capacity, wait_seconds=5.0, retry_seconds=0.25):
        self.usb_only = usb_only
        self.clock = clock
        self.reader = reader
        self.wait_seconds = wait_seconds
        self.retry_seconds = retry_seconds
        self.notifier = notifier if notifier is not None else Notifications(clock=clock)
        self.pending = {}
        self.active = {}

    def handle_event(self, device):
        node = getattr(device, "device_node", None)
        path = getattr(device, "sys_path", None)
        seq = getattr(device, "sequence_number", 0) or 0
        if device.action == "remove":
            # Removed devices may lack ID_BUS and even DEVNAME.
            for key, old in list(self.active.items()):
                same_device = (path == old.path) if path and old.path else node == key
                if same_device and not (seq and old.seq and seq < old.seq):
                    self.pending.pop(key, None)
                    self.active.pop(key, None)
                    self.notifier.cancel(key)
            return
        if device.action != "add" or not node:
            return
        old = self.active.get(node)
        if old and seq and old.seq and seq <= old.seq:
            return
        # Without a sequence number the same known sysfs path is the only
        # reliable duplicate identity; a removed path is cleared above.
        if old and not seq and path and path == old.path:
            return
        if old:
            self.pending.pop(node, None)
            self.active.pop(node, None)
            self.notifier.cancel(node)
        if self.usb_only and not is_usb_partition(device):
            return
        now = self.clock()
        item = Pending(node, path, seq, device.get("ID_FS_LABEL") or "İsimsiz Bellek",
                       device.get("ID_FS_TYPE") or "Bilinmiyor", now + self.wait_seconds, now)
        self.pending[node] = self.active[node] = item

    def tick(self, refresh=lambda: True):
        self.notifier.tick()
        for node, item in list(self.pending.items()):
            if self.pending.get(node) is not item:
                continue
            now = self.clock()
            if now < item.next_check:
                continue
            result = self.reader(node) if now <= item.deadline else None
            if result is None and now < item.deadline:
                item.next_check = now + self.retry_seconds
                continue
            # A remove/re-add can arrive while disk_usage is running. Drain it
            # before notifying; never report a replaced pending event.
            if not refresh() or self.pending.get(node) is not item:
                continue
            del self.pending[node]
            title = f"🔌 USB Takıldı: {item.label}" if self.usb_only else "💾 Yeni Depolama Cihazı Takıldı"
            if result:
                part, usage = result
                body = (
                    f"Aygıt: {item.label}\nBağlantı Noktası: {part.mountpoint}\n"
                    f"Dosya Sistemi: {part.fstype or item.fstype}\n"
                    f"Toplam: {bytes_to_gib(usage.total)} GiB\n"
                    f"Dolu: {bytes_to_gib(usage.used)} GiB (%{usage.percent})\n"
                    f"Boş: {bytes_to_gib(usage.free)} GiB"
                )
            else:
                body = f"Aygıt: {item.label}\nDosya Sistemi: {item.fstype}\nBağlama veya kapasite doğrulanamadı."
            try:
                self.notifier.send(node, title, body)
            except OSError as exc:
                warn(f"Bildirim gönderilemedi: {exc}; dinleme sürüyor.")

    def close(self):
        self.pending.clear()
        self.active.clear()
        self.notifier.close()


def run_monitor(monitor, loop):
    def drain(device=None):
        if device is None:
            device = monitor.poll(timeout=0)
        for _ in range(64):
            if device is None:
                return True
            loop.handle_event(device)
            device = monitor.poll(timeout=0)
        if device is not None:
            loop.handle_event(device)
            return False
        return True

    try:
        while True:
            device = monitor.poll(timeout=0.25)
            if device is not None and not drain(device):
                # Keep child timeouts/reaping moving even during a large burst.
                # Defer capacity notifications until removals have been drained.
                loop.notifier.tick()
                continue
            loop.tick(refresh=drain)
    except KeyboardInterrupt:
        pass
    finally:
        loop.close()


def monitor_storage(*, usb_only):
    import pyudev

    context = pyudev.Context()
    monitor = pyudev.Monitor.from_netlink(context)
    monitor.filter_by(subsystem="block", device_type="partition")
    print("Depolama aygıtı olayları dinleniyor... (Ctrl+C ile durdurun)")
    run_monitor(monitor, EventLoop(usb_only=usb_only))
